using System;
using System.Collections.Generic;
using System.Text;
using Vintagestory.API.Client;
using Vintagestory.API.Common;
using Vintagestory.API.Common.Entities;
using Vintagestory.API.Config;
using Vintagestory.API.MathTools;
using Vintagestory.API.Server;

namespace OutdoorPower
{
    /// <summary>
    /// The walk-behind mower. Parked it is an ordinary thing on the ground. Grabbed by the handle, it stays in front of its
    /// operator: the server works out where it is from the operator's position and cuts the grass under the deck; each client
    /// does the same sum for its own picture (<see cref="MowerRenderer"/>), so the handle never lags behind the hands.
    /// </summary>
    public class EntityLawnMower : Entity
    {
        /// <summary>On the operator: id of the mower whose handle they hold.</summary>
        public const string PushingKey = "opeMower";
        const string StatCode = "ope-mower", PusherKey = "opePusher";
        public const string PushPose = "ope-mower-push";

        /// <summary>Blocks per model pixel.</summary>
        public const float Scale = 1.1f / 32f;
        /// <summary>From the operator to the middle of the deck.</summary>
        public const double Ahead = 1.72;
        /// <summary>How far in front of / behind the middle the axles are.</summary>
        public const double AxleFront = 0.25, AxleRear = 0.28;

        public ToolSpec Spec { get; private set; } = new();
        OutdoorPowerSystem sys;
        readonly Engine engine = new();
        /// <summary>The operator holds the left mouse button: pull the cord.</summary>
        public bool Throttle;
        float fuelDue, wearDue, saveIn, stoneIn, idleCut;
        bool warnedFull, warnedEmpty, warnedDull;

        public override bool IsInteractable => true;
        public override double SwimmingOffsetY => 0.2;
        public override bool ApplyGravity => Pusher == null;

        public override void Initialize(EntityProperties properties, ICoreAPI api, long chunkindex3d)
        {
            base.Initialize(properties, api, chunkindex3d);
            sys = OutdoorPowerSystem.Of(api);
            if (ItemType is Item item) Spec = ToolSpec.Of(item);
            if (api.Side == EnumAppSide.Server)
            {
                // nobody holds a mower that was just loaded
                WatchedAttributes.SetLong(PusherKey, 0);
                WatchedAttributes.SetInt(EngineSync.Key, 0);
            }
        }

        // ---- state

        /// <summary>The item this mower is picked up as (same code as the entity).</summary>
        public Item ItemType => World.GetItem(Code);
        public int BladeMax => ItemType?.Durability ?? 1;
        public float FuelLitres { get => WatchedAttributes.GetFloat("opeFuel"); set => WatchedAttributes.SetFloat("opeFuel", GameMath.Clamp(value, 0, Spec.TankLitres)); }
        public int Blade { get => WatchedAttributes.GetInt("opeBlade", BladeMax); set => WatchedAttributes.SetInt("opeBlade", Math.Max(0, value)); }
        public int Bag { get => WatchedAttributes.GetInt("opeBag"); set => WatchedAttributes.SetInt("opeBag", Math.Max(0, value)); }
        /// <summary>Cutting height: false mows down to the stubble, true leaves a short lawn.</summary>
        public bool CutsHigh { get => WatchedAttributes.GetBool("opeHigh"); set => WatchedAttributes.SetBool("opeHigh", value); }
        /// <summary>The synced engine state, see <see cref="EngineSync"/>.</summary>
        public int EngineValue => WatchedAttributes.GetInt(EngineSync.Key);

        public EntityPlayer Pusher
        {
            get
            {
                long id = WatchedAttributes.GetLong(PusherKey);
                return id == 0 ? null : World?.GetEntityById(id) as EntityPlayer;
            }
        }

        public static EntityLawnMower PushedBy(Entity player)
        {
            long id = player.WatchedAttributes.GetLong(PushingKey);
            return id == 0 ? null : player.World.GetEntityById(id) as EntityLawnMower;
        }

        double Now => World.ElapsedMilliseconds / 1000.0;

        // ---- handle

        void Grab(IServerPlayer player)
        {
            EntityPlayer e = player.Entity;
            if (Pusher != null || PushedBy(e) != null) return;
            WatchedAttributes.SetLong(PusherKey, e.EntityId);
            e.WatchedAttributes.SetLong(PushingKey, EntityId);
            e.Stats.Set("walkspeed", StatCode, -sys.Config.MowerSlowdown * 0.4f, false);
            e.AnimManager.StartAnimation(PushPose);
            Throttle = false;
            warnedFull = warnedEmpty = warnedDull = false;
            Pos.Motion.Set(0, 0, 0);
        }

