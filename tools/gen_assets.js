// Writes the item, block, entity and recipe JSON of the mod from the tables below, the models (config/anchors, shapes) and the poses
// (tools/pose/hand.json). Run after tools/build_models.py and tools/pose/gen-poses.js:
//   node tools/gen_assets.js [--sheet out.png]    --sheet draws all inventory icons the way the game does
'use strict';
const fs = require('fs'), path = require('path');
const E = require('./pose/vsemu.js'), SV = require('./pose/solve-transforms.js');
const A = path.join(__dirname, '../assets/outdoorpower');
const HAND = JSON.parse(fs.readFileSync(path.join(__dirname, 'pose/hand.json'), 'utf8'));
const COLORS = ['red', 'blue', 'green', 'orange', 'yellow', 'black'];
const write = (file, o) => { const f = path.join(A, file); fs.mkdirSync(path.dirname(f), { recursive: true }); fs.writeFileSync(f, JSON.stringify(o, null, '\t') + '\n'); };
const has = id => fs.existsSync(path.join(A, 'shapes/item', id + '.json'));

// ---------------------------------------------------------------- the machines
// Speeds: block resistance per second, as in the game's tools. Steel: pickaxe 9 in rock and 3.25 in brick, saw 6, axe 11 in wood.
// Rock has a resistance of 8, masonry 2 to 4, a log 4.5, planks 3.5, metal blocks 2, clutter 6.
const TOOLS = {
  chainsaw: {
    tool: 'Axe', durability: 500, rack: 0.34, gui: { tiltX: 14, tiltY: 152, tiltZ: -30, fill: 0.93 },
    ope: { Kind: 'Chainsaw', Model: 'chainsaw', Reach: 4.3, CutSeconds: 0.45, TankLitres: 0.53 },
  },
  polesaw: {
    tool: 'Axe', lean: 12, durability: 500, rack: 0.25, gui: { tiltX: 8, tiltY: 180, tiltZ: -45, fill: 0.94 },
    ope: { Kind: 'PoleSaw', Model: 'polesaw', Reach: 7.5, CutSeconds: 0.7, TankLitres: 0.53 },
  },
  trimmer: {
    tool: 'Scythe', lean: 12, durability: 1500, rack: 0.27, gui: { tiltX: 10, tiltY: 168, tiltZ: 42, fill: 0.94 },
    ope: { Kind: 'Trimmer', Model: 'trimmer', Reach: 3.6, CutSeconds: 0.09, CutRadius: 1.35, DropShare: 0.6, TankLitres: 0.71 },
  },
  brushcutter: {
    tool: 'Scythe', lean: 12, durability: 1500, rack: 0.27, gui: { tiltX: 12, tiltY: 160, tiltZ: 42, fill: 0.92 },
    ope: { Kind: 'BrushCutter', Model: 'brushcutter', Reach: 4, CutSeconds: 0.07, CutRadius: 1.75, DropShare: 1, TankLitres: 0.71 },
  },
  jackhammer: {
    tool: 'Pickaxe', tier: 5, durability: 1500, rack: 0.33, gui: { tiltX: 14, tiltY: 152, tiltZ: -40, fill: 0.94 },
    ope: { Kind: 'Jackhammer', Model: 'jackhammer', Reach: 4.5, TankLitres: 1.8, Shake: 1.6, Speeds: { Stone: 11.25, Ore: 11.25, Ceramic: 4, Brick: 4, Metal: 5, Ice: 5.5, Soil: 4, Gravel: 4, Sand: 4 } },
  },
  cutoffsaw: {
    tool: 'Pickaxe', tier: 5, durability: 120, rack: 0.33, gui: { tiltX: 12, tiltY: 152, tiltZ: -24, fill: 0.94 },
    ope: { Kind: 'CutOffSaw', Model: 'cutoffsaw', Reach: 4.3, TankLitres: 0.71, Speeds: { Stone: 1.6, Ore: 1.6, Ceramic: 1.6, Brick: 1.6, Metal: 1.6, Ice: 2.5 } },
  },
  // tags: what the game's grid recipes know a chisel and a saw by
  grinder: {
    class: 'OpeAngleGrinder', tool: 'Chisel', tags: ['tool', 'tool-chisel'], tier: 5, ground: 0.5, durability: 1000, rack: 0.34, gui: { tiltX: 24, tiltY: 150, tiltZ: -30, fill: 0.92 },
    ope: { Kind: 'Grinder', Model: 'grinder', Reach: 4.5, FuelPerWork: 10, Electric: true, Shake: 0.8, Speeds: { Metal: 1.6 } },
  },
  circularsaw: {
    tool: 'Saw', tags: ['tool', 'tool-saw'], tier: 5, ground: 0.6, behaviors: [{ name: 'EntityDeconstructTool' }], durability: 1000, rack: 0.4, gui: { tiltX: 18, tiltY: 152, tiltZ: -12, fill: 0.9 },
    ope: { Kind: 'CircularSaw', Model: 'circularsaw', Reach: 4.3, FuelPerWork: 3.33, Electric: true, Shake: 0.7, Speeds: { Wood: 3 } },
  },
  recipsaw: {
    tool: 'Axe', tier: 5, ground: 0.5, behaviors: [{ name: 'EntityDeconstructTool' }], durability: 1000, rack: 0.33, gui: { tiltX: 14, tiltY: 152, tiltZ: -34, fill: 0.93 },
    ope: { Kind: 'RecipSaw', Model: 'recipsaw', Reach: 4.5, FuelPerWork: 3.33, Electric: true, Speeds: { Wood: 3.5, Leaves: 4, Plant: 4, Cloth: 3, Metal: 1.5, Clutter: 3 } },
  },
};
const MOWER = {
  durability: 1500, gui: { tiltX: 22, tiltY: 40, tiltZ: 0, fill: 0.95 },
  ope: { Kind: 'Mower', Model: 'mower', CutRadius: 0.95, DropShare: 1, TankLitres: 1.0 },
};
// ---------------------------------------------------------------- models
function variants(id) {
  const f = path.join(A, 'config/anchors', id + '.json');
  return fs.existsSync(f) ? JSON.parse(fs.readFileSync(f, 'utf8')).variants || {} : {};
}
const hiddenOf = id => Object.values(variants(id)).flatMap(g => g.slice(1));
const ignore = id => hiddenOf(id).map(n => n + '*');

