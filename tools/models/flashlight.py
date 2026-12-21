"""The 18 V site torch: a pistol-grip LED work light that stands on its battery pack, 32 px = 1 m (a fifth chunkier than real).

Front -x. The pack slides into the foot from the back; the grip rises from the foot with the switch under the index finger; the
round head sits in a fork on top of the grip (it pivots there: knurled knobs both sides) with a cast heat sink behind the reflector
and a fold-down hanging hook at the back. Painted like the tools (paint sheet, six colours); the pack keeps its own black and red.

Variant families: "Light": LightOff, LightOn (the lens glows); "Pack": PackSmall, PackLarge (which pack is fitted)."""
import numpy as np

from models.batterysmall import pack
from models.powercommon import BLACKGRIP, BODY, M, PAINT, PLASTIC, SOFT, W, brand, decal, loft, screw, small
from vkit.shape import Vehicle

YF = 3.4                                              # foot of the light: the top of either pack's rail
LX = 4.35                                             # the lens plane
HEAD = W(6.9, YF + 6.35)                              # centre line of the head
RL = 1.45                                             # lens radius


def ring(y, cx, rx, rz, k=.42):
    """Octagonal section of the grip at height y."""
    return [W(cx + a, y, b) for a, b in ((-rx, -rz * k), (-rx * k, -rz), (rx * k, -rz), (rx, -rz * k), (rx, rz * k), (rx * k, rz), (-rx * k, rz), (-rx, rz * k))]


def foot(g):
    rows = [ring(YF - .5, 8.0, 2.35, 1.62, .78), ring(YF + .4, 8.0, 2.35, 1.62, .78), ring(YF + .8, 8.3, 1.75, 1.35, .6)]
    loft(g, rows, BODY.but(name="foot", density=10), W(8, YF + .1), closed=True, name="foot")
    for s in (-1, 1):
        screw(g, W(9.55, YF - .05, s * 1.62), (0, 0, s), .15)
        screw(g, W(6.45, YF - .05, s * 1.62), (0, 0, s), .15)
        decal(g, W(8.0, YF - .05, s * 1.62), (0, 0, s), small("18V"), .085, color=(222, 222, 216), lift=.05, name="volts")
    g.box(W(5.6, YF - .4, -1.1), W(5.8, YF + .25, 1.1), SOFT, name="bumper")


def grip(g):
    P = PAINT.but(name="shell", density=10)
    rows = [ring(YF + .6, 8.55, 1.05, .86), ring(YF + 1.5, 8.5, .86, .76), ring(YF + 3.5, 8.25, .88, .76), ring(YF + 4.5, 8.1, 1.12, .92)]
    loft(g, rows, BLACKGRIP, W(8.4, YF + 2.6), closed=True, front=False, rear=False, name="grip")
    for k in range(5):                                # finger ridges on the front of the grip
        y = YF + 1.7 + k * .38
        x = 8.5 - .25 * (y - YF - 1.5) / 2.0 - .86
        g.box(W(x - .08, y, -.62), W(x + .14, y + .16, .62), SOFT, name="gripridge")
    # painted spine down the back, the switch under the index finger
    g.path([W(9.42, YF + .9), W(9.27, YF + 1.6), W(9.05, YF + 3.5), W(9.12, YF + 4.4)], .9, P, h=.3, up=(1, 0, 0), name="spine")
    g.box(W(7.2, YF + 3.6, -.55), W(7.75, YF + 4.25, .55), M.ACCENT.but(name="switch", density=12, paint="primary", wear=0), rot_=(0, 0, -6), name="switch")


