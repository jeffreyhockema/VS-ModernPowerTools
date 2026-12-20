using Vintagestory.API.Common;

namespace OutdoorPower
{
    public enum ToolKind { Chainsaw, PoleSaw, Trimmer, BrushCutter, Mower, Jackhammer, CutOffSaw, Grinder, CircularSaw, RecipSaw }

    /// <summary>What an engine is doing; synced to every client (see <see cref="EngineSync"/>).</summary>
    public enum EngineState { Off = 0, PullFail = 1, PullCatch = 2, Idle = 3, Rev = 4, Cut = 5 }

    /// <summary>Numbers of one tool, from attributes.ope of its itemtype.</summary>
    public class ToolSpec
    {
        public string Kind = "Chainsaw";
        /// <summary>Anchor file, sound folder and pose set of the tool.</summary>
        public string Model = "chainsaw";
        /// <summary>Share of its durability the tool gets back for one lot of material in the crafting grid.</summary>
        public float RepairShare = 0.25f;
        /// <summary>How far the tool reaches from the eyes, blocks.</summary>
        public float Reach = 4.5f;
        /// <summary>Seconds for a single log (wood), a block of rock (rock tools) or a plant (trimmers).</summary>
        public float CutSeconds = 0.5f;
        /// <summary>Trimmers and mower: radius of the cut, blocks.</summary>
        public float CutRadius = 1.3f;
        /// <summary>Share of a plant's normal drops that survives.</summary>
        public float DropShare = 1f;

        /// <summary>Runs on its battery: no cord, no idling, no smoke.</summary>
        public bool Electric = false;
        /// <summary>How hard it shakes, 1 = a chainsaw.</summary>
        public float Shake = 1f;

        public ToolKind ToolKind { get; private set; }
        public bool IsSaw => ToolKind == ToolKind.Chainsaw || ToolKind == ToolKind.PoleSaw;

        public bool CutsPlants => ToolKind is ToolKind.Trimmer or ToolKind.BrushCutter;
        /// <summary>A chain, blade or chisel that runs along the tool (the model's Chain groups) instead of a disc that turns (Spin).</summary>
        public bool Reciprocates => IsSaw || ToolKind is ToolKind.Jackhammer or ToolKind.RecipSaw;

        public static ToolSpec Of(CollectibleObject obj)
        {
            ToolSpec s = obj.Attributes?["ope"].AsObject<ToolSpec>(null, obj.Code.Domain) ?? new ToolSpec();
            s.ToolKind = System.Enum.TryParse(s.Kind, true, out ToolKind k) ? k : ToolKind.Chainsaw;
            return s;
        }
    }

    /// <summary>
    /// The engine state as one int in the watched attributes of whoever runs it (a player or a mower). The upper bits count
    /// the pulls of the cord, so that two failed pulls in a row are two events.
    /// </summary>
    public static class EngineSync
    {
        public const string Key = "opeEngine";
        /// <summary>Cutting through a standing tree: as <see cref="EngineState.Cut"/>, but the saw is held level.</summary>
        const int Fell = 6;
        public static EngineState State(int v) => (v & 7) == Fell ? EngineState.Cut : (EngineState)(v & 7);
        public static bool Felling(int v) => (v & 7) == Fell;
        public static int WithFelling(int v) => State(v) == EngineState.Cut ? v & ~7 | Fell : v;
        public static int Pulls(int v) => v >> 3;
        public static int Pack(EngineState s, int pulls) => (int)s | (pulls & 0xffff) << 3;
    }
}
