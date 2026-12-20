// VS item-render emulator (pure Node, no deps).
// Reproduces the matrix math Vintage Story 1.22.7 uses to draw an item:
//   - GUI slot      : InventoryItemRenderer.RenderItemstackToGui (ortho, Y DOWN, items get no extra flip)
//   - first person  : EntityPlayerShapeRenderer (FP model matrix, pitch follow) x seraph RightHand attachment point
//                     (ClientAnimator pose of the -fp held animation) x EntityShapeRenderer.RenderItem(tpHandTransform)
//   - third person  : same chain with the TP model matrix and the TP held animation
//   - ground        : EntityItemRenderer.LoadModelMatrix (T, S*0.2, RotY, RotZ, RotX, T(-origin))
// Decompiled sources these formulas come from: docs/reference/render-math/*.cs
'use strict';
const fs = require('fs'), path = require('path'), zlib = require('zlib');

const ROOT = path.resolve(__dirname, '..', '..');
const VS = process.env.VS_PATH || 'G:/Games/Vintagestory';
const DOMAIN_DIRS = {
  game: [path.join(VS, 'assets/survival'), path.join(VS, 'assets/game'), path.join(VS, 'assets/creative')],
  outdoorpower: [path.join(ROOT, 'assets/outdoorpower')],
};

// ------------------------------------------------------------------ JSON / assets
function readJsonLoose(file) {
  const t = fs.readFileSync(file, 'utf8').replace(/^\uFEFF/, '');
  try { return JSON.parse(t); } catch { return (0, eval)('(' + t + ')'); } // vanilla files are JSON5-ish (comments, bare keys)
}
function splitCode(code, defDomain = 'game') {
  if (code.includes(':')) { const i = code.indexOf(':'); return [code.slice(0, i), code.slice(i + 1)]; }
  return [defDomain, code];
}
function findAsset(code, sub, ext, defDomain) {
  const [dom, p] = splitCode(code, defDomain);
  for (const d of DOMAIN_DIRS[dom] || []) { const f = path.join(d, sub, p + ext); if (fs.existsSync(f)) return f; }
  return null;
}

// ------------------------------------------------------------------ PNG
function decodePng(buf) {
  let p = 8, w, h, ct, bd, idat = [], plte = null, trns = null;
  while (p < buf.length) {
    const len = buf.readUInt32BE(p), type = buf.toString('ascii', p + 4, p + 8), data = buf.slice(p + 8, p + 8 + len);
    if (type === 'IHDR') { w = data.readUInt32BE(0); h = data.readUInt32BE(4); bd = data[8]; ct = data[9]; }
    else if (type === 'PLTE') plte = data; else if (type === 'tRNS') trns = data;
    else if (type === 'IDAT') idat.push(data); else if (type === 'IEND') break;
    p += 12 + len;
  }
  if (bd !== 8) return null;
  const ch = { 0: 1, 2: 3, 3: 1, 4: 2, 6: 4 }[ct]; const raw = zlib.inflateSync(Buffer.concat(idat));
  const stride = w * ch, out = Buffer.alloc(w * h * 4); let prev = Buffer.alloc(stride);
  for (let y = 0; y < h; y++) {
    const f = raw[y * (stride + 1)], line = Buffer.from(raw.slice(y * (stride + 1) + 1, (y + 1) * (stride + 1)));
    for (let i = 0; i < stride; i++) {
      const a = i >= ch ? line[i - ch] : 0, b = prev[i], c = i >= ch ? prev[i - ch] : 0;
      if (f === 1) line[i] = (line[i] + a) & 255; else if (f === 2) line[i] = (line[i] + b) & 255;
      else if (f === 3) line[i] = (line[i] + ((a + b) >> 1)) & 255;
      else if (f === 4) { const pp = a + b - c, pa = Math.abs(pp - a), pb = Math.abs(pp - b), pc = Math.abs(pp - c); line[i] = (line[i] + (pa <= pb && pa <= pc ? a : pb <= pc ? b : c)) & 255; }
    }
    for (let x = 0; x < w; x++) {
      const o = (y * w + x) * 4, s = x * ch;
      if (ct === 6) { out[o] = line[s]; out[o + 1] = line[s + 1]; out[o + 2] = line[s + 2]; out[o + 3] = line[s + 3]; }
      else if (ct === 2) { out[o] = line[s]; out[o + 1] = line[s + 1]; out[o + 2] = line[s + 2]; out[o + 3] = 255; }
      else if (ct === 0 || ct === 4) { out[o] = out[o + 1] = out[o + 2] = line[s]; out[o + 3] = ct === 4 ? line[s + 1] : 255; }
      else if (ct === 3) { const k = line[s] * 3; out[o] = plte[k]; out[o + 1] = plte[k + 1]; out[o + 2] = plte[k + 2]; out[o + 3] = trns && line[s] < trns.length ? trns[line[s]] : 255; }
    }
    prev = line;
  }
  return { w, h, data: out };
}
function crc32(buf) { let c, crc = ~0; for (let n = 0; n < buf.length; n++) { c = (crc ^ buf[n]) & 255; for (let k = 0; k < 8; k++) c = c & 1 ? 0xEDB88320 ^ (c >>> 1) : c >>> 1; crc = (crc >>> 8) ^ c; } return ~crc >>> 0; }
function pngChunk(type, data) { const len = Buffer.alloc(4); len.writeUInt32BE(data.length); const td = Buffer.concat([Buffer.from(type), data]); const crc = Buffer.alloc(4); crc.writeUInt32BE(crc32(td)); return Buffer.concat([len, td, crc]); }
function encodePng(img) {
  const { w, h, data } = img, rows = Buffer.alloc((w * 4 + 1) * h);
  for (let y = 0; y < h; y++) { rows[y * (w * 4 + 1)] = 0; data.copy(rows, y * (w * 4 + 1) + 1, y * w * 4, (y + 1) * w * 4); }
  const ihdr = Buffer.alloc(13); ihdr.writeUInt32BE(w, 0); ihdr.writeUInt32BE(h, 4); ihdr[8] = 8; ihdr[9] = 6;
  return Buffer.concat([Buffer.from([137, 80, 78, 71, 13, 10, 26, 10]), pngChunk('IHDR', ihdr), pngChunk('IDAT', zlib.deflateSync(rows)), pngChunk('IEND', Buffer.alloc(0))]);
}
const texCache = {};
function loadTexture(code, defDomain) {
  if (!code) return null;
  const key = defDomain + '|' + code;
  if (key in texCache) return texCache[key];
  const f = findAsset(code, 'textures', '.png', defDomain);
  let t = null; if (f) { try { t = decodePng(fs.readFileSync(f)); } catch { } }
  return texCache[key] = t;
}

