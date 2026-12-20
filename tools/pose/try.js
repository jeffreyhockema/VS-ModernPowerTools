// Tries poses without touching the game: node tools/pose/try.js out.png spec.js
// spec.js exports { cols, w, h, cells: [{ tool, state, fp, view, frame, over, show, label }] }: over replaces fields of that state of
// poses.js, gripLFp that of the tool, view 'front' | 'side' | 'left' | 'back' draws from outside, frame is an index into the state's keyframes.
'use strict';
const path = require('path'), G = require('./gen-poses.js'), R = require('./render.js'), { E } = require('./lib.js');
const spec = require(path.resolve(process.argv[3])), W = spec.w || 640, H = spec.h || 360, n = spec.cells.length, cols = spec.cols || 3;
const cv = new E.Canvas(W * cols, H * Math.ceil(n / cols)), rel = {};
spec.cells.forEach((c, i) => {
  const g = G.model(c.tool), T = G.POSES[c.tool];
  if (c.gripLFp) T.gripLFp = c.gripLFp;
  const cut = rel[c.tool] = rel[c.tool] || G.solveState(g, Object.assign({}, T.rev, { frames: undefined }), null, false);
  const key = c.state + (c.view ? '' : 'Fp'), r = G.solveState(g, Object.assign({}, T[key], c.over), cut.Rrel, !c.view), vp = [i % cols * W, Math.floor(i / cols) * H, W, H];
  const f = r.frames[c.frame || 0];
  R.one(cv, vp, R.mesh(c.tool, g.variants, c.show), G.handTransform(g, cut), r, f, c.view);
  E.text(cv, (c.label || c.tool + ' ' + key + ' ' + (c.frame || '')) + ' ' + (f.left.handErr * 100).toFixed(1) + ' ' + (f.right.handErr * 100).toFixed(1), vp[0] + 4, vp[1] + 4, [20, 20, 20], 2);
});
cv.save(process.argv[2]);
