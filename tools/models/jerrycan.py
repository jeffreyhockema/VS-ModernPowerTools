"""Ten litre steel jerrycan, a block (16 px = 1 block, centred on x = z = 8): pressed X on both sides, three handles, cam-lock spout."""
import math

import numpy as np

from vkit import mats as M
from vkit.shape import Vehicle, v3
from vkit.skin import skin

from models.mower import art, decal, drum

RED = (172, 36, 28)
HT = 2.35                                             # half thickness of the two shells
# side view outline (x, y) of the can, counter-clockwise from the lower front corner; the spout sits on the front shoulder (-x)
OUT = [(3.9, .35), (12.1, .35), (12.85, 1.1), (12.85, 9.0), (11.9, 10.15), (5.6, 10.15), (3.15, 8.1), (3.15, 1.1)]


def worn(c):
    """Red enamel: sun-bleached patches, scratches to the primer and the steel, rust where it sits on the ground."""
    x, y, z = c.P.T
    n1, n2 = M.fbm(c.P, 2.6, 17), M.vnoise(c.P * [1, 1, 1], .42, 23)
    col = np.full((len(x), 3), np.nan)
    pale = n1 > .60
    col[pale] = (186, 56, 42)
    scr = ((x * .83 + y * .55 + 1.4 * M.vnoise(c.P, 1.8, 3)) % 2.9 < .085) & (M.vnoise(c.P, 1.3, 41) > .66) & (y < 6.9)
    col[scr] = (206, 190, 178)
    chip = (n2 > .865) & (n1 > .43)
    col[chip] = (136, 130, 126)
    rust = (n2 + .55 * np.clip(1.5 - y, 0, 2)) > 1.12
    col[rust] = (112, 62, 36)
    return .95 + .10 * M.smooth(y, 0, 9), col


PAINT = M.Mat("canpaint", RED, grain=.03, mottle=.05, edge=.0, pattern=worn, reflect="mild", density=10)
RIB = PAINT.but(name="canrib", edge=.12, wear=.05, wear_color=(150, 142, 136))
SEAM = PAINT.but(name="canseam", color=(132, 28, 24), edge=.14, wear=.22, wear_color=(158, 152, 148), pattern=lambda c: np.where(
    ((c.P[:, 0] + c.P[:, 1]) / .5) % 1 < .16, .78, 1.0))
ZINC = M.Mat("zinc", (158, 161, 166), grain=.05, mottle=.08, edge=.16, density=10, reflect="medium")
RUBBER = M.RUBBER.but(density=10, dirt=.2)


def offset(P, d):
    P = [np.array(p, float) for p in P]
    n, out = len(P), []
    for i in range(n):
        a, b, c = P[i - 1], P[i], P[(i + 1) % n]
        e0, e1 = (b - a) / np.linalg.norm(b - a), (c - b) / np.linalg.norm(c - b)
        n0, n1 = np.array([-e0[1], e0[0]]), np.array([-e1[1], e1[0]])
        out.append(b + (n0 + n1) * d / (1 + n0 @ n1))
    return out


