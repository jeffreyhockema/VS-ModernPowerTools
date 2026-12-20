using Vintagestory.API.Client;
using Vintagestory.API.Common;
using Vintagestory.API.MathTools;

namespace OutdoorPower
{
    /// <summary>Sawdust, clippings, sparks and exhaust of the tools (client).</summary>
    public static class Debris
    {
        static SimpleParticleProperties Make(Vec3d at, Vec3f dir, float spread, float min, float add, int color, float life, float gravity, float size0, float size1, EnumParticleModel model)
        {
            var p = new SimpleParticleProperties(min, add, color, at.AddCopy(-0.05, -0.05, -0.05), at.AddCopy(0.05, 0.05, 0.05),
                new Vec3f(dir.X - spread, dir.Y - spread * 0.5f, dir.Z - spread), new Vec3f(dir.X + spread, dir.Y + spread, dir.Z + spread), life, gravity, size0, size1, model);
            return p;
        }

        /// <summary>Wood chips thrown that way at that speed (blocks a second), size 1 for those that fly past at arm's length.</summary>
        public static void Chips(ICoreClientAPI capi, Vec3d at, Vec3f way, float speed, float size)
        {
            foreach (int color in new[] { ColorUtil.ToRgba(255, 222, 190, 132), ColorUtil.ToRgba(255, 198, 160, 104) })
            {
                SimpleParticleProperties p = Make(at, new Vec3f(way.X * speed, way.Y * speed + 0.4f, way.Z * speed), 0.5f * speed, 2, 3, color, 1.4f, 1f, 0.2f * size, 0.5f * size, EnumParticleModel.Cube);
                p.ClimateColorMap = null;
                capi.World.SpawnParticles(p);
            }
            SimpleParticleProperties dust = Make(at, new Vec3f(way.X * speed * 0.3f, 0.1f, way.Z * speed * 0.3f), 0.4f, 0.4f, 0.6f, ColorUtil.ToRgba(90, 226, 202, 158), 1.1f, 0.05f, 0.15f * size, 0.35f * size, EnumParticleModel.Quad);
            dust.OpacityEvolve = new EvolvingNatFloat(EnumTransformFunction.LINEAR, -90);
            dust.SelfPropelled = true;
            capi.World.SpawnParticles(dust);
        }

        /// <summary>Bits of the plant that is being cut, in its own colour.</summary>
        public static void Clippings(ICoreClientAPI capi, Block block, BlockPos pos, Vec3d at, Vec3f dir, float amount)
        {
            int color = block.GetRandomColor(capi, pos, BlockFacing.UP) | unchecked((int)0xff000000);
            SimpleParticleProperties p = Make(at, dir, 1.6f, amount, amount * 2, color, 0.9f, 0.8f, 0.08f, 0.22f, EnumParticleModel.Quad);
            p.AddPos.Set(0.5, 0.15, 0.5);
            capi.World.SpawnParticles(p);
        }

        /// <summary>Chips of the block itself and a cloud of its dust.</summary>
        public static void Rubble(ICoreClientAPI capi, Block block, BlockPos pos, Vec3d at, Vec3f back, float speed, float dust)
        {
            int color = block.GetRandomColor(capi, pos, BlockFacing.UP) | unchecked((int)0xff000000);
            capi.World.SpawnParticles(Make(at, new Vec3f(back.X * speed, 0.5f, back.Z * speed), 0.9f * speed, speed, 2 * speed, color, 1.1f, 1f, 0.12f, 0.4f, EnumParticleModel.Cube));
            SimpleParticleProperties cloud = Make(at, new Vec3f(back.X * 0.6f, 0.15f, back.Z * 0.6f), 0.35f, dust, dust, color & 0xffffff | 80 << 24, 1.6f, 0.01f, 0.2f, 0.5f, EnumParticleModel.Quad);
            cloud.OpacityEvolve = new EvolvingNatFloat(EnumTransformFunction.LINEAR, -60);
            cloud.SizeEvolve = new EvolvingNatFloat(EnumTransformFunction.LINEAR, 0.7f);
            cloud.SelfPropelled = true;
            capi.World.SpawnParticles(cloud);
        }

        public static void Sparks(ICoreClientAPI capi, Vec3d at, Vec3f back)
        {
            SimpleParticleProperties p = Make(at, new Vec3f(back.X * 3, 1.5f, back.Z * 3), 2f, 2, 5, ColorUtil.ToRgba(255, 255, 190, 90), 0.35f, 1f, 0.05f, 0.1f, EnumParticleModel.Cube);
            p.VertexFlags = 200;
            capi.World.SpawnParticles(p);
        }

        public static void Smoke(ICoreClientAPI capi, Vec3d at, Vec3f dir, float amount)
        {
            SimpleParticleProperties p = Make(at, new Vec3f(dir.X * 0.5f, 0.15f, dir.Z * 0.5f), 0.12f, amount, amount, ColorUtil.ToRgba(55, 150, 155, 165), 1.2f, -0.02f, 0.12f, 0.25f, EnumParticleModel.Quad);
            p.OpacityEvolve = new EvolvingNatFloat(EnumTransformFunction.LINEAR, -55);
            p.SizeEvolve = new EvolvingNatFloat(EnumTransformFunction.LINEAR, 0.5f);
            p.SelfPropelled = true;
            capi.World.SpawnParticles(p);
        }
    }
}
