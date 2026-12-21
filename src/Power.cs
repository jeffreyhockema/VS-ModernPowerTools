using System.Collections.Generic;
using Vintagestory.API.Common;
using Vintagestory.API.MathTools;

namespace OutdoorPower
{
    /// <summary>
    /// Power without wires (server): a running generator feeds chargers, bulbs and work lights within the setting's radius, as if
    /// extension cords ran to them. Each consumer asks for its watts about once a second; a generator takes requests until its
    /// rating is used up, and burns fuel by the load it had.
    /// </summary>
    public class Power
    {
        readonly Dictionary<BlockPos, BlockEntityGenerator> generators = new();
        readonly OutdoorPowerSystem sys;

        public Power(OutdoorPowerSystem sys) => this.sys = sys;

        public void Add(BlockEntityGenerator g) => generators[g.Pos] = g;
        public void Remove(BlockEntityGenerator g) { if (generators.TryGetValue(g.Pos, out var have) && have == g) generators.Remove(g.Pos); }

        /// <summary>Takes watts for the coming second from the nearest running generator in reach that can spare them.</summary>
        public bool Draw(BlockPos at, float watts)
        {
            float reach = sys.Config.PowerRadius, best = float.MaxValue;
            BlockEntityGenerator from = null;
            foreach (BlockEntityGenerator g in generators.Values)
            {
                if (!g.Running || g.Pos.dimension != at.dimension || g.Load + watts > g.Watts) continue;
                float d = g.Pos.DistanceTo(at);
                if (d <= reach && d < best) { best = d; from = g; }
            }
            if (from == null) return false;
            from.Load += watts;
            return true;
        }
    }
}
