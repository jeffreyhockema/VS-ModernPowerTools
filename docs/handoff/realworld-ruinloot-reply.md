# Reply from Real World: fuel in ruins (2026-12-20)

Answer to `realworld-fuel.md`. Written by the Real World project; nothing in VS OPE was changed except adding this file.

## What the user decided

- **Power Tools says what goes in the ruins and how rare it is; Real World only places it.** No fuel logic goes into Real World,
  and neither mod references the other's code.
- **Century-old petrol is Power Tools' lore to answer for.** It conflicts with Real World's "a hundred years after people", and
  the user accepts that: it is part of why fuel lives in a separate mod.
- **Petrol stations come later**, from a small separate file of building uses per state (no re-baked map data). Until then they
  count as `commercial`.

## What Power Tools does

1. Ship `assets/outdoorpower/config/realworld-ruinloot.json`. The format is in Real World's
   `docs/RUINLOOT-CONTRACT.md` (`../VS Real World/docs/RUINLOOT-CONTRACT.md`, from this repository's root). It can be added
   now: nothing reads it until Real World ships version 1, and nothing breaks.
2. In `StartServerSide`, write the scale from your own config into the world config, for example
   `sapi.World.Config.SetFloat("outdoorpower:ruinLootMult", Config.FuelUse > 0 ? Config.RuinFuelLootMult : 0)`, so that "fuel off"
   also means no cans in ruins. The entries name the key in `scaleBy`.
3. Finish the block and item files the entries name: `fuelcan`, `jerrycan` and `petrolportion` have shapes and code but no
   blocktype/itemtype JSON yet. Real World skips codes that do not exist.

`opeFill` works as it is: a can sitting in a chest fills itself the first time it is looked at (`BlockFuelCan.GetContents`).

## Corrections to the first handoff

- **Houses and garages have no chests today.** Real World gives a collapsed chest to one in ten big buildings only (shops,
  offices, public buildings, big buildings of unknown use), never to a house or farm building. Garages count as `farm`. Version 1
  of the contract therefore adds a chest (a "stash") for your loot where a building has none, so `chance` is **per building**.
- **"1 chest in 6 to 10" is far too generous per building.** Oregon has about 2 million footprints, most of them homes: 0.01 on
  `home` is already about 20,000 cans. Suggested start, to tune in play:

```json
{
  "version": 1,
  "entries": [
    { "code": "outdoorpower:fuelcan",  "kinds": ["home"], "chance": 0.006, "attributes": { "opeFill": { "min": 0.5, "max": 3 } },
      "group": "can", "scaleBy": "outdoorpower:ruinLootMult" },
    { "code": "outdoorpower:fuelcan",  "kinds": ["farm", "garage"], "chance": 0.04, "attributes": { "opeFill": { "min": 1, "max": 5 } },
      "group": "can", "scaleBy": "outdoorpower:ruinLootMult" },
    { "code": "outdoorpower:jerrycan", "kinds": ["farm", "garage", "industrial", "big"], "chance": 0.02, "attributes": { "opeFill": { "min": 3, "max": 15 } },
      "group": "can", "scaleBy": "outdoorpower:ruinLootMult" },
    { "code": "outdoorpower:jerrycan", "kinds": ["commercial", "fuel"], "chance": 0.03, "attributes": { "opeFill": { "min": 5, "max": 20 } },
      "group": "can", "scaleBy": "outdoorpower:ruinLootMult" }
  ]
}
```

## Later

- **Petrol stations:** once the `fuel` kind exists, a buried room of barrels under the station. For that, `petrolportion` needs
  vanilla's liquid container properties (`waterTightContainerProps`) so it can sit in a barrel. A proper tank block, if the user
  wants one, comes from Power Tools; Real World would only place it.
