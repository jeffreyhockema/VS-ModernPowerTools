"""Shared by the chainsaw, the pole saw and the spare chain: pixel-exact decals, lofted plastic housings, guide bar and chain.

The chain is real link by link: drive links in the middle, tie straps on both sides, left and right cutters with their depth
gauges taking turns. Its pitch is the path length divided by the link count, so it closes without a gap. One set of links is
baked (in the first variant group, on the upper run); all others are copies that share those textures."""
import math

import numpy as np

from vkit import mats as M
from vkit.shape import Part, frame_along, v3
from vkit.skin import skin

CORD = ["CordIn", "CordA", "CordB", "CordOut"]        # how far the starter cord is out: 0, 1/3, 2/3, all the way

P1, P2, AC, DK, WH, BK = 1, 2, 3, 4, 5, 6            # palette slots of painted graphics
S = 10                                               # texels per px on painted plastic

PAINT = M.PAINT.but(density=S, edge=0.15, wear=0.0)
PAINT2 = M.PAINT2.but(density=S, edge=0.15, wear=0.0)
PLASTIC = M.PLASTIC_BLACK.but(density=6, edge=0.22)
SOFT = M.RUBBER.but(name="soft", density=7, edge=0.18, dirt=0.6, color=(38, 38, 42))
MAG = M.CASTALU.but(name="magnesium", color=(104, 106, 111), grain=0.05, edge=0.2, density=6)
STEEL = M.STEEL.but(density=6, wear=0.0)
BOLT = M.STEEL.but(name="bolt", color=(150, 153, 160), density=8, wear=0.0, edge=0.25)


def W(x, y, w=0.0):
    """Point by its distance w from the centre plane (+ = the operator's left)."""
    return np.array([x, y, 8.0 + w])


# ------------------------------------------------------------------ pixel graphics
BIG = {"F": "1111111 1111111 1100000 1100000 1111110 1111110 1100000 1100000 1100000 1100000",
       "A": "0011100 0111110 1110111 1100011 1100011 1111111 1111111 1100011 1100011 1100011",
       "L": "1100000 1100000 1100000 1100000 1100000 1100000 1100000 1100000 1111111 1111111",
       "X": "1100011 1100011 0110110 0111110 0011100 0011100 0111110 0110110 1100011 1100011"}


def word(text, slant=True):
    """Bold 7x10 capitals as a boolean array, optionally slanted by whole pixels."""
    m = np.array([[q == "1" for q in "0".join(BIG[ch].split()[r] for ch in text)] for r in range(10)])
    if not slant:
        return m
    out = np.zeros((10, m.shape[1] + 3), bool)
    for r in range(10):
        k = (9 - r) // 3
        out[r, k:k + m.shape[1]] = m[r]
    return out


def small(text):
    """3x5 capitals."""
    return M.text_mask(text)


def art(*rows):
    """Pixel art: digits are palette slots, '.' is left out."""
    return np.array([[0 if q == "." else int(q) for q in r] for r in rows])


def facing(out, up=(0, 1, 0)):
    """Axes (right, up, out) of a surface seen from outside."""
    o = v3(out) / np.linalg.norm(out)
    r = np.cross(v3(up) if abs(v3(up) @ o) < .99 * np.linalg.norm(up) else v3((0, 0, 1)), o)
    r /= np.linalg.norm(r)
    return np.stack([r, np.cross(o, r), o], 1)


