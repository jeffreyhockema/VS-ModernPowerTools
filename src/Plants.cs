using Vintagestory.API.Common;
using Vintagestory.API.MathTools;
using Vintagestory.API.Util;
using Vintagestory.GameContent;

namespace OutdoorPower
{
    /// <summary>How much a spinning cutter takes on. Each class includes the ones before it.</summary>
    public enum CutClass
    {
        /// <summary>Tall grass only (mower).</summary>
        Grass,
        /// <summary>Soft plants without a solid stem: flowers, ferns, herbs, fallen leaves.</summary>
        Soft,
        /// <summary>Reeds, bushes, saplings, vines, leaves and ripe crops.</summary>
        Brush
    }

    /// <summary>What the trimmers and the mower cut, and what is left afterwards.</summary>
    public static class Plants
    {
        // Never touched, whatever the material says. Crops are handled separately.
        static readonly string[] spared = { "mushroom*", "pumpkin*", "waterlily*", "aquatic*", "seaweed*", "seagrass*", "hay*", "lichen*", "rafflesia*", "fruittree*", "bambooleaves*", "flowerpot*", "planter*" };
        static readonly string[] brush = { "tallplant-*-normal-*", "fruitingbush*", "sapling*", "wildvine*", "hanginglichen*", "leaves*", "treeseed*", "loosestick*" };

        static bool Matches(string[] paths, AssetLocation code)
        {
            foreach (string p in paths) if (WildcardUtil.Match(p, code.Path)) return true;
            return false;
        }

        public static bool IsGrass(Block block) => block.Variant.ContainsKey("tallgrass");
        static bool IsStubble(Block block) => block.Variant["tallgrass"] == "eaten";

        static bool IsCrop(Block block) => block is BlockCrop || block.CropProps != null;

        /// <summary>Would a cutter of this class cut the block? clear: also grass that is already short.</summary>
        public static bool CanCut(Block block, CutClass cls, bool clear)
        {
            if (block.Id == 0 || block.Code == null) return false;
            if (IsGrass(block)) return clear || !IsStubble(block);
            if (cls == CutClass.Grass || Matches(spared, block.Code)) return false;
            if (block.Code.PathStartsWith("deadcrop")) return true;
            if (IsCrop(block))
                return cls == CutClass.Brush && block is BlockCrop crop && crop.CropProps != null && crop.CurrentCropStage >= crop.CropProps.GrowthStages;
            if (Matches(brush, block.Code)) return cls == CutClass.Brush;
            if (block.Code.PathStartsWith("fallenleaves")) return true;
            if (block.BlockMaterial != EnumBlockMaterial.Plant || block.ForFluidsLayer || block.EntityClass != null) return false;
            return block.CollisionBoxes == null || block.CollisionBoxes.Length == 0;
        }

        /// <summary>
        /// Cuts one plant. Grass is left as stubble that grows back unless clear is set; everything else is removed.
        /// player's held tool decides the drops, as with vanilla tools.
        /// </summary>
        public static void Cut(IWorldAccessor world, BlockPos pos, Block block, IPlayer player, bool clear, float dropShare)
        {
            IBlockAccessor ba = world.BlockAccessor;
            if (!clear && IsGrass(block))
            {
                float share = dropShare >= 1 || world.Rand.NextDouble() < dropShare ? 1 : 0;
                ba.BreakBlock(pos, player, share);
                SetStubble(world, pos, block, "eaten");
                return;
            }
            ba.BreakBlock(pos, player, IsCrop(block) ? 1 : dropShare);
        }

        /// <summary>Mows a tall grass block down to the given length without dropping anything. False when it is short already.</summary>
        public static bool Mow(IWorldAccessor world, BlockPos pos, Block block, string length)
        {
            if (!IsGrass(block) || Height(block.Variant["tallgrass"]) <= Height(length)) return false;
            return SetStubble(world, pos, block, length);
        }

        static bool SetStubble(IWorldAccessor world, BlockPos pos, Block was, string length)
        {
            Block cut = world.GetBlock(was.CodeWithVariant("tallgrass", length));
            if (cut == null) return false;
            world.BlockAccessor.SetBlock(cut.Id, pos);
            // grow back to what it was, as after a vanilla scythe
            if (world.BlockAccessor.GetBlockEntity(pos) is BlockEntityTransient be && !IsStubble(was))
                be.ConvertToOverride = was.Code.ToShortString();
            return true;
        }

        static int Height(string length) => length switch
        {
            "eaten" => 0, "veryshort" => 1, "short" => 2, "mediumshort" => 3, "medium" => 4, "tall" => 5, "verytall" => 6, _ => 4
        };
    }
}
