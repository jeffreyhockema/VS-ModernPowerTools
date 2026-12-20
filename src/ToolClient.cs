using System;
using System.Collections.Generic;
using Vintagestory.API.Client;
using Vintagestory.API.Common;
using Vintagestory.API.Common.Entities;
using Vintagestory.API.Config;
using Vintagestory.API.MathTools;
using Vintagestory.GameContent;

namespace OutdoorPower
{
    /// <summary>
    /// Client side of the hand tools and of pushing a mower: turns the mouse into throttle messages, and shows every player's
    /// running tool (sound, moving parts, chips).
    /// </summary>
    public class ToolClient : IRenderer
    {
        const int ReachHighlightId = 78431;

        readonly OutdoorPowerSystem sys;
        readonly ICoreClientAPI capi;
        /// <summary>What this client shows of one player's tool.</summary>
        class Shown
        {
            public EngineView View;
            public string Model;
            /// <summary>Seconds into fitting a new part.</summary>
            public float Servicing;
        }

        readonly Dictionary<long, Shown> views = new();
        readonly List<long> gone = new();
        readonly HashSet<long> seen = new();
        bool throttle, stopForward, stopLeft, stopRight;
        float debrisIn, shakeIn;
        BlockPos highlighted;

        public double RenderOrder => 0.35;
        public int RenderRange => 0;

        public ToolClient(OutdoorPowerSystem sys, ICoreClientAPI capi)
        {
            this.sys = sys;
            this.capi = capi;
            capi.Event.RegisterRenderer(this, EnumRenderStage.Before, "outdoorpower-tools");
            capi.Event.RegisterGameTickListener(_ => Input(), 20);
            capi.Input.InWorldAction += OnInWorldAction;
            capi.Input.RegisterHotKey(OutdoorPowerSystem.EngineHotkey, Lang.Get("outdoorpower:hotkey-engine"), GlKeys.J, HotkeyType.CharacterControls);
            capi.Input.SetHotKeyHandler(OutdoorPowerSystem.EngineHotkey, _ => ToggleEngine());
        }

        EntityPlayer Me => capi.World.Player?.Entity;
        static ItemPowerTool HeldBy(EntityPlayer e) => e?.RightHandItemSlot?.Itemstack?.Collectible as ItemPowerTool;

        /// <summary>The mower this client's player is pushing.</summary>
        EntityLawnMower MyMower => Me == null ? null : EntityLawnMower.PushedBy(Me);

        bool ToggleEngine()
        {
            if (HeldBy(Me) == null && MyMower == null) return false;
            sys.Send(new EngineKeyMsg());
            return true;
        }

        void Input()
        {
            bool down = capi.Input.InWorldMouseButton.Left && !capi.IsGamePaused && (HeldBy(Me) != null || MyMower != null);
            if (down != throttle)
            {
                throttle = down;
                sys.Send(new ThrottleMsg { On = down });
            }
            PushPose();
            Obstacles();
            Highlight();
        }

        /// <summary>The mower's collision: what its nose runs into stops the one who pushes it.</summary>
        void Obstacles()
        {
            stopForward = stopLeft = stopRight = false;
            if (MyMower is not { } mower) return;
            EntityPlayer e = Me;
            double sx = Math.Sin(e.Pos.Yaw), sz = Math.Cos(e.Pos.Yaw);
            bool Hits(double ahead, double right) => EntityLawnMower.Blocked(capi.World.BlockAccessor, e.Pos.X + sx * ahead - sz * right, mower.Pos.Y, e.Pos.Z + sz * ahead + sx * right, e.Pos.Yaw, mower.Pos.Dimension);
            bool stuck = Hits(0, 0);   // turned into a corner: only the way back and the sides are left
            stopForward = stuck || Hits(0.15, 0);
            stopLeft = !stuck && Hits(0, -0.12);
            stopRight = !stuck && Hits(0, 0.12);
            if (stopForward) e.Controls.Forward = false;
            if (stopLeft) e.Controls.Left = false;
            if (stopRight) e.Controls.Right = false;
        }

        /// <summary>The server starts the pose for everyone else; the player's own body is animated by their own client.</summary>
        void PushPose()
        {
            if (Me is not { } e) return;
            EntityLawnMower mower = MyMower;
            EngineState s = mower == null ? EngineState.Off : EngineSync.State(mower.EngineValue);
            EntityLawnMower.Pose(e, mower != null, s is EngineState.PullFail or EngineState.PullCatch);
            // the bar does not follow the eyes up and down, so the hands must not either
            if (e.Properties.Client.Renderer is EntityPlayerShapeRenderer r && (mower != null) != (r.HeldItemPitchFollowOverride == 0)) r.HeldItemPitchFollowOverride = mower != null ? 0 : null;
        }

