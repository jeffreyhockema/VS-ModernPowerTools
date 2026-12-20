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
const PART = p => 'outdoorpower:' + p;
const TOOLS = {
  chainsaw: {
    tool: 'Axe', durability: 900, rack: 0.34, gui: { tiltX: 14, tiltY: 152, tiltZ: -30, fill: 0.93 },
    ope: { Kind: 'Chainsaw', Model: 'chainsaw', TankLitres: 0.5, BurnIdle: 0.02, BurnFull: 0.1, Part: PART('sawchain'), Reach: 4.3, CutSeconds: 0.45 },
    modes: ['fell', 'log', 'firewood'], weight: 1200,
  },
  polesaw: {
    tool: 'Axe', durability: 600, rack: 0.25, gui: { tiltX: 8, tiltY: 180, tiltZ: -45, fill: 0.94 },
    ope: { Kind: 'PoleSaw', Model: 'polesaw', TankLitres: 0.4, BurnIdle: 0.02, BurnFull: 0.09, Part: PART('sawchain'), Reach: 7.5, CutSeconds: 0.7 },
    modes: ['prune', 'fell'], weight: 1300,
  },
  trimmer: {
    tool: 'Scythe', durability: 500, rack: 0.27, gui: { tiltX: 10, tiltY: 168, tiltZ: 42, fill: 0.94 },
    ope: { Kind: 'Trimmer', Model: 'trimmer', TankLitres: 0.4, BurnIdle: 0.02, BurnFull: 0.08, Part: PART('trimmerline'), Reach: 3.6, CutSeconds: 0.09, CutRadius: 1.35, DropShare: 0.6 },
    modes: ['trim', 'clear'], weight: 900,
  },
  brushcutter: {
    tool: 'Scythe', durability: 1200, rack: 0.27, gui: { tiltX: 12, tiltY: 160, tiltZ: 42, fill: 0.92 },
    ope: { Kind: 'BrushCutter', Model: 'brushcutter', TankLitres: 0.6, BurnIdle: 0.025, BurnFull: 0.11, Part: PART('cutterblade'), Reach: 4, CutSeconds: 0.07, CutRadius: 1.75, DropShare: 1 },
    modes: ['trim', 'clear'], weight: 1500,
  },
};
const MOWER = {
  durability: 900, gui: { tiltX: 22, tiltY: 40, tiltZ: 0, fill: 0.95 },
  ope: { Kind: 'Mower', Model: 'mower', TankLitres: 1, BurnIdle: 0.03, BurnFull: 0.1, Part: PART('mowerblade'), CutRadius: 0.95, DropShare: 1, FourStroke: true },
};
const PARTS = {
  sawchain: { gui: { tiltX: 62, tiltY: 0, tiltZ: 0, fill: 0.92 }, stack: 8 },
  trimmerline: { gui: { tiltX: 38, tiltY: 30, tiltZ: 0, fill: 0.92 }, stack: 8 },
  cutterblade: { gui: { tiltX: 58, tiltY: 20, tiltZ: 0, fill: 0.96 }, stack: 8 },
  mowerblade: { gui: { tiltX: 50, tiltY: 35, tiltZ: 0, fill: 0.95 }, stack: 8 },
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
function gui(id, { tiltX = 0, tiltY = 0, tiltZ = 0, fill = 1, dx = 0, dy = 0 }, sub) {
  const tris = mesh(id, sub), c = centre(id, sub), M = E.M;
  let m = M.RX(M.ident(), tiltX * E.D2R); m = M.RY(m, tiltY * E.D2R); m = M.RZ(m, tiltZ * E.D2R);
  const lo = [1e9, 1e9], hi = [-1e9, -1e9];
  for (const t of tris) for (const p of t.p) { const q = M.pt(m, [p[0] - c[0], p[1] - c[1], p[2] - c[2]]); for (const i of [0, 1]) { lo[i] = Math.min(lo[i], q[i]); hi[i] = Math.max(hi[i], q[i]); } }
  const s = r3(48 * fill / 25.6 / Math.max(hi[0] - lo[0], hi[1] - lo[1])), mid = [0, 1].map(i => (lo[i] + hi[i]) / 2 * s * 25.6);
  return { translation: { x: r3(3 - mid[0] + dx), y: r3(1 + mid[1] + dy), z: 0 }, rotation: { x: sub === 'block' ? tiltX - 180 : tiltX, y: tiltY, z: tiltZ }, origin: { x: r3(c[0]), y: r3(c[1]), z: r3(c[2]) }, scaleXyz: { x: s, y: -s, z: s } };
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
    code: id, class: 'OpePowerTool', variantgroups: colorGroup,
    shape: { base: 'outdoorpower:item/' + id, ignoreElements: ignore(id) }, textures: paintTex(id),
    tool: t.tool, durability: t.durability, maxstacksize: 1, materialDensity: 2400,
    attributes: {
      ope: t.ope, modes: t.modes, heldItemPitchFollow: 0.75, rotateWhenFalling: false,
      handbook: { groupBy: [id + '-*'], extraSections: [{ title: 'outdoorpower:handbook-fuel-title', text: 'outdoorpower:handbook-fuel-text' }] },
      groundStorageTransform: onGround(id, 0.6),
      toolrackTransform: racked(id, t.rack),
    },
    behaviors: [{ name: 'GroundStorable', properties: { layout: 'SingleCenter', ctrlKey: true, selectionBox: { x1: 0, y1: 0, z1: 0.2, x2: 1, y2: 0.3, z2: 0.8 }, collisionBox: { x1: 0, y1: 0, z1: 0, x2: 0, y2: 0, z2: 0 } } }],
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
    attributes: { ope: MOWER.ope, rotateWhenFalling: false, handbook: { groupBy: ['lawnmower-*'], extraSections: [{ title: 'outdoorpower:handbook-fuel-title', text: 'outdoorpower:handbook-fuel-text' }] } },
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

for (const [id, p] of Object.entries(PARTS)) {
  if (!has(id)) { console.log('skipped ' + id); continue; }
  const c = centre(id);
  write(`itemtypes/${id}.json`, {
    code: id, shape: { base: 'outdoorpower:item/' + id }, textures: { base: { base: `outdoorpower:item/${id}-base` } },
    maxstacksize: p.stack, materialDensity: 4000, creativeinventory: { general: ['*'], items: ['*'], outdoorpower: ['*'] },
    attributes: { displaycaseable: true, shelvable: true, onDisplayTransform: Object.assign(onGround(id, 0.5), {}), onshelfTransform: onGround(id, 0.5), handbook: { groupBy: [] } },
    behaviors: [{ name: 'GroundStorable', properties: { layout: 'Quadrants', ctrlKey: true, selectionBox: { x1: 0, y1: 0, z1: 0, x2: 1, y2: 0.1, z2: 1 }, collisionBox: { x1: 0, y1: 0, z1: 0, x2: 0, y2: 0, z2: 0 } } }],
    guiTransform: gui(id, p.gui), groundTransform: dropped(id, 3),
    tpHandTransform: { translation: { x: -0.85, y: -0.65, z: -0.55 }, rotation: { x: 20, y: 60, z: -70 }, origin: { x: r3(c[0]), y: r3(c[1]), z: r3(c[2]) }, scale: 0.55 },
  });
}

// ---------------------------------------------------------------- fuel
write('itemtypes/fuelmixportion.json', {
  code: 'fuelmixportion', class: 'ItemLiquidPortion', matterState: 'liquid',
  attributes: {
    opeFuel: true, handbook: { ignoreCreativeInvStacks: true },
    waterTightContainerProps: {
      containable: true, itemsPerLitre: 100, allowSpill: true, isOpaque: false,
      texture: { base: 'game:block/liquid/dye/yellow', alpha: 130 },
      whenSpilled: { action: 'DropContents', stack: { type: 'item', code: 'fuelmixportion' } },
    },
  },
  shape: { base: 'game:item/liquid' }, textures: { all: { base: 'game:block/liquid/dye/yellow', alpha: 130 } }, texture: { base: 'game:block/liquid/dye/yellow', alpha: 130 },
  combustibleProps: { burnTemperature: 900, burnDuration: 1 },
  creativeinventoryStacks: [{ tabs: ['general', 'liquids', 'outdoorpower'], stacks: [{ type: 'block', code: 'jerrycan', attributes: { ucontents: [{ type: 'item', code: 'outdoorpower:fuelmixportion', makefull: true }] } }] }],
  maxstacksize: 5000, materialDensity: 800,
  guiTransform: { translation: { x: 0, y: 1, z: 0 }, rotation: { x: 123, y: -33, z: -13 }, origin: { x: 0.5, y: 0, z: 0.5 }, scale: 1.4 },
  tpHandTransform: { translation: { x: -1.5, y: -1, z: -1.4 } },
});

if (fs.existsSync(path.join(A, 'shapes/block/jerrycan.json'))) {
  const b = E.bounds(mesh('jerrycan', 'block')), box = { x1: r3(b.lo[0]), y1: 0, z1: r3(b.lo[2]), x2: r3(b.hi[0]), y2: r3(b.hi[1]), z2: r3(b.hi[2]) };
  write('blocktypes/jerrycan.json', {
    code: 'jerrycan', class: 'OpeJerrycan', entityClass: 'Bucket',
    behaviors: [{ name: 'Lockable' }, { name: 'UnstableFalling' }, { name: 'RightClickPickup' }],
    attributes: {
      reinforcable: true, handbook: { extraSections: [{ title: 'outdoorpower:handbook-fuel-title', text: 'outdoorpower:handbook-fuel-text' }] },
      liquidContainerProps: {
        capacityLitres: 10, transferSizeLitres: 1, liquidMaxYTranslate: 0,
        emptyShapeLoc: 'outdoorpower:shapes/block/jerrycan', opaqueContentShapeLoc: 'outdoorpower:shapes/block/jerrycan-contents', liquidContentShapeLoc: 'outdoorpower:shapes/block/jerrycan-contents',
      },
    },
    shape: { base: 'outdoorpower:block/jerrycan' }, textures: { base: { base: 'outdoorpower:block/jerrycan-base' } },
    creativeinventory: { general: ['*'], decorative: ['*'], outdoorpower: ['*'] },
    sidesolid: { all: false }, sideopaque: { all: false }, blockmaterial: 'Metal', replaceable: 500, resistance: 1.5, maxStackSize: 1, liquidSelectable: 1, lightAbsorption: 0,
    sounds: { place: 'game:block/plate', hit: 'game:block/plate', break: 'game:block/plate', walk: 'game:walk/stone' },
    collisionbox: box, selectionbox: box, materialDensity: 1200,
    heldRightReadyAnimation: 'helditemreadybucket',
    guiTransform: gui('jerrycan', { tiltX: 20, tiltY: 32, tiltZ: 0, fill: 0.92 }, 'block'),
    tpHandTransform: { translation: { x: -0.95, y: -1.05, z: -0.8 }, rotation: { x: 0, y: 0, z: 0 }, scale: 0.5 },
    groundTransform: { origin: { x: 0.5, y: 0, z: 0.5 }, scale: 2 },
  });
  // what is in the can never shows: a speck inside it
  write('shapes/block/jerrycan-contents.json', { textureWidth: 16, textureHeight: 16, textures: {}, elements: [{ name: 'speck', from: [7.9, 4, 7.9], to: [8.1, 4.2, 8.1], faces: { up: { texture: '#content', uv: [0, 0, 1, 1] } } }] });
}

// ---------------------------------------------------------------- recipes
const G = (code, quantity) => Object.assign({ type: 'item', code: 'game:' + code }, quantity ? { quantity } : {});
const O = (code) => ({ type: 'item', code: 'outdoorpower:' + code });
/** One recipe per leather: dyed leather picks the paint, plain leather makes the red one. */
function painted(file, pattern, ingredients, out) {
  const [w, h] = [pattern.split(',')[0].length, pattern.split(',').length];
  const rec = (L, code) => ({ ingredientPattern: pattern, ingredients: Object.assign({ L }, ingredients), width: w, height: h, output: { type: 'item', code: 'outdoorpower:' + out + '-' + code } });
  write(`recipes/grid/${file}.json`, [
    rec({ type: 'item', code: 'game:leather-normal-*', name: 'color', allowedVariants: COLORS }, '{color}'),
    rec({ type: 'item', code: 'game:leather-normal-plain' }, 'red'),
  ]);
}
painted('chainsaw', '_LS,CGS,_SS', { S: G('metalplate-steel'), G: G('gear-temporal'), C: O('sawchain') }, 'chainsaw');
painted('polesaw', 'C_L,RRG,__S', { S: G('metalplate-steel'), G: G('gear-temporal'), C: O('sawchain'), R: G('rod-steel') }, 'polesaw');
painted('trimmer', '__L,RRG,T_P', { P: G('metalplate-iron'), G: G('gear-temporal'), T: O('trimmerline'), R: G('rod-iron') }, 'trimmer');
painted('brushcutter', '_RL,RRG,B_S', { S: G('metalplate-steel'), G: G('gear-temporal'), B: O('cutterblade'), R: G('rod-steel') }, 'brushcutter');
painted('lawnmower', '_LR,PGR,PBP', { P: G('metalplate-iron'), G: G('gear-temporal'), B: O('mowerblade'), R: G('rod-iron') }, 'lawnmower');

const tool = (tag, cost) => ({ type: 'item', tags: ['tool-' + tag], isTool: true, toolDurabilityCost: cost });
write('recipes/grid/parts.json', [
  { ingredientPattern: 'CBH', ingredients: { C: G('metalchain-steel'), B: G('metalbit-steel', 2), H: tool('hammer', 4) }, width: 3, height: 1, output: Object.assign(O('sawchain'), { quantity: 2 }) },
  { ingredientPattern: 'TW', ingredients: { T: G('flaxtwine', 6), W: G('beeswax') }, width: 2, height: 1, output: Object.assign(O('trimmerline'), { quantity: 2 }) },
  { ingredientPattern: 'PCH', ingredients: { P: G('metalplate-steel'), C: tool('chisel', 12), H: tool('hammer', 12) }, width: 3, height: 1, output: Object.assign(O('cutterblade'), { quantity: 2 }) },
  { ingredientPattern: 'PCH', ingredients: { P: G('metalplate-iron'), C: tool('chisel', 12), H: tool('hammer', 12) }, width: 3, height: 1, output: Object.assign(O('mowerblade'), { quantity: 2 }) },
]);
write('recipes/grid/jerrycan.json', { ingredientPattern: '_N_,P_P,_P_', ingredients: { P: G('metalplate-iron'), N: G('metalnailsandstrips-iron', 2) }, width: 3, height: 3, output: { type: 'block', code: 'outdoorpower:jerrycan' } });

// fuel: four parts spirit, one part seed oil, mixed in the can (BlockJerrycan adds it to what the can holds already)
// (a recipe cannot ask for "any spirit", so there is one per spirit, oil and container)
const fruit = E.readJsonLoose(path.join(E.VS, 'assets/survival/worldproperties/block/fruit.json')).variants.map(v => v.code).filter(c => !['pinkapple', 'redapple', 'yellowapple', 'olive'].includes(c));
const spirits = ['alcoholportion', ...['apple', 'mead', 'spelt', 'rice', 'rye', 'amaranth', 'cassava', ...fruit].map(f => 'spiritportion-' + f)];
const liquid = (container, code, litres) => ({ type: 'block', code: 'game:' + container, recipeAttributes: { requiresContent: { type: 'item', code: 'game:' + code }, requiresLitres: litres } });
const mixes = [];
for (const spirit of spirits) for (const oil of ['flax', 'olive']) for (const from of ['woodbucket', 'jug-*-fired']) for (const oilFrom of ['woodbucket', 'jug-*-fired', 'bowl-*-fired'])
  mixes.push({
    ingredientPattern: 'SOJ', shapeless: true, width: 3, height: 1, recipeGroup: 1, showInCreatedBy: from === 'woodbucket' && oilFrom === 'bowl-*-fired',
    ingredients: { S: liquid(from, spirit, 2), O: liquid(oilFrom, 'oilportion-' + oil, 0.5), J: { type: 'block', code: 'outdoorpower:jerrycan' } },
    output: { type: 'block', code: 'outdoorpower:jerrycan', attributes: { ucontents: [{ type: 'item', code: 'outdoorpower:fuelmixportion', quantity: 250 }] } },
  });
write('recipes/grid/fuel.json', mixes);

// ---------------------------------------------------------------- icon sheet
const si = process.argv.indexOf('--sheet');
if (si > 0) {
  const all = [...Object.keys(TOOLS), 'mower', ...Object.keys(PARTS), 'jerrycan'].filter(id => meshes[id]);
  const K = 4, S = 48 * K, cv = new E.Canvas(S * 5 + 10, S * 2 + 10);
  for (let y = 0; y < cv.h; y++) for (let x = 0; x < cv.w; x++) cv.px(x, y, (Math.floor(x / S) + Math.floor(y / S)) & 1 ? [78, 66, 54] : [92, 78, 64]);
  all.forEach((id, i) => {
    const file = id === 'jerrycan' ? 'blocktypes/jerrycan.json' : `itemtypes/${id === 'mower' ? 'lawnmower' : id}.json`;
    E.renderGui(cv, meshes[id], JSON.parse(fs.readFileSync(path.join(A, file), 'utf8')).guiTransform, (i % 5) * S, Math.floor(i / 5) * S, K);
  });
  cv.save(process.argv[si + 1]);
}
console.log('assets written');