        /// <summary>Lets go of the handle; the engine dies with it (the stop bar springs back).</summary>
        public void Release()
        {
            EntityPlayer e = Pusher;
            if (e != null) ForgetMower(e);
            WatchedAttributes.SetLong(PusherKey, 0);
            engine.Stop(Now);
            Throttle = false;
            Sync();
            Settle();
            PositionBeforeFalling.Set(Pos.X, Pos.Y, Pos.Z);
        }

        public static void ForgetMower(EntityPlayer e)
        {
            e.WatchedAttributes.SetLong(PushingKey, 0);
            e.Stats.Remove("walkspeed", StatCode);
            e.AnimManager?.StopAnimation(PushPose);
        }

        public void ToggleEngine()
        {
            if (engine.Running) engine.Stop(Now);
            else Pull();
        }

        bool Creative => Pusher?.Player?.WorldData.CurrentGameMode == EnumGameMode.Creative;
        bool HasFuel => Creative || !sys.Config.UseFuel || FuelLitres - fuelDue > 0.0001f;

        void Pull()
        {
            bool fuel = HasFuel;
            if (!engine.Pull(Now, fuel, sys.Config.EasyStart || Creative, World.Rand)) return;
            if (!fuel && !warnedEmpty) Tell("error-outoffuel");
            warnedEmpty = !fuel;
        }

        void Tell(string code)
        {
            if (Pusher?.Player is IServerPlayer p) p.SendIngameError("ope-" + code, Lang.GetL(p.LanguageCode, "outdoorpower:" + code));
        }

        // ---- where the mower is while it is pushed

        /// <summary>The heading follows the operator's, a little behind.</summary>
        public static float Follow(float yaw, float target, float dt) => yaw + GameMath.AngleRadDistance(yaw, target) * (1 - MathF.Exp(-dt * 9));

        /// <summary>Height of the ground at a point, looked for from one step above y to 1.6 below. NaN: a wall or a drop.</summary>
        public static double GroundAt(IBlockAccessor ba, double x, double y, double z, int dimension)
        {
            var pos = new BlockPos(dimension);
            double top = double.NaN;
            int bx = (int)Math.Floor(x), bz = (int)Math.Floor(z), from = (int)Math.Floor(y - 2.6), to = (int)Math.Floor(y + 1.6);
            float fx = (float)(x - bx), fz = (float)(z - bz);
            for (int by = from; by <= to; by++)
            {
                pos.Set(bx, by, bz);
                Block block = ba.GetBlock(pos);
                Cuboidf[] boxes = block.Id == 0 ? null : block.GetCollisionBoxes(ba, pos);
                if (boxes == null) continue;
                foreach (Cuboidf b in boxes)
                {
                    if (fx < b.X1 || fx > b.X2 || fz < b.Z1 || fz > b.Z2) continue;
                    double hi = by + b.Y2, lo = by + b.Y1;
                    if (!double.IsNaN(top) && lo - top > 1.1 && top > y - 1.6) return top;   // headroom: that is a ceiling
                    if (hi > y + 1.05) return double.NaN;
                    top = hi;
                }
            }
            return top < y - 1.6 ? double.NaN : top;
        }

        /// <summary>
        /// Puts pos (base of the mower, middle of the deck) in front of the operator. pitch is nose-up in radians.
        /// False: there is no ground there, pos is left alone.
        /// </summary>
        public static bool Place(IBlockAccessor ba, double ox, double oy, double oz, float yaw, int dimension, double lastY, Vec3d pos, out float pitch)
        {
            pitch = 0;
            double sx = Math.Sin(yaw), sz = Math.Cos(yaw);
            double x = ox + sx * Ahead, z = oz + sz * Ahead;
            double refY = Math.Abs(lastY - oy) < 1.6 ? lastY : oy;
            double front = GroundAt(ba, x + sx * AxleFront, refY, z + sz * AxleFront, dimension);
            double rear = GroundAt(ba, x - sx * AxleRear, refY, z - sz * AxleRear, dimension);
            if (double.IsNaN(front) && double.IsNaN(rear)) return false;
            if (double.IsNaN(front)) front = rear;
            if (double.IsNaN(rear)) rear = front;
            pitch = (float)Math.Atan2(front - rear, AxleFront + AxleRear);
            pos.Set(x, rear + (front - rear) * AxleRear / (AxleFront + AxleRear), z);
            return true;
        }

