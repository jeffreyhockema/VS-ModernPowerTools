"""Shared by the string trimmer and the brush cutter: lofted housings, crisp decals, the parts of the small two-stroke powerhead,
the aluminium shaft, the tilted cutting head's axes and the motion blur.

Frames of reference
    shaft axes   W = shaft_axes(y): W(x, up, left) -> world point; the shaft's centre line is up = left = 0
    head axes    Head(centre): H(f, u, w) -> world point; u along the spin axis, f forward in the cutting plane, w to the left.
                 The machine is carried with the shaft sloping TILT degrees down towards the front; the spin axis leans the same
                 angle the other way, so that the cutting plane is level in use."""
import math

import numpy as np

from vkit import mats as M
from vkit.shape import Part, frame_along, rot, v3
from vkit.skin import skin

TILT = 35.0
P1, P2, AC, DK, WH, BK = 1, 2, 3, 4, 5, 6           # graphics slots


def shaft_axes(y):
    return lambda x, up=0.0, left=0.0: np.array([x, y + up, 8.0 + left])


class Head:
    def __init__(self, centre, tilt=TILT):
        a = math.radians(tilt)
        self.o = v3(centre)
        self.U, self.F, self.Z = np.array([math.sin(a), math.cos(a), 0]), np.array([-math.cos(a), math.sin(a), 0]), np.array([0, 0, 1.0])

    def __call__(self, f=0.0, u=0.0, w=0.0):
        return self.o + f * self.F + u * self.U + w * self.Z

    def polar(self, r, deg, u=0.0):
        """Point at radius r, deg degrees from straight ahead towards the left."""
        a = math.radians(deg)
        return self(r * math.cos(a), u, r * math.sin(a))

    def local(self, P):
        q = P - self.o
        return q @ self.F, q @ self.U, q @ self.Z

    def box(self, g, f, u, w, mat, **kw):
        return g.beam(self(f[0], sum(u) / 2, sum(w) / 2), self(f[1], sum(u) / 2, sum(w) / 2), w[1] - w[0], u[1] - u[0], mat, up=self.U, **kw)

    def turned(self, g, parts, deg, tag="t"):
        """Copies of parts turned by deg about the spin axis, sharing their textures."""
        R = frame_along(self.U)
        R = R @ rot(deg, 0, 0) @ R.T
        out = []
        for p in parts:
            q = p.copy(p.name + tag)
            q.c = self.o + R @ (p.c - self.o)
            q.R = R @ p.R
            out.append(q)
        g.parts += out
        return out


# ------------------------------------------------------------------ housings
def loft(g, secs, mat, closed=True, caps=(True, True), **kw):
    """Skin over a row of sections (lists of the same number of points, in order round the outline). closed: the outline runs
    all the way round; otherwise it is open between its last and first point (a cowl that is open below)."""
    secs = [np.array([v3(p) for p in s]) for s in secs]
    n, m = len(secs[0]), len(secs)
    V = np.concatenate(secs)
    faces = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(m - 1) for j in range(n if closed else n - 1)]
    cen = np.array([s.mean(0) for s in secs])
    if caps[0]:
        faces.append(tuple(range(n)))
    if caps[1]:
        faces.append(tuple((m - 1) * n + j for j in range(n)))

    def out(c):
        for k, i, on in ((0, 1, caps[0]), (m - 1, m - 2, caps[1])):
            if on and np.linalg.norm(c - cen[k]) < 0.12 * np.linalg.norm(secs[k][0] - cen[k]) + 0.02:
                return cen[k] - cen[i]
        best = None
        for a, b in zip(cen[:-1], cen[1:]):
            t = np.clip((c - a) @ (b - a) / ((b - a) @ (b - a)), 0, 1)
            q = c - (a + t * (b - a))
            if best is None or q @ q < best @ best:
                best = q
        return best
    return skin(g, V, faces, mat, out=out, **kw)


def bent(g, pts, w, mat, sym=False, **kw):
    """Group.path, with every second piece a hair slimmer, so that the sides of neighbouring pieces never share a plane."""
    ps = g.path(pts, w, mat, **kw)
    n = len(ps) // (len(pts) - 1)
    for i, q in enumerate(ps):
        if i // n % 2:
            q.h[1:] -= .012
    if sym:
        g.parts += [q.mirrored(q.name + "M") for q in ps]
    return ps