const meshes = {};
function mesh(id, sub = 'item') {
  if (meshes[id]) return meshes[id];
  const shape = E.loadShape('outdoorpower:' + sub + '/' + id), hide = new Set(hiddenOf(id));
  shape.elements = shape.elements.filter(e => !hide.has(e.name));
  return meshes[id] = E.tesselate(shape, { textures: Object.assign({}, shape.textures), domain: 'outdoorpower' });
}
/** Inventory transform (blocks get another half turn about x from the game): turned (RX RY RZ, seen from +Z), fitted to the slot. The slot's y axis points down, hence the negative y scale. */
function gui(id, { tiltX = 0, tiltY = 0, tiltZ = 0, fill = 1, dx = 0, dy = 0 }, sub, isBlock = sub === 'block') {
  const tris = mesh(id, sub), c = centre(id, sub), M = E.M;
  let m = M.RX(M.ident(), tiltX * E.D2R); m = M.RY(m, tiltY * E.D2R); m = M.RZ(m, tiltZ * E.D2R);
  const lo = [1e9, 1e9], hi = [-1e9, -1e9];
  for (const t of tris) for (const p of t.p) { const q = M.pt(m, [p[0] - c[0], p[1] - c[1], p[2] - c[2]]); for (const i of [0, 1]) { lo[i] = Math.min(lo[i], q[i]); hi[i] = Math.max(hi[i], q[i]); } }
  const s = r3(48 * fill / 25.6 / Math.max(hi[0] - lo[0], hi[1] - lo[1])), mid = [0, 1].map(i => (lo[i] + hi[i]) / 2 * s * 25.6);
  return { translation: { x: r3(3 - mid[0] + dx), y: r3(1 + mid[1] + dy), z: 0 }, rotation: { x: isBlock ? tiltX - 180 : tiltX, y: tiltY, z: tiltZ }, origin: { x: r3(c[0]), y: r3(c[1]), z: r3(c[2]) }, scaleXyz: { x: s, y: -s, z: s } };
}
function centre(id, sub) { const b = E.bounds(mesh(id, sub)); return b.lo.map((v, i) => (v + b.hi[i]) / 2); }
const r3 = v => Math.round(v * 1000) / 1000;

const paintTex = id => ({ base: { base: `outdoorpower:item/${id}-base` }, paint: { base: `outdoorpower:item/${id}-paint-{color}` } });
const colorGroup = [{ code: 'color', states: COLORS }];
const creative = { general: ['*'], items: ['*'], tools: ['*'], outdoorpower: ['*'] };

/**
 * Set down on the ground, 0.6 of the modelled size or so (32 px = 1 m in the model, 16 px = 1 block in the game): tipped along its length
 * until it rests on the two points it would come to rest on (engine and cutting head, say), not on the lowest one alone.
 */