// ------------------------------------------------------------------ Mat4 (gl-matrix / Mat4f semantics, column major, post-multiply)
const M = {
  ident: () => [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1],
  mul(a, b) { const o = new Array(16); for (let c = 0; c < 4; c++) for (let r = 0; r < 4; r++) { let s = 0; for (let k = 0; k < 4; k++) s += a[k * 4 + r] * b[c * 4 + k]; o[c * 4 + r] = s; } return o; },
  T(m, x, y, z) { return M.mul(m, [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, x, y, z, 1]); },
  S(m, x, y, z) { return M.mul(m, [x, 0, 0, 0, 0, y, 0, 0, 0, 0, z, 0, 0, 0, 0, 1]); },
  RX(m, a) { const c = Math.cos(a), s = Math.sin(a); return M.mul(m, [1, 0, 0, 0, 0, c, s, 0, 0, -s, c, 0, 0, 0, 0, 1]); },
  RY(m, a) { const c = Math.cos(a), s = Math.sin(a); return M.mul(m, [c, 0, -s, 0, 0, 1, 0, 0, s, 0, c, 0, 0, 0, 0, 1]); },
  RZ(m, a) { const c = Math.cos(a), s = Math.sin(a); return M.mul(m, [c, s, 0, 0, -s, c, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1]); },
  RXYZ(m, x, y, z) { return M.RZ(M.RY(M.RX(m, x), y), z); }, // Mat4f.RotateByXYZ == RotateX, then RotateY, then RotateZ (post-multiplied)
  pt(m, p) { const [x, y, z] = p; return [m[0] * x + m[4] * y + m[8] * z + m[12], m[1] * x + m[5] * y + m[9] * z + m[13], m[2] * x + m[6] * y + m[10] * z + m[14], m[3] * x + m[7] * y + m[11] * z + m[15]]; },
  dir(m, p) { const [x, y, z] = p; return [m[0] * x + m[4] * y + m[8] * z, m[1] * x + m[5] * y + m[9] * z, m[2] * x + m[6] * y + m[10] * z]; },
  perspective(fovy, aspect, near, far) { const f = 1 / Math.tan(fovy / 2), nf = 1 / (near - far); return [f / aspect, 0, 0, 0, 0, f, 0, 0, 0, 0, (far + near) * nf, -1, 0, 0, 2 * far * near * nf, 0]; },
  lookAt(eye, center, up) {
    let z = [eye[0] - center[0], eye[1] - center[1], eye[2] - center[2]]; let l = Math.hypot(...z); z = z.map(v => v / l);
    let x = [up[1] * z[2] - up[2] * z[1], up[2] * z[0] - up[0] * z[2], up[0] * z[1] - up[1] * z[0]]; l = Math.hypot(...x); x = x.map(v => v / l);
    const y = [z[1] * x[2] - z[2] * x[1], z[2] * x[0] - z[0] * x[2], z[0] * x[1] - z[1] * x[0]];
    return [x[0], y[0], z[0], 0, x[1], y[1], z[1], 0, x[2], y[2], z[2], 0,
      -(x[0] * eye[0] + x[1] * eye[1] + x[2] * eye[2]), -(y[0] * eye[0] + y[1] * eye[1] + y[2] * eye[2]), -(z[0] * eye[0] + z[1] * eye[1] + z[2] * eye[2]), 1];
  },
};
const D2R = Math.PI / 180;

// ------------------------------------------------------------------ transforms (ModelTransform JSON -> object with defaults)
const UNSET = null;
function vec(o, def) { if (!o) return def; if (Array.isArray(o)) return [o[0] || 0, o[1] || 0, o[2] || 0]; return [o.x || 0, o.y || 0, o.z || 0]; }
// defaults: ModelTransform.ItemDefaultGui/Tp/Ground (translation/rotation only when not given; origin defaults 0.5,0.5,0.5; scale 1)
const ITEM_DEFAULTS = {
  gui: { t: [0, 0, 0], r: [0, 0, 0] },
  tp: { t: [-1.5, -1.6, -1.4], r: [0, -62, 18] },
  ground: { t: [0, 0, 0], r: [90, 0, 0] },
};
function normTf(j, kind) {
  j = j || {}; const d = ITEM_DEFAULTS[kind];
  let s = [1, 1, 1]; if (typeof j.scale === 'number') s = [j.scale, j.scale, j.scale]; if (j.scaleXyz) s = vec(j.scaleXyz, s);
  return { t: j.translation ? vec(j.translation) : d.t, r: j.rotation ? vec(j.rotation) : d.r, o: j.origin ? vec(j.origin) : [0.5, 0.5, 0.5], s, rotate: j.rotate !== false };
}

