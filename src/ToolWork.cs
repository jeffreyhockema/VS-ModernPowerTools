using System.Collections.Generic;
using Vintagestory.API.Common;
using Vintagestory.API.Config;
using Vintagestory.API.MathTools;
using Vintagestory.GameContent;

namespace OutdoorPower
{
    /// <summary>What the rock and workshop tools do to the block in front of them: jackhammer, cut-off saw, angle grinder, circular saw, reciprocating saw.</summary>
    public partial class ToolSession
    {
        /// <summary>Seconds of hammering between two looks at the roof.</summary>
        const float RoofEvery = 0.5f;

        float roofIn = RoofEvery;
        /// <summary>This press of the button has turned a block into a chiselled one.</summary>
        bool shaped;

        static bool IsClutter(Block b) => b is BlockClutter;

        /// <summary>What the tool goes through; everything else it only runs against.</summary>
        static bool Takes(ToolKind kind, Block b) => kind switch
        {
            ToolKind.Jackhammer => IsHard(b) || b.BlockMaterial is EnumBlockMaterial.Ice or EnumBlockMaterial.Soil or EnumBlockMaterial.Gravel or EnumBlockMaterial.Sand,
            ToolKind.CutOffSaw => IsHard(b) || b.BlockMaterial == EnumBlockMaterial.Ice,
            ToolKind.Grinder => b.BlockMaterial == EnumBlockMaterial.Metal,
            ToolKind.CircularSaw => b.BlockMaterial == EnumBlockMaterial.Wood,
            ToolKind.RecipSaw => IsClutter(b) || b.BlockMaterial is EnumBlockMaterial.Wood or EnumBlockMaterial.Leaves or EnumBlockMaterial.Plant or EnumBlockMaterial.Cloth or EnumBlockMaterial.Metal,
            _ => false
        };

        bool Work(float dt, BlockSelection bsel, ItemSlot slot, EntityPlayer entity)
        {
            IBlockAccessor ba = sapi.World.BlockAccessor;
            ToolKind kind = tool.Spec.ToolKind;
            BlockPos pos = bsel.Position;
            Block block = ba.GetBlock(pos);

            bool shape = false;
            if (kind == ToolKind.Grinder)
            {
                if (block is BlockChisel) return true;   // the client takes the voxels off, see ItemAngleGrinder.Grind
                // one block for each press, so that a sweep along a wall does not turn all of it into chiselled blocks
                shape = (!shaped || cutting != null && cutting.Equals(pos)) && ItemAngleGrinder.CanShape(sapi, pos, block, player);
            }
            if (!shape && !Takes(kind, block) || block.RequiredMiningTier > slot.Itemstack.Collectible.ToolTier)
            {
                if (IsHard(block) && kind is ToolKind.CircularSaw or ToolKind.RecipSaw) Wear(dt * 2);
                Forget();
                return false;
            }
            if (!Allowed(pos))
            {
                if (cutting == null || !cutting.Equals(pos)) { Tell("error-claimed"); cutting = pos.Copy(); needed = 0; }
                return false;
            }

            float resistance = block.GetResistance(ba, pos);
            if (cutting == null || !cutting.Equals(pos) || needed <= 0)
            {
                Forget();
                cutting = pos.Copy();
                shaped |= shape;
                needed = shape ? 0.25f : tool.Spec.CutSeconds * GameMath.Clamp(resistance / (kind is ToolKind.Jackhammer or ToolKind.CutOffSaw || IsHard(block) ? 8f : 2.5f), 0.15f, 6f);
            }

            if (kind == ToolKind.Jackhammer && block.BlockMaterial is EnumBlockMaterial.Stone or EnumBlockMaterial.Ore) ShakeRoof(dt, entity);
            progress += dt * sys.Config.SawSpeed * (Creative ? 3 : 1);
            if (progress < needed)
            {
                if (!shape) ba.DamageBlock(pos, bsel.Face, dt / needed * resistance * 0.95f);
                return true;
            }

            if (shape) ItemAngleGrinder.Shape(sapi, pos, block, player);
            else
            {
                Take(kind, block, pos);
                Wear(GameMath.Clamp(resistance / 3, 0.25f, 1));
            }
            Forget();
            needed = 0;
            return true;
        }

