// From the Modern Arsenal mod's pose tools (same author). Two-handed poses: forward kinematics on the seraph skeleton (same math as toovsemu.js, which mirrors
// ClientAnimator.calculateMatrices / ShapeElement.GetLocalTransformMatrix v0) plus a small damped least-squares IK solver.
//
// Frames used here
//   model : the seraph shape's model space (blocks). Forward = -X, up = +Y, right = -Z, feet centre at (0.5, 0, 0.5).
//   world : the third-person player model matrix at yaw 0 (EntityPlayerShapeRenderer, vsemu.playerModelMat fp=false):
//           world = (-right, up, forward). Gun world rotations come from solve-transforms.gunWorldRot (muzzle -> +Z).
//   body  : [right, up, forward] in blocks, origin between the feet. All pose tables are written in this frame.
'use strict';
const E = require('./vsemu.js');
const SV = require('./solve-transforms.js');
const M = E.M, D2R = E.D2R;

const S = E.seraph();
const MM_TP = E.playerModelMat({ fp: false });
const bodyToWorld = (b) => [-b[0], b[1], b[2]];
const worldToBody = (w) => [-w[0], w[1], w[2]];

// ------------------------------------------------------------------ element tree
const ELEM = {}; const PARENT = {};
(function walk(list, parent) { for (const e of list) { ELEM[e.name] = e; PARENT[e.name] = parent; if (e.children) walk(e.children, e.name); } })(S.shape.elements, null);
function chainOf(name) { const c = []; for (let n = name; n; n = PARENT[n]) c.unshift(n); return c; }

/** World matrix (TP model matrix at yaw 0 included) of every element on the chain to `name`, for a pose map {elem: {rx..tz}}. */
function chainMats(pose, name, mm = MM_TP) {
  let m = mm; const out = {};
  for (const n of chainOf(name)) { m = M.mul(m, E_local(ELEM[n], pose[n])); out[n] = m; }
  return out;
}
// elemLocal of vsemu (animVersion 0), offsets in blocks
function E_local(e, p) {
  p = p || {};
  const ro = (e.rotationOrigin || [0, 0, 0]).map(v => v / 16);
  let m = M.T(M.ident(), ro[0], ro[1], ro[2]);
  m = M.RXYZ(m, ((e.rotationX || 0) + (p.rx || 0)) * D2R, ((e.rotationY || 0) + (p.ry || 0)) * D2R, ((e.rotationZ || 0) + (p.rz || 0)) * D2R);
  m = M.T(m, e.from[0] / 16 + (p.tx || 0) - ro[0], e.from[1] / 16 + (p.ty || 0) - ro[1], e.from[2] / 16 + (p.tz || 0) - ro[2]);
  return m;
}
/** World position of an element's rotation origin (the joint). */
function jointPos(mats, n) { const e = ELEM[n]; const ro = (e.rotationOrigin || [0, 0, 0]); return M.pt(mats[n], [(ro[0] - e.from[0]) / 16, (ro[1] - e.from[1]) / 16, (ro[2] - e.from[2]) / 16]).slice(0, 3); }
function apOf(anchor) { const e = ELEM[anchor]; return e.attachmentpoints.find(a => a.code === (anchor === 'ItemAnchor' ? 'RightHand' : 'LeftHand')); }
function apPos(mats, anchor) { const a = apOf(anchor); return M.pt(mats[anchor], [+a.posX / 16, +a.posY / 16, +a.posZ / 16]).slice(0, 3); }
const rotOnly = m => { const r = m.slice(); r[12] = r[13] = r[14] = 0; return r; };
const sub = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]];
const add = (a, b) => [a[0] + b[0], a[1] + b[1], a[2] + b[2]];
const scl = (a, s) => [a[0] * s, a[1] * s, a[2] * s];
const dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
const len = a => Math.hypot(a[0], a[1], a[2]);
const nrm = a => scl(a, 1 / (len(a) || 1));
const cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
const T3 = m => [m[0], m[4], m[8], 0, m[1], m[5], m[9], 0, m[2], m[6], m[10], 0, 0, 0, 0, 1]; // transpose of the 3x3 part
/** Rotation vector (axis * angle, radians) of a rotation matrix. */
function rotVec(R) {
  const tr = R[0] + R[5] + R[10]; const c = Math.max(-1, Math.min(1, (tr - 1) / 2)); const ang = Math.acos(c);
  if (ang < 1e-6) return [0, 0, 0];
  const v = [R[6] - R[9], R[8] - R[2], R[1] - R[4]]; // column-major: R(r,c) = m[c*4+r]; (R32-R23, R13-R31, R21-R12)
  const s = len(v); if (s < 1e-9) { return [ang, 0, 0]; }
  return scl(v, ang / s);
}

