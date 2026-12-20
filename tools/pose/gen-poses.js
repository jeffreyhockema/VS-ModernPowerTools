// Two-handed poses for the tools and the mower, solved with IK (lib.js) from the models' grip anchors and the tables below.
//   node tools/pose/gen-poses.js [--write] [--render [tool,...]]
// Writes assets/outdoorpower/patches/player-poses.json (the animations "ope-<tool>-hold|cut|pull" and "ope-mower-push" with their
// first-person twins "-fp", added to the player's shape and entity type) and tools/pose/hand.json (tpHandTransform per tool, read by
// tools/gen_assets.py). --render draws what the game would show into tools/pose/out/.
// The tool is rigid in the right hand, so one hand-to-tool rotation (from the third-person cut pose, wrist relaxed) holds for every
// state; the other states solve the right arm for it, then the left arm for its own grip or the starter cord.
'use strict';
const fs = require('fs'), path = require('path');
const L = require('./lib.js');
const { E, SV, M } = L;
const A = path.join(E.ROOT, 'assets/outdoorpower'), OUT = path.join(__dirname, 'out');
const r2 = v => Math.round(v * 100) / 100, r3 = v => Math.round(v * 1000) / 1000;
const ARM_W = 500, BW = ARM_W / (ARM_W + 1);

// Body frame [right, up, forward] in blocks, origin between the feet. grip: where the right grip goes. yaw + = nose to the left,
// pitch + = nose up, roll + = top to the right. add: lean of head and torso (rotationZ + = forward / down).
const POSES = require('./poses.js');

const tf16 = p => p.map(v => v / 16);
function toolRot(P) { return M.RY(SV.gunWorldRot(P), Math.PI); }   // the tools' nose is -X, the solver's +X

function model(id) {
  const j = JSON.parse(fs.readFileSync(path.join(A, 'config/anchors', id + '.json'), 'utf8'));
  const a = j.anchors, g = { id, s: POSES[id].scale, gripR: tf16(a.gripR), gripL: tf16(a.gripL), cord: tf16(a.cord), variants: j.variants, anchors: a };
  if (POSES[id].gripLOffset) g.gripL = g.gripL.map((v, i) => v + POSES[id].gripLOffset[i] / 16);
  return g;
}
const poseOf = keys => L.keysToPose(keys, BW);

function solveState(g, P, Rrel, fp) {
  const Gw = toolRot(P), hand = L.bodyToWorld(P.grip);
  const at = p => L.add(hand, M.dir(Gw, L.scl(L.sub(p, g.gripR), g.s)));
  const mm = E.playerModelMat({ fp });
  const base = L.keysToPose({}, 1, P.add || {});
  const opt = { hand, pole: L.bodyToWorld(P.poleR || [0.7, -1, -0.3]), bw: BW, mm, offsets: fp, elbowW: fp ? 0.3 : 3, wristWeight: Rrel ? (fp ? 0.5 : 1) : 3 };
  if (Rrel) opt.rot = M.mul(L.rotOnly(Gw), L.T3(Rrel));
  const right = L.solveArm('R', base, opt);
  const frames = [];
  let x0;
  for (const f of P.frames || [{ frame: 0, left: P.left || 'gripL' }]) {
    let target = at(L.add(g[f.left], tf16(fp && f.left === 'gripL' && POSES[g.id].gripLFp || [0, 0, 0])));
    if (f.off) target = L.add(target, L.bodyToWorld(f.off));
    const left = L.solveArm('L', Object.assign({}, base, poseOf(right.keys)), { hand: target, pole: L.bodyToWorld(P.poleL || (fp ? [-0.5, -1, -0.5] : [-0.5, -1, -0.1])), bw: BW, mm, offsets: fp, elbowW: fp ? 2 : 3, wristWeight: 1, x0, only: !!x0 });
    x0 = left.x;
    frames.push({ frame: f.frame, left });
  }
  return { P, Gw, right, frames, Rrel: Rrel || M.mul(L.T3(right.anchorRot), L.rotOnly(Gw)) };
}

const ELS_R = ['UpperArmR', 'LowerArmR', 'ItemAnchor'], ELS_L = ['UpperArmL', 'LowerArmL'];
function round(keys, names) { return Object.fromEntries(names.filter(n => keys[n]).map(n => [n, Object.fromEntries(Object.entries(keys[n]).map(([k, v]) => [k, r2(v)]))])); }
function anim(code, r, quantity) {
  const key = r.frames.map((f, i) => {
    const els = Object.assign({}, r.right && i === 0 ? round(r.right.keys, ELS_R) : {}, round(f.left.keys, ELS_L));
    if (i === 0) for (const [n, k] of Object.entries(r.P.add || {})) els[n] = Object.assign({ rotationX: 0, rotationY: 0, rotationZ: 0 }, k);
    return { frame: f.frame, elements: els };
  });
  return { name: code, code, quantityframes: quantity || 30, onActivityStopped: 'EaseOut', onAnimationEnd: 'Repeat', keyframes: key };
}
function meta(code, anchor, ease) {
  const els = ['UpperArmR', 'LowerArmR', ...(anchor ? ['ItemAnchor'] : []), ...ELS_L];
  return { code, animation: code, blendMode: 'Add', easeInSpeed: ease || 9, easeOutSpeed: 9, elementWeight: Object.fromEntries(els.map(e => [e, ARM_W])), elementBlendMode: Object.fromEntries(els.map(e => [e, 'AddAverage'])) };
}

