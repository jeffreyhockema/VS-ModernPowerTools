// Previews for gen-poses.js: the seraph with the tool as the game would draw it. Rows: states, columns: views.
'use strict';
const fs = require('fs'), path = require('path');
const L = require('./lib.js');
const { E, M } = L, D2R = E.D2R;
const BW = 500 / 501;
const FACES = [[[1, 0, 0], [0, 0, 0], [0, 1, 0], [1, 1, 0]], [[1, 0, 1], [1, 0, 0], [1, 1, 0], [1, 1, 1]], [[0, 0, 1], [1, 0, 1], [1, 1, 1], [0, 1, 1]],
  [[0, 0, 0], [0, 0, 1], [0, 1, 1], [0, 1, 0]], [[0, 1, 1], [1, 1, 1], [1, 1, 0], [0, 1, 0]], [[0, 0, 0], [1, 0, 0], [1, 0, 1], [0, 0, 1]]];
const COL = { Head: [226, 190, 160], Neck: [210, 170, 140], UpperTorso: [70, 90, 120], LowerTorso: [60, 70, 90], UpperArmR: [80, 100, 130], UpperArmL: [80, 100, 130],
  LowerArmR: [214, 170, 140], LowerArmL: [214, 170, 140], UpperFootR: [70, 70, 70], UpperFootL: [70, 70, 70], LowerFootR: [60, 50, 40], LowerFootL: [60, 50, 40] };
const VIEWS = { front: { eye: [-1.6, 1.8, 2.9], at: [0, 1.0, 0.3] }, side: { eye: [-3.4, 1.4, 0.6], at: [0, 1.05, 0.6] }, left: { eye: [3.2, 1.7, 1.4], at: [0, 1.05, 0.5] }, back: { eye: [-0.9, 2.2, -2.8], at: [0, 1.0, 0.5] } };

function meshOf(id, hidden) {
  const shape = E.loadShape('outdoorpower:item/' + id);
  shape.elements = shape.elements.filter(e => !hidden.has(e.name));
  const tex = {}; for (const k of Object.keys(shape.textures)) tex[k] = shape.textures[k];
  return E.tesselate(shape, { textures: tex, domain: 'outdoorpower' });
}
function body(mats, elems, mm, names) {
  const tris = [];
  for (const nm of names) {
    const e = elems[nm], m = M.mul(mm, mats[nm]); if (!e) continue;
    const s = [0, 1, 2].map(i => (e.to[i] - e.from[i]) / 16);
    for (const c of FACES) { const p = c.map(k => M.pt(m, [k[0] * s[0], k[1] * s[1], k[2] * s[2]]).slice(0, 3)); tris.push({ p: [p[0], p[1], p[2]], col: COL[nm] }, { p: [p[0], p[2], p[3]], col: COL[nm] }); }
  }
  return tris;
}
function posed(r, f) {
  const keys = Object.assign({}, (f.right || r.right).keys, { UpperArmL: f.left.keys.UpperArmL, LowerArmL: f.left.keys.LowerArmL });
  const pose = Object.assign(L.keysToPose({}, 1, f.add || r.P.add || {}), L.keysToPose(keys, BW)), mats = {}, elems = {};
  for (const n of Object.keys(L.ELEM)) { Object.assign(mats, L.chainMats(pose, n, M.ident())); elems[n] = L.ELEM[n]; }
  return { mats, elems };
}
function fill(cv, vp, top, bottom) { for (let y = vp[1]; y < vp[1] + vp[3]; y++) { const c = y < vp[1] + vp[3] / 2 ? top : bottom; for (let x = vp[0]; x < vp[0] + vp[2]; x++) cv.px(x, y, c); cv.z.fill(Infinity, y * cv.w + vp[0], y * cv.w + vp[0] + vp[2]); } }

