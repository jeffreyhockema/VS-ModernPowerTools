using System;
using Vintagestory.API.Common;

namespace OutdoorPower
{
    /// <summary>
    /// Repair as with armor: the damaged tool and its material in the crafting grid. Every lot of the material gives back the same
    /// share of the durability, and a stack of it is used up only as far as it is needed.
    /// </summary>
    public static class GridRepair
    {
        static bool Is(IRecipeBase recipe) => recipe?.Name?.Path.Contains("repair") == true;

        static ItemSlot Find(ItemSlot[] slots, bool tool)
        {
            foreach (ItemSlot s in slots) if (s.Itemstack is { } stack && (stack.Collectible is ItemPowerTool or ItemLawnMower) == tool) return s;
            return null;
        }

        /// <summary>Nothing to repair on a whole tool.</summary>
        public static bool Wanted(ItemStack tool, IRecipeBase recipe) => !Is(recipe) || tool.Collectible.GetRemainingDurability(tool) < tool.Collectible.GetMaxDurability(tool);

        static int Lots(ItemSlot[] slots, float share, out ItemStack tool)
        {
            tool = Find(slots, true)?.Itemstack;
            int have = Find(slots, false)?.StackSize ?? 0;
            if (tool == null || have == 0) return 0;
            float missing = 1 - tool.Collectible.GetRemainingDurability(tool) / (float)tool.Collectible.GetMaxDurability(tool);
            return Math.Clamp((int)Math.Ceiling(missing / share - 0.001f), 1, have);
        }

        /// <summary>Gives the crafted tool its durability. False: this is no repair.</summary>
        public static bool Apply(ItemSlot[] slots, ItemSlot output, IRecipeBase recipe, float share)
        {
            if (!Is(recipe) || output.Itemstack == null) return false;
            int lots = Lots(slots, share, out ItemStack tool);
            if (tool == null) return true;
            int max = tool.Collectible.GetMaxDurability(tool);
            output.Itemstack.Collectible.SetDurability(output.Itemstack, Math.Min(max, tool.Collectible.GetRemainingDurability(tool) + (int)Math.Ceiling(lots * share * max)));
            return true;
        }

        public static bool Consume(ItemSlot[] slots, IRecipeBase recipe, float share)
        {
            if (!Is(recipe)) return false;
            int lots = Lots(slots, share, out _);
            if (lots == 0) return false;
            ItemSlot tool = Find(slots, true), material = Find(slots, false);
            tool.Itemstack = null;
            tool.MarkDirty();
            material.TakeOut(lots);
            material.MarkDirty();
            return true;
        }
    }
}