// ------------------------------------------------------------------ shape tesselation (ShapeTesselator.TesselateShapeElements)
const FACES = { // corners BL, BR, TR, TL as seen from outside; outward normal
  north: [[1, 0, 0], [0, 0, 0], [0, 1, 0], [1, 1, 0]], east: [[1, 0, 1], [1, 0, 0], [1, 1, 0], [1, 1, 1]],
  south: [[0, 0, 1], [1, 0, 1], [1, 1, 1], [0, 1, 1]], west: [[0, 0, 0], [0, 0, 1], [0, 1, 1], [0, 1, 0]],
  up: [[0, 1, 1], [1, 1, 1], [1, 1, 0], [0, 1, 0]], down: [[0, 0, 0], [1, 0, 0], [1, 0, 1], [0, 0, 1]],
};
// localMatrix: ShapeElement.GetLocalTransformMatrix (animVersion 0) incl. an optional animation pose
function elemLocal(e, pose) {
  pose = pose || {};
  const ro = (e.rotationOrigin || [0, 0, 0]).map(v => v / 16);
  let m = M.T(M.ident(), ro[0], ro[1], ro[2]);
  m = M.RXYZ(m, ((e.rotationX || 0) + (pose.rx || 0)) * D2R, ((e.rotationY || 0) + (pose.ry || 0)) * D2R, ((e.rotationZ || 0) + (pose.rz || 0)) * D2R);
  m = M.S(m, (e.scaleX ?? 1) * (pose.sx ?? 1), (e.scaleY ?? 1) * (pose.sy ?? 1), (e.scaleZ ?? 1) * (pose.sz ?? 1));
  m = M.T(m, e.from[0] / 16 + (pose.tx || 0) - ro[0], e.from[1] / 16 + (pose.ty || 0) - ro[1], e.from[2] / 16 + (pose.tz || 0) - ro[2]);
  return m;
}
/** Tesselate a shape into triangles in mesh units (block units, shape/16, NOT centred) like TesselateItem. */
function tesselate(shape, opts = {}) {
  const texMap = Object.assign({}, shape.textures || {}, opts.textures || {}); // item textures override the shape map
  const defDomain = opts.domain || 'game';
  const sizes = shape.textureSizes || {};
  const defSize = [shape.textureWidth || 16, shape.textureHeight || 16];
  const ignore = opts.ignore || (() => false);
  const tris = [];
  function texFor(key) {
    let code = texMap[key]; if (code && typeof code === 'object') code = code.base;
    if (!code && texMap['all']) code = typeof texMap['all'] === 'object' ? texMap['all'].base : texMap['all'];
    return loadTexture(code, defDomain);
  }
  function walk(elems, parent) {
    for (const e of elems || []) {
      if (!e.from || !e.to || ignore(e)) continue;
      const m = M.mul(parent, elemLocal(e));
      const size = [(e.to[0] - e.from[0]) / 16, (e.to[1] - e.from[1]) / 16, (e.to[2] - e.from[2]) / 16];
      for (const [fname, corners] of Object.entries(FACES)) {
        const f = e.faces && (e.faces[fname] || e.faces[fname[0]]); if (!f || f.enabled === false || !f.texture) continue;
        const key = f.texture.replace(/^#/, ''); const tex = texFor(key);
        const ts = sizes[key] || defSize;
        let uvs = null;
        if (f.uv) { const [u1, v1, u2, v2] = f.uv; uvs = [[u1, v2], [u2, v2], [u2, v1], [u1, v1]].map(([u, v]) => [u / ts[0], v / ts[1]]); const r = (((f.rotation || 0) / 90) % 4 + 4) % 4; for (let k = 0; k < r; k++) uvs.push(uvs.shift()); }
        const pts = corners.map(c => M.pt(m, [c[0] * size[0], c[1] * size[1], c[2] * size[2]]).slice(0, 3));
        const col = tex ? null : [200, 120, 200];
        tris.push({ p: [pts[0], pts[1], pts[2]], uv: uvs && [uvs[0], uvs[1], uvs[2]], tex, col, name: e.name, face: fname });
        tris.push({ p: [pts[0], pts[2], pts[3]], uv: uvs && [uvs[0], uvs[2], uvs[3]], tex, col, name: e.name, face: fname });
      }
      if (e.children) walk(e.children, m);
    }
  }
  walk(shape.elements, M.ident());
  return tris;
}
function loadShape(code, defDomain = 'game') {
  const f = findAsset(code, 'shapes', '.json', defDomain); if (!f) throw new Error('shape not found: ' + code);
  return readJsonLoose(f);
}
function bounds(tris) {
  const lo = [Infinity, Infinity, Infinity], hi = [-Infinity, -Infinity, -Infinity];
  for (const t of tris) for (const p of t.p) for (let i = 0; i < 3; i++) { lo[i] = Math.min(lo[i], p[i]); hi[i] = Math.max(hi[i], p[i]); }
  return { lo, hi };
}

// ------------------------------------------------------------------ rasterizer
class Canvas {
  constructor(w, h, bg = [40, 44, 52]) { this.w = w; this.h = h; this.data = Buffer.alloc(w * h * 4); this.z = new Float32Array(w * h).fill(Infinity); this.fill(bg); }
  fill(c) { for (let i = 0; i < this.w * this.h; i++) { this.data[i * 4] = c[0]; this.data[i * 4 + 1] = c[1]; this.data[i * 4 + 2] = c[2]; this.data[i * 4 + 3] = 255; } }
  px(x, y, c) { x |= 0; y |= 0; if (x < 0 || y < 0 || x >= this.w || y >= this.h) return; const o = (y * this.w + x) * 4; this.data[o] = c[0]; this.data[o + 1] = c[1]; this.data[o + 2] = c[2]; this.data[o + 3] = 255; }
  rect(x0, y0, x1, y1, c) { for (let y = y0; y < y1; y++) for (let x = x0; x < x1; x++) this.px(x, y, c); }
  frame(x0, y0, x1, y1, c) { for (let x = x0; x <= x1; x++) { this.px(x, y0, c); this.px(x, y1, c); } for (let y = y0; y <= y1; y++) { this.px(x0, y, c); this.px(x1, y, c); } }
  save(file) { fs.mkdirSync(path.dirname(file), { recursive: true }); fs.writeFileSync(file, encodePng(this)); }
}
// screen verts: [sx, sy, depth(smaller = nearer), invW]
function rasterTri(cv, v, uv, tex, col, shade, clip) {
  const [a, b, c] = v;
  const den = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1]); if (Math.abs(den) < 1e-12) return;
  const x0 = Math.max(clip ? clip[0] : 0, Math.floor(Math.min(a[0], b[0], c[0]))), x1 = Math.min(clip ? clip[2] - 1 : cv.w - 1, Math.ceil(Math.max(a[0], b[0], c[0])));
  const y0 = Math.max(clip ? clip[1] : 0, Math.floor(Math.min(a[1], b[1], c[1]))), y1 = Math.min(clip ? clip[3] - 1 : cv.h - 1, Math.ceil(Math.max(a[1], b[1], c[1])));
  for (let y = y0; y <= y1; y++) for (let x = x0; x <= x1; x++) {
    const px = x + 0.5, py = y + 0.5;
    const w1 = ((b[1] - c[1]) * (px - c[0]) + (c[0] - b[0]) * (py - c[1])) / den, w2 = ((c[1] - a[1]) * (px - c[0]) + (a[0] - c[0]) * (py - c[1])) / den, w3 = 1 - w1 - w2;
    if (w1 < -1e-6 || w2 < -1e-6 || w3 < -1e-6) continue;
    const z = w1 * a[2] + w2 * b[2] + w3 * c[2], zi = y * cv.w + x;
    if (!(z < cv.z[zi])) continue;
    let rgb;
    if (tex && uv) {
      const iw = w1 * a[3] + w2 * b[3] + w3 * c[3];
      const u = (w1 * uv[0][0] * a[3] + w2 * uv[1][0] * b[3] + w3 * uv[2][0] * c[3]) / iw, vv = (w1 * uv[0][1] * a[3] + w2 * uv[1][1] * b[3] + w3 * uv[2][1] * c[3]) / iw;
      // VS clamps UVs to the texture's atlas rect (no wrap)
      const tx = Math.min(tex.w - 1, Math.max(0, Math.floor(u * tex.w - 1e-6))), ty = Math.min(tex.h - 1, Math.max(0, Math.floor(vv * tex.h - 1e-6)));
      const o = (ty * tex.w + tx) * 4; if (tex.data[o + 3] < 8) continue;
      rgb = [tex.data[o], tex.data[o + 1], tex.data[o + 2]];
    } else rgb = col || [255, 0, 255];
    cv.z[zi] = z; cv.px(x, y, rgb.map(q => Math.min(255, Math.round(q * shade))));
  }
}
const LIGHT = (() => { const l = [0.35, 0.85, -0.4], n = Math.hypot(...l); return l.map(x => x / n); })();
/** Draw triangles. toClip(p) -> [x,y,z,w] clip coords; toView(p) gives eye-space (for normals/backface tint). */
function drawMesh(cv, tris, model, viewProj, opts = {}) {
  const vp = opts.viewport || [0, 0, cv.w, cv.h];
  for (const t of tris) {
    const wp = t.p.map(p => M.pt(model, p));
    // face normal in world space for lighting
    const e1 = [wp[1][0] - wp[0][0], wp[1][1] - wp[0][1], wp[1][2] - wp[0][2]], e2 = [wp[2][0] - wp[0][0], wp[2][1] - wp[0][1], wp[2][2] - wp[0][2]];
    let n = [e1[1] * e2[2] - e1[2] * e2[1], e1[2] * e2[0] - e1[0] * e2[2], e1[0] * e2[1] - e1[1] * e2[0]]; const nl = Math.hypot(...n) || 1; n = n.map(q => q / nl);
    if (opts.flipNormal) n = n.map(q => -q);
    const lit = (opts.ambient ?? 0.55) + (1 - (opts.ambient ?? 0.55)) * Math.max(0, n[0] * LIGHT[0] + n[1] * LIGHT[1] + n[2] * LIGHT[2]);
    let clip = wp.map(p => M.pt(viewProj, p.slice(0, 3)));
    // near-plane clip (z > -w) in clip space (Sutherland-Hodgman), carrying uvs
    let poly = clip.map((c, i) => ({ c, uv: t.uv ? t.uv[i] : [0, 0] }));
    const inside = q => q.c[2] >= -q.c[3] && q.c[3] > 1e-6;
    const out = [];
    for (let i = 0; i < poly.length; i++) {
      const A = poly[i], B = poly[(i + 1) % poly.length], ia = inside(A), ib = inside(B);
      if (ia) out.push(A);
      if (ia !== ib) { const da = A.c[2] + A.c[3], db = B.c[2] + B.c[3], s = da / (da - db); out.push({ c: A.c.map((v, k) => v + (B.c[k] - v) * s), uv: [A.uv[0] + (B.uv[0] - A.uv[0]) * s, A.uv[1] + (B.uv[1] - A.uv[1]) * s] }); }
    }
    if (out.length < 3) continue;
    const sv = out.map(q => { const iw = 1 / q.c[3]; return [vp[0] + (q.c[0] * iw + 1) / 2 * vp[2], vp[1] + (1 - q.c[1] * iw) / 2 * vp[3], q.c[2] * iw, iw]; });
    // backface (as seen by the camera) detection: VS draws items with culling disabled, so these are visible
    const ax = sv[1][0] - sv[0][0], ay = sv[1][1] - sv[0][1], bx = sv[2][0] - sv[0][0], by = sv[2][1] - sv[0][1];
    // FACES corners are CCW seen from outside (GL front faces). A visually CCW triangle has a NEGATIVE cross product
    // in y-down screen coordinates, so a positive one is a back face.
    const back = (ax * by - ay * bx) > 0;
    let shade = lit; if (back && opts.backTint) shade *= 0.35;
    for (let k = 1; k + 1 < sv.length; k++) rasterTri(cv, [sv[0], sv[k], sv[k + 1]], t.uv ? [out[0].uv, out[k].uv, out[k + 1].uv] : null, t.tex, back && opts.backTint ? [255, 0, 255] : t.col, shade, [vp[0], vp[1], vp[0] + vp[2], vp[1] + vp[3]]);
  }
}

