using System;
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
///   /shot craft durability material n             repairs the held tool in the player's crafting grid
///   /shot count prefix radius                     counts blocks whose code starts with prefix
///   /shot inv prefix                              counts items in the player's inventories
///   /shot clear radius                            removes mowers and dropped items
/// </summary>
public class ShotBotServerSystem : ModSystem
{
    ICoreServerAPI sapi;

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
            case "clear":
            {
                var all = sapi.World.GetEntitiesAround(me.Pos.XYZ, (float)D(w[1]), (float)D(w[1]), e => e is EntityItem || e.Code.Path.StartsWith("lawnmower"));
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