function onGround(id, scale) {
  const c = centre(id), pts = mesh(id).flatMap(t => t.p).map(p => [p[0], p[1]]).sort((a, b) => a[0] - b[0] || a[1] - b[1]), hull = [];
  for (const p of pts) {
    while (hull.length > 1 && (hull.at(-1)[0] - hull.at(-2)[0]) * (p[1] - hull.at(-2)[1]) - (hull.at(-1)[1] - hull.at(-2)[1]) * (p[0] - hull.at(-2)[0]) <= 0) hull.pop();
    hull.push(p);
  }
  const i = Math.max(1, hull.findIndex(p => p[0] >= c[0])), [p, q] = [hull[i - 1], hull[i]], a = -Math.atan2(q[1] - p[1], q[0] - p[0]);
  const turn = v => [0.5 + (v[0] - 0.5) * Math.cos(a) - v[1] * Math.sin(a), (v[0] - 0.5) * Math.sin(a) + v[1] * Math.cos(a)];
  const low = turn(p)[1], mid = turn([c[0], c[1]])[0];
  return { translation: { x: r3((0.5 - mid) * scale), y: r3(-low * scale), z: r3((0.5 - c[2]) * scale) }, rotation: { x: 0, y: 0, z: r3(a / E.D2R) }, origin: { x: 0.5, y: 0, z: 0.5 }, scale };
}
/** Standing on its engine against the wall at z = 1, deg from upright: the cutting head up, the underside to the wall. */
function leaning(id, scale, deg) {
  const M = E.M, c = centre(id), a = deg * E.D2R, up = [0, Math.cos(a), Math.sin(a)], wall = [0, -Math.sin(a), Math.cos(a)];
  const rot = [-up[0], -up[1], -up[2], 0, -wall[0], -wall[1], -wall[2], 0, 1, 0, 0, 0, 0, 0, 0, 1];   // columns: where x, y, z go
  let low = 1e9, back = -1e9;
  for (const t of mesh(id)) for (const p of t.p) { const q = M.pt(rot, p.map((v, i) => (v - c[i]) * scale)); low = Math.min(low, q[1]); back = Math.max(back, q[2]); }
  const e = SV.eulerXYZ(rot);
  return { translation: { x: r3(0.5 - c[0]), y: r3(-low - c[1]), z: r3(1 - back - c[2]) }, rotation: { x: r3(e[0]), y: r3(e[1]), z: r3(e[2]) }, origin: { x: r3(c[0]), y: r3(c[1]), z: r3(c[2]) }, scale };
}
/** What BlockEntityToolrack does to a tool's mesh after its own transform, for a slot of a rack with that side (turn 0-3: east north west south). */
function rackSlot(slot, turn) {
  const M = E.M, ccw = (turn + 1) % 4, about = (m, f) => M.T(f(M.T(m, 0.5, 0.5, 0.5)), -0.5, -0.5, -0.5), q = Math.PI / 2;
  let m = about(M.ident(), x => M.RY(x, q));
  m = about(m, x => M.RXYZ(x, 0, ccw * q, q));
  m = M.T(m, slot > 1 ? -0.2 : 0.3, 0.433 + (slot > 1 ? -0.1125 : 0), (slot % 2 ? -0.2 : 0.23) * (ccw % 2 ? -1 : 1));
  return about(m, x => M.S(x, 0.6, 0.6, 0.6));
}
/** Hung on a tool rack, cutting end down, flat side to the wall, scale of the modelled size. */
function racked(id, scale) {
  const M = E.M, b = E.bounds(mesh(id)), c = centre(id);
  // the first slot of a south rack: the wall is at z = 1, x 0.73 is the middle of the slot, the rail's face is at z 0.9
  const turn = [0, 1, 0, 0, -1, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1], o = [b.hi[0], c[1], b.hi[2]], at = [0.73, 1.0, 0.9];
  const post = rackSlot(0, 3), inv = SV.inv(post), p = M.pt(inv, at), noShift = m => m.map((v, i) => i > 11 && i < 15 ? 0 : v);
  const e = SV.eulerXYZ(M.mul(noShift(M.S(inv, 0.6, 0.6, 0.6)), turn));
  return { translation: { x: r3(p[0] - o[0]), y: r3(p[1] - o[1]), z: r3(p[2] - o[2]) }, rotation: { x: r3(e[0]), y: r3(e[1]), z: r3(e[2]) }, origin: { x: r3(o[0]), y: r3(o[1]), z: r3(o[2]) }, scale: r3(scale / 0.6) };
}
function dropped(id, scale) {
  const c = centre(id);
  return { translation: { x: 0, y: 0, z: 0 }, rotation: { x: 0, y: 0, z: 0 }, origin: { x: r3(c[0]), y: 0, z: r3(c[2]) }, scale };
}

for (const [id, t] of Object.entries(TOOLS)) {
  if (!has(id) || !HAND[id]) { console.log('skipped ' + id); continue; }
  const c = centre(id);
  write(`itemtypes/${id}.json`, {
    code: id, class: t.class || 'OpePowerTool', tags: t.tags, variantgroups: colorGroup,
    shape: { base: 'outdoorpower:item/' + id, ignoreElements: ignore(id) }, textures: paintTex(id),
    tool: t.tool, tooltier: t.tier, durability: t.durability, maxstacksize: 1, materialDensity: 2400,
    attributes: {
      ope: t.ope, heldItemPitchFollow: 0.75, rotateWhenFalling: false,
      handbook: { groupBy: [id + '-*'] },
      groundStorageTransform: t.lean ? leaning(id, id === 'polesaw' ? 0.57 : 0.6, t.lean) : onGround(id, t.ground || 0.6),
      toolrackTransform: racked(id, t.rack),
    },
    behaviors: [{ name: 'GroundStorable', properties: Object.assign(t.lean
      ? { layout: 'WallHalves', wallOffY: 2, selectionBox: { x1: 0, y1: 0, z1: 0, x2: 1, y2: 0.1, z2: 1 } }
      : { layout: 'SingleCenter', selectionBox: { x1: 0, y1: 0, z1: 0.2, x2: 1, y2: 0.3, z2: 0.8 } }, { collisionBox: { x1: 0, y1: 0, z1: 0, x2: 0, y2: 0, z2: 0 } }) }, ...t.behaviors || []],
    creativeinventory: creative,
    guiTransform: gui(id, t.gui), tpHandTransform: HAND[id], groundTransform: dropped(id, 2.4),
  });
}

/** Held in front of the body (third person, idle animation anim): the model's point o at world point at, its axes turned by rot (a rotation matrix). */
function carried(anim, o, at, rot, scale) {
  const pose = E.seraphPose(E.tpAnims(undefined, anim)), MA = E.M.mul(E.playerModelMat({}), pose.mats.ItemAnchor), inv = SV.inv(MA);
  const ap = pose.elems.ItemAnchor.attachmentpoints.find(p => p.code === 'RightHand'), q = E.M.pt(inv, at);
  const noShift = m => m.map((v, i) => i > 11 && i < 15 ? 0 : v), e = SV.eulerXYZ(E.M.mul(noShift(inv), rot));
  const n = k => +(ap[k] || 0), deg = (v, k) => r3((((v - n(k) + 180) % 360) + 360) % 360 - 180);
  return {
    translation: { x: r3((q[0] - o[0]) / scale - n('posX') / 16), y: r3((q[1] - o[1]) / scale - n('posY') / 16), z: r3((q[2] - o[2]) / scale - n('posZ') / 16) },
    rotation: { x: deg(e[0], 'rotationX'), y: deg(e[1], 'rotationY'), z: deg(e[2], 'rotationZ') }, origin: { x: r3(o[0]), y: r3(o[1]), z: r3(o[2]) }, scale,
  };
}

