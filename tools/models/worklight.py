"""FALX twin LED work light on its tripod, a block: 16 px = 1 m, 1.6 m tall (the T-bar's top at y = 25.4, so it stands
1.6 blocks high), legs within the block (feet 6.8 px from the pole).

Front -X: the two LED heads hang from a T-bar on the telescopic pole, tilted 15 degrees down; die-cast fins at their backs.
The tripod: three folding legs (one pointing back, +X) with braces to a sliding collar. The 18 V pack hangs under a dock on
the front of the lower pole, rail up, as on a tool, its charge lights to the front (packs of batterysmall.py, halved).
Variant families: "Light" LightOff / LightOn, "Pack" PackNone / PackSmall / PackLarge."""
import math

import numpy as np

from models.batterysmall import CASE, RAIL, TOP, pack
from models.blockcommon import drum, rocker, scaled
from models.sawcommon import P2, decal, word
from vkit import mats as M
from vkit.shape import Vehicle, rot, v3

D = 12
PAINT = M.PAINT.but(name="housing", density=D, wear=.06, edge=.14)
LEGS = M.BLACKMETAL.but(name="legs", density=D, wear=.15, edge=.2)
POLE = M.BLACKMETAL.but(name="pole", density=D, wear=.1, edge=.18, reflect="mild")
ALU = M.ALU.but(name="mast", density=D, pattern=M.brushed(1, .06))
FINS = M.Mat("fins", (70, 72, 78), grain=.04, mottle=.04, edge=.2, density=D, reflect="mild")
KNOB = M.PLASTIC_BLACK.but(name="knob", density=20, edge=.2)
RUB = M.RUBBER.but(density=D)

TILT = 15.0                         # heads tilted down
YB = 25.0                           # T-bar centre
YP = 23.1                           # head pivots
XH = 7.55                           # head centre (x)
ZH = 2.6                            # head centres at z = 8 -/+ ZH
HW, HH = 2.0, 1.6                   # half width, half height of a head
XD, YD = 7.55, 10.2                 # dock: its front-to-back line and the underside the pack hangs from
PACKS = {"PackSmall": (4.4, 2.5, 3.0, "2.0AH", 1.02), "PackLarge": (4.4, 3.4, 3.0, "5.0AH", 1.92)}   # as batterysmall / batterylarge


def tripod(g):
    c = (8, 0, 8)

    def leg(h):
        top, foot = v3((8.65, 7.35, 8)), v3((14.8, .42, 8))
        h.beam(top, foot, .42, .42, LEGS, name="leg", ext=.1)
        d = (foot - top) / np.linalg.norm(foot - top)
        h.beam(foot - d * .35 + (0, -.12, 0), foot + d * .25 + (0, -.12, 0), .58, .5, RUB, name="foot")
        h.box((8.25, 7.0, 7.62), (8.95, 7.7, 8.38), LEGS, name="lug")
        h.cyl((8.75, 7.35, 8), "z", .14, .9, M.STEEL.but(density=24), sides=8, name="pin")
        b0, b1 = v3((8.5, 5.0, 8)), top + (foot - top) * .62
        h.beam(b0, b1, .2, .3, LEGS, name="brace", ext=.05)
        h.box((8.3, 4.75, 7.7), (8.7, 5.25, 8.3), LEGS, name="bracelug")
    g.radial(c, "y", 3, leg)
    drum(g, (8, 7.35, 8), "y", .62, .9, LEGS, name="hub")
    drum(g, (8, 5.0, 8), "y", .55, .65, LEGS, name="collar")
    # knob that locks the sliding collar
    g.tube((7.5, 5.0, 8), (6.95, 5.0, 8), .1, M.STEEL.but(density=24), sides=4, name="collarscrew")
    drum(g, (6.85, 5.0, 8), "x", .3, .22, KNOB, name="collarknob")


