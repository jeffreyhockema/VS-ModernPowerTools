using System;
using System.Collections.Generic;
using System.Linq;
using System.Reflection;
using Vintagestory.API.Common;
using Vintagestory.API.MathTools;
using Vintagestory.API.Server;

namespace OutdoorPower
{
    /// <summary>
    /// Electrical Progressive, when it is installed (server): our generators are producers in its cable network, joined through any
    /// cable on the floor beside them, as its own generators are. Everything goes through reflection, so our mod needs none of its
    /// files, and if a later version of it changes these calls the link switches itself off with one warning in the log.
    /// </summary>
    public class ElectricLink
    {
        const string ModId = "electricalprogressivecore";
        /// <summary>Its higher cable voltage, the one its charger, lamps and ovens run on. A transformer serves the 32 V devices.</summary>
        const int Volts = 128;

        readonly ICoreAPI api;
        object core;
        readonly Type producer;
        readonly MethodInfo setProducer, update, remove;
        readonly object floor, settings;
        /// <summary>What its network keeps per block (wear of the line), handed back to it when the chunk unloads.</summary>
        readonly Dictionary<BlockPos, object> kept = new();

        /// <summary>The link, or null when the mod is not there or not as expected.</summary>
        public static ElectricLink Find(ICoreAPI api)
        {
            if (!api.ModLoader.IsModEnabled(ModId)) return null;
            try
            {
                var link = new ElectricLink(api);
                api.Logger.Notification("[outdoorpower] Generators can feed Electrical Progressive's cables.");
                return link;
            }
            catch (Exception e)
            {
                api.Logger.Warning("[outdoorpower] This version of Electrical Progressive is not supported, generators will not feed its cables: " + e.Message);
                return null;
            }
        }

        ElectricLink(ICoreAPI api)
        {
            this.api = api;
            core = api.ModLoader.Systems.FirstOrDefault(s => s.GetType().FullName == "ElectricalProgressive.ElectricalProgressive") ?? throw new Exception("no network system");
            Type system = core.GetType();
            Assembly a = system.Assembly;
            Type Get(string name) => a.GetType(name, true);
            Type facing = Get("ElectricalProgressive.Utils.Facing"), eparams = Get("ElectricalProgressive.Utils.EParams");
            Type pair = typeof(ValueTuple<,>).MakeGenericType(eparams, typeof(int));
            producer = Get("ElectricalProgressive.Interface.IElectricProducer");
            MethodInfo Method(string name, params Type[] args) => system.GetMethod(name, args) ?? throw new Exception("no " + name);
            setProducer = Method("SetProducer", typeof(BlockPos), producer);
            update = Method("Update", typeof(BlockPos), facing, pair, eparams.MakeArrayType().MakeByRefType(), typeof(bool));
            remove = Method("Remove", typeof(BlockPos));
            foreach (string name in new[] { "get_Pos", "Produce_give", "Produce_order", "getPowerGive", "getPowerOrder", "Update" })
                if (producer.GetMethod(name) == null) throw new Exception("no " + name);

            floor = Enum.Parse(facing, "DownAll");
            object p = Activator.CreateInstance(eparams);
            void Set(string field, object value) => (eparams.GetField(field) ?? throw new Exception("no " + field)).SetValue(p, value);
            Set("voltage", Volts);
            Set("maxCurrent", 1024f);
            Set("lines", (byte)1);
            Set("crossArea", 1f);
            Set("isolated", true);
            Set("isolatedEnvironment", true);
            settings = Activator.CreateInstance(pair, p, BlockFacing.DOWN.Index);
        }

        /// <summary>A generator was placed or its chunk loaded.</summary>
        public void Add(BlockEntityGenerator g) => Try(() =>
        {
            var proxy = (GeneratorProxy)DispatchProxy.Create(producer, typeof(GeneratorProxy));
            proxy.Generator = g;
            setProducer.Invoke(core, new object[] { g.Pos.Copy(), proxy });
            Update(g, true);
        });

        /// <summary>Its chunk unloaded: the network keeps it, but takes nothing from it.</summary>
        public void Unload(BlockEntityGenerator g) => Try(() => Update(g, false));

        public void Remove(BlockEntityGenerator g) => Try(() =>
        {
            kept.Remove(g.Pos);
            remove.Invoke(core, new object[] { g.Pos.Copy() });
        });

        void Update(BlockEntityGenerator g, bool loaded)
        {
            kept.TryGetValue(g.Pos, out object state);
            object[] args = { g.Pos.Copy(), floor, settings, state, loaded };
            update.Invoke(core, args);
            kept[g.Pos.Copy()] = args[3];
        }

        void Try(Action action)
        {
            if (core == null) return;
            try { action(); }
            catch (Exception e)
            {
                core = null;
                api.Logger.Warning("[outdoorpower] Electrical Progressive's network refused a generator, the link is off until the next start: " + (e.InnerException ?? e));
            }
        }
    }

    /// <summary>
    /// Stands in for Electrical Progressive's IElectricProducer. Its network asks on its own threads while the server waits for
    /// them, so this only reads and writes plain numbers.
    /// </summary>
    public class GeneratorProxy : DispatchProxy
    {
        internal BlockEntityGenerator Generator;
        float order;

        protected override object Invoke(MethodInfo method, object[] args)
        {
            switch (method.Name)
            {
                case "get_Pos": return Generator.Pos;
                case "Produce_give":
                case "getPowerGive": return Generator.Spare;
                case "getPowerOrder": return order;
                case "Produce_order":
                    order = Math.Min((float)args[0], Generator.Spare);
                    Generator.CableOrder(order);
                    return null;
                default:
                    return method.ReturnType.IsValueType && method.ReturnType != typeof(void) ? Activator.CreateInstance(method.ReturnType) : null;
            }
        }
    }
}