        /// <summary>Would the nose of the deck stand in a wall or over a drop, with the operator there? y: where the mower is now.</summary>
        public static bool Blocked(IBlockAccessor ba, double ox, double y, double oz, float yaw, int dimension)
        {
            double sx = Math.Sin(yaw), sz = Math.Cos(yaw), x = ox + sx * (Ahead + 0.42), z = oz + sz * (Ahead + 0.42);
            for (double side = -0.3; side < 0.31; side += 0.3)
                if (double.IsNaN(GroundAt(ba, x + sz * side, y, z - sx * side, dimension))) return true;
            return false;
        }

        readonly Vec3d at = new();

        public override void OnGameTick(float dt)
        {
            base.OnGameTick(dt);
            if (Api.Side != EnumAppSide.Server || !Alive) return;
            EntityPlayer e = Pusher;
            if (e == null)
            {
                if (WatchedAttributes.GetLong(PusherKey) != 0) Release();   // the operator left the world
                return;
            }
            if (!e.Alive || e.MountedOn != null || e.RightHandItemSlot?.Empty == false || e.Swimming || e.Pos.DistanceTo(Pos.XYZ) > 4)
            {
                Release();
                return;
            }

            float yaw = Follow(Pos.Yaw, e.Pos.Yaw, dt);
            if (Place(World.BlockAccessor, e.Pos.X, e.Pos.Y, e.Pos.Z, yaw, Pos.Dimension, Pos.Y, at, out _)) Pos.SetPos(at.X, at.Y, at.Z);
            Pos.Yaw = yaw;
            Pos.Motion.Set(0, 0, 0);

            if (engine.Running && World.BlockAccessor.GetBlock(Pos.AsBlockPos, BlockLayersAccess.Fluid).IsLiquid()) engine.Stop(Now);
            if (Throttle && engine.State == EngineState.Off) Pull();
            bool cut = engine.Running && Mow(dt, e);
            idleCut = cut ? 0.35f : idleCut - dt;
            engine.Tick(dt, e.Controls.TriesToMove || idleCut > 0, idleCut > 0, Spec);
            float slow = -sys.Config.MowerSlowdown * (engine.Running ? 1 : 0.4f);
            if (e.Stats["walkspeed"].ValuesByKey.TryGetValue(StatCode, out var stat) && Math.Abs(stat.Value - slow) > 0.001f) e.Stats.Set("walkspeed", StatCode, slow, false);

            float burned = engine.TakeBurned();
            if (!Creative && sys.Config.UseFuel) fuelDue += burned * sys.Config.FuelUse;
            if (engine.Running && !HasFuel)
            {
                engine.Stop(Now);
                Tell("error-outoffuel");
            }
            Sync();
            saveIn -= dt;
            if (saveIn > 0) return;
            saveIn = 1;
            Settle();
        }

        void Sync()
        {
            if (EngineValue != engine.Sync) WatchedAttributes.SetInt(EngineSync.Key, engine.Sync);
        }

        void Settle()
        {
            if (fuelDue > 0)
            {
                FuelLitres -= fuelDue;
                fuelDue = 0;
            }
            int wear = (int)wearDue;
            if (wear <= 0) return;
            Blade -= wear;
            wearDue -= wear;
        }

