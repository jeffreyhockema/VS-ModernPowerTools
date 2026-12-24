using System;
using System.Text;
using Vintagestory.API.Client;
using Vintagestory.API.Common;
using Vintagestory.API.Config;
using Vintagestory.API.Datastructures;
using Vintagestory.API.MathTools;
using Vintagestory.API.Server;
using Vintagestory.GameContent;

namespace OutdoorPower
{
    /// <summary>
    /// A portable generator: right click with a fuel can pours fuel in, right click with an empty hand starts and stops it. It feeds
    /// chargers and lights within reach (<see cref="Power"/>) and burns fuel by game time, more under load. The fuel stays in it
    /// when it is picked up.
    /// </summary>
    public class BlockGenerator : Block
    {
        public const string LitresAttr = "opeLitres";

        /// <summary>Rated watts, tank litres, litres per real hour at full load (attributes.generator).</summary>
        public float Watts, TankLitres, FullLoadLitres;
        /// <summary>Folder of the run, start and stop sounds (Block.Sounds are the place and break sounds).</summary>
        public string SoundFolder;
        public Vec3f Exhaust;

        public override void OnLoaded(ICoreAPI api)
        {
            base.OnLoaded(api);
            JsonObject g = Attributes?["generator"];
            Watts = g?["watts"].AsFloat(1800) ?? 1800;
            TankLitres = g?["tankLitres"].AsFloat(3.6f) ?? 3.6f;
            FullLoadLitres = g?["fullLoadLitresPerHour"].AsFloat(1.1f) ?? 1.1f;
            SoundFolder = g?["sounds"].AsString("generatorsmall") ?? "generatorsmall";
            float[] e = g?["exhaust"].AsArray<float>();
            Exhaust = e is { Length: 3 } ? new Vec3f(e[0], e[1], e[2]) : new Vec3f(0.5f, 0.5f, 0.5f);
        }

        public override bool OnBlockInteractStart(IWorldAccessor world, IPlayer byPlayer, BlockSelection blockSel) =>
            world.BlockAccessor.GetBlockEntity(blockSel.Position) is BlockEntityGenerator be ? be.Interact(byPlayer) : base.OnBlockInteractStart(world, byPlayer, blockSel);

        public override void OnBlockPlaced(IWorldAccessor world, BlockPos blockPos, ItemStack byItemStack = null)
        {
            base.OnBlockPlaced(world, blockPos, byItemStack);
            if (byItemStack != null && world.BlockAccessor.GetBlockEntity(blockPos) is BlockEntityGenerator be) be.Litres = byItemStack.Attributes.GetFloat(LitresAttr);
        }

        public override ItemStack[] GetDrops(IWorldAccessor world, BlockPos pos, IPlayer byPlayer, float dropQuantityMultiplier = 1)
        {
            var stack = new ItemStack(world.GetBlock(CodeWithVariant("side", "north")) ?? this);
            if (world.BlockAccessor.GetBlockEntity(pos) is BlockEntityGenerator be && be.Litres > 0) stack.Attributes.SetFloat(LitresAttr, be.Litres);
            return new[] { stack };
        }

        public override ItemStack OnPickBlock(IWorldAccessor world, BlockPos pos) => GetDrops(world, pos, null)[0];

        public override void GetHeldItemInfo(ItemSlot inSlot, StringBuilder dsc, IWorldAccessor world, bool withDebugInfo)
        {
            base.GetHeldItemInfo(inSlot, dsc, world, withDebugInfo);
            dsc.AppendLine(Lang.Get("outdoorpower:info-generator", Watts, inSlot.Itemstack.Attributes.GetFloat(LitresAttr).ToString("0.0"), TankLitres));
        }

        public override WorldInteraction[] GetPlacedBlockInteractionHelp(IWorldAccessor world, BlockSelection selection, IPlayer forPlayer) => new WorldInteraction[]
        {
            new() { ActionLangCode = "outdoorpower:blockhelp-generator-run", MouseButton = EnumMouseButton.Right, RequireFreeHand = true },
            new() { ActionLangCode = "outdoorpower:blockhelp-generator-fuel", MouseButton = EnumMouseButton.Right },
        };
    }