def decal(g, c, out, img, px, mat=None, up=(0, 1, 0), slot=P2, color=None, lift=0.03, name="decal"):
    """Pixel art laid on a surface at c: one texel per pixel, so always crisp. img: bool array (drawn in `slot`, or in the
    fixed `color` from the base sheet) or an int array of palette slots, 0 = cut out."""
    img = np.asarray(img)
    h, w = img.shape
    R = facing(out, up)

    def look(ctx):
        i = np.clip((ctx.st[:, 1] / px).astype(int), 0, h - 1)
        j = np.clip((ctx.st[:, 0] / px).astype(int), 0, w - 1)
        return img[i, j]
    kw = dict(density=1 / px, edge=0.0, wear=0.0, alpha=lambda q: look(q) > 0)
    if color is not None:
        m = M.WHITE.but(name="ink", color=color, grain=0.02, mottle=0.02, **kw)
    else:
        m = (mat or M.PAINT).but(name="decal", graphics=(lambda q: np.where(look(q) > 0, slot, 0)) if img.dtype == bool else look, grain=0.01, **kw)
    p = Part(g._name(name), v3(c) + R[:, 2] * (lift - 0.02), (w * px / 2, h * px / 2, 0.02), R, m, skip=("north", "east", "west", "up", "down"))
    p.occ = [((0, 0, -0.01), (0.001, 0.001, 0.001))]
    return g._add([p], False)


def on_facet(g, p, img, px, dx=0.0, dy=0.0, back=False, **kw):
    """decal() lying exactly in a skin facet p (a part returned by loft / dome), moved by dx, dy in its plane. back: on its inside."""
    n = p.R[:, 1] * (-1 if back else 1)
    up = np.array([0, 1.0, 0]) if abs(n[1]) < .9 else np.array([0, 0, 1.0])
    R = facing(n, up)
    return decal(g, p.c + n * p.h[1] + R[:, 0] * dx + R[:, 1] * dy, n, img, px, up=up, **kw)


def pick(*rules, default=0):
    """Graphics from masks f(ctx); later rules win."""
    def f(c):
        out = np.full(len(c.P), default)
        for mask, slot in rules:
            out[np.asarray(mask(c))] = slot
        return out
    return f


def band(a, b):
    """f(ctx): signed distance above the side-view line a -> b."""
    d = np.array([b[0] - a[0], b[1] - a[1]], float)
    d /= np.linalg.norm(d)
    return lambda c: (c.P[:, 1] - a[1]) * d[0] - (c.P[:, 0] - a[0]) * d[1]


# ------------------------------------------------------------------ housings
def loft(g, rows, mat, centre, closed=False, leave=(), front=True, rear=True, **kw):
    """Skin over cross-sections. rows: lists of points (same number in each); leave: facets (row, column) left open."""
    n = len(rows[0])
    V = [p for r in rows for p in r]
    F = []
    for r in range(len(rows) - 1):
        for c in range(n if closed else n - 1):
            if (r, c) not in leave:
                d = (c + 1) % n
                F.append((r * n + c, r * n + d, (r + 1) * n + d, (r + 1) * n + c))
    if front:
        F.append(tuple(range(n)))
    if rear:
        F.append(tuple(range((len(rows) - 1) * n, len(rows) * n)))
    ce = v3(centre)
    return skin(g, V, F, mat, out=lambda c: c - ce, **kw)


def dome(g, outline, w0, w1, inset, mat, mid=None, leave=(), face=True, **kw):
    """A side cover: the outline [(x, y)] at distance w0 from the centre plane, shrunk by inset at w1 (the outer face).
    leave: bevel facets left open (index of the outline edge)."""
    o = np.array(outline, float)
    n = len(o)
    area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(o, np.roll(o, -1, 0)))
    ins = []
    for k in range(n):                                # inset corner: both neighbouring edges moved inwards
        p, q, r = o[k - 1], o[k], o[(k + 1) % n]
        L = []
        for a, b, e in ((p, q, (k - 1) % n), (q, r, k)):
            d = (b - a) / np.linalg.norm(b - a)
            m = np.array([-d[1], d[0]]) * (1 if area > 0 else -1)
            L.append((m, m @ a + (0.0 if e in leave else inset)))
        ins.append(np.linalg.solve(np.array([L[0][0], L[1][0]]), [L[0][1], L[1][1]]))
    V = [W(x, y, w0) for x, y in o] + [W(x, y, w1) for x, y in ins]
    F = [(k, (k + 1) % n, n + (k + 1) % n, n + k) for k in range(n) if k not in leave]
    if face:
        F.append(tuple(range(n, 2 * n)))
    c = v3([*o.mean(0), 8 + w0 * 2 - w1])
    skin(g, V, F, mat, out=lambda q: q - c, **kw)
    return np.array(ins)