// ------------------------------------------------------------------ GUI slot (RenderItemstackToGui, non-block item)
/**
 * Pixel-space model matrix exactly as VS builds it. posX/posY = slot centre, size = scaled(25.6), GUI scale k.
 * ortho(0,w,h,0): +Y of this matrix goes DOWN the screen, and items (unlike blocks) get no extra RotateX(180).
 */
function guiMatrix(tf, posX, posY, size, k) {
  let m = M.ident();
  m = M.T(m, Math.trunc(posX) - 3, Math.trunc(posY) - 1, 90);
  m = M.T(m, tf.o[0] + tf.t[0] * k, tf.o[1] + tf.t[1] * k, tf.o[2] * size + tf.t[2] * k);
  m = M.S(m, size * tf.s[0], size * tf.s[1], size * tf.s[2]);
  m = M.RX(m, tf.r[0] * D2R); m = M.RY(m, tf.r[1] * D2R); m = M.RZ(m, tf.r[2] * D2R);
  m = M.T(m, -tf.o[0], -tf.o[1], -tf.o[2]);
  return m;
}
function renderGui(cv, tris, tfJson, x0, y0, k = 4) {
  const tf = normTf(tfJson, 'gui');
  const slot = 48 * k, size = 25.6 * k;
  cv.rect(x0, y0, x0 + slot, y0 + slot, [72, 66, 58]); cv.frame(x0, y0, x0 + slot - 1, y0 + slot - 1, [150, 140, 120]);
  const m = guiMatrix(tf, x0 + slot / 2, y0 + slot / 2, size, k);
  // pixel coords already; depth: larger z = nearer -> use -z; w = 1
  const vp = [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1];
  // emulate with a fake "clip": x_ndc = 2x/W - 1 etc. Simpler: custom path
  for (const t of tris) {
    const sp = t.p.map(p => M.pt(m, p));
    const e1 = [sp[1][0] - sp[0][0], sp[1][1] - sp[0][1], sp[1][2] - sp[0][2]], e2 = [sp[2][0] - sp[0][0], sp[2][1] - sp[0][1], sp[2][2] - sp[0][2]];
    let n = [e1[1] * e2[2] - e1[2] * e2[1], e1[2] * e2[0] - e1[0] * e2[2], e1[0] * e2[1] - e1[1] * e2[0]]; const nl = Math.hypot(...n) || 1; n = n.map(q => q / nl);
    // screen space: x right, y down, z toward viewer. light from top-left-front
    const L = [-0.3, -0.6, 0.75], ll = Math.hypot(...L);
    const lit = 0.5 + 0.5 * Math.abs((n[0] * L[0] + n[1] * L[1] + n[2] * L[2]) / ll);
    rasterTri(cv, sp.map(p => [p[0], p[1], -p[2], 1]), t.uv, t.tex, t.col, lit, [x0, y0, x0 + slot, y0 + slot]);
  }
  void vp;
}

