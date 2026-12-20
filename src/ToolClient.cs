using System;
using System.Collections.Generic;
using Vintagestory.API.Client;
using Vintagestory.API.Common;
using Vintagestory.API.Common.Entities;
using Vintagestory.API.Config;
using Vintagestory.API.MathTools;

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
        readonly Dictionary<long, (EngineView view, string model)> views = new();
        readonly List<long> gone = new();
        readonly HashSet<long> seen = new();
        readonly HudGauges hud;
        bool throttle, stopForward, stopLeft, stopRight;
        float debrisIn;
        BlockPos highlighted;

        public double RenderOrder => 0.35;
        public int RenderRange => 0;

        public ToolClient(OutdoorPowerSystem sys, ICoreClientAPI capi)
        {
            this.sys = sys;
            this.capi = capi;
            hud = new HudGauges(capi);
            capi.Event.RegisterRenderer(this, EnumRenderStage.Before, "outdoorpower-tools");
            capi.Event.RegisterGameTickListener(_ => Input(), 20);
            capi.Event.RegisterGameTickListener(_ => Gauges(), 200);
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
            if (Me?.AnimManager is not { } anims) return;
            bool want = MyMower != null, on = anims.IsAnimationActive(EntityLawnMower.PushPose);
            if (want && !on) anims.StartAnimation(EntityLawnMower.PushPose);
            else if (!want && on) anims.StopAnimation(EntityLawnMower.PushPose);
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

        void Gauges()
        {
            ItemSlot slot = Me?.RightHandItemSlot;
            EntityLawnMower mower = MyMower;
            if (!sys.ClientConfig.ShowGauges || Me is not { Alive: true }) hud.Hide();
            else if (mower != null) hud.Show(sys.Config.UseFuel ? mower.FuelLitres / mower.Spec.TankLitres : -1, mower.Blade / (float)Math.Max(1, mower.BladeMax), mower.Bag / (float)sys.Config.BagCapacity, "mower");
            else if (slot?.Itemstack?.Collectible is ItemPowerTool tool)
                hud.Show(sys.Config.UseFuel ? tool.GetFuel(slot.Itemstack) / tool.Spec.TankLitres : -1, tool.GetRemainingDurability(slot.Itemstack) / (float)Math.Max(1, tool.GetMaxDurability(slot.Itemstack)), -1, tool.Spec.Model);
            else hud.Hide();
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
                if (views.TryGetValue(id, out var v) && v.model != tool.Spec.Model) { v.view.Dispose(); views.Remove(id); v = default; }
                if (v.view == null)
                {
                    if (EngineSync.State(sync) == EngineState.Off) { ToolFrame.Store(e.RightHandItemSlot.Itemstack, default); }
                    views[id] = v = (new EngineView(capi, tool.Spec), tool.Spec.Model);
                }
                seen.Add(id);
                Vec3f look = e.Pos.GetViewVector();
                double x = e.Pos.X + look.X * 0.6, y = e.Pos.InternalY + 1.1, z = e.Pos.Z + look.Z * 0.6;
                v.view.Update(dt, sync, x, y, z, sys.ClientConfig.EngineVolume);
                ToolFrame f = v.view.Frame;
                f.Shake *= sys.ClientConfig.Vibration;
                ToolFrame.Store(e.RightHandItemSlot.Itemstack, f);
                if (debris && v.view.Running) Show(e, tool, v.view, look, new Vec3d(x, y, z));
            }
            if (views.Count == seen.Count) return;
            gone.Clear();
            foreach (long id in views.Keys) if (!seen.Contains(id)) gone.Add(id);
            foreach (long id in gone) { views[id].view.Dispose(); views.Remove(id); }
        }

        void Show(EntityPlayer e, ItemPowerTool tool, EngineView view, Vec3f look, Vec3d engine)
        {
            if (capi.World.Rand.NextDouble() < 0.15 + 0.25 * view.Rpm)
                Debris.Smoke(capi, engine.AddCopy(look.Z * 0.25, -0.15, -look.X * 0.25), new Vec3f(look.Z, 0, -look.X), 0.5f);
            if (view.State < EngineState.Rev) return;
            BlockSelection sel = Aim(e, tool.Spec.Reach);
            if (sel == null) return;
            Block block = capi.World.BlockAccessor.GetBlock(sel.Position);
            Vec3d hit = sel.Position.ToVec3d().Add(sel.HitPosition);
            var back = new Vec3f(-look.X, 0, -look.Z);
            switch (block.BlockMaterial)
            {
                case EnumBlockMaterial.Stone or EnumBlockMaterial.Ore or EnumBlockMaterial.Metal or EnumBlockMaterial.Brick or EnumBlockMaterial.Ceramic:
                    Debris.Sparks(capi, hit, back);
                    break;
                case EnumBlockMaterial.Wood when tool.Spec.IsSaw:
                    if (view.State == EngineState.Cut) Debris.Chips(capi, hit, back);
                    break;
                case EnumBlockMaterial.Plant or EnumBlockMaterial.Leaves:
                    if (view.State == EngineState.Cut) Debris.Clippings(capi, block, sel.Position, hit, new Vec3f(look.Z * 1.5f, 1.2f, -look.X * 1.5f), 2);
                    break;
            }
        }

        public void Dispose()
        {
            capi.Event.UnregisterRenderer(this, EnumRenderStage.Before);
            capi.Input.InWorldAction -= OnInWorldAction;
            foreach (var v in views.Values) v.view.Dispose();
            views.Clear();
            hud.TryClose();
            hud.Dispose();
        }
    }
}
