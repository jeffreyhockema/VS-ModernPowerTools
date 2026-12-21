# Handoff to Modern Off-Road Vehicles: vehicle fuel, a fuel trailer, a tool trailer

From the Modern Power Tools project (`VS OPE`, mod id `outdoorpower`), 2026-12-20. The user decided these points in that project
and wants the vehicle side done in Modern Off-Road Vehicles (`VS Cycle`, mod id `morvehicles`). Nothing here has been changed in
VS Cycle. Ask the user before deviating from a decision marked **decided**.

## What Power Tools is adding (so the two mods share one fuel)

- **decided:** tools no longer wear out; their durability bar is the fuel tank (petrol tools) or the battery charge (cordless).
  Empty tools don't break, they just don't run. Creative mode uses no fuel, and empty tools still run there. A setting turns fuel
  off (a multiplier: 1 = default, 0 = no fuel).
- **decided:** one fuel for everything (no two-stroke mix), carried in two liquid containers that work like a bucket:
  - `outdoorpower:fuelcan`: 5 L plastic can.
  - `outdoorpower:jerrycan`: 20 L steel jerrycan.
  - Both fill from barrels and buckets and pour with right click.
- **decided:** where fuel comes from:
  - Petrol is a liquid, `outdoorpower:petrolportion`, 100 portions per litre like every vanilla liquid. It comes as full cans from
    loot and traders.
  - The game's own Aqua Vitae (`game:alcoholportion`) works at about 0.6 of petrol.
  - Other mods' petrol counts at full value when they are installed, for example `vinteng:gasolineportion`.
  - Real World will add fuel to ruins and petrol-station tanks itself.
- **Shared convention (proposed by Power Tools, please use it):** every liquid that can run an engine carries the item attribute
  `"motorFuel": <factor>`, meaning litres of petrol per litre of this liquid. Values:
  - `outdoorpower:petrolportion` is 1.
  - Power Tools patches `game:alcoholportion` to 0.6 and the oil mods' gasoline to 1.
  - Read the factor from the liquid inside a container (`BlockLiquidContainerBase.GetContent`).
  - This way Off-Road Vehicles needs no code dependency on Power Tools: without it there is simply no `motorFuel` liquid except
    whatever another mod brings. Consider a fallback for players without Power Tools, for example accepting `game:alcoholportion`
    with your own factor.
- Cordless tools use battery packs (`outdoorpower:batterysmall`, `outdoorpower:batterylarge`) charged on a charger powered by a
  generator within about 50 blocks. The golf cart is electric; whether it charges at a Power Tools generator is your call. It
  could count as a charger load when parked within range, but that needs code against Power Tools, so it is optional.

## Vehicle fuel (decided: realistic, generous by default, scalable for a challenge)

The user wants realistic consumption that accounts for hills and rough ground, without being complicated, reasonably balanced for
players who want a challenging game. Research (sources in the Power Tools conversation) gives:

