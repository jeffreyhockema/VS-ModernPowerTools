using System;
using System.Collections.Generic;
using System.Text;
using Vintagestory.API.Client;
using Vintagestory.API.Common;
using Vintagestory.API.Common.Entities;
using Vintagestory.API.Config;
using Vintagestory.API.MathTools;
using Vintagestory.API.Util;

namespace OutdoorPower
{
    /// <summary>
    /// The hand-held machines: chainsaw, pole saw, string trimmer, brush cutter. The item only holds state (wear, work mode),
    /// poses and the fitting of a new chain, line or blade; its durability is that of this part, at 0 the tool stays but cuts no more. The engine and the cutting run on the server in <see cref="ToolSession"/>.
    /// </summary>
    public class ItemPowerTool : Item, IHeldHandAnimOverrider
    {
        public const float ServiceSeconds = 2.8f;
        const string ActionKey = "opeAction";

        public ToolSpec Spec { get; private set; }
        ToolMeshes meshes;
        /// <summary>Anchor points of the model (client).</summary>
        public ModelInfo Model => meshes.Info;
        public string ServicePose { get; private set; }
        SkillItem[] modes;

        public override void OnLoaded(ICoreAPI api)
        {
            base.OnLoaded(api);
            Spec = ToolSpec.Of(this);
            ServicePose = "ope-" + Spec.Model + "-service";
            string[] codes = Attributes["modes"].AsArray<string>(Array.Empty<string>());
            modes = Array.ConvertAll(codes, c => new SkillItem { Code = new AssetLocation(Code.Domain, c), Name = Lang.Get(Code.Domain + ":mode-" + c) });
            if (api is ICoreClientAPI capi)
            {
                foreach (SkillItem m in modes)
                {
                    m.WithIcon(capi, capi.Gui.LoadSvgWithPadding(new AssetLocation(Code.Domain, "textures/icons/" + m.Code.Path + ".svg"), 48, 48, 5, ColorUtil.WhiteArgb));
                    m.TexturePremultipliedAlpha = false;
                }
                meshes = new ToolMeshes(capi, this, Spec.Model);
            }
        }

        public override void OnUnloaded(ICoreAPI api)
        {
            if (modes != null) foreach (SkillItem m in modes) m?.Dispose();
            meshes?.Dispose();
            base.OnUnloaded(api);
        }

        // ---- state in the stack

        /// <summary>The chain, line or blade is used up.</summary>
        public bool IsDull(ItemStack stack) => GetMaxDurability(stack) > 0 && GetRemainingDurability(stack) <= 0;
        public string Mode(ItemStack stack)
        {
            int i = stack.Attributes.GetInt("toolMode");
            return modes.Length == 0 ? "" : modes[GameMath.Clamp(i, 0, modes.Length - 1)].Code.Path;
        }

        public override SkillItem[] GetToolModes(ItemSlot slot, IClientPlayer forPlayer, BlockSelection blockSel) => modes.Length > 1 ? modes : null;
        public override int GetToolMode(ItemSlot slot, IPlayer byPlayer, BlockSelection blockSelection) => GameMath.Clamp(slot.Itemstack.Attributes.GetInt("toolMode"), 0, Math.Max(0, modes.Length - 1));
        public override void SetToolMode(ItemSlot slot, IPlayer byPlayer, BlockSelection blockSelection, int toolMode)
        {
            slot.Itemstack.Attributes.SetInt("toolMode", toolMode);
            slot.MarkDirty();
        }

        // a worn tool never breaks, whoever asks for it
        public override void DamageItem(IWorldAccessor world, Entity byEntity, ItemSlot itemslot, int amount = 1, bool destroyOnZeroDurability = true)
        {
            if (itemslot?.Itemstack == null) return;
            SetDurability(itemslot.Itemstack, Math.Max(0, GetRemainingDurability(itemslot.Itemstack) - amount));
            itemslot.MarkDirty();
        }

        // ---- poses

        static EngineState StateOf(Entity e) => EngineSync.State(e.WatchedAttributes.GetInt(EngineSync.Key));

