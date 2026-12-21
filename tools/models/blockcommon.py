"""Shared by the placeable blocks (generators, charger, work light, bulb). Blocks are modelled at 16 px = 1 block = 1 m (the
tools are 32 px = 1 m), standing on y = 0 and centred on x, z = 8, the front (control panel, lamp face) towards -X.

turned():  copies of parts rotated about a point, sharing their textures (a rotation is not a mirror: wheels, frame halves).
scaled():  draws something with a tool-scale helper (32 px = 1 m, e.g. powercommon.battery) into a block at any scale and
           rotation; patterns, decals and cut-outs still see the coordinates they were written for.
Receptacles, switches and lights for the control panels are drawn on a face looking towards -X."""
import math

import numpy as np

from vkit import mats as M
from vkit.shape import Group, frame_along, rot, v3

OUT = v3((-1, 0, 0))


# ------------------------------------------------------------------ placing copies
def turned(g, parts, R, about, tag="t"):
    """Copies of parts turned by the rotation matrix R about the point `about`, sharing their textures."""
    about = v3(about)
    out = []
    for p in parts:
        q = p.copy(p.name + tag)
        q.c = about + R @ (p.c - about)
        q.R = R @ p.R
        out.append(q)
    g.parts += out
    return out


def half_turn(g, parts, about=(8, 0, 8), tag="h"):
    """The 180 degree copy about the vertical axis through `about` (x -> 2ax - x, z -> 2az - z)."""
    return turned(g, parts, rot(0, 180, 0), about, tag)


def _wrapf(f, s, o1, o2, R):
    def g(c):
        d = M.Ctx()
        d.P = o1 + ((c.P - o2) @ R) / s
        d.n = R.T @ c.n
        d.st = c.st / s
        d.size = (c.size[0] / s, c.size[1] / s)
        d.rnd, d.face, d.part = c.rnd, c.face, c.part
        return f(d)
    return g


def scaled(dst, build, s=0.5, src=(8, 0, 8), at=(8, 0, 8), R=None, density=6.0):
    """Calls build(group) on a scratch group (coordinates as the helper expects them) and moves the parts into dst:
    new = at + s R (old - src). density: the bake density the helper's parts would have had without their own."""
    R = np.eye(3) if R is None else np.asarray(R, float)
    src, at = v3(src), v3(at)
    tmp = Group(dst.name, src)
    tmp._n = dst._n + 500
    build(tmp)
    cache = {}

    def wrap(m):
        if m is None:
            return None
        if id(m) not in cache:
            kw = {a: _wrapf(getattr(m, a), s, src, at, R) for a in ("pattern", "graphics", "alpha") if getattr(m, a) is not None}
            cache[id(m)] = m.but(**kw) if kw else m
        return cache[id(m)]
    for p in tmp.parts:
        mats = [p.mat, *p.face_mats.values()]
        d = p.density or max((m.density or density) for m in mats if m is not None)
        p.c = at + s * R @ (p.c - src)
        p.R = R @ p.R
        p.h = p.h * s
        if p.occ:
            p.occ = [(tuple(np.asarray(c, float) * s), tuple(np.asarray(h, float) * s)) for c, h in p.occ]
        p.mat = wrap(p.mat)
        p.face_mats = {f: wrap(m) for f, m in p.face_mats.items()}
        p.density = d / s
    dst.parts += tmp.parts
    dst._n = tmp._n + 1
    return tmp.parts


# ------------------------------------------------------------------ outlines
def inset(outline, d):
    """Parallel offset of a closed convex outline [(a, b)], d > 0 = smaller."""
    P = np.array(outline, float)
    n = len(P)
    area = sum(P[i][0] * P[(i + 1) % n][1] - P[(i + 1) % n][0] * P[i][1] for i in range(n))
    s = 1 if area > 0 else -1
    out = []
    for i in range(n):
        a, b, c = P[i - 1], P[i], P[(i + 1) % n]
        e0, e1 = (b - a) / np.linalg.norm(b - a), (c - b) / np.linalg.norm(c - b)
        n0, n1 = s * np.array([-e0[1], e0[0]]), s * np.array([-e1[1], e1[0]])
        out.append(b + (n0 + n1) * d / (1 + n0 @ n1))
    return out


