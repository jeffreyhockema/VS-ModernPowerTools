using System.Text;
using Vintagestory.API.Client;
using Vintagestory.API.Common;
using Vintagestory.API.Config;

namespace OutdoorPower
{
    /// <summary>
    /// A slide-on battery pack. Its durability is its charge: it never wears, never breaks, and is filled again on a charger
    /// (ours, or one of Electrical Progressive's, which charges any item marked "chargable").
    /// </summary>
    public class ItemBatteryPack : Item
    {
        ToolMeshes meshes;

        public override void OnLoaded(ICoreAPI api)
        {
            base.OnLoaded(api);
            if (api is ICoreClientAPI capi) meshes = new ToolMeshes(capi, this, Code.Path);
        }

        public override void OnUnloaded(ICoreAPI api) { meshes?.Dispose(); base.OnUnloaded(api); }

        /// <summary>How many of the four lights are lit: one for any charge left, all four when full.</summary>
        public static int Lights(ItemStack s)
        {
            int max = s.Collectible.GetMaxDurability(s), left = s.Collectible.GetRemainingDurability(s);
            return max <= 0 || left <= 0 ? 0 : System.Math.Clamp((int)System.Math.Ceiling(4.0 * left / max), 1, 4);
        }

        public override void OnBeforeRender(ICoreClientAPI capi, ItemStack itemstack, EnumItemRenderTarget target, ref ItemRenderInfo renderinfo)
        {
            base.OnBeforeRender(capi, itemstack, target, ref renderinfo);
            int lit = Lights(itemstack);
            if (lit > 0 && meshes?.Get(new ToolFrame { Charge = lit }) is { } m) renderinfo.ModelRef = m;
        }

        /// <summary>A full pack carries no number, which Electrical Progressive's charger would read as empty: write it down.</summary>
        public override void OnModifiedInInventorySlot(IWorldAccessor world, ItemSlot slot, ItemStack extractedStack = null)
        {
            base.OnModifiedInInventorySlot(world, slot, extractedStack);
            if (world.Side == EnumAppSide.Server && slot.Itemstack is { } s && !s.Attributes.HasAttribute("durability")) SetDurability(s, GetMaxDurability(s));
        }

        public override void DamageItem(IWorldAccessor world, Vintagestory.API.Common.Entities.Entity byEntity, ItemSlot itemSlot, int amount = 1, bool destroyOnZeroDurability = true)
        {
            if (itemSlot.Itemstack == null) return;
            SetDurability(itemSlot.Itemstack, System.Math.Max(0, GetRemainingDurability(itemSlot.Itemstack) - amount));
            itemSlot.MarkDirty();
        }

        public override void GetHeldItemInfo(ItemSlot inSlot, StringBuilder dsc, IWorldAccessor world, bool withDebugInfo)
        {
            base.GetHeldItemInfo(inSlot, dsc, world, withDebugInfo);
            ItemStack s = inSlot.Itemstack;
            string line = Lang.Get("Durability: {0} / {1}", GetRemainingDurability(s), GetMaxDurability(s));
            dsc.Replace(line, Lang.Get("outdoorpower:info-charge", (int)System.Math.Round(100.0 * GetRemainingDurability(s) / System.Math.Max(1, GetMaxDurability(s)))));
        }
    }
}
