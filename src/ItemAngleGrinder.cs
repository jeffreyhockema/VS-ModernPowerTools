using System;
using Vintagestory.API.Client;
using Vintagestory.API.Common;
using Vintagestory.API.Common.Entities;
using Vintagestory.API.MathTools;
using Vintagestory.API.Server;
using Vintagestory.API.Util;
using Vintagestory.GameContent;

namespace OutdoorPower
{
    /// <summary>
    /// The angle grinder. It is a chisel, because the game's chiselled blocks only listen to one, but needs no hammer: holding the left
    /// button takes voxels off one after the other, the right button puts them back. Everything else is as in <see cref="ItemPowerTool"/>.
    /// </summary>
    public class ItemAngleGrinder : ItemChisel, IPowerTool, IHeldHandAnimOverrider
    {
        /// <summary>Seconds until a held button starts to repeat, and between two bites then.</summary>
        const float FirstBite = 0.25f, NextBite = 0.075f;

        public ToolSpec Spec { get; private set; }
        public ModelInfo Model => meshes.Info;
        ToolMeshes meshes;
        float biteIn;
        bool repeats;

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

        // ---- work

        static bool Reinforced(ICoreAPI api, BlockPos pos) => api.ModLoader.GetModSystem<ModSystemBlockReinforcement>()?.IsReinforced(pos) == true;

        /// <summary>A whole block that a chisel could start on.</summary>
        public static bool CanShape(ICoreAPI api, BlockPos pos, Block block, IPlayer player) =>
            block.Id != 0 && block is not BlockMicroBlock && block.Resistance <= 100 && !Reinforced(api, pos) && IsChiselingAllowedFor(api, pos, block, player);

        /// <summary>Server: makes it a chiselled block, as the chisel does.</summary>
        public static void MakeChiselled(ICoreServerAPI api, BlockPos pos, Block block, IPlayer player)
        {
            if (api.Server.Config.LogBlockBreakPlace) api.Logger.Build("{0} converted {1} to a chiseledblock at {2}", player.PlayerName, block.Code.ToString(), pos);
            api.World.BlockAccessor.SetBlock(api.World.GetBlock(new AssetLocation("chiseledblock")).BlockId, pos);
            if (api.World.BlockAccessor.GetBlockEntity(pos) is BlockEntityChisel be) be.WasPlaced(block, null);
        }

        bool Bite(IPlayer player, BlockSelection sel, bool off)
        {
            if (sel == null || api.World.BlockAccessor.GetBlock(sel.Position) is not BlockChisel || Reinforced(api, sel.Position)) return false;
            EnumHandHandling _ = EnumHandHandling.NotHandled;
            OnBlockInteract(api.World, player, sel, off, ref _);
            return true;
        }

        /// <summary>Client, all the time while the grinder is in hand: the disc on a chiselled block.</summary>
        public void Grind(IClientPlayer player, bool down, float dt)
        {
            if (!down)
            {
                biteIn = 0;
                repeats = false;
                return;
            }
            if ((biteIn -= dt) > 0 || Fuel.Empty(api, player.InventoryManager.ActiveHotbarSlot?.Itemstack, player) || !Bite(player, player.CurrentBlockSelection, true)) return;
            biteIn = repeats ? NextBite : FirstBite;
            repeats = true;
        }

        /// <summary>Charge one voxel (or one use as a chisel in the grid) takes.</summary>
        const float VoxelCharge = 0.5f;

        /// <summary>The game books a point for voxels and grid work by itself: that is charge here, never wear (Fuel.cs).</summary>
        public override void DamageItem(IWorldAccessor world, Entity byEntity, ItemSlot itemSlot, int amount = 1, bool destroyOnZeroDurability = true)
        {
            if (itemSlot.Itemstack is not { } s || (byEntity as EntityPlayer)?.Player?.WorldData.CurrentGameMode == EnumGameMode.Creative) return;
            int whole = Fuel.Points(world.Rand, amount * VoxelCharge * OutdoorPowerSystem.Of(api).Config.FuelUse);
            if (whole <= 0) return;
            SetDurability(s, System.Math.Max(0, GetRemainingDurability(s) - whole));
            itemSlot.MarkDirty();
        }

        public override int GetMaxDurability(ItemStack itemstack) => Fuel.MaxFor(api, itemstack, base.GetMaxDurability(itemstack));