module.exports = { mesh, rackSlot };   // for drawing the rack outside the game
if (has('mower')) {
  const c = centre('mower');
  write('itemtypes/lawnmower.json', {
    code: 'lawnmower', class: 'OpeLawnMower', variantgroups: colorGroup,
    shape: { base: 'outdoorpower:item/mower', ignoreElements: ignore('mower') }, textures: paintTex('mower'),
    durability: MOWER.durability, maxstacksize: 1, materialDensity: 1200,
    attributes: { ope: MOWER.ope, rotateWhenFalling: false, handbook: { groupBy: ['lawnmower-*'] } },
    heldTpIdleAnimation: 'holdbothhandslarge', creativeinventory: creative,
    guiTransform: gui('mower', MOWER.gui),
    // the deck across both forearms, handle out to the left
    tpHandTransform: carried('holdbothhandslarge', [0.5, 0.1, 0.5], [0, 0.95, 0.5], E.M.RY(E.M.ident(), 0), 0.34),
    groundTransform: dropped('mower', 2.2),
  });
  write('entities/lawnmower.json', {
    code: 'lawnmower', class: 'OpeLawnMower', tags: ['inanimate', 'vehicle'], variantgroups: colorGroup,
    weight: 35, hitboxSize: { x: 0.7, y: 0.6 }, selectionBoxSize: { x: 1.15, y: 1.05 },
    client: { renderer: 'OpeLawnMower', shape: { base: 'outdoorpower:item/mower', ignoreElements: ignore('mower') }, textures: paintTex('mower'), behaviors: [{ code: 'passivephysics' }, { code: 'interpolateposition' }] },
    server: { behaviors: [{ code: 'passivephysics', groundDragFactor: 1 }], spawnconditions: {} },
    sounds: {},
  });
}

// ---------------------------------------------------------------- recipes
const G = (code, quantity) => Object.assign({ type: 'item', code: 'game:' + code }, quantity ? { quantity } : {});
/** One recipe per leather: dyed leather picks the paint, plain leather makes the red one. */
function painted(file, pattern, ingredients, out, outType = 'item', suffix = '') {
  const [w, h] = [pattern.split(',')[0].length, pattern.split(',').length];
  const rec = (L, code) => ({ ingredientPattern: pattern, ingredients: Object.assign({ L }, ingredients), width: w, height: h, output: { type: outType, code: 'outdoorpower:' + out + '-' + code + suffix } });
  write(`recipes/grid/${file}.json`, [
    rec({ type: 'item', code: 'game:leather-normal-*', name: 'color', allowedVariants: COLORS }, '{color}'),
    rec({ type: 'item', code: 'game:leather-normal-plain' }, 'red'),
  ]);
}
painted('chainsaw', '_LS,CGS,_SS', { S: G('metalplate-steel'), G: G('gear-temporal'), C: G('metalchain-steel') }, 'chainsaw');
painted('polesaw', 'C_L,RRG,__S', { S: G('metalplate-steel'), G: G('gear-temporal'), C: G('metalchain-steel'), R: G('rod-steel') }, 'polesaw');
painted('trimmer', '__L,RRG,T_P', { P: G('metalplate-iron'), G: G('gear-temporal'), T: G('flaxtwine', 4), R: G('rod-iron') }, 'trimmer');
painted('brushcutter', '_RL,RRG,S_S', { S: G('metalplate-steel'), G: G('gear-temporal'), R: G('rod-steel') }, 'brushcutter');
painted('jackhammer', 'RLS,SGS,RS_', { S: G('metalplate-steel'), G: G('gear-temporal'), R: G('rod-steel') }, 'jackhammer');
painted('cutoffsaw', 'DLS,DGS,_SS', { S: G('metalplate-steel'), G: G('gear-temporal'), D: G('crushed-quartz', 4) }, 'cutoffsaw');
painted('grinder', 'DPL,_GR', { P: G('metalplate-iron'), G: G('gear-temporal'), R: G('rod-iron'), D: G('crushed-quartz', 2) }, 'grinder');
painted('circularsaw', 'LPR,PG_', { P: G('metalplate-iron'), G: G('gear-temporal'), R: G('rod-iron') }, 'circularsaw');
painted('recipsaw', 'RPL,_GP', { P: G('metalplate-iron'), G: G('gear-temporal'), R: G('rod-iron') }, 'recipsaw');
painted('lawnmower', '_LR,PGR,PPP', { P: G('metalplate-iron'), G: G('gear-temporal'), R: G('rod-iron') }, 'lawnmower');

