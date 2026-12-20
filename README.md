# Outdoor Power Equipment — a Vintage Story mod (1.22)

A chainsaw, a pole saw, a string trimmer, a brush cutter and a walk-behind lawn mower, each with a starter cord, a fuel
tank, parts that wear and real engine sounds. Six colours each.

## In game

| | What it does | Modes (F) | Wears |
|---|---|---|---|
| **Chainsaw** | Fells a whole tree in one cut, clears leaves | fell the tree, cut single logs, cut straight into firewood | saw chain |
| **Pole saw** | Reaches 7.5 blocks: branches and leaves without a ladder. What it would cut is outlined | prune, fell what hangs above the cut | saw chain |
| **String trimmer** | Trims grass and soft plants around the spot you point at | trim to a stubble that grows back, clear to the soil | trimmer line |
| **Brush cutter** | Wider sweep; also takes reeds, bushes, saplings, vines and leaves, and harvests ripe crops (unripe ones are spared) | trim, clear | cutter blade |
| **Lawn mower** | Parked on the ground or pushed by the handle. Mows what is under the deck and collects it as dry grass in the bag. Climbs steps, stops at walls and deep drops | two cutting heights | mower blade |

**Controls**

| Action | Control |
|---|---|
| Start the engine | Hold the left mouse button: pulls the cord until it catches (a cold engine can take three pulls). J starts and stops it too |
| Full throttle / cut | Hold the left mouse button |
| Refuel | Hold the right mouse button with a filled jerrycan in your inventory |
| New chain, line or blade | Sneak + hold the right mouse button with the part in your inventory |
| Set a tool down | Ctrl + Shift + right-click a block; the hand tools also hang on a tool rack |
| Set the jerrycan down | Sneak + right-click a block |
| Mower: set down | Right-click a block with the mower item |
| Mower: grab the handle, let go | Right-click with an empty hand. Letting go stops the engine |
| Mower: cutting height / empty the bag / pick up | Empty hand: Ctrl + right-click / Shift + right-click / Shift + right-click once the bag is empty |
| Mower: refuel, new blade | Right-click it with the jerrycan or the blade |

Keep saws and blades off stone, and the mower off loose stones: it costs a lot of wear. An engine stops when the tool is put
away, under water, when the tank is empty, and after idling for 45 seconds.

**Crafting.** The leather in the recipe (plain leather = red) picks the colour.

```
Chainsaw      Pole saw      Trimmer       Brush cutter  Lawn mower
.  L  S       C  .  L       .  .  L       .  R  L       .  L  R     L = leather         G = temporal gear
C  G  S       R  R  G       R  R  G       R  R  G       P  G  R     S = steel plate     P = iron plate
.  S  S       .  .  S       T  .  P       B  .  S       P  B  P     R = rod (steel; iron for trimmer and mower)
```
C = saw chain, T = trimmer line, B = cutter blade / mower blade

| Part (makes 2) | From |
|---|---|
| Saw chain | steel chain + 2 steel bits + hammer |
| Trimmer line | 6 flax twine + beeswax |
| Cutter blade | steel plate + chisel + hammer |
| Mower blade | iron plate + chisel + hammer |

**Fuel.** A jerrycan (3 iron plates, 2 iron nails and strips) holds 10 litres. Put it in the crafting grid with a bucket or jug
that holds at least 2 litres of any spirit and a container with half a litre of flax or olive oil: 2.5 litres of fuel mix go
into the can, on top of what is in it.

## Settings

`ModConfig/outdoorpower.json` on the server: `UseFuel` (false: no fuel needed), `FuelUse`, `Wear`, `SawSpeed`, `EasyStart`,
`IdleShutoffSeconds`, `CreatureDamage`, `MaxTreeBlocks`, `MowerSlowdown`, `BagCapacity`.
`ModConfig/outdoorpower-client.json` on each client: `EngineVolume`, `Particles`, `Vibration`, `ShowGauges`.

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