def ribs(a, b, period=.34):
    """Grip rings round a straight handle section a -> b."""
    a, d = v3(a), (v3(b) - v3(a)) / np.linalg.norm(v3(b) - v3(a))
    return SOFT.but(name="ribs", pattern=lambda c: np.where((((c.P - a) @ d) / period) % 1 < .38, .62, 1.18) if abs(c.n @ d) < .5 else np.ones(len(c.P)))


def hexnut(g, c, axis, r, h, mat=BOLT, washer=True, stud=True):
    """Nut on its washer; axis points outwards."""
    a = v3(axis) / np.linalg.norm(axis)
    c = v3(c)
    if washer:
        g.cyl(c + a * .05, a, r * 1.45, .1, mat.but(name="washer", color=(120, 123, 130)), sides=8, name="washer")
    R = frame_along(a)
    from vkit.shape import rot
    for k in range(3):
        g._add([Part(g._name("nut"), c + a * (h / 2 + .05), (h / 2 - .008 * k, r * .866, r * .5), R @ rot(60 * k, 0, 0), mat, skip=("north", "south"))], False)
    if stud:
        g.cyl(c + a * (h + .12), a, r * .42, .2, mat.but(name="stud", color=(104, 106, 112)), sides=8, name="stud")


def screw(g, c, axis, r=.17, mat=BOLT):
    """Socket-head screw: a small drum with a dark hexagon."""
    a = v3(axis) / np.linalg.norm(axis)
    m = mat.but(name="screwcap", density=14, pattern=lambda q: np.where(np.hypot(q.st[:, 0] - q.size[0] / 2, q.st[:, 1] - q.size[1] / 2) < r * .5, .3, 1.0))
    g.beam(v3(c) - a * .02, v3(c) + a * .14, r * 1.7, r * 1.7, mat, face_mats={"east": m}, skip=("west",), name="screw")


def cap(g, c, axis, r, h, label=None, mat=PLASTIC, bar=AC):
    """Tank cap: knurled drum with the raised slotted bar a hand or the scrench turns."""
    a = v3(axis) / np.linalg.norm(axis)
    c = v3(c)
    kn = mat.but(name="capknurl", density=12, pattern=lambda q: np.where((np.arctan2(q.P[:, 1] - c[1], q.P[:, 0] - c[0]) / (2 * math.pi) * 22) % 1 < .45, .6, 1.2) if abs(q.n @ a) < .5 else np.ones(len(q.P)))
    g.cyl(c + a * h / 2, a, r, h, kn, cap=mat, sides=12, name="cap")
    g.cyl(c + a * (h + .02), a, r * .72, .08, mat.but(name="capdish", color=(26, 26, 29)), sides=8, name="capdish")
    u = facing(a)
    for s in (-1, 1):                                 # the grip bar, split by its slot
        q = c + a * (h + .12) + u[:, 0] * s * r * .40
        g.beam(q - u[:, 0] * r * .30, q + u[:, 0] * r * .30, r * .42, .22, M.ACCENT.but(name="capbar", density=10, wear=0, paint="primary"), up=a, name="capbar")


def settle(v, *names):
    """Makes every second segment of the named bent bars a hair slimmer, so that overlapping elbows do not flicker."""
    n = {}
    for g in v.groups():
        for p in g.parts:
            k = p.name.split("_")[0]
            if k in names and p.src is None:
                n[k] = n.get(k, 0) + 1
                if n[k] % 2 == 0:
                    p.h = p.h - np.array([0, .01, .01])


# ------------------------------------------------------------------ chain and bar
DRIVE = M.STEEL.but(name="drive", color=(92, 94, 100), density=14, edge=0.2, wear=0.0, pattern=None)


