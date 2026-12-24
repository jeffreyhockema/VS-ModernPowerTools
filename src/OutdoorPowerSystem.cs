using System;
using System.Collections.Generic;
using ProtoBuf;
using Vintagestory.API.Client;
using Vintagestory.API.Common;
using Vintagestory.API.Datastructures;
using Vintagestory.API.Server;

namespace OutdoorPower
{
    /// <summary>Client: the left mouse button went down or up with a tool (or the mower) in hand.</summary>
    [ProtoContract(ImplicitFields = ImplicitFields.AllPublic)]
    public class ThrottleMsg { public bool On; }

    /// <summary>Client: let go of the mower.</summary>
    [ProtoContract(ImplicitFields = ImplicitFields.AllPublic)]
    public class ReleaseMowerMsg { }

    public class OutdoorPowerSystem : ModSystem
    {
        public const string ModId = "outdoorpower";
        const string ServerFile = "outdoorpower.json", ClientFile = "outdoorpower-client.json";

        /// <summary>The server's settings (on a client: as received on join).</summary>
        public OpeConfig Config { get; private set; } = new();
        public OpeClientConfig ClientConfig { get; private set; } = new();
        public Felling Felling { get; private set; }
        public Rubble Rubble { get; private set; }
        public Power Power { get; private set; }
        /// <summary>The cables of Electrical Progressive (server), null without that mod.</summary>
        public ElectricLink Electric { get; private set; }

        ICoreAPI api;
        ICoreServerAPI sapi;
        ICoreClientAPI capi;
        ToolClient toolClient;
        readonly Dictionary<string, ToolSession> sessions = new();

        public static OutdoorPowerSystem Of(ICoreAPI api) => api.ModLoader.GetModSystem<OutdoorPowerSystem>();

        public override void Start(ICoreAPI api)
        {
            this.api = api;
            api.RegisterItemClass("OpePowerTool", typeof(ItemPowerTool));
            api.RegisterItemClass("OpeAngleGrinder", typeof(ItemAngleGrinder));
            api.RegisterItemClass("OpeLawnMower", typeof(ItemLawnMower));
            api.RegisterItemClass("OpeBatteryPack", typeof(ItemBatteryPack));
            api.RegisterBlockClass("OpeFuelCan", typeof(BlockFuelCan));
            api.RegisterItemClass("OpeFlashlight", typeof(ItemFlashlight));
            api.RegisterBlockClass("OpeGenerator", typeof(BlockGenerator));
            api.RegisterBlockEntityClass("OpeGenerator", typeof(BlockEntityGenerator));
            api.RegisterBlockClass("OpeConsumer", typeof(BlockConsumer));
            api.RegisterBlockClass("OpeBulb", typeof(BlockBulb));
            api.RegisterBlockEntityClass("OpeCharger", typeof(BlockEntityCharger));
            api.RegisterBlockEntityClass("OpeBulb", typeof(BlockEntityBulb));
            api.RegisterBlockEntityClass("OpeWorkLight", typeof(BlockEntityWorkLight));
            api.RegisterEntity("OpeLawnMower", typeof(EntityLawnMower));
            api.Network.RegisterChannel(ModId)
                .RegisterMessageType<OpeConfig>()
                .RegisterMessageType<ThrottleMsg>()
                .RegisterMessageType<ReleaseMowerMsg>();
        }

        T LoadConfig<T>(string file, Action<T> sanitize) where T : class, new()
        {
            try
            {
                T cfg = api.LoadModConfig<T>(file) ?? new T();
                sanitize(cfg);
                api.StoreModConfig(cfg, file);   // first run, new settings after an update, and the version the file now has
                return cfg;
            }
            catch (Exception e)
            {
                api.Logger.Error("[outdoorpower] ModConfig/{0} cannot be read ({1}). Using the defaults; the file is left as it is.", file, e.Message);
                return new T();
            }
        }

        // ---- server

