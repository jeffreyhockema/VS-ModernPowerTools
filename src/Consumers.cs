using System;
using System.Text;
using Vintagestory.API.Common;
using Vintagestory.API.Config;
using Vintagestory.API.Datastructures;
using Vintagestory.API.MathTools;
using Vintagestory.API.Server;

namespace OutdoorPower
{
    /// <summary>Something that takes power from a generator in reach about once a second (server), and maybe holds a battery pack.</summary>
    public abstract class BlockEntityConsumer : BlockEntity
    {
        protected ItemStack pack;
        /// <summary>Calendar hours at the last tick (server). Not saved: nothing charges or drains while the chunk is unloaded.</summary>
        double lastHours = -1;
        protected OutdoorPowerSystem Sys => OutdoorPowerSystem.Of(Api);
        protected Vec3d Centre => Pos.ToVec3d().Add(0.5, 0.5, 0.5);

        public override void Initialize(ICoreAPI api)
        {
            base.Initialize(api);
            pack?.ResolveBlockOrItem(api.World);
            if (api.Side == EnumAppSide.Server) RegisterGameTickListener(TickServer, 1000);
        }

        void TickServer(float dt)
        {
            double now = Api.World.Calendar.TotalHours;
            double hours = lastHours < 0 ? 0 : Math.Clamp(now - lastHours, 0, 24 * 30);
            lastHours = now;
            Tick((float)hours);
        }

        /// <summary>Server, about once a second; hours: game hours since the last time.</summary>
        protected abstract void Tick(float hours);

        protected int Charge => pack == null ? 0 : pack.Collectible.GetRemainingDurability(pack);
        protected int Capacity => pack == null ? 0 : pack.Collectible.GetMaxDurability(pack);

        protected void SetCharge(int value) => pack.Collectible.SetDurability(pack, GameMath.Clamp(value, 0, Capacity));

        /// <summary>Whole charge points for this many, rounded up or down at random so that the small amounts of each second add up right.</summary>
        protected int Points(double amount) => Fuel.Points(Api.World.Rand, amount);

        /// <summary>Puts the held pack in, giving back the one that was there; with an empty hand takes the pack out. False: neither.</summary>
        protected bool SwapPack(IPlayer player)
        {
            ItemSlot slot = player.InventoryManager.ActiveHotbarSlot;
            if (slot.Itemstack?.Collectible is ItemBatteryPack)
            {
                if (Api.Side != EnumAppSide.Server) return true;
                ItemStack old = pack;
                pack = slot.TakeOut(1);
                slot.MarkDirty();
                if (old != null && !player.InventoryManager.TryGiveItemstack(old, true)) Api.World.SpawnItemEntity(old, Centre);
                Api.World.PlaySoundAt(new AssetLocation("outdoorpower", "sounds/common/charger-on"), Pos.X + 0.5, Pos.InternalY + 0.5, Pos.Z + 0.5, null, true, 8);
                Changed();
                return true;
            }
            if (!slot.Empty || pack == null) return false;
            if (Api.Side != EnumAppSide.Server) return true;
            if (!player.InventoryManager.TryGiveItemstack(pack, true)) Api.World.SpawnItemEntity(pack, Centre);
            pack = null;
            Changed();
            return true;
        }

        /// <summary>The pack or the state changed: the block's look follows.</summary>
        protected virtual void Changed()
        {
            if (Block.Variant.ContainsKey("pack")) Show("pack", pack == null ? "none" : pack.Collectible.Code.Path.Contains("small") ? "small" : "large");
            MarkDirty(true);
        }

        /// <summary>Swaps the block for its variant with this value (the pack on the charger, a lamp on or off).</summary>
        protected void Show(string group, string value)
        {
            if (Block.Variant[group] == value) return;
            Block other = Api.World.GetBlock(Block.CodeWithVariant(group, value));
            if (other != null) Api.World.BlockAccessor.ExchangeBlock(other.Id, Pos);
        }

