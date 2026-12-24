# Modern Power Tools — a Vintage Story mod (1.22)

Ten power tools for land, rock and wood: petrol ones with a starter cord, and battery ones that are always ready. Six colours
each. The tools run on petrol or battery packs; generators charge the packs and power bulbs and work lights.

## In game

| | What it does |
|---|---|
| **Chainsaw** | Fells a whole tree in one cut, saws single logs, clears leaves |
| **Pole saw** | Reaches 7.5 blocks: branches and leaves without a ladder. What it would cut is outlined |
| **String trimmer** | Trims grass and soft plants around the spot you point at, down to a stubble that grows back |
| **Brush cutter** | Wider sweep, down to the ground; also takes reeds, bushes, saplings, vines and leaves, and harvests ripe crops (unripe ones are spared) |
| **Jackhammer** | Breaks rock, ore and soil, a quarter faster than a steel pickaxe, and masonry into loose bricks and stones. Where cave-ins are on, the pounding can bring an unsupported roof down |
| **Cut-off saw** | Cuts rock out in whole blocks, without freeing all six sides first, in about five seconds each. Ore drops as usual |
| **Angle grinder** | A chisel without a hammer: hold the button and the disc takes voxel after voxel. Cuts metal blocks, and in the crafting grid turns metal items into bits (with charge in its pack) |
| **Circular saw** | On a block in the world: log → 12 boards, debarked log → 3 support beams, planks → 2 slabs. Any saw recipe in the grid (with charge in its pack) |
| **Reciprocating saw** | Takes apart wood, furniture, metal fittings and ruins. Half of the ruin clutter comes down in one piece |
| **Lawn mower** | Parked on the ground or pushed by the handle. Mows what is under the deck and collects it as dry grass in the bag. Climbs steps, stops at walls and deep drops |

**Controls**

| Action | Control |
|---|---|
| Use a tool | Hold the left mouse button. A petrol engine pulls its cord until it catches (a cold one can take two pulls), then the button is the throttle |
| Angle grinder: start on a new block | Press the button anew: one press starts one block, so that a sweep does not spoil a wall |
| Angle grinder: fill back in, size and material | Right-click; tool mode key (F), as with the chisel |
| Lean a trimmer, brush cutter or pole saw on a wall | Shift + right-click the ground in front of a wall two blocks high |
| Lay any other tool down | Shift + right-click a block. All but the mower also hang on a tool rack |
| Mower: set down | Right-click a block with the mower item |
| Mower: take the handle, let go | Right-click with an empty hand. Letting go stops the engine |
| Mower: start the engine | Hold the left mouse button |
| Mower: empty the bag, then pick it up | Shift + right-click with an empty hand |

A petrol engine stops by itself after idling for 12 seconds, under water, and when the tool is put away.

**Fuel and batteries.** The tools never wear out: their bar is the fuel in the tank or the charge of the pack. An empty tool stays
whole but will not run, and does not count as a saw or chisel in the crafting grid either (in creative too: the grid does not know
who crafts). In creative mode, and with `FuelUse` at 0, no fuel is used. Taking a cart apart with a cordless saw costs as much
charge as a block of work.

