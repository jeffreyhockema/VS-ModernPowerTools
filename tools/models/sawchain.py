"""The spare saw chain: one closed chain coiled three times round, held by a strap with its label card. A plain item.

The path is a (3, 1) torus curve: three strands that twist round each other, close into themselves and never touch."""
import math

import numpy as np

from models.sawcommon import SOFT, W, decal, facing, link_parts, small, word
from vkit import mats as M
from vkit.shape import Part, Vehicle, v3

LINKS, K = 96, 1.56                                  # a multiple of 8; scale of the links
R0, A = 4.5, .78                                     # ring radius, distance of the strands from its centre line
Y0 = 1.62


def at(t):
    """Point of the closed path, t in 0..1."""
    a = t * 6 * math.pi
    r = R0 + A * math.cos(a / 3)
    return np.array([8 + r * math.cos(a), Y0 + A * 1.05 * math.sin(a / 3), 8 + r * math.sin(a)])


class Link:
    def __init__(self, a, b):
        x = (a - b) / np.linalg.norm(a - b)
        self.c = (a + b) / 2
        y = (self.c - [8, 0, 8]) * [1, 0, 1]
        y -= (y @ x) * x
        y /= np.linalg.norm(y)
        self.R = np.stack([x, y, np.cross(x, y)], 1)


def build():
    v = Vehicle("sawchain")
    g = v.group("Body", (8, 0, 8))
    # equal steps along the curve
    T = np.linspace(0, 1, 6001)
    P = np.array([at(t) for t in T])
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    nodes = [at(t) for t in np.interp(np.arange(LINKS + 1) * s[-1] / LINKS, s, T)]
    p = s[-1] / LINKS
    kinds = ["L", "drive", "tie", "drive", "R", "drive", "tie", "drive"]
    proto = {}
    for n in range(LINKS):
        k = (n + 8) % LINKS
        fr = Link(nodes[k], nodes[k + 1])
        kind = kinds[k % 8]
        if kind not in proto:
            parts = link_parts(g, kind, fr, p, K)
            proto[kind] = fr, parts
            g.parts += parts
            continue
        f0, src = proto[kind]
        D = fr.R @ f0.R.T
        for q0 in src:
            q = q0.copy(g._name(q0.name))
            q.c, q.R = fr.c + D @ (q0.c - f0.c), D @ q0.R
            g.parts.append(q)
    print(f"chain: {LINKS} links, pitch {p:.3f} px (link scale {p / .5547:.2f}), {len(g.parts)} boxes")
    # ---- strap round the three strands, at the corner towards the viewer of the inventory picture
    ang = math.radians(135)
    d = np.array([math.cos(ang), 0, math.sin(ang)])  # radially outwards
    t = np.array([-d[2], 0, d[0]])
    c = np.array([8, Y0, 8]) + d * (R0 + .12)
    strap = M.Mat("strap", (196, 40, 32), grain=.03, edge=.2, density=8)
    w, h = 1.82, 1.5
    Rm = np.stack([d, [0, 1, 0], np.cross(d, [0, 1, 0])], 1)
    for lo, hi in (((-w, h, -.35), (w, h + .12, .35)), ((-w, -h, -.35), (w, -h + .12, .35)), ((w - .12, -h, -.35), (w, h, .35)), ((-w, -h, -.35), (-w + .12, h, .35))):
        lo, hi = v3(lo), v3(hi)
        g.parts.append(Part(g._name("strap"), c + Rm @ ((lo + hi) / 2), (hi - lo) / 2, Rm, strap))
    # label card leaning on the coil outside
    card = M.WHITE.but(name="card", color=(226, 222, 206), density=10, edge=.06, pattern=None)
    n = d * .93 + np.array([0, .36, 0])
    n /= np.linalg.norm(n)
    F = facing(n)
    q = c + d * (w + .60) + F[:, 1] * .1
    g.parts.append(Part(g._name("card"), q, (2.1, 1.35, .05), F, card))
    stripe = np.ones((3, 42), bool)
    o = F[:, 2] * .05
    decal(g, q + o + F[:, 1] * .38, n, word("FALX"), .1, color=(196, 34, 30), name="brand")
    decal(g, q + o - F[:, 1] * .52, n, small(".325 X72"), .1, color=(40, 41, 46), name="size")
    decal(g, q + o - F[:, 1] * 1.1, n, stripe, .1, color=(40, 41, 46), name="stripe")
    return [(v, dict(density=6, dirt=.1, ground=False))]
