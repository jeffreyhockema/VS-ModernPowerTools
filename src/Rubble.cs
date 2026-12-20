using System.Collections.Generic;
using Vintagestory.API.Common;
using Vintagestory.API.MathTools;
using Vintagestory.API.Server;
using Vintagestory.API.Util;

namespace OutdoorPower
{
    /// <summary>
    /// What is left of masonry under the jackhammer: loose bricks and stones instead of the whole block the game hands out.
    /// The list is config/rubble.json; plain walls of other mods are recognised by what they are called and made of.
    /// </summary>
    public class Rubble
    {
        class Rule
        {
            public string[] Blocks = System.Array.Empty<string>();
            public string Item;
            public float Quantity = 1;
        }

        static readonly Rule Bricks = new() { Item = "burnedbrick-red", Quantity = 1.25f }, Stones = new() { Item = "stone-{rock}", Quantity = 2.5f };

        readonly ICoreServerAPI sapi;
        readonly Rule[] rules;

        public Rubble(ICoreServerAPI sapi)
        {
            this.sapi = sapi;
            rules = sapi.Assets.TryGet(new AssetLocation("outdoorpower", "config/rubble.json"))?.ToObject<Rule[]>() ?? System.Array.Empty<Rule>();
        }

        /// <summary>The pieces of the block (none is possible), or null: it is no masonry and drops what it always does.</summary>
        public ItemStack[] Of(Block block, BlockPos pos, IPlayer player)
        {
            // only what would come out as a block: damaged bricks and natural rock already fall apart by themselves
            ItemStack[] drops = block.GetDrops(sapi.World, pos, player);
            if (drops is not { Length: 1 } || drops[0]?.Block == null || Find(block) is not { } rule) return null;

            string code = rule.Item;
            foreach (KeyValuePair<string, string> v in block.Variant) code = code.Replace("{" + v.Key + "}", v.Value);
            // mossy and mixed walls have no rock of their own
            Item item = sapi.World.GetItem(new AssetLocation(code)) ?? (rule.Item.StartsWith("stone-") ? sapi.World.GetItem(new AssetLocation("stone-granite")) : null);
            if (item == null) return null;
            int count = (int)rule.Quantity;
            if (sapi.World.Rand.NextDouble() < rule.Quantity - count) count++;
            return count > 0 ? new[] { new ItemStack(item, count) } : System.Array.Empty<ItemStack>();
        }

        Rule Find(Block block)
        {
            if (block.Code.Domain == "game")
            {
                foreach (Rule rule in rules) foreach (string pattern in rule.Blocks) if (WildcardUtil.Match(pattern, block.Code.Path)) return rule;
                return null;
            }
            if (block.EntityClass != null || !block.SideSolid.All || block.BlockMaterial is not (EnumBlockMaterial.Stone or EnumBlockMaterial.Brick or EnumBlockMaterial.Ceramic)) return null;
            return block.Variant.ContainsKey("rock") ? Stones : block.Code.Path.Contains("brick") ? Bricks : null;
        }
    }
}