def mast(g):
    g.tube((8, 4.6, 8), (8, 15.6, 8), .42, POLE, sides=8, name="pole", cap=POLE)
    g.tube((8, 15.2, 8), (8, YB - .1, 8), .3, ALU, sides=8, name="mast")
    # flip clamp between the two
    drum(g, (8, 15.55, 8), "y", .56, .7, M.PLASTIC_BLACK.but(name="clamp", density=D), name="clamp")
    g.beam((8.45, 15.75, 8), (9.25, 15.35, 8), .42, .2, M.ACCENT.but(name="lever", density=20, paint="primary", wear=0), name="lever")
    # T-bar and its junction, the cable from the heads down to the dock
    g.box((7.55, YB - .55, 7.55), (8.45, YB + .4, 8.45), M.PLASTIC_BLACK.but(name="junction", density=D), name="junction")
    g.beam((8, YB, 8 - ZH - HW - .45), (8, YB, 8 + ZH + HW + .45), .4, .4, ALU.but(name="tbar", pattern=M.brushed(2, .06)), name="tbar")
    for s in (-1, 1):
        drum(g, (8, YB, 8 + s * (ZH + HW + .5)), "z", .24, .12, KNOB, sides=8, name="barcap")
    cab = M.RUBBER.but(name="cable", density=D)
    g.path([v3((8.35, YB - .5, 8)), v3((8.5, 20.0, 8)), v3((8.48, 16.4, 8)), v3((8.6, 15.2, 8)), v3((8.55, 12.0, 8)), v3((8.0, YD + .75, 8))], .2, cab, name="cable")
    for y in (19.0, 13.5):
        g.box((8.2, y - .15, 7.72), (8.72, y + .15, 8.28), M.PLASTIC_BLACK.but(name="clip", density=D), name="clip")


def head(g, s):
    """One LED head at z = 8 + s ZH: housing, bezel, cooling fins behind, yoke with its knob. The lens is drawn by lens()."""
    zc = 8 + s * ZH
    piv = (XH + .2, YP, zc)

    def b(lo, hi, mat, name, **kw):
        return g.box(lo, hi, mat, rot_=(0, 0, TILT), pivot=piv, name=name, **kw)
    b((XH - .3, YP - HH, zc - HW), (XH + .35, YP + HH, zc + HW), PAINT, "housing")
    bez = M.PLASTIC_BLACK.but(name="bezel", density=20, edge=.2)
    for y0, y1 in ((YP + HH - .22, YP + HH + .02), (YP - HH - .02, YP - HH + .22)):
        b((XH - .45, y0, zc - HW - .02), (XH - .22, y1, zc + HW + .02), bez, "bezel")
    for zz in (zc - HW - .02, zc + HW - .2):
        b((XH - .45, YP - HH + .2, zz), (XH - .22, YP + HH - .2, zz + .22), bez, "bezel")
    for k in range(8):
        y = YP - HH + .18 + k * (2 * HH - .36) / 7
        b((XH + .3, y - .07, zc - HW + .2), (XH + .8, y + .07, zc + HW - .2), FINS, "fin")
    b((XH + .3, YP - HH + .1, zc - .25), (XH + .85, YP + HH - .1, zc + .25), FINS, "finspine")
    # carry handle on top of the head
    b((XH - .05, YP + HH, zc - 1.25), (XH + .2, YP + HH + .55, zc - 1.0), PAINT, "handlepost")
    b((XH - .05, YP + HH, zc + 1.0), (XH + .2, YP + HH + .55, zc + 1.25), PAINT, "handlepost")
    b((XH - .08, YP + HH + .4, zc - 1.25), (XH + .23, YP + HH + .66, zc + 1.25), M.PLASTIC_BLACK.but(name="handle", density=D), "handle")
    # yoke from the T-bar down to the pivots at both sides, knobs outside
    yk = M.STEEL.but(name="yoke", color=(60, 62, 68), density=D, wear=.1)
    for zz in (zc - HW - .22, zc + HW + .22):
        g.box((XH - .17 + .45, YP - .2, zz - .1), (XH + .17 + .45, YB - .2, zz + .1), yk, name="yokearm")
        drum(g, (XH + .2, YP, zz), "z", .26, .3, yk, sides=8, name="yokeboss")
    g.box((XH - .17 + .45, YB - .25, zc - HW - .32), (XH + .17 + .45, YB - .12, zc + HW + .32), yk, name="yoketop")
    zo = zc + s * (HW + .55)
    drum(g, (XH + .2, YP, zo), "z", .38, .3, KNOB, sides=8, name="headknob")
    g.radial((XH + .2, YP, zo), "z", 5, lambda h: h.box((XH + .2 - .1, YP + .25, zo - .14), (XH + .2 + .1, YP + .52, zo + .14), KNOB, name="knoblobe"))
    # badge on the housing's top bezel
    if s > 0:
        R = rot(0, 0, TILT)
        p = v3(piv) + R @ v3((-.655, HH - .11, 0))
        decal(g, p, R @ v3((-1, 0, 0)), word("FALX"), .05, slot=P2, up=R @ v3((0, 1, 0)), name="logo")