// recipes of the fuel cans, packs and power things
const shaped = (file, pattern, ingredients, out, outType = 'item', quantity = 1) => {
  const rows = pattern.split(',');
  write(`recipes/grid/${file}.json`, [{ ingredientPattern: pattern, ingredients, width: rows[0].length, height: rows.length, output: { type: outType, code: 'outdoorpower:' + out, quantity } }]);
};
shaped('fuelcan', 'R,P', { R: G('resin', 2), P: G('metalplate-iron') }, 'fuelcan', 'block');
shaped('jerrycan', 'PR,PP', { P: G('metalplate-iron'), R: G('rod-iron') }, 'jerrycan', 'block');
shaped('batterysmall', 'CLS', { C: G('metalplate-copper'), L: G('metalplate-lead'), S: G('powder-sulfur', 2) }, 'batterysmall');
shaped('batterylarge', 'CLS,CLS', { C: G('metalplate-copper'), L: G('metalplate-lead'), S: G('powder-sulfur', 2) }, 'batterylarge');
painted('flashlight', 'QL,PC', { Q: G('clearquartz'), P: G('metalplate-iron'), C: G('metalplate-copper') }, 'flashlight');
painted('generatorsmall', 'PLP,PGP,_C_', { P: G('metalplate-iron'), G: G('gear-temporal'), C: G('metalplate-copper') }, 'generatorsmall', 'block', '-north');
painted('generatorlarge', 'SLS,SGS,CRC', { S: G('metalplate-steel'), G: G('gear-temporal'), C: G('metalplate-copper'), R: G('rod-iron') }, 'generatorlarge', 'block', '-north');
shaped('charger', 'CPC', { C: G('metalplate-copper'), P: G('metalplate-iron') }, 'charger-none-off-north', 'block');
shaped('worklight', 'QCQ,_R_,R_R', { Q: G('clearquartz'), C: G('metalplate-copper'), R: G('rod-iron') }, 'worklight-none-off-north', 'block');
shaped('bulb', 'Q,C,T', { Q: G('clearquartz'), C: G('metalplate-copper'), T: G('flaxtwine') }, 'bulb-off', 'block', 2);

// fuel (Fuel.cs): a petrol tool and a fuel can, or a cordless tool and a battery pack, in the grid; the attributes and the paint stay
// the flashlight takes a pack in the grid like the cordless tools (IBatteryPowered)
const PETROL = ['chainsaw', 'polesaw', 'trimmer', 'brushcutter', 'lawnmower', 'jackhammer', 'cutoffsaw'], ON_PACKS = ['grinder', 'circularsaw', 'recipsaw', 'flashlight'];
const tool = id => ({ type: 'item', code: `outdoorpower:${id}-*`, name: 'color' });
write('recipes/grid/refuel.json', PETROL.flatMap(id => ['fuelcan', 'jerrycan'].map(can => ({
  ingredientPattern: 'TC', recipeGroup: 2, ingredients: { T: tool(id), C: { type: 'block', code: 'outdoorpower:' + can } }, width: 2, height: 1,
  shapeless: true, copyAttributesFrom: 'T', averageDurability: false, name: `${id} ${can} refuel`, output: { type: 'item', code: `outdoorpower:${id}-{color}` },
}))));
write('recipes/grid/battery.json', ON_PACKS.map(id => ({
  ingredientPattern: 'TP', recipeGroup: 2, ingredients: { T: tool(id), P: { type: 'item', code: 'outdoorpower:battery*' } }, width: 2, height: 1,
  shapeless: true, copyAttributesFrom: 'T', averageDurability: false, name: `${id} battery`, output: { type: 'item', code: `outdoorpower:${id}-{color}` },
})));

// petrol: a liquid like the game's, 100 portions to the litre; motorFuel = litres of petrol per litre (Fuel.cs)
write('itemtypes/liquid/petrolportion.json', {
  code: 'petrolportion', class: 'ItemLiquidPortion', matterState: 'liquid',
  attributes: {
    motorFuel: 1, handbook: { ignoreCreativeInvStacks: true },
    waterTightContainerProps: {
      containable: true, itemsPerLitre: 100, texture: { base: 'game:block/liquid/whiskey', alpha: 70 }, allowSpill: true,
      whenSpilled: { action: 'DropContents', stack: { type: 'item', code: 'outdoorpower:petrolportion' } },
    },
  },
  shape: { base: 'game:item/liquid' }, texture: { base: 'game:block/liquid/whiskey', alpha: 70 },
  creativeinventoryStacks: [{ tabs: ['general', 'liquids', 'outdoorpower'], stacks: [{ type: 'block', code: 'game:woodbucket', attributes: { ucontents: [{ type: 'item', code: 'outdoorpower:petrolportion', makefull: true }] } }] }],
  maxstacksize: 5000, materialDensity: 740,
  guiTransform: { translation: { x: 0, y: 1, z: 0 }, rotation: { x: 123, y: -33, z: -13 }, origin: { x: 0.5, y: 0, z: 0.5 }, scale: 1.4 },
  tpHandTransform: { translation: { x: -1.5, y: -1, z: -1.4 } },
});

