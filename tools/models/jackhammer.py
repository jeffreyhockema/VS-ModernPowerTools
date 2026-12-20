"""The jackhammer: a petrol demolition hammer for rock, held level at the hip, 32 px = 1 m.

Chisel and barrel along -x; upright single-cylinder engine on the gear case behind them: starter on the operator's left, muffler on
the right, tank on top at the back; sprung D-handle behind, bail handle over the barrel."""
import math

import numpy as np

from models import chainsaw as C
from models.powercommon import M, P2, PAINT, PAINT2, PHASES, PLASTIC, SOFT, STEEL, W, decal, loft, octo, ribs, screw, shell, small, soft_grip, trigger, v3, word
from models.sawcommon import CORD, MAG, cap, dome, hexnut, on_facet, settle
from vkit.shape import Vehicle

Y = 3.1                                              # axis of the chisel
STROKE = (0.0, .32, .62, .28)                        # how far the chisel is out, per phase
CAST = M.CASTALU.but(name="hammercast", color=(120, 123, 130), grain=.05, edge=.2, density=6)
DARK = M.PLASTIC_BLACK.but(name="well", color=(19, 19, 22), edge=0, density=6)


def chisel(v):
    """Hexagonal shank and a self-sharpening point, in four positions of the stroke."""
    steel = M.STEEL.but(name="chisel", color=(120, 124, 132), density=8, grain=.05, wear=0, edge=.3)
    bright = M.STEEL.but(name="chiseltip", color=(196, 200, 208), density=10, wear=0, edge=.3)
    for k, d in enumerate(STROKE):
        g = v.group(PHASES[k], W(-4, Y))
        if k:
            for p in base:
                q = p.copy(p.name + f"c{k}")
                q.c = q.c + np.array([-d, 0, 0])
                g.parts.append(q)
            continue
        g.tube(W(-8.6, Y), W(-2.2, Y), .52, steel, sides=8, name="shank")
        g.cyl(W(-3.5, Y), "x", .86, .5, steel, sides=12, name="collar")
        rows = [octo(x, Y, r, r, k=.5) for x, r in ((-12.6, .10), (-11.6, .38), (-8.5, .66))]
        loft(g, rows, steel, W(-10, Y), closed=True, name="point")
        for a in (0, 90, 180, 270):                   # ground flutes down to the tip
            c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
            g.beam(W(-12.55, Y + .06 * c, .06 * s), W(-9.6, Y + .62 * c, .62 * s), .2, .16, bright, up=(0, c, s), name="flute")
        base = g.parts


def hammer(g):
    # nose: rubber-lined retainer with its lever, then the barrel
    g.cyl(W(-1.9, Y), "x", 1.15, .7, SOFT, sides=12, name="dustcap")
    shell(g, [(-1.6, Y, 1.2, 1.2), (-.9, Y, 1.5, 1.5), (.6, Y, 1.55, 1.55), (1.0, Y, 1.85, 1.85)], M.DARKMETAL.but(wear=.04, density=7), name="retainer")
    g.beam(W(-.9, Y + 1.55, -.7), W(.5, Y + 1.75, -.7), .3, .3, STEEL, name="latch", ext=.1)
    g.beam(W(-.9, Y + 1.55, .7), W(.5, Y + 1.75, .7), .3, .3, STEEL, name="latch", ext=.1)
    g.beam(W(-.95, Y + 1.6, -.9), W(-.95, Y + 1.6, .9), .36, .36, M.ACCENT.but(name="latchbar", density=10, paint="primary", wear=0), name="latchbar")
    shell(g, [(.9, Y, 1.95, 1.95), (1.5, Y, 2.15, 2.15), (5.6, Y, 2.3, 2.3), (6.4, Y, 2.6, 2.6)], PAINT.but(name="barrel", density=9), name="barrel")
    for k in range(4):                                # cooling ribs round the barrel
        g.cyl(W(2.1 + k * .5, Y), "x", 2.36, .2, CAST, sides=16, name="barrelrib")
    for a in range(4):                                # tie rods between nose and gear case
        t = math.radians(45 + 90 * a)
        c, s = 2.12 * math.cos(t), 2.12 * math.sin(t)
        g.tube(W(.5, Y + c, s), W(6.3, Y + c, s), .2, STEEL, sides=8, name="rod")
        hexnut(g, W(.65, Y + c, s), (-1, 0, 0), .3, .26, washer=False, stud=True)
    for s in (-1, 1):
        decal(g, W(3.0, Y - 1.35, s * 1.9), (0, -.5, s), small("HX-28"), .1, slot=P2, name="size")
    # gear case under the engine
    rows = []
    for x, y0, y1, w in ((6.2, .7, 5.4, 2.2), (7.0, .35, 5.8, 2.55), (12.6, .35, 5.8, 2.55), (13.6, .8, 5.4, 2.2)):
        c = .55
        rows.append([W(x, y0, -w + c), W(x, y0 + c, -w), W(x, y1 - c, -w), W(x, y1, -w + c), W(x, y1, w - c), W(x, y1 - c, w), W(x, y0 + c, w), W(x, y0, w - c)])
    loft(g, rows, CAST, W(9.9, 3), closed=True, name="gearcase")
    for x in (7.7, 9.1, 10.5, 11.9):
        g.box(W(x, .5, -2.68), W(x + .26, 5.3, 2.68), CAST, name="caserib")
    for x in (7.3, 12.5):
        for s in (-1, 1):
            for y in (1.1, 4.9):
                screw(g, W(x, y, s * 2.55), (0, 0, s), .2)
    g.box(W(7.4, .05, -2.0), W(8.2, .4, 2.0), SOFT, name="skid")
    g.box(W(11.6, .05, -2.0), W(12.4, .4, 2.0), SOFT, name="skid")


