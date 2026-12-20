// Pose tables for gen-poses.js (frame and signs explained there). Every tool has the states
//   hold   engine off or idling, carried     rev   throttle open, nothing in the cutter     cut   working
//   pull   the starter cord (Engine.PullSeconds)     service   fitting a new chain, line or blade
// and the chainsaw also fell: laid on its side for the level cut that brings a tree down. <state>Fp is the first-person twin.
'use strict';
const lean = (torso, head, turn) => ({ UpperTorso: { rotationY: turn || 0, rotationZ: torso }, Head: { rotationY: -(turn || 0), rotationZ: head } });
const TAU = Math.PI * 2;
/** n keyframes over len animation frames (30 = 1 s); f(phase 0..2 pi) gives the offsets. */
const loop = (len, n, f) => Array.from({ length: n }, (_, i) => Object.assign({ frame: Math.round(i * len / n) }, { d: f(i / n * TAU) }));
const sin = Math.sin, cos = Math.cos;

// carried: the chest rises and falls, the tool swings a touch behind it
const breathe = (k = 1) => ({ len: 96, frames: loop(96, 6, a => ({ grip: [0.002 * k * cos(a), 0.007 * k * sin(a), 0], pitch: 0.9 * k * sin(a - 0.7), yaw: 0.5 * k * cos(a) })) });
// bar in the wood: rocks around the bumper spikes and is leaned into the cut
const rock = (pitch, push) => ({ len: 40, frames: loop(40, 8, a => ({ grip: [0, 0.018 * sin(a), push * cos(a)], pitch: pitch * sin(a), roll: 1.2 * cos(a) })) });
// on its side the saw swings through the trunk in an arc around the bumper
const swing = (yaw, push) => ({ len: 48, frames: loop(48, 8, a => ({ grip: [0.03 * sin(a), 0.004 * cos(2 * a), push * cos(a)], yaw: yaw * sin(a), pitch: 0.8 * cos(a) })) });
// scythe-like arcs from the hips; turn: the torso goes with it (seen from outside)
const sweep = (len, yaw, side, turn, torso, head) => ({ len, frames: loop(len, 10, a => Object.assign({ grip: [side * sin(a), 0.01 * cos(2 * a), 0.02 * cos(a)], yaw: -yaw * sin(a), roll: 2.5 * cos(a), pitch: 1.2 * cos(2 * a) }, turn ? { add: lean(torso, head, -turn * sin(a)) } : {})) });
// long pole: drawn back and pushed along its own length
const saw = (push, pitch) => ({ len: 44, frames: loop(44, 8, a => ({ grip: [0, 0.35 * push * cos(a), push * cos(a)], pitch: pitch * sin(a) })) });
// the left hand takes the cord, rips it out and lets it run back, the right hand holds against it; 26 frames = Engine.PullSeconds, and the
// same course as EngineView.CordAt, which shows the cord
const pull = (kick, torso) => ({
  len: 26, frames: [[0, 0, 0], [4, 0, 0.25], [7, 0.45, -0.5], [10, 1, -1], [13, 1, -0.8], [18, 0.45, -0.2], [22, 0, 0]].map(([frame, o, k]) => ({
    frame, left: ['cord', 'cordEnd', o], d: Object.assign({ grip: kick.map(v => v * -k), pitch: 3 * k, roll: -2 * k }, torso ? { add: lean(torso[0], torso[1], torso[2] * o) } : {}),
  })),
});
// the same, bent down to a cord that starts far ahead: bend(o) is the torso
const pullFrom = bend => { const p = pull([0, 0, 0]); return { len: p.len, frames: p.frames.map(f => ({ frame: f.frame, left: f.left, d: { add: bend(f.left[2]) } })) }; };
// the left hand works at a point of the tool: turns, taps, tightens
const work = (left, r, seconds) => ({ len: 60, frames: loop(60, 10, a => ({ grip: [0, 0.004 * sin(a), 0], roll: 1.5 * sin(a), pitch: sin(a) })).map((f, i) => Object.assign(f, { left, off: [r * cos(i / 10 * 2 * TAU), r * 0.8 * sin(i / 10 * 2 * TAU), r * 0.5 * sin(i / 10 * TAU)] })) });

