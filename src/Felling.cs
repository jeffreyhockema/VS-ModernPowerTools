using System;
using System.Collections.Generic;
using Vintagestory.API.Common;
using Vintagestory.API.Common.Entities;
using Vintagestory.API.MathTools;
using Vintagestory.API.Server;
using Vintagestory.GameContent;

namespace OutdoorPower
{
    /// <summary>
    /// Brings trees down over a moment instead of in one frame: the crown comes apart first, then the trunk from the top.
    /// Which blocks belong to a tree and how many of its leaves drop something follows the vanilla axe.
    /// </summary>
    public class Felling
    {
        const int BlocksPerTick = 45;

        class Job
        {
            public Queue<BlockPos> Blocks;
            public IServerPlayer Player;
            public bool Firewood;
            public float LeafDrops = 1, BranchyDrops = 0.8f;
            public int Delay = 1;
        }

        readonly ICoreServerAPI sapi;
        readonly List<Job> jobs = new();
        ItemAxe axe;

        public Felling(ICoreServerAPI sapi) => this.sapi = sapi;

        /// <summary>The blocks of the tree that stands on pos, top first, and how hard it is to cut through. Null: no tree.</summary>
        public Stack<BlockPos> FindTree(BlockPos pos, out float resistance)
        {
            resistance = 1;
            if (axe == null)
                foreach (Item item in sapi.World.Items) if (item is ItemAxe a) { axe = a; break; }
            Stack<BlockPos> tree = axe?.FindTree(sapi.World, pos, out int r, out _) is { Count: > 1 } t ? Got(t, r, out resistance) : null;
            return tree;
        }

        static Stack<BlockPos> Got(Stack<BlockPos> t, int r, out float resistance)
        {
            resistance = (float)Math.Max(1.0, Math.Sqrt(r / 1.45));
            return t;
        }

        /// <summary>Queues the tree for the fall. Returns the number of logs in it.</summary>
        public int Fell(Stack<BlockPos> tree, IServerPlayer player, bool firewood, int maxBlocks)
        {
            int logs = 0;
            var blocks = new Queue<BlockPos>();
            while (tree.Count > 0)
            {
                BlockPos p = tree.Pop();
                // the part nearest to the cut always goes, however large the tree
                if (tree.Count >= maxBlocks) continue;
                if (sapi.World.Claims.TestAccess(player, p, EnumBlockAccessFlags.BuildOrBreak) != EnumWorldAccessResponse.Granted) continue;
                if (sapi.World.BlockAccessor.GetBlock(p).BlockMaterial == EnumBlockMaterial.Wood) logs++;
                blocks.Enqueue(p);
            }
            if (blocks.Count > 0) jobs.Add(new Job { Blocks = blocks, Player = player, Firewood = firewood });
            return logs;
        }

        public void Tick()
        {
            for (int i = jobs.Count - 1; i >= 0; i--)
            {
                Job job = jobs[i];
                int n = Math.Max(BlocksPerTick, job.Blocks.Count / 30);
                while (n-- > 0 && job.Blocks.Count > 0) BreakOne(job, job.Blocks.Dequeue());
                if (job.Blocks.Count == 0) jobs.RemoveAt(i);
            }
        }

        void BreakOne(Job job, BlockPos pos)
        {
            IBlockAccessor ba = sapi.World.BlockAccessor;
            Block block = ba.GetBlock(pos);
            if (block.Id == 0 || block.Attributes?["treeFellingGroupCode"].AsString() == null) return; // gone since
            if (block.BlockMaterial == EnumBlockMaterial.Wood)
            {
                BreakLog(sapi.World, pos, block, job.Player, job.Firewood);
                return;
            }
            bool branchy = block.Code.Path.Contains("branchy");
            ba.BreakBlock(pos, job.Player, branchy ? job.BranchyDrops : job.LeafDrops);
            if (branchy) job.BranchyDrops = Math.Max(0.015f, job.BranchyDrops * 0.7f);
            else job.LeafDrops = Math.Max(0.03f, job.LeafDrops * 0.85f);
        }

        /// <summary>Breaks a log; with firewood set it comes out split instead of whole.</summary>
        public static void BreakLog(IWorldAccessor world, BlockPos pos, Block block, IPlayer player, bool firewood)
        {
            Item split = firewood ? FirewoodOf(world, block) : null;
            if (split == null || player?.WorldData.CurrentGameMode == EnumGameMode.Creative)
            {
                world.BlockAccessor.BreakBlock(pos, player);
                return;
            }
            world.BlockAccessor.BreakBlock(pos, player, 0);
            world.SpawnItemEntity(new ItemStack(split, 4), pos.ToVec3d().Add(0.5, 0.5, 0.5));
        }

        static Item FirewoodOf(IWorldAccessor world, Block block)
        {
            string path = block.Code.Path;
            if (block.Code.Domain != "game" && !path.StartsWith("log")) return null;
            if (!path.StartsWith("log-") && !path.StartsWith("debarkedlog-")) return null;
            bool aged = block.Variant["wood"] == "aged" || block.Variant["wood"] == "veryaged";
            return world.GetItem(new AssetLocation(aged ? "agedfirewood" : "firewood")) ?? world.GetItem(new AssetLocation("firewood"));
        }
    }
}