// ---------------------------------------------------------------- fuel, packs, power
/** Held in the right hand by the model's point g (px), the model upright in the world and turned by yaw (deg), in that idle animation; for carried things. */
function upright(g, yaw, scale, anim) {
  const pose = E.seraphPose(E.tpAnims(undefined, anim)), ap = pose.elems.ItemAnchor.attachmentpoints.find(p => p.code === 'RightHand');
  const n = k => +(ap[k] || 0), MA = E.M.mul(E.playerModelMat({}), pose.mats.ItemAnchor), inv = SV.inv(MA);
  const noShift = m => m.map((v, i) => i > 11 && i < 15 ? 0 : v), e = SV.eulerXYZ(E.M.mul(noShift(inv), E.M.RY(E.M.ident(), yaw * E.D2R)));
  const deg = (v, k) => r3((((v - n(k) + 180) % 360) + 360) % 360 - 180), o = g.map(v => v / 16), a = ['posX', 'posY', 'posZ'].map(k => n(k) / 16);
  return {
    translation: { x: r3((a[0] - o[0]) / scale - a[0]), y: r3((a[1] - o[1]) / scale - a[1]), z: r3((a[2] - o[2]) / scale - a[2]) },
    rotation: { x: deg(e[0], 'rotationX'), y: deg(e[1], 'rotationY'), z: deg(e[2], 'rotationZ') }, origin: { x: r3(o[0]), y: r3(o[1]), z: r3(o[2]) }, scale,
  };
}
const anchors = id => JSON.parse(fs.readFileSync(path.join(A, 'config/anchors', id + '.json'), 'utf8')).anchors;
/** Standing on the ground at the model's base point, scaled about it. */
const standing = (base, scale) => ({ translation: { x: 0, y: r3(-base[1] / 16 * scale), z: 0 }, origin: { x: 0.5, y: 0, z: 0.5 }, scale });
const quadrants = { name: 'GroundStorable', properties: { layout: 'Quadrants', collisionBox: { x1: 0, y1: 0, z1: 0, x2: 1, y2: 0.25, z2: 1 } } };
// the models face -x; the game names the side for where the player stands looking at it (south of it: "north"), so the front turns to the player
const SIDES = { north: 90, east: 0, south: 270, west: 180 };
const sideGroup = { code: 'side', loadFromProperties: 'abstract/horizontalorientation' };
/** The model's bounds as a box, turned with the side. */
function box(id, sub, pad = 0) {
  const b = E.bounds(mesh(id, sub)), c = v => r3(Math.min(1, Math.max(0, v)));
  return { x1: c(b.lo[0] - pad), y1: 0, z1: c(b.lo[2] - pad), x2: c(b.hi[0] + pad), y2: r3(b.hi[1] + pad), z2: c(b.hi[2] + pad) };
}
/** A point of the model (px) in the block once turned to that side, in blocks: as the game turns shapes (rotateY about the centre). */
function turnPoint(p, deg) {
  const a = deg * E.D2R, x = p[0] / 16 - 0.5, z = p[2] / 16 - 0.5;
  return [r3(0.5 + x * Math.cos(a) + z * Math.sin(a)), r3(p[1] / 16), r3(0.5 - x * Math.sin(a) + z * Math.cos(a))];
}
const byType = f => Object.fromEntries(Object.entries(SIDES).map(([side, deg]) => [`*-${side}`, f(deg, side)]));
const solidNot = { sidesolid: { all: false }, sideopaque: { all: false }, emitsideao: { all: false } };

// fuel cans: liquid containers that hold motor fuel only (BlockFuelCan.cs); they stand on the ground four to a block
for (const [id, litres, mat, yaw] of [['fuelcan', 5, 'Other', 90], ['jerrycan', 20, 'Metal', 0]]) {
  if (!has(id)) continue;
  const a = anchors(id), b = box(id, 'item');
  write(`blocktypes/${id}.json`, Object.assign({
    code: id, class: 'OpeFuelCan', shape: { base: 'outdoorpower:item/' + id }, textures: { base: { base: `outdoorpower:item/${id}-base` } },
    behaviors: [quadrants, { name: 'Unplaceable' }, { name: 'RightClickPickup' }],
    attributes: {
      liquidContainerProps: {
        capacityLitres: litres, transferSizeLitres: litres / 10, emptyShapeLoc: `outdoorpower:shapes/item/${id}`,
        opaqueContentShapeLoc: 'game:shapes/block/basic/nothing', liquidContentShapeLoc: 'game:shapes/block/basic/nothing', liquidMaxYTranslate: 0,
      },
      groundStorageTransform: standing(a.base, 0.6), handbook: { groupBy: [id] },
    },
    creativeinventoryStacks: [{ tabs: ['general', 'items', 'outdoorpower'], stacks: [
      { type: 'block', code: 'outdoorpower:' + id },
      { type: 'block', code: 'outdoorpower:' + id, attributes: { ucontents: [{ type: 'item', code: 'outdoorpower:petrolportion', makefull: true }] } },
    ] }],
    blockmaterial: mat, replaceable: 900, resistance: 1, lightAbsorption: 0, maxStackSize: 1, liquidSelectable: 1,
    collisionbox: { x1: 0.3, y1: 0, z1: 0.3, x2: 0.7, y2: r3(b.y2 * 0.6), z2: 0.7 }, selectionbox: { x1: 0.3, y1: 0, z1: 0.3, x2: 0.7, y2: r3(b.y2 * 0.6), z2: 0.7 },
    tpHandTransform: upright(a.gripR, yaw, 0.6), guiTransform: gui(id, { tiltX: 18, tiltY: yaw ? 35 : 125, fill: 0.92 }, 'item', true), groundTransform: dropped(id, 2.4),
  }, solidNot));
}