        public override int GetRemainingDurability(ItemStack itemstack) =>
            Fuel.PackIn(api, itemstack) == null ? 0 : System.Math.Min(base.GetRemainingDurability(itemstack), GetMaxDurability(itemstack));

        public override void GetHeldItemInfo(ItemSlot inSlot, System.Text.StringBuilder dsc, IWorldAccessor world, bool withDebugInfo)
        {
            base.GetHeldItemInfo(inSlot, dsc, world, withDebugInfo);
            Fuel.Describe(api, inSlot.Itemstack, dsc);
        }

        // ---- mouse

        public override void OnHeldAttackStart(ItemSlot slot, EntityAgent byEntity, BlockSelection blockSel, EntitySelection entitySel, ref EnumHandHandling handling) => handling = EnumHandHandling.PreventDefault;
        public override bool OnHeldAttackStep(float secondsPassed, ItemSlot slot, EntityAgent byEntity, BlockSelection blockSelection, EntitySelection entitySel) => true;
        public override void OnHeldAttackStop(float secondsPassed, ItemSlot slot, EntityAgent byEntity, BlockSelection blockSelection, EntitySelection entitySel) { }
        public override bool OnHeldAttackCancel(float secondsPassed, ItemSlot slot, EntityAgent byEntity, BlockSelection blockSelection, EntitySelection entitySel, EnumItemUseCancelReason cancelReason) => true;
        public override float OnBlockBreaking(IPlayer player, BlockSelection blockSel, ItemSlot itemslot, float remainingResistance, float dt, int counter) => remainingResistance;

        /// <summary>Not the chisel's own (it asks for a hammer): laying the tool down, then voxels.</summary>
        public override void OnHeldInteractStart(ItemSlot slot, EntityAgent byEntity, BlockSelection blockSel, EntitySelection entitySel, bool firstEvent, ref EnumHandHandling handling)
        {
            foreach (CollectibleBehavior b in CollectibleBehaviors)
            {
                EnumHandHandling hand = EnumHandHandling.NotHandled;
                EnumHandling done = EnumHandling.PassThrough;
                b.OnHeldInteractStart(slot, byEntity, blockSel, entitySel, firstEvent, ref hand, ref done);
                if (done == EnumHandling.PassThrough) continue;
                handling = hand;
                return;
            }
            // filling back in takes charge like taking off: not with a flat or missing pack
            if (byEntity is EntityPlayer { Player: { } player } && !Fuel.Empty(api, slot.Itemstack, player) && Bite(player, blockSel, false))
                handling = EnumHandHandling.PreventDefaultAction;
        }

        // ---- battery packs in the crafting grid (Fuel.cs)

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

        // ---- poses, picture, text

        public override string GetHeldTpIdleAnimation(ItemSlot activeHotbarSlot, Entity forEntity, EnumHand hand) => hand == EnumHand.Right ? IPowerTool.Pose(Spec, forEntity) : null;
        public override string GetHeldTpHitAnimation(ItemSlot slot, Entity byEntity) => IPowerTool.Pose(Spec, byEntity);
        public override string GetHeldTpUseAnimation(ItemSlot activeHotbarSlot, Entity forEntity) => IPowerTool.Pose(Spec, forEntity);
        public override string GetHeldReadyAnimation(ItemSlot activeHotbarSlot, Entity forEntity, EnumHand hand) => null;
        public bool AllowHeldIdleHandAnim(Entity forEntity, ItemSlot slot, EnumHand hand) => false;

        public override void OnBeforeRender(ICoreClientAPI capi, ItemStack itemstack, EnumItemRenderTarget target, ref ItemRenderInfo renderinfo)
        {
            base.OnBeforeRender(capi, itemstack, target, ref renderinfo);
            if (target == EnumItemRenderTarget.HandTp || target == EnumItemRenderTarget.HandTpOff) meshes?.Apply(itemstack, ref renderinfo);
        }

        public override WorldInteraction[] GetHeldInteractionHelp(ItemSlot inSlot) => new WorldInteraction[]
        {
            new() { ActionLangCode = Code.Domain + ":heldhelp-" + Spec.Model, MouseButton = EnumMouseButton.Left },
            new() { ActionLangCode = Code.Domain + ":heldhelp-grinder-back", MouseButton = EnumMouseButton.Right }
        }.Append(base.GetHeldInteractionHelp(inSlot));
    }
}
