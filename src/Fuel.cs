using System;
using System.Text;
using Vintagestory.API.Common;
using Vintagestory.API.Config;
using Vintagestory.GameContent;

namespace OutdoorPower
{
    /// <summary>
    /// Fuel and battery charge, kept in the tools' durability: the tools themselves never wear. An empty tool stays whole, it only
    /// will not run. Petrol tools are filled in the crafting grid from a fuel can; cordless tools take a battery pack there, and give
    /// back the pack they had in them.
    /// </summary>
    public static class Fuel
    {
        /// <summary>Item attribute of a liquid that runs an engine: litres of petrol one litre of it is worth.</summary>
        public const string Attr = "motorFuel";
        /// <summary>Stack attribute of a cordless tool: the code of the battery pack in it.</summary>
        public const string PackAttr = "opePack";

        public static float Factor(ItemStack liquid) => liquid?.Collectible?.Attributes?[Attr].AsFloat(0) ?? 0;

        static OpeConfig Cfg(ICoreAPI api) => OutdoorPowerSystem.Of(api).Config;

        /// <summary>
        /// Whole durability points for a fractional amount, rounded up or down at random: what is taken or charged a little every second
        /// then adds up to the right rate (always rounding up took a flashlight's pack 2.4 times as fast as meant).
        /// </summary>
        public static int Points(Random rand, double amount)
        {
            if (!(amount > 0)) return 0;
            int whole = (int)amount;
            return rand.NextDouble() < amount - whole ? whole + 1 : whole;
        }

        /// <summary>The setting allows fuel at all.</summary>
        public static bool Used(ICoreAPI api) => Cfg(api).FuelUse > 0;

        /// <summary>A tool that cannot run: out of fuel or charge (never in creative, never with fuel switched off).</summary>
        public static bool Empty(ICoreAPI api, ItemStack tool, IPlayer player) =>
            Used(api) && player?.WorldData.CurrentGameMode != EnumGameMode.Creative && tool.Collectible.GetRemainingDurability(tool) <= 0;

        // ---- battery packs

        /// <summary>The pack in a cordless tool, null: none.</summary>
        public static CollectibleObject PackIn(ICoreAPI api, ItemStack tool)
        {
            string code = tool?.Attributes.GetString(PackAttr);
            return code == null ? null : api.World.GetItem(new AssetLocation(code));
        }

        /// <summary>A cordless tool's capacity is that of its pack (without one: of a large pack, so that the bar reads empty).</summary>
        public static int MaxFor(ICoreAPI api, ItemStack tool, int own) => PackIn(api, tool)?.Durability is > 0 and int d ? d : own;

        // ---- the crafting grid

        static bool Is(IRecipeBase recipe, string kind) => recipe?.Name?.Path.EndsWith(kind) == true;
        public static bool Refuel(IRecipeBase recipe) => Is(recipe, "refuel");
        public static bool Swap(IRecipeBase recipe) => Is(recipe, "battery");

        static ItemSlot Find(ItemSlot[] slots, System.Func<CollectibleObject, bool> what)
        {
            foreach (ItemSlot s in slots) if (s.Itemstack is { } st && what(st.Collectible)) return s;
            return null;
        }

        static ItemSlot ToolSlot(ItemSlot[] slots) => Find(slots, c => c is IPowerTool or ItemLawnMower or IBatteryPowered);

        /// <summary>Litres of petrol a tank holds.</summary>
        static float Tank(CollectibleObject tool) => (tool as IPowerTool)?.Spec.TankLitres ?? (tool as ItemLawnMower)?.Spec.TankLitres ?? 1;

        /// <summary>Durability points the can's content can fill into the tool, and the portions of liquid that costs.</summary>
        static int Fill(ItemStack tool, ItemStack can, out int portions)
        {
            portions = 0;
            if (can.Collectible is not BlockLiquidContainerBase box || box.GetContent(can) is not { } liquid) return 0;
            float factor = Factor(liquid);
            WaterTightContainableProps props = BlockLiquidContainerBase.GetContainableProps(liquid);
            if (factor <= 0 || props == null) return 0;
            int max = tool.Collectible.GetMaxDurability(tool), missing = max - tool.Collectible.GetRemainingDurability(tool);
            float pointsPerPortion = max / Tank(tool.Collectible) * factor / props.ItemsPerLitre;
            int points = Math.Min(missing, (int)(liquid.StackSize * pointsPerPortion));
            if (points <= 0) return 0;
            portions = Math.Min(liquid.StackSize, (int)Math.Ceiling(points / pointsPerPortion - 0.0001));
            return points;
        }