        string Pose(Entity e, ItemSlot slot)
        {
            string state = StateOf(e) switch
            {
                EngineState.PullFail or EngineState.PullCatch => "pull",
                EngineState.Rev => "rev",
                EngineState.Cut => Spec.ToolKind == ToolKind.Chainsaw && slot?.Itemstack is { } stack && Mode(stack) == "fell" && (e as EntityPlayer)?.BlockSelection?.Block?.BlockMaterial == EnumBlockMaterial.Wood ? "fell" : "cut",
                _ => "hold"
            };
            return "ope-" + Spec.Model + "-" + state;
        }

        public override string GetHeldTpIdleAnimation(ItemSlot activeHotbarSlot, Entity forEntity, EnumHand hand) => hand == EnumHand.Right ? Pose(forEntity, activeHotbarSlot) : null;
        public override string GetHeldTpHitAnimation(ItemSlot slot, Entity byEntity) => Pose(byEntity, slot);
        public override string GetHeldTpUseAnimation(ItemSlot activeHotbarSlot, Entity forEntity) => ServicePose;
        public override string GetHeldReadyAnimation(ItemSlot activeHotbarSlot, Entity forEntity, EnumHand hand) => null;

        /// <summary>The left hand is on the front handle: no torch or lantern pose for it.</summary>
        public bool AllowHeldIdleHandAnim(Entity forEntity, ItemSlot slot, EnumHand hand) => false;

        public override void OnBeforeRender(ICoreClientAPI capi, ItemStack itemstack, EnumItemRenderTarget target, ref ItemRenderInfo renderinfo)
        {
            base.OnBeforeRender(capi, itemstack, target, ref renderinfo);
            if (target == EnumItemRenderTarget.HandTp || target == EnumItemRenderTarget.HandTpOff) meshes?.Apply(itemstack, ref renderinfo);
            else if (IsDull(itemstack)) meshes?.Swap(new ToolFrame { Worn = true }, ref renderinfo);
        }

        // ---- left mouse: the throttle, handled by ToolClient. Here only: no punching, no block breaking.

        public override void OnHeldAttackStart(ItemSlot slot, EntityAgent byEntity, BlockSelection blockSel, EntitySelection entitySel, ref EnumHandHandling handling) => handling = EnumHandHandling.PreventDefault;
        public override bool OnHeldAttackStep(float secondsPassed, ItemSlot slot, EntityAgent byEntity, BlockSelection blockSelection, EntitySelection entitySel) => true;
        public override void OnHeldAttackStop(float secondsPassed, ItemSlot slot, EntityAgent byEntity, BlockSelection blockSelection, EntitySelection entitySel) { }
        public override bool OnHeldAttackCancel(float secondsPassed, ItemSlot slot, EntityAgent byEntity, BlockSelection blockSelection, EntitySelection entitySel, EnumItemUseCancelReason cancelReason) => true;
        public override float OnBlockBreaking(IPlayer player, BlockSelection blockSel, ItemSlot itemslot, float remainingResistance, float dt, int counter) => remainingResistance;

        // ---- right mouse, held: a new chain, line or blade

        public override void OnHeldInteractStart(ItemSlot slot, EntityAgent byEntity, BlockSelection blockSel, EntitySelection entitySel, bool firstEvent, ref EnumHandHandling handling)
        {
            bool setDown = byEntity.Controls.ShiftKey && byEntity.Controls.CtrlKey;
            if (setDown || (byEntity as EntityPlayer)?.Player is not IPlayer player || GetRemainingDurability(slot.Itemstack) >= GetMaxDurability(slot.Itemstack))
            {
                base.OnHeldInteractStart(slot, byEntity, blockSel, entitySel, firstEvent, ref handling);
                return;
            }
            if (!firstEvent) return;
            if (WearPart.Find(player, Spec.Part) == null)
            {
                (api as ICoreClientAPI)?.TriggerIngameError(this, "error-nopart", Lang.Get(Code.Domain + ":error-nopart", Lang.Get(PartName())));
                handling = EnumHandHandling.Handled;
                return;
            }
            byEntity.Attributes.SetBool(ActionKey, true);
            OutdoorPowerSystem.Of(api).StopEngine(player);
            if (api.Side == EnumAppSide.Server) api.World.PlaySoundAt(new AssetLocation(Code.Domain, "sounds/common/service"), byEntity, null, true, 12, 0.8f);
            handling = EnumHandHandling.PreventDefault;
        }