def head(g):
    P = PAINT.but(name="head", density=10)
    cx, cy = HEAD[0], HEAD[1]
    # the fork on the grip and its pivot knobs
    loft(g, [ring(YF + 4.35, 8.1, 1.12, .92), ring(YF + 4.75, 7.5, .78, .9)], BODY, W(7.8, YF + 4.5), closed=True, name="yoke")
    g.box(W(6.8, YF + 4.45, -2.3), W(7.9, YF + 4.72, 2.3), BODY, name="forkbar")
    for s in (-1, 1):
        g.box(W(6.8, YF + 4.45, s * 2.05 - .25), W(7.9, cy, s * 2.05 + .25), BODY, name="fork")
        kn = PLASTIC.but(name="pivotknob", density=14, pattern=lambda q: np.where((np.arctan2(q.P[:, 1] - cy, q.P[:, 0] - 7.35) * 16 / 6.283) % 1 < .5, .7, 1.15) if abs(q.n[2]) < .5 else np.ones(len(q.P)))
        g.cyl(W(7.35, cy, s * 2.45), "z", .74, .3, kn, cap=PLASTIC, sides=12, name="pivotknob")
        g.cyl(W(7.35, cy, s * 2.62), "z", .34, .06, M.ACCENT.but(name="knobcap", paint="primary", density=12, wear=0), sides=8, name="knobcap")
    # head: rubber bumper and bezel round the lens, painted barrel, cast heat sink behind
    g.ring(W(LX + .1, cy), "x", 1.98, .36, .2, SOFT, sides=16, name="bumper")
    g.ring(W(LX + .45, cy), "x", 1.9, .5, .55, BODY.but(name="bezel", density=10), sides=16, name="bezel")
    g.cyl(W(LX + .69, cy), "x", 1.45, .06, BODY, sides=16, name="reflectorback")
    g.cyl(W(6.0, cy), "x", 1.7, 2.1, P, sides=16, name="barrel")
    sink = M.CASTALU.but(name="heatsink", color=(70, 72, 78), density=10)
    for k in range(5):
        g.cyl(W(7.2 + k * .3, cy), "x", 1.62 if k % 2 == 0 else 1.36, .18 if k % 2 == 0 else .14, sink, sides=16, name="fin")
    g.cyl(W(7.5, cy), "x", 1.36, 1.2, sink, sides=16, name="sinkcore")
    g.cyl(W(8.55, cy), "x", 1.15, .5, BODY, sides=12, name="endcap")
    for s in (-1, 1):
        brand(g, W(5.75, cy + .25, s * 1.7), (0, 0, s), .045)
    # fold-down hanging hook at the back
    st = M.STEEL.but(name="hook", color=(150, 154, 162), density=12)
    g.path([W(8.75, cy + .55), W(9.15, cy + .75), W(9.35, cy + .2), W(9.25, cy - .45), W(8.95, cy - .7)], .18, st, h=.3, name="hook")


def lens(v):
    cx, cy = LX, HEAD[1]

    def face(on):
        def f(c):
            r = np.hypot(c.P[:, 1] - cy, c.P[:, 2] - 8.0) / RL
            a = np.arctan2(c.P[:, 1] - cy, c.P[:, 2] - 8.0)
            facets = ((a / (2 * np.pi) * 16) % 1 < .5) & (r > .3)
            m = np.where(facets, .86, 1.0) * (1.0 - .32 * np.clip(r - .25, 0, 1)) * np.where((r * 5) % 1 < .18, .82, 1.0)
            col = np.array([[208., 210, 206]]) * m[:, None]
            led = r < .2
            col = np.where(led[:, None], np.array([[236., 226, 160]]), col)
            col = np.where(((r < .27) & (r >= .2))[:, None], np.array([[60., 60, 64]]), col)          # the LED's dark collar
            if on:
                col = 112 + .56 * col
                col = np.where(led[:, None], np.array([[255., 255, 240]]), col)
            return col
        return f
    off = M.Mat("lens", (208, 210, 206), pattern=face(False), grain=.01, mottle=0, edge=0, ao=.4, dirt=.2, density=16, reflect="weak")
    on = M.Mat("lenson", (255, 252, 236), pattern=face(True), grain=.005, mottle=0, edge=0, ao=0, dirt=0, density=16, glow=255)
    for name, m in (("LightOff", off), ("LightOn", on)):
        g = v.group(name, W(cx, cy))
        g.cyl(W(cx + .3, cy), "x", RL, .1, m, sides=16, name="lens")


def packs(v):
    for name, H in (("PackSmall", 2.5), ("PackLarge", 3.4)):
        g = v.group(name, W(8, YF - H / 2))
        pack(g, 8.0 - 2.2, YF - H, 4.4, H, 3.0, "2.0AH" if H < 3 else "5.0AH", split=1.02 if H < 3 else 1.92)


def build():
    v = Vehicle("flashlight")
    g = v.group("Body", W(8, YF + 3))
    foot(g)
    grip(g)
    head(g)
    lens(v)
    packs(v)
    up = np.array([8.1 - 8.55, 3.75, 0])
    opts = dict(density=8, dirt=.15, ground=False, variants={"Light": ["LightOff", "LightOn"], "Pack": ["PackSmall", "PackLarge"]},
                anchors=dict(gripR=W(8.42, YF + 2.6), gripRdir=tuple(up / np.linalg.norm(up)), lamp=W(LX + .25, HEAD[1]), beamDir=(-1, 0, 0),
                             base=W(8, YF - 2.56), baseLarge=W(8, -.06), pivot=W(7.35, HEAD[1])))
    return [(v, opts)]
