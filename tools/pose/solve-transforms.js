// Derive item transforms from a desired pose, by inverting VS's own render math (vsemu.js).
//   tpHandTransform: the grip point is pinned to the RightHand attachment point of the FIRST-PERSON held pose and the gun
//                    is oriented in WORLD space (muzzle forward, slight inward yaw), so first person is exact; third person
//                    follows from the same transform with the TP pose (checked visually).
//   guiTransform   : right-side-up side view (muzzle right), fitted to the 48 px slot.
//   groundTransform: lying flat on its side, resting on the ground.
// Usage: node tools/shapepreview/solve-transforms.js [--write]   (prints JSON; --write updates the source files)
'use strict';
const fs = require('fs'), path = require('path');
const E = require('./vsemu.js'); const M = E.M, D2R = E.D2R;

// Euler XYZ (Mat4f.RotateByXYZ: R = Rx*Ry*Rz) from a rotation matrix (column major 4x4)
function eulerXYZ(m) {
  // R = Rx Ry Rz ; element (row r, col c) = m[c*4+r]
  const r02 = m[8], r12 = m[9], r22 = m[10], r01 = m[4], r00 = m[0];
  const y = Math.asin(Math.max(-1, Math.min(1, r02)));
  let x, z;
  if (Math.abs(r02) < 0.99999) { x = Math.atan2(-r12, r22); z = Math.atan2(-r01, r00); }
  else { x = Math.atan2(m[6], m[5]); z = 0; }
  return [x / D2R, y / D2R, z / D2R];
}
const round = (v, n = 3) => Math.round(v * 10 ** n) / 10 ** n;
const rotOnly = m => { const r = m.slice(); r[12] = r[13] = r[14] = 0; return r; };
function inv(m) { // general 4x4 inverse
  const a = m, o = new Array(16);
  const b00 = a[0] * a[5] - a[1] * a[4], b01 = a[0] * a[6] - a[2] * a[4], b02 = a[0] * a[7] - a[3] * a[4], b03 = a[1] * a[6] - a[2] * a[5], b04 = a[1] * a[7] - a[3] * a[5], b05 = a[2] * a[7] - a[3] * a[6];
  const b06 = a[8] * a[13] - a[9] * a[12], b07 = a[8] * a[14] - a[10] * a[12], b08 = a[8] * a[15] - a[11] * a[12], b09 = a[9] * a[14] - a[10] * a[13], b10 = a[9] * a[15] - a[11] * a[13], b11 = a[10] * a[15] - a[11] * a[14];
  const det = 1 / (b00 * b11 - b01 * b10 + b02 * b09 + b03 * b08 - b04 * b07 + b05 * b06);
  o[0] = (a[5] * b11 - a[6] * b10 + a[7] * b09) * det; o[1] = (a[2] * b10 - a[1] * b11 - a[3] * b09) * det; o[2] = (a[13] * b05 - a[14] * b04 + a[15] * b03) * det; o[3] = (a[10] * b04 - a[9] * b05 - a[11] * b03) * det;
  o[4] = (a[6] * b08 - a[4] * b11 - a[7] * b07) * det; o[5] = (a[0] * b11 - a[2] * b08 + a[3] * b07) * det; o[6] = (a[14] * b02 - a[12] * b05 - a[15] * b01) * det; o[7] = (a[8] * b05 - a[10] * b02 + a[11] * b01) * det;
  o[8] = (a[4] * b10 - a[5] * b08 + a[7] * b06) * det; o[9] = (a[1] * b08 - a[0] * b10 - a[3] * b06) * det; o[10] = (a[12] * b04 - a[13] * b02 + a[15] * b00) * det; o[11] = (a[9] * b02 - a[8] * b04 - a[11] * b00) * det;
  o[12] = (a[5] * b07 - a[4] * b09 - a[6] * b06) * det; o[13] = (a[0] * b09 - a[1] * b07 + a[2] * b06) * det; o[14] = (a[13] * b01 - a[12] * b03 - a[14] * b00) * det; o[15] = (a[8] * b03 - a[9] * b01 + a[10] * b00) * det;
  return o;
}

/**
 * tpHandTransform such that, in the FP pose of `anims`, the model point `grip` (block units) lands at the hand anchor
 * (+ worldOffset) and the model axes map to world by `worldRot` (rotation matrix: model -> world), at `scale`.
 * Chain (EntityShapeRenderer.RenderItem): W = MM * A * T(o) S T(ap+t) R(ap.rot + r) T(-o); with o = grip:
 *   W*o = MM*A*(o + s*(ap + t))   and   rot(W) = rot(MM*A) * R(ap.rot + r)
 */