        void Take(ToolKind kind, Block block, BlockPos pos)
        {
            IBlockAccessor ba = sapi.World.BlockAccessor;
            bool reinforced = sapi.ModLoader.GetModSystem<ModSystemBlockReinforcement>()?.IsReinforced(pos) == true;
            if (!reinforced && !Creative)
            {
                // (a block that stands free drops itself anyway)
                ItemStack whole = kind switch
                {
                    ToolKind.CutOffSaw when block.BlockMaterial == EnumBlockMaterial.Stone && block.GetBehavior<BlockBehaviorBreakIfFloating>() is { } b && !b.IsSurroundedByNonSolid(sapi.World, pos) => new ItemStack(block),
                    ToolKind.CircularSaw => Sawn(block),
                    _ => null
                };
                if (whole != null)
                {
                    ba.BreakBlock(pos, player, 0);
                    sapi.World.SpawnItemEntity(whole, pos.ToVec3d().Add(0.5, 0.5, 0.5));
                    return;
                }
                if (kind == ToolKind.RecipSaw && IsClutter(block) && block.GetBEBehavior<BEBehaviorShapeFromAttributes>(pos) is { } piece && piece.reparability >= 0
                    && sapi.World.Config.GetString("clutterObtainable", "ifrepaired") != "no" && sapi.World.Rand.NextDouble() < sys.Config.SalvageChance) piece.Collected = true;
            }
            ba.BreakBlock(pos, player);
        }

        /// <summary>What the circular saw makes of a block: boards from a log, beams from a debarked one, slabs from planks. The same yields as by hand.</summary>
        ItemStack Sawn(Block block)
        {
            string path = block.Code.Path, wood = block.Variant["wood"];
            if (wood == null || path.Contains("resin")) return null;
            (string code, int count) = path.StartsWith("log-") || path.StartsWith("logsection-") ? ("plank-" + wood, 12)
                : path.StartsWith("debarkedlog-") ? ("supportbeam-" + wood, 3)
                : path.StartsWith("planks-") ? ("plankslab-" + wood + "-down-free", 2) : (null, 0);
            if (code == null) return null;
            foreach (string domain in new HashSet<string> { block.Code.Domain, GlobalConstants.DefaultDomain })
            {
                var at = new AssetLocation(domain, code);
                CollectibleObject made = sapi.World.GetItem(at) as CollectibleObject ?? sapi.World.GetBlock(at);
                if (made != null) return new ItemStack(made, count);
            }
            return null;
        }

        /// <summary>The pounding goes through the rock: now and then it tests a block of the roof nearby, as digging next to it would.</summary>
        void ShakeRoof(float dt, EntityPlayer entity)
        {
            if (sys.Config.JackhammerCaveIns <= 0 || (roofIn -= dt * sys.Config.JackhammerCaveIns) > 0) return;
            roofIn = RoofEvery;
            IBlockAccessor ba = sapi.World.BlockAccessor;
            BlockPos feet = entity.Pos.AsBlockPos, p = feet.Copy();
            for (int attempt = 0; attempt < 8; attempt++)
            {
                int x = sapi.World.Rand.Next(7) - 3, z = sapi.World.Rand.Next(7) - 3;
                for (int y = 1; y <= 6; y++)
                {
                    p.Set(feet.X + x, feet.Y + y, feet.Z + z);
                    Block roof = ba.GetBlock(p);
                    if (roof.Id == 0) continue;
                    if (y == 1 || roof.GetBehavior<BlockBehaviorUnstableRock>() is not { } rock) break;
                    if (Allowed(p)) rock.CheckCollapsible(sapi.World, p.Copy());
                    return;
                }
            }
        }
    }
}
