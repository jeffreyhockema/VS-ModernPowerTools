using Vintagestory.API.Client;
using Vintagestory.API.Common;
using Vintagestory.API.Common.Entities;
using Vintagestory.API.Util;

namespace OutdoorPower
{
    /// <summary>
    /// The hand-held machines, except for the angle grinder (<see cref="ItemAngleGrinder"/>). The item holds the poses, its picture in the
    /// hand and the fuel. The engine and the cutting run on the server in <see cref="ToolSession"/>.
    /// </summary>
    public class ItemPowerTool : Item, IPowerTool, IHeldHandAnimOverrider
    {
        public ToolSpec Spec { get; private set; }
        ToolMeshes meshes;
        public ModelInfo Model => meshes.Info;

        public override void OnLoaded(ICoreAPI api)
        {
            base.OnLoaded(api);
            Spec = ToolSpec.Of(this);
            if (api is ICoreClientAPI capi) meshes = new ToolMeshes(capi, this, Spec.Model);
        }

        public override void OnUnloaded(ICoreAPI api)
        {
            meshes?.Dispose();
            base.OnUnloaded(api);
        }

        // ---- fuel and battery packs in the crafting grid

        public override bool MatchesForCrafting(ItemStack inputStack, IRecipeBase recipe, IRecipeIngredient ingredient) =>
            Fuel.Wanted(api, inputStack, recipe) && base.MatchesForCrafting(inputStack, recipe, ingredient);

        public override void OnCreatedByCrafting(ItemSlot[] allInputSlots, ItemSlot outputSlot, IRecipeBase byRecipe)
        {
            if (Fuel.Apply(api, allInputSlots, outputSlot, byRecipe)) return;
            base.OnCreatedByCrafting(allInputSlots, outputSlot, byRecipe);
            // a new cordless tool comes without a pack
            if (Spec.Electric && outputSlot.Itemstack is { } made) made.Attributes.RemoveAttribute(Fuel.PackAttr);
        }

        public override bool ConsumeCraftingIngredients(ItemSlot[] slots, ItemSlot outputSlot, IRecipeBase matchingRecipe) =>
            Fuel.Consume(api, slots, matchingRecipe) || base.ConsumeCraftingIngredients(slots, outputSlot, matchingRecipe);

        // ---- fuel or charge in the durability (Fuel.cs): never worn, never broken

        public override int GetMaxDurability(ItemStack itemstack) => Spec.Electric ? Fuel.MaxFor(api, itemstack, base.GetMaxDurability(itemstack)) : base.GetMaxDurability(itemstack);

        public override int GetRemainingDurability(ItemStack itemstack) =>
            Spec.Electric && Fuel.PackIn(api, itemstack) == null ? 0 : System.Math.Min(base.GetRemainingDurability(itemstack), GetMaxDurability(itemstack));

        /// <summary>What the game books by itself (the circular saw as a saw in the grid, taking a cart apart): charge or fuel, never wear,
        /// and nothing in creative or with fuel switched off.</summary>
        public override void DamageItem(IWorldAccessor world, Entity byEntity, ItemSlot itemSlot, int amount = 1, bool destroyOnZeroDurability = true)
        {
            if (itemSlot.Itemstack is not { } s || (byEntity as EntityPlayer)?.Player?.WorldData.CurrentGameMode == EnumGameMode.Creative) return;
            int used = Fuel.Points(world.Rand, amount * OutdoorPowerSystem.Of(api).Config.FuelUse);
            if (used <= 0) return;
            SetDurability(s, System.Math.Max(0, GetRemainingDurability(s) - used));
            itemSlot.MarkDirty();
        }

        public override void GetHeldItemInfo(ItemSlot inSlot, System.Text.StringBuilder dsc, IWorldAccessor world, bool withDebugInfo)
        {
            base.GetHeldItemInfo(inSlot, dsc, world, withDebugInfo);
            Fuel.Describe(api, inSlot.Itemstack, dsc);
        }

        // ---- right click on a cart or the like (EntityDeconstructTool of the circular and reciprocating saw)

        /// <summary>The game's own seconds for taking an entity apart (CollectibleBehaviorEntityDeconstructTool).</summary>
        const float DeconstructSeconds = 6;

