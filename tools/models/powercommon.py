"""Shared by the cordless tools, the cut-off saw and the jackhammer: spinning discs on any axle, guards, battery packs, moulded
housings with overmoulded rubber. Drawing helpers come from sawcommon (same kit, same look)."""
import math

import numpy as np

from models import shaftcommon as S
from models.sawcommon import BOLT, P2, PAINT, PAINT2, PLASTIC, SOFT, STEEL, W, decal, loft, ribs, screw, small, word
from vkit import mats as M
from vkit.shape import v3
from vkit.skin import skin

SPIN = ["SpinIdle", "Spin0", "Spin1", "Spin2", "Spin3"]
PHASES = ["Chain0", "Chain1", "Chain2", "Chain3"]
BODY = PLASTIC.but(name="shell", color=(50, 51, 56), density=7)
BLACKGRIP = SOFT.but(name="overmould", density=8)


class Axle(S.Head):
    """A disc's own axes: U along the axle (the side it faces), F the side that points ahead. It turns from F towards Z."""

    def __init__(self, centre, axis=(0, 0, 1), ahead=(-1, 0, 0)):
        self.o = v3(centre)
        self.U = v3(axis) / np.linalg.norm(axis)
        f = v3(ahead) - (v3(ahead) @ self.U) * self.U
        self.F = f / np.linalg.norm(f)
        self.Z = np.cross(-self.F, self.U)


def octo(x, y, ry, rz, k=.45, w=0.0):
    """Eight-cornered cross-section of a housing that runs along x; k: how much of each side stays flat."""
    return [W(x, y + a, w + b) for a, b in ((-ry, -rz * k), (-ry * k, -rz), (ry * k, -rz), (ry, -rz * k), (ry, rz * k), (ry * k, rz), (-ry * k, rz), (-ry, rz * k))]


def shell(g, secs, mat, name="shell", front=True, rear=True, leave=(), **kw):
    """Loft through octo() sections; returns the facets."""
    rows = [octo(*s) for s in secs]
    c = np.mean([np.mean(r, 0) for r in rows], 0)
    return loft(g, rows, mat, c, closed=True, front=front, rear=rear, leave=leave, name=name, **kw)


# ------------------------------------------------------------------ discs
def _polar(H, c):
    f, _, w = H.local(c.P)
    return np.hypot(f, w), np.arctan2(w, f)


def abrasive(H, r, label, spinning):
    """Face of a bonded disc: grit, printed label ring, steel bush. Spinning: everything smeared into rings."""
    def f(c):
        q, a = _polar(H, c)
        grit = .78 + .44 * M.vnoise(c.P if not spinning else np.stack([q * 3, q * 0, q * 0], 1), .16, 3)
        out = np.array([[92., 84, 80]]) * grit[:, None]
        net = (((c.P @ H.F) / .42) % 1 < .16) | (((c.P @ H.Z) / .42) % 1 < .16)      # the glass-fibre mesh
        if not spinning:
            out = np.where(net[:, None], out * .80, out)
        lab = (q < r * .66) & (q > r * .30)
        ink = np.array([label], float)
        out = np.where(lab[:, None], ink * (.94 + .1 * grit[:, None]), out)
        t = (a / (2 * math.pi) * 36) % 1
        marks = lab & (q > r * .52) & (q < r * .60)
        out = np.where((marks & ((t < .5) | spinning))[:, None], np.array([[236., 232, 220]]) * (1 if not spinning else .8), out)
        mid = lab & (q > r * .38) & (q < r * .46) & (np.abs(np.sin(a * 1.0)) > .55)
        out = np.where((mid & (not spinning))[:, None], np.array([[34., 34, 38]]), out)
        out = np.where((q > r * .93)[:, None], out * 1.22, out)
        return out
    return M.Mat("abrasive" + ("s" if spinning else ""), (92, 84, 80), pattern=f, grain=.05, mottle=.03, edge=.06, dirt=.3, density=11)


def grinding_disc(v, H, r, th, label=(196, 40, 30), nut=None, sides=24):
    """Groups SPIN with a bonded abrasive disc; nut(g, H) draws what holds it."""
    edge = M.Mat("discrim", (74, 68, 66), grain=.12, edge=0, dirt=.4, density=8)
    for k, name in enumerate(SPIN):
        g = v.group(name, H.o)
        if k > 1:
            H.turned(g, first, 90 / 4 * (k - 1), f"s{k}")
            continue
        g.cyl(H.o, H.U, r, th, edge, cap=abrasive(H, r, label, k == 1), sides=sides, name="disc")
        if nut:
            nut(g, H)
        first = g.parts