        /// <summary>
        /// Whether this stack may go into the recipe: no full tanks into a refuel recipe, and no empty tool into any other (the circular
        /// saw as a saw, the angle grinder as a chisel). An empty tool is refused in creative too: the grid does not know who crafts.
        /// </summary>
        public static bool Wanted(ICoreAPI api, ItemStack stack, IRecipeBase recipe)
        {
            if (Refuel(recipe) && stack.Collectible is IPowerTool or ItemLawnMower)
                return stack.Collectible.GetRemainingDurability(stack) < stack.Collectible.GetMaxDurability(stack);
            if (Refuel(recipe) && stack.Collectible is BlockLiquidContainerBase box) return box.GetContent(stack) is { StackSize: > 0 } c && Factor(c) > 0;
            if (!Refuel(recipe) && !Swap(recipe) && stack.Collectible is IPowerTool && Used(api)) return stack.Collectible.GetRemainingDurability(stack) > 0;
            return true;
        }

        /// <summary>Gives the crafted tool its fuel or its pack. False: no such recipe.</summary>
        public static bool Apply(ICoreAPI api, ItemSlot[] slots, ItemSlot output, IRecipeBase recipe)
        {
            if (output.Itemstack == null || !Refuel(recipe) && !Swap(recipe)) return false;
            ItemStack tool = ToolSlot(slots)?.Itemstack, made = output.Itemstack;
            if (tool == null) return true;
            if (Refuel(recipe))
            {
                ItemSlot can = Find(slots, c => c is BlockLiquidContainerBase);
                int points = can == null ? 0 : Fill(tool, can.Itemstack, out _);
                made.Collectible.SetDurability(made, tool.Collectible.GetRemainingDurability(tool) + points);
                return true;
            }
            ItemSlot pack = Find(slots, c => c is ItemBatteryPack);
            if (pack == null) return true;
            made.Attributes.SetString(PackAttr, pack.Itemstack.Collectible.Code.ToString());
            made.Collectible.SetDurability(made, pack.Itemstack.Collectible.GetRemainingDurability(pack.Itemstack));
            return true;
        }

        public static bool Consume(ICoreAPI api, ItemSlot[] slots, IRecipeBase recipe)
        {
            if (!Refuel(recipe) && !Swap(recipe)) return false;
            ItemSlot toolSlot = ToolSlot(slots);
            if (toolSlot == null) return false;
            ItemStack tool = toolSlot.Itemstack;
            if (Refuel(recipe))
            {
                ItemSlot can = Find(slots, c => c is BlockLiquidContainerBase);
                if (can == null) return false;
                Fill(tool, can.Itemstack, out int portions);
                var box = (BlockLiquidContainerBase)can.Itemstack.Collectible;
                ItemStack liquid = box.GetContent(can.Itemstack);
                if (liquid == null) return true;
                liquid.StackSize -= portions;
                box.SetContent(can.Itemstack, liquid.StackSize > 0 ? liquid : null);
                can.MarkDirty();
            }
            else
            {
                ItemSlot pack = Find(slots, c => c is ItemBatteryPack);
                if (pack == null) return false;
                // the pack that was in the tool comes back with what was left in it
                CollectibleObject old = PackIn(api, tool);
                if (old == null) pack.TakeOut(1);
                else
                {
                    var back = new ItemStack(old);
                    back.Collectible.SetDurability(back, tool.Collectible.GetRemainingDurability(tool));
                    pack.Itemstack = back;
                }
                pack.MarkDirty();
            }
            toolSlot.Itemstack = null;
            toolSlot.MarkDirty();
            return true;
        }

        // ---- text

        /// <summary>Replaces the game's durability line of a tool with its fuel or battery.</summary>
        public static void Describe(ICoreAPI api, ItemStack tool, StringBuilder dsc)
        {
            int max = tool.Collectible.GetMaxDurability(tool), left = tool.Collectible.GetRemainingDurability(tool);
            string line = Lang.Get("Durability: {0} / {1}", left, max);
            string text;
            if (tool.Collectible is IPowerTool { Spec.Electric: true } or IBatteryPowered)
            {
                CollectibleObject pack = PackIn(api, tool);
                text = pack == null ? Lang.Get("outdoorpower:info-nopack") : Lang.Get("outdoorpower:info-pack", pack.GetHeldItemName(new ItemStack(pack)), Percent(left, max));
            }
            else text = Lang.Get("outdoorpower:info-fuel", Percent(left, max), (left / (float)Math.Max(1, max) * Tank(tool.Collectible)).ToString("0.00"));
            if (!Used(api)) text = Lang.Get("outdoorpower:info-fueloff");
            string all = dsc.ToString();
            int at = all.IndexOf(line, StringComparison.Ordinal);
            if (at < 0) { dsc.AppendLine(text); return; }
            dsc.Clear().Append(all, 0, at).Append(text).Append(all, at + line.Length, all.Length - at - line.Length);
        }

        static int Percent(int left, int max) => (int)Math.Round(100.0 * left / Math.Max(1, max));
    }
}
