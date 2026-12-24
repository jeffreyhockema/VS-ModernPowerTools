using System;
using System.Collections.Generic;
using Vintagestory.API.Common;
using Vintagestory.API.Common.Entities;
using Vintagestory.API.Config;
using Vintagestory.API.MathTools;
using Vintagestory.API.Server;
using Vintagestory.GameContent;

namespace OutdoorPower
{
    /// <summary>One player with one of the hand-held machines, on the server: engine, throttle, and what the cutter is in.</summary>
    public partial class ToolSession
    {
        readonly OutdoorPowerSystem sys;
        readonly ICoreServerAPI sapi;
        readonly IServerPlayer player;
        public readonly Engine Engine = new();

        /// <summary>Left mouse is down (told by the client).</summary>
        public bool Throttle;

        int slotNumber = -1, itemId;
        /// <summary>The slot of the tool in hand: what is owed for its fuel is taken from it when it is put away.</summary>
        ItemSlot heldSlot;
        float idle, wearDue, saveIn, hurtIn, plantDue;
        BlockPos cutting;
        float progress, needed;
        Stack<BlockPos> tree;
        IPowerTool tool;

        public ToolSession(OutdoorPowerSystem sys, ICoreServerAPI sapi, IServerPlayer player)
        {
            this.sys = sys;
            this.sapi = sapi;
            this.player = player;
        }

        double Now => sapi.World.ElapsedMilliseconds / 1000.0;
        bool Creative => player.WorldData.CurrentGameMode == EnumGameMode.Creative;

        bool Held(out IPowerTool tool, out ItemSlot slot)
        {
            slot = player.InventoryManager?.ActiveHotbarSlot;
            tool = IPowerTool.In(slot);
            return tool != null && player.Entity is { Alive: true } e && e.MountedOn == null
                && player.WorldData.CurrentGameMode is EnumGameMode.Survival or EnumGameMode.Creative;
        }

        void Pull() => Engine.Pull(Now, sys.Config.EasyStart || Creative, sapi.World.Rand);

        void Tell(string code) => player.SendIngameError("ope-" + code, Vintagestory.API.Config.Lang.GetL(player.LanguageCode, "outdoorpower:" + code));

        public void Tick(float dt)
        {
            EntityPlayer entity = player.Entity;
            if (entity == null) return;
            if (!Held(out tool, out ItemSlot slot))
            {
                if (Engine.State != EngineState.Off) Engine.Stop(Now);
                PutAway();
                Forget();
                Sync(entity);
                return;
            }
            int number = player.InventoryManager.ActiveHotbarSlotNumber;
            if (number != slotNumber || slot.Itemstack.Id != itemId)
            {
                // another tool in hand: the engine of the last one is off, and it pays for what it did
                Engine.Stop(Now);
                PutAway();
                slotNumber = number;
                itemId = slot.Itemstack.Id;
                heldSlot = slot;
                Forget();
            }

            bool throttle = Throttle && !(tool.Spec.Electric && entity.IsEyesSubmerged());
            if (!throttle) { shaped = false; toldEmpty = false; }
            if (Fuel.Empty(sapi, slot.Itemstack, player))
            {
                // out of fuel or charge: the engine dies, it will not start, and the tool stays whole
                if (Engine.State != EngineState.Off) Engine.Stop(Now);
                if (throttle && !toldEmpty) { toldEmpty = true; Tell(tool.Spec.Electric ? (Fuel.PackIn(sapi, slot.Itemstack) == null ? "error-nopack" : "error-flat") : "error-nofuel"); }
                throttle = false;
            }
            Engine.Electric = tool.Spec.Electric;
            if (Engine.Running && entity.IsEyesSubmerged()) Engine.Stop(Now);
            if (throttle && !Engine.Electric && Engine.State == EngineState.Off) Pull();

            bool worked = false;
            if (Engine.Running)
            {
                if (throttle) worked = Cut(dt, tool, slot, entity);
                else Forget();
                idle = throttle ? 0 : idle + dt;
                if (sys.Config.IdleShutoffSeconds > 0 && idle > sys.Config.IdleShutoffSeconds) Engine.Stop(Now);
            }
            else
            {
                idle = 0;
                Forget();
            }

            Engine.Tick(dt, throttle, worked);
            Settle(dt, slot);
            Sync(entity);
        }

        void Sync(EntityPlayer entity)
        {
            int v = tree != null ? EngineSync.WithFelling(Engine.Sync) : Engine.Sync;
            if (entity.WatchedAttributes.GetInt(EngineSync.Key) != v) entity.WatchedAttributes.SetInt(EngineSync.Key, v);
        }

        /// <summary>
        /// Takes the fuel used from the tank, about once a second (every change is sent to the client), or at once with now. The tool
        /// never wears.
        /// </summary>
        void Settle(float dt, ItemSlot slot, bool now = false)
        {
            if (Creative || !Fuel.Used(sapi)) { wearDue = 0; return; }
            saveIn -= dt;
            int used = (int)wearDue;
            if (used < 1 || slot.Itemstack is not { } s) return;
            int left = s.Collectible.GetRemainingDurability(s);
            if (!now && saveIn > 0 && Engine.Running && left > used) return;
            saveIn = 1;
            wearDue -= used;
            s.Collectible.SetDurability(s, Math.Max(0, left - used));
            slot.MarkDirty();
        }

        /// <summary>Fuel or charge for this much work (a log, a rock, a plant).</summary>
        void Wear(float work) => wearDue += work * tool.Spec.FuelPerWork * sys.Config.FuelUse;