def build():
    v = Vehicle("jerrycan")
    g = v.group("Can", (8, 0, 8))
    n = len(OUT)
    mid = v3((8, 5.3, 8))
    # two pressed half shells: flat rim side, rounded shoulder, raised side panel, sunken field that carries the X
    lev = [(0, .0), (.02, HT - .62), (.62, HT), (1.25, HT), (1.55, HT - .22)]
    for s in (-1, 1):
        V = [v3((x, y, 8 + s * w)) for d, w in lev for x, y in offset(OUT, d)]
        F = [(k * n + i, k * n + (i + 1) % n, k * n + n + (i + 1) % n, k * n + n + i) for k in range(len(lev) - 1) for i in range(n)]
        F.append(tuple((len(lev) - 1) * n + i for i in range(n)))
        skin(g, V, F, PAINT, out=lambda c: ((c[0] - 8) * .3, (c[1] - 5.3) * .3, s * 3.0) if abs(c[2] - 8) > HT - .5 else c - mid, back=False, rim=False, flat=False, crease=12, th=.2, ew=.2)
        # the X: pressed ribs over the sunken field, with a round boss where they cross
        z = 8 + s * (HT - .16)
        I = offset(OUT, 1.55)
        o = v3((8.0, 4.95, z))
        for k, (a, d) in enumerate(((I[0], (.12, .12)), (I[1], (-.12, .12)), ((11.15, 8.45), (0, 0)), ((5.35, 8.2), (0, 0)))):
            p = v3((a[0] + d[0], a[1] + d[1], z))
            g.beam(o, p, 1.0, .34 - .01 * k, RIB, up=(0, 0, s), name="rib")
            g.beam(o, p, .58, .50 - .01 * k, RIB, up=(0, 0, s), name="ribtop", ext=-.12)
        drum(g, o, "z", .95, .56, RIB, sides=12, name="boss")
        decal(g, (8.0, 7.95, 8 + s * (HT - .22)), (s, 0, 0), (0, -1, 0), stencil("FUEL"), .11, color=(224, 216, 200))
        decal(g, (8.0, 2.85, 8 + s * (HT - .22)), (s, 0, 0), (0, -1, 0), DIAMOND, .1, color=(232, 178, 44), name="label")
        decal(g, (8.0, 2.85, 8 + s * (HT - .22)), (s, 0, 0), (0, -1, 0), FLAME, .1, color=(34, 32, 32), lift=.055)
    # welded seam round the edge
    E = offset(OUT, -.06)
    for i in range(n):
        a, b = E[i], E[(i + 1) % n]
        g.beam((*a, 8), (*b, 8), .62 - .02 * (i % 2), .30, SEAM, up=(a[1] - b[1], b[0] - a[0], 0), name="seam", ext=.06)
    # three handles in a row
    top = 10.1
    n0 = len(g.parts)
    P = [(5.95, top - .1), (6.35, 11.85), (6.85, 12.2), (11.05, 12.2), (11.5, 11.85), (11.75, top - .1)]
    bar = RIB.but(name="handle", wear=.10, edge=.14)
    for a, b in zip(P[:-1], P[1:]):
        g.tube((*a, 8), (*b, 8), .36, bar, name="handle", ext=.06)
    for x in (5.95, 11.75):
        g.box((x - .45, top - .02, 7.5), (x + .45, top + .16, 8.5), SEAM, name="weld")
    one = g.parts[n0:]
    g.instance(one, (0, 0, 1.5), "l")
    g.instance(one, (0, 0, -1.5), "r")
    g.box((6.2, 11.0, 6.3), (6.5, 11.3, 9.7), bar, name="tie")
    g.box((11.3, 11.0, 6.3), (11.6, 11.3, 9.7), bar, name="tie")
    # spout on the front shoulder: neck, cap with its gasket, cam lever and locking pin
    ax = v3((-.64, .77, 0)) / math.hypot(.64, .77)
    u = v3((ax[1], -ax[0], 0))                                                 # up the slope, towards the handles
    c = v3((4.42, 9.1, 8))
    drum(g, c + ax * .12, ax, 1.45, .3, SEAM, sides=12, name="flange")
    drum(g, c + ax * .6, ax, 1.0, 1.0, PAINT.but(edge=.1), sides=12, name="neck")
    drum(g, c + ax * 1.08, ax, 1.16, .18, RUBBER, sides=12, name="gasket")
    drum(g, c + ax * 1.36, ax, 1.24, .42, ZINC, sides=12, name="cap")
    drum(g, c + ax * 1.66, ax, .72, .26, ZINC, sides=8, name="capdome")
    for s in (-1, 1):
        z = v3((0, 0, s * .52))
        g.beam(c + u * 1.5 + ax * .25 + z, c + u * 1.42 + ax * 1.95 + z, .22, .62, ZINC, up=u, name="lug")
        g.beam(c + u * 1.3 + ax * 1.86 + z, c - u * 1.25 + ax * 1.8 + z, .2, .34, ZINC, up=ax, name="cam", ext=.05)
        g.beam(c - u * 1.25 + ax * 1.8 + z, c - u * 1.62 + ax * 1.05 + z, .2, .36, ZINC, up=-u, name="cam", ext=.08)
    g.cyl(c + u * 1.42 + ax * 1.72, "z", .17, 1.5, M.DARKMETAL.but(density=10), sides=8, name="pin")
    g.beam(c - u * .1 + ax * 1.98, c - u * 1.35 + ax * 1.92, 1.24, .2, ZINC, up=ax, name="lever", ext=.05)
    g.beam(c - u * 1.35 + ax * 1.92, c - u * 1.86 + ax * 1.02, 1.24, .2, ZINC, up=-u, name="lever", ext=.06)
    g.beam(c - u * 1.86 + ax * 1.02, c - u * 2.2 + ax * .78, 1.24, .22, ZINC, up=-u, name="levertab", ext=.04)
    # skids under the bottom
    for x in (4.9, 11.1):
        g.box((x - .7, .0, 8 - 1.75), (x + .7, .42, 8 + 1.75), SEAM, name="skid")
    return [(v, dict(kind="block", density=10, dirt=.35, dirt_height=3.5, ground=True, maxd=5.0))]


def stencil(text):
    """Bold 5x9 capitals."""
    S = {"F": "11111 11111 11000 11000 11110 11110 11000 11000 11000", "U": "11011 11011 11011 11011 11011 11011 11011 11111 01110",
         "E": "11111 11111 11000 11000 11110 11110 11000 11111 11111", "L": "11000 11000 11000 11000 11000 11000 11000 11111 11111"}
    return art(*("0".join(S[ch].split()[r] for ch in text) for r in range(9)))


DIAMOND = np.array([[abs(i - 9) + abs(j - 9) <= 9 for j in range(19)] for i in range(19)])
FLAME = art("000001000", "000011000", "000111000", "000111010", "010111110", "011111110", "111111111", "111101111", "111001111", "011000110", "001101100")
