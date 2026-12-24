using System;
using Vintagestory.API.Client;
using Vintagestory.API.Common;
using Vintagestory.API.Common.Entities;
using Vintagestory.API.MathTools;

namespace OutdoorPower
{
    /// <summary>Draws a mower: body, wheels that roll with the ground covered, spinning blade; and its sound and clippings.</summary>
    public class MowerRenderer : EntityRenderer
    {
        /// <summary>In the operator's own view the bar is that much further ahead, or it would hardly ever be in sight.</summary>
        const double FpAhead = 0.18;

        readonly EntityLawnMower mower;
        readonly OutdoorPowerSystem sys;
        readonly EngineView engine;
        ToolMeshes meshes;
        Vec3f axleF, axleR, exhaust, exhaustDir;
        float rF, rR;

        readonly Vec3d pos = new(double.NaN, 0, 0), target = new();
        float yaw, pitch, rollF, rollR, debrisIn;
        Vec3f move = new(), turn = new();
        bool inHand;
        double lastX, lastZ;
        readonly float[] model = Mat4f.Create(), wheel = Mat4f.Create(), shadow = Mat4f.Create();
        static readonly float[] scale = { EntityLawnMower.Scale * 16, EntityLawnMower.Scale * 16, EntityLawnMower.Scale * 16 };

        public MowerRenderer(Entity entity, ICoreClientAPI api) : base(entity, api)
        {
            mower = (EntityLawnMower)entity;
            sys = OutdoorPowerSystem.Of(api);
            engine = new EngineView(api, mower.Spec);
        }

        bool Load()
        {
            if (meshes != null) return true;
            meshes = (mower.ItemType as ItemLawnMower)?.Meshes;
            if (meshes == null) return false;
            ModelInfo m = meshes.Info;
            axleF = m.Point("axleFront");
            axleR = m.Point("axleRear");
            rF = m.Number("wheelRFront", 3);
            rR = m.Number("wheelRRear", 3.5f);
            exhaust = m.Point("exhaust");
            exhaustDir = m.Point("exhaustDir");
            return true;
        }

        static float Ease(float dt, float rate) => 1 - MathF.Exp(-dt * rate);

        public override void BeforeRender(float dt)
        {
            if (capi.IsGamePaused || !Load()) return;
            dt = Math.Min(dt, 0.1f);
            if (double.IsNaN(pos.X))
            {
                pos.Set(mower.Pos.X, mower.Pos.Y, mower.Pos.Z);
                yaw = mower.Pos.Yaw;
                lastX = pos.X;
                lastZ = pos.Z;
            }
            float wantPitch = mower.Pusher is { } e ? Pushed(e, dt) : Parked(dt);
            pitch += (GameMath.Clamp(wantPitch, -0.6f, 0.6f) - pitch) * Ease(dt, 10);

            // the wheels roll with the way covered along the heading; in a turn on the spot they stand
            double way = (pos.X - lastX) * Math.Sin(yaw) + (pos.Z - lastZ) * Math.Cos(yaw);
            lastX = pos.X;
            lastZ = pos.Z;
            if (Math.Abs(way) < 1)
            {
                rollF = (rollF + (float)(way / (rF * EntityLawnMower.Scale))) % GameMath.TWOPI;
                rollR = (rollR + (float)(way / (rR * EntityLawnMower.Scale))) % GameMath.TWOPI;
            }

            engine.Update(dt, mower.EngineValue, pos.X, pos.Y + 0.5, pos.Z, sys.ClientConfig.EngineVolume, bladeAtIdle: true);
            engine.Frame.LeverOn = engine.State != EngineState.Off;
            engine.Frame.BagFull = mower.Bag > sys.Config.BagCapacity * 0.35f;
            engine.Frame.Shake *= sys.ClientConfig.Vibration;
            engine.Frame.Kick *= sys.ClientConfig.Vibration;
            engine.Frame.Shiver(out move, out turn);
            Clippings(dt);
        }

        float Pushed(EntityPlayer e, float dt)
        {
            yaw = EntityLawnMower.Follow(yaw, e.Pos.Yaw, dt);
            e.BodyYaw = yaw;   // the operator squares up to the bar instead of only turning the head
            if (!EntityLawnMower.Place(capi.World.BlockAccessor, e.Pos.X, e.Pos.Y, e.Pos.Z, yaw, mower.Pos.Dimension, pos.Y, target, out float p)) return pitch;
            if (e == capi.World.Player.Entity && capi.World.Player.CameraMode == EnumCameraMode.FirstPerson)
                target.Add(Math.Sin(yaw) * FpAhead, 0, Math.Cos(yaw) * FpAhead);
            float k = inHand ? 1 : Ease(dt, 10);   // swings into the hands when it is grabbed, then stays there
            pos.X += (target.X - pos.X) * k;
            pos.Z += (target.Z - pos.Z) * k;
            pos.Y += (target.Y - pos.Y) * Ease(dt, 16);
            double dx = target.X - pos.X, dz = target.Z - pos.Z;
            if (dx * dx + dz * dz < 0.0025) inHand = true;
            return p;
        }

        float Parked(float dt)
        {
            inHand = false;
            yaw += GameMath.AngleRadDistance(yaw, mower.Pos.Yaw) * Ease(dt, 12);
            float k = Ease(dt, 14);
            pos.Set(pos.X + (mower.Pos.X - pos.X) * k, pos.Y + (mower.Pos.Y - pos.Y) * k, pos.Z + (mower.Pos.Z - pos.Z) * k);
            double sx = Math.Sin(yaw), sz = Math.Cos(yaw), af = EntityLawnMower.AxleFront, ar = EntityLawnMower.AxleRear;
            IBlockAccessor ba = capi.World.BlockAccessor;
            double f = EntityLawnMower.GroundAt(ba, pos.X + sx * af, pos.Y, pos.Z + sz * af, mower.Pos.Dimension);
            double r = EntityLawnMower.GroundAt(ba, pos.X - sx * ar, pos.Y, pos.Z - sz * ar, mower.Pos.Dimension);
            return double.IsNaN(f) || double.IsNaN(r) || Math.Abs(f - r) > 0.6 ? 0 : (float)Math.Atan2(f - r, af + ar);
        }