// ------------------------------------------------------------------ rest geometry
const REST = chainMats({}, 'ItemAnchor');
const RESTL = chainMats({}, 'ItemAnchorL');
const ARM = {
  R: { up: 'UpperArmR', lo: 'LowerArmR', an: 'ItemAnchor', side: 1 },
  L: { up: 'UpperArmL', lo: 'LowerArmL', an: 'ItemAnchorL', side: -1 },
};
for (const k of ['R', 'L']) {
  const a = ARM[k], m = k === 'R' ? REST : RESTL;
  a.L1 = len(sub(jointPos(m, a.lo), jointPos(m, a.up)));
  a.L2 = len(sub(apPos(m, a.an), jointPos(m, a.lo)));
}

// ------------------------------------------------------------------ damped least squares
function solveLM(x0, residual, { iters = 120, lambda = 1e-2, h = 1e-3 } = {}) {
  let x = x0.slice(); let r = residual(x); let cost = dot2(r);
  for (let it = 0; it < iters; it++) {
    const J = x.map((_, j) => { const xp = x.slice(); xp[j] += h; const rp = residual(xp); return rp.map((v, i) => (v - r[i]) / h); });
    // normal equations (JtJ + lambda diag) dx = -Jt r
    const n = x.length; const A = []; const g = [];
    for (let a = 0; a < n; a++) { A.push(new Array(n).fill(0)); let s = 0; for (let i = 0; i < r.length; i++) s += J[a][i] * r[i]; g.push(-s); }
    for (let a = 0; a < n; a++) for (let b = a; b < n; b++) { let s = 0; for (let i = 0; i < r.length; i++) s += J[a][i] * J[b][i]; A[a][b] = A[b][a] = s; }
    let improved = false;
    for (let tries = 0; tries < 8; tries++) {
      const Ad = A.map((row, i) => row.map((v, j) => i === j ? v * (1 + lambda) + 1e-9 : v));
      const dx = gauss(Ad, g.slice()); if (!dx) { lambda *= 10; continue; }
      const xn = x.map((v, i) => v + dx[i]); const rn = residual(xn); const cn = dot2(rn);
      if (cn < cost) { x = xn; r = rn; const rel = (cost - cn) / (cost || 1); cost = cn; lambda = Math.max(1e-7, lambda / 3); improved = rel > 1e-9; break; }
      lambda *= 8;
    }
    if (!improved) break;
  }
  return { x, cost };
}
function dot2(r) { let s = 0; for (const v of r) s += v * v; return s; }
function gauss(A, b) {
  const n = b.length;
  for (let c = 0; c < n; c++) {
    let p = c; for (let r = c + 1; r < n; r++) if (Math.abs(A[r][c]) > Math.abs(A[p][c])) p = r;
    if (Math.abs(A[p][c]) < 1e-14) return null;
    [A[c], A[p]] = [A[p], A[c]]; [b[c], b[p]] = [b[p], b[c]];
    for (let r = c + 1; r < n; r++) { const f = A[r][c] / A[c][c]; for (let k = c; k < n; k++) A[r][k] -= f * A[c][k]; b[r] -= f * b[c]; }
  }
  const x = new Array(n).fill(0);
  for (let r = n - 1; r >= 0; r--) { let s = b[r]; for (let k = r + 1; k < n; k++) s -= A[r][k] * x[k]; x[r] = s / A[r][r]; }
  return x;
}

// ------------------------------------------------------------------ arm IK
/**
 * Solves one arm. `base` = pose map of the torso/head (fixed). Targets in WORLD: hand (attachment point), optional anchor
 * rotation (3x3 in a 4x4, world), pole (preferred elbow direction, world). Returns the pose entries of the arm elements.
 *   bw: blended weight the animation will actually get in game (elementWeight W vs. the idle animation's 1: W/(W+1)).
 */
