using ProtoBuf;

namespace OutdoorPower
{
    /// <summary>Gameplay settings: ModConfig/outdoorpower.json on the server, sent to every client on join.</summary>
    [ProtoContract(ImplicitFields = ImplicitFields.AllPublic, SkipConstructor = true)]
    public class OpeConfig
    {
        /// <summary>Multiplies the fuel and battery charge the tools use (they never wear). 0 = no fuel needed at all.</summary>
        public float FuelUse = 1f;
        /// <summary>Multiplies how fast the saws and the jackhammer work.</summary>
        public float SawSpeed = 1f;
        /// <summary>true: an engine always starts on the first pull.</summary>
        public bool EasyStart = false;
        /// <summary>Seconds an engine idles in your hands before it shuts itself off (0 = never).</summary>
        public float IdleShutoffSeconds = 12f;
        /// <summary>Damage per hit of a running saw or blade to creatures (0 = none). Players are only hurt where PvP is on.</summary>
        public float CreatureDamage = 3f;
        /// <summary>Most blocks one felling cut brings down.</summary>
        public int MaxTreeBlocks = 2500;
        /// <summary>Hammering rock shakes the roof: multiplies how often that brings unsupported rock down (0 = never more than normal mining).
        /// Needs cave-ins switched on in the world.</summary>
        public float JackhammerCaveIns = 1f;
        /// <summary>Chance (0 to 1) that the reciprocating saw takes a piece of ruin clutter down in one piece.</summary>
        public float SalvageChance = 0.5f;
        /// <summary>Blocks a running generator's power reaches: chargers, bulbs and work lights within this distance are fed.</summary>
        public float PowerRadius = 50;
        /// <summary>Multiplies how often fuel cans turn up in the ruins of the Real World mod (0 = none). With FuelUse 0 there are none either.</summary>
        public float RuinFuelLootMult = 1f;
        /// <summary>The mower slows its operator down by this share while it is cutting.</summary>
        public float MowerSlowdown = 0.12f;
        /// <summary>Bundles of dry grass the mower's bag holds.</summary>
        public int BagCapacity = 128;
        /// <summary>Liquids that run the engines, besides our petrol: litres of petrol one litre is worth. The game's Aqua Vitae, and
        /// other mods' petrol where they are installed (codes of mods that are not there are ignored).</summary>
        public System.Collections.Generic.Dictionary<string, float> MotorFuels = new()
        {
            ["game:alcoholportion"] = 0.6f,
            ["vinteng:gasolineportion"] = 1f,
            ["petroleum:gasolineportion"] = 1f,
            ["hexsmech:gasolineportion"] = 1f,
            ["tillerworks:fuelportion"] = 0.9f,
        };
        /// <summary>Which defaults this file was written with.</summary>
        public int Version = 1;

        public void Sanitize()
        {
            if (Version < 2 && IdleShutoffSeconds == 45) IdleShutoffSeconds = 12;   // the old default, from when a key stopped the engine
            Version = 3;
            FuelUse = Clamp(FuelUse, 0, 100);
            SawSpeed = Clamp(SawSpeed, 0.05f, 50);
            IdleShutoffSeconds = Clamp(IdleShutoffSeconds, 0, 3600);
            CreatureDamage = Clamp(CreatureDamage, 0, 1000);
            MaxTreeBlocks = System.Math.Clamp(MaxTreeBlocks, 1, 2500);
            JackhammerCaveIns = Clamp(JackhammerCaveIns, 0, 100);
            SalvageChance = Clamp(SalvageChance, 0, 1);
            PowerRadius = Clamp(PowerRadius, 1, 256);
            RuinFuelLootMult = Clamp(RuinFuelLootMult, 0, 100);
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
        /// <summary>How much the tool shakes in your hands while the engine runs: 0 = not at all, 1 = as meant, up to 2.</summary>
        public float Vibration = 1f;

        public void Sanitize()
        {
            EngineVolume = float.IsFinite(EngineVolume) ? System.Math.Clamp(EngineVolume, 0, 1) : 0.6f;
            Vibration = float.IsFinite(Vibration) ? System.Math.Clamp(Vibration, 0, 2) : 1f;
        }
    }
}
