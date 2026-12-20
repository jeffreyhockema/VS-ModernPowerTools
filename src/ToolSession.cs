using System;
using System.Collections.Generic;
using Vintagestory.API.Common;
using Vintagestory.API.Common.Entities;
using Vintagestory.API.MathTools;
using Vintagestory.API.Server;
using Vintagestory.GameContent;

namespace OutdoorPower
{
    /// <summary>One player with one of the hand-held machines, on the server: engine, throttle, and what the cutter is in.</summary>
    public class ToolSession
    {
        readonly OutdoorPowerSystem sys;
        readonly ICoreServerAPI sapi;
        readonly IServerPlayer player;
        public readonly Engine Engine = new();

        /// <summary>Left mouse is down (told by the client).</summary>
        public bool Throttle;

        int slotNumber = -1, itemId;
        float idle, wearDue, fuelDue, saveIn, hurtIn, plantDue;
        BlockPos cutting;
        float progress, needed;
        Stack<BlockPos> tree;
        bool warnedDull, warnedEmpty;

        public ToolSession(OutdoorPowerSystem sys, ICoreServerAPI sapi, IServerPlayer player)
        {
            this.sys = sys;
            this.sapi = sapi;
            this.player = player;
        }

        double Now => sapi.World.ElapsedMilliseconds / 1000.0;
        bool Creative => player.WorldData.CurrentGameMode == EnumGameMode.Creative;

        bool HasFuel(ItemPowerTool tool, ItemSlot slot) => Creative || !sys.Config.UseFuel || tool.GetFuel(slot.Itemstack) - fuelDue > 0.0001f;

        /// <summary>The engine key: start a stopped engine, stop a running one.</summary>
        public void ToggleEngine()
        {
            if (Engine.Running) Engine.Stop(Now);
            else if (Held(out ItemPowerTool tool, out ItemSlot slot)) Pull(tool, slot);
        }

        public void Stop() => Engine.Stop(Now);

        bool Held(out ItemPowerTool tool, out ItemSlot slot)
        {
            slot = player.InventoryManager?.ActiveHotbarSlot;
            tool = slot?.Itemstack?.Collectible as ItemPowerTool;
            return tool != null && player.Entity is { Alive: true } e && e.MountedOn == null
                && player.WorldData.CurrentGameMode is EnumGameMode.Survival or EnumGameMode.Creative && tool != null;
        }

        void Pull(ItemPowerTool tool, ItemSlot slot)
        {
            bool fuel = HasFuel(tool, slot);
            if (!Engine.Pull(Now, fuel, sys.Config.EasyStart || Creative, sapi.World.Rand)) return;
            if (!fuel && !warnedEmpty) Tell("error-outoffuel");
            warnedEmpty = !fuel;
        }

        void Tell(string code) => player.SendIngameError("ope-" + code, Vintagestory.API.Config.Lang.GetL(player.LanguageCode, "outdoorpower:" + code));

        public void Tick(float dt)
        {
            EntityPlayer entity = player.Entity;
            if (entity == null) return;
            if (!Held(out ItemPowerTool tool, out ItemSlot slot))
            {
                if (Engine.State != EngineState.Off) Engine.Stop(Now);
                slotNumber = -1;
                Forget();
                Sync(entity);
                return;
            }
            int number = player.InventoryManager.ActiveHotbarSlotNumber;
            if (number != slotNumber || slot.Itemstack.Id != itemId)
            {
                // another tool in hand: the engine of the last one is off
                Engine.Stop(Now);
                slotNumber = number;
                itemId = slot.Itemstack.Id;
                fuelDue = wearDue = 0;
                warnedDull = warnedEmpty = false;
                Forget();
            }

            if (Engine.Running && entity.IsEyesSubmerged()) Engine.Stop(Now);
            if (Throttle && Engine.State == EngineState.Off) Pull(tool, slot);

            bool worked = false;
            if (Engine.Running)
            {
                if (Throttle) worked = Cut(dt, tool, slot, entity);
                else Forget();
                idle = Throttle ? 0 : idle + dt;
                if (sys.Config.IdleShutoffSeconds > 0 && idle > sys.Config.IdleShutoffSeconds) Engine.Stop(Now);
            }
            else idle = 0;

            Engine.Tick(dt, Throttle, worked, tool.Spec);
            Settle(dt, tool, slot);
            Sync(entity);
        }

        void Sync(EntityPlayer entity)
        {
            int v = Engine.Sync;
            if (entity.WatchedAttributes.GetInt(EngineSync.Key) != v) entity.WatchedAttributes.SetInt(EngineSync.Key, v);
        }

