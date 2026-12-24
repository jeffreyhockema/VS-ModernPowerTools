using System;
using Vintagestory.API.Client;
using Vintagestory.API.Common;
using Vintagestory.API.Common.Entities;
using Vintagestory.API.MathTools;
using Vintagestory.API.Util;

namespace OutdoorPower
{
    /// <summary>Anything that runs on a battery pack swapped in the crafting grid (Fuel.cs), besides the cordless tools.</summary>
    public interface IBatteryPowered { }

    /// <summary>
    /// An LED flashlight on a battery pack. Right click switches it; while it is on and charged it lights up the holder (in either
    /// hand) and drains the pack by game time.
    /// </summary>
    public class ItemFlashlight : Item, IBatteryPowered
    {
        public const string OnAttr = "opeOn";
        /// <summary>Charge points a game hour takes: a large pack lasts about twenty game hours.</summary>
        public const float ChargePerHour = 50;
        byte[] light;
        ToolMeshes meshes;

        public override void OnLoaded(ICoreAPI api)
        {
            base.OnLoaded(api);
            light = Attributes?["lightHsvOn"].AsArray<byte>() ?? new byte[] { 7, 2, 18 };
            if (api is ICoreClientAPI capi) meshes = new ToolMeshes(capi, this, "flashlight");
        }

        public override void OnUnloaded(ICoreAPI api) { meshes?.Dispose(); base.OnUnloaded(api); }

        /// <summary>The lamp lit and the pack that is fitted; without a pack it shows the small one.</summary>
        public override void OnBeforeRender(ICoreClientAPI capi, ItemStack itemstack, EnumItemRenderTarget target, ref ItemRenderInfo renderinfo)
        {
            base.OnBeforeRender(capi, itemstack, target, ref renderinfo);
            var f = new ToolFrame { LightOn = IsOn(capi, itemstack), PackLarge = Fuel.PackIn(capi, itemstack)?.Code.Path.Contains("large") == true };
            if (f.Key != 0 && meshes?.Get(f) is { } m) renderinfo.ModelRef = m;
        }

        public static bool IsOn(ICoreAPI api, ItemStack stack) => stack?.Attributes.GetBool(OnAttr) == true
            && (!Fuel.Used(api) || stack.Collectible.GetRemainingDurability(stack) > 0);

        public override byte[] GetLightHsv(IBlockAccessor blockAccessor, BlockPos pos, ItemStack stack = null) =>
            stack != null && IsOn(api, stack) ? light : base.GetLightHsv(blockAccessor, pos, stack);

        public override void OnHeldInteractStart(ItemSlot slot, EntityAgent byEntity, BlockSelection blockSel, EntitySelection entitySel, bool firstEvent, ref EnumHandHandling handling)
        {
            if (!firstEvent) return;
            handling = EnumHandHandling.PreventDefault;
            ItemStack s = slot.Itemstack;
            s.Attributes.SetBool(OnAttr, !s.Attributes.GetBool(OnAttr));
            slot.MarkDirty();
            byEntity.World.PlaySoundAt(new AssetLocation("outdoorpower", "sounds/common/click"), byEntity, (byEntity as EntityPlayer)?.Player, true, 8);
        }

        /// <summary>Server, about once a second, for each hand: drains the pack while the light is on.</summary>
        public static void Drain(ICoreAPI api, ItemSlot slot, float hours, IPlayer player)
        {
            if (slot?.Itemstack is not { Collectible: ItemFlashlight } s || !IsOn(api, s) || !Fuel.Used(api) || player.WorldData.CurrentGameMode == EnumGameMode.Creative) return;
            OutdoorPowerSystem sys = OutdoorPowerSystem.Of(api);
            int used = Fuel.Points(api.World.Rand, ChargePerHour * hours * sys.Config.FuelUse);
            if (used <= 0) return;
            s.Collectible.SetDurability(s, Math.Max(0, s.Collectible.GetRemainingDurability(s) - used));
            slot.MarkDirty();
        }

        // ---- the pack (Fuel.cs)

        public override int GetMaxDurability(ItemStack itemstack) => Fuel.MaxFor(api, itemstack, base.GetMaxDurability(itemstack));

        public override int GetRemainingDurability(ItemStack itemstack) =>
            Fuel.PackIn(api, itemstack) == null ? 0 : Math.Min(base.GetRemainingDurability(itemstack), GetMaxDurability(itemstack));

        public override void DamageItem(IWorldAccessor world, Entity byEntity, ItemSlot itemSlot, int amount = 1, bool destroyOnZeroDurability = true) { }

        public override bool MatchesForCrafting(ItemStack inputStack, IRecipeBase recipe, IRecipeIngredient ingredient) =>
            Fuel.Wanted(api, inputStack, recipe) && base.MatchesForCrafting(inputStack, recipe, ingredient);

        public override void OnCreatedByCrafting(ItemSlot[] allInputSlots, ItemSlot outputSlot, IRecipeBase byRecipe)
        {
            if (Fuel.Apply(api, allInputSlots, outputSlot, byRecipe)) return;
            base.OnCreatedByCrafting(allInputSlots, outputSlot, byRecipe);
            outputSlot.Itemstack?.Attributes.RemoveAttribute(Fuel.PackAttr);
        }

        public override bool ConsumeCraftingIngredients(ItemSlot[] slots, ItemSlot outputSlot, IRecipeBase matchingRecipe) =>
            Fuel.Consume(api, slots, matchingRecipe) || base.ConsumeCraftingIngredients(slots, outputSlot, matchingRecipe);

        public override void GetHeldItemInfo(ItemSlot inSlot, System.Text.StringBuilder dsc, IWorldAccessor world, bool withDebugInfo)
        {
            base.GetHeldItemInfo(inSlot, dsc, world, withDebugInfo);
            Fuel.Describe(api, inSlot.Itemstack, dsc);
        }

        public override WorldInteraction[] GetHeldInteractionHelp(ItemSlot inSlot) =>
            new WorldInteraction[] { new() { ActionLangCode = "outdoorpower:heldhelp-flashlight", MouseButton = EnumMouseButton.Right } }.Append(base.GetHeldInteractionHelp(inSlot));
    }
}