        void OnInWorldAction(EnumEntityAction action, bool on, ref EnumHandling handled)
        {
            if (on && (action == EnumEntityAction.Forward && stopForward || action == EnumEntityAction.Left && stopLeft || action == EnumEntityAction.Right && stopRight))
            {
                handled = EnumHandling.PreventDefault;
                return;
            }
            if (!on || action != EnumEntityAction.InWorldLeftMouseDown && action != EnumEntityAction.InWorldRightMouseDown || MyMower == null) return;
            handled = EnumHandling.PreventDefault;   // both hands are on the bar
            if (action == EnumEntityAction.InWorldRightMouseDown) sys.Send(new ReleaseMowerMsg());
        }

        /// <summary>The pole saw reaches past the normal picking range: outline what it would cut.</summary>
        void Highlight()
        {
            ItemPowerTool tool = HeldBy(Me);
            BlockPos at = null;
            if (tool != null && tool.Spec.ToolKind == ToolKind.PoleSaw && Aim(Me, tool.Spec.Reach) is { } sel && capi.World.Player.CurrentBlockSelection?.Position.Equals(sel.Position) != true)
            {
                EnumBlockMaterial m = capi.World.BlockAccessor.GetBlock(sel.Position).BlockMaterial;
                if (m is EnumBlockMaterial.Wood or EnumBlockMaterial.Leaves) at = sel.Position;
            }
            if (at == null && highlighted == null || at != null && at.Equals(highlighted)) return;
            highlighted = at?.Copy();
            var blocks = new List<BlockPos>();
            if (at != null) blocks.Add(at);
            capi.World.HighlightBlocks(capi.World.Player, ReachHighlightId, blocks, new List<int> { ColorUtil.ToRgba(60, 90, 200, 255) });
        }

        BlockSelection Aim(EntityPlayer e, float reach)
        {
            BlockSelection bsel = null;
            EntitySelection esel = null;
            capi.World.RayTraceForSelection(e.Pos.XYZ.Add(e.LocalEyePos), e.Pos.Pitch, e.Pos.Yaw, reach, ref bsel, ref esel, (p, b) => b.Id != 0 && !b.ForFluidsLayer, _ => false);
            return bsel;
        }

        public void OnRenderFrame(float dt, EnumRenderStage stage)
        {
            if (capi.IsGamePaused) return;
            dt = Math.Min(dt, 0.1f);
            debrisIn -= dt;
            bool debris = debrisIn <= 0 && sys.ClientConfig.Particles;
            if (debris) debrisIn = 0.05f;

            seen.Clear();
            foreach (IPlayer p in capi.World.AllOnlinePlayers)
            {
                EntityPlayer e = p.Entity;
                ItemPowerTool tool = HeldBy(e);
                if (tool == null) continue;
                int sync = e.WatchedAttributes.GetInt(EngineSync.Key);
                long id = e.EntityId;
                if (views.TryGetValue(id, out Shown v) && v.Model != tool.Spec.Model) { v.View.Dispose(); views.Remove(id); v = null; }
                if (v == null) views[id] = v = new Shown { View = new EngineView(capi, tool.Spec), Model = tool.Spec.Model };
                seen.Add(id);
                ItemStack stack = e.RightHandItemSlot.Itemstack;
                Vec3f look = e.Pos.GetViewVector();
                v.View.Update(dt, sync, e.Pos.X + look.X * 0.6, e.Pos.InternalY + 1.1, e.Pos.Z + look.Z * 0.6, sys.ClientConfig.EngineVolume);
                ToolFrame f = v.View.Frame;
                f.Shake *= sys.ClientConfig.Vibration;
                f.Kick *= sys.ClientConfig.Vibration;
                // fitting a part: the old one comes off, for a while there is none, then the new one is on
                v.Servicing = tool.IsServicing(e, e == Me) ? v.Servicing + dt : 0;
                float part = v.Servicing / ItemPowerTool.ServiceSeconds;
                f.Worn = part > 0.7f ? false : part > 0.35f || tool.IsDull(stack);
                ToolFrame.Store(stack, f);
                if (e == Me) Shake(dt, v.View);
                if (debris && v.View.Running) Show(e, tool, v.View, look);
            }
            if (views.Count == seen.Count) return;
            gone.Clear();
            foreach (long id in views.Keys) if (!seen.Contains(id)) gone.Add(id);
            foreach (long id in gone) { views[id].View.Dispose(); views.Remove(id); }
        }

        /// <summary>A trace of the engine in the operator's own view: hardly there at full speed, felt when it bites.</summary>
        void Shake(float dt, EngineView view)
        {
            float a = view.State switch { EngineState.Rev => 0.012f, EngineState.Cut => 0.04f, _ => 0 } * GameMath.Clamp(sys.ClientConfig.Vibration, 0, 2);
            // the game lets its shake fade by 1 a second: topped up each time it is gone
            if (a <= 0 || (shakeIn -= dt) > 0) return;
            capi.World.AddCameraShake(a);
            shakeIn = a;
        }

        readonly Matrixf held = new(), toEye = new();