        /// <summary>Books fuel and wear. The stack goes to the client about once a second, not every tick.</summary>
        void Settle(float dt, ItemPowerTool tool, ItemSlot slot)
        {
            if (Creative) { Engine.TakeBurned(); wearDue = fuelDue = 0; return; }
            fuelDue += sys.Config.UseFuel ? Engine.TakeBurned() * sys.Config.FuelUse : 0;
            if (!sys.Config.UseFuel) Engine.TakeBurned();
            if (Engine.Running && !HasFuel(tool, slot))
            {
                Engine.Stop(Now);
                Tell("error-outoffuel");
            }
            saveIn -= dt;
            if (saveIn > 0 && Engine.Running) return;
            if (fuelDue <= 0 && wearDue < 1) return;
            saveIn = 1;
            if (fuelDue > 0)
            {
                tool.SetFuel(slot.Itemstack, tool.GetFuel(slot.Itemstack) - fuelDue);
                fuelDue = 0;
            }
            int wear = (int)wearDue;
            if (wear > 0)
            {
                wearDue -= wear;
                tool.DamageItem(sapi.World, player.Entity, slot, wear);
            }
            slot.MarkDirty();
        }

        void Wear(float amount) => wearDue += amount * sys.Config.Wear;

        void Forget()
        {
            cutting = null;
            tree = null;
            progress = 0;
        }

        // ---- cutting

        bool Cut(float dt, ItemPowerTool tool, ItemSlot slot, EntityPlayer entity)
        {
            ToolSpec spec = tool.Spec;
            bool dull = !Creative && (tool.IsDull(slot.Itemstack) || tool.GetRemainingDurability(slot.Itemstack) <= wearDue);
            if (dull && !warnedDull) { Tell("error-dull-" + spec.Model); warnedDull = true; }
            else if (!dull) warnedDull = false;

            BlockSelection bsel = null;
            EntitySelection esel = null;
            Vec3d eye = entity.Pos.XYZ.Add(entity.LocalEyePos);
            sapi.World.RayTraceForSelection(eye, entity.Pos.Pitch, entity.Pos.Yaw, spec.Reach, ref bsel, ref esel,
                (pos, block) => block.Id != 0 && !block.ForFluidsLayer, e => e.EntityId != entity.EntityId && e.IsInteractable && e.Alive);

            bool hurt = HurtCreature(dt, esel, entity, spec);
            if (!spec.IsSaw) return CutPlants(dt, tool, slot, entity, eye, bsel, dull) || hurt;
            return (bsel != null && esel == null && Saw(dt, tool, slot, bsel, dull)) || hurt;
        }

        bool HurtCreature(float dt, EntitySelection esel, EntityPlayer entity, ToolSpec spec)
        {
            hurtIn -= dt;
            if (esel?.Entity is not EntityAgent victim || sys.Config.CreatureDamage <= 0) return false;
            if (spec.ToolKind != ToolKind.PoleSaw && esel.Position.DistanceTo(entity.Pos.XYZ) > 3.2) return false;
            bool isPlayer = victim is EntityPlayer;
            if (isPlayer && (!sapi.Server.Config.AllowPvP || !player.HasPrivilege(Privilege.attackplayers))) return false;
            if (!isPlayer && !player.HasPrivilege(Privilege.attackcreatures)) return false;
            if (hurtIn > 0) return true;
            hurtIn = 0.5f;
            float share = spec.ToolKind == ToolKind.Trimmer ? 0.2f : 1f;
            victim.ReceiveDamage(new DamageSource
            {
                Source = isPlayer ? EnumDamageSource.Player : EnumDamageSource.Player, SourceEntity = entity, CauseEntity = entity,
                Type = EnumDamageType.SlashingAttack, DamageTier = 2, KnockbackStrength = 0.3f
            }, sys.Config.CreatureDamage * share);
            Wear(1);
            return true;
        }

        bool Allowed(BlockPos pos) => sapi.World.Claims.TestAccess(player, pos, EnumBlockAccessFlags.BuildOrBreak) == EnumWorldAccessResponse.Granted;

        static bool IsHard(Block b) => b.BlockMaterial is EnumBlockMaterial.Stone or EnumBlockMaterial.Ore or EnumBlockMaterial.Metal or EnumBlockMaterial.Brick or EnumBlockMaterial.Ceramic;