    public class BlockEntityGenerator : BlockEntity
    {
        /// <summary>Litres of petrol (or what other fuel is worth in petrol) in the tank.</summary>
        public float Litres;
        public bool Running { get; private set; }
        /// <summary>Watts taken without wires this second (server).</summary>
        public float Load;
        /// <summary>Watts left for the cables of another mod's network: what is in reach without wires comes first.</summary>
        public float Spare { get; private set; }
        float shownLoad, cableSum;
        int cableCount;

        /// <summary>Another mod's network takes this many watts for the moment (several times a second).</summary>
        public void CableOrder(float watts) { cableSum += Math.Max(0, watts); cableCount++; }

        /// <summary>Calendar hours at the last tick (server). Not saved: the generator burns only while its chunk is loaded.</summary>
        double lastHours = -1;
        ILoadedSound sound;

        BlockGenerator Gen => Block as BlockGenerator;
        public float Watts => Gen?.Watts ?? 0;
        OutdoorPowerSystem Sys => OutdoorPowerSystem.Of(Api);

        public override void Initialize(ICoreAPI api)
        {
            base.Initialize(api);
            if (api.Side == EnumAppSide.Server)
            {
                Sys.Power?.Add(this);
                Sys.Electric?.Add(this);
                RegisterGameTickListener(Tick, 1000);
            }
            else
            {
                RegisterGameTickListener(Smoke, 150);
                UpdateSound();
            }
        }

        void Tick(float dt)
        {
            double now = Api.World.Calendar.TotalHours;
            double hours = lastHours < 0 ? 0 : Math.Clamp(now - lastHours, 0, 24 * 30);
            lastHours = now;
            shownLoad = Load + (cableCount > 0 ? cableSum / cableCount : 0);
            Spare = Running ? Math.Max(0, Watts - Load) : 0;
            Load = cableSum = cableCount = 0;
            if (!Running) return;
            float share = GameMath.Clamp(shownLoad / Math.Max(1, Watts), 0, 1);
            // the real rate per hour of play (a game hour is two real minutes at the default calendar speed)
            float perGameHour = Gen.FullLoadLitres / 30f * (0.2f + 0.8f * share) * Sys.Config.FuelUse;
            Litres = Math.Max(0, Litres - (float)(perGameHour * hours));
            if (Litres <= 0 && Sys.Config.FuelUse > 0) SetRunning(false);
            MarkDirty();
        }

        void SetRunning(bool on)
        {
            if (Running == on) return;
            Running = on;
            if (!on) Spare = 0;
            Api.World.PlaySoundAt(new AssetLocation("outdoorpower", $"sounds/{Gen.SoundFolder}/{(on ? "start" : "stop")}"), Pos.X + 0.5, Pos.InternalY + 0.5, Pos.Z + 0.5, null, true, 24);
            MarkDirty(true);
        }

        public bool Interact(IPlayer player)
        {
            ItemSlot slot = player.InventoryManager.ActiveHotbarSlot;
            if (slot?.Itemstack?.Collectible is BlockLiquidContainerBase box)
            {
                if (Api.Side == EnumAppSide.Server) Pour(player, slot, box);
                return true;
            }
            if (slot?.Empty == false) return false;
            if (Api.Side != EnumAppSide.Server) return true;
            if (!Running && Litres <= 0 && Sys.Config.FuelUse > 0) { Tell(player, "error-generator-empty"); return true; }
            SetRunning(!Running);
            return true;
        }

        void Pour(IPlayer player, ItemSlot slot, BlockLiquidContainerBase box)
        {
            ItemStack liquid = box.GetContent(slot.Itemstack);
            float factor = Fuel.Factor(liquid);
            WaterTightContainableProps props = liquid == null ? null : BlockLiquidContainerBase.GetContainableProps(liquid);
            if (factor <= 0 || props == null) { Tell(player, "error-notfuel"); return; }
            float room = Gen.TankLitres - Litres;
            int portions = Math.Min(liquid.StackSize, (int)(room / factor * props.ItemsPerLitre));
            if (portions <= 0) return;
            Litres += portions / props.ItemsPerLitre * factor;
            if (player.WorldData.CurrentGameMode != EnumGameMode.Creative)
            {
                liquid.StackSize -= portions;
                box.SetContent(slot.Itemstack, liquid.StackSize > 0 ? liquid : null);
                slot.MarkDirty();
            }
            Api.World.PlaySoundAt(new AssetLocation("outdoorpower", "sounds/common/pour"), Pos.X + 0.5, Pos.InternalY + 0.5, Pos.Z + 0.5, null, true, 12);
            MarkDirty(true);
        }