def engine(g):
    # cylinder with fins, leaning forward over the case, under the hood
    g.box(W(7.0, 5.6, -1.7), W(9.4, 9.0, 1.7), M.ENGINE.but(name="cylinder", density=6), name="cylinder")
    for k in range(7):
        g.box(W(6.5, 5.85 + k * .46, -2.1), W(9.6, 6.05 + k * .46, 2.1), C.FINS, name="fin")
    # spark plug to the front
    g.tube(W(6.6, 8.5), W(5.7, 8.8), .34, M.RUBBER, sides=8, name="boot")
    g.path([W(5.8, 8.8), W(5.6, 9.2, .3), W(6.2, 9.7, 1.0), W(7.4, 9.6, 1.9)], .24, M.RUBBER, name="lead")
    # hood over the cylinder and the filter behind it
    rows = []
    for x, yb, ys, yt, ws, wt in ((6.6, 8.3, 8.9, 9.5, 2.1, 1.4), (7.5, 8.0, 9.2, 10.1, 2.45, 1.7), (10.4, 6.2, 9.2, 10.2, 2.6, 1.8), (12.9, 5.9, 8.6, 9.5, 2.5, 1.6), (13.5, 6.0, 8.0, 8.6, 2.1, 1.3)):
        rows.append([W(x, yb, -ws), W(x, ys, -ws), W(x, yt, -wt), W(x, yt, wt), W(x, ys, ws), W(x, yb, ws)])
    f = loft(g, rows, PAINT.but(name="hood"), W(10, 7.5), back=PLASTIC, name="hood")
    g.box(W(10.1, 5.7, -2.2), W(13.2, 7.2, 2.2), PLASTIC, name="carb")
    for k in range(5):
        g.box(W(7.7 + k * .5, 10.06, -1.1), W(7.95 + k * .5, 10.22, 1.1), DARK, rot_=(0, 0, 2), name="slot")
    g.box(W(11.0, 9.2, -1.72), W(11.35, 10.12, 1.72), PAINT2, rot_=(0, 0, -20), name="hoodband")
    for k in (5, 9):
        on_facet(g, f[k], word("FALX"), .085, name="badge")
    # muffler on the right, outlet forward
    g.box(W(6.2, 5.9, -4.2), W(9.4, 8.2, -2.2), C.MUFF, name="muffler")
    g.box(W(6.45, 6.15, -4.45), W(9.15, 7.95, -4.1), C.MUFF, name="muffler")
    for k in range(5):
        g.box(W(6.8 + k * .45, 6.4, -4.52), W(6.98 + k * .45, 7.7, -4.42), C.MUFF.but(name="press", color=(100, 92, 88)), name="press")
    o = W(6.2, 7.0, -3.4)
    d = v3((-.9, .1, -.42)) / np.linalg.norm((-.9, .1, -.42))
    g.tube(o, o + d * .8, .4, M.EXHAUST.but(name="outlet", density=10, color=(120, 108, 100)), sides=8, name="outlet")
    g.box(W(6.0, 8.3, -4.4), W(9.6, 8.44, -2.1), M.DARKMETAL.but(wear=0, density=6), rot_=(4, 0, 0), name="shield")
    # starter on the left
    out = [(7.6, 2.6), (6.7, 3.8), (6.6, 6.3), (7.6, 7.5), (11.6, 7.5), (12.7, 6.3), (12.8, 3.8), (11.8, 2.6)]
    dome(g, out, 2.5, 3.7, .6, PAINT.but(name="starter"), name="starter", back=False)
    F = 3.7
    gc = W(9.7, 4.75, F)
    g.cyl(gc + v3((0, 0, .01)), "z", 1.5, .08, DARK, sides=16, name="fanwell")
    g.ring(gc + v3((0, 0, .06)), "z", 1.64, .22, .3, PAINT2, sides=16, name="fanring", skip=("down",))
    g.radial(gc, "z", 12, lambda h: h.beam(gc + v3((.1, .58, .08)), gc + v3((.3, 1.48, .08)), .14, .16, PAINT, up=(0, 0, 1), name="vane", skip=("east", "west", "down")))
    g.cyl(gc + v3((0, 0, .14)), "z", .56, .26, PAINT, sides=12, name="fanhub")
    for x, y in ((7.5, 6.5), (7.5, 3.6), (11.9, 3.6), (11.9, 6.5)):
        screw(g, W(x, y, F - .01), (0, 0, 1), .17)
    # tank cap on the case's right
    cap(g, W(11.3, 4.0, -2.6), (0, 0, -1), .8, .4)


