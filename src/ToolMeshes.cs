using System;
using System.Collections.Generic;
using System.Linq;
using Vintagestory.API.Client;
using Vintagestory.API.Common;
using Vintagestory.API.Datastructures;
using Vintagestory.API.MathTools;

namespace OutdoorPower
{
    /// <summary>Which of the model's variant groups show right now (see tools/vkit/README.md), and how the engine shakes it; packed for a stack's temp attributes.</summary>
    public struct ToolFrame
    {
        /// <summary>0 = at rest, 1..4 = the blurred frames.</summary>
        public int Spin;
        public int Chain;
        /// <summary>How far the starter cord is out, 0..3.</summary>
        public int Cord;
        public bool LeverOn, BagFull;
        /// <summary>Battery packs and the flashlight: lights lit on the pack (0..4), the lamp on, the large pack fitted.</summary>
        public int Charge;
        public bool LightOn, PackLarge;

        /// <summary>The engine's turns so far, how hard it shakes (0 to 1), and the jolt when it fires up or the throttle opens (0 to 1).</summary>
        public float Phase, Shake, Kick;

        public int Key => Spin | Chain << 3 | Cord << 5 | (LeverOn ? 128 : 0) | (BagFull ? 256 : 0) | Charge << 9 | (LightOn ? 4096 : 0) | (PackLarge ? 8192 : 0);
        public static ToolFrame FromKey(int key) => new()
        {
            Spin = key & 7, Chain = key >> 3 & 3, Cord = key >> 5 & 3, LeverOn = (key & 128) != 0, BagFull = (key & 256) != 0,
            Charge = key >> 9 & 7, LightOn = (key & 4096) != 0, PackLarge = (key & 8192) != 0,
        };

        /// <summary>The group of the family that shows.</summary>
        public string Shown(string family, List<string> groups)
        {
            int i = family switch { "Spin" => Spin, "Chain" => Chain, "Cord" => Cord, "Lever" => LeverOn ? 1 : 0, "Bag" => BagFull ? 1 : 0,
                "Charge" => Charge, "Light" => LightOn ? 1 : 0, "Pack" => PackLarge ? 1 : 0, _ => 0 };
            return groups[Math.Min(i, groups.Count - 1)];
        }

        /// <summary>The shaking right now: shift in blocks, turn in degrees.</summary>
        public void Shiver(out Vec3f move, out Vec3f turn)
        {
            float a = Phase * GameMath.TWOPI, lump = 1 + 0.45f * MathF.Sin(a * 0.137f), s = Shake * lump;
            move = new Vec3f(0.0016f * s * MathF.Sin(a * 0.5f + 1.3f), 0.0030f * s * MathF.Sin(a) + 0.010f * Kick, 0.0012f * s * MathF.Sin(a * 1.5f + 0.4f));
            turn = new Vec3f(0.42f * s * MathF.Sin(a * 0.5f), 0.20f * s * MathF.Sin(a * 0.73f + 2), 0.30f * s * MathF.Sin(a + 0.9f) - 2.6f * Kick);
        }

        const string KeyAttr = "opeFrame", PhaseAttr = "opePhase", ShakeAttr = "opeShake", KickAttr = "opeKick";

        public static void Store(ItemStack stack, in ToolFrame f)
        {
            stack.TempAttributes.SetInt(KeyAttr, f.Key);
            stack.TempAttributes.SetFloat(PhaseAttr, f.Phase);
            stack.TempAttributes.SetFloat(ShakeAttr, f.Shake);
            stack.TempAttributes.SetFloat(KickAttr, f.Kick);
        }

        public static ToolFrame Load(ItemStack stack)
        {
            ITreeAttribute t = stack.TempAttributes;
            ToolFrame f = FromKey(t.GetInt(KeyAttr));
            f.Phase = t.GetFloat(PhaseAttr);
            f.Shake = t.GetFloat(ShakeAttr);
            f.Kick = t.GetFloat(KickAttr);
            return f;
        }
    }

    /// <summary>Anchor points and variant groups of one model: config/anchors/(model).json, written by the model builder.</summary>
    public class ModelInfo
    {
        public Dictionary<string, List<string>> Variants = new();
        public Dictionary<string, Newtonsoft.Json.Linq.JToken> Anchors = new();