        /// <summary>Is this player fitting a part right now? Others only show it by their pose.</summary>
        public bool IsServicing(EntityPlayer e, bool self) =>
            self ? e.Attributes.GetBool(ActionKey) && e.Controls.HandUse == EnumHandInteract.HeldItemInteract : e.AnimManager?.IsAnimationActive(ServicePose) == true;

        string PartName() => string.IsNullOrEmpty(Spec.Part) ? "" : new AssetLocation(Spec.Part) is var p ? p.Domain + ":item-" + p.Path : "";

        public override bool OnHeldInteractStep(float secondsUsed, ItemSlot slot, EntityAgent byEntity, BlockSelection blockSel, EntitySelection entitySel) =>
            byEntity.Attributes.GetBool(ActionKey) ? secondsUsed < ServiceSeconds : base.OnHeldInteractStep(secondsUsed, slot, byEntity, blockSel, entitySel);

        public override void OnHeldInteractStop(float secondsUsed, ItemSlot slot, EntityAgent byEntity, BlockSelection blockSel, EntitySelection entitySel)
        {
            if (!byEntity.Attributes.GetBool(ActionKey))
            {
                base.OnHeldInteractStop(secondsUsed, slot, byEntity, blockSel, entitySel);
                return;
            }
            byEntity.Attributes.SetBool(ActionKey, false);
            if (api.Side != EnumAppSide.Server || secondsUsed < ServiceSeconds - 0.15f || slot.Itemstack == null || (byEntity as EntityPlayer)?.Player is not IPlayer player) return;
            ItemSlot part = WearPart.Find(player, Spec.Part);
            if (part == null || GetRemainingDurability(slot.Itemstack) >= GetMaxDurability(slot.Itemstack)) return;
            if (player.WorldData.CurrentGameMode != EnumGameMode.Creative) part.TakeOut(1);
            part.MarkDirty();
            SetDurability(slot.Itemstack, GetMaxDurability(slot.Itemstack));
            slot.MarkDirty();
        }

        public override bool OnHeldInteractCancel(float secondsUsed, ItemSlot slot, EntityAgent byEntity, BlockSelection blockSel, EntitySelection entitySel, EnumItemUseCancelReason cancelReason)
        {
            byEntity.Attributes.SetBool(ActionKey, false);
            return true;
        }

        // ---- text

        public override void GetHeldItemInfo(ItemSlot inSlot, StringBuilder dsc, IWorldAccessor world, bool withDebugInfo)
        {
            base.GetHeldItemInfo(inSlot, dsc, world, withDebugInfo);
            if (IsDull(inSlot.Itemstack)) dsc.AppendLine(Lang.Get(Code.Domain + ":info-dull", Lang.Get(PartName())));
        }

        public override WorldInteraction[] GetHeldInteractionHelp(ItemSlot inSlot)
        {
            string d = Code.Domain + ":";
            var help = new List<WorldInteraction>
            {
                new() { ActionLangCode = d + "heldhelp-engine", HotKeyCode = OutdoorPowerSystem.EngineHotkey, MouseButton = EnumMouseButton.None },
                new() { ActionLangCode = d + "heldhelp-" + Spec.Model, MouseButton = EnumMouseButton.Left },
            };
            if (inSlot.Itemstack is { } stack && GetRemainingDurability(stack) < GetMaxDurability(stack)) help.Add(new() { ActionLangCode = d + "heldhelp-service", MouseButton = EnumMouseButton.Right });
            if (modes.Length > 1) help.Add(new() { ActionLangCode = "heldhelp-settoolmode", HotKeyCode = "toolmodeselect", MouseButton = EnumMouseButton.None });
            return help.ToArray();
        }
    }
}
