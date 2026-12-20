# Modern Power Tools — a Vintage Story mod (1.22)

Ten power tools for land, rock and wood: petrol ones with a starter cord, and battery ones that are always ready. Six colours
each. No fuel or charging needed.

## In game

| | What it does |
|---|---|
| **Chainsaw** | Fells a whole tree in one cut, saws single logs, clears leaves |
| **Pole saw** | Reaches 7.5 blocks: branches and leaves without a ladder. What it would cut is outlined |
| **String trimmer** | Trims grass and soft plants around the spot you point at, down to a stubble that grows back |
| **Brush cutter** | Wider sweep, down to the ground; also takes reeds, bushes, saplings, vines and leaves, and harvests ripe crops (unripe ones are spared) |
| **Jackhammer** | Breaks rock, ore and soil, a quarter faster than a steel pickaxe, and masonry into loose bricks and stones. Where cave-ins are on, the pounding can bring an unsupported roof down |
| **Cut-off saw** | Cuts rock out in whole blocks, without freeing all six sides first, in about five seconds each. Ore drops as usual |
| **Angle grinder** | A chisel without a hammer: hold the button and the disc takes voxel after voxel. Cuts metal blocks, and in the crafting grid turns metal items into bits |
| **Circular saw** | On a block in the world: log → 12 boards, debarked log → 3 support beams, planks → 2 slabs. Any saw recipe in the grid |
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

**Wear and repair.** The tools wear like any other, and break when their durability runs out. Stone costs a saw or blade a lot of
wear, loose stones do the same to the mower. To repair a tool put it into the crafting grid together with plates; a stack of them is
used up only as far as needed.

| | Repaired with | One plate restores |
|---|---|---|
| Chainsaw, jackhammer, cut-off saw | steel plate | 34% |
| Pole saw, brush cutter | steel plate | 50% |
| Trimmer, angle grinder, circular saw, reciprocating saw | iron plate | 50% |
| Lawn mower | iron plate | 34% |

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

## Settings

`ModConfig/outdoorpower.json` on the server: `Wear`, `SawSpeed`, `EasyStart`,
`IdleShutoffSeconds`, `CreatureDamage`, `MaxTreeBlocks`, `JackhammerCaveIns`, `SalvageChance`, `MowerSlowdown`, `BagCapacity`.
The world's tool mining speed and a class's mining speed count for the saws and the jackhammer too.
How fast a tool is in which material: `attributes.ope.Speeds` of its item type. What masonry breaks into: `config/rubble.json`.
`ModConfig/outdoorpower-client.json` on each client: `EngineVolume`, `Particles`, `Vibration`.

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

## Licence

Code: GPL-3.0 (`LICENSE`). Models, textures, sounds and text: CC BY-SA 4.0 (`LICENSE-CONTENT`). Third-party work: `CREDITS.md`.