        /// <summary>Cuts what is under the deck. True while there is something to cut.</summary>
        bool Mow(float dt, EntityPlayer e)
        {
            stoneIn -= dt;
            IBlockAccessor ba = World.BlockAccessor;
            int bx = (int)Math.Floor(Pos.X), by = (int)Math.Floor(Pos.Y + 0.05), bz = (int)Math.Floor(Pos.Z);
            bool cut = false, dull = !Creative && Blade - wearDue <= 0;
            var pos = new BlockPos(Pos.Dimension);
            for (int x = -1; x <= 1; x++) for (int z = -1; z <= 1; z++) for (int y = -1; y <= 1; y++)
            {
                pos.Set(bx + x, by + y, bz + z);
                double dx = pos.X + 0.5 - Pos.X, dz = pos.Z + 0.5 - Pos.Z;
                if (dx * dx + dz * dz > Spec.CutRadius * Spec.CutRadius) continue;
                Block block = ba.GetBlock(pos);
                if (block.Id == 0 || block.Code == null) continue;
                if (y == 0 && IsLooseStone(block)) { Clang(); continue; }
                bool grass = Plants.IsGrass(block), leaves = block.Code.PathStartsWith("fallenleaves");
                if (!grass && !leaves) continue;
                if (dull)
                {
                    if (!warnedDull) Tell("error-dull-mower");
                    warnedDull = true;
                    return false;
                }
                if (World.Claims.TestAccess(e.Player, pos, EnumBlockAccessFlags.BuildOrBreak) != EnumWorldAccessResponse.Granted) continue;
                if (leaves) ba.SetBlock(0, pos);
                else if (!Plants.Mow(World, pos, block, CutsHigh ? "short" : "eaten")) continue;
                cut = true;
                if (Creative) continue;
                wearDue += 0.5f * sys.Config.Wear;
                if (!grass || World.Rand.NextDouble() >= (CutsHigh ? 0.5 : 1) * Spec.DropShare) continue;
                if (Bag < sys.Config.BagCapacity) Bag++;
                else if (!warnedFull)
                {
                    warnedFull = true;
                    Tell("error-bagfull");
                }
            }
            return cut;
        }

        static readonly string[] stones = { "loosestones", "looseflints", "looseboulders", "looseores" };

        static bool IsLooseStone(Block b)
        {
            foreach (string s in stones) if (b.Code.PathStartsWith(s)) return true;
            return false;
        }

        void Clang()
        {
            if (stoneIn > 0) return;
            stoneIn = 0.7f;
            if (!Creative) wearDue += 4 * sys.Config.Wear;
            World.PlaySoundAt(new AssetLocation("outdoorpower", "sounds/mower/clang"), this, null, true, 24);
        }

        // ---- right click

        public override void OnInteract(EntityAgent byEntity, ItemSlot slot, Vec3d hitPosition, EnumInteractMode mode)
        {
            if (mode != EnumInteractMode.Interact || (byEntity as EntityPlayer)?.Player is not IPlayer player)
            {
                base.OnInteract(byEntity, slot, hitPosition, mode);
                return;
            }
            if (Api.Side != EnumAppSide.Server || Pusher != null || player is not IServerPlayer sp) return;
            if (World.Claims.TestAccess(player, Pos.AsBlockPos, EnumBlockAccessFlags.Use) != EnumWorldAccessResponse.Granted) return;

            ItemStack held = slot?.Itemstack;
            if (held == null)
            {
                if (byEntity.Controls.ShiftKey)
                {
                    if (Bag > 0) EmptyBag(player);
                    else PickUp(player);
                }
                else if (byEntity.Controls.CtrlKey)
                {
                    CutsHigh = !CutsHigh;
                    World.PlaySoundAt(new AssetLocation("sounds/effect/woodswitch"), this, null, true, 12);
                }
                else Grab(sp);
                return;
            }
            void Error(string code) => sp.SendIngameError("ope-" + code, Lang.GetL(sp.LanguageCode, "outdoorpower:" + code));
            if (Fuel.In(held) > 0 && sys.Config.UseFuel)
            {
                float room = Spec.TankLitres - FuelLitres;
                if (room < Spec.TankLitres * 0.03f) { Error("error-tankfull"); return; }
                if (slot.StackSize != 1) return;
                FuelLitres += Fuel.Take(slot, room);
                World.PlaySoundAt(new AssetLocation("outdoorpower", "sounds/common/refuel"), this, null, true, 12);
            }
            else if (!string.IsNullOrEmpty(Spec.Part) && held.Collectible.Code.Equals(new AssetLocation(Spec.Part)))
            {
                if (Blade >= BladeMax) { Error("error-partfresh"); return; }
                Blade = BladeMax;
                slot.TakeOut(1);
                slot.MarkDirty();
                World.PlaySoundAt(new AssetLocation("outdoorpower", "sounds/common/service"), this, null, true, 12);
            }
        }

        void Give(IPlayer player, ItemStack stack)
        {
            if (!player.InventoryManager.TryGiveItemstack(stack, true) && stack.StackSize > 0) World.SpawnItemEntity(stack, Pos.XYZ.Add(0, 0.5, 0));
        }

        void EmptyBag(IPlayer player)
        {
            Item grass = World.GetItem(new AssetLocation("drygrass"));
            int n = Bag;
            Bag = 0;
            for (; grass != null && n > 0; n -= grass.MaxStackSize) Give(player, new ItemStack(grass, Math.Min(n, grass.MaxStackSize)));
            World.PlaySoundAt(new AssetLocation("outdoorpower", "sounds/common/bagempty"), this, null, true, 12);
        }