def rounded(a0, a1, b0, b1, r, n=2):
    """Convex outline of a rectangle with rounded corners (n facets per corner), counter-clockwise."""
    out = []
    for (ca, cb), start in (((a1 - r, b0 + r), -90), ((a1 - r, b1 - r), 0), ((a0 + r, b1 - r), 90), ((a0 + r, b0 + r), 180)):
        for k in range(n + 1):
            t = math.radians(start + 90 * k / n)
            out.append((ca + r * math.cos(t), cb + r * math.sin(t)))
    return out


# ------------------------------------------------------------------ panel parts (on a face looking towards -X)
PANEL = M.Mat("panel", (46, 47, 52), grain=.03, mottle=.03, edge=.14, density=14, dirt=.5)
IVORY = M.Mat("receptacle", (214, 208, 190), grain=.02, mottle=.02, edge=.1, density=28, dirt=.4)
BLACKREC = M.Mat("receptacleblack", (34, 35, 39), grain=.03, edge=.14, density=28, dirt=.4)
BRASS = M.BRASS.but(density=20, wear=0)
RUBBERCAP = M.RUBBER.but(name="rubbercap", density=20, dirt=.4)


def _slots(c):
    """A NEMA 5-15 face seen from -X: two upright slots, the round ground hole below. Works at any size."""
    s, t = c.st[:, 0] / c.size[0], c.st[:, 1] / c.size[1]
    if c.n[0] > -.5:
        return np.ones(len(s))
    slot = ((np.abs(s - .3) < .07) | (np.abs(s - .7) < .07)) & (t > .16) & (t < .56)
    hole = np.hypot((s - .5) * c.size[0], (t - .78) * c.size[1]) < min(c.size) * .12
    return np.where(slot | hole, .12, 1.0)


def _twist(c):
    """A round twist-lock face: three curved slots and the ground slot, a centre dimple."""
    s, t = c.st[:, 0] - c.size[0] / 2, c.st[:, 1] - c.size[1] / 2
    if c.n[0] > -.5:
        return np.ones(len(s))
    r = np.hypot(s, t) / (min(c.size) / 2)
    a = np.degrees(np.arctan2(t, s)) % 360
    arc = (np.abs(r - .58) < .1) & (((a + 20) % 90) < 42)
    return np.where(arc, .12, np.where(r > .94, .78, 1.0))


def duplex(g, x, y, z, w=1.0, h=1.9, mat=IVORY, gfci=False):
    """Duplex receptacle on a face at x (looking -X), centred at (y, z): plate, two raised faces, screw; GFCI: the test and
    reset buttons between the faces."""
    face = mat.but(name=mat.name + "face", pattern=_slots, density=mat.density * 1.2)
    g.box((x - .06, y - h / 2, z - w / 2), (x + .02, y + h / 2, z + w / 2), mat, name="recplate")
    fh = h * (.32 if gfci else .38)
    for s in (-1, 1):
        yc = y + s * h * (.29 if gfci else .24)
        g.box((x - .14, yc - fh / 2, z - w * .36), (x - .05, yc + fh / 2, z + w * .36), mat, face_mats={"west": face}, name="recface")
    if gfci:
        g.box((x - .13, y - h * .09, z - w * .38), (x - .05, y + h * .09, z - w * .02), M.Mat("test", (40, 41, 46), density=30, edge=.1), name="test")
        g.box((x - .13, y - h * .09, z + w * .02), (x - .05, y + h * .09, z + w * .38), M.Mat("reset", (196, 40, 32), density=30, edge=.1), name="reset")
    else:
        g.box((x - .1, y - .05, z - .05), (x - .05, y + .05, z + .05), M.STEEL.but(density=30), name="recscrew")


