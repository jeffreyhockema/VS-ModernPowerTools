using Vintagestory.API.Client;
using Vintagestory.API.Common;
using Vintagestory.API.Common.Entities;
using Vintagestory.API.Util;

namespace OutdoorPower
{
    /// <summary>
    /// The hand-held machines: chainsaw, pole saw, string trimmer, brush cutter. The item holds the poses, its picture in the
    /// hand and the repair. The engine and the cutting run on the server in <see cref="ToolSession"/>.
    /// </summary>
    public class ItemPowerTool : Item, IHeldHandAnimOverrider
    {
        public ToolSpec Spec { get; private set; }
        ToolMeshes meshes;
        /// <summary>Anchor points of the model (client).</summary>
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

        // ---- repair in the crafting grid

        public override bool MatchesForCrafting(ItemStack inputStack, IRecipeBase recipe, IRecipeIngredient ingredient) =>
            GridRepair.Wanted(inputStack, recipe) && base.MatchesForCrafting(inputStack, recipe, ingredient);

        public override void OnCreatedByCrafting(ItemSlot[] allInputSlots, ItemSlot outputSlot, IRecipeBase byRecipe)
        {
            if (!GridRepair.Apply(allInputSlots, outputSlot, byRecipe, Spec.RepairShare)) base.OnCreatedByCrafting(allInputSlots, outputSlot, byRecipe);
        }

        public override bool ConsumeCraftingIngredients(ItemSlot[] slots, ItemSlot outputSlot, IRecipeBase matchingRecipe) =>
            GridRepair.Consume(slots, matchingRecipe, Spec.RepairShare) || base.ConsumeCraftingIngredients(slots, outputSlot, matchingRecipe);

        // ---- poses

        string Pose(Entity e)
        {
            int engine = e.WatchedAttributes.GetInt(EngineSync.Key);
            string state = EngineSync.State(engine) switch
            {
                EngineState.PullFail or EngineState.PullCatch => "pull",
                EngineState.Rev => "rev",
                EngineState.Cut => EngineSync.Felling(engine) ? "fell" : "cut",
                _ => "hold"
            };
            return "ope-" + Spec.Model + "-" + state;
        }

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