function solveHand({ ready, tpIdle, grip, worldRot, scale, worldOffset = [0, 0, 0] }) {
  const pose = E.seraphPose(E.fpAnims(ready, tpIdle));
  const mm = E.playerModelMat({ fp: true });
  const MA = M.mul(mm, pose.mats.ItemAnchor);
  const e = pose.elems.ItemAnchor; const ap = e.attachmentpoints.find(a => a.code === 'RightHand');
  const apPos = [+ap.posX / 16, +ap.posY / 16, +ap.posZ / 16], apRot = [+ap.rotationX, +ap.rotationY, +ap.rotationZ];
  // rotation: R(ap.rot + r) = rot(MA)^-1 * worldRot
  const Rl = M.mul(inv(rotOnly(MA)), worldRot);
  const eul = eulerXYZ(Rl);
  const r = [eul[0] - apRot[0], eul[1] - apRot[1], eul[2] - apRot[2]].map(a => { a = ((a + 180) % 360 + 360) % 360 - 180; return round(a, 2); });
  // translation: hand anchor world position (+ offset), back into the anchor frame
  const handWorld = M.pt(MA, apPos); const target = [handWorld[0] + worldOffset[0], handWorld[1] + worldOffset[1], handWorld[2] + worldOffset[2]];
  const q = M.pt(inv(MA), target);
  const t = [0, 1, 2].map(i => round((q[i] - grip[i]) / scale - apPos[i]));
  return { translation: { x: t[0], y: t[1], z: t[2] }, rotation: { x: r[0], y: r[1], z: r[2] }, origin: { x: round(grip[0]), y: round(grip[1]), z: round(grip[2]) }, scale: round(scale, 3) };
}
/** World rotation for a gun authored muzzle +X, up +Y, right side +Z: muzzle -> world +Z (camera forward at yaw 0). */
function gunWorldRot({ yaw = 0, pitch = 0, roll = 0 }) {
  // base: RY(-90) maps model X->+Z, Y->+Y, Z->-X. Then: roll about the barrel, pitch (muzzle up), yaw (muzzle toward +X = screen centre-left)
  let m = M.ident();
  m = M.RY(m, yaw * D2R);            // world yaw (applied last)
  m = M.RX(m, -pitch * D2R);         // world pitch about X: +pitch raises a +Z-pointing muzzle
  m = M.RZ(m, roll * D2R);           // world roll about the view axis
  m = M.RY(m, -90 * D2R);            // model -> world base orientation
  return m;
}

/** GUI: side view, right side up, muzzle right, fitted to the slot (RenderItemstackToGui math, Y down). */
function solveGui(tris, { fill = 0.92, tiltY = 0, tiltX = 0, tiltZ = 0, extra } = {}) {
  const b = E.bounds(tris);
  const c = [(b.lo[0] + b.hi[0]) / 2, (b.lo[1] + b.hi[1]) / 2, (b.lo[2] + b.hi[2]) / 2];
  const rot = [180 + tiltX, tiltY, tiltZ];
  // projected extent with this rotation, scale 1
  const tf0 = { t: [0, 0, 0], r: rot, o: c, s: [1, 1, 1] };
  const m0 = E.guiMatrix(tf0, 0, 0, 1, 1); let lo = [Infinity, Infinity], hi = [-Infinity, -Infinity];
  for (const t of tris) for (const p of t.p) { const q = M.pt(m0, p); lo = [Math.min(lo[0], q[0]), Math.min(lo[1], q[1])]; hi = [Math.max(hi[0], q[0]), Math.max(hi[1], q[1])]; }
  const w = hi[0] - lo[0], h = hi[1] - lo[1];
  // slot is 48 px, an item block is 25.6 px: s * 25.6 * max(w, h) = 48 * fill
  const s = Math.min(48 * fill / (25.6 * w), 48 * fill / (25.6 * h));
  const out = { translation: { x: 0, y: 0, z: 0 }, rotation: { x: rot[0], y: rot[1], z: rot[2] }, origin: { x: round(c[0]), y: round(c[1]), z: round(c[2]) }, scale: round(s, 3) };
  return Object.assign(out, extra || {});
}
/** Ground: lying on its right side (+Z down), resting on the ground, `size` = mesh scale (x0.2 applied by VS). */
function solveGround(tris, { size }) {
  const b = E.bounds(tris);
  // EntityItemRenderer: T S RY RZ RX T(-o); RX(90): (x,y,z) -> (x,-z,y) so world y = o.z - z: o.z = zmax puts the gun on the ground
  return { translation: { x: 0, y: 0, z: 0 }, rotation: { x: 90, y: 0, z: 0 }, origin: { x: round((b.lo[0] + b.hi[0]) / 2), y: round((b.lo[1] + b.hi[1]) / 2), z: round(b.hi[2]) }, scale: round(size, 3) };
}

module.exports = { solveHand, gunWorldRot, solveGui, solveGround, eulerXYZ, inv };
