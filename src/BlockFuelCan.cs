using Vintagestory.API.Common;
using Vintagestory.API.MathTools;
using Vintagestory.GameContent;

namespace OutdoorPower
{
    /// <summary>
    /// A petrol can or jerrycan: a liquid container like a jug, for liquids that run an engine only (item attribute motorFuel),
    /// and nobody drinks from it. It fills petrol tools in the crafting grid (<see cref="Fuel"/>).
    /// </summary>
    public class BlockFuelCan : BlockLiquidContainerTopOpened
    {
        public override bool CanDrinkFrom => false;

        public override int TryPutLiquid(ItemStack containerStack, ItemStack liquidStack, float desiredLitres) =>
            Fuel.Factor(liquidStack) > 0 ? base.TryPutLiquid(containerStack, liquidStack, desiredLitres) : 0;

        public override int TryPutLiquid(BlockPos pos, ItemStack liquidStack, float desiredLitres) =>
            Fuel.Factor(liquidStack) > 0 ? base.TryPutLiquid(pos, liquidStack, desiredLitres) : 0;

        /// <summary>Stack attribute: litres of petrol a can sold by a trader or found comes with, filled in when it is first looked at.</summary>
        public const string FillAttr = "opeFill";

        public override ItemStack[] GetContents(IWorldAccessor world, ItemStack itemstack)
        {
            if (itemstack?.Attributes.HasAttribute(FillAttr) == true && world?.GetItem(new AssetLocation("outdoorpower", "petrolportion")) is { } petrol)
            {
                float litres = System.Math.Min((float)itemstack.Attributes.GetDecimal(FillAttr), CapacityLitres);   // JSON gives whole numbers as int
                itemstack.Attributes.RemoveAttribute(FillAttr);
                SetContents(itemstack, new[] { new ItemStack(petrol, (int)(litres * 100)) });
            }
            return base.GetContents(world, itemstack);
        }

        public override bool MatchesForCrafting(ItemStack inputStack, IRecipeBase recipe, IRecipeIngredient ingredient) =>
            Fuel.Wanted(api, inputStack, recipe) && base.MatchesForCrafting(inputStack, recipe, ingredient);
    }
}