def ngon(W, x, r, n=8, up=0.0, left=0.0, sy=1.0):
    """Section across the shaft: regular n-gon of outer radius r with flats on top and at the sides."""
    return [W(x, up + sy * r * math.cos(2 * math.pi * (k + .5) / n), left + r * math.sin(2 * math.pi * (k + .5) / n)) for k in range(n)]


def chamfer(a0, a1, b0, b1, c):
    """Corners (a, b) of a rectangle with cut corners."""
    return [(a0 + c, b0), (a1 - c, b0), (a1, b0 + c), (a1, b1 - c), (a1 - c, b1), (a0 + c, b1), (a0, b1 - c), (a0, b0 + c)]


def bolt(g, c, axis, r=.24, length=.3, mat=None, sym=False):
    """Socket head screw."""
    mat = mat or M.STEEL
    cap = mat.but(name="bolthead", density=9, edge=.1, pattern=lambda q: np.where(np.linalg.norm(q.P - q.P.mean(0), axis=1) < r * .48, .35, 1.08))
    if r < .21:
        a = v3({"x": (1, 0, 0), "y": (0, 1, 0), "z": (0, 0, 1)}[axis] if isinstance(axis, str) else axis)
        a = a / np.linalg.norm(a) * length / 2
        return g.beam(v3(c) - a, v3(c) + a, 1.8 * r, 1.8 * r, mat, face_mats={"east": cap, "west": cap}, name="bolt", sym=sym)
    return g.cyl(c, axis, r, length, mat, cap=cap, sides=6, name="bolt", sym=sym)


# ------------------------------------------------------------------ crisp decals: one texel per bitmap pixel
BIG = {"F": "1111111 1111111 1100000 1100000 1111110 1111110 1100000 1100000 1100000 1100000",
       "A": "0011100 0111110 1110111 1100011 1100011 1111111 1111111 1100011 1100011 1100011",
       "L": "1100000 1100000 1100000 1100000 1100000 1100000 1100000 1100000 1111111 1111111",
       "X": "1100011 1100011 0110110 0111110 0011100 0011100 0111110 0110110 1100011 1100011",
       "T": "1111111 1111111 0011100 0011100 0011100 0011100 0011100 0011100 0011100 0011100",
       "B": "1111110 1111111 1100011 1100011 1111110 1111110 1100011 1100011 1111111 1111110",
       "2": "0111110 1111111 1100011 0000011 0000111 0001110 0011100 0111000 1111111 1111111",
       "4": "0001110 0011110 0011110 0110110 0110110 1100110 1111111 1111111 0000110 0000110",
       "5": "1111111 1111111 1100000 1111110 1111111 0000011 0000011 1100011 1111111 0111110"}


def word(text):
    return np.array([[q == "1" for q in "0".join(BIG[ch].split()[r] for ch in text)] for r in range(10)])


