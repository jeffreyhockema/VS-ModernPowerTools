using System;
using System.Collections.Generic;
using ProtoBuf;
using Vintagestory.API.Client;
using Vintagestory.API.Common;
using Vintagestory.API.Server;

namespace OutdoorPower
{
    /// <summary>Client: the left mouse button went down or up with a tool (or the mower) in hand.</summary>
    [ProtoContract(ImplicitFields = ImplicitFields.AllPublic)]
    public class ThrottleMsg { public bool On; }

    /// <summary>Client: the engine key.</summary>
    [ProtoContract(ImplicitFields = ImplicitFields.AllPublic)]
    public class EngineKeyMsg { }

    /// <summary>Client: let go of the mower.</summary>
    [ProtoContract(ImplicitFields = ImplicitFields.AllPublic)]
    public class ReleaseMowerMsg { }

    public class OutdoorPowerSystem : ModSystem
    {
        public const string ModId = "outdoorpower", EngineHotkey = "opeengine";
        const string ServerFile = "outdoorpower.json", ClientFile = "outdoorpower-client.json";

        /// <summary>The server's settings (on a client: as received on join).</summary>
        public OpeConfig Config { get; private set; } = new();
        public OpeClientConfig ClientConfig { get; private set; } = new();
        public Felling Felling { get; private set; }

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
            api.RegisterItemClass("OpeLawnMower", typeof(ItemLawnMower));
            api.RegisterBlockClass("OpeJerrycan", typeof(BlockJerrycan));
            api.RegisterEntity("OpeLawnMower", typeof(EntityLawnMower));
            api.Network.RegisterChannel(ModId)
                .RegisterMessageType<OpeConfig>()
                .RegisterMessageType<ThrottleMsg>()
                .RegisterMessageType<EngineKeyMsg>()
                .RegisterMessageType<ReleaseMowerMsg>();
        }

        T LoadConfig<T>(string file) where T : class, new()
        {
            try
            {
                T cfg = api.LoadModConfig<T>(file) ?? new T();
                api.StoreModConfig(cfg, file);   // first run, and new settings after an update
                return cfg;
            }
            catch (Exception e)
            {
                api.Logger.Error("[outdoorpower] ModConfig/{0} cannot be read ({1}). Using the defaults; the file is left as it is.", file, e.Message);
                return new T();
            }
        }

        // ---- server

        public override void StartServerSide(ICoreServerAPI api)
        {
            sapi = api;
            Config = LoadConfig<OpeConfig>(ServerFile);
            Config.Sanitize();
            Felling = new Felling(api);
            IServerNetworkChannel channel = api.Network.GetChannel(ModId);
            channel.SetMessageHandler<ThrottleMsg>((player, msg) =>
            {
                EntityLawnMower mower = Pushing(player);
                if (mower != null) mower.Throttle = msg.On;
                if (Session(player) is { } s) s.Throttle = msg.On && mower == null;
            });
            channel.SetMessageHandler<EngineKeyMsg>((player, _) =>
            {
                if (Pushing(player) is { } mower) mower.ToggleEngine();
                else Session(player)?.ToggleEngine();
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

        /// <summary>Refuelling and servicing happen with the engine off.</summary>
        public void StopEngine(IPlayer player)
        {
            if (sapi != null && sessions.TryGetValue(player.PlayerUID, out ToolSession s)) s.Stop();
        }

        // ---- client

        public override void StartClientSide(ICoreClientAPI api)
        {
            capi = api;
            ClientConfig = LoadConfig<OpeClientConfig>(ClientFile);
            api.RegisterEntityRendererClass("OpeLawnMower", typeof(MowerRenderer));
            api.Network.GetChannel(ModId).SetMessageHandler<OpeConfig>(cfg => Config = cfg);
            toolClient = new ToolClient(this, api);
        }

        public void Send<T>(T msg)
        {
            IClientNetworkChannel ch = capi?.Network.GetChannel(ModId);
            if (ch is { Connected: true }) ch.SendPacket(msg);
        }

        ItemStack fullCan;

        /// <summary>A can of fuel for the interaction help.</summary>
        public ItemStack FullCan
        {
            get
            {
                if (fullCan != null) return fullCan;
                if (api.World.GetBlock(new AssetLocation(ModId, "jerrycan")) is not BlockJerrycan can) return null;
                Item fuel = api.World.GetItem(new AssetLocation(ModId, "fuelmixportion"));
                if (fuel == null) return null;
                fullCan = new ItemStack(can);
                can.TryPutLiquid(fullCan, new ItemStack(fuel, 100000), can.CapacityLitres);
                return fullCan;
            }
        }

        public override void Dispose()
        {
            toolClient?.Dispose();
            toolClient = null;
        }
    }
}