function solveArm(side, base, { hand, rot = null, pole, bw = 1, wristWeight = 1, offsets = false, elbowW = 3, offW = 1.2, off0 = [0, 0, 0], x0, mm = MM_TP, only = false } = {}) {
  const A = ARM[side];
  // desired elbow from the 2-bone construction
  const shoulder = jointPos(chainMats(base, A.up, mm), A.up);
  const d = sub(hand, shoulder); const dist = Math.min(len(d), (A.L1 + A.L2) * 0.999);
  const dn = nrm(d);
  const a = (A.L1 * A.L1 - A.L2 * A.L2 + dist * dist) / (2 * dist);
  const hgt = Math.sqrt(Math.max(0, A.L1 * A.L1 - a * a));
  let p = sub(pole, scl(dn, dot(pole, dn))); p = nrm(p);
  const elbowWant = add(add(shoulder, scl(dn, a)), scl(p, hgt));
  const nv = offsets ? 12 : 9;
  const unpack = (x) => {
    const pose = Object.assign({}, base);
    pose[A.up] = { rx: x[0] * bw, ry: x[1] * bw, rz: x[2] * bw, tx: offsets ? x[9] / 16 * bw : 0, ty: offsets ? x[10] / 16 * bw : 0, tz: offsets ? x[11] / 16 * bw : 0 };
    pose[A.lo] = { rx: x[3] * bw, ry: x[4] * bw, rz: x[5] * bw };
    pose[A.an] = { rx: x[6] * bw, ry: x[7] * bw, rz: x[8] * bw };
    return pose;
  };
  const residual = (x) => {
    const pose = unpack(x); const m = chainMats(pose, A.an, mm);
    const r = [];
    const hp = apPos(m, A.an); for (let i = 0; i < 3; i++) r.push((hp[i] - hand[i]) * 200);           // 0.5 cm = 1
    const el = jointPos(m, A.lo); for (let i = 0; i < 3; i++) r.push((el[i] - elbowWant[i]) * 20 * elbowW / 3);
    if (rot) { const Ra = rotOnly(m[A.an]); const e = rotVec(M.mul(T3(rot), Ra)); for (let i = 0; i < 3; i++) r.push(e[i] * 40); } // 1.4 deg = 1
    // elbow hinge: forearm direction in the upper-arm frame should stay in the arm's bending plane (local XY) and bend forward
    const fa = nrm(sub(hp, el)); const Ru = rotOnly(m[A.up]); const loc = M.dir(T3(Ru), fa);
    r.push(loc[2] * 4); r.push(Math.max(0, loc[0]) * 4);
    for (let i = 6; i < 9; i++) r.push(x[i] / 25 * wristWeight);      // wrist (ItemAnchor) rotation: small
    for (let i = 0; i < 6; i++) r.push(x[i] / 600);                   // tiny regularisation
    r.push(x[3] / 60);                                                // forearm rotX (sideways) small
    if (offsets) for (let i = 9; i < 12; i++) r.push((x[i] - off0[i - 9]) / offW);   // shoulder offsets in units
    return r;
  };
  let best = null;
  const starts = x0 ? [x0] : [];
  // v052-gaps: only = warm start from x0 alone (keyframe sequences: stay on the previous frame's solution branch, so the linear
  // keyframe interpolation never flips between two equivalent arm solutions)
  if (!(only && x0)) {
    starts.push(new Array(nv).fill(0));
    for (const rz of [-40, -80, -120]) for (const ry of [-40, 0, 40]) { const s = new Array(nv).fill(0); s[2] = rz; s[1] = ry * A.side; s[5] = -40; starts.push(s); }
  }
  for (const s0 of starts) { const res = solveLM(s0, residual, { iters: 200 }); if (!best || res.cost < best.cost) best = res; }
  const pose = unpack(best.x); const m = chainMats(pose, A.an, mm);
  const handErr = len(sub(apPos(m, A.an), hand));
  let rotErr = 0; if (rot) rotErr = len(rotVec(M.mul(T3(rot), rotOnly(m[A.an])))) / D2R;
  const x = best.x.map(v => Math.round(v * 100) / 100);
  return { x, keys: { [A.up]: kf(x.slice(0, 3), offsets ? x.slice(9, 12) : null), [A.lo]: kf(x.slice(3, 6)), [A.an]: kf(x.slice(6, 9)) }, handErr, rotErr, elbow: jointPos(m, A.lo), elbowWant, anchorRot: rotOnly(m[A.an]), cost: best.cost };
}
function kf(r, t) { const o = { rotationX: r[0], rotationY: r[1], rotationZ: r[2] }; if (t) { o.offsetX = t[0]; o.offsetY = t[1]; o.offsetZ = t[2]; } return o; }

/** Keyframe element entries -> pose map (blocks), times the blended weight. */
function keysToPose(keys, bw = 1, addKeys = {}) {
  const p = {};
  for (const [n, k] of Object.entries(keys)) p[n] = { rx: (k.rotationX || 0) * bw, ry: (k.rotationY || 0) * bw, rz: (k.rotationZ || 0) * bw, tx: (k.offsetX || 0) / 16 * bw, ty: (k.offsetY || 0) / 16 * bw, tz: (k.offsetZ || 0) / 16 * bw };
  for (const [n, k] of Object.entries(addKeys)) p[n] = { rx: k.rotationX || 0, ry: k.rotationY || 0, rz: k.rotationZ || 0, tx: (k.offsetX || 0) / 16, ty: (k.offsetY || 0) / 16, tz: (k.offsetZ || 0) / 16 };
  return p;
}

module.exports = { E, SV, M, D2R, S, MM_TP, ELEM, chainMats, jointPos, apPos, apOf, solveArm, keysToPose, bodyToWorld, worldToBody, rotOnly, rotVec, T3, sub, add, scl, dot, len, nrm, cross, ARM };
