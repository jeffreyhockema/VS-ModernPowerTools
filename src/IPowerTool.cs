using Vintagestory.API.Common;
using Vintagestory.API.Common.Entities;

namespace OutdoorPower
{
    /// <summary>A machine that is worked in the hands: <see cref="ItemPowerTool"/>, and <see cref="ItemAngleGrinder"/>, which the game must take for a chisel.</summary>
    public interface IPowerTool
    {
        ToolSpec Spec { get; }
        /// <summary>Anchor points of the model (client).</summary>
        ModelInfo Model { get; }

        static IPowerTool In(ItemSlot slot) => slot?.Itemstack?.Collectible as IPowerTool;

        /// <summary>The pose of whoever holds it: ope-(model)-hold, rev, cut, fell or pull.</summary>
        static string Pose(ToolSpec spec, Entity e)
        {
            int engine = e.WatchedAttributes.GetInt(EngineSync.Key);
            string state = EngineSync.State(engine) switch
            {
                EngineState.PullFail or EngineState.PullCatch when !spec.Electric => "pull",
                EngineState.Rev => "rev",
                EngineState.Cut => spec.ToolKind == ToolKind.Chainsaw && EngineSync.Felling(engine) ? "fell" : "cut",
                _ => "hold"
            };
            return "ope-" + spec.Model + "-" + state;
        }
    }
}
