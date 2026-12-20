using System.Collections.Generic;
using Vintagestory.API.Common;

namespace OutdoorPower
{
    /// <summary>Finds spare chains, line and blades on a player.</summary>
    public static class WearPart
    {
        static IEnumerable<ItemSlot> Carried(IPlayer player)
        {
            ItemSlot off = player.Entity.LeftHandItemSlot;
            if (off != null) yield return off;
            foreach (string cls in new[] { "hotbar", "backpack" })
            {
                IInventory inv = player.InventoryManager.GetOwnInventory(cls);
                if (inv == null) continue;
                foreach (ItemSlot slot in inv) if (slot != null && slot != off) yield return slot;
            }
        }

        /// <summary>The first stack of the part the player carries.</summary>
        public static ItemSlot Find(IPlayer player, string code)
        {
            if (string.IsNullOrEmpty(code)) return null;
            var loc = new AssetLocation(code);
            foreach (ItemSlot slot in Carried(player)) if (slot.Itemstack?.Collectible.Code.Equals(loc) == true) return slot;
            return null;
        }
    }
}