module.exports = {
  chainsaw: {
    scale: 0.6, gripLFp: [0.2, -4, 3], points: { part: [-1.5, 4.5, 5.5] },
    hold: { grip: [0.24, 0.89, 0.15], yaw: 18, pitch: -24, roll: 4, ...breathe(1.4) },
    rev: { grip: [0.24, 0.98, 0.28], yaw: 9, pitch: -6, roll: 0, add: lean(4, 4) },
    cut: { grip: [0.24, 0.99, 0.3], yaw: 5, pitch: -8, roll: 0, add: lean(10, 4), ...rock(5, 0.03) },
    fell: { grip: [0.28, 0.94, 0.31], yaw: 10, pitch: -3, roll: -78, add: lean(16, 0), ...swing(7, 0.03) },
    pull: { grip: [0.25, 0.82, 0.335], yaw: 11, pitch: -13, roll: 0, add: lean(14, 8), ...pull([0, 0.03, 0.01], [14, 8, 10]) },
    service: { grip: [0.2, 0.98, 0.2], yaw: 46, pitch: 12, roll: -20, add: lean(4, 16), ...work('part', 0.03) },
    holdFp: { grip: [0.47, 1.26, 0.42], yaw: 44, pitch: 12, roll: -10, poleL: [-0.6, -1, -0.5], ...breathe() },
    revFp: { grip: [0.46, 1.27, 0.42], yaw: 42, pitch: 18, roll: -12, poleL: [-0.6, -1, -0.5] },
    cutFp: { grip: [0.45, 1.28, 0.46], yaw: 38, pitch: 16, roll: -14, poleL: [-0.6, -1, -0.5], ...rock(4.5, 0.03) },
    fellFp: { grip: [0.46, 1.23, 0.5], yaw: 40, pitch: 4, roll: -88, poleL: [-1, -0.6, -0.3], ...swing(7, 0.03) },
    pullFp: { grip: [0.36, 1.26, 0.5], yaw: 24, pitch: -2, roll: 2, ...pull([0, 0.03, 0.02]) },
    serviceFp: { grip: [0.42, 1.34, 0.46], yaw: 66, pitch: 10, roll: -24, ...work('part', 0.025) },
  },
  trimmer: {
    scale: 0.6, gripLFp: [0, -3, 3], points: { part: [-17, 12.5, 8.6] },
    hold: { grip: [0.2, 1.02, 0.18], yaw: 20, pitch: -26, roll: 0, ...breathe(1.4) },
    rev: { grip: [0.22, 1.06, 0.12], yaw: 17, pitch: -32, roll: 0, add: lean(3, 8) },
    cut: { grip: [0.225, 1.095, 0.09], yaw: 15, pitch: -34, roll: 0, add: lean(6, 8), ...sweep(52, 15, 0.05, 11, 6, 8) },
    pull: { grip: [0.3, 0.96, 0.5], yaw: -62, pitch: -24, roll: 0, add: lean(6, 12), ...pull([-0.03, 0.02, 0], [6, 12, 12]) },
    service: { grip: [0.26, 0.96, 0.26], yaw: 22, pitch: 18, roll: 0, add: lean(0, 6), ...work('part', 0.03) },
    holdFp: { grip: [0.54, 1.28, 0.4], yaw: 40, pitch: -3, roll: -12, poleL: [-0.6, -1, -0.5], ...breathe() },
    revFp: { grip: [0.54, 1.3, 0.4], yaw: 39, pitch: -6, roll: -12, poleL: [-0.6, -1, -0.5] },
    cutFp: { grip: [0.54, 1.3, 0.42], yaw: 39, pitch: -6, roll: -10, poleL: [-0.6, -1, -0.5], ...sweep(52, 13, 0.06) },
    pullFp: { grip: [0.5, 1.22, 0.62], yaw: -80, pitch: -24, roll: 0, ...pull([-0.03, 0.02, 0.01]) },
    serviceFp: { grip: [0.46, 1.24, 0.44], yaw: 36, pitch: 20, roll: 0, ...work('part', 0.025) },
  },
  brushcutter: {
    scale: 0.6, points: { part: [-15, 15.5, 8.6] },
    hold: { grip: [0.34, 1.06, 0.42], yaw: 6, pitch: -24, roll: 0, ...breathe(1.4) },
    rev: { grip: [0.34, 1.06, 0.42], yaw: 2, pitch: -32, roll: 0, add: lean(3, 8) },
    cut: { grip: [0.34, 1.06, 0.42], yaw: 0, pitch: -33, roll: 0, add: lean(5, 8), ...sweep(60, 17, 0.07, 14, 5, 8) },
    pull: { grip: [0.42, 1.06, 0.46], yaw: -50, pitch: -24, roll: 0, add: lean(6, 12), ...pull([-0.03, 0.02, 0], [6, 12, 12]) },
    service: { grip: [0.315, 1.125, 0.31], yaw: 6, pitch: 9, roll: 0, add: lean(0, 8), ...work('part', 0.03) },
    holdFp: { grip: [0.4, 1.35, 0.62], yaw: 4, pitch: -7, roll: 0, poleL: [-0.6, -1, -0.5], poleR: [0.6, -1, -0.5], ...breathe() },
    revFp: { grip: [0.4, 1.38, 0.62], yaw: 1, pitch: -12, roll: 0, poleL: [-0.6, -1, -0.5], poleR: [0.6, -1, -0.5] },
    cutFp: { grip: [0.4, 1.38, 0.63], yaw: 0, pitch: -13, roll: 0, poleL: [-0.6, -1, -0.5], poleR: [0.6, -1, -0.5], ...sweep(60, 13, 0.08) },
    pullFp: { grip: [0.5, 1.42, 0.7], yaw: -64, pitch: -28, roll: 0, ...pull([-0.03, 0.02, 0.01]) },
    serviceFp: { grip: [0.44, 1.26, 0.56], yaw: 12, pitch: 18, roll: 0, ...work('part', 0.025) },
  },
  polesaw: {
    scale: 0.6, gripLFp: [3, -0.5, 1], points: { part: [-19, 6, 8.6] },
    hold: { grip: [0.26, 0.91, 0.165], yaw: 17, pitch: 28, roll: 0, ...breathe(1.4) },
    rev: { grip: [0.27, 0.98, 0.16], yaw: 10, pitch: 36, roll: 0, add: lean(-2, -8) },
    cut: { grip: [0.27, 1.0, 0.16], yaw: 8, pitch: 42, roll: 0, add: lean(-4, -12), ...saw(0.05, 1.5) },
    pull: { grip: [0.3, 1.0, 0.5], yaw: -62, pitch: -16, roll: 0, add: lean(6, 12), ...pull([-0.03, 0.02, 0], [6, 12, 12]) },
    service: { grip: [0.27, 0.96, 0.2], yaw: 18, pitch: 22, roll: 0, add: lean(0, 2), ...work('part', 0.03) },
    holdFp: { grip: [0.43, 1.25, 0.42], yaw: 16, pitch: 10, roll: 0, poleL: [-0.4, -1, -0.6], ...breathe() },
    revFp: { grip: [0.42, 1.27, 0.42], yaw: 14, pitch: 11, roll: 0, poleL: [-0.4, -1, -0.6] },
    cutFp: { grip: [0.42, 1.27, 0.44], yaw: 14, pitch: 11, roll: 0, poleL: [-0.4, -1, -0.6], ...saw(0.045, 1) },
    pullFp: { grip: [0.36, 1.28, 0.62], yaw: -56, pitch: -8, roll: 0, ...pull([-0.03, 0.02, 0.01]) },
    serviceFp: { grip: [0.44, 1.22, 0.44], yaw: 24, pitch: 20, roll: 0, ...work('part', 0.025) },
  },
  // both hands on the bar, or the right one on the cord. scale, ahead: EntityLawnMower.Scale and .Ahead; aheadFp: and MowerRenderer.FpAhead.
  // In first person the hands stay put when the player looks up or down (ToolClient.PushPose); lookFp: where they meet the bar exactly
  mower: {
    scale: 1.1 / 32, ahead: 1.95, aheadFp: 2.13, lookFp: 25,
    push: { add: lean(13, -3) },
    pull: pullFrom(f => lean(36 - 24 * f, -18 + 12 * f, 32 * (1 - f))),
    pushFp: {},
    pullFp: { ...pull([0, 0, 0]) },
  },
};