| | How |
|---|---|
| Fill a petrol tool | Tool + fuel can (5 L) or jerrycan (20 L) in the crafting grid. The can gives only what the tank takes |
| Fill a can | Right-click a barrel or bucket of petrol or Aqua Vitae with it (Aqua Vitae goes 60% as far). Petrol from Vintage Engineering, Petroleum Age, Hex's Mechworks and Tillerworks counts too. Traders sell full cans |
| Change a cordless tool's or the flashlight's pack | Tool + pack in the crafting grid: the new pack goes in, the old one comes back out with its charge |
| Generator | Right-click with a can to pour fuel in, with an empty hand to start or stop it. It burns more under load, runs (and burns) only while its area is loaded, and powers everything within 50 blocks |
| Charger | Right-click with a pack to put it on, with an empty hand to take it off. Charges while a generator in reach runs |
| Work light | Right-click with a pack to put it in, with an empty hand to switch it; sneak + right-click takes the pack out. Runs on a generator in reach, else on its pack |
| With Electrical Progressive | Lay its 128 V cable on the floor up to the generator: it feeds the network with what chargers and lights nearby leave over. Its charger fills our packs; keep it under a roof, that mod burns out unprotected devices in the rain |
| Bulb on a cord | Hangs under any block; lights while a generator in reach runs, with a faint mains hum (the game's ambient sound volume) |
| Flashlight | Right-click to switch it |

One tank or large pack lasts about: chainsaw or pole saw 500 logs, trimmer or brush cutter 1500 plants, mower 3000 grass,
jackhammer 1500 rock, cut-off saw 120 blocks, circular or reciprocating saw 300 blocks, angle grinder 2000 voxels, flashlight 20
game hours. A small pack holds 40% of a large one. The small generator runs about 4 game days on its 3.6 L at full load, much longer lightly loaded.

**Crafting.** The leather in the recipe (plain leather = red) picks the colour.

```
Chainsaw      Pole saw      Trimmer       Brush cutter  Lawn mower
.  L  S       C  .  L       .  .  L       .  R  L       .  L  R     L = leather         G = temporal gear
C  G  S       R  R  G       R  R  G       R  R  G       P  G  R     S = steel plate     P = iron plate
.  S  S       .  .  S       T  .  P       S  .  S       P  P  P     R = rod (steel; iron for trimmer and mower)
```

```
Jackhammer    Cut-off saw   Angle grinder  Circular saw  Reciprocating saw
R  L  S       D  L  S       D  P  L        L  P  R       R  P  L     D = crushed quartz (4; 2 for the grinder)
S  G  S       D  G  S       .  G  R        P  G  .       .  G  P     R = rod (steel for the jackhammer, else iron)
R  S  .       .  S  S
```
C = steel chain, T = 4 flax twine

```
Fuel can   Jerrycan   Pack 2 Ah   Pack 5 Ah   Flashlight   Small gen.   Large gen.   Charger   Work light   Bulb (2)
R          P  R       C  L  S     C  L  S     Q  L         P  L  P      S  L  S      C P C     Q  C  Q      Q
P          P  P                   C  L  S     P  C         P  G  P      S  G  S                .  R  .      C
                                                           .  C  .      C  R  C                R  .  R      T
```
R = 2 resin (fuel can), iron rod (jerrycan, large generator, work light); P = iron plate; C = copper plate; L = lead plate
(packs) or leather; S = 2 sulfur powder (packs) or steel plate; Q = clear quartz; T = flax twine

## Settings

`ModConfig/outdoorpower.json` on the server: `FuelUse` (1 = as above, 2 = twice as thirsty, 0 = no fuel), `MotorFuels`
(liquids that run the engines, and how far a litre goes against petrol), `PowerRadius` (50), `RuinFuelLootMult`
(fuel cans in the ruins of the Real World mod, 0 = none), `SawSpeed`, `EasyStart`,
`IdleShutoffSeconds`, `CreatureDamage`, `MaxTreeBlocks`, `JackhammerCaveIns`, `SalvageChance`, `MowerSlowdown`, `BagCapacity`.
The world's tool mining speed and a class's mining speed count for the saws and the jackhammer too.
How fast a tool is in which material: `attributes.ope.Speeds` of its item type. What masonry breaks into: `config/rubble.json`.
`ModConfig/outdoorpower-client.json` on each client: `EngineVolume` (0 to 1), `Particles`, `Vibration` (0 = none, 1 = as meant, up
to 2). Out-of-range values in either file are clamped and written back on start.

The mod has to be on the server and on every client.

## Building

`dotnet build -c Release` writes `bin/Release/outdoorpower_<version>.zip`. Set `VINTAGE_STORY` if the game is not in
`G:\Games\Vintagestory`. The assets are generated; after a change run what applies, in this order:

| Script | Writes |
|---|---|
| `python tools/build_models.py [model...]` | shapes, textures and anchor points from `tools/models/*.py` (kit: `tools/vkit`) |
| `node tools/pose/gen-poses.js --write [--render]` | the player's poses, solved from the grip anchors and `tools/pose/poses.js` |
| `node tools/gen_assets.js [--sheet icons.png]` | items, blocks, entity, recipes |
| `python tools/sound/build_sounds.py [tool...]` | sounds, from CC0 recordings it downloads |

`python tools/shots/session.py` runs the mod in a real client off-screen, driven by a step file (needs the VS Backrooms rig next
to this folder).

`python tools/moddb/build_description.py` writes the ModDB description (`docs/moddb-description.html`) and a preview with the
summary and the gallery list (`docs/moddb/index.html`). Its pictures are `docs/moddb/img/`: the hero and the logos from
`python tools/make_keyart.py`, the rest in-game screenshots taken with the session above.

## Licence

Code: GPL-3.0 (`LICENSE`). Models, textures, sounds and text: CC BY-SA 4.0 (`LICENSE-CONTENT`). Third-party work: `CREDITS.md`.

## Changelog

- **0.100.0-pre.10**: a code review, a hum and fairer empty tools.
  - **Bulbs** hum faintly while they are lit (the game's ambient sound volume). Several close together sound as one.
  - **Empty tools** no longer count as a saw or chisel in the crafting grid; the angle grinder needs charge to fill voxels back in; taking a cart apart with a cordless saw needs charge and costs as much as a block of work.
  - **Creative mower** fills its grass bag (it still uses no fuel).
  - More fuel cans at ruined petrol stations, car repair and hardware shops of the Real World mod.
  - **Fixes.** The flashlight takes a battery pack in the crafting grid; fuel a tool still owed is settled when it leaves the hand; the crack overlay keeps pace with tool speed; the mower's "no room" message is in the player's language; the bulb's place-failure message shows; out-of-range client settings are clamped and written back.
- **0.100.0-pre.9**: generators feed **Electrical Progressive**'s 128 V cables with what they have left over, and that mod's charger fills our packs at our pace.
- **0.100.0-pre.8**: fuel and power.
  - The tools no longer wear: their bar is the fuel in the tank or the charge of the pack. An empty tool stays whole but will not run.
  - Fuel cans, jerrycans, petrol (and Aqua Vitae), battery packs, two generators, a charger, bulbs on a cord, a work light and a flashlight.
  - Fuel cans in the ruins of the **Real World** mod, with their own rarity setting.
- **0.100.0-pre.7**: the jackhammer, cut-off saw and workshop tools slowed to the game's own tools; the jackhammer crushes masonry into loose bricks and stones.
- **0.100.0-pre.6**: the creative inventory tab shows its name.
- **0.100.0-pre.5**: five new tools: jackhammer, cut-off saw, angle grinder, circular saw and reciprocating saw.
- **0.100.0-pre.4**: renamed to **Modern Power Tools**.
- **0.100.0-pre.1 to pre.3**: the first tools (chainsaw, pole saw, string trimmer, brush cutter, lawn mower), their sounds and poses, tools that lean on walls and hang on racks.