        public override void OnBlockBroken(IPlayer byPlayer = null)
        {
            if (Api.Side == EnumAppSide.Server && pack != null) Api.World.SpawnItemEntity(pack, Centre);
            pack = null;
            base.OnBlockBroken(byPlayer);
        }

        public override void ToTreeAttributes(ITreeAttribute tree)
        {
            base.ToTreeAttributes(tree);
            if (pack != null) tree.SetItemstack("pack", pack); else tree.RemoveAttribute("pack");
        }

        public override void FromTreeAttributes(ITreeAttribute tree, IWorldAccessor worldAccessForResolve)
        {
            base.FromTreeAttributes(tree, worldAccessForResolve);
            pack = tree.GetItemstack("pack");
            pack?.ResolveBlockOrItem(worldAccessForResolve);
        }

        protected void DescribePack(StringBuilder dsc)
        {
            if (pack == null) { dsc.AppendLine(Lang.Get("outdoorpower:info-nopack")); return; }
            dsc.AppendLine(Lang.Get("outdoorpower:info-pack", pack.GetName(), (int)Math.Round(100.0 * Charge / Math.Max(1, Capacity))));
        }
    }

    /// <summary>Right click forwards to the block entity; the block shows its state by variant.</summary>
    public class BlockConsumer : Block
    {
        public override bool OnBlockInteractStart(IWorldAccessor world, IPlayer byPlayer, BlockSelection blockSel) =>
            world.BlockAccessor.GetBlockEntity(blockSel.Position) is IInteractable be ? be.Interact(byPlayer) : base.OnBlockInteractStart(world, byPlayer, blockSel);

        /// <summary>The block that drops is the plain one: no pack on it, switched off, facing north.</summary>
        public override ItemStack[] GetDrops(IWorldAccessor world, BlockPos pos, IPlayer byPlayer, float dropQuantityMultiplier = 1) => new[] { Plain(world) };

        public override ItemStack OnPickBlock(IWorldAccessor world, BlockPos pos) => Plain(world);

        static readonly (string group, string value)[] plain = { ("pack", "none"), ("state", "off"), ("side", "north") };

        ItemStack Plain(IWorldAccessor world)
        {
            var groups = new System.Collections.Generic.List<string>();
            var values = new System.Collections.Generic.List<string>();
            foreach (var (group, value) in plain)
                if (Variant.ContainsKey(group)) { groups.Add(group); values.Add(value); }
            return new ItemStack(world.GetBlock(CodeWithVariants(groups.ToArray(), values.ToArray())) ?? this);
        }
    }

    public interface IInteractable { bool Interact(IPlayer player); }

    // ---------------------------------------------------------------- charger

    /// <summary>Charges the pack on it from a generator in reach.</summary>
    public class BlockEntityCharger : BlockEntityConsumer, IInteractable
    {
        const float Watts = 120, HoursToFull = 1.5f;
        bool charging;

        public bool Interact(IPlayer player) => SwapPack(player);

        protected override void Tick(float hours)
        {
            bool was = charging;
            charging = pack != null && Charge < Capacity && Sys.Power.Draw(Pos, Watts);
            if (charging) SetCharge(Charge + Points(Capacity / HoursToFull * hours));
            Show("state", charging ? "charging" : pack != null && Charge >= Capacity ? "full" : "off");
            if (charging || was != charging) MarkDirty();
        }

        public override void ToTreeAttributes(ITreeAttribute tree) { base.ToTreeAttributes(tree); tree.SetBool("charging", charging); }
        public override void FromTreeAttributes(ITreeAttribute tree, IWorldAccessor world) { base.FromTreeAttributes(tree, world); charging = tree.GetBool("charging"); }