        bool Saw(float dt, ItemPowerTool tool, ItemSlot slot, BlockSelection bsel, bool dull)
        {
            IBlockAccessor ba = sapi.World.BlockAccessor;
            BlockPos pos = bsel.Position;
            Block block = ba.GetBlock(pos);
            bool wood = block.BlockMaterial == EnumBlockMaterial.Wood;
            bool leaves = block.BlockMaterial is EnumBlockMaterial.Leaves or EnumBlockMaterial.Plant;
            if (!wood && !leaves)
            {
                if (IsHard(block)) Wear(dt * 4);   // sparks (drawn by the clients) and a chain that will not last
                Forget();
                return false;
            }
            if (!Allowed(pos))
            {
                if (cutting == null || !cutting.Equals(pos)) { Tell("error-claimed"); cutting = pos.Copy(); }
                return false;
            }

            string mode = tool.Mode(slot.Itemstack);
            if (cutting == null || !cutting.Equals(pos) || needed <= 0)
            {
                Forget();
                cutting = pos.Copy();
                needed = tool.Spec.CutSeconds * GameMath.Clamp(block.GetResistance(ba, pos) / 2.5f, 0.2f, 6f);
                if (leaves) needed = 0.06f;
                else if (mode == "fell" && (tree = sys.Felling.FindTree(pos, out float resistance)) != null)
                    needed = GameMath.Min(tool.Spec.CutSeconds * (1.2f + 0.35f * resistance), tool.Spec.CutSeconds * 9);
            }

            progress += dt * sys.Config.SawSpeed * (dull ? 0.2f : 1f) * (Creative ? 4 : 1);
            if (progress < needed)
            {
                // the cracks in the block; held short of the end, the block itself breaks here on the server
                if (!leaves) ba.DamageBlock(pos, bsel.Face, dt / needed * block.GetResistance(ba, pos) * 0.95f);
                return true;
            }

            if (leaves) SweepLeaves(pos, tool);
            else if (tree != null)
            {
                int logs = sys.Felling.Fell(tree, player, false, sys.Config.MaxTreeBlocks);
                Wear(logs);
                sapi.World.PlaySoundAt(new AssetLocation("sounds/effect/treefell"), pos.X + 0.5, pos.InternalY + 0.5, pos.Z + 0.5, null, false, 32, GameMath.Clamp(logs / 25f, 0.3f, 1f));
            }
            else
            {
                Felling.BreakLog(sapi.World, pos, block, player, mode == "firewood");
                Wear(1);
            }
            Forget();
            needed = 0;
            return true;
        }

        /// <summary>The bar goes through foliage in one sweep.</summary>
        void SweepLeaves(BlockPos at, ItemPowerTool tool)
        {
            IBlockAccessor ba = sapi.World.BlockAccessor;
            int r = tool.Spec.ToolKind == ToolKind.PoleSaw ? 1 : 0;
            for (int x = -r; x <= r; x++) for (int y = -r; y <= r; y++) for (int z = -r; z <= r; z++)
            {
                BlockPos p = at.AddCopy(x, y, z);
                bool center = x == 0 && y == 0 && z == 0;
                EnumBlockMaterial m = ba.GetBlock(p).BlockMaterial;
                if ((center || m == EnumBlockMaterial.Leaves) && Allowed(p)) ba.BreakBlock(p, player);
            }
            Wear(0.1f);
        }

        readonly List<(double dist, BlockPos pos)> swath = new();

        bool CutPlants(float dt, ItemPowerTool tool, ItemSlot slot, EntityPlayer entity, Vec3d eye, BlockSelection bsel, bool dull)
        {
            if (bsel == null) return false;
            IBlockAccessor ba = sapi.World.BlockAccessor;
            if (IsHard(ba.GetBlock(bsel.Position))) Wear(dt * 1.5f);
            if (dull) return false;

            ToolSpec spec = tool.Spec;
            CutClass cls = spec.ToolKind == ToolKind.BrushCutter ? CutClass.Brush : CutClass.Soft;
            bool clear = tool.Mode(slot.Itemstack) == "clear";
            Vec3d hit = bsel.Position.ToVec3d().Add(bsel.HitPosition);

            swath.Clear();
            int r = (int)Math.Ceiling(spec.CutRadius);
            BlockPos c = bsel.Position, p = c.Copy();
            for (int x = -r; x <= r; x++) for (int y = -1; y <= 1; y++) for (int z = -r; z <= r; z++)
            {
                p.Set(c.X + x, c.Y + y, c.Z + z);
                double dx = p.X + 0.5 - hit.X, dz = p.Z + 0.5 - hit.Z, d = dx * dx + dz * dz;
                bool aimed = x == 0 && y == 0 && z == 0;
                if (!aimed && d > spec.CutRadius * spec.CutRadius || !Plants.CanCut(ba.GetBlock(p), cls, clear)) continue;
                swath.Add((aimed ? -1 : d + Math.Abs(y) * 0.5, p.Copy()));
            }
            if (swath.Count == 0) { plantDue = 0; return false; }
            swath.Sort((a, b) => a.dist.CompareTo(b.dist));

            plantDue += dt / Math.Max(0.01f, spec.CutSeconds) * (Creative ? 3 : 1);
            foreach ((double _, BlockPos pos) in swath)
            {
                if (plantDue < 1) break;
                if (!Allowed(pos)) continue;
                plantDue--;
                Block block = ba.GetBlock(pos);
                if (!Plants.CanCut(block, cls, clear)) continue;   // went down with its lower half
                Plants.Cut(sapi.World, pos, block, player, clear, spec.DropShare);
                Wear(Plants.IsGrass(block) ? 0.5f : 1f);
            }
            plantDue = Math.Min(plantDue, 1);
            return true;
        }
    }
}