        void PickUp(IPlayer player)
        {
            if (World.Claims.TestAccess(player, Pos.AsBlockPos, EnumBlockAccessFlags.BuildOrBreak) != EnumWorldAccessResponse.Granted) return;
            var stack = new ItemStack(ItemType);
            stack.Attributes.SetFloat("opeFuel", FuelLitres);
            stack.Attributes.SetInt("durability", Blade);
            if (CutsHigh) stack.Attributes.SetBool("opeHigh", true);
            Die(EnumDespawnReason.PickedUp);
            Give(player, stack);
        }

        /// <summary>Takes over fuel, blade and cutting height of the item it was set down from.</summary>
        public void FromStack(ItemStack stack)
        {
            FuelLitres = stack.Attributes.GetFloat("opeFuel");
            Blade = stack.Attributes.GetInt("durability", BladeMax);
            CutsHigh = stack.Attributes.GetBool("opeHigh");
        }

        public override bool ReceiveDamage(DamageSource damageSource, float damage) => false;

        public override void Die(EnumDespawnReason reason = EnumDespawnReason.Death, DamageSource damageSourceForDeath = null)
        {
            if (Api.Side == EnumAppSide.Server && Pusher != null) Release();
            base.Die(reason, damageSourceForDeath);
        }

        public override void OnEntityDespawn(EntityDespawnData despawn)
        {
            if (Api.Side == EnumAppSide.Server && Pusher is { } e) ForgetMower(e);
            base.OnEntityDespawn(despawn);
        }

        // ---- text

        public override string GetName() => Lang.Get("outdoorpower:item-" + Code.Path);

        public override string GetInfoText()
        {
            var s = new StringBuilder();
            if (sys?.Config.UseFuel == true) s.AppendLine(Lang.Get("outdoorpower:info-fuel", Math.Round(FuelLitres, 2), Spec.TankLitres));
            s.AppendLine(Lang.Get("outdoorpower:info-blade", (int)Math.Ceiling(100.0 * Blade / Math.Max(1, BladeMax))));
            s.AppendLine(Lang.Get("outdoorpower:info-bag", Bag, sys?.Config.BagCapacity ?? 0));
            s.AppendLine(Lang.Get("outdoorpower:mower-height-" + (CutsHigh ? "high" : "low")));
            return s.ToString();
        }

        public override WorldInteraction[] GetInteractionHelp(IClientWorldAccessor world, EntitySelection es, IClientPlayer player)
        {
            const string d = "outdoorpower:";
            if (PushedBy(player.Entity) == this)
                return new WorldInteraction[]
                {
                    new() { ActionLangCode = d + "mowerhelp-start", MouseButton = EnumMouseButton.Left },
                    new() { ActionLangCode = d + "mowerhelp-stop", HotKeyCode = OutdoorPowerSystem.EngineHotkey, MouseButton = EnumMouseButton.None },
                    new() { ActionLangCode = d + "mowerhelp-release", MouseButton = EnumMouseButton.Right },
                };
            if (Pusher != null) return Array.Empty<WorldInteraction>();
            Item part = string.IsNullOrEmpty(Spec.Part) ? null : world.GetItem(new AssetLocation(Spec.Part));
            var help = new List<WorldInteraction>
            {
                new() { ActionLangCode = d + "mowerhelp-grab", MouseButton = EnumMouseButton.Right, RequireFreeHand = true },
                new() { ActionLangCode = d + "mowerhelp-height", HotKeyCode = "ctrl", MouseButton = EnumMouseButton.Right, RequireFreeHand = true },
                new() { ActionLangCode = d + (Bag > 0 ? "mowerhelp-emptybag" : "mowerhelp-pickup"), HotKeyCode = "shift", MouseButton = EnumMouseButton.Right, RequireFreeHand = true },
            };
            if (part != null && Blade < BladeMax) help.Add(new() { ActionLangCode = d + "mowerhelp-blade", MouseButton = EnumMouseButton.Right, Itemstacks = new[] { new ItemStack(part) } });
            if (sys.FullCan is { } can && sys.Config.UseFuel && FuelLitres < Spec.TankLitres * 0.97f) help.Add(new() { ActionLangCode = d + "mowerhelp-refuel", MouseButton = EnumMouseButton.Right, Itemstacks = new[] { can } });
            return help.ToArray();
        }
    }
}
