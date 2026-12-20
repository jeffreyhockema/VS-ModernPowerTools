// Pose tables for gen-poses.js (frame and signs explained there).
const lean = (torso, head) => ({ UpperTorso: { rotationZ: torso }, Head: { rotationZ: head } });
// the left hand takes the cord, pulls it out and lets it run back; 26 frames = Engine.PullSeconds
const pull = (off) => [{ frame: 0, left: 'cord' }, { frame: 6, left: 'cord' }, { frame: 12, left: 'cord', off }, { frame: 17, left: 'cord', off }, { frame: 24, left: 'cord' }];

module.exports = {
  chainsaw: {
    scale: 0.6, gripLFp: [0, -5, 3.2],
    cut: { grip: [0.2, 1.06, 0.2], yaw: 6, pitch: -2, roll: 0, add: lean(6, 4) },
    hold: { grip: [0.22, 0.88, 0.14], yaw: 16, pitch: -22, roll: 6 },
    pull: { grip: [0.2, 0.86, 0.24], yaw: 10, pitch: -12, roll: 0, add: lean(8, 10), frames: pull([-0.1, 0.34, -0.12]) },
    cutFp: { grip: [0.48, 1.27, 0.5], yaw: 33, pitch: 16, roll: 8 },
    holdFp: { grip: [0.5, 1.21, 0.48], yaw: 38, pitch: 10, roll: 10 },
    pullFp: { grip: [0.27, 1.26, 0.42], yaw: 20, pitch: -4, roll: 4, frames: pull([-0.12, 0.2, -0.16]) },
  },
  trimmer: {
    scale: 0.6, gripLFp: [0, -4.5, 3],
    cut: { grip: [0.22, 1.03, 0.06], yaw: 10, pitch: -35, roll: 0, add: lean(4, 10) },
    hold: { grip: [0.25, 0.98, 0.14], yaw: 24, pitch: -24, roll: 0 },
    pull: { grip: [0.3, 0.98, 0.5], yaw: -62, pitch: -24, roll: 0, add: lean(6, 12), frames: pull([-0.3, 0.16, 0.0]) },
    cutFp: { grip: [0.42, 1.26, 0.4], yaw: 24, pitch: -2, roll: 0 },
    holdFp: { grip: [0.44, 1.2, 0.4], yaw: 30, pitch: 3, roll: 0 },
    pullFp: { grip: [0.32, 1.3, 0.62], yaw: -58, pitch: -6, roll: 0, frames: pull([-0.24, 0.12, 0.0]) },
  },
  brushcutter: {
    scale: 0.6,
    cut: { grip: [0.34, 1.1, 0.4], yaw: 0, pitch: -35, roll: 0, add: lean(3, 10) },
    hold: { grip: [0.34, 1.12, 0.38], yaw: 8, pitch: -24, roll: 0 },
    pull: { grip: [0.42, 1.1, 0.42], yaw: -50, pitch: -24, roll: 0, add: lean(6, 12), frames: pull([-0.26, 0.2, 0.0]) },
    cutFp: { grip: [0.36, 1.4, 0.62], yaw: 0, pitch: -14, roll: 0 },
    holdFp: { grip: [0.36, 1.38, 0.62], yaw: 5, pitch: -6, roll: 0 },
    pullFp: { grip: [0.42, 1.32, 0.6], yaw: -46, pitch: -6, roll: 0, frames: pull([-0.22, 0.14, 0.0]) },
  },
  polesaw: {
    scale: 0.6, gripLFp: [4, -0.8, 0.8],
    cut: { grip: [0.26, 1.05, -0.02], yaw: 8, pitch: 42, roll: 0, add: lean(-4, -12) },
    hold: { grip: [0.26, 0.94, 0.04], yaw: 14, pitch: 24, roll: 0 },
    pull: { grip: [0.3, 1.0, 0.5], yaw: -62, pitch: -16, roll: 0, add: lean(6, 12), frames: pull([-0.3, 0.16, 0.0]) },
    cutFp: { grip: [0.34, 1.3, 0.3], yaw: 8, pitch: 6, roll: 0 },
    holdFp: { grip: [0.36, 1.22, 0.3], yaw: 14, pitch: 13, roll: 0 },
    pullFp: { grip: [0.32, 1.3, 0.62], yaw: -58, pitch: -6, roll: 0, frames: pull([-0.24, 0.12, 0.0]) },
  },
  // the bar: half the distance between the hands, height, distance ahead (EntityLawnMower.Ahead and Scale)
  mower: {
    push: { x: 0.17, y: 1.1, z: 0.39, add: lean(8, 2) },
    pushFp: { x: 0.2, y: 1.22, z: 0.5 },
  },
};