        void Clippings(float dt)
        {
            debrisIn -= dt;
            if (debrisIn > 0 || !sys.ClientConfig.Particles || !engine.Running) return;
            debrisIn = 0.06f;
            if (engine.Puff > 0.1f || capi.World.Rand.NextDouble() < 0.3) Debris.Smoke(capi, InWorld(exhaust), Turn(exhaustDir), 0.5f + 2.5f * engine.Puff);
            if (engine.State != EngineState.Cut) return;
            var under = new BlockPos((int)Math.Floor(pos.X), (int)Math.Floor(pos.Y + 0.05), (int)Math.Floor(pos.Z), mower.Pos.Dimension);
            Block grass = capi.World.BlockAccessor.GetBlock(under);
            if (!Plants.IsGrass(grass)) grass = capi.World.GetBlock(new AssetLocation("tallgrass-medium-free"));
            if (grass != null) Debris.Clippings(capi, grass, under, pos.AddCopy(0, 0.12, 0), new Vec3f(0, 0.5f, 0), 1.5f);
        }

        /// <summary>A point of the model in the world.</summary>
        Vec3d InWorld(Vec3f p)
        {
            Vec3f d = Turn(new Vec3f(p.X - 8, p.Y, p.Z - 8));
            return pos.AddCopy(d.X * EntityLawnMower.Scale, d.Y * EntityLawnMower.Scale, d.Z * EntityLawnMower.Scale);
        }

        Vec3f Turn(Vec3f d)
        {
            float a = yaw + GameMath.PIHALF, c = MathF.Cos(a), s = MathF.Sin(a);
            return new Vec3f(d.X * c + d.Z * s, d.Y, -d.X * s + d.Z * c);
        }

        static bool IsBody(string group) => !group.StartsWith("Wheels");

        public override void DoRender3DOpaque(float dt, bool isShadowPass)
        {
            if (meshes == null || double.IsNaN(pos.X)) return;
            MultiTextureMeshRef body = meshes.Get(engine.Frame, IsBody, "body");
            MultiTextureMeshRef front = meshes.Get(default, g => g == "WheelsFront", "front");
            MultiTextureMeshRef rear = meshes.Get(default, g => g == "WheelsRear", "rear");
            if (body == null) return;

            Vec3d cam = capi.World.Player.Entity.CameraPos;
            Mat4f.Identity(model);
            Mat4f.Translate(model, model, (float)(pos.X - cam.X), (float)(pos.Y - cam.Y) + move.Y, (float)(pos.Z - cam.Z));
            Mat4f.RotateY(model, model, yaw + GameMath.PIHALF);   // the model's front is -X
            Mat4f.RotateZ(model, model, -pitch + turn.Z * 0.4f * GameMath.DEG2RAD);
            Mat4f.RotateX(model, model, turn.X * 0.5f * GameMath.DEG2RAD);
            Mat4f.Scale(model, model, scale);
            Mat4f.Translate(model, model, -0.5f, 0, -0.5f);

            IRenderAPI rpi = capi.Render;
            if (isShadowPass)
            {
                Shadow(rpi, body, model);
                if (front != null) Shadow(rpi, front, Wheel(axleF, rollF));
                if (rear != null) Shadow(rpi, rear, Wheel(axleR, rollR));
                return;
            }
            rpi.GlDisableCullFace();
            IStandardShaderProgram prog = rpi.PreparedStandardShader((int)Math.Floor(pos.X), (int)Math.Floor(pos.Y + 0.5), (int)Math.Floor(pos.Z));
            prog.NormalShaded = 1;
            prog.ViewMatrix = rpi.CameraMatrixOriginf;
            prog.ProjectionMatrix = rpi.CurrentProjectionMatrix;
            Draw(rpi, prog, body, model);
            if (front != null) Draw(rpi, prog, front, Wheel(axleF, rollF));
            if (rear != null) Draw(rpi, prog, rear, Wheel(axleR, rollR));
            prog.Stop();
            rpi.GlEnableCullFace();
        }

        static void Draw(IRenderAPI rpi, IStandardShaderProgram prog, MultiTextureMeshRef mesh, float[] m)
        {
            prog.ModelMatrix = m;
            rpi.RenderMultiTextureMesh(mesh, "tex");
        }

        void Shadow(IRenderAPI rpi, MultiTextureMeshRef mesh, float[] m)
        {
            Mat4f.Mul(shadow, rpi.CurrentModelviewMatrix, m);
            Mat4f.Mul(shadow, rpi.CurrentProjectionMatrix, shadow);
            rpi.CurrentActiveShader.UniformMatrix("mvpMatrix", shadow);
            rpi.CurrentActiveShader.Uniform("origin", 0f, 0f, 0f);
            rpi.RenderMultiTextureMesh(mesh, "tex2d");
        }

        float[] Wheel(Vec3f axle, float angle)
        {
            Mat4f.Translate(wheel, model, axle.X / 16, axle.Y / 16, 0);
            Mat4f.RotateZ(wheel, wheel, angle);
            Mat4f.Translate(wheel, wheel, -axle.X / 16, -axle.Y / 16, 0);
            return wheel;
        }

        public override void Dispose() => engine.Dispose();   // the meshes belong to the item
    }
}
