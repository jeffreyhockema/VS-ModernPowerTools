using System;
using System.Collections.Generic;
using Vintagestory.API.Common;
using Vintagestory.GameContent;

namespace OutdoorPower
{
    /// <summary>Finds fuel and wear parts on a player. Fuel is any liquid whose item carries the attribute opeFuel.</summary>
    public static class Fuel
    {
        public static bool IsFuel(ItemStack liquid) => liquid?.ItemAttributes?["opeFuel"].AsBool() == true;

        /// <summary>Litres of fuel in a container stack (one container of it).</summary>
        public static float In(ItemStack container) =>
            container?.Collectible is BlockLiquidContainerBase c && IsFuel(c.GetContent(container)) ? c.GetCurrentLitres(container) : 0;

        static IEnumerable<ItemSlot> Carried(IPlayer player)
        {
            ItemSlot active = player.InventoryManager.ActiveHotbarSlot;
            if (active != null) yield return active;
            ItemSlot off = player.Entity.LeftHandItemSlot;
            if (off != null) yield return off;
            foreach (string cls in new[] { "hotbar", "backpack" })
            {
                IInventory inv = player.InventoryManager.GetOwnInventory(cls);
                if (inv == null) continue;
                foreach (ItemSlot slot in inv) if (slot != null && slot != active && slot != off) yield return slot;
            }
        }

        /// <summary>The first container with fuel the player carries.</summary>
        public static ItemSlot FindCan(IPlayer player)
        {
            foreach (ItemSlot slot in Carried(player)) if (slot.StackSize == 1 && In(slot.Itemstack) > 0) return slot;
            return null;
        }

        /// <summary>The first stack of the given wear part the player carries.</summary>
        public static ItemSlot FindPart(IPlayer player, string code)
        {
            if (string.IsNullOrEmpty(code)) return null;
            var loc = new AssetLocation(code);
            foreach (ItemSlot slot in Carried(player)) if (slot.Itemstack?.Collectible.Code.Equals(loc) == true) return slot;
            return null;
        }

        /// <summary>Pours up to the given litres out of the container; returns the litres that came.</summary>
        public static float Take(ItemSlot can, float litres)
        {
            if (litres <= 0 || can?.Itemstack?.Collectible is not BlockLiquidContainerBase c) return 0;
            ItemStack content = c.GetContent(can.Itemstack);
            WaterTightContainableProps props = c.GetContentProps(can.Itemstack);
            if (!IsFuel(content) || props == null) return 0;
            int items = Math.Min(content.StackSize, (int)Math.Ceiling(litres * props.ItemsPerLitre));
            c.TryTakeContent(can.Itemstack, items);
            can.MarkDirty();
            return items / props.ItemsPerLitre;
        }
    }
}