def slanted(m, every=3):
    """Italic: rows shifted by one pixel every few rows."""
    h, w = m.shape
    s = [(h - 1 - i) // every for i in range(h)]
    out = np.zeros((h, w + max(s)), bool)
    for i in range(h):
        out[i, s[i]:s[i] + w] = m[i]
    return out


def decal(g, bitmap, at, right, down, px, mat, lift=.045, name="decal"):
    """Lays a bitmap on a surface: bool array -> mat shows where True; int array -> graphics slots of a painted mat, -1 = clear;
    float (h, w, 3) array -> colours, NaN = clear. at = centre on the surface; px = size of one bitmap pixel."""
    b = np.asarray(bitmap)
    r, d = v3(right) / np.linalg.norm(right), v3(down)
    d = d - (d @ r) * r
    d /= np.linalg.norm(d)
    n = np.cross(d, r)
    h, w = b.shape[:2]

    def idx(c):
        return np.clip((c.st[:, 1] / px).astype(int), 0, h - 1), np.clip((c.st[:, 0] / px).astype(int), 0, w - 1)
    kw = dict(name="decal", density=1 / px, edge=0.0, wear=0.0, asym=True, dirt=.2, grain=.02)
    if b.dtype == bool:
        m = mat.but(alpha=lambda c: b[idx(c)], **kw)
    elif b.ndim == 2:
        m = mat.but(alpha=lambda c: b[idx(c)] >= 0, graphics=lambda c: np.maximum(b[idx(c)], 0), **kw)
    else:
        m = mat.but(alpha=lambda c: ~np.isnan(b[idx(c)][:, 0]), pattern=lambda c: np.nan_to_num(b[idx(c)]), **kw)
    p = Part(g._name(name), v3(at) + n * (lift - .01), (w * px / 2, .01, h * px / 2), np.stack([r, n, d], 1), m, skip=("north", "south", "east", "west", "down"))
    p.occ = [((0, 0, 0), (.001, .001, .001))]
    g.parts.append(p)
    return p


def art(rows, colors):
    """Picture from strings; colors {char: (r, g, b)}, anything else is clear."""
    w = max(map(len, rows))
    return np.array([[colors.get(ch, (np.nan,) * 3) for ch in r.ljust(w)] for r in rows], float)


_K, _Y, _W, _R = (26, 26, 28), (246, 200, 24), (238, 238, 232), (206, 34, 28)


def _warning():
    """Safety yellow: triangle with exclamation mark, the word, lines of small print."""
    out = np.full((15, 43, 3), _Y, float)
    tri = ["......K......", ".....KKK.....", ".....KYK.....", "....KKYKK....", "....KYYYK....", "...KKYKYKK...", "...KYYKYYK...",
           "..KKYYKYYKK..", "..KYYYKYYYK..", ".KKYYYYYYYKK.", ".KYYYYKYYYYK.", "KKYYYYYYYYYKK", "KKKKKKKKKKKKK"]
    for i, r in enumerate(tri):
        for j, ch in enumerate(r):
            if ch == "K":
                out[1 + i, 1 + j] = _K
    m = M.text_mask("WARNING")[:, :27]
    out[2:7, 15:42][m] = _K
    for i, w in ((9, 26), (11, 22), (13, 25)):
        out[i, 15:15 + w] = _K
        out[i, 15 + w // 3] = out[i, 15 + 2 * w // 3] = _Y
    return out


WARNING = _warning()
DISTANCE = art([                                       # bystanders 15 m away
    "WWWWWWWWWWWWWWWWWWWWWWW",
    "WWWKKWWWWWWWWWWWWWKKWWW",
    "WWWKKWWWRWWWWWRWWWKKWWW",
    "WWKKKKWRRWWWWWRRWKKKKWW",
    "WWKKKKRRRRRRRRRRRKKKKWW",
    "WWKKKKWRRWWWWWRRWKKKKWW",
    "WWWKKWWWRWWWWWRWWWKKWWW",
    "WWWKKWWWWWWWWWWWWWKKWWW",
    "WWWKKWWKKWKKKWWWWWKKWWW",
    "WWWWWWWWKWKWWWWWWWWWWWW",
    "WWWWWWWWKWKKKWKKKWWWWWW",
    "WWWWWWWWKWWWKWKKKWWWWWW",
    "WWWWWWWWKWKKKWKWKWWWWWW",
    "WWWWWWWWWWWWWWWWWWWWWWW"], {"W": _W, "K": _K, "R": _R})
LABEL = M.WHITE.but(name="label", mottle=.02, ao=.6)


# ------------------------------------------------------------------ materials
PAINT = M.PAINT.but(density=8, wear=0.0, edge=.14)


def round_(mat, **kw):
    """For drums and tubes built of slabs: no highlights along the slabs."""
    return mat.but(seamless=True, **kw)


CASE = M.CASTALU.but(name="case", color=(138, 141, 147), grain=.03, mottle=.05, density=5)
DARKCASE = M.CASTALU.but(name="darkcase", color=(84, 87, 94), grain=.05, density=5)
BLACK = M.PLASTIC_BLACK.but(name="black", density=6, mottle=.03, grain=.04)
SHROUD = M.PLASTIC_BLACK.but(name="shroud", color=(52, 53, 58), density=6, grain=.04, edge=.12)
MUFFLER = M.EXHAUST.but(name="muffler", density=6, color=(176, 166, 154), pattern=lambda c: heat(c))
SOOT = M.BLACKMETAL.but(name="soot", color=(24, 22, 22), wear=0)
LINE = M.Mat("line", (255, 122, 20), grain=.04, mottle=0, edge=.12, dirt=.3, density=6)


def heat(c):
    n = M.vnoise(c.P, 2.2, 9)
    k = M.smooth(n, .35, .8)[:, None]
    return np.array([[186., 178, 168]]) * (1 - k) + np.array([[178., 134, 88]]) * k


def tank_mat(level, color, fuel, seam):
    """Milky plastic: the fuel shows through up to the world height `level`; a moulding seam runs round at `seam`."""
    def f(c):
        y = c.P[:, 1]
        wave = level
        col = np.where((y < wave)[:, None], np.array([fuel], float), np.array([color], float))
        col = np.where((np.abs(y - wave) < .09)[:, None], np.array([fuel], float) * .72, col)
        glow = 1 + .10 * M.smooth(np.abs(c.n[1]) * np.ones(len(y)), .2, 1) - .16 * (np.abs(y - seam) < .07) + .10 * ((y > seam + .07) & (y < seam + .2))
        return col * glow[:, None]
    return M.Mat("tank", color, pattern=f, grain=.018, mottle=.03, edge=.10, dirt=.3, ao=.75, density=6, reflect="weak")


# ------------------------------------------------------------------ powerhead parts
def clutch_housing(g, W, x0, x1, r0, r1, mat, ribs=8, neck=1.0):
    """Funnel between the shaft and the engine, with cast ribs and screws round its flange."""
    xm = x0 + (x1 - x0) * .35
    loft(g, [ngon(W, x0, r0), ngon(W, xm, r0 * 1.12), ngon(W, x1 - .5, r1), ngon(W, x1, r1)], mat, th=.3, ew=.2, name="clutch", caps=(False, False))
    for k in range(ribs):
        a = 2 * math.pi * k / ribs
        s, c = math.sin(a), math.cos(a)
        g.beam(W(xm - .1, (r0 * 1.03 + .02) * c, (r0 * 1.03 + .02) * s), W(x1 - .45, (r1 * .925 + .03) * c, (r1 * .925 + .03) * s), .2, .34, mat, up=(0, c, s), name="clutchrib")
    g.cyl(W(x1 + .12), "x", r1 + .12, .3, round_(mat), sides=16, name="flange")
    for k in range(4):
        a = math.pi / 4 + math.pi / 2 * k
        bolt(g, W(x1 - .14, r1 * .93 * math.cos(a), r1 * .93 * math.sin(a)), "x", .24, .5)


def fuel_tank(g, W, x0, x1, y0, y1, hw, mat, ch=.8, belly=.5, rake=.5):
    """Faceted tank slung under the engine."""
    def sec(x, i, dy0):
        return [W(x, b, a) for a, b in chamfer(-hw + i, hw - i, y0 + i * .8 + dy0, y1 - i * .4, ch * (1 - i * .25))]
    loft(g, [sec(x0, .65, rake), sec(x0 + .8, 0, rake * .5), sec(x1 - .8, 0, 0), sec(x1, .65, 0)], mat, th=.2, ew=.22, name="tank", back=False)


def fuel_cap(g, c, axis, r, mat=None, ring=None):
    """Knurled filler cap on its neck."""
    a = v3(axis) / np.linalg.norm(axis)
    c = v3(c)
    mat = mat or BLACK
    g.cyl(c, a, r * .82, .5, ring or M.PLASTIC_GREY, sides=12, name="capneck")
    top = mat.but(name="captop", density=9, pattern=lambda q: np.where(np.abs(np.linalg.norm(q.P - q.P.mean(0), axis=1) - r * .62) < r * .12, .6, 1.12))
    g.cyl(c + a * .52, a, r, .6, mat, cap=top, sides=12, name="cap")
    F = frame_along(a)
    for k in range(8):
        d = F @ rot(45 * k + 22.5, 0, 0) @ np.array([0, 1.0, 0])
        g.beam(c + a * .28 + d * r * .98, c + a * .76 + d * r * .98, .2, .16, mat, up=d, name="capgrip")
    d = F @ np.array([0, 0, 1.0])
    g.beam(c + a * .86 - d * r * .66, c + a * .86 + d * r * .66, .26, .2, mat, up=a, name="capbar")


def primer(g, c, axis, r, base=BLACK):
    """Squeezable bulb with the fuel showing through."""
    a = v3(axis) / np.linalg.norm(axis)
    c = v3(c)
    bulb = M.Mat("bulb", (222, 120, 96), grain=.02, edge=.22, dirt=.2, density=9, reflect="medium", pattern=lambda q: 1.0 + .22 * M.smooth((q.P - q.P.mean(0))[:, 1], -.1, r * .6))
    g.cyl(c, a, r * 1.42, .22, base, sides=12, name="primerbase")
    g.cyl(c + a * .25, a, r, .34, bulb, sides=12, name="bulb")
    g.cyl(c + a * .48, a, r * .68, .2, bulb, sides=8, name="bulb")


def spark_plug(g, base, axis, lead, r=.42):
    """Boot on the plug and its lead."""
    a = v3(axis) / np.linalg.norm(axis)
    b = v3(base)
    g.cyl(b + a * .12, a, r * .8, .5, M.STEEL, sides=6 if False else 8, name="plughex")
    g.tube(b + a * .3, b + a * 1.15, r, M.RUBBER, sides=8, name="boot")
    g.cyl(b + a * .5, a, r * 1.2, .18, M.RUBBER, sides=8, name="bootrib")
    bent(g, [b + a * .95] + [v3(p) for p in lead], .26, M.RUBBER.but(edge=.22), name="lead")


def recoil(g, W, x0, x1, r, rim, grille, hub, n=12, hubr=.34):
    """Starter housing on the rear face: rim, dished grille with radial vents, hub."""
    hub = hub.but(edge=0.0)
    g.cyl(W((x0 + x1) / 2), "x", r, x1 - x0, round_(rim), cap=BLACK, sides=16, name="starter")
    g.ring(W(x1 + .1), "x", r * .97, r * .16, .5, rim, sides=16, name="starterrim")

    def vents(c):
        q = c.P - W(0)
        d, a = np.hypot(q[:, 1], q[:, 2]), np.arctan2(q[:, 1], q[:, 2]) / (2 * math.pi) * n * 2
        slot = (d > r * .44) & (d < r * .78) & (a % 1 < .52)
        return np.where(slot, .28, 1.1)
    g.cyl(W(x1 + .02), "x", r * .86, .24, grille, cap=grille.but(name="grille", density=9, pattern=vents), sides=16, name="grille")
    g.radial(W(0), "x", n, lambda h: h.beam(W(x1 + .16, r * .40), W(x1 + .16, r * .83), .16, .22, grille, up=(1, 0, 0), name="vane"), start=360 / n / 8)
    g.cyl(W(x1 + .2), "x", r * hubr, .5, grille, cap=hub, sides=12, name="starterhub")


CORD = ["CordIn", "CordA", "CordB", "CordOut"]        # how far the starter cord is out: 0, 1/3, 2/3, all the way


def starter_cord(v, seat, pull, length, scale=1.0):
    """The groups CORD: the T-handle in its socket, then pulled out along `pull` by thirds of length with the cord behind it. Returns where the handle ends up."""
    d = v3(pull) / np.linalg.norm(pull)
    seat = v3(seat)
    side = np.cross(d, (0, 1.0, 0))
    side /= np.linalg.norm(side)
    up = np.cross(side, d)
    rope = M.Mat("rope", (226, 222, 208), grain=.08, edge=.1, density=6, pattern=lambda c: np.where((((c.P - seat) @ d) * 2.6 + c.st[:, 1] * 2) % 1 < .3, .62, 1.06))
    for k, name in enumerate(CORD):
        g, o = v.group(name, seat), length * k / 3
        c = seat + d * o
        s = scale
        g.beam(c - d * .05, c + d * .55 * s, .62 * s, .56 * s, BLACK, up=up, name="pullneck")
        g.beam(c + d * .72 * s - side * 1.15 * s, c + d * .72 * s + side * 1.15 * s, .62 * s, .62 * s, M.RUBBER.but(name="pull", density=7, edge=.2), up=up, name="pull")
        g.beam(c + d * .74 * s - side * 1.28 * s, c + d * .74 * s + side * 1.28 * s, .34 * s, .42 * s, M.RUBBER, up=up, name="pullend")
        g.beam(c + d * .78 * s - side * .5 * s, c + d * .78 * s + side * .5 * s, .60 * s, .48 * s, M.ACCENT.but(density=7, wear=0), up=up, name="pullinlay")
        if not k:
            continue
        n = 1 + k // 2
        sag = [seat + d * (o * i / n) - np.array([0, 1.0, 0]) * .25 * math.sin(math.pi * i / n) for i in range(n + 1)]
        bent(g, sag, .2, rope, name="cord")
    return seat + d * (length + .7 * scale)


# ------------------------------------------------------------------ shaft and grips
TUBE = M.ALU.but(name="shafttube", color=(186, 189, 194), density=5, grain=.025, mottle=.05, edge=.10, pattern=M.brushed(0, .06), reflect="medium", seamless=True)


def rubber_grip(g, a, b, r, ridges=None, mat=M.RUBBER, flange=True, name="grip", sides=8):
    """Ribbed rubber sleeve from a to b with end collars."""
    a, b = v3(a), v3(b)
    d = (b - a) / np.linalg.norm(b - a)
    L = np.linalg.norm(b - a)
    n = ridges or max(3, int(L / .62))
    m = mat.but(name="sleeve", density=7, edge=.05, pattern=lambda c: np.where((((c.P - a) @ d) / (L / n)) % 1 < .34, .62, 1.16))
    g.tube(a + d * .06, b - d * .06, r, m, sides=sides, cap=mat, name=name)
    if flange:
        for p, s in ((a, 1), (b, -1)):
            g.cyl(p + d * s * .12, d, r * 1.22, .26, mat, sides=sides, name=name + "end")


def clamp(g, W, x, r, w, mat, screws=True, up=0.0):
    """Split collar on the shaft with two screws."""
    g.cyl(W(x, up), "x", r, w, mat, sides=12, name="collar")
    for s in (-1, 1):
        g.box(W(x - w * .42, up - .3, s * (r + .18) - .26), W(x + w * .42, up + .3, s * (r + .18) + .26), mat, name="collarlug")
        if screws:
            bolt(g, W(x, up + .34, s * (r + .2)), "y", .17, .22)


# ------------------------------------------------------------------ motion blur
def blur_disc(g, H, u, R, n, color, density=7, r0=0.0, seed=3, lead=1.0, fill=.45, rim=True, reach=.9, solid=None, name="blur", grain=.06, gaps=.0):
    """One flat cut-out quad in the cutting plane: thin arcs of random length trailing n evenly spaced blades or lines (the first
    one straight ahead; they turn towards +w). fill: share of the circles that carry arcs; reach: longest arc as a share of the
    spacing. solid(r, delta): extra texels, delta = degrees behind the blade."""
    rs = np.random.RandomState(seed)
    bins = int(R * density) + 2
    on = rs.rand(bins) < fill
    for i in range(1, bins):                         # single circles, not bands
        on[i] &= not (on[i - 1] and rs.rand() < .7)
    ln = reach * (.25 + .75 * rs.rand(bins) ** .8)
    if rim:
        on[bins - 4:bins - 2] = True
        ln[bins - 3], ln[bins - 4] = reach, reach * .55
    off = rs.rand(bins) * .10
    jump = rs.rand(bins, 64)

    def polar(c):
        f, _, w = H.local(c.P)
        return np.hypot(f, w), np.degrees(np.arctan2(w, f))

    def alpha(c):
        r, a = polar(c)
        i = np.clip((r * density).astype(int), 0, bins - 1)
        d = (-a) % (360 / n)                         # behind the blade
        t = d / (360 / n)
        k = (a % 360 / 360 * 64).astype(int) % 64
        arc = on[i] & (t > off[i]) & (t < ln[i]) & (jump[i, k] > .05 + .75 * np.clip(t / np.maximum(ln[i], .01) - .45, 0, 1)) & (jump[i, (k * 7) % 64] >= gaps)
        arc &= (r > r0) & (r < R)
        if solid is not None:
            arc |= np.asarray(solid(r, d)) & (r < R) & (r > r0)
        return arc

    def shade(c):
        r, a = polar(c)
        t = ((-a) % (360 / n)) / (360 / n)
        i = np.clip((r * density).astype(int), 0, bins - 1)
        return (1.12 - .38 * t) * (.86 + .26 * jump[i, 5])
    m = M.Mat("blur", color, pattern=shade, alpha=alpha, grain=grain, mottle=0, edge=0, dirt=0, ao=0, density=density)
    p = Part(g._name(name), H(0, u, 0), (R + .1, .012, R + .1), np.stack([-H.F, H.U, np.cross(-H.F, H.U)], 1), m, skip=("north", "south", "east", "west"))
    p.occ = [((0, 0, 0), (.001, .001, .001))]
    g.parts.append(p)
    return p