        public override void GetBlockInfo(IPlayer forPlayer, StringBuilder dsc)
        {
            base.GetBlockInfo(forPlayer, dsc);
            DescribePack(dsc);
            if (pack != null) dsc.AppendLine(Lang.Get(Charge >= Capacity ? "outdoorpower:info-charged" : charging ? "outdoorpower:info-charging" : "outdoorpower:info-nopower"));
        }
    }

    // ---------------------------------------------------------------- bulb

    /// <summary>A bare bulb on a cord: lit while a generator in reach feeds it. It hangs under a block and falls with it.</summary>
    public class BlockBulb : BlockConsumer
    {
        static bool Hangs(IWorldAccessor world, BlockPos pos) => world.BlockAccessor.GetBlock(pos.UpCopy()).SideSolid[BlockFacing.DOWN.Index];

        public override bool TryPlaceBlock(IWorldAccessor world, IPlayer byPlayer, ItemStack itemstack, BlockSelection blockSel, ref string failureCode)
        {
            // the game shows Lang "placefailure-" + code, looked up in its own domain (lang/en.json has it as game:)
            if (!Hangs(world, blockSel.Position)) { failureCode = "ope-bulb-needsceiling"; return false; }
            return base.TryPlaceBlock(world, byPlayer, itemstack, blockSel, ref failureCode);
        }

        public override void OnNeighbourBlockChange(IWorldAccessor world, BlockPos pos, BlockPos neibpos)
        {
            if (neibpos.Equals(pos.UpCopy()) && !Hangs(world, pos)) world.BlockAccessor.BreakBlock(pos, null);
            else base.OnNeighbourBlockChange(world, pos, neibpos);
        }
    }

    public class BlockEntityBulb : BlockEntityConsumer
    {
        const float Watts = 60;

        protected override void Tick(float hours) => Show("state", Sys.Power.Draw(Pos, Watts) ? "on" : "off");
    }

    // ---------------------------------------------------------------- work light

    /// <summary>A tripod LED light: runs on its battery pack, or on a generator in reach, which spares the pack.</summary>
    public class BlockEntityWorkLight : BlockEntityConsumer, IInteractable
    {
        const float Watts = 50, ChargePerHour = 100;
        bool on, lit;

        /// <summary>A pack in the hand goes in; an empty hand switches the light, or with sneak takes the pack out.</summary>
        public bool Interact(IPlayer player)
        {
            bool empty = player.InventoryManager.ActiveHotbarSlot.Empty;
            if ((!empty || player.Entity.Controls.ShiftKey) && SwapPack(player)) return true;
            if (!empty) return false;
            if (Api.Side != EnumAppSide.Server) return true;
            on = !on;
            Api.World.PlaySoundAt(new AssetLocation("outdoorpower", "sounds/common/click"), Pos.X + 0.5, Pos.InternalY + 1.2, Pos.Z + 0.5, null, true, 8);
            Tick(0);
            MarkDirty(true);
            return true;
        }

        protected override void Tick(float hours)
        {
            bool fuelOff = Sys.Config.FuelUse <= 0, grid = on && Sys.Power.Draw(Pos, Watts);
            lit = on && (fuelOff || grid || Charge > 0);
            if (lit && !fuelOff && !grid && pack != null) SetCharge(Charge - Points(ChargePerHour * hours * Sys.Config.FuelUse));
            Show("state", lit ? "on" : "off");
        }

        public override void ToTreeAttributes(ITreeAttribute tree) { base.ToTreeAttributes(tree); tree.SetBool("on", on); }
        public override void FromTreeAttributes(ITreeAttribute tree, IWorldAccessor world) { base.FromTreeAttributes(tree, world); on = tree.GetBool("on"); }

        public override void GetBlockInfo(IPlayer forPlayer, StringBuilder dsc)
        {
            base.GetBlockInfo(forPlayer, dsc);
            DescribePack(dsc);
            dsc.AppendLine(Lang.Get(on ? "outdoorpower:info-switchedon" : "outdoorpower:info-switchedoff"));
        }
    }
}