def handles(g):
    T = PLASTIC.but(name="handle", density=6, color=(46, 47, 52))
    # two arms on springs, the upright grip between them
    spr = M.STEEL.but(name="avspring", color=(186, 190, 198), density=10, wear=0, edge=.3)
    for y in (1.7, 7.6):
        g.coil(W(13.4, y, 0), W(14.9, y, 0), .62, .2, 4, spr, segs=8, name="avspring")
        g.cyl(W(14.0, y), "x", .34, 1.2, SOFT, sides=8, name="buffer")
    g.path([W(14.7, 7.6), W(16.6, 7.75), W(18.1, 7.3), W(18.65, 6.5)], 1.15, T, round_=True, name="yoke")
    g.path([W(14.7, 1.7), W(16.9, 1.55), W(18.2, 1.9), W(18.75, 2.7)], 1.15, T, round_=True, name="yoke")
    soft_grip(g, W(18.72, 2.6), W(18.62, 6.6), .66, period=.42)
    g.box(W(14.6, .95, -.95), W(15.5, 8.35, .95), T, name="yokeplate")
    for s in (-1, 1):
        for y in (2.8, 4.65, 6.5):
            g.box(W(14.8, y - .6, s * .95 - .06), W(15.3, y + .6, s * .95 + .06), DARK, name="lightening")
    trigger(g, W(18.05, 6.2), W(17.95, 4.6), .62, up=(1, 0, 0))
    # bail handle over the barrel
    tube = C.TUBE
    pts = [W(4.6, Y - .2, -2.5), W(4.4, 6.0, -3.0), W(4.2, 7.6, -2.6), W(4.1, 8.1, -1.8), W(4.1, 8.1, 2.4), W(4.2, 7.6, 3.2), W(4.4, 6.0, 3.5), W(4.6, Y - .2, 2.5)]
    for k, (a, b) in enumerate(zip(pts[:-1], pts[1:])):
        grip = k == 3
        g.tube(a, b, .54 if grip else .42, ribs(a, b) if grip else tube, sides=8, name="bail", ext=.14)
    for s in (-1, 1):
        g.cyl(W(4.6, Y - .2, s * 2.45), "z", .75, .5, CAST, sides=12, name="bailfoot")
        hexnut(g, W(4.6, Y - .2, s * 2.7), (0, 0, s), .36, .3)


def build():
    v = Vehicle("jackhammer")
    g = v.group("Body", W(8, 4))
    hammer(g)
    engine(g)
    handles(g)
    chisel(v)
    c0, c1 = C.cord(v, W(11.3, 7.7, 3.0))
    settle(v, "bail", "trigger", "yoke")
    opts = dict(density=6, dirt=.22, ground=False, variants={"Chain": PHASES, "Cord": CORD},
                anchors=dict(gripR=W(18.7, 4.8), gripRdir=(0, 1, 0), gripL=W(4.1, 8.1, .5), gripLdir=(0, 0, -1), cut=W(-12.6, Y), exhaust=W(5.4, 7.1, -3.8), exhaustDir=(-.9, .1, -.42), cord=c0, cordEnd=c1))
    return [(v, opts)]