// ------------------------------------------------------------------ seraph animator (ClientAnimator.calculateMatrices, animVersion 0)
let seraphCache = null;
function seraph() {
  if (seraphCache) return seraphCache;
  const shape = loadShape('entity/humanoid/seraph-faceless');
  const player = readJsonLoose(path.join(VS, 'assets/game/entities/humanoid/player.json'));
  // The mod's own JSON patches on the player shape / entity (third-person gun poses, patches/player-tppose.json) apply on load
  // in game (ModJsonPatchLoader), so the emulator applies them too. Set VSEMU_NO_PATCHES=1 for the pure vanilla seraph.
  if (!process.env.VSEMU_NO_PATCHES) applyModPatches({ 'game:shapes/entity/humanoid/seraph-faceless.json': shape, 'game:entities/humanoid/player.json': player });
  const metaByCode = {}; for (const a of player.client.animations) metaByCode[a.code] = a;
  const animByCode = {}; for (const a of shape.animations || []) animByCode[a.code] = a;
  return seraphCache = { shape, metaByCode, animByCode, eyeHeight: player.eyeHeight || 1.7 };
}
/** Minimal ModJsonPatchLoader: "add" / "addEach" / "replace" ops with JSON-pointer paths ("-" appends) on the given targets. */
function applyModPatches(targets) {
  const dir = path.join(ROOT, 'assets/outdoorpower/patches');
  if (!fs.existsSync(dir)) return;
  for (const f of fs.readdirSync(dir).filter(n => n.endsWith('.json')).sort()) {
    let ops; try { ops = readJsonLoose(path.join(dir, f)); } catch (e) { continue; }
    if (!Array.isArray(ops)) continue;
    for (const op of ops) {
      const doc = targets[op.file]; if (!doc || !op.path) continue;
      const parts = op.path.split('/').slice(1).map(p => p.replace(/~1/g, '/').replace(/~0/g, '~'));
      let o = doc; for (let i = 0; i < parts.length - 1; i++) { o = o[parts[i]]; if (o == null) break; }
      if (o == null) continue;
      const last = parts[parts.length - 1];
      const put = (v) => { if (Array.isArray(o)) { if (last === '-') o.push(v); else o.splice(+last, 0, v); } else o[last] = v; };
      if (op.op === 'add') put(op.value);
      else if (op.op === 'addEach' && Array.isArray(op.value)) for (const v of op.value) put(v);
      else if (op.op === 'replace') o[last] = op.value;
    }
  }
}
// keyframe value of one element at frame f (VS interpolates per element between the keyframes that contain it, wrapping)
function elemPoseAt(anim, name, f) {
  const kfs = anim.keyframes.filter(k => k.elements && k.elements[name]);
  if (!kfs.length) return null;
  const n = anim.quantityframes || 1;
  let prev = kfs[kfs.length - 1], next = kfs[0];
  for (let i = 0; i < kfs.length; i++) { if (kfs[i].frame <= f) prev = kfs[i]; }
  const pi = kfs.indexOf(prev); next = kfs[(pi + 1) % kfs.length];
  let span = next.frame - prev.frame; if (span <= 0) span += n; let d = f - prev.frame; if (d < 0) d += n;
  const t = span > 0 && next !== prev ? d / span : 0;
  const A = prev.elements[name], B = next.elements[name], L = (k, def = 0) => { const a = A[k] ?? def, b = B[k] ?? a; return a + (b - a) * t; };
  return { rx: L('rotationX'), ry: L('rotationY'), rz: L('rotationZ'), tx: L('offsetX') / 16, ty: L('offsetY') / 16, tz: L('offsetZ') / 16, sx: L('stretchX', 1), sy: L('stretchY', 1), sz: L('stretchZ', 1) };
}
/** Blend running animations for one element exactly like calculateMatrices (weights, Add / Average / AddAverage). */
function blendedPose(name, anims) {
  const S = seraph();
  const entries = anims.map(code0 => {
    // v052-gaps: "code@frame" evaluates a keyframed animation at that frame (default 0)
    const at = String(code0).split('@'), code = at[0], frame = at.length > 1 ? +at[1] : 0;
    const meta = S.metaByCode[code] || { code, animation: code, blendMode: 'Average' };
    const anim = S.animByCode[(meta.animation || code).toLowerCase()] || S.animByCode[meta.animation || code];
    if (!anim) throw new Error('no animation ' + code);
    const ew = (meta.elementWeight || {})[name];
    const weight = ew !== undefined ? ew : (meta.weight ?? 1);
    const mode = (meta.elementBlendMode || {})[name] || meta.blendMode || 'Average';
    return { meta, anim, weight, mode, frame };
  });
  let sum = 0; for (const e of entries) if (e.mode !== 'Add') sum += e.weight * 1; // easing factor 1 (fully eased in)
  const out = { rx: 0, ry: 0, rz: 0, tx: 0, ty: 0, tz: 0, sx: 1, sy: 1, sz: 1 };
  for (const e of entries) {
    const ws = sum / e.weight; let bw;
    if (sum === 0) bw = 1; else bw = Math.min(1, Math.max(0, e.mode === 'Add' ? 1 : 1 / Math.max(e.meta.weightCapFactor || 0, ws)));
    const p = elemPoseAt(e.anim, name, e.frame); if (!p) continue;
    out.rx += p.rx * bw; out.ry += p.ry * bw; out.rz += p.rz * bw; out.tx += p.tx * bw; out.ty += p.ty * bw; out.tz += p.tz * bw;
    out.sx += (p.sx - 1) * bw; out.sy += (p.sy - 1) * bw; out.sz += (p.sz - 1) * bw;
  }
  return out;
}
/** AnimModelMatrix of every seraph element (model space of the entity shape, block units). */
// v052-gaps: offs = { Head: { ry, rz }, ... } degree offsets added to the blended pose (ElementPose.degOffY / degOffZ of the head controller)
function seraphPose(anims, offs) {
  const S = seraph(); const mats = {}; const elems = {};
  const poseOf = (name) => { const p = blendedPose(name, anims), o = offs && offs[name]; if (o) { p.rx += o.rx || 0; p.ry += o.ry || 0; p.rz += o.rz || 0; } return p; };
  (function walk(list, parent) { for (const e of list) { const m = M.mul(parent, elemLocal(e, poseOf(e.name))); mats[e.name] = m; elems[e.name] = e; if (e.children) walk(e.children, m); } })(S.shape.elements, M.ident());
  return { mats, elems };
}
/** Boxes of the arm elements (FP mesh = UpperArmR/L subtrees) as triangles in entity-model space. */
function armTris(pose, names) {
  const tris = [];
  for (const nm of names) {
    const e = pose.elems[nm], m = pose.mats[nm]; if (!e) continue;
    const size = [(e.to[0] - e.from[0]) / 16, (e.to[1] - e.from[1]) / 16, (e.to[2] - e.from[2]) / 16];
    const col = /Lower/.test(nm) ? [214, 170, 140] : [120, 90, 70];
    for (const corners of Object.values(FACES)) {
      const p = corners.map(c => M.pt(m, [c[0] * size[0], c[1] * size[1], c[2] * size[2]]).slice(0, 3));
      tris.push({ p: [p[0], p[1], p[2]], col, name: nm }, { p: [p[0], p[2], p[3]], col, name: nm });
    }
  }
  return tris;
}
const ARM_ELEMS = ['UpperArmR', 'LowerArmR', 'UpperArmL', 'LowerArmL'];
const BODY_ELEMS = ['LowerTorso', 'UpperTorso', 'Neck', 'Head', 'UpperArmR', 'LowerArmR', 'UpperArmL', 'LowerArmL', 'UpperFootL', 'LowerFootL', 'UpperFootR', 'LowerFootR'];