/** tpHandTransform: the right grip pinned to the RightHand point, rotation = the tool's hand-to-tool rotation. */
function handTransform(g, sol) {
  const pose = Object.assign(L.keysToPose({}, 1, sol.P.add || {}), poseOf(sol.right.keys));
  const MA = L.chainMats(pose, 'ItemAnchor').ItemAnchor, ap = L.apOf('ItemAnchor');
  const apP = [+ap.posX / 16, +ap.posY / 16, +ap.posZ / 16], apR = [+ap.rotationX, +ap.rotationY, +ap.rotationZ];
  const rot = SV.eulerXYZ(sol.Rrel).map((v, i) => r2((((v - apR[i] + 180) % 360) + 360) % 360 - 180));
  const o = g.gripR, q = M.pt(SV.inv(MA), M.pt(MA, apP)), t = [0, 1, 2].map(i => r3((q[i] - o[i]) / g.s - apP[i]));
  return { translation: { x: t[0], y: t[1], z: t[2] }, rotation: { x: rot[0], y: rot[1], z: rot[2] }, origin: { x: r3(o[0]), y: r3(o[1]), z: r3(o[2]) }, scale: g.s };
}

function solveAll() {
  const tools = {};
  for (const id of Object.keys(POSES)) {
    if (id === 'mower' || !fs.existsSync(path.join(A, 'config/anchors', id + '.json'))) continue;
    const g = model(id), T = POSES[id], st = {};
    st.cut = solveState(g, T.cut, null, false);
    const Rrel = st.cut.Rrel;
    for (const s of ['hold', 'pull']) st[s] = solveState(g, T[s], Rrel, false);
    for (const s of ['cut', 'hold', 'pull']) st[s + '-fp'] = solveState(g, T[s + 'Fp'], Rrel, true);
    for (const [s, r] of Object.entries(st))
      console.log(`${id.padEnd(12)} ${s.padEnd(8)} R ${(r.right.handErr * 100).toFixed(1)} cm ${r.right.rotErr.toFixed(0)} deg wrist ${JSON.stringify(r.right.x.slice(6, 9).map(Math.round))} | L ${r.frames.map(f => (f.left.handErr * 100).toFixed(1)).join(' ')} cm`);
    tools[id] = { g, st, hand: handTransform(g, st.cut) };
  }
  // the mower: both hands on the bar, nothing in them
  const P = POSES.mower, mow = {};
  for (const fp of [false, true]) {
    const Q = fp ? P.pushFp : P.push, mm = E.playerModelMat({ fp }), base = L.keysToPose({}, 1, Q.add || {});
    const arm = side => L.solveArm(side, base, { hand: L.bodyToWorld([side === 'R' ? Q.x : -Q.x, Q.y, Q.z]), pole: L.bodyToWorld([side === 'R' ? 0.7 : -0.7, -1, -0.2]), bw: BW, mm, offsets: fp, elbowW: fp ? 0.3 : 3 });
    const right = arm('R'), left = arm('L');
    delete right.keys.ItemAnchor;
    console.log(`mower push${fp ? '-fp' : ''}  R ${(right.handErr * 100).toFixed(1)} cm | L ${(left.handErr * 100).toFixed(1)} cm`);
    mow[fp ? 'push-fp' : 'push'] = { P: Q, right, frames: [{ frame: 0, left }] };
  }
  return { tools, mow };
}

function patch(sol) {
  const shape = [], ent = [];
  const put = (code, r, anchor, quantity, ease) => {
    shape.push({ op: 'add', path: '/animations/-', value: anim(code, r, quantity), file: 'game:shapes/entity/humanoid/seraph-faceless.json', side: 'Universal' });
    ent.push({ op: 'add', path: '/client/animations/-', value: meta(code, anchor, ease), file: 'game:entities/humanoid/player.json', side: 'Server' });
  };
  for (const [id, t] of Object.entries(sol.tools))
    for (const [s, r] of Object.entries(t.st)) put('ope-' + id + '-' + s, r, true, r.P.frames ? 26 : 30, s.startsWith('pull') ? 14 : 9);
  for (const [s, r] of Object.entries(sol.mow)) put('ope-mower-' + s, r, false, 30);
  return shape.concat(ent);
}

const sol = solveAll();
if (process.argv.includes('--write')) {
  fs.mkdirSync(path.join(A, 'patches'), { recursive: true });
  fs.writeFileSync(path.join(A, 'patches/player-poses.json'), JSON.stringify(patch(sol), null, 1) + '\n');
  fs.writeFileSync(path.join(__dirname, 'hand.json'), JSON.stringify(Object.fromEntries(Object.entries(sol.tools).map(([k, t]) => [k, t.hand])), null, 1) + '\n');
  console.log('written');
}
const ri = process.argv.indexOf('--render');
if (ri > 0) require('./render.js')(sol, OUT, (process.argv[ri + 1] || Object.keys(sol.tools).join(',')).split(','));
