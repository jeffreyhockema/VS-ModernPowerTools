using System;
using System.Collections.Generic;
using System.Globalization;
using System.Linq;
using System.Text;
using Vintagestory.API.Common;
using Vintagestory.API.Common.Entities;
using Vintagestory.API.Datastructures;
using Vintagestory.API.MathTools;
using Vintagestory.API.Server;

namespace ShotBot;

/// <summary>
/// Staging commands for tests and screenshots, as the chat command /shot. Positions are relative to the player's block.
///   /shot fill code|air dx1 dy1 dz1 dx2 dy2 dz2   fills a box
///   /shot tree name dx dz size                    grows a tree (world generator name, e.g. englishoak) on the ground there
///   /shot lawn radius code [share]                puts a plant on the ground around the player (share 0..1)
///   /shot give code [json attributes]             puts a stack into the active hotbar slot ("none": empties it)
///   /shot held                                    the held stack with its attributes and the player's engine value
///   /shot mower [dx dz yaw [color durability]]             sets a red mower down, full tank; without numbers: lists the mowers near
///   /shot craft durability material n             the held tool (with that durability) and n of an item in the crafting grid; takes the result
///   /shot count prefix radius                     counts blocks whose code starts with prefix
///   /shot inv prefix                              counts items in the player's inventories
///   /shot clutter [text] | dx dy dz type         lists clutter types, or places one
///   /shot block dx dy dz                          what is there, with its voxels
///   /shot grid slot code n ...                    what the held tool makes of these in the crafting grid
///   /shot rack dx dy dz code ...                  a tool rack with these on it, seen looking north
///   /shot cfg name value                         changes one of the mod's settings until the server stops
///   /shot caveins                                 switches cave-ins on until the server stops
///   /shot bench [dx dy dz code ...]               times the running tool on these, one after the other; then: results
///   /shot clear radius                            removes mowers, trailers and dropped items
///   /shot entity code dx dz yaw                   spawns any entity on the ground there (e.g. another mod's trailer)
///   /shot load radius code ...                    hangs these on the tool racks of trailers within radius (Modern Vehicles), each in its place
/// </summary>
public class ShotBotServerSystem : ModSystem
{
    ICoreServerAPI sapi;
    readonly List<string> bench = new();

    public override bool ShouldLoad(EnumAppSide side) => side == EnumAppSide.Server;

    public override void StartServerSide(ICoreServerAPI api)
    {
        sapi = api;
        api.ChatCommands.Create("shot").WithDescription("ShotBot staging commands").RequiresPrivilege(Privilege.controlserver)
            .WithArgs(api.ChatCommands.Parsers.OptionalAll("args")).HandleWith(Handle);
    }

    static double D(string s) => double.Parse(s, CultureInfo.InvariantCulture);

    TextCommandResult Handle(TextCommandCallingArgs args)
    {
        string raw = (args[0] as string) ?? "";
        string[] w = raw.Split(' ', StringSplitOptions.RemoveEmptyEntries);
        if (w.Length == 0 || args.Caller.Entity is not EntityPlayer me) return TextCommandResult.Error("usage: /shot ...");
        try { return TextCommandResult.Success(Run(me, (IServerPlayer)me.Player, w, raw)); }
        catch (Exception e)
        {
            sapi.Logger.Error("[shotbot] /shot {0}: {1}", raw, e);
            return TextCommandResult.Error("shot error: " + e.Message);
        }
    }

    BlockPos Ground(int x, int fromY, int z)
    {
        var p = new BlockPos(x, fromY + 20, z, 0);
        while (p.Y > 1 && sapi.World.BlockAccessor.GetBlock(p).SideSolid[BlockFacing.UP.Index] == false) p.Y--;
        return p;
    }

