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
  const a = j.anchors, g = { id, s: POSES[id].scale, gripR: tf16(a.gripR), gripL: tf16(a.gripL), cord: a.cord && tf16(a.cord), cordEnd: a.cordEnd && tf16(a.cordEnd), variants: j.variants, anchors: a };
  if (POSES[id].gripLOffset) g.gripL = g.gripL.map((v, i) => v + POSES[id].gripLOffset[i] / 16);
  return g;
}
const poseOf = keys => L.keysToPose(keys, BW);

/** One state: both arms solved for every keyframe. A frame may move the tool (d: grip offset, yaw, pitch, roll, torso lean added to the state's). */
function solveState(g, P, Rrel, fp) {
  const mm = E.playerModelMat({ fp }), still = [{ frame: 0 }], frames = [];
  let xR, xL, first;
  for (const f of P.frames || still) {
    const d = f.d || {}, Q = Object.assign({}, P, { grip: L.add(P.grip, d.grip || [0, 0, 0]), yaw: P.yaw + (d.yaw || 0), pitch: P.pitch + (d.pitch || 0), roll: P.roll + (d.roll || 0) });
    const add = d.add ? Object.assign({}, P.add, d.add) : P.add || {};
    const Gw = toolRot(Q), hand = L.bodyToWorld(Q.grip), base = L.keysToPose({}, 1, add);
    const at = p => L.add(hand, M.dir(Gw, L.scl(L.sub(p, g.gripR), g.s)));
    const opt = { hand, pole: L.bodyToWorld(P.poleR || (fp ? [0.5, -1, -0.6] : [0.35, -1, -0.5])), bw: BW, mm, offsets: fp, elbowW: fp ? 0.6 : 3, wristWeight: Rrel ? (fp ? 0.2 : 0.4) : 3, x0: xR, only: !!xR };
    if (Rrel) opt.rot = M.mul(L.rotOnly(Gw), L.T3(Rrel));
    const right = L.solveArm('R', base, opt);
    const to = f.left || P.left || 'gripL', point = Array.isArray(to) ? g[to[0]].map((v, i) => v + (g[to[1]][i] - v) * to[2]) : g[to];
    let target = at(L.add(point, tf16(fp && to === 'gripL' && POSES[g.id].gripLFp || [0, 0, 0])));
    const left = L.solveArm('L', Object.assign({}, base, poseOf(right.keys)), { hand: target, pole: L.bodyToWorld(P.poleL || (fp ? [-1, -0.8, -0.3] : [-0.5, -1, -0.1])), bw: BW, mm, offsets: fp, elbowW: fp ? 1 : 3, offW: 4, wristWeight: 1, x0: xL, only: !!xL });
    xR = right.x; xL = left.x;
    first = first || { right, Gw };
    frames.push({ frame: f.frame, right, left, add });
  }
  return { P, Gw: first.Gw, right: first.right, frames, Rrel: Rrel || M.mul(L.T3(first.right.anchorRot), L.rotOnly(first.Gw)) };
}

const ELS_R = ['UpperArmR', 'LowerArmR', 'ItemAnchor'], ELS_L = ['UpperArmL', 'LowerArmL'];
function round(keys, names) { return Object.fromEntries(names.filter(n => keys[n]).map(n => [n, Object.fromEntries(Object.entries(keys[n]).map(([k, v]) => [k, r2(v)]))])); }
function anim(code, r, quantity) {
  const key = r.frames.map((f, i) => {
    const R = f.right || (i === 0 && r.right), els = Object.assign({}, R ? round(R.keys, ELS_R) : {}, round(f.left.keys, ELS_L));
    for (const [n, k] of Object.entries(f.add || (i === 0 && r.P.add) || {})) els[n] = Object.assign({ rotationX: 0, rotationY: 0, rotationZ: 0 }, k);
    return { frame: f.frame, elements: els };
  });
  return { name: code, code, quantityframes: quantity || 30, onActivityStopped: 'EaseOut', onAnimationEnd: 'Repeat', keyframes: key };
}
function meta(code, more, ease) {
  const els = ['UpperArmR', 'LowerArmR', ...more, ...ELS_L];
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
    // the wrist is relaxed in the plain throttle pose, that fixes how the tool sits in the hand
    const Rrel = solveState(g, Object.assign({}, T.rev, { frames: undefined }), null, false).Rrel;
    for (const s of Object.keys(T)) if (T[s] && T[s].grip && !s.endsWith('Fp')) {
      st[s] = solveState(g, T[s], Rrel, false);
      st[s + '-fp'] = solveState(g, T[s + 'Fp'], Rrel, true);
    }
    for (const [s, r] of Object.entries(st))
      console.log(`${id.padEnd(12)} ${s.padEnd(8)} R ${Math.max(...r.frames.map(f => f.right.handErr * 100)).toFixed(1)} cm ${r.right.rotErr.toFixed(0)} deg wrist ${JSON.stringify(r.right.x.slice(6, 9).map(Math.round))} | L ${Math.max(...r.frames.map(f => f.left.handErr * 100)).toFixed(1)} cm`);
    tools[id] = { g, st, hand: handTransform(g, st.rev) };
  }
  return { tools, mow: solveMower() };
}

