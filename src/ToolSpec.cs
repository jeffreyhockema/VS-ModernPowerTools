using Vintagestory.API.Common;

namespace OutdoorPower
{
    public enum ToolKind { Chainsaw, PoleSaw, Trimmer, BrushCutter, Mower }

    /// <summary>What an engine is doing; synced to every client (see <see cref="EngineSync"/>).</summary>
    public enum EngineState { Off = 0, PullFail = 1, PullCatch = 2, Idle = 3, Rev = 4, Cut = 5 }

    /// <summary>Numbers of one tool, from attributes.ope of its itemtype.</summary>
    public class ToolSpec
    {
        public string Kind = "Chainsaw";
        /// <summary>Anchor file, sound folder and pose set of the tool.</summary>
        public string Model = "chainsaw";
        public float TankLitres = 0.5f;
        /// <summary>Litres per minute at idle / at full throttle.</summary>
        public float BurnIdle = 0.006f, BurnFull = 0.05f;
        /// <summary>The wear part: item that restores the tool's durability.</summary>
        public string Part = "";
        /// <summary>How far the tool reaches from the eyes, blocks.</summary>
        public float Reach = 4.5f;
        /// <summary>Saws: seconds for a single log. Trimmers: seconds per plant.</summary>
        public float CutSeconds = 0.5f;
        /// <summary>Trimmers and mower: radius of the cut, blocks.</summary>
        public float CutRadius = 1.3f;
        /// <summary>Share of a plant's normal drops that survives.</summary>
        public float DropShare = 1f;
        public bool FourStroke;

        public ToolKind ToolKind { get; private set; }
        public bool IsSaw => ToolKind == ToolKind.Chainsaw || ToolKind == ToolKind.PoleSaw;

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
        public static EngineState State(int v) => (EngineState)(v & 7);
        public static int Pulls(int v) => v >> 3;
        public static int Pack(EngineState s, int pulls) => (int)s | (pulls & 0xffff) << 3;
    }
}
