using System;
using System.Collections.Generic;
using System.Linq;
using Vintagestory.API.Client;
using Vintagestory.API.Common;
using Vintagestory.API.Datastructures;
using Vintagestory.API.MathTools;

namespace OutdoorPower
{
    /// <summary>Which of the model's variant groups show right now (see tools/vkit/README.md), packed for a stack's temp attributes.</summary>
    public struct ToolFrame
    {
        /// <summary>0 = at rest, 1..4 = the blurred frames.</summary>
        public int Spin;
        public int Chain;
        public bool CordOut, LeverOn, BagFull;
        /// <summary>How hard the engine shakes the tool, 0 to 1.</summary>
        public float Shake;

        public int Key => Spin | Chain << 3 | (CordOut ? 32 : 0) | (LeverOn ? 64 : 0) | (BagFull ? 128 : 0);

        public string Shown(string family, List<string> groups)
        {
            int i = family switch { "Spin" => Spin, "Chain" => Chain, "Cord" => CordOut ? 1 : 0, "Lever" => LeverOn ? 1 : 0, "Bag" => BagFull ? 1 : 0, _ => 0 };
            return groups[Math.Min(i, groups.Count - 1)];
        }

        public const string KeyAttr = "opeFrame", ShakeAttr = "opeShake";

        public static void Store(ItemStack stack, in ToolFrame f)
        {
            stack.TempAttributes.SetInt(KeyAttr, f.Key);
            stack.TempAttributes.SetFloat(ShakeAttr, f.Shake);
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
        readonly Random rand = new();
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
            ITreeAttribute t = stack.TempAttributes;
            int key = t.GetInt(ToolFrame.KeyAttr);
            if (key != 0)
            {
                var frame = new ToolFrame { Spin = key & 7, Chain = key >> 3 & 3, CordOut = (key & 32) != 0, LeverOn = (key & 64) != 0, BagFull = (key & 128) != 0 };
                MultiTextureMeshRef mesh = Get(frame);
                if (mesh != null) info.ModelRef = mesh;
            }
            float shake = t.GetFloat(ToolFrame.ShakeAttr);
            if (shake <= 0 || info.Transform == null || capi.IsGamePaused) return;
            ModelTransform b = info.Transform;
            shaken ??= b.Clone();
            float j = 0.0022f * shake;
            shaken.Origin = b.Origin;
            shaken.ScaleXYZ = b.ScaleXYZ;
            shaken.Rotate = b.Rotate;
            shaken.Translation = new FastVec3f(b.Translation.X + Jit(j), b.Translation.Y + Jit(j), b.Translation.Z + Jit(j));
            shaken.Rotation = new FastVec3f(b.Rotation.X + Jit(j * 60), b.Rotation.Y + Jit(j * 60), b.Rotation.Z + Jit(j * 60));
            info.Transform = shaken;
        }

        float Jit(float a) => (float)(rand.NextDouble() * 2 - 1) * a;

        public void Dispose()
        {
            foreach (MultiTextureMeshRef m in meshes.Values) m?.Dispose();
            meshes.Clear();
        }
    }
}