def _chips(on):
    def f(c):
        s, t = c.st[:, 0], c.st[:, 1]
        w, h = c.size
        if c.n @ np.array([-1.0, 0, 0]) < .5:
            return np.ones(len(s))
        nx, ny = 6, 4
        u, v = (s / w * nx) % 1, (t / h * ny) % 1
        d = np.hypot(u - .5, (v - .5) * h / ny / (w / nx))
        chip = d < .22
        ring = (d > .3) & (d < .42)
        if on:
            return np.where(chip, 1.12, np.where(ring, .84, .95))
        return np.where(chip, 1.1, np.where(ring, .7, .9))
    return f


def lens(g, on):
    off = M.Mat("lens", (206, 204, 190), grain=.01, mottle=.01, edge=0, ao=.4, dirt=.2, density=22, pattern=_chips(False))
    lit = M.Mat("lenson", (255, 250, 232), grain=.0, mottle=.0, edge=0, ao=0, dirt=0, glow=255, density=22, pattern=_chips(True))
    m = lit if on else off
    for s in (-1, 1):
        zc = 8 + s * ZH
        g.box((XH - .38, YP - HH + .2, zc - HW + .2), (XH - .28, YP + HH - .2, zc + HW - .2), m, rot_=(0, 0, TILT), pivot=(XH + .2, YP, zc), name="lens")


def dock(g):
    """Moulded dock clamped round the lower pole, the pack's rail slides into it from the front."""
    house = CASE.but(name="dock", density=14)
    g.box((XD - 2.25, YD, 8 - .95), (8.55, YD + .75, 8 + .95), house, name="dock")
    g.box((XD - 2.3, YD + .55, 8 - .98), (XD - .6, YD + .8, 8 + .98), TOP.but(name="dockred", density=14), name="dockred")
    drum(g, (8, YD + .38, 8), "y", .6, 1.15, house, name="dockclamp")
    g.tube((8.6, YD + .4, 8), (9.1, YD + .4, 8), .12, M.STEEL.but(density=24), sides=4, name="dockscrew")
    drum(g, (9.25, YD + .4, 8), "x", .32, .25, KNOB, name="dockknob")
    rocker(g, XD - 2.25, YD + .38, 8.45, w=.3, h=.42, mat=M.Mat("power", (40, 41, 46), density=30, edge=.15))
    drum(g, (XD - 2.38, YD + .38, 7.55), "x", .2, .2, KNOB, sides=8, name="dimmer")
    g.box((XD - 2.15, YD - .03, 8 - .7), (XD - .05, YD + .02, 8 + .7), RAIL, name="dockslot")


def hung(g, name):
    L, H, Wd, cap, split = PACKS[name]

    def draw(t):
        pack(t, 8 - L / 2, 0, L, H, Wd, cap, split, led_off=True)
    # rail up, turned end for end: terminals towards the pole, its charge lights to the front
    scaled(g, draw, .5, (8, H, 8), (XD - 1.15, YD + .26, 8), rot(0, 180, 0), density=12)    # the rail inside the dock


def build():
    v = Vehicle("worklight")
    piv = (8, 0, 8)
    g = v.group("Body", piv)
    tripod(g)
    mast(g)
    head(g, -1)
    head(g, 1)
    dock(g)
    lens(v.group("LightOff", piv), False)
    lens(v.group("LightOn", piv), True)
    v.group("PackNone", piv)
    for n in PACKS:
        hung(v.group(n, piv), n)
    a = math.radians(TILT)
    fx, fy = XH + .2 - .53 * math.cos(a), YP - .53 * math.sin(a)          # middle of a lens face, turned with its head
    anchors = dict(lamp=(fx, fy, 8), lampL=(fx, fy, 8 + ZH), lampR=(fx, fy, 8 - ZH), beamDir=(-math.cos(a), -math.sin(a), 0),
                   pack=(XD - 1.15, YD, 8), height=YB + .4)
    # one colour only: the block has no colour variants (gen_assets.js uses worklight-paint-red)
    return [(v, dict(density=D, dirt=.25, dirt_height=4.0, ground=True, kind="block", anchors=anchors, colors={"red": M.PALETTES["red"]},
                     variants={"Light": ["LightOff", "LightOn"], "Pack": ["PackNone", "PackSmall", "PackLarge"]}))]