/** EntityPlayerShapeRenderer.loadModelMatrixForPlayer (self). yaw 0 = looking +Z; pitch PI = level. */
function playerModelMat({ fp, yaw = 0, pitch = Math.PI, follow = 0.75 }) {
  const S = seraph();
  let m = M.ident();
  m = M.RX(m, 0);
  m = M.RY(m, yaw + 90 * D2R);
  m = M.RZ(m, 0); // walk pitch
  m = M.RX(m, 0); // swivel
  if (fp) { m = M.T(m, 0, S.eyeHeight, 0); m = M.RZ(m, (pitch - Math.PI) * follow); m = M.T(m, 0, -S.eyeHeight, 0); m = M.T(m, 0, 0 /*fpHandsYOffset*/, 0); }
  m = M.S(m, 1, 1, 1); m = M.T(m, -0.5, 0, -0.5);
  return m;
}
/** EntityShapeRenderer.RenderItem: ItemModelMat = ModelMat * AnimModelMatrix * T(o) S T(ap/16 + t) R(ap.rot + r) T(-o) */
function heldItemMatrix(modelMat, pose, tfJson, hand = 'RightHand') {
  const tf = normTf(tfJson, 'tp');
  const anchor = hand === 'RightHand' ? 'ItemAnchor' : 'ItemAnchorL';
  const e = pose.elems[anchor]; const ap = (e.attachmentpoints || e.attachmentPoints || []).find(a => a.code === hand);
  let m = M.mul(modelMat, pose.mats[anchor]);
  m = M.T(m, tf.o[0], tf.o[1], tf.o[2]);
  m = M.S(m, tf.s[0], tf.s[1], tf.s[2]);
  const n = k => +(ap[k] || 0); // the seraph JSON stores these as strings
  m = M.T(m, n('posX') / 16 + tf.t[0], n('posY') / 16 + tf.t[1], n('posZ') / 16 + tf.t[2]);
  m = M.RXYZ(m, (n('rotationX') + tf.r[0]) * D2R, (n('rotationY') + tf.r[1]) * D2R, (n('rotationZ') + tf.r[2]) * D2R);
  m = M.T(m, -tf.o[0], -tf.o[1], -tf.o[2]);
  return m;
}
// PlayerAnimationManager: in first person an animation "x" is replaced by "x-fp" when that exists.
// CollectibleType default: heldRightReadyAnimation = "helditemready"; heldTpIdleAnimation (obsolete key) -> HeldRightTpIdleAnimation.
function fpAnims(readyAnim, tpIdle) {
  const S = seraph(); const list = ['idle-fp'];
  for (const a of [readyAnim === undefined ? 'helditemready' : readyAnim, tpIdle]) {
    if (!a) continue; const c = S.metaByCode[a + '-fp'] ? a + '-fp' : a; if (!list.includes(c)) list.push(c);
  }
  return list;
}
function tpAnims(readyAnim, tpIdle) {
  const list = ['idle'];
  for (const a of [readyAnim === undefined ? 'helditemready' : readyAnim, tpIdle]) if (a && !list.includes(a)) list.push(a);
  return list;
}
/** First-person view: camera at the eye looking +Z (Camera.lookatFp), hand FOV 75 (fpHandsFoV), 16:9. */
function renderFp(cv, tris, tfJson, { readyAnim, tpIdle, vp, arms = true, fovDeg = 75, viewModelOffset } = {}) {
  vp = vp || [0, 0, cv.w, cv.h];
  const S = seraph();
  const pose = seraphPose(fpAnims(readyAnim, tpIdle));
  const mm = playerModelMat({ fp: true });
  const near = Math.min(0.1, Math.max(0.025, 0.1 - 70 / 90 / 25));
  const proj = M.perspective(fovDeg * D2R, vp[2] / vp[3], near, 1000);
  const view = M.lookAt([0, S.eyeHeight, 0], [0, S.eyeHeight, 1], [0, 1, 0]);
  const VP = M.mul(proj, view);
  // sky/ground backdrop
  for (let y = vp[1]; y < vp[1] + vp[3]; y++) { const c = y < vp[1] + vp[3] / 2 ? [120, 160, 210] : [96, 120, 70]; for (let x = vp[0]; x < vp[0] + vp[2]; x++) cv.px(x, y, c); }
  for (let i = vp[1]; i < vp[1] + vp[3]; i++) { cv.z.fill(Infinity, i * cv.w + vp[0], i * cv.w + vp[0] + vp[2]); }
  if (arms) drawMesh(cv, armTris(pose, ARM_ELEMS), mm, VP, { viewport: vp });
  let tf = tfJson; if (viewModelOffset) tf = viewModelOffset(tfJson);
  drawMesh(cv, tris, heldItemMatrix(mm, pose, tf), VP, { viewport: vp, backTint: true });
  // crosshair
  const cx = vp[0] + vp[2] / 2 | 0, cy = vp[1] + vp[3] / 2 | 0; for (let d = -6; d <= 6; d++) { cv.px(cx + d, cy, [255, 255, 255]); cv.px(cx, cy + d, [255, 255, 255]); }
}
/** Third person: whole seraph (boxes) with the TP held animation, camera to the front-right. */
function renderTp(cv, tris, tfJson, { readyAnim, tpIdle, vp, camPos = [-2.2, 1.6, 2.6], target = [0, 1.0, 0] } = {}) {
  vp = vp || [0, 0, cv.w, cv.h];
  const pose = seraphPose(tpAnims(readyAnim, tpIdle));
  const mm = playerModelMat({ fp: false });
  const proj = M.perspective(50 * D2R, vp[2] / vp[3], 0.05, 1000);
  const VP = M.mul(proj, M.lookAt(camPos, target, [0, 1, 0]));
  for (let y = vp[1]; y < vp[1] + vp[3]; y++) for (let x = vp[0]; x < vp[0] + vp[2]; x++) cv.px(x, y, [150, 170, 190]);
  for (let i = vp[1]; i < vp[1] + vp[3]; i++) cv.z.fill(Infinity, i * cv.w + vp[0], i * cv.w + vp[0] + vp[2]);
  // floor grid
  const floor = []; for (let gx = -2; gx < 2; gx++) for (let gz = -2; gz < 2; gz++) { const c = (gx + gz) & 1 ? [110, 130, 90] : [100, 120, 82]; floor.push({ p: [[gx, 0, gz], [gx + 1, 0, gz], [gx + 1, 0, gz + 1]], col: c }, { p: [[gx, 0, gz], [gx + 1, 0, gz + 1], [gx, 0, gz + 1]], col: c }); }
  drawMesh(cv, floor, M.ident(), VP, { viewport: vp, ambient: 1 });
  drawMesh(cv, armTris(pose, BODY_ELEMS), mm, VP, { viewport: vp });
  drawMesh(cv, tris, heldItemMatrix(mm, pose, tfJson), VP, { viewport: vp, backTint: true });
}
/** Dropped item on the ground (EntityItemRenderer.LoadModelMatrix), seen from a standing player 2 blocks away. */
function renderGround(cv, tris, tfJson, { vp } = {}) {
  vp = vp || [0, 0, cv.w, cv.h];
  const tf = normTf(tfJson, 'ground');
  let m = M.T(M.ident(), tf.t[0], tf.t[1], tf.t[2]);
  m = M.S(m, 0.2 * tf.s[0], 0.2 * tf.s[1], 0.2 * tf.s[2]);
  m = M.RY(m, tf.r[1] * D2R); m = M.RZ(m, tf.r[2] * D2R); m = M.RX(m, tf.r[0] * D2R);
  m = M.T(m, -tf.o[0], -tf.o[1], -tf.o[2]);
  const proj = M.perspective(50 * D2R, vp[2] / vp[3], 0.05, 1000);
  const VP = M.mul(proj, M.lookAt([-1.1, 1.3, -1.3], [0, 0.05, 0], [0, 1, 0]));
  for (let y = vp[1]; y < vp[1] + vp[3]; y++) for (let x = vp[0]; x < vp[0] + vp[2]; x++) cv.px(x, y, [150, 170, 190]);
  for (let i = vp[1]; i < vp[1] + vp[3]; i++) cv.z.fill(Infinity, i * cv.w + vp[0], i * cv.w + vp[0] + vp[2]);
  const floor = []; for (let gx = -1; gx < 1; gx++) for (let gz = -1; gz < 1; gz++) { const c = (gx + gz) & 1 ? [110, 130, 90] : [100, 120, 82]; floor.push({ p: [[gx, 0, gz], [gx + 1, 0, gz], [gx + 1, 0, gz + 1]], col: c }, { p: [[gx, 0, gz], [gx + 1, 0, gz + 1], [gx, 0, gz + 1]], col: c }); }
  drawMesh(cv, floor, M.ident(), VP, { viewport: vp, ambient: 1 });
  drawMesh(cv, tris, m, VP, { viewport: vp, backTint: true });
}

