using System;
using Vintagestory.API.MathTools;

namespace OutdoorPower
{
    /// <summary>
    /// A small pull-start engine on the server: cord pulls, the chance to catch, idling, throttle and fuel use. It knows
    /// nothing about who holds it; <see cref="ToolSession"/> and <see cref="EntityLawnMower"/> feed it every tick.
    /// </summary>
    public class Engine
    {
        /// <summary>Seconds one pull of the cord takes.</summary>
        public const float PullSeconds = 0.85f;
        /// <summary>An engine that ran less than this many seconds ago is warm and catches at once.</summary>
        const double WarmSeconds = 90;

        public EngineState State { get; private set; }
        /// <summary>Cord pulls so far (see EngineSync).</summary>
        public int Pulls { get; private set; }
        public bool Running => State >= EngineState.Idle;
        public bool Pulling => State == EngineState.PullFail || State == EngineState.PullCatch;
        public int Sync => EngineSync.Pack(State, Pulls);

        float timer;
        int failed;
        double offAt = -1e9;
        /// <summary>Litres used since the owner last took them off the tank.</summary>
        public float Burned;

        /// <summary>Starts one pull of the cord. False while a pull is under way or the engine runs.</summary>
        public bool Pull(double now, bool hasFuel, bool easy, Random rand)
        {
            if (State != EngineState.Off) return false;
            bool warm = now - offAt < WarmSeconds;
            bool catches = hasFuel && (easy || warm || failed >= 2 || rand.NextDouble() < 0.35 + 0.3 * failed);
            failed = catches ? 0 : failed + 1;
            Pulls++;
            timer = 0;
            State = catches ? EngineState.PullCatch : EngineState.PullFail;
            return true;
        }

        /// <summary>Kills the engine (or drops the cord).</summary>
        public void Stop(double now)
        {
            if (Running) offAt = now;
            State = EngineState.Off;
        }

        /// <summary>Advances the pull or burns fuel. cutting only matters with the throttle open.</summary>
        public void Tick(float dt, bool throttle, bool cutting, ToolSpec spec)
        {
            if (Pulling)
            {
                timer += dt;
                if (timer < PullSeconds) return;
                State = State == EngineState.PullCatch ? EngineState.Idle : EngineState.Off;
                return;
            }
            if (!Running) return;
            State = !throttle ? EngineState.Idle : cutting ? EngineState.Cut : EngineState.Rev;
            float burn = State switch { EngineState.Idle => spec.BurnIdle, EngineState.Rev => spec.BurnFull * 0.7f, _ => spec.BurnFull };
            Burned += burn * dt / 60f;
        }

        /// <summary>Fuel used since the last call.</summary>
        public float TakeBurned()
        {
            float b = Burned;
            Burned = 0;
            return GameMath.Max(0, b);
        }
    }
}