        public Vec3f Point(string name) =>
            Anchors.TryGetValue(name, out var t) && t is Newtonsoft.Json.Linq.JArray { Count: 3 } a ? new Vec3f((float)a[0], (float)a[1], (float)a[2]) : new Vec3f(8, 4, 8);
        public float Number(string name, float def) => Anchors.TryGetValue(name, out var t) ? (float)t : def;

        public static ModelInfo Load(ICoreAPI api, string domain, string model)
        {
            try { return api.Assets.TryGet(new AssetLocation(domain, "config/anchors/" + model + ".json"))?.ToObject<ModelInfo>() ?? new ModelInfo(); }
            catch (Exception e)
            {
                api.Logger.Error("[outdoorpower] anchors of {0}: {1}", model, e.Message);
                return new ModelInfo();
            }
        }
    }

    /// <summary>
    /// The meshes of one item for every state its model can show. They are built on first use and kept until the world closes;
    /// only a few of the combinations ever occur.
    /// </summary>
    public class ToolMeshes : IDisposable
    {
        readonly ICoreClientAPI capi;
        readonly Item item;
        public readonly ModelInfo Info;
        readonly Dictionary<string, MultiTextureMeshRef> meshes = new();
        Shape shape;
        bool failed;
        ModelTransform shaken;

        public ToolMeshes(ICoreClientAPI capi, Item item, string model)
        {
            this.capi = capi;
            this.item = item;
            Info = ModelInfo.Load(capi, item.Code.Domain, model);
        }

        /// <summary>The whole model in the given state.</summary>
        public MultiTextureMeshRef Get(in ToolFrame frame, System.Func<string, bool> part = null, string partName = "")
        {
            string key = partName + frame.Key;
            if (meshes.TryGetValue(key, out MultiTextureMeshRef m) && m is not { Disposed: true }) return m;
            return meshes[key] = Build(frame, part);
        }

        MultiTextureMeshRef Build(ToolFrame frame, System.Func<string, bool> part)
        {
            if (failed) return null;
            try
            {
                shape ??= Shape.TryGet(capi, item.Shape.Base.CopyWithPathPrefixAndAppendixOnce("shapes/", ".json"));
                if (shape == null) { failed = true; return null; }
                var hidden = new HashSet<string>();
                foreach ((string family, List<string> groups) in Info.Variants)
                {
                    string shown = frame.Shown(family, groups);
                    foreach (string g in groups) if (g != shown) hidden.Add(g);
                }
                Shape s = shape.Clone();
                s.Elements = s.Elements.Where(e => !hidden.Contains(e.Name) && (part == null || part(e.Name))).ToArray();
                capi.Tesselator.TesselateShape(item, s, out MeshData mesh);
                return mesh == null || mesh.VerticesCount == 0 ? null : capi.Render.UploadMultiTextureMesh(mesh);
            }
            catch (Exception e)
            {
                failed = true;
                capi.Logger.Error("[outdoorpower] mesh of {0} failed: {1}", item.Code, e);
                return null;
            }
        }

        /// <summary>Puts the current state of a held tool on screen.</summary>
        public void Apply(ItemStack stack, ref ItemRenderInfo info)
        {
            ToolFrame f = ToolFrame.Load(stack);
            if (f.Key != 0 && Get(f) is { } mesh) info.ModelRef = mesh;
            if (f.Shake <= 0 && f.Kick <= 0 || info.Transform == null) return;
            ModelTransform b = info.Transform;
            shaken ??= b.Clone();
            f.Shiver(out Vec3f move, out Vec3f turn);
            shaken.Origin = b.Origin;
            shaken.ScaleXYZ = b.ScaleXYZ;
            shaken.Rotate = b.Rotate;
            shaken.Translation = new FastVec3f(b.Translation.X + move.X, b.Translation.Y + move.Y, b.Translation.Z + move.Z);
            shaken.Rotation = new FastVec3f(b.Rotation.X + turn.X, b.Rotation.Y + turn.Y, b.Rotation.Z + turn.Z);
            info.Transform = shaken;
        }

        public void Dispose()
        {
            foreach (MultiTextureMeshRef m in meshes.Values) m?.Dispose();
            meshes.Clear();
        }
    }
}