// tiny 3x5 font for labels
function text(cv, str, x, y, c = [255, 255, 255], s = 2) {
  const F = { A: '010101111101101', B: '110101110101110', C: '011100100100011', D: '110101101101110', E: '111100110100111', F: '111100110100100', G: '011100101101011', H: '101101111101101', I: '111010010010111', J: '001001001101010', K: '101101110101101', L: '100100100100111', M: '101111111101101', N: '110101101101101', O: '010101101101010', P: '110101110100100', Q: '010101101110011', R: '110101110101101', S: '011100010001110', T: '111010010010010', U: '101101101101111', V: '101101101101010', W: '101101111111101', X: '101101010101101', Y: '101101010010010', Z: '111001010100111', '0': '111101101101111', '1': '010110010010111', '2': '110001010100111', '3': '110001010001110', '4': '101101111001001', '5': '111100110001110', '6': '011100111101111', '7': '111001010010010', '8': '111101111101111', '9': '111101111001110', '.': '000000000000010', '/': '001001010100100', '-': '000000111000000', ':': '000010000010000', ' ': '000000000000000', '(': '010100100100010', ')': '010001001001010', '_': '000000000000111' };
  let cx = x; for (const ch of str) { const g = F[ch.toUpperCase()] || F[' ']; for (let i = 0; i < 15; i++) if (g[i] === '1') for (let dy = 0; dy < s; dy++) for (let dx = 0; dx < s; dx++) cv.px(cx + (i % 3) * s + dx, y + Math.floor(i / 3) * s + dy, c); cx += 4 * s; }
}

module.exports = { M, D2R, decodePng, encodePng, readJsonLoose, findAsset, loadShape, loadTexture, tesselate, bounds, normTf, Canvas, drawMesh, renderGui, renderFp, renderTp, renderGround, seraphPose, playerModelMat, heldItemMatrix, fpAnims, tpAnims, guiMatrix, text, seraph, ROOT, VS };
