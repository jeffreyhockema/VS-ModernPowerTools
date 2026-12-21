# Handoff to Real World: fuel in ruins and petrol stations

From the Modern Power Tools project (`VS OPE`, mod id `outdoorpower`), 2026-12-20. Power Tools now runs on fuel, and the user
wants Real World to supply some of it: fuel cans in ruins, and larger underground tanks at petrol stations that players can raid.
Nothing has been changed in VS Real World.

## What to place (all optional: skip when Power Tools is not installed)

| Code | What | Notes |
|---|---|---|
| `outdoorpower:fuelcan` (block) | 5 L plastic can | Liquid container like a jug |
| `outdoorpower:jerrycan` (block) | 20 L steel jerrycan | Liquid container like a jug |
| `outdoorpower:petrolportion` (item) | Petrol, 100 portions per litre | Item attribute `"motorFuel": 1` |

- **Full cans:** give the can stack the attribute `opeFill` (a float, in litres). On first use the can fills itself with that much
  petrol (`BlockFuelCan.GetContents`).
  - Example: `stack.Attributes.SetFloat("opeFill", 3.5f)` gives a can that is two-thirds full.
  - Any `ItemStack` placed in a container works this way.
- **Look items up by code, and skip them if missing,** as `RuinLoot` already does (`src/Worldgen/RuinLoot.cs:57,72`), so Real
  World keeps no dependency on Power Tools.
- **Other fuels:** any liquid with the `motorFuel` attribute runs the engines. The game's Aqua Vitae counts as 0.6, and other mods'
  petrol counts too.

## Ruins (suggested)

- Put a can in some collapsed chests of houses, garages, farms and commercial buildings. Chest filling is in
  `RuinLoot.cs:239-300`; per-class tables are at 143-151.
- Most cans should be partly full, for example 1–5 L in a fuel can or 5–20 L in a jerrycan.
- Suggested rate: roughly 1 chest in 6 to 10 in those classes. Scarcity is the main difficulty lever, so a setting such as
  `FuelLootMultiplier` (0 = none) would help players who want a hard game.

## Petrol stations

- **Today they can't be told apart.** The baker maps `amenity=fuel` into ClassCommercial (`tools/baker/buildings.py:33-40`), so the
  baked `.rwb` data loses the difference.
  - Building flags use bits 1/2/4/8 (`buildings.py:20`), so a `FLAG_FUEL` on a free bit (16 or above) would carry it.
  - Microsoft footprints matched by an amenity point need the same flag (lines 186-197).
  - The data then needs re-baking, plus a branch in `RuinsPass` / `RuinLoot`.
- **Underground tank, first version (no new block):** a small buried vault under the station footprint, roughly 3×3, a few blocks
  down, with a hatch or ladder. Inside are several vanilla barrels (`game:barrel`, 50 L each) holding
  `outdoorpower:petrolportion`, plus a few jerrycans.
  - Suggested total: 100–300 L per station, partly full.
- **Later:** a proper underground tank block (a large tank with a hand pump that fills cans) could come from Power Tools if the user
  wants one. Ask before building one in Real World, so the two mods don't each make their own.
- A forecourt pump block is a nice touch, but decorative only unless it is linked to the tank.

## Decided in Power Tools (for context)

- **Fuel replaces wear:** the tools' durability bar is their tank. Empty tools don't break, they just stop running.
- **Settings:** creative uses no fuel, and a setting turns fuel off entirely.
- **Generosity:** fuel use per tank is generous by default.
- **Other fuel sources:** Aqua Vitae, other mods' petrol, and traders selling cans.
- **Codes are fresh:** the item codes above are in development and not yet released. Check `assets/outdoorpower/` in VS OPE before
  relying on them.