const drawAll = (sol, out, ids) => {
  fs.mkdirSync(out, { recursive: true });
  for (const id of ids) {
    const t = id === 'mower' ? null : sol.tools[id];
    const W = 360, H = 320, views = Object.keys(VIEWS);
    const states = t ? ['hold', 'cut', 'pull'] : ['push', 'pull'];
    const cv = new E.Canvas(W * (views.length + 1.5), H * states.length);
    const hidden = new Set(); if (t) for (const g of Object.values(t.g.variants)) g.slice(1).forEach(n => hidden.add(n));
    const mesh = meshOf(id, hidden);
    states.forEach((st, row) => {
      for (const fp of [false, true]) {
        const r = t ? t.st[st + (fp ? '-fp' : '')] : sol.mow[st + (fp ? '-fp' : '')];
        const f = r.frames[st === 'pull' ? 3 : 0], pose = posed(r, f), mm = E.playerModelMat({ fp });
        let im = t && E.heldItemMatrix(mm, pose, t.hand);
        if (!t) { const s = 1.1 / 32 * 16; im = M.T(M.ident(), 0, 0, fp ? 2.13 : 1.95); im = M.RY(im, Math.PI / 2); im = M.S(im, s, s, s); im = M.T(im, -0.5, 0, -0.5); }
        if (fp) {
          const vp = [views.length * W, row * H, W * 1.5, H], eye = E.seraph().eyeHeight;
          fill(cv, vp, [120, 160, 210], [96, 120, 70]);
          const VP = M.mul(M.perspective(75 * D2R, vp[2] / vp[3], 0.07, 1000), M.lookAt([0, eye, 0], [0, eye, 1], [0, 1, 0]));
          E.drawMesh(cv, body(pose.mats, pose.elems, mm, ['UpperArmR', 'LowerArmR', 'UpperArmL', 'LowerArmL']), M.ident(), VP, { viewport: vp });
          E.drawMesh(cv, mesh, im, VP, { viewport: vp });
          continue;
        }
        views.forEach((v, col) => {
          const vp = [col * W, row * H, W, H], V = VIEWS[v];
          fill(cv, vp, [150, 170, 190], [150, 170, 190]);
          const VP = M.mul(M.perspective(42 * D2R, W / H, 0.05, 100), M.lookAt(V.eye, V.at, [0, 1, 0]));
          const floor = []; for (let x = -3; x < 3; x++) for (let z = -2; z < 4; z++) { const c = (x + z) & 1 ? [110, 130, 90] : [100, 120, 82]; floor.push({ p: [[x, 0, z], [x + 1, 0, z], [x + 1, 0, z + 1]], col: c }, { p: [[x, 0, z], [x + 1, 0, z + 1], [x, 0, z + 1]], col: c }); }
          E.drawMesh(cv, floor, M.ident(), VP, { viewport: vp, ambient: 1 });
          E.drawMesh(cv, body(pose.mats, pose.elems, mm, Object.keys(COL)), M.ident(), VP, { viewport: vp });
          E.drawMesh(cv, mesh, im, VP, { viewport: vp });
          E.text(cv, id + ' ' + st, vp[0] + 4, vp[1] + 4, [20, 20, 20], 2);
        });
      }
    });
    cv.save(path.join(out, id + '.png'));
  }
};

/** Draws one frame of a state into a viewport, as the game shows it in first person (fp) or from one of the views. */
drawAll.one = (cv, vp, mesh, hand, r, f, view) => {
  const fp = !view, pose = posed(r, f), mm = E.playerModelMat({ fp }), im = E.heldItemMatrix(mm, pose, hand), eye = E.seraph().eyeHeight;
  fill(cv, vp, fp ? [150, 175, 205] : [150, 170, 190], fp ? [112, 128, 84] : [150, 170, 190]);
  const V = VIEWS[view], VP = fp ? M.mul(M.perspective(75 * D2R, vp[2] / vp[3], 0.07, 1000), M.lookAt([0, eye, 0], [0, eye, 1], [0, 1, 0])) : M.mul(M.perspective(42 * D2R, vp[2] / vp[3], 0.05, 100), M.lookAt(V.eye, V.at, [0, 1, 0]));
  if (!fp) { const floor = []; for (let x = -3; x < 3; x++) for (let z = -2; z < 4; z++) { const c = (x + z) & 1 ? [110, 130, 90] : [100, 120, 82]; floor.push({ p: [[x, 0, z], [x + 1, 0, z], [x + 1, 0, z + 1]], col: c }, { p: [[x, 0, z], [x + 1, 0, z + 1], [x, 0, z + 1]], col: c }); } E.drawMesh(cv, floor, M.ident(), VP, { viewport: vp, ambient: 1 }); }
  E.drawMesh(cv, body(pose.mats, pose.elems, mm, fp ? ['UpperArmR', 'LowerArmR', 'UpperArmL', 'LowerArmL'] : Object.keys(COL)), M.ident(), VP, { viewport: vp });
  E.drawMesh(cv, mesh, im, VP, { viewport: vp });
  if (fp) for (let d = -5; d <= 5; d++) { cv.px(vp[0] + vp[2] / 2 + d, vp[1] + vp[3] / 2, [255, 255, 255]); cv.px(vp[0] + vp[2] / 2, vp[1] + vp[3] / 2 + d, [255, 255, 255]); }
};
drawAll.mesh = (id, variants, show = {}) => { const h = new Set(); for (const [fam, g] of Object.entries(variants)) g.forEach((n, i) => { if (i !== (show[fam] || 0)) h.add(n); }); return meshOf(id, h); };
Object.assign(drawAll, { body, posed });
module.exports = drawAll;
