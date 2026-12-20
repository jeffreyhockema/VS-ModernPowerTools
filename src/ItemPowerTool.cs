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
    /// The hand-held machines: chainsaw, pole saw, string trimmer, brush cutter. The item only holds state (fuel, wear, work
    /// mode), poses and the refuel / service action. The engine and the cutting run on the server in <see cref="ToolSession"/>.
    /// </summary>
    public class ItemPowerTool : Item, IHeldHandAnimOverrider
    {
        const float RefuelSeconds = 2.4f, ServiceSeconds = 2.8f;
        const string ActionKey = "opeAction";

        public ToolSpec Spec { get; private set; }
        ToolMeshes meshes;
        SkillItem[] modes;

        public override void OnLoaded(ICoreAPI api)
        {
            base.OnLoaded(api);
            Spec = ToolSpec.Of(this);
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

        public float GetFuel(ItemStack stack) => stack.Attributes.GetFloat("opeFuel");
        public void SetFuel(ItemStack stack, float litres) => stack.Attributes.SetFloat("opeFuel", GameMath.Clamp(litres, 0, Spec.TankLitres));
        /// <summary>The chain, line or blade is used up: the tool keeps its place but hardly cuts.</summary>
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

        string Pose(Entity e)
        {
            switch (StateOf(e))
            {
                case EngineState.PullFail:
                case EngineState.PullCatch: return "ope-" + Spec.Model + "-pull";
                case EngineState.Rev:
                case EngineState.Cut: return "ope-" + Spec.Model + "-cut";
                default: return "ope-" + Spec.Model + "-hold";
            }
        }

        public override string GetHeldTpIdleAnimation(ItemSlot activeHotbarSlot, Entity forEntity, EnumHand hand) => hand == EnumHand.Right ? Pose(forEntity) : null;
        public override string GetHeldTpHitAnimation(ItemSlot slot, Entity byEntity) => Pose(byEntity);
        public override string GetHeldTpUseAnimation(ItemSlot activeHotbarSlot, Entity forEntity) => "ope-" + Spec.Model + "-hold";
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

        // ---- right mouse: refuel; with sneak: new chain, line or blade

        public override void OnHeldInteractStart(ItemSlot slot, EntityAgent byEntity, BlockSelection blockSel, EntitySelection entitySel, bool firstEvent, ref EnumHandHandling handling)
        {
            if (byEntity.Controls.ShiftKey && byEntity.Controls.CtrlKey || (byEntity as EntityPlayer)?.Player is not IPlayer player)
            {
                base.OnHeldInteractStart(slot, byEntity, blockSel, entitySel, firstEvent, ref handling);   // set the tool down
                return;
            }
            if (!firstEvent) return;
            int action = byEntity.Controls.ShiftKey ? 2 : 1;
            string error = action == 2 ? CannotService(slot.Itemstack, player) : CannotRefuel(slot.Itemstack, player);
            if (error != null)
            {
                (api as ICoreClientAPI)?.TriggerIngameError(this, error, Lang.Get(Code.Domain + ":" + error, Lang.Get(PartName())));
                handling = EnumHandHandling.Handled;
                return;
            }
            byEntity.Attributes.SetInt(ActionKey, action);
            OutdoorPowerSystem.Of(api).StopEngine(player);
            if (api.Side == EnumAppSide.Server)
                api.World.PlaySoundAt(new AssetLocation(Code.Domain, "sounds/common/" + (action == 2 ? "service" : "refuel")), byEntity, null, true, 12, 0.8f);
            handling = EnumHandHandling.PreventDefault;
        }

        string PartName() => string.IsNullOrEmpty(Spec.Part) ? "" : new AssetLocation(Spec.Part) is var p ? p.Domain + ":item-" + p.Path : "";

        string CannotRefuel(ItemStack stack, IPlayer player)
        {
            if (!OutdoorPowerSystem.Of(api).Config.UseFuel) return "error-nofuelneeded";
            if (GetFuel(stack) > Spec.TankLitres * 0.95f) return "error-tankfull";
            return Fuel.FindCan(player) == null ? "error-nocan" : null;
        }

        string CannotService(ItemStack stack, IPlayer player)
        {
            if (GetRemainingDurability(stack) >= GetMaxDurability(stack)) return "error-partfresh";
            return Fuel.FindPart(player, Spec.Part) == null ? "error-nopart" : null;
        }

        public override bool OnHeldInteractStep(float secondsUsed, ItemSlot slot, EntityAgent byEntity, BlockSelection blockSel, EntitySelection entitySel)
        {
            int action = byEntity.Attributes.GetInt(ActionKey);
            if (action == 0) return base.OnHeldInteractStep(secondsUsed, slot, byEntity, blockSel, entitySel);
            return secondsUsed < (action == 2 ? ServiceSeconds : RefuelSeconds);
        }

        public override void OnHeldInteractStop(float secondsUsed, ItemSlot slot, EntityAgent byEntity, BlockSelection blockSel, EntitySelection entitySel)
        {
            int action = byEntity.Attributes.GetInt(ActionKey);
            byEntity.Attributes.SetInt(ActionKey, 0);
            if (action == 0)
            {
                base.OnHeldInteractStop(secondsUsed, slot, byEntity, blockSel, entitySel);
                return;
            }
            if (api.Side != EnumAppSide.Server || secondsUsed < (action == 2 ? ServiceSeconds : RefuelSeconds) - 0.15f) return;
            if ((byEntity as EntityPlayer)?.Player is not IPlayer player || slot.Itemstack == null) return;
            if (action == 1 && CannotRefuel(slot.Itemstack, player) == null)
            {
                float room = Spec.TankLitres - GetFuel(slot.Itemstack);
                SetFuel(slot.Itemstack, GetFuel(slot.Itemstack) + Fuel.Take(Fuel.FindCan(player), room));
            }
            else if (action == 2 && CannotService(slot.Itemstack, player) == null)
            {
                ItemSlot part = Fuel.FindPart(player, Spec.Part);
                part.TakeOut(1);
                part.MarkDirty();
                SetDurability(slot.Itemstack, GetMaxDurability(slot.Itemstack));
            }
            slot.MarkDirty();
        }

        public override bool OnHeldInteractCancel(float secondsUsed, ItemSlot slot, EntityAgent byEntity, BlockSelection blockSel, EntitySelection entitySel, EnumItemUseCancelReason cancelReason)
        {
            byEntity.Attributes.SetInt(ActionKey, 0);
            return true;
        }

        // ---- text

        public override void GetHeldItemInfo(ItemSlot inSlot, StringBuilder dsc, IWorldAccessor world, bool withDebugInfo)
        {
            base.GetHeldItemInfo(inSlot, dsc, world, withDebugInfo);
            if (OutdoorPowerSystem.Of(api).Config.UseFuel)
                dsc.AppendLine(Lang.Get(Code.Domain + ":info-fuel", Math.Round(GetFuel(inSlot.Itemstack), 2), Spec.TankLitres));
            if (IsDull(inSlot.Itemstack)) dsc.AppendLine(Lang.Get(Code.Domain + ":info-dull", Lang.Get(PartName())));
        }

        public override WorldInteraction[] GetHeldInteractionHelp(ItemSlot inSlot)
        {
            string d = Code.Domain + ":";
            var help = new List<WorldInteraction>
            {
                new() { ActionLangCode = d + "heldhelp-engine", HotKeyCode = OutdoorPowerSystem.EngineHotkey, MouseButton = EnumMouseButton.None },
                new() { ActionLangCode = d + "heldhelp-" + Spec.Model, MouseButton = EnumMouseButton.Left },
                new() { ActionLangCode = d + "heldhelp-refuel", MouseButton = EnumMouseButton.Right },
                new() { ActionLangCode = d + "heldhelp-service", HotKeyCode = "shift", MouseButton = EnumMouseButton.Right },
            };
            if (modes.Length > 1) help.Add(new() { ActionLangCode = "heldhelp-settoolmode", HotKeyCode = "toolmodeselect", MouseButton = EnumMouseButton.None });
            return help.ToArray();
        }
    }
}