def _strap(c):
    """Side plate with its two rivets, waisted between them."""
    s, t = c.st[:, 0], c.st[:, 1]
    w, h = c.size
    m = np.ones(len(s))
    if 1.5 < w / h < 3:                                # the flat sides, at any scale
        k = h / STRAP_H
        for x in (STRAP_E * k, w - STRAP_E * k):
            d = np.hypot(s - x, t - h / 2) / k
            m = np.where(d < .15, .55, m)
            m = np.where(d < .105, 1.5, m)
    return m


STRAP_H, STRAP_E = .40, .15
TIE = M.STEEL.but(name="tie", color=(132, 135, 142), density=20, edge=0.10, wear=0.0, pattern=_strap)
CUTTER = M.CHROME.but(name="cutter", color=(204, 208, 216), density=14, edge=0.12, pattern=None, reflect="medium")
GAUGE = M.STEEL.but(name="gauge", color=(150, 152, 158), density=14, edge=0.25, wear=0.0, pattern=None)


class Loop:
    """Closed path round the bar: two straights and two half circles. y: centre height, r: radius of the rivet line,
    x0 < x1: centres of the half circles. Arc length s starts at the rear top and runs forward (the way the chain runs)."""

    def __init__(self, x0, x1, y, z, r):
        self.x0, self.x1, self.y, self.z, self.r = x0, x1, y, z, r
        self.L = x1 - x0
        self.length = 2 * self.L + 2 * math.pi * r

    def at(self, s):
        s %= self.length
        L, r = self.L, self.r
        if s < L:
            return np.array([self.x1 - s, self.y + r, self.z])
        s -= L
        if s < math.pi * r:
            a = s / r
            return np.array([self.x0 - r * math.sin(a), self.y + r * math.cos(a), self.z])
        s -= math.pi * r
        if s < L:
            return np.array([self.x0 + s, self.y - r, self.z])
        a = (s - L) / r
        return np.array([self.x1 + r * math.sin(a), self.y - r * math.cos(a), self.z])


class Frame:
    """Link axes between two rivets: x back (against the run), y out from the bar, z across."""

    def __init__(self, a, b):
        x = (a - b) / np.linalg.norm(a - b)
        z = np.array([0, 0, 1.0])
        self.c, self.R = (a + b) / 2, np.stack([x, np.cross(z, x), z], 1)


def link_parts(g, kind, fr, p, k=1.0):
    """The boxes of one link. kind: 'drive', 'tie', 'L', 'R'. Link axes: x backwards, y outwards, z to the left."""
    out = []

    def b(x, y, z, mat, name, rz=0.0, skip=()):
        from vkit.shape import rot
        lo, hi = np.array([x[0], y[0], z[0]]) * k, np.array([x[1], y[1], z[1]]) * k
        out.append(Part(g._name(name), fr.c + fr.R @ ((lo + hi) / 2), (hi - lo) / 2, fr.R @ rot(0, 0, rz), mat, skip=skip))
    h, e, p = STRAP_H / 2, STRAP_E, p / k
    X = (-p / 2 - e, p / 2 + e)
    if kind == "drive":
        b((-p / 2 - .10, p / 2 + .10), (-.26, .14), (-.12, .12), DRIVE, "drive", skip=("down",))
    elif kind == "tie":
        for s in (-1, 1):
            z = sorted((s * .14, s * .27))
            b(X, (-h, h), z, TIE, "tie")
    else:
        s = 1 if kind == "L" else -1
        z = sorted((-s * .14, -s * .27))
        b(X, (-h, h), z, TIE, "tie")
        z = sorted((s * .14, s * .28))
        b(X, (-h, h), z, TIE, "tie")
        z = sorted((s * .145, s * .285))
        b((-.10, p / 2 + e + .05), (h - .08, .40), z, CUTTER, "cutside", skip=("down",))              # upright of the tooth
        z = sorted((-s * .13, s * .32))
        b((-.19, p / 2 + e + .07), (.355, .465), z, CUTTER, "cuttop", rz=-6)                          # top plate, falling to the rear
        z = sorted((s * .13, s * .275))
        b((-p / 2 - e + .02, -p / 2 + .14), (h - .08, .37), z, GAUGE, "gauge", rz=12, skip=("down",))  # depth gauge
    return out


