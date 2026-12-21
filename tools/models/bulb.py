"""A bare Edison bulb on a twisted cloth cord, hanging from a porcelain ceiling rose: a block, 16 px = 1 m, a little chunkier than
real (an ST64 bulb, 6.4 x 14 cm). The rose sits against the block's top face (y = 16), the cord hangs 7 px, the bulb's middle
is at y = 5.3. Round, so it has no front.

The glass is amber and partly see-through (alpha 0.4, rim and glints solid): give the block a blending render pass
(Transparent / BlendNoCull) to see the squirrel-cage filament through it; in an opaque pass only the solid glints remain.
Variant family "Light": LightOff (filament dark, glass clear) / LightOn (filament and glass glowing)."""
import math

import numpy as np

from models.blockcommon import drum
from models.sawcommon import loft
from vkit import mats as M
from vkit.shape import Vehicle, v3

C = (8, 0, 8)
PORC = M.Mat("porcelain", (232, 230, 222), grain=.015, mottle=.02, edge=.1, density=24, dirt=.4, reflect="mild")
BRASS = M.BRASS.but(name="brass", density=28, wear=0, edge=.16)
KNURL = BRASS.but(name="knurl", pattern=lambda c: np.where((np.arctan2(c.P[:, 2] - 8, c.P[:, 0] - 8) / (2 * math.pi) * 24) % 1 < .45, .7, 1.12)
                  if abs(c.n[1]) < .5 else np.ones(len(c.P)))
THREAD = M.Mat("thread", (178, 176, 168), density=36, edge=.05, reflect="medium",
               pattern=lambda c: np.where((c.P[:, 1] / .1) % 1 < .45, .62, 1.1) if abs(c.n[1]) < .5 else np.ones(len(c.P)))
CLOTH = M.Mat("cloth", (52, 42, 36), grain=.1, mottle=.04, edge=.05, density=40, dirt=.2,
              pattern=lambda c: np.where(((c.st[:, 0] + c.st[:, 1]) / .07) % 1 < .5, .82, 1.1))

ROSE_Y = 15.05                       # bottom of the rose's cord grip
SOCK = (6.9, 7.85)                   # socket body
NECK = 6.55                          # top of the glass
PROFILE = [(NECK + .05, .3), (6.25, .42), (5.85, .6), (5.35, .7), (4.85, .66), (4.5, .48), (4.3, .2)]
MID = 5.3


def rose(g):
    drum(g, (8, 15.82, 8), "y", .95, .36, PORC, sides=16, name="rosebase")
    drum(g, (8, 15.47, 8), "y", .64, .38, PORC, sides=12, name="rosecover")
    drum(g, (8, 15.18, 8), "y", .24, .3, PORC, sides=8, name="cordgrip")
    g.radial((8, 15.6, 8), "y", 2, lambda h: h.cyl((8.75, 15.6, 8), "y", .1, .08, BRASS, sides=8, name="screw"), start=30)


def cord(g):
    top, bot = v3((8, ROSE_Y + .05, 8)), v3((8, SOCK[1] + .3, 8))
    g.radial(C, "y", 2, lambda h: h.coil(top, bot, .085, .17, 10, CLOTH, segs=4, name="strand"))