    string Run(EntityPlayer me, IServerPlayer player, string[] w, string raw)
    {
        IBlockAccessor ba = sapi.World.BlockAccessor;
        BlockPos at = me.Pos.AsBlockPos;
        switch (w[0])
        {
            case "fill":
            {
                Block b = w[1] == "air" ? sapi.World.Blocks[0] : sapi.World.GetBlock(new AssetLocation(w[1])) ?? throw new Exception("no block " + w[1]);
                int[] d = w.Skip(2).Take(6).Select(s => (int)D(s)).ToArray();
                int n = 0;
                for (int x = Math.Min(d[0], d[3]); x <= Math.Max(d[0], d[3]); x++)
                    for (int y = Math.Max(d[1], d[4]); y >= Math.Min(d[1], d[4]); y--)
                        for (int z = Math.Min(d[2], d[5]); z <= Math.Max(d[2], d[5]); z++) { ba.SetBlock(b.Id, at.AddCopy(x, y, z)); n++; }
                return "filled " + n;
            }
            case "tree":
            {
                ITreeGenerator gen = sapi.World.TreeGenerators.FirstOrDefault(g => g.Key.Path == w[1]).Value ?? throw new Exception("trees: " + string.Join(" ", sapi.World.TreeGenerators.Keys.Select(k => k.Path)));
                BlockPos p = Ground(at.X + (int)D(w[2]), at.Y, at.Z + (int)D(w[3]));
                gen.GrowTree(ba, p, new TreeGenParams { size = (float)D(w[4]), skipForestFloor = true }, new LCGRandom(sapi.World.Rand.Next()));
                return "tree at " + p;
            }
            case "lawn":
            {
                int r = (int)D(w[1]), n = 0;
                Block b = w[2] == "air" ? sapi.World.Blocks[0] : sapi.World.GetBlock(new AssetLocation(w[2])) ?? throw new Exception("no block " + w[2]);
                double share = w.Length > 3 ? D(w[3]) : 1;
                for (int x = -r; x <= r; x++) for (int z = -r; z <= r; z++)
                {
                    BlockPos p = Ground(at.X + x, at.Y - 12, at.Z + z).UpCopy();
                    if (ba.GetBlock(p).Replaceable < 5000 && w[2] != "air" || sapi.World.Rand.NextDouble() > share) continue;
                    ba.SetBlock(b.Id, p); n++;
                }
                return "planted " + n;
            }
            case "give":
            {
                ItemSlot slot = player.InventoryManager.ActiveHotbarSlot;
                if (w[1] == "none") { slot.Itemstack = null; slot.MarkDirty(); return "empty hand"; }
                var code = new AssetLocation(w[1]);
                CollectibleObject c = (CollectibleObject)sapi.World.GetItem(code) ?? sapi.World.GetBlock(code) ?? throw new Exception("no item " + w[1]);
                var stack = new ItemStack(c);
                int j = raw.IndexOf('{');
                if (j > 0) stack.Attributes.MergeTree((ITreeAttribute)JsonObject.FromJson(raw.Substring(j)).ToAttribute());
                foreach (var kv in stack.Attributes.ToList()) if (kv.Value is DoubleAttribute da) stack.Attributes.SetFloat(kv.Key, (float)da.value);   // JSON has no floats
                foreach (var kv in stack.Attributes.ToList()) if (kv.Value is LongAttribute la) stack.Attributes.SetInt(kv.Key, (int)la.value);
                stack.ResolveBlockOrItem(sapi.World);
                slot.Itemstack = stack; slot.MarkDirty();
                return "gave " + c.Code;
            }
            case "recipes":
                return string.Join("; ", sapi.World.GridRecipes.Where(g => g.Output?.Code?.Domain == "outdoorpower").GroupBy(g => g.Output.Code.Path).Select(g => g.Key + " " + g.Count()));
            case "store":
            {
                // /shot store dx dz: sets the held stack down there, as shift + right click does
                BlockPos g = Ground(at.X + (int)D(w[1]), at.Y - 12, at.Z + (int)D(w[2]));
                var sel = new BlockSelection { Position = g, Face = BlockFacing.UP, HitPosition = new Vec3d(0.5, 1, 0.5) };
                bool sh = me.Controls.ShiftKey;
                me.Controls.ShiftKey = true;
                EnumHandHandling hh = EnumHandHandling.NotHandled;
                ItemSlot slot = player.InventoryManager.ActiveHotbarSlot;
                slot.Itemstack.Collectible.OnHeldInteractStart(slot, me, sel, null, true, ref hh);
                me.Controls.ShiftKey = sh;
                return "stored: " + hh + ", block " + ba.GetBlock(g.UpCopy()).Code;
            }
            case "craft":
            {
                // /shot craft durability material n: the held stack (with that durability) and n of the material in the player's own crafting grid; takes the result into the hand
                IInventory grid = player.InventoryManager.GetOwnInventory("craftinggrid");
                ItemSlot hand = player.InventoryManager.ActiveHotbarSlot;
                ItemStack tool = hand.Itemstack;
                if (D(w[1]) > 0) tool.Attributes.SetInt("durability", (int)D(w[1]));
                hand.Itemstack = null;
                grid[4].Itemstack = new ItemStack(sapi.World.GetItem(new AssetLocation(w[2])) ?? throw new Exception("no item " + w[2])).Also((int)D(w[3])); grid[4].MarkDirty();
                grid[0].Itemstack = tool; grid[0].MarkDirty();
                string shown = grid[9].Empty ? "nothing" : grid[9].Itemstack.Collectible.Code + " " + grid[9].Itemstack.Attributes.ToJsonToken();
                if (!grid[9].Empty)
                {
                    var op = new ItemStackMoveOperation(sapi.World, EnumMouseButton.Left, 0, EnumMergePriority.AutoMerge, 1) { ActingPlayer = player };
                    grid[9].TryPutInto(hand, ref op);
                }
                string left = string.Join(" ", Enumerable.Range(0, 9).Where(i => !grid[i].Empty).Select(i => grid[i].StackSize + "x " + grid[i].Itemstack.Collectible.Code.Path));
                string got = hand.Empty ? "nothing" : hand.Itemstack.Collectible.GetRemainingDurability(hand.Itemstack) + " of " + hand.Itemstack.Collectible.GetMaxDurability(hand.Itemstack);
                for (int i = 0; i < 9; i++) grid[i].Itemstack = null;
                grid[0].MarkDirty(); hand.MarkDirty();
                return $"offered {shown}; took {got}; left in the grid: {left}";
            }
            case "held":
            {
                ItemStack s = player.InventoryManager.ActiveHotbarSlot?.Itemstack;
                return (s == null ? "nothing" : s.StackSize + "x " + s.Collectible.Code + " " + s.Attributes.ToJsonToken()) + " engine " + (me.WatchedAttributes.GetInt("opeEngine") & 7) + " mower " + me.WatchedAttributes.GetLong("opeMower")
                    + " anims " + string.Join(",", me.AnimManager.ActiveAnimationsByAnimCode.Keys);
            }
            case "mower":
            {
                if (w.Length < 4)
                {
                    var sb = new StringBuilder();
                    foreach (Entity e in sapi.World.GetEntitiesAround(me.Pos.XYZ, 40, 20, e => e.Code.Path.StartsWith("lawnmower")))
                        sb.Append(string.Format(CultureInfo.InvariantCulture, "{0} at {1:0.00} {2:0.00} {3:0.00} yaw {4:0.00} (me {5:0.00} {6:0.00} {7:0.00}) durability {8} bag {9} engine {10} pusher {11}; ", e.Code.Path, e.Pos.X, e.Pos.Y, e.Pos.Z, e.Pos.Yaw,
                            me.Pos.X, me.Pos.Y, me.Pos.Z, e.WatchedAttributes.GetInt("opeDurability"), e.WatchedAttributes.GetInt("opeBag"), e.WatchedAttributes.GetInt("opeEngine") & 7, e.WatchedAttributes.GetLong("opePusher")));
                    return sb.Length == 0 ? "no mower" : sb.ToString();
                }
                string color = w.Length > 4 ? w[4] : "red"; int left = w.Length > 5 ? (int)D(w[5]) : 0;
                Entity m = sapi.World.ClassRegistry.CreateEntity(sapi.World.GetEntityType(new AssetLocation("outdoorpower:lawnmower-" + color)));
                BlockPos g = Ground(at.X + (int)D(w[1]), at.Y - 12, at.Z + (int)D(w[2]));
                m.Pos.SetPos(g.X + 0.5, g.Y + 1, g.Z + 0.5);
                m.Pos.Yaw = (float)(D(w[3]) * Math.PI / 180);
                sapi.World.SpawnEntity(m); if (left > 0) m.WatchedAttributes.SetInt("opeDurability", left);
                return "mower at " + g;
            }
            case "count":
            {
                int r = (int)D(w[2]), n = 0;
                ba.WalkBlocks(at.AddCopy(-r, -r, -r), at.AddCopy(r, r + 20, r), (b, x, y, z) => { if (b.Id != 0 && b.Code.Path.StartsWith(w[1])) n++; });
                return n + " blocks " + w[1];
            }
            case "inv":
            {
                int n = 0;
                foreach (string cls in new[] { "hotbar", "backpack" }) foreach (ItemSlot s in player.InventoryManager.GetOwnInventory(cls)) if (s.Itemstack?.Collectible.Code.Path.StartsWith(w[1]) == true) n += s.StackSize;
                int dropped = sapi.World.GetEntitiesAround(me.Pos.XYZ, 40, 40, e => e is EntityItem).Cast<EntityItem>().Where(e => e.Itemstack?.Collectible.Code.Path.StartsWith(w[1]) == true).Sum(e => e.Itemstack.StackSize);
                return $"{n} carried, {dropped} on the ground of {w[1]}";
            }
            case "clutter":
            {
                // without a type: the names of the types
                Block b = sapi.World.GetBlock(new AssetLocation("clutter"));
                var types = ((Vintagestory.GameContent.BlockClutter)b).clutterByCode.Keys;
                if (w.Length < 5) return string.Join(" ", types.Where(t => w.Length < 2 || t.Contains(w[1])).Take(40));
                var stack = new ItemStack(b);
                stack.Attributes.SetString("type", w[4]);
                ba.SetBlock(b.Id, at.AddCopy((int)D(w[1]), (int)D(w[2]), (int)D(w[3])), stack);
                return "clutter " + w[4];
            }
            case "block":
            {
                BlockPos p = at.AddCopy((int)D(w[1]), (int)D(w[2]), (int)D(w[3]));
                var be = ba.GetBlockEntity(p) as Vintagestory.GameContent.BlockEntityMicroBlock;
                return ba.GetBlock(p).Code + (be == null ? "" : " " + (int)Math.Round(be.VolumeRel * 4096) + " voxels");
            }
            case "grid":
            {
                // /shot grid slot code n ...: the held stack in slot 0 and these in the crafting grid: what is offered
                IInventory grid = player.InventoryManager.GetOwnInventory("craftinggrid");
                grid[0].Itemstack = player.InventoryManager.ActiveHotbarSlot.Itemstack.Clone(); grid[0].MarkDirty();
                for (int i = 1; i + 2 < w.Length; i += 3)
                {
                    var code = new AssetLocation(w[i + 1]);
                    CollectibleObject c = (CollectibleObject)sapi.World.GetItem(code) ?? sapi.World.GetBlock(code) ?? throw new Exception("no " + w[i + 1]);
                    ItemSlot g = grid[(int)D(w[i])]; g.Itemstack = new ItemStack(c, (int)D(w[i + 2])); g.MarkDirty();
                }
                string offered = grid[9].Empty ? "nothing" : grid[9].StackSize + "x " + grid[9].Itemstack.Collectible.Code;
                for (int i = 0; i < 9; i++) { grid[i].Itemstack = null; grid[i].MarkDirty(); }
                return "offered " + offered;
            }
            case "rack":
            {
                // /shot rack dx dy dz code code code code: a rack on the north side of a plank wall, with these on it
                BlockPos p = at.AddCopy((int)D(w[1]), (int)D(w[2]), (int)D(w[3]));
                ba.SetBlock(sapi.World.GetBlock(new AssetLocation("planks-oak-ud")).Id, p.NorthCopy());
                Block rack = sapi.World.Blocks.First(b => b?.Code != null && b.Code.Path.StartsWith("toolrack") && b.Code.Path.EndsWith("north"));
                ba.SetBlock(rack.Id, p);
                var be = (Vintagestory.GameContent.BlockEntityToolrack)ba.GetBlockEntity(p);
                for (int i = 4; i < w.Length; i++) be.inventory[i - 4].Itemstack = new ItemStack(sapi.World.GetItem(new AssetLocation(w[i])));
                be.MarkDirty(true);
                return rack.Code.ToString();
            }
            case "craftwith":
            {
                // /shot craftwith code [{attributes}]: the held stack and one of that (item or block, with these attributes) in the grid;
                // takes the result into the hand and tells what was offered, what came out and what is left in the grid
                IInventory grid = player.InventoryManager.GetOwnInventory("craftinggrid");
                ItemSlot hand = player.InventoryManager.ActiveHotbarSlot;
                var code = new AssetLocation(w[1]);
                CollectibleObject c = (CollectibleObject)sapi.World.GetItem(code) ?? sapi.World.GetBlock(code) ?? throw new Exception("no " + w[1]);
                var other = new ItemStack(c);
                int j = raw.IndexOf('{');
                if (j > 0) other.Attributes.MergeTree((ITreeAttribute)JsonObject.FromJson(raw.Substring(j)).ToAttribute());
                foreach (var kv in other.Attributes.ToList()) if (kv.Value is DoubleAttribute da) other.Attributes.SetFloat(kv.Key, (float)da.value);
                foreach (var kv in other.Attributes.ToList()) if (kv.Value is LongAttribute la) other.Attributes.SetInt(kv.Key, (int)la.value);
                grid[0].Itemstack = hand.Itemstack; hand.Itemstack = null; grid[0].MarkDirty();
                grid[4].Itemstack = other; grid[4].MarkDirty();
                string shown = grid[9].Empty ? "nothing" : grid[9].Itemstack.Collectible.Code + " " + grid[9].Itemstack.Collectible.GetRemainingDurability(grid[9].Itemstack) + "/" + grid[9].Itemstack.Collectible.GetMaxDurability(grid[9].Itemstack);
                if (!grid[9].Empty)
                {
                    var op = new ItemStackMoveOperation(sapi.World, EnumMouseButton.Left, 0, EnumMergePriority.AutoMerge, 1) { ActingPlayer = player };
                    grid[9].TryPutInto(hand, ref op);
                }
                string Desc(ItemStack s) => s.StackSize + "x " + s.Collectible.Code.Path + " " + s.Collectible.GetRemainingDurability(s) + "/" + s.Collectible.GetMaxDurability(s) + " " + s.Attributes.ToJsonToken();
                string left = string.Join(" | ", Enumerable.Range(0, 9).Where(i => !grid[i].Empty).Select(i => Desc(grid[i].Itemstack)));
                string got = hand.Empty ? "nothing" : Desc(hand.Itemstack);
                if (grid[0].Empty && grid[4].Empty) { } else if (hand.Empty) { hand.Itemstack = grid[0].Itemstack; }
                for (int i = 0; i < 9; i++) { grid[i].Itemstack = null; grid[i].MarkDirty(); }
                hand.MarkDirty();
                return $"offered {shown}; took {got}; left: {left}";
            }
            case "place":
            {
                // /shot place dx dy dz code: sets that block there (with its block entity)
                BlockPos p = at.AddCopy((int)D(w[1]), (int)D(w[2]), (int)D(w[3]));
                Block b = sapi.World.GetBlock(new AssetLocation(w[4])) ?? throw new Exception("no " + w[4]);
                ba.SetBlock(b.Id, p);
                return "placed " + b.Code + " at " + p;
            }
            case "placeat":
            {
                // /shot placeat dx dy dz code hx hy hz: places that block as a player clicking at that point of the cell would
                BlockPos p = at.AddCopy((int)D(w[1]), (int)D(w[2]), (int)D(w[3]));
                Block b = sapi.World.GetBlock(new AssetLocation(w[4])) ?? throw new Exception("no " + w[4]);
                var sel = new BlockSelection { Position = p, Face = BlockFacing.UP, HitPosition = new Vec3d(D(w[5]), D(w[6]), D(w[7])) };
                bool ok = b.DoPlaceBlock(sapi.World, player, sel, new ItemStack(b, 8));
                return "placeat " + ok + ": " + ba.GetBlock(p).Code;
            }
            case "info":
            {
                // /shot info dx dy dz: the block there and what it says about itself
                BlockPos p = at.AddCopy((int)D(w[1]), (int)D(w[2]), (int)D(w[3]));
                var sb = new StringBuilder();
                ba.GetBlockEntity(p)?.GetBlockInfo(player, sb);
                return ba.GetBlock(p).Code + " | " + sb.ToString().Replace("\n", " / ") + " light " + ba.GetLightLevel(p, EnumLightLevelType.OnlyBlockLight);
            }
            case "interact":
            {
                // /shot interact dx dy dz: right click on that block with what is in the hand
                BlockPos p = at.AddCopy((int)D(w[1]), (int)D(w[2]), (int)D(w[3]));
                var sel = new BlockSelection { Position = p, Face = BlockFacing.UP, HitPosition = new Vec3d(0.5, 0.5, 0.5) };
                bool r = ba.GetBlock(p).OnBlockInteractStart(sapi.World, player, sel);
                ItemStack s = player.InventoryManager.ActiveHotbarSlot.Itemstack;
                return "interact " + r + "; hand " + (s == null ? "empty" : s.Collectible.Code + " " + s.Attributes.ToJsonToken());
            }
            case "fillheld":
            {
                // /shot fillheld code litres: puts that liquid into the held container
                ItemSlot hand = player.InventoryManager.ActiveHotbarSlot;
                var lc = (Vintagestory.GameContent.BlockLiquidContainerBase)hand.Itemstack.Collectible;
                var liquid = new ItemStack(sapi.World.GetItem(new AssetLocation(w[1])), 100000);
                int moved = lc.TryPutLiquid(hand.Itemstack, liquid, (float)D(w[2]));
                hand.MarkDirty();
                return "moved " + moved + "; contents " + string.Join(",", lc.GetContents(sapi.World, hand.Itemstack).Where(x => x != null).Select(x => x.StackSize + "x" + x.Collectible.Code));
            }
            case "cfg":
            {
                // /shot cfg SawSpeed 0.1: a setting of the mod, until the server stops
                object sys = sapi.ModLoader.Systems.First(m => m.GetType().Name == "OutdoorPowerSystem");
                object cfg = sys.GetType().GetProperty("Config").GetValue(sys);
                var field = cfg.GetType().GetField(w[1]);
                field.SetValue(cfg, Convert.ChangeType(D(w[2]), field.FieldType));
                return w[1] + " = " + field.GetValue(cfg);
            }
            case "bench":
            {
                // /shot bench dx dy dz code ...: puts these up one after the other for a tool that keeps running (attack), and times it;
                // without arguments: seconds and drops so far
                if (w.Length < 5) return bench.Count == 0 ? "no bench" : string.Join(" | ", bench);
                BlockPos p = at.AddCopy((int)D(w[1]), (int)D(w[2]), (int)D(w[3]));
                var codes = new Queue<string>(w.Skip(4));
                bench.Clear();
                string now = null; long since = 0, gone = 0, id = 0;
                id = sapi.Event.RegisterGameTickListener(_ =>
                {
                    long ms = sapi.World.ElapsedMilliseconds;
                    if (now != null && ba.GetBlock(p).Id != 0) return;
                    if (now != null && gone == 0) { gone = ms; return; }
                    if (now != null && ms - gone < 150) return;
                    var items = sapi.World.GetEntitiesAround(p.ToVec3d().Add(0.5, 0.5, 0.5), 5, 5, e => e is EntityItem).Cast<EntityItem>().ToList();
                    if (now != null) bench.Add($"{now} {(gone - since) / 1000.0:0.00}s {string.Join("+", items.Select(e => e.Itemstack?.StackSize + "x" + e.Itemstack?.Collectible.Code.Path))}");
                    foreach (EntityItem e in items) e.Die(EnumDespawnReason.Removed);
                    if (!codes.TryDequeue(out now)) { bench.Add("END"); sapi.Event.UnregisterGameTickListener(id); return; }
                    Block b = sapi.World.GetBlock(new AssetLocation(now));
                    if (b == null) { bench.Add("no " + now); now = null; return; }
                    ba.SetBlock(b.Id, p);
                    since = ms; gone = 0;
                }, 20);
                return "bench";
            }
            case "caveins":
            {
                // as if the world had them on; it is read when the world loads
                int n = 0;
                foreach (Block b in sapi.World.Blocks)
                    if (b?.GetBehavior<Vintagestory.GameContent.BlockBehaviorUnstableRock>() is { } u)
                    {
                        const System.Reflection.BindingFlags any = System.Reflection.BindingFlags.Instance | System.Reflection.BindingFlags.NonPublic | System.Reflection.BindingFlags.Public;
                        foreach (string name in new[] { "AllowFallingBlocks", "CaveIns" }) u.GetType().GetField(name, any)?.SetValue(u, true);
                        n++;
                    }
                return "cave-ins on for " + n;
            }
            case "entity":
            {
                Entity e = sapi.World.ClassRegistry.CreateEntity(sapi.World.GetEntityType(new AssetLocation(w[1])) ?? throw new Exception("no entity " + w[1]));
                BlockPos g = Ground(at.X + (int)D(w[2]), at.Y - 12, at.Z + (int)D(w[3]));
                e.Pos.SetPos(g.X + 0.5, g.Y + 1, g.Z + 0.5);
                e.Pos.Yaw = (float)(D(w[4]) * Math.PI / 180);
                sapi.World.SpawnEntity(e);
                return e.Code + " at " + g;
            }
            case "load":
            {
                // Modern Vehicles' EntityTrailer.Rack (ToolRack): PlaceFor finds the place, the stacks live in WatchedAttributes "morvRack"
                var sb = new StringBuilder();
                foreach (Entity e in sapi.World.GetEntitiesAround(me.Pos.XYZ, (float)D(w[1]), 10, e => e.GetType().GetProperty("Rack")?.GetValue(e) != null))
                {
                    object rack = e.GetType().GetProperty("Rack").GetValue(e);
                    var placeFor = rack.GetType().GetMethod("PlaceFor");
                    for (int i = 2; i < w.Length; i++)
                    {
                        var code = new AssetLocation(w[i]);
                        CollectibleObject c = (CollectibleObject)sapi.World.GetItem(code) ?? sapi.World.GetBlock(code) ?? throw new Exception("no item " + w[i]);
                        var stack = new ItemStack(c);
                        int place = (int)placeFor.Invoke(rack, new object[] { stack, -1 });
                        if (place < 0) { sb.Append(w[i] + " no place; "); continue; }
                        var tree = (e.WatchedAttributes.GetTreeAttribute("morvRack") as TreeAttribute)?.Clone() as TreeAttribute ?? new TreeAttribute();
                        tree.SetItemstack(place.ToString(), stack);
                        e.WatchedAttributes["morvRack"] = tree;
                        e.WatchedAttributes.MarkPathDirty("morvRack");
                        sb.Append(w[i] + " at " + place + "; ");
                    }
                }
                return sb.Length == 0 ? "no trailer with a rack" : sb.ToString();
            }
            case "clear":
            {
                var all = sapi.World.GetEntitiesAround(me.Pos.XYZ, (float)D(w[1]), (float)D(w[1]), e => e is EntityItem || e.Code.Path.StartsWith("lawnmower") || e.GetType().Name == "EntityTrailer");
                foreach (Entity e in all) e.Die(EnumDespawnReason.Removed);
                return "removed " + all.Length;
            }
        }
        throw new Exception("unknown " + w[0]);
    }
}

static class Ext
{
    public static ItemStack Also(this ItemStack s, int n) { s.StackSize = n; return s; }
}