        /// <summary>The press of the button that was already told the tank is empty.</summary>
        bool toldEmpty;

        /// <summary>The tool left the hand: the fuel it still owes is taken from it, if it is still in its slot.</summary>
        void PutAway()
        {
            if (heldSlot?.Itemstack is { } s && s.Id == itemId && s.Collectible is IPowerTool) Settle(0, heldSlot, true);
            wearDue = 0;
            heldSlot = null;
            slotNumber = -1;
        }

        void Forget()
        {
            cutting = null;
            tree = null;
            progress = 0;
        }

        // ---- cutting

        bool Cut(float dt, IPowerTool tool, ItemSlot slot, EntityPlayer entity)
        {
            ToolSpec spec = tool.Spec;

            BlockSelection bsel = null;
            EntitySelection esel = null;
            Vec3d eye = entity.Pos.XYZ.Add(entity.LocalEyePos);
            sapi.World.RayTraceForSelection(eye, entity.Pos.Pitch, entity.Pos.Yaw, spec.Reach, ref bsel, ref esel,
                (pos, block) => block.Id != 0 && !block.ForFluidsLayer, e => e.EntityId != entity.EntityId && e.IsInteractable && e.Alive);

            bool hurt = HurtCreature(dt, esel, entity, spec);
            if (spec.CutsPlants) return CutPlants(dt, tool, bsel) || hurt;
            if (bsel == null || esel != null)
            {
                Forget();
                return hurt;
            }
            return (spec.IsSaw ? Saw(dt, tool, bsel) : Work(dt, bsel, slot, entity)) || hurt;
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
                Source = EnumDamageSource.Player, SourceEntity = entity, CauseEntity = entity,
                Type = EnumDamageType.SlashingAttack, DamageTier = 2, KnockbackStrength = 0.3f
            }, sys.Config.CreatureDamage * share);
            Wear(1);
            return true;
        }

        bool Allowed(BlockPos pos) => sapi.World.Claims.TestAccess(player, pos, EnumBlockAccessFlags.BuildOrBreak) == EnumWorldAccessResponse.Granted;

        /// <summary>How much faster than usual the cutting goes: our setting, the world's tool speed and the miner's talent, as for the game's tools.</summary>
        float Pace(Block block) => sys.Config.SawSpeed * GlobalConstants.ToolMiningSpeedModifier
            * (block.BlockMaterial is EnumBlockMaterial.Stone or EnumBlockMaterial.Ore ? player.Entity.Stats.GetBlended("miningSpeedMul") : 1);

        bool Saw(float dt, IPowerTool tool, BlockSelection bsel)
        {
            IBlockAccessor ba = sapi.World.BlockAccessor;
            BlockPos pos = bsel.Position;
            Block block = ba.GetBlock(pos);
            bool wood = block.BlockMaterial == EnumBlockMaterial.Wood;
            bool leaves = block.BlockMaterial is EnumBlockMaterial.Leaves or EnumBlockMaterial.Plant;
            if (!wood && !leaves)
            {
                Forget();
                return false;
            }
            if (!Allowed(pos))
            {
                if (cutting == null || !cutting.Equals(pos)) { Tell("error-claimed"); cutting = pos.Copy(); }
                return false;
            }

            if (cutting == null || !cutting.Equals(pos) || needed <= 0)
            {
                Forget();
                cutting = pos.Copy();
                needed = tool.Spec.CutSeconds * GameMath.Clamp(block.GetResistance(ba, pos) / 2.5f, 0.2f, 6f);
                if (leaves) needed = 0.06f;
                else if (tool.Spec.ToolKind == ToolKind.Chainsaw && (tree = sys.Felling.FindTree(pos, out float resistance)) != null)
                    needed = GameMath.Min(tool.Spec.CutSeconds * (1.2f + 0.35f * resistance), tool.Spec.CutSeconds * 9);
            }

            float step = dt * Pace(block);
            progress += step;
            if (progress < needed)
            {
                // the cracks in the block, at the pace of the cut; held short of the end, the block itself breaks here on the server
                if (!leaves) ba.DamageBlock(pos, bsel.Face, step / needed * block.GetResistance(ba, pos) * 0.95f);
                return true;
            }

            if (leaves) SweepLeaves(pos, tool);
            else if (tree != null)
            {
                int logs = sys.Felling.Fell(tree, player, sys.Config.MaxTreeBlocks);
                Wear(logs);
                sapi.World.PlaySoundAt(new AssetLocation("sounds/effect/treefell"), pos.X + 0.5, pos.InternalY + 0.5, pos.Z + 0.5, null, false, 32, GameMath.Clamp(logs / 25f, 0.3f, 1f));
            }
            else
            {
                ba.BreakBlock(pos, player);
                Wear(1);
            }
            Forget();
            needed = 0;
            return true;
        }

        /// <summary>The bar goes through foliage in one sweep.</summary>
        void SweepLeaves(BlockPos at, IPowerTool tool)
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

        bool CutPlants(float dt, IPowerTool tool, BlockSelection bsel)
        {
            if (bsel == null) return false;
            IBlockAccessor ba = sapi.World.BlockAccessor;

            ToolSpec spec = tool.Spec;
            // the line leaves a lawn behind, the blade bare ground
            bool clear = spec.ToolKind == ToolKind.BrushCutter;
            CutClass cls = clear ? CutClass.Brush : CutClass.Soft;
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

            plantDue += dt / Math.Max(0.01f, spec.CutSeconds);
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