def twistlock(g, x, y, z, r=.62, mat=BLACKREC):
    """30 A twist-lock receptacle: square plate, round recessed face, spring cover hinge above."""
    g.box((x - .06, y - r * 1.15, z - r * 1.15), (x + .02, y + r * 1.15, z + r * 1.15), mat, name="tlplate")
    face = mat.but(name="twistface", pattern=_twist, density=40)
    g.cyl((x - .1, y, z), "x", r, .1, mat.but(edge=0), cap=face, sides=12, name="twist")
    g.cyl((x - .15, y, z), "x", r * 1.06, .06, M.Mat("twistring", (60, 61, 66), density=30, edge=.1), sides=12, name="twistring", caps=False)


def rocker(g, x, y, z, w=.45, h=.7, mat=None, on=True):
    """Rocker switch in its bezel, rocked towards the top (on) or bottom."""
    mat = mat or M.Mat("rocker", (44, 45, 50), density=30, edge=.15)
    g.box((x - .07, y - h / 2 - .08, z - w / 2 - .08), (x + .02, y + h / 2 + .08, z + w / 2 + .08), M.PLASTIC_BLACK.but(density=30), name="bezel")
    g.box((x - .16, y - h / 2, z - w / 2), (x - .04, y + h / 2, z + w / 2), mat, rot_=(0, 0, -9 if on else 9), name="rocker")


def drum(g, c, axis, r, length, mat, sides=12, **kw):
    """Cylinder whose end caps have no highlights at the slab edges (no spokes on knobs and dials)."""
    return g.cyl(c, axis, r, length, mat, cap=mat.but(edge=0.0, wear=0.0), sides=sides, **kw)


def led(g, x, y, z, color, r=.12, glow=0, name="led"):
    m = M.Mat(name, color, grain=0, mottle=0, edge=.0, dirt=0, ao=.3 if not glow else 0, glow=glow, density=40)
    g.box((x - .07, y - r, z - r), (x + .01, y + r, z + r), m, name=name)


def knob(g, x, y, z, r, mat=None, pointer=(232, 232, 226), depth=.35, angle=0.0):
    """Round knob with a pointer ridge (angle in degrees from straight up, towards +z)."""
    mat = mat or M.PLASTIC_BLACK.but(name="knob", density=30, edge=.18)
    drum(g, (x - depth / 2, y, z), "x", r, depth, mat, name="knob")
    a = math.radians(angle)
    d = v3((0, math.cos(a), math.sin(a)))
    c = v3((x - depth - .02, y, z))
    g.beam(c - d * r * .85, c + d * r * .85, r * .32, .1, M.Mat("pointer", pointer, density=40, edge=.05), up=(-1, 0, 0), name="pointer")


def louvres(c, axis=1, period=.36, dark=.25):
    """Louvre grille: dark slots across `axis` (world) every `period` px, a frame left plain."""
    def f(q):
        s, t = q.st[:, 0], q.st[:, 1]
        w, h = q.size
        inside = (s > .18) & (s < w - .18) & (t > .18) & (t < h - .18)
        k = (q.P[:, axis] / period) % 1
        return np.where(inside & (k < .45), dark, np.where(inside & (k < .6), 1.12, 1.0))
    return f


def mesh(period=.16, bar=.35, dark=.22):
    """Woven wire mesh (spark arrester screens)."""
    def f(q):
        s, t = q.st[:, 0], q.st[:, 1]
        on = ((s / period) % 1 < bar) | ((t / period) % 1 < bar)
        return np.where(on, 1.15, dark)
    return f


def twisted(axis_pt, period=.55, dark=.55):
    """Two-strand twisted cord running along y: helical stripes."""
    ax = v3(axis_pt)

    def f(q):
        a = np.arctan2(q.P[:, 2] - ax[2], q.P[:, 0] - ax[0]) / (2 * math.pi)
        k = (q.P[:, 1] / period + 2 * a) % 1
        return np.where(k < .5, 1.08, dark) * (1 - .18 * np.abs(np.sin(k * 2 * math.pi)))
    return f


__all__ = [n for n in dir() if not n.startswith("_")] + ["frame_along"]