// battery packs: their durability is their charge (ItemBatteryPack.cs); "chargable" lets Electrical Progressive's charger fill them,
// "consume" is its joules per point: about as fast as our own charger
for (const [id, cap] of [['batterysmall', 400], ['batterylarge', 1000]]) {
  if (!has(id)) continue;
  const a = anchors(id);
  write(`itemtypes/${id}.json`, {
    code: id, class: 'OpeBatteryPack', tags: ['outdoorpower-battery'], shape: { base: 'outdoorpower:item/' + id, ignoreElements: ignore(id) },
    textures: { base: { base: `outdoorpower:item/${id}-base` } }, durability: cap, maxstacksize: 1, materialDensity: 2000,
    attributes: { chargable: true, consume: 36, groundStorageTransform: standing(a.base, 0.6), handbook: { groupBy: [id] } },
    behaviors: [quadrants], creativeinventory: creative,
    tpHandTransform: upright(a.gripR, 90, 0.6), guiTransform: gui(id, { tiltX: 25, tiltY: 40, fill: 0.8 }), groundTransform: dropped(id, 2.4),
  });
}

// the flashlight: on a battery pack, lit while switched on (ItemFlashlight.cs)
if (has('flashlight')) {
  const a = anchors('flashlight');
  write('itemtypes/flashlight.json', {
    code: 'flashlight', class: 'OpeFlashlight', variantgroups: colorGroup, shape: { base: 'outdoorpower:item/flashlight', ignoreElements: ignore('flashlight') },
    textures: paintTex('flashlight'), durability: 1000, maxstacksize: 1, materialDensity: 1500,
    attributes: { lightHsvOn: [8, 1, 16], groundStorageTransform: standing(a.base, 0.6), handbook: { groupBy: ['flashlight-*'] } },
    behaviors: [quadrants], creativeinventory: creative,
    // held out in front like the game's torch, so that it shows in first person too
    heldRightTpIdleAnimation: 'holdinglanternrighthand',
    tpHandTransform: upright(a.gripR, 90, 0.6, 'holdinglanternrighthand'), guiTransform: gui('flashlight', { tiltX: 10, tiltY: 60, fill: 0.95 }), groundTransform: dropped('flashlight', 2.4),
  });
}

// generators: placed blocks that burn fuel and power things in reach (Generator.cs)
const GENERATORS = {
  generatorsmall: { watts: 1800, tankLitres: 3.6, fullLoadLitresPerHour: 1.12, grip: [8, 7.6, 8], hand: 0.5, gui: { tiltX: 20, tiltY: 130 } },
  generatorlarge: { watts: 5500, tankLitres: 25, fullLoadLitresPerHour: 2.9, grip: [8, 9.9, 8], hand: 0.35, gui: { tiltX: 20, tiltY: 130 } },
};
for (const [id, g] of Object.entries(GENERATORS)) {
  if (!fs.existsSync(path.join(A, 'shapes/block', id + '.json'))) continue;
  const a = anchors(id), b = box(id, 'block'), ex = a.exhaust.map((v, i) => v + (a.exhaustDir[i] || 0) * 0.6);
  write(`blocktypes/${id}.json`, Object.assign({
    code: id, class: 'OpeGenerator', entityClass: 'OpeGenerator', variantgroups: [{ code: 'color', states: COLORS }, sideGroup],
    behaviors: [{ name: 'HorizontalOrientable', properties: { dropBlockFace: 'north' } }],
    shapeByType: byType(deg => ({ base: 'outdoorpower:block/' + id, rotateY: deg })),
    textures: { base: { base: `outdoorpower:block/${id}-base` }, paint: { base: `outdoorpower:block/${id}-paint-{color}` } },
    attributes: {
      generatorByType: byType(deg => ({ watts: g.watts, tankLitres: g.tankLitres, fullLoadLitresPerHour: g.fullLoadLitresPerHour, sounds: id, exhaust: turnPoint(ex, deg) })),
      handbook: { groupBy: [id + '-*'] },
    },
    creativeinventory: { general: ['*-north'], mechanics: ['*-north'], outdoorpower: ['*-north'] },
    blockmaterial: 'Metal', resistance: 2.5, lightAbsorption: 0, maxStackSize: 1, replaceable: 100,
    collisionboxByType: byType(deg => Object.assign({}, b, { rotateY: deg })), selectionboxByType: byType(deg => Object.assign({}, b, { rotateY: deg })),
    sounds: { place: 'game:block/anvil', break: 'game:block/anvil', hit: 'game:block/anvil' },
    tpHandTransform: upright(g.grip, 0, g.hand), guiTransform: gui(id, g.gui, 'block'), groundTransform: { origin: { x: 0.5, y: 0, z: 0.5 }, scale: 2.2 },
  }, solidNot));
}

// things that take power: the charger, the work light and the bulb (Consumers.cs); they show their state by variant
const consumer = (id, o) => {
  if (!fs.existsSync(path.join(A, 'shapes/block', id + '.json'))) return;
  const vs = variants(id), hideAll = Object.values(vs).flat();
  // which of the model's groups show for a variant code: "<Family><State>" from the block's own variant states
  const shown = parts => hideAll.filter(n => !parts.some(p => n.toLowerCase() === p.toLowerCase()));
  const b = box(id, 'block', 0.02);
  write(`blocktypes/${id}.json`, Object.assign({
    code: id, class: o.cls || 'OpeConsumer', entityClass: o.entity, variantgroups: o.groups,
    behaviors: o.groups.some(g => g.code === 'side') ? [{ name: 'HorizontalOrientable', properties: { dropBlockFace: 'north' } }] : [],
    shapeByType: o.shapes(shown),
    textures: o.textures, attributes: Object.assign({ handbook: { groupBy: [id + '-*'] } }, o.attributes || {}),
    creativeinventory: { general: [o.plain], mechanics: [o.plain], outdoorpower: [o.plain] },
    blockmaterial: 'Metal', resistance: 1, lightAbsorption: 0, maxStackSize: 8, replaceable: 100,
    tpHandTransform: upright(o.grip, 0, o.hand || 0.6), guiTransform: gui(id, o.gui, 'block'), groundTransform: { origin: { x: 0.5, y: 0, z: 0.5 }, scale: 2.4 },
  }, o.extra(b), solidNot));
};
const PACKS = ['none', 'small', 'large'], cap = s => s[0].toUpperCase() + s.slice(1);
const sidedShapes = (id, parts) => shown => Object.fromEntries(Object.entries(SIDES).flatMap(([side, deg]) => parts.map(p =>
  [`*-${p.key}-${side}`, { base: 'outdoorpower:block/' + id, rotateY: deg, ignoreElements: shown(p.show).map(n => n + '*') }])));
