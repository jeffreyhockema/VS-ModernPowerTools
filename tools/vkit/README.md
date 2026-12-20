# vkit: how the tool models are made

`python tools/build_models.py [names]` builds shapes, textures and anchor files from `tools/models/<name>.py`;
`python tools/vkit/render.py <name> --views hero,rear,side,front --float 12 --out x.png` shows what ships (see its docstring).
The kit comes from the Dirt Bike mod (`..\VS Cycle\tools\vkit`, its models in `tools\vehicles` are the quality bar and the best
examples to read), adapted for tools: variant groups, anchors, item output.

## Space and units
Front -X, up +Y, the operator's LEFT is +Z, centre plane z = 8. The operator stands on the +X side and looks towards -X.
**Tools are modelled at 32 px = 1 m** (drawn at 0.5 to 0.6 in the game), proportions a little chunky (handles, knobs and controls
10 to 25 % thicker than real, since the player's hands are big blocks). The jerrycan is a block: 16 px = 1 block, inside 0..16.
Handheld tools: x around 8 for the powerhead, shafts run horizontally along -X (height constant), everything above y = 0.
Parts are in absolute rest-pose coordinates, whatever group they are in.

## Modelling (shape.py, comps.py, skin.py)
`v = Vehicle(name)`; `g = v.group(name, pivot)`. Primitives on a group: `box, beam, tube, cyl, ring, path, coil, radial, instance`;
`sym=True` adds the mirrored twin. comps: `tyre, alloy_wheel, spring, bolt_row` ... skin.py: `skin(g, points, facets, mat, out=...)`
covers low-poly facets with thin bevelled panels, for real silhouettes of plastic shrouds and cowls (how the bikes get their shapes).

## Materials (mats.py)
PAINT, PAINT2, ACCENT, PAINT_DARK go to the per-colour sheet (six colour variants); STEEL, CHROME, ALU, CASTALU, DARKMETAL, BLACKMETAL,
PLASTIC_BLACK, RUBBER, GRIP ... to the base sheet. `MAT.but(name=..., pattern=..., graphics=...)` for decals, lettering, fins.
The family's brand is the fictional **FALX** (as on the bikes); no real brands, no real trade dress names.

## Variant groups: everything that moves
Nothing is animated by joints. Root groups that belong to a family are shown one at a time by the game (src/ToolMesh.cs); pass them as
`variants={"Spin": ["SpinIdle", "Spin0", ...]}` to bake, the first one is the default (engine off, also used in the GUI).
| family | tool | groups |
|---|---|---|
| `Chain` | chainsaw, polesaw | `Chain0`..`Chain3`: the whole chain, moved on by a quarter of the cutter spacing each; frame 4 = frame 0 |
| `Spin` | trimmer, brushcutter, mower | `SpinIdle` at rest; `Spin0`..`Spin3` at speed: rotated so that they loop, with motion blur (cut-out streak arcs) |
| `Cord` | all | `CordIn` starter handle seated, `CordOut` handle pulled out with the cord |
| `Lever` | mower | `LeverOff`, `LeverOn`: the engine stop bar, released / squeezed against the handle |
| `Bag` | mower | `BagEmpty`, `BagFull`: clippings visible in the bag's opening |
The mower's `WheelsFront` / `WheelsRear` are plain root groups with the pivot on the axle; the game turns them about z.

## Anchors
`anchors={...}`: points in model px, read by the game (particles, hands) and by tools/pose. Every powered tool has
`gripR`, `gripL` centre of the right / left hand grip; `gripRdir`, `gripLdir` unit vector along the grip (thumb end);
`cut` where chips fly from; `exhaust`, `exhaustDir`; `cord` the starter handle seated. Saws: `barTip`. Mower: `axleFront`, `axleRear`,
`wheelR`, `bag` (opening), `discharge`.

## Baking (bake.py)
Texels with noise, bevel highlights, wear, dirt and ray-traced occlusion. Use `ground=False` and a low `dirt` (about 0.15) for handheld
tools; the mower stands on the ground. Put as many copies as possible on shared textures (`instance`, `radial`, `sym`).
Budget per tool: about 350 to 800 boxes drawn at a time, sheets 512 wide and at most 1024 high each.
