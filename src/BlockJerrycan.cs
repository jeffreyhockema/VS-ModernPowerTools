using System;
using Vintagestory.API.Common;
using Vintagestory.API.MathTools;
using Vintagestory.GameContent;

namespace OutdoorPower
{
    /// <summary>A 10 litre can that takes fuel and nothing else. Recipes that mix fuel into a can add to what is in it already.</summary>
    public class BlockJerrycan : BlockBucket
    {
        protected override string meshRefsCacheKey => "opeJerrycanMeshRefs" + Code;
        public override bool CanDrinkFrom => false;

        public override int TryPutLiquid(ItemStack containerStack, ItemStack liquidStack, float desiredLitres) =>
            Fuel.IsFuel(liquidStack) ? base.TryPutLiquid(containerStack, liquidStack, desiredLitres) : 0;

        public override int TryPutLiquid(BlockPos pos, ItemStack liquidStack, float desiredLitres) =>
            Fuel.IsFuel(liquidStack) ? base.TryPutLiquid(pos, liquidStack, desiredLitres) : 0;

        // the can stands at the angle it was put down; the plain bucket it is based on is round and need not care
        Cuboidf[] Turned(IBlockAccessor ba, BlockPos pos, Cuboidf[] boxes)
        {
            if (boxes == null || ba.GetBlockEntity(pos) is not BlockEntityBucket { MeshAngle: not 0 } can) return boxes;
            return Array.ConvertAll(boxes, b => b.RotatedCopy(0, can.MeshAngle * GameMath.RAD2DEG, 0, new Vec3d(0.5, 0, 0.5)));
        }

        public override Cuboidf[] GetSelectionBoxes(IBlockAccessor ba, BlockPos pos) => Turned(ba, pos, base.GetSelectionBoxes(ba, pos));
        public override Cuboidf[] GetCollisionBoxes(IBlockAccessor ba, BlockPos pos) => Turned(ba, pos, base.GetCollisionBoxes(ba, pos));

        static float LitresMade(IRecipeBase recipe)
        {
            ItemStack output = (recipe as GridRecipe)?.Output?.ResolvedItemStack;
            return output?.Collectible is BlockJerrycan can ? can.GetCurrentLitres(output) : 0;
        }

        public override bool MatchesForCrafting(ItemStack inputStack, IRecipeBase recipe, IRecipeIngredient ingredient)
        {
            float have = GetCurrentLitres(inputStack), made = LitresMade(recipe);
            // a can with fuel in it only goes into a recipe that tops it up; nothing may throw the fuel away
            if (have > 0 && (made <= 0 || have + made > CapacityLitres + 0.01f)) return false;
            return base.MatchesForCrafting(inputStack, recipe, ingredient);
        }

        public override void OnCreatedByCrafting(ItemSlot[] allInputSlots, ItemSlot outputSlot, IRecipeBase byRecipe)
        {
            base.OnCreatedByCrafting(allInputSlots, outputSlot, byRecipe);
            if (outputSlot.Itemstack == null || LitresMade(byRecipe) <= 0) return;
            foreach (ItemSlot slot in allInputSlots)
                if (slot.Itemstack?.Collectible is BlockJerrycan can && can.GetCurrentLitres(slot.Itemstack) is > 0 and var have)
                    SetCurrentLitres(outputSlot.Itemstack, Math.Min(CapacityLitres, GetCurrentLitres(outputSlot.Itemstack) + have));
        }
    }
}