        static void Tell(IPlayer player, string code) => (player as IServerPlayer)?.SendIngameError("ope-" + code, Lang.GetL(((IServerPlayer)player).LanguageCode, "outdoorpower:" + code));

        // ---- client: sound and smoke

        void UpdateSound()
        {
            if (Api is not ICoreClientAPI capi) return;
            if (Running && sound == null)
            {
                sound = capi.World.LoadSound(new SoundParams
                {
                    Location = new AssetLocation("outdoorpower", $"sounds/{Gen.SoundFolder}/run"),
                    ShouldLoop = true, Position = Pos.ToVec3f().Add(0.5f, 0.5f, 0.5f), DisposeOnFinish = false,
                    Volume = Sys.ClientConfig.EngineVolume, Range = 32, SoundType = EnumSoundType.Ambient,
                });
                sound?.Start();
            }
            else if (!Running && sound != null) { sound.Stop(); sound.Dispose(); sound = null; }
        }

        void Smoke(float dt)
        {
            if (!Running || Api is not ICoreClientAPI capi || !Sys.ClientConfig.Particles) return;
            Vec3f e = Gen.Exhaust;
            double x = Pos.X + e.X, y = Pos.InternalY + e.Y, z = Pos.Z + e.Z;
            capi.World.SpawnParticles(new SimpleParticleProperties(1, 2, ColorUtil.ToRgba(60, 90, 90, 95), new Vec3d(x, y, z), new Vec3d(x, y, z),
                new Vec3f(-0.1f, 0.3f, -0.1f), new Vec3f(0.1f, 0.6f, 0.1f), 1.5f, -0.02f, 0.2f, 0.6f, EnumParticleModel.Quad)
            { SelfPropelled = true, OpacityEvolve = EvolvingNatFloat.create(EnumTransformFunction.LINEAR, -60), SizeEvolve = EvolvingNatFloat.create(EnumTransformFunction.LINEAR, 0.8f) });
        }

        public override void OnBlockRemoved()
        {
            base.OnBlockRemoved();
            Sys?.Power?.Remove(this);
            if (Api?.Side == EnumAppSide.Server) Sys?.Electric?.Remove(this);
            sound?.Stop();
            sound?.Dispose();
            sound = null;
        }

        public override void OnBlockUnloaded()
        {
            base.OnBlockUnloaded();
            Sys?.Power?.Remove(this);
            if (Api?.Side == EnumAppSide.Server) Sys?.Electric?.Unload(this);
            sound?.Stop();
            sound?.Dispose();
            sound = null;
        }

        public override void ToTreeAttributes(ITreeAttribute tree)
        {
            base.ToTreeAttributes(tree);
            tree.SetFloat("litres", Litres);
            tree.SetBool("running", Running);
            tree.SetFloat("load", shownLoad);
        }

        public override void FromTreeAttributes(ITreeAttribute tree, IWorldAccessor worldAccessForResolve)
        {
            base.FromTreeAttributes(tree, worldAccessForResolve);
            Litres = tree.GetFloat("litres");
            Running = tree.GetBool("running");
            shownLoad = tree.GetFloat("load");
            if (Api != null) UpdateSound();
        }

        public override void GetBlockInfo(IPlayer forPlayer, StringBuilder dsc)
        {
            base.GetBlockInfo(forPlayer, dsc);
            dsc.AppendLine(Lang.Get("outdoorpower:info-generator-tank", Litres.ToString("0.0"), Gen?.TankLitres ?? 0));
            dsc.AppendLine(Running ? Lang.Get("outdoorpower:info-generator-load", (int)shownLoad, (int)Watts) : Lang.Get("outdoorpower:info-generator-off"));
        }
    }
}