def toothed_blade(v, H, r, th, teeth=24, text="165", nut=None):
    """Groups SPIN with a carbide-tipped circular saw blade."""
    def face(c, smear=False):
        q, a = _polar(H, c)
        s = M.vnoise(np.stack([q * 5, (a * 0 if smear else a * .6), q * 0], 1), .5, 5)
        m = np.array([[176., 180, 188]]) * (.88 + .26 * s)[:, None]
        if not smear:
            lab = (q > r * .40) & (q < r * .70) & (np.abs(((a / (2 * math.pi) * 3) % 1) - .5) < .30)
            m = np.where(lab[:, None], np.array([[40., 41, 46]]), m)
            t = lab & (q > r * .50) & (q < r * .60) & ((a / (2 * math.pi) * 42) % 1 < .55)
            m = np.where(t[:, None], np.array([[226., 226, 220]]), m)
            slot = (np.abs(((a / (2 * math.pi) * 4) % 1) - .5) < .012 / np.maximum(q / r, .2)) & (q > r * .74)
            m = np.where(slot[:, None], np.array([[44., 45, 50]]), m)
        else:
            m = np.where(((q > r * .40) & (q < r * .70))[:, None], m * .62, m)
        return m
    steel = M.STEEL.but(name="sawblade", density=13, grain=.02, mottle=.02, edge=0, wear=0, pattern=face, reflect="strong")
    ghost = steel.but(name="sawblades", pattern=lambda c: face(c, True))
    tip = M.CHROME.but(name="carbide", color=(214, 216, 220), density=14, edge=.2)
    body = M.STEEL.but(name="gullet", color=(150, 154, 162), density=12, wear=0)
    for k, name in enumerate(SPIN):
        g = v.group(name, H.o)
        if k == 0:
            g.cyl(H.o, H.U, r * .90, th * .7, body, cap=steel, sides=24, name="blade")
            for j in range(teeth):                    # copies of the first tooth
                a = 360 / teeth * j
                if j == 0:
                    n0 = len(g.parts)
                    g.beam(H.polar(r * .80, -5), H.polar(r * .97, 0), r * .13, th * .7, body, up=H.U, name="tooth")
                    g.beam(H.polar(r * .90, 2.2), H.polar(r, 2.2), r * .05, th * 1.25, tip, up=H.U, name="tip")
                    tooth = g.parts[n0:]
                else:
                    H.turned(g, tooth, a, f"t{j}")
        elif k == 1:
            g.cyl(H.o, H.U, r * .93, th * .7, body, cap=ghost, sides=24, name="blade")
            S.blur_disc(g, H, 0, r, 8, (214, 218, 226), density=12, r0=r * .88, seed=5, fill=.8, reach=.8)
            first = g.parts
        else:
            H.turned(g, first, 45 / 4 * (k - 1), f"s{k}")
            continue
        if nut:
            nut(g, H)


def flange(r, h, mat=None, hexr=None):
    """What clamps a disc: washers on both sides and the nut or bolt on the outside."""
    def f(g, H):
        g.cyl(H(0, 0), H.U, r, h, S.round_(mat or M.DARKMETAL), sides=12, name="flange")
        q = hexr or r * .5
        g.cyl(H(0, h * .5 + .12), H.U, q, .34, M.STEEL.but(wear=0), sides=8, name="nut")
        g.cyl(H(0, h * .5 + .32), H.U, q * .45, .1, M.DARKMETAL, sides=8, name="socket")
    return f


def guard(g, H, r, width, a0, a1, n, mat, inner=.2, rimmat=None, both=True, u=0.0, name="guard"):
    """Hood over the disc from angle a0 to a1 (degrees from straight ahead, the way the disc turns), open at its ends."""
    V, F = [], []
    for k in range(n + 1):
        a = a0 + (a1 - a0) * k / n
        V += [H.polar(r, a, u - width / 2), H.polar(r, a, u + width / 2), H.polar(r * inner, a, u - width / 2), H.polar(r * inner, a, u + width / 2)]
    for k in range(n):
        i, j = 4 * k, 4 * k + 4
        F += [(i, i + 1, j + 1, j), (i, i + 2, j + 2, j)] + ([(i + 1, i + 3, j + 3, j + 1)] if both else [])
    c = H(0, u)
    return skin(g, V, F, mat, out=lambda p: p - c, th=.2, ew=.2, name=name, crease=30, rimmat=rimmat)