const combos = (a, b, f) => a.flatMap(x => b.map(y => f(x, y)));
consumer('charger', {
  entity: 'OpeCharger', plain: 'charger-none-off-north',
  groups: [{ code: 'pack', states: PACKS }, { code: 'state', states: ['off', 'charging', 'full'] }, sideGroup],
  shapes: sidedShapes('charger', combos(PACKS, ['off', 'charging', 'full'], (p, st) => ({ key: `${p}-${st}`, show: ['Pack' + cap(p), 'Status' + cap(st)] }))),
  textures: { base: { base: 'outdoorpower:block/charger-base' } }, grip: [8, 1.5, 8], gui: { tiltX: 25, tiltY: 130, fill: 0.9 },
  extra: b => ({ collisionboxByType: byType(deg => Object.assign({}, b, { y2: 0.22, rotateY: deg })), selectionboxByType: byType(deg => Object.assign({}, b, { y2: 0.22, rotateY: deg })) }),
});
consumer('worklight', {
  entity: 'OpeWorkLight', plain: 'worklight-none-off-north',
  groups: [{ code: 'pack', states: PACKS }, { code: 'state', states: ['off', 'on'] }, sideGroup],
  shapes: sidedShapes('worklight', combos(PACKS, ['off', 'on'], (p, st) => ({ key: `${p}-${st}`, show: ['Pack' + cap(p), 'Light' + cap(st)] }))),
  textures: { base: { base: 'outdoorpower:block/worklight-base' }, paint: { base: 'outdoorpower:block/worklight-paint-red' } }, grip: [8, 13, 8], hand: 0.45,
  gui: { tiltX: 10, tiltY: 130, fill: 1 }, attributes: {},
  extra: b => ({
    lightHsvByType: { '*-on-*': [8, 1, 18] },
    collisionbox: { x1: 0.35, y1: 0, z1: 0.35, x2: 0.65, y2: 1, z2: 0.65 }, selectionbox: { x1: 0.25, y1: 0, z1: 0.25, x2: 0.75, y2: Math.min(1.6, b.y2), z2: 0.75 },
  }),
});
consumer('bulb', {
  cls: 'OpeBulb', entity: 'OpeBulb', plain: 'bulb-off',
  groups: [{ code: 'state', states: ['off', 'on'] }],
  shapes: shown => ({ '*-off': { base: 'outdoorpower:block/bulb', ignoreElements: shown(['LightOff']).map(n => n + '*') }, '*-on': { base: 'outdoorpower:block/bulb', ignoreElements: shown(['LightOn']).map(n => n + '*') } }),
  textures: { base: { base: 'outdoorpower:block/bulb-base' } }, grip: [8, 16, 8], hand: 0.8, gui: { tiltX: 10, tiltY: 30, fill: 0.9 },
  // a lit bulb hums, quietly: the game's ambient sound, which merges the bulbs near each other into one sound and follows the
  // player's ambient volume; one bulb plays at 1/3 of the (already quiet) recording, three or more close together at full
  extra: () => ({ renderPass: 'Transparent', lightHsvByType: { '*-on': [7, 3, 14] },
    soundsByType: { '*-on': { ambient: 'outdoorpower:common/buzz', ambientBlockCount: 3 } }, collisionbox: { x1: 0, y1: 0, z1: 0, x2: 0, y2: 0, z2: 0 },
    selectionbox: { x1: 0.4, y1: 0.25, z1: 0.4, x2: 0.6, y2: 1, z2: 0.6 } }),
});

// ---------------------------------------------------------------- icon sheet
const si = process.argv.indexOf('--sheet');
if (si > 0) {
  const all = [...Object.keys(TOOLS), 'mower'].filter(id => meshes[id]);
  const K = 4, S = 48 * K, cv = new E.Canvas(S * 5 + 10, S * Math.ceil(all.length / 5) + 10);
  for (let y = 0; y < cv.h; y++) for (let x = 0; x < cv.w; x++) cv.px(x, y, (Math.floor(x / S) + Math.floor(y / S)) & 1 ? [78, 66, 54] : [92, 78, 64]);
  all.forEach((id, i) => {
    const file = `itemtypes/${id === 'mower' ? 'lawnmower' : id}.json`;
    E.renderGui(cv, meshes[id], JSON.parse(fs.readFileSync(path.join(A, file), 'utf8')).guiTransform, (i % 5) * S, Math.floor(i / 5) * S, K);
  });
  cv.save(process.argv[si + 1]);
}
console.log('assets written');
