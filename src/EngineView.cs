using System;
using Vintagestory.API.Client;
using Vintagestory.API.Common;
using Vintagestory.API.MathTools;

namespace OutdoorPower
{
    /// <summary>
    /// What one engine looks and sounds like on this client: reads the synced state, mixes the idle / rev / cut loops, plays the
    /// cord pulls and turns the state into a <see cref="ToolFrame"/>. One per running tool or mower.
    /// </summary>
    public class EngineView : IDisposable
    {
        static readonly string[] loopNames = { "idle", "rev", "cut" };

        readonly ICoreClientAPI capi;
        readonly string sounds;
        readonly bool saw;
        readonly ILoadedSound[] loops = new ILoadedSound[3];
        readonly float[] gain = new float[3];
        readonly bool[] missing = new bool[3];
        int last = -1;
        double phase, pullAt = -9;
        float load;

        /// <summary>0 at a standstill, 1 at full speed; eased, the cutter runs up and down.</summary>
        public float Rpm { get; private set; }
        public EngineState State { get; private set; }
        public bool Running => State >= EngineState.Idle;
        public ToolFrame Frame;

        public EngineView(ICoreClientAPI capi, ToolSpec spec)
        {
            this.capi = capi;
            sounds = "sounds/" + spec.Model + "/";
            saw = spec.IsSaw;
        }

        public void Update(float dt, int sync, double x, double y, double z, float volume, bool bladeAtIdle = false)
        {
            double now = capi.InWorldEllapsedMilliseconds / 1000.0;
            State = EngineSync.State(sync);
            if (last >= 0 && sync != last) Events(EngineSync.State(last), EngineSync.Pulls(last), EngineSync.Pulls(sync), x, y, z, volume, now);
            last = sync;

            float target = State switch { EngineState.Idle => bladeAtIdle ? 0.8f : 0.12f, EngineState.Rev => 1f, EngineState.Cut => 0.93f, _ => 0f };
            Rpm += (target - Rpm) * (1 - MathF.Exp(-dt * (target > Rpm ? 9 : 4)));
            load += ((State == EngineState.Cut ? 1 : 0) - load) * (1 - MathF.Exp(-dt * 10));

            bool on = Running;
            Mix(0, on ? 1 - Smooth((Rpm - 0.12f) / 0.45f) : 0, 0.95f + Rpm * 0.4f, dt, x, y, z, volume);
            Mix(1, on ? Smooth((Rpm - 0.12f) / 0.45f) * (1 - load) : 0, 0.78f + 0.22f * Rpm, dt, x, y, z, volume);
            Mix(2, on ? Smooth((Rpm - 0.12f) / 0.45f) * load : 0, 0.85f + 0.15f * Rpm + 0.015f * MathF.Sin((float)now * 5.3f), dt, x, y, z, volume);

            // the cutter turns from a little above idle on (clutch), and shows its blurred frames then
            bool turns = Rpm > 0.3f;
            phase += dt * (turns ? 26 + 14 * Rpm : 0);
            Frame.Chain = saw && turns ? (int)phase & 3 : 0;
            Frame.Spin = !saw && turns ? 1 + ((int)phase & 3) : 0;
            double pulled = (now - pullAt) / Engine.PullSeconds;
            Frame.CordOut = pulled > 0.25 && pulled < 0.7;
            Frame.Shake = !on ? 0 : 0.35f + 0.5f * Rpm + 0.4f * load;
        }

        void Events(EngineState was, int pullsBefore, int pulls, double x, double y, double z, float volume, double now)
        {
            bool wasOn = was >= EngineState.Idle;
            if (pulls != pullsBefore && State is EngineState.PullFail or EngineState.PullCatch)
            {
                pullAt = now;
                Once(State == EngineState.PullCatch ? "start" : capi.World.Rand.Next(2) == 0 ? "pull1" : "pull2", x, y, z, volume);
            }
            if (wasOn && State == EngineState.Off) Once("stop", x, y, z, volume);
        }

        void Once(string name, double x, double y, double z, float volume) =>
            capi.World.PlaySoundAt(new AssetLocation("outdoorpower", sounds + name), x, y, z, null, 0.97f + 0.06f * (float)capi.World.Rand.NextDouble(), 32, volume);

        static float Smooth(float t)
        {
            t = GameMath.Clamp(t, 0, 1);
            return t * t * (3 - 2 * t);
        }

        void Mix(int i, float want, float pitch, float dt, double x, double y, double z, float volume)
        {
            gain[i] += (want - gain[i]) * (1 - MathF.Exp(-dt * 12));
            if (gain[i] < 0.01f && want <= 0)
            {
                gain[i] = 0;
                if (loops[i] is { IsPlaying: true } quiet) quiet.Stop();
                return;
            }
            ILoadedSound s = loops[i] ??= Load(i, x, y, z);
            if (s == null) return;
            s.SetPosition((float)x, (float)y, (float)z);
            s.SetPitch(pitch);
            s.SetVolume(GameMath.Clamp(gain[i] * volume, 0, 1));
            if (!s.IsPlaying) s.Start();
        }

        ILoadedSound Load(int i, double x, double y, double z)
        {
            if (missing[i]) return null;
            ILoadedSound s = capi.World.LoadSound(new SoundParams
            {
                Location = new AssetLocation("outdoorpower", sounds + loopNames[i] + ".ogg"), ShouldLoop = true, DisposeOnFinish = false,
                Position = new Vec3f((float)x, (float)y, (float)z), Range = 48, ReferenceDistance = 4, Volume = 0, SoundType = EnumSoundType.Entity
            });
            missing[i] = s == null;
            return s;
        }

        public void Dispose()
        {
            for (int i = 0; i < loops.Length; i++)
            {
                loops[i]?.Stop();
                loops[i]?.Dispose();
                loops[i] = null;
            }
        }
    }
}