# ------------------------------------------------------------------ cordless parts
def battery(g, lo, hi, volts="18V", latch=(1, 0, 0)):
    """Slide-on pack: ribbed black case, painted band, release button, charge lights. lo, hi as W() triples (x, y, w)."""
    lo, hi = np.array(lo, float), np.array(hi, float)
    x0, y0, w0 = lo
    x1, y1, w1 = hi
    c = .45
    m = BODY.but(name="pack", color=(36, 37, 41), density=8)
    rows = [[W(x, y0, w0 + c), W(x, y0 + c, w0), W(x, y1, w0), W(x, y1, w1), W(x, y0 + c, w1), W(x, y0, w1 - c)] for x in (x0, x1)]
    loft(g, rows, m, W((x0 + x1) / 2, (y0 + y1) / 2, (w0 + w1) / 2), closed=True, name="pack")
    h = y1 - y0
    g.box(W(x0 - .06, y1 - h * .34, w0 - .06), W(x1 + .06, y1 - h * .10, w1 + .06), PAINT2, name="packband")
    for k in range(3):
        y = y0 + h * (.16 + .15 * k)
        for s, w in ((-1, w0), (1, w1)):
            g.box(W(x0 + (x1 - x0) * .72, y, w - .07), W(x1 - .3, y + h * .07, w + .07), SOFT, name="packrib")
    g.box(W(x1 - .1, y1 - h * .62, w0 + (w1 - w0) * .3), W(x1 + .16, y1 - h * .42, w1 - (w1 - w0) * .3), PAINT.but(name="latch", density=10), name="latch")
    on = M.Mat("led", (120, 255, 120), grain=0, edge=0, dirt=0, ao=0, glow=180, density=10)
    off = M.Mat("ledoff", (40, 60, 42), grain=0, edge=0, dirt=0, density=10)
    for k in range(4):
        w = w0 + (w1 - w0) * (.27 + .155 * k)
        g.box(W(x1 + .02, y0 + h * .2, w - .12), W(x1 + .12, y0 + h * .2 + .22, w + .12), on if k < 3 else off, name="led")
    for s, w in ((1, w1), (-1, w0)):
        decal(g, W(x0 + (x1 - x0) * .42, y0 + h * .38, w), (0, 0, s), small(volts), min(.12, h * .055), color=(222, 222, 216), name="volts")


def trigger(g, a, b, width=.6, up=(1, 0, 0)):
    """Index-finger switch from a (pivot side) to b."""
    g.beam(a, b, width, .5, M.ACCENT.but(name="trigger", density=10, wear=0, edge=.3, paint="primary"), up=up, name="trigger")


def vents(g, c, n, step, size, out, mat=None, name="vent"):
    """Row of n dark cooling slots starting at c, moved by step."""
    m = mat or M.PLASTIC_BLACK.but(name="slot", color=(16, 16, 18), edge=0, density=8)
    s = np.array(size, float) / 2
    for k in range(n):
        q = v3(c) + v3(step) * k + v3(out) * .0
        g.box(q - s, q + s, m, name=name)


def seam(g, rows, name="seam"):
    """Parting line of a moulded housing: a thin dark strip through the points."""
    g.path(rows, .07, M.PLASTIC_BLACK.but(name="seam", color=(20, 20, 22), edge=0), name=name)


def soft_grip(g, a, b, r, period=.36, sides=8, cap=SOFT, name="grip"):
    """Rubber sleeve with rings between two collars."""
    a, b = v3(a), v3(b)
    d = (b - a) / np.linalg.norm(b - a)
    g.tube(a, b, r, ribs(a, b, period), sides=sides, cap=cap, name=name)
    for p, s in ((a, 1), (b, -1)):
        g.cyl(p + d * s * .12, d, r * 1.25, .24, SOFT, sides=sides, name=name + "end")


def brand(g, c, out, px, text="FALX", slot=P2, up=(0, 1, 0)):
    decal(g, c, out, word(text), px, slot=slot, up=up, name="logo")


__all__ = [n for n in dir() if not n.startswith("_")]
