using System;
using System.Text;
using Vintagestory.API.Client;
using Vintagestory.API.Common;
using Vintagestory.API.Common.Entities;
using Vintagestory.API.Config;
using Vintagestory.API.MathTools;
using Vintagestory.API.Server;
using Vintagestory.API.Util;

namespace OutdoorPower
{
    /// <summary>The mower as an item: right click the ground to set it down, facing the way you look.</summary>
    public class ItemLawnMower : Item
    {
        /// <summary>Shared by all mowers of this colour (client).</summary>
        public ToolMeshes Meshes { get; private set; }
        ToolSpec spec;

        public override void OnLoaded(ICoreAPI api)
        {
            base.OnLoaded(api);
            spec = ToolSpec.Of(this);
            if (api is ICoreClientAPI capi) Meshes = new ToolMeshes(capi, this, spec.Model);
        }

        public override void OnUnloaded(ICoreAPI api)
        {
            Meshes?.Dispose();
            base.OnUnloaded(api);
        }

        public override void OnHeldInteractStart(ItemSlot slot, EntityAgent byEntity, BlockSelection blockSel, EntitySelection entitySel, bool firstEvent, ref EnumHandHandling handling)
        {
            if (blockSel == null || (byEntity as EntityPlayer)?.Player is not IPlayer player)
            {
                base.OnHeldInteractStart(slot, byEntity, blockSel, entitySel, firstEvent, ref handling);
                return;
            }
            handling = EnumHandHandling.PreventDefaultAction;
            if (api is not ICoreServerAPI || !firstEvent) return;
            BlockPos on = blockSel.Position;
            if (!api.World.Claims.TryAccess(player, on, EnumBlockAccessFlags.BuildOrBreak)) return;

            var at = new Vec3d(on.X + blockSel.HitPosition.X, on.Y + blockSel.HitPosition.Y, on.Z + blockSel.HitPosition.Z);
            if (blockSel.Face.IsHorizontal) at.Add(blockSel.Face.Normalf.X * 0.6, 0, blockSel.Face.Normalf.Z * 0.6);
            double ground = EntityLawnMower.GroundAt(api.World.BlockAccessor, at.X, at.Y, at.Z, on.dimension);
            EntityProperties type = api.World.GetEntityType(Code);
            if (double.IsNaN(ground) || type == null)
            {
                (player as IServerPlayer)?.SendIngameError("nospace", Lang.Get("outdoorpower:error-nospace"));
                return;
            }
            var mower = (EntityLawnMower)api.World.ClassRegistry.CreateEntity(type);
            mower.Pos.SetPos(at.X, ground + 0.01, at.Z);
            mower.Pos.Dimension = on.dimension;
            mower.Pos.Yaw = byEntity.Pos.Yaw;
            mower.PositionBeforeFalling.Set(at.X, ground, at.Z);
            ItemStack stack = slot.Itemstack.Clone();
            api.World.SpawnEntity(mower);
            mower.FromStack(stack);
            if (player.WorldData.CurrentGameMode == EnumGameMode.Creative) return;
            slot.TakeOut(1);
            slot.MarkDirty();
        }

        // only the blade wears, under the parked mower
        public override void DamageItem(IWorldAccessor world, Entity byEntity, ItemSlot itemslot, int amount = 1, bool destroyOnZeroDurability = true) { }

        public override void GetHeldItemInfo(ItemSlot inSlot, StringBuilder dsc, IWorldAccessor world, bool withDebugInfo)
        {
            base.GetHeldItemInfo(inSlot, dsc, world, withDebugInfo);
            if (OutdoorPowerSystem.Of(api).Config.UseFuel)
                dsc.AppendLine(Lang.Get("outdoorpower:info-fuel", Math.Round(inSlot.Itemstack.Attributes.GetFloat("opeFuel"), 2), spec.TankLitres));
        }

        public override WorldInteraction[] GetHeldInteractionHelp(ItemSlot inSlot) =>
            new WorldInteraction[] { new() { ActionLangCode = "heldhelp-place", MouseButton = EnumMouseButton.Right } }.Append(base.GetHeldInteractionHelp(inSlot));
    }
}