def socket(g):
    drum(g, (8, SOCK[1] + .14, 8), "y", .26, .3, BRASS, sides=8, name="socketcap")
    drum(g, (8, (SOCK[0] + SOCK[1]) / 2, 8), "y", .42, SOCK[1] - SOCK[0], BRASS, sides=12, name="socket")
    g.cyl((8, SOCK[0] + .1, 8), "y", .47, .26, KNURL, cap=BRASS.but(edge=0), sides=12, name="collar")
    g.cyl((8.44, 7.55, 8), "x", .07, .14, BRASS, sides=4, name="grubscrew")
    # the bulb's screw base showing under the collar, the tip contact inside
    g.cyl((8, (NECK + SOCK[0]) / 2, 8), "y", .31, SOCK[0] - NECK + .02, THREAD, cap=THREAD.but(pattern=None), sides=12, name="base")
    g.cyl((8, NECK + .03, 8), "y", .29, .08, M.Mat("insulator", (30, 30, 32), density=36, edge=0), sides=12, name="insulator", caps=False)
    # glass stem and the support wires (always there, they do not light)
    stem = M.Mat("stem", (214, 206, 186), density=40, edge=.05, ao=.2, dirt=0)
    g.cyl((8, 6.05, 8), "y", .09, .9, stem, sides=8, name="stem")
    drum(g, (8, 6.5, 8), "y", .22, .12, stem, sides=8, name="flare")
    wire = M.Mat("wire", (150, 146, 140), density=40, edge=0, ao=.2)
    g.radial(C, "y", 6, lambda h: h.beam((8, 5.5, 8), (8.28, 5.66, 8), .04, .04, wire, name="spoke"))
    g.radial(C, "y", 6, lambda h: h.beam((8, 4.98, 8), (8.28, 4.9, 8), .04, .04, wire, name="spoke"))
    g.cyl((8, 5.25, 8), "y", .05, .6, wire, sides=4, name="centrewire")


def glass_alpha(body):
    """`body` everywhere, solid on two upright glints facing the front left and on the frosted neck (world positions, so the
    streaks run across the facets)."""
    def f(c):
        a = np.full(len(c.P), body)
        phi = np.degrees(np.arctan2(c.P[:, 2] - 8, c.P[:, 0] - 8))
        y = c.P[:, 1]
        a[np.abs(phi - 135) < 9] = 1.0
        a[(np.abs(phi - 158) < 4) & (y > MID - .1)] = 1.0
        a[np.abs(phi + 60) < 3] = np.maximum(a[np.abs(phi + 60) < 3], .7)
        a[y > NECK - .28] = np.maximum(a[y > NECK - .28], .8)
        return a
    return f


def glass(g, on):
    col = (255, 242, 205) if on else (222, 178, 112)   # lit: near white, so that it reads as burning at night
    m = M.Mat("glass" + ("on" if on else "off"), col, grain=.02, mottle=.0, edge=0, ao=0 if on else .3, dirt=.1, density=26,
              glow=255 if on else 0, reflect=None if on else "strong")
    ga = glass_alpha(.88 if on else .4)
    n = 10
    rows = [[v3((8 + r * math.cos(2 * math.pi * k / n), y, 8 + r * math.sin(2 * math.pi * k / n))) for k in range(n)] for y, r in PROFILE]
    parts = loft(g, rows, m, (8, MID, 8), closed=True, front=False, rear=True, th=.05, ew=.07, crease=40, name="glass")
    for p in parts:                       # the facet's outline cut, and the glass's own see-through on top of it
        for f, q in [("mat", p.mat)] + [(k, q) for k, q in p.face_mats.items()]:
            cut = q.alpha
            nm = q.but(alpha=(lambda c, cut=cut: ga(c) * (cut(c) if cut is not None else 1.0)))
            if f == "mat":
                p.mat = nm
            else:
                p.face_mats[f] = nm
    yb, rb = PROFILE[-1]
    g.cyl((8, yb - .07, 8), "y", .07, .14, m, sides=4, name="nub")


def filament(g, on):
    col = (255, 236, 190) if on else (96, 72, 52)
    m = M.Mat("filament" + ("on" if on else "off"), col, grain=0, mottle=0, edge=0, ao=0, dirt=0, density=40, glow=255 if on else 0)
    # six hairpin loops of the squirrel cage between the two spoke stars
    g.radial(C, "y", 6, lambda h: h.beam((8.28, 5.68, 8), (8.28, 4.88, 8), .07, .07, m, name="filament"))


def build():
    v = Vehicle("bulb")
    g = v.group("Body", C)
    rose(g)
    cord(g)
    socket(g)
    for name, on in (("LightOff", False), ("LightOn", True)):
        h = v.group(name, C)
        filament(h, on)
        glass(h, on)
    anchors = dict(lamp=(8, MID, 8), ceiling=(8, 16, 8))
    return [(v, dict(density=24, dirt=.05, dirt_height=1.5, ground=False, kind="block", anchors=anchors,
                     variants={"Light": ["LightOff", "LightOn"]}))]