/** The mower stands by itself: the hands go to its grips, where the first-person field of view shows them. */
function solveMower() {
  const P = POSES.mower, a = JSON.parse(fs.readFileSync(path.join(A, 'config/anchors/mower.json'), 'utf8')).anchors, mow = {};
  const eye = E.seraph().eyeHeight, look = P.lookFp * L.D2R, wide = Math.tan(37.5 * L.D2R) / Math.tan(35 * L.D2R);
  const spot = (p, fp) => {   // [right, up, forward]
    const b = [(8 - p[2]) * P.scale, p[1] * P.scale, (fp ? P.aheadFp : P.ahead) - (p[0] - 8) * P.scale];
    if (!fp) return b;
    const y = b[1] - eye, c = Math.cos(look), s = Math.sin(look), up = (y * c + b[2] * s) * wide, ahead = b[2] * c - y * s;
    return [b[0] * wide, eye + up * c - ahead * s, up * s + ahead * c];
  };
  for (const state of ['push', 'pull']) for (const fp of [false, true]) {
    const Q = P[state + (fp ? 'Fp' : '')], mm = E.playerModelMat({ fp }), frames = [];
    let xR, xL;
    for (const f of Q.frames || [{ frame: 0 }]) {
      const add = (f.d && f.d.add) || Q.add || {}, base = L.keysToPose({}, 1, add), t = f.left && f.left[2];
      const at = f.left ? a.cord.map((v, i) => v + (a.cordEnd[i] - v) * t) : a.gripR;
      const arm = (side, p, x0) => L.solveArm(side, base, { hand: L.bodyToWorld(spot(p, fp)), pole: L.bodyToWorld([side === 'R' ? 0.7 : -0.7, -1, -0.2]), bw: BW, mm, offsets: fp, off0: P.shoulderFp, elbowW: fp ? 0.6 : 3, x0, only: !!x0 });
      const right = arm('R', at, xR), left = arm('L', a.gripL, xL);
      xR = right.x; xL = left.x;
      delete right.keys.ItemAnchor;
      frames.push({ frame: f.frame, right, left, add: fp ? STILL : add });
    }
    const worst = k => (Math.max(...frames.map(f => f[k].handErr)) * 100).toFixed(1);
    console.log(`mower ${state}${fp ? '-fp' : ''}  R ${worst('right')} cm | L ${worst('left')} cm`);
    mow[state + (fp ? '-fp' : '')] = { P: Q, right: frames[0].right, frames };
  }
  return mow;
}

/** The mower does not move with the body, so in the operator's own view the torso stays put under the arms, whatever the steps do to it. */
const STILL = { LowerTorso: { offsetX: 0, offsetY: 0, offsetZ: 0 }, UpperTorso: { offsetX: 0, offsetY: 0, offsetZ: 0 } };
function patch(sol) {
  const shape = [], ent = [];
  const put = (code, r, more, quantity, ease) => {
    shape.push({ op: 'add', path: '/animations/-', value: anim(code, r, quantity), file: 'game:shapes/entity/humanoid/seraph-faceless.json', side: 'Universal' });
    ent.push({ op: 'add', path: '/client/animations/-', value: meta(code, more, ease), file: 'game:entities/humanoid/player.json', side: 'Server' });
  };
  for (const [id, t] of Object.entries(sol.tools))
    for (const [s, r] of Object.entries(t.st)) put('ope-' + id + '-' + s, r, ['ItemAnchor'], r.P.len || 30, s.startsWith('pull') ? 14 : 9);
  for (const [s, r] of Object.entries(sol.mow)) put('ope-mower-' + s, r, s.endsWith('-fp') ? Object.keys(STILL) : [], r.P.len || 30, s.startsWith('pull') ? 14 : 9);
  return shape.concat(ent);
}

module.exports = { POSES, model, solveState, solveMower, handTransform };
if (require.main !== module) return;
const sol = solveAll();
if (process.argv.includes('--write')) {
  fs.mkdirSync(path.join(A, 'patches'), { recursive: true });
  fs.writeFileSync(path.join(A, 'patches/player-poses.json'), JSON.stringify(patch(sol), null, 1) + '\n');
  fs.writeFileSync(path.join(__dirname, 'hand.json'), JSON.stringify(Object.fromEntries(Object.entries(sol.tools).map(([k, t]) => [k, t.hand])), null, 1) + '\n');
  console.log('written');
}
const ri = process.argv.indexOf('--render');
if (ri > 0) require('./render.js')(sol, OUT, (process.argv[ri + 1] || Object.keys(sol.tools).join(',')).split(','));
