# Outdoor Power Equipment — a Vintage Story mod (1.22)

A chainsaw, a pole saw, a string trimmer, a brush cutter and a walk-behind lawn mower, each with a starter cord and
real engine sounds. Six colours each. No fuel needed.

## In game

| | What it does |
|---|---|
| **Chainsaw** | Fells a whole tree in one cut, saws single logs, clears leaves |
| **Pole saw** | Reaches 7.5 blocks: branches and leaves without a ladder. What it would cut is outlined |
| **String trimmer** | Trims grass and soft plants around the spot you point at, down to a stubble that grows back |
| **Brush cutter** | Wider sweep, down to the ground; also takes reeds, bushes, saplings, vines and leaves, and harvests ripe crops (unripe ones are spared) |
| **Lawn mower** | Parked on the ground or pushed by the handle. Mows what is under the deck and collects it as dry grass in the bag. Climbs steps, stops at walls and deep drops |

**Controls**

| Action | Control |
|---|---|
| Use a tool | Hold the left mouse button: it pulls the cord until the engine catches (a cold one can take two pulls), then it is the throttle |
| Lean a trimmer, brush cutter or pole saw on a wall | Shift + right-click the ground in front of a wall two blocks high |
| Lay a chainsaw down | Shift + right-click a block. All four also hang on a tool rack |
| Mower: set down | Right-click a block with the mower item |
| Mower: take the handle, let go | Right-click with an empty hand. Letting go stops the engine |
| Mower: start the engine | Hold the left mouse button |
| Mower: empty the bag, then pick it up | Shift + right-click with an empty hand |

An engine stops by itself after idling for 12 seconds, under water, and when the tool is put away.

**Wear and repair.** The tools wear like any other, and break when their durability runs out. Stone costs a saw or blade a lot of
wear, loose stones do the same to the mower. To repair a tool put it into the crafting grid together with plates; a stack of them is
used up only as far as needed.

| | Repaired with | One plate restores |
|---|---|---|
| Chainsaw | steel plate | 34% |
| Pole saw, brush cutter | steel plate | 50% |
| Trimmer | iron plate | 50% |
| Lawn mower | iron plate | 34% |

**Crafting.** The leather in the recipe (plain leather = red) picks the colour.

```
Chainsaw      Pole saw      Trimmer       Brush cutter  Lawn mower
.  L  S       C  .  L       .  .  L       .  R  L       .  L  R     L = leather         G = temporal gear
C  G  S       R  R  G       R  R  G       R  R  G       P  G  R     S = steel plate     P = iron plate
.  S  S       .  .  S       T  .  P       S  .  S       P  P  P     R = rod (steel; iron for trimmer and mower)
```
C = steel chain, T = 4 flax twine

## Settings

`ModConfig/outdoorpower.json` on the server: `Wear`, `SawSpeed`, `EasyStart`,
`IdleShutoffSeconds`, `CreatureDamage`, `MaxTreeBlocks`, `MowerSlowdown`, `BagCapacity`.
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
