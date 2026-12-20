using ProtoBuf;

namespace OutdoorPower
{
    /// <summary>Gameplay settings: ModConfig/outdoorpower.json on the server, sent to every client on join.</summary>
    [ProtoContract(ImplicitFields = ImplicitFields.AllPublic, SkipConstructor = true)]
    public class OpeConfig
    {
        /// <summary>false: the tools run without fuel.</summary>
        public bool UseFuel = true;
        /// <summary>Multiplies the fuel use of every engine.</summary>
        public float FuelUse = 1f;
        /// <summary>Multiplies the wear of chains, blades and trimmer line. 0 = they last forever.</summary>
        public float Wear = 1f;
        /// <summary>Multiplies how fast the saws cut.</summary>
        public float SawSpeed = 1f;
        /// <summary>true: an engine always starts on the first pull.</summary>
        public bool EasyStart = false;
        /// <summary>Seconds an engine idles in your hands before it shuts itself off (0 = never).</summary>
        public float IdleShutoffSeconds = 45f;
        /// <summary>Damage per hit of a running saw or blade to creatures (0 = none). Players are only hurt where PvP is on.</summary>
        public float CreatureDamage = 3f;
        /// <summary>Most blocks one felling cut brings down.</summary>
        public int MaxTreeBlocks = 2500;
        /// <summary>The mower slows its operator down by this share while it is cutting.</summary>
        public float MowerSlowdown = 0.12f;
        /// <summary>Bundles of dry grass the mower's bag holds.</summary>
        public int BagCapacity = 128;

        public void Sanitize()
        {
            FuelUse = Clamp(FuelUse, 0, 100);
            Wear = Clamp(Wear, 0, 100);
            SawSpeed = Clamp(SawSpeed, 0.05f, 50);
            IdleShutoffSeconds = Clamp(IdleShutoffSeconds, 0, 3600);
            CreatureDamage = Clamp(CreatureDamage, 0, 1000);
            MaxTreeBlocks = System.Math.Clamp(MaxTreeBlocks, 1, 2500);
            MowerSlowdown = Clamp(MowerSlowdown, 0, 0.9f);
            BagCapacity = System.Math.Clamp(BagCapacity, 1, 4096);
        }

        static float Clamp(float v, float lo, float hi) => float.IsFinite(v) ? System.Math.Clamp(v, lo, hi) : lo;
    }

    /// <summary>Presentation settings of this client: ModConfig/outdoorpower-client.json.</summary>
    public class OpeClientConfig
    {
        /// <summary>Loudness of the engines, 0 to 1.</summary>
        public float EngineVolume = 0.6f;
        /// <summary>Sawdust, clippings and exhaust smoke.</summary>
        public bool Particles = true;
        /// <summary>The tool shakes in your hands while the engine runs, 0 to 1.</summary>
        public float Vibration = 1f;
        /// <summary>Fuel and wear gauges next to the hotbar.</summary>
        public bool ShowGauges = true;
    }
}