| Vehicle (VS Cycle) | Real tank | Realistic off-road use | Range per tank |
|---|---|---|---|
| Dirt bike 250 | about 8 L | 4–5 L/100 km | about 160 km |
| Enduro 890 twin | about 15 L | 6–7 L/100 km | about 220 km |
| Sport ATV 450 | about 12 L | 7–9 L/100 km | about 150 km |
| Dune buggy 1600 | about 38 L | 12–24 L/100 km in dunes, 8–9 on roads | 150–300 km |
| Sport UTV 1000 turbo | about 35 L | 19–23 L/100 km | about 170 km |
| Utility UTV 900 diesel | about 35 L | 12–15 L/100 km (diesel; accept the same fuel, it's a game) | about 250 km |
| Snowmobile 850 | about 40 L | 10–16 L/100 km on trail, 21–26 in powder | 150–300 km |
| Golf cart | electric | — | 40–80 km |

**Recommended model:** consumption by distance, since 1 block = 1 m. Work it out on the server from `Pos` changes, because the
rider's client runs the physics.

> litres = base L/100 km × distance/100 000 × surface factor × tow factor + climb term + idle L/h × running time

- **Surface factor** (from rolling-resistance data; use `SurfaceProps` or the surface kind): road or path 1.0; dirt or grass 1.2;
  gravel 1.3; forest floor 1.4; mud or soft soil 1.8; sand 2.0–2.5; snow 2.0.
  - For the snowmobile: snow 1.0, deep powder 1.5, bare ground 1.5 (it shouldn't be driven there anyway).
- **Climb term:** about 0.09 L per 100 m climbed for a 700 kg UTV with riders, and 0.03 L for a 250 kg bike with rider (m·g·Δh at
  about 22 % efficiency). Nothing comes back going downhill.
- **Boost:** a factor of about 1.3 while boosting.
- **Tow factor:** use `TrailerSpec.Power` as load: utility trailer about 1.15, cargo trailer about 1.3.
- **Idle:** about 0.3–0.8 L per real hour, and only while the engine runs.
- Real ranges of 150–300 km are huge next to Vintage Story travel distances, so realistic figures at 1× are already generous. That
  matches the user's "pretty generous by default". Players who want a challenge use the multiplier (2–5×) and scarcer loot.
  Suggested settings in `morvehicles.json`:
  - `FuelUse` (1 = realistic, 0 = off);
  - optionally `TankScale`.
  - Creative uses no fuel.
- **Refuel:** right click the vehicle with a fuel can (pour, like a bucket into a barrel), by the `motorFuel` factor.
- **Show the level:** a tank gauge in the HUD or the info text.
- **Keep the level on pickup:** `VehiclePickup.Try` builds a bare `ItemStack` (`src/VehicleBody.cs:106-107`), so copy the fuel
  attribute onto the item and back when placing.

## Improvised fuel trailer (user's idea; my recommendation)

The user asked: "an improvised fuel trailer (big barrel in the normal trailer? what do you think?)". Recommended: yes, as a new
variant of the utility trailer, `morvehicles:fueltrailer-{color}`:

- **Build:** a 200 L steel drum (55 US gal) lying in a timber cradle, or two drums standing and strapped with ratchet straps, on the
  existing utility trailer bed. A rotary hand pump on the bung with a short hose and nozzle, and a spill tray. It reads as
  improvised and needs no new chassis.
- **Recipe:** utility trailer plus drum(s), pump, straps in the grid.
- **Use:** it is a liquid store of about 200–400 L.
  - Right click with a fuel can to fill the can from it, or to empty the can into it.
  - Optionally right click a vehicle while hitched to refuel it straight from the pump.
- **Code:** the trailer is JSON-driven (`attributes.vehicle.trailer`, `VehicleProfile.For`, `src/VehicleProfile.cs:80-122,258-280`).
  The drum is part of the shape. The liquid store needs a small code addition: a watched or saved attribute holding litres and
  liquid code, plus interaction handling in `EntityTrailer.OnInteract` next to the storage box (`src/EntityTrailer.cs:324-382`).
- **Keep the fuel on pickup:** pickup must copy the fuel to the item and back, as above.

## Tool trailer (user's idea)

"Some sort of tool trailer where each of the tools we offer have a space to fit and be visible when they're loaded."

- **Build:** an open utility or landscaper trailer with a mesh side rack (the kind landscapers use): racks on the side rails for the
  long tools, a lockable box for the hand-held ones, and the mower on the deck behind a loading ramp.
- **Slots:** one per Power Tools item, each with a fixed visible spot:
  - side rack: string trimmer, brush cutter, pole saw;
  - deck: lawn mower;
  - chainsaw, jackhammer and cut-off saw in cradles on the deck;
  - angle grinder, circular saw and reciprocating saw on a shelf;
  - fuel cans, packs, flashlight in holders.
- **Item codes** (all `outdoorpower:`, with 6 paint colours `-red|-blue|-green|-orange|-yellow|-black`):
  - `chainsaw-*`, `polesaw-*`, `trimmer-*`, `brushcutter-*`, `jackhammer-*`, `cutoffsaw-*`, `grinder-*`, `circularsaw-*`, `recipsaw-*`
  - `lawnmower-*` (an item; placed it becomes the entity `outdoorpower:lawnmower-*`)
  - planned: `fuelcan`, `jerrycan`, `batterysmall`, `batterylarge`, `flashlight`
- **Code needed in VS Cycle:**
  - Today the client only gets `dirtbikeLoaded` (`src/EntityBehaviorVehicleStorage.cs:40,80-84`), and `TrailerRenderer` toggles
    one `loaded` animation (`TrailerRenderer.cs:108`).
  - For per-slot items, sync the item codes of the rack slots, for example as a watched string array.
  - Then either draw each item's own shape at a slot anchor (best looking, and it shows the tool's paint colour, through the
    game's item mesh cache), or toggle pre-modelled stand-ins.
  - Restrict each rack slot to its tool, by item code wildcard, so the rack stays tidy. Add a few general slots for anything else.
- **Optional:** the rack slots could also accept vanilla long tools (scythe, axe, shovel).

## Not in scope here

- Real World loot and petrol-station tanks: the user asks that project directly.
- Power Tools' own items, generators and chargers: being built in VS OPE now; item codes above are planned and may still change.
  Check `assets/outdoorpower/` in VS OPE before relying on them.