        /// <summary>
        /// Where a point of the held tool's model is in the world, and which way a direction of the model points: what
        /// EntityShapeRenderer.RenderItem does with it, as of the last frame. False: the tool is not drawn.
        /// </summary>
        bool OnTool(EntityPlayer e, ItemPowerTool tool, Vec3f point, Vec3f dir, out Vec3d at, out Vec3f way)
        {
            at = null;
            way = null;
            AttachmentPointAndPose hand = e.AnimManager?.Animator?.GetAttachmentPointPose("RightHand");
            if (hand?.AttachPoint is not { } ap || e.Properties.Client.Renderer is not EntityShapeRenderer r) return false;
            ModelTransform t = tool.TpHandTransform;
            held.Set(r.ModelMat).Mul(hand.AnimModelMatrix).Translate(t.Origin.X, t.Origin.Y, t.Origin.Z).Scale(t.ScaleXYZ.X, t.ScaleXYZ.Y, t.ScaleXYZ.Z)
                .Translate(ap.PosX / 16 + t.Translation.X, ap.PosY / 16 + t.Translation.Y, ap.PosZ / 16 + t.Translation.Z)
                .Rotate((float)(ap.RotationX + t.Rotation.X) * GameMath.DEG2RAD, (float)(ap.RotationY + t.Rotation.Y) * GameMath.DEG2RAD, (float)(ap.RotationZ + t.Rotation.Z) * GameMath.DEG2RAD)
                .Translate(-t.Origin.X, -t.Origin.Y, -t.Origin.Z);
            Vec4f p = held.TransformVector(new Vec4f(point.X / 16, point.Y / 16, point.Z / 16, 1));
            Vec4f d = held.TransformVector(new Vec4f(dir.X, dir.Y, dir.Z, 0));
            if (e == Me && capi.World.Player.CameraMode == EnumCameraMode.FirstPerson && !capi.Settings.Bool["immersiveFpMode"])
            {
                // hands are drawn with their own field of view: bring the point to where it is seen
                float k = MathF.Tan(capi.Settings.Int["fieldOfView"] * GameMath.DEG2RAD / 2) / MathF.Tan(capi.Settings.Int["fpHandsFoV"] * GameMath.DEG2RAD / 2);
                toEye.Set(capi.Render.CameraMatrixOriginf);
                Vec4f v = toEye.TransformVector(p);
                v.X *= k;
                v.Y *= k;
                p = toEye.Invert().TransformVector(v);
            }
            Vec3d cam = Me.CameraPos;
            at = new Vec3d(p.X + cam.X, p.Y + cam.Y, p.Z + cam.Z);
            float len = MathF.Sqrt(d.X * d.X + d.Y * d.Y + d.Z * d.Z);
            way = len > 0 ? new Vec3f(d.X / len, d.Y / len, d.Z / len) : new Vec3f(0, 1, 0);
            return true;
        }

        static readonly Vec3f chipWay = new(0.95f, -0.3f, 0);

        void Show(EntityPlayer e, ItemPowerTool tool, EngineView view, Vec3f look)
        {
            ModelInfo model = tool.Model;
            if (capi.World.Rand.NextDouble() < 0.2 + 0.2 * view.Rpm + view.Puff && OnTool(e, tool, model.Point("exhaust"), model.Point("exhaustDir"), out Vec3d muffler, out Vec3f blow))
                Debris.Smoke(capi, muffler, blow, 0.5f + 3 * view.Puff);
            if (view.State < EngineState.Rev) return;
            BlockSelection sel = Aim(e, tool.Spec.Reach);
            if (sel == null) return;
            Block block = capi.World.BlockAccessor.GetBlock(sel.Position);
            Vec3d hit = sel.Position.ToVec3d().Add(sel.HitPosition);
            var back = new Vec3f(-look.X, 0, -look.Z);
            switch (block.BlockMaterial)
            {
                case EnumBlockMaterial.Stone or EnumBlockMaterial.Ore or EnumBlockMaterial.Metal or EnumBlockMaterial.Brick or EnumBlockMaterial.Ceramic:
                    if (!tool.IsDull(e.RightHandItemSlot.Itemstack)) Debris.Sparks(capi, hit, back);
                    break;
                case EnumBlockMaterial.Wood when tool.Spec.IsSaw && view.State == EngineState.Cut:
                    Debris.Chips(capi, hit, back, 1.8f, 1);
                    // the chain carries most of them along and throws them out under the engine
                    if (OnTool(e, tool, model.Point("cut"), chipWay, out Vec3d port, out Vec3f thrown)) Debris.Chips(capi, port, thrown, 2.4f, 0.6f);
                    break;
                case EnumBlockMaterial.Plant or EnumBlockMaterial.Leaves when view.State == EngineState.Cut:
                    Debris.Clippings(capi, block, sel.Position, hit, new Vec3f(look.Z * 1.5f, 1.2f, -look.X * 1.5f), 2);
                    break;
            }
        }

        public void Dispose()
        {
            capi.Event.UnregisterRenderer(this, EnumRenderStage.Before);
            capi.Input.InWorldAction -= OnInWorldAction;
            foreach (var v in views.Values) v.View.Dispose();
            views.Clear();
        }
    }
}