def chain(v, names, loop, links, visible=lambda c: True, pivot=(0, 0, 0)):
    """Four phases of the chain in the root groups `names`; links: total number, a multiple of 8 (tie, drive, cutter, drive
    with left and right cutters in turn). Returns (pitch, number of boxes of one phase)."""
    assert links % 8 == 0
    p = loop.length / links
    kinds = ["L", "drive", "tie", "drive", "R", "drive", "tie", "drive"]
    proto = {}
    count = 0
    groups = [v.group(n, pivot) for n in names]
    start = int(loop.L * .62 / p / 8) * 8              # prototypes on the upper run, in the open
    for f, g in enumerate(groups):
        shift = f * p                                  # a quarter of the cutter spacing (4 links)
        for n in range(links):
            k = (start + n) % links
            fr = Frame(loop.at((k) * p + shift), loop.at((k + 1) * p + shift))
            if not visible(fr.c):
                continue
            kind = kinds[k % 8]
            if kind not in proto:
                parts = link_parts(g, kind, fr, p)
                proto[kind] = (fr, parts)
                g.parts += parts
            else:
                f0, src = proto[kind]
                D = fr.R @ f0.R.T
                for q0 in src:
                    q = q0.copy(g._name(q0.name))
                    q.c, q.R = fr.c + D @ (q0.c - f0.c), D @ q0.R
                    g.parts.append(q)
        if f == 0:
            count = len(g.parts)
    return p, count


def guide_bar(g, x0, x1, y, z, r, th=.34, texts=(), nose_rivets=True):
    """Bar from its nose centre x0 to x1 (inside the clutch cover), half height r, thickness th. texts: [(x, dy, text, px)]"""
    def face(c):
        x, t = c.P[:, 0], np.abs(c.P[:, 1] - y)
        q = c.P.copy()
        q[:, 0] *= .07
        m = 1 + .16 * (M.vnoise(q, .22, 5) - .5)
        m = np.where(t > r - .20, m * 1.13, m)                                                      # hardened, polished rails
        m = np.where(np.abs(t - (r - .22)) < .05, m * .72, m)
        d = np.hypot(x - x0, c.P[:, 1] - y)
        if nose_rivets:
            m = np.where((np.abs(d - r * .78) < .035) & (x < x0 + .5), m * .62, m)                   # nose sprocket seam
            for a in (45, 135, 225, 315):
                e = np.hypot(x - x0 - r * .48 * math.cos(math.radians(a)), c.P[:, 1] - y - r * .48 * math.sin(math.radians(a)))
                m = np.where(e < .13, .6, m)
                m = np.where(e < .085, 1.3, m)
            m = np.where(d < .17, .45, m)
        return m
    mat = M.STEEL.but(name="bar", color=(176, 180, 187), density=16, edge=.0, wear=0, mottle=.02, grain=.015, pattern=face)
    cut = mat.but(alpha=lambda c: (c.P[:, 0] > x0) | (np.hypot(c.P[:, 0] - x0, c.P[:, 1] - y) < r) if abs(c.n[2]) > .5 else c.P[:, 0] > x0 - .05)
    lo, hi = (x0 - r, y - r, z - th / 2), (x1, y + r, z + th / 2)
    p = g.box(lo, hi, cut, name="bar", skip=("west", "east"))[0]
    L = (x1 - x0 + r) / 2
    p.occ = [((r / 2, 0, 0), (L - r / 2, r, th / 2)), ((-L + r * .6, 0, 0), (r * .5, r * .75, th / 2))]
    g.cyl((x0, y, z), "z", r - .05, th - .05, mat.but(name="barnose", color=(70, 72, 78), pattern=None), sides=12, name="nosecore", caps=False)


def etch(g, x, y, z, th, text, px, color=(58, 60, 68), big=False):
    """Laser-etched lettering on both faces of the bar."""
    m = word(text) if big else small(text)
    for s in (-1, 1):
        decal(g, (x, y, z + s * th / 2), (0, 0, s), m, px, color=color, lift=.02, name="etch")