        static bool Deconstructible(EntitySelection sel) => sel?.Entity?.Properties.Attributes?.IsTrue("deconstructible") == true;

        /// <summary>An empty tool does not take things apart.</summary>
        public override void OnHeldInteractStart(ItemSlot slot, EntityAgent byEntity, BlockSelection blockSel, EntitySelection entitySel, bool firstEvent, ref EnumHandHandling handling)
        {
            if (Deconstructible(entitySel) && byEntity is EntityPlayer { Player: { } player } && Fuel.Empty(api, slot.Itemstack, player)) return;
            base.OnHeldInteractStart(slot, byEntity, blockSel, entitySel, firstEvent, ref handling);
        }

        /// <summary>Taking a cart or the like apart costs as much charge as a block of work.</summary>
        public override void OnHeldInteractStop(float secondsUsed, ItemSlot slot, EntityAgent byEntity, BlockSelection blockSel, EntitySelection entitySel)
        {
            bool takenApart = secondsUsed >= DeconstructSeconds && Deconstructible(entitySel);
            base.OnHeldInteractStop(secondsUsed, slot, byEntity, blockSel, entitySel);
            if (takenApart && api.Side == EnumAppSide.Server) DamageItem(api.World, byEntity, slot, (int)System.Math.Ceiling(Spec.FuelPerWork));
        }

        // ---- poses

        string Pose(Entity e) => IPowerTool.Pose(Spec, e);

        public override string GetHeldTpIdleAnimation(ItemSlot activeHotbarSlot, Entity forEntity, EnumHand hand) => hand == EnumHand.Right ? Pose(forEntity) : null;
        public override string GetHeldTpHitAnimation(ItemSlot slot, Entity byEntity) => Pose(byEntity);
        public override string GetHeldTpUseAnimation(ItemSlot activeHotbarSlot, Entity forEntity) => Pose(forEntity);
        public override string GetHeldReadyAnimation(ItemSlot activeHotbarSlot, Entity forEntity, EnumHand hand) => null;

        /// <summary>The left hand is on the front handle: no torch or lantern pose for it.</summary>
        public bool AllowHeldIdleHandAnim(Entity forEntity, ItemSlot slot, EnumHand hand) => false;

        public override void OnBeforeRender(ICoreClientAPI capi, ItemStack itemstack, EnumItemRenderTarget target, ref ItemRenderInfo renderinfo)
        {
            base.OnBeforeRender(capi, itemstack, target, ref renderinfo);
            if (target == EnumItemRenderTarget.HandTp || target == EnumItemRenderTarget.HandTpOff) meshes?.Apply(itemstack, ref renderinfo);
        }

        // ---- left mouse: the throttle, handled by ToolClient. Here only: no punching, no block breaking.

        public override void OnHeldAttackStart(ItemSlot slot, EntityAgent byEntity, BlockSelection blockSel, EntitySelection entitySel, ref EnumHandHandling handling) => handling = EnumHandHandling.PreventDefault;
        public override bool OnHeldAttackStep(float secondsPassed, ItemSlot slot, EntityAgent byEntity, BlockSelection blockSelection, EntitySelection entitySel) => true;
        public override void OnHeldAttackStop(float secondsPassed, ItemSlot slot, EntityAgent byEntity, BlockSelection blockSelection, EntitySelection entitySel) { }
        public override bool OnHeldAttackCancel(float secondsPassed, ItemSlot slot, EntityAgent byEntity, BlockSelection blockSelection, EntitySelection entitySel, EnumItemUseCancelReason cancelReason) => true;
        public override float OnBlockBreaking(IPlayer player, BlockSelection blockSel, ItemSlot itemslot, float remainingResistance, float dt, int counter) => remainingResistance;

        // ---- text

        public override WorldInteraction[] GetHeldInteractionHelp(ItemSlot inSlot) =>
            new WorldInteraction[] { new() { ActionLangCode = Code.Domain + ":heldhelp-" + Spec.Model, MouseButton = EnumMouseButton.Left } }.Append(base.GetHeldInteractionHelp(inSlot));
    }
}