        /// <summary>Marks the liquids of the setting as engine fuel; the clients get the attribute with the item types.</summary>
        public override void AssetsFinalize(ICoreAPI api)
        {
            if (api.Side != EnumAppSide.Server) return;
            Config = LoadConfig<OpeConfig>(ServerFile, c => c.Sanitize());
            foreach (var (code, factor) in Config.MotorFuels)
            {
                if (api.World.GetItem(new AssetLocation(code)) is not { } item) continue;
                item.Attributes ??= new JsonObject(new Newtonsoft.Json.Linq.JObject());
                if (item.Attributes.Token is Newtonsoft.Json.Linq.JObject o) o[Fuel.Attr] = factor;
            }
        }

        public override void StartServerSide(ICoreServerAPI api)
        {
            sapi = api;
            Felling = new Felling(api);
            Rubble = new Rubble(api);
            Power = new Power(this);
            Electric = ElectricLink.Find(api);
            // read by the Real World mod for config/realworld-ruinloot.json; no fuel used, no fuel to find
            api.World.Config.SetFloat("outdoorpower:ruinLootMult", Config.FuelUse > 0 ? Config.RuinFuelLootMult : 0);
            double lastHours = -1;
            api.Event.RegisterGameTickListener(_ =>
            {
                // flashlights drain by game time while they are on, in either hand
                double now = api.World.Calendar.TotalHours;
                float hours = lastHours < 0 ? 0 : (float)Math.Clamp(now - lastHours, 0, 24);
                lastHours = now;
                foreach (IPlayer p in api.World.AllOnlinePlayers)
                {
                    if (p.Entity == null) continue;
                    ItemFlashlight.Drain(api, p.Entity.RightHandItemSlot, hours, p);
                    ItemFlashlight.Drain(api, p.Entity.LeftHandItemSlot, hours, p);
                }
            }, 1000);
            IServerNetworkChannel channel = api.Network.GetChannel(ModId);
            channel.SetMessageHandler<ThrottleMsg>((player, msg) =>
            {
                EntityLawnMower mower = Pushing(player);
                if (mower != null) mower.Throttle = msg.On;
                if (Session(player) is { } s) s.Throttle = msg.On && mower == null;
            });
            channel.SetMessageHandler<ReleaseMowerMsg>((player, _) => Pushing(player)?.Release());
            api.Event.PlayerNowPlaying += player =>
            {
                channel.SendPacket(Config, player);
                EntityLawnMower.ForgetMower(player.Entity);
                player.Entity.WatchedAttributes.SetInt(EngineSync.Key, 0);
                Session(player);
            };
            api.Event.PlayerDisconnect += player =>
            {
                Pushing(player)?.Release();
                sessions.Remove(player.PlayerUID);
            };
            api.Event.RegisterGameTickListener(dt =>
            {
                foreach (ToolSession s in sessions.Values) s.Tick(Math.Min(dt, 0.25f));
                Felling.Tick();
            }, 50);
        }

        static EntityLawnMower Pushing(IServerPlayer player) => player?.Entity == null ? null : EntityLawnMower.PushedBy(player.Entity);

        ToolSession Session(IServerPlayer player)
        {
            if (player?.Entity == null) return null;
            if (!sessions.TryGetValue(player.PlayerUID, out ToolSession s)) sessions[player.PlayerUID] = s = new ToolSession(this, sapi, player);
            return s;
        }

        // ---- client

        public override void StartClientSide(ICoreClientAPI api)
        {
            capi = api;
            ClientConfig = LoadConfig<OpeClientConfig>(ClientFile, c => c.Sanitize());
            api.RegisterEntityRendererClass("OpeLawnMower", typeof(MowerRenderer));
            api.Network.GetChannel(ModId).SetMessageHandler<OpeConfig>(cfg => Config = cfg);
            toolClient = new ToolClient(this, api);
        }

        public void Send<T>(T msg)
        {
            IClientNetworkChannel ch = capi?.Network.GetChannel(ModId);
            if (ch is { Connected: true }) ch.SendPacket(msg);
        }

        public override void Dispose()
        {
            toolClient?.Dispose();
            toolClient = null;
        }
    }
}
