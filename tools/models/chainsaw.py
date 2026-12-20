"""The chainsaw: a professional 62 cc petrol saw with an 18 in bar, 32 px = 1 m.

Layout as on a real saw: bar, clutch and bucking spikes on the operator's right (-z), starter, caps and choke on the left,
muffler in front, fuel tank and rear handle as one spring-mounted unit behind the engine. W(x, y, w): w = distance to the left."""
import math

import numpy as np

from models.sawcommon import *  # noqa: F401,F403
from models.sawcommon import AC, BK, BOLT, CORD, MAG, P1, P2, PAINT, PAINT2, PLASTIC, SOFT, STEEL, WH, W, Loop, art, band, cap, chain, decal, dome, etch, facing, on_facet, guide_bar, hexnut, loft, pick, ribs, screw, settle, small, word
from vkit import mats as M
from vkit.shape import Vehicle, v3
from vkit.skin import grid, skin

BAR_Y, BAR_Z, BAR_R = 3.0, 5.25, 1.0
NOSE = -9.0                                          # centre of the bar's nose
SPROCKET = 7.2

# ------------------------------------------------------------------ graphics
CUT = band((8.2, 4.0), (10.6, 9.4))                  # slanted parting line between the hood and the filter cover
hood_gfx = pick((lambda c: CUT(c) < .16, BK), (lambda c: CUT(c) < -.0, P2),
                (lambda c: (CUT(c) > .42) & (CUT(c) < .68) & (c.P[:, 2] > 6.4), P2))
HOOD = PAINT.but(name="hood", graphics=hood_gfx)
STARTER = PAINT.but(name="starter")
CB = band((3.0, 1.75), (10.0, 2.75))
CLUTCH = PAINT.but(name="clutchcover", graphics=pick((lambda c: CB(c) < .1, BK), (lambda c: CB(c) < 0, P2)))
FINS = M.ENGINE.but(name="fins", color=(168, 170, 176), density=8, edge=.25, ao=.7)
MUFF = M.EXHAUST.but(name="muffler", density=8, edge=.2, color=(134, 126, 120),
                     pattern=lambda c: 1 + .35 * (M.vnoise(c.P, 1.6, 9) - .5))
TUBE = M.BLACKMETAL.but(name="handletube", color=(34, 35, 39), density=8, wear=0, edge=.25)


def engine(g):
    # ---- crankcase, oil tank, bar pad
    g.box(W(4.3, .9, -2.1), W(11.2, 5.0, 2.35), MAG, name="case")
    g.box(W(4.15, .75, -1.7), W(11.0, 1.1, 2.0), MAG.but(name="sump", color=(84, 86, 91)), name="sump")
    for x in (5.2, 6.6, 8.0, 9.4):                    # ribs under the case
        g.box(W(x, .55, -1.6), W(x + .3, .9, 1.9), MAG, name="rib")
    g.box(W(3.9, 1.0, -2.25), W(8.6, 5.0, -2.05), MAG.but(name="barpad", color=(136, 138, 143)), name="barpad")
    g.box(W(4.1, .85, 1.2), W(6.4, 3.4, 2.75), PLASTIC, name="oiltank")
    cap(g, W(5.05, 1.95, 2.72), (0, 0, 1), .78, .38)
    decal(g, W(5.05, 3.08, 2.75), (0, 0, 1), small("OIL"), .075, color=(206, 206, 200))
    # ---- cylinder under the hood: fins
    g.box(W(5.7, 4.9, -1.6), W(8.4, 7.9, 1.6), M.ENGINE.but(name="barrel", density=6), name="barrel")
    for k in range(6):
        y = 5.15 + k * .46
        g.box(W(5.4, y, -2.0), W(8.75, y + .2, 2.0 - .04 * k), FINS, name="fin")
    # ---- muffler in its guard, outlet forward and to the right
    g.box(W(2.95, 3.5, -1.15), W(4.5, 6.15, 1.55), MUFF, name="muffler")
    g.box(W(2.95, 3.75, -1.4), W(4.5, 5.95, 1.8), MUFF, name="muffler")
    g.box(W(2.72, 3.75, -1.15), W(3.0, 5.95, 1.55), MUFF, name="mufflerface")
    g.box(W(3.55, 3.42, -1.48), W(3.75, 6.2, 1.88), MUFF.but(name="seam", color=(112, 104, 100)), name="seam")
    for y in (4.0, 4.35):
        g.box(W(2.64, y, -.1), W(2.76, y + .16, 1.35), MUFF.but(name="press", color=(110, 102, 98)), name="press")
    for y, w in ((5.65, 1.25), (5.65, -.85), (3.95, -.85)):
        screw(g, W(2.72, y, w), (-1, 0, 0), .15)
    d = v3((-1, -.12, -.25))
    d /= np.linalg.norm(d)
    o = W(2.62, 5.0, -.1)
    g.tube(o - d * .1, o + d * .42, .42, M.EXHAUST.but(name="outlet", density=10, color=(120, 108, 100)), sides=8, name="outlet",
           cap=M.DARKMETAL.but(name="spark", color=(30, 28, 28), density=14, wear=0, edge=0, pattern=lambda c: np.where(((c.st[:, 0] / .16) % 1 < .4) | ((c.st[:, 1] / .16) % 1 < .4), 2.0, .5)))
    # heat shield between muffler and hood
    g.box(W(2.55, 6.2, -1.6), W(4.7, 6.34, 2.0), M.DARKMETAL.but(wear=0, density=6), rot_=(0, 0, 4), name="shield")
    # ---- bucking spikes: plate with four fangs beside the bar
    sp = M.STEEL.but(name="spike", color=(150, 153, 160), density=10, wear=0, edge=.25)
    for w, x0, y0, y1 in ((-2.12, 3.2, 1.1, 4.95), (-3.66, 3.25, 1.35, 4.75)):
        g.box(W(x0, y0, w - .1), W(x0 + .75, y1, w + .1), sp, name="spikeplate")
        q = (y1 - y0) / 4
        for k in range(4):
            y = y0 + (k + .5) * q
            tip = W(x0 - .78, y + .08, w)
            for j, dy in enumerate((-.30, .0, .30)):   # three bars running together in a point
                g.beam(W(x0 + .1, y + dy, w), tip, .18 - .02 * j, .3 if dy else .34, sp, name="fang", skip=("east", "west"))
    # ---- hood (top cover and air filter cover in one sweep)
    rows = []
    for x, yt, wt, ys, ws, yb, wb in ((4.35, 7.35, 1.15, 6.75, 1.75, 5.35, 1.95), (5.5, 8.5, 1.4, 7.6, 2.2, 5.25, 2.42), (8.6, 8.8, 1.5, 7.95, 2.35, 5.15, 2.55),
                                      (11.2, 8.45, 1.4, 7.6, 2.3, 5.2, 2.5), (12.7, 7.0, 1.0, 6.4, 1.7, 5.35, 2.0)):
        rows.append([W(x, yb, -wb), W(x, ys, -ws), W(x, yt, -wt), W(x, yt, wt), W(x, ys, ws), W(x, yb, wb)])
    hood = loft(g, rows, HOOD, W(8.5, 6.3), leave=((1, 4),), front=True, rear=True, back=PLASTIC, name="hood")
    # cooling window on the left: slats in front of the cylinder fins
    for k in range(2):
        y = 5.85 + k * .95
        a, b = W(5.45, y, 2.40 - .09 * k), W(8.65, y, 2.50 - .09 * k)
        g.beam(a, b, .2, .22, PAINT, name="slat")
    # grille slots on the hood top, over the cylinder
    for k in range(5):
        x = 5.95 + k * .42
        y = 8.5 + (x - 5.5) * .0968
        g.box(W(x, y - .06, -.95), W(x + .2, y + .035, .95), M.PLASTIC_BLACK.but(name="slot", color=(20, 20, 22), edge=0, density=8), rot_=(0, 0, 5.5), name="slot")
    # clips: two spring clips at the rear, one lock knob on top
    clip = M.BLACKMETAL.but(name="clip", density=10, wear=0, edge=.4, color=(52, 54, 60))
    g.box(W(9.35, 6.2, 2.32), W(10.35, 7.5, 2.62), clip, rot_=(-8, 0, 0), name="clip", sym=True)
    g.box(W(9.5, 7.15, 2.32), W(10.2, 7.35, 2.74), BOLT, rot_=(-8, 0, 0), name="clipwire", sym=True)
    g.cyl(W(10.2, 8.66, 0), (.13, 1, 0), .55, .3, PLASTIC, sides=12, name="lockknob")
    g.beam(W(9.78, 8.9, 0), W(10.62, 8.78, 0), .24, .22, PAINT, name="lockbar")
    # decompression valve
    g.cyl(W(5.1, 8.12, -.65), (-.6, .8, 0), .22, .3, M.ACCENT.but(name="decomp", color=None, density=10, wear=0), sides=8, name="decomp")
    # ---- starter cover: faceted dish with the fan grille
    out = [(6.5, .95), (4.45, 3.45), (4.3, 5.5), (5.3, 6.55), (10.4, 6.45), (11.5, 5.4), (11.7, 2.2), (10.6, .95)]
    dome(g, out, 2.35, 3.75, .62, STARTER, name="starter", back=False)
    F = 3.75
    gc = W(8.6, 2.98, F)
    dark = M.PLASTIC_BLACK.but(name="fanwell", color=(19, 19, 22), edge=0, density=6)
    g.cyl(gc + v3((0, 0, .01)), "z", 1.48, .08, dark, sides=16, name="fanwell")
    g.ring(gc + v3((0, 0, .06)), "z", 1.62, .22, .3, PAINT, sides=16, name="fanring", skip=("down",))
    g.radial(gc, "z", 14, lambda h: h.beam(gc + v3((.14, .58, .08)), gc + v3((.42, 1.46, .08)), .13, .16, PAINT, up=(0, 0, 1), name="vane", skip=("east", "west", "down")))
    g.cyl(gc + v3((0, 0, .14)), "z", .56, .26, PAINT2.but(ao=.12), sides=12, name="fanhub")
    for x, y in ((5.35, 4.05), (6.75, 1.75), (10.85, 2.35), (10.75, 5.45)):
        screw(g, W(x, y, F - .01), (0, 0, 1), .17)
    decal(g, W(8.42, 5.27, F), (0, 0, 1), word("FALX"), .105, slot=P2, name="logo")
    # hood lettering
    on_facet(g, hood[5], word("FALX"), .065, dx=-.95, name="badge")            # facets: 5 per section, right bottom first, the window is left out
    on_facet(g, hood[6], small("620"), .115, dx=-.75, name="model")
    on_facet(g, hood[8], small("620"), .115, dx=.75, dy=.09, name="model")
    vents = np.array([[1] * 9, [0] * 9] * 4)
    for k, d in ((14, -.12), (18, .12)):
        on_facet(g, hood[k], vents, .1, dx=d, dy=.1, name="vents")
    # ---- clutch cover round the sprocket, over the bar's tail
    co = [(3.35, .95), (3.35, 5.05), (8.1, 5.35), (9.6, 4.75), (10.3, 3.5), (10.2, 2.2), (9.2, 1.1), (7.6, .75)]
    ins = dome(g, co, -2.1, -3.6, .5, CLUTCH, leave=(0,), back=PLASTIC, name="clutch")
    for x in (5.0, 6.75):
        g.cyl(W(x, 3.35, -3.6), "z", .72, .2, PLASTIC, sides=12, name="nutpad")
        hexnut(g, W(x, 3.35, -3.68), (0, 0, -1), .42, .36)
    g.cyl(W(8.75, 3.1, -3.6), "z", 1.05, .12, PLASTIC, sides=16, name="drumcap")
    g.radial(W(8.75, 3.1, -3.66), "z", 10, lambda h: h.box(W(8.67, 3.45, -3.72), W(8.83, 4.0, -3.62), M.PLASTIC_BLACK.but(name="ventslot", color=(14, 14, 16), edge=0), name="vent"))
    arrow = art("......5....", "......55...", "555555555..", "5555555555.", "555555555..", "......55...", "......5....")
    decal(g, W(5.9, 4.5, -3.6), (0, 0, -1), arrow, .075, name="arrow")
    screw(g, W(3.95, 2.1, -3.6), (0, 0, -1), .14)
    g.box(W(8.5, .82, -3.2), W(10.1, 1.0, -2.0), SOFT, rot_=(0, 0, 12), name="chipflap")
    # ---- chain catcher
    g.box(W(4.4, .45, -2.9), W(5.0, .95, -2.2), M.ALU.but(density=8), name="catcher")


def front_handle(g):
    """Tube from the right of the case over the top and down the left side, the chain brake guard in front of it."""
    pts = [W(6.0, 5.2, -2.45), W(5.7, 7.6, -2.9), W(5.45, 9.5, -2.65), W(5.3, 10.2, -1.75), W(5.3, 10.2, 2.9), W(5.35, 9.75, 4.0), W(5.45, 8.5, 4.6), W(5.85, 2.9, 4.6),
           W(6.2, 1.2, 4.1), W(6.6, .55, 3.0), W(7.0, .5, 1.2)]
    for k, (a, b) in enumerate(zip(pts[:-1], pts[1:])):
        grip = k in (3, 6)
        g.tube(a, b, .5 if grip else .44, ribs(a, b) if grip else TUBE, sides=8, name="fhandle", ext=.12 if grip else .16)
    g.box(W(5.55, 4.6, -2.75), W(6.5, 5.6, -2.0), TUBE, name="handlefoot")
    screw(g, W(6.0, 5.2, -2.73), (0, 0, -1), .2)
    g.box(W(6.4, .4, .9), W(7.8, .8, 1.9), TUBE, name="handlefoot")


def guard(g):
    """Hand guard / chain brake lever."""
    HG = PLASTIC.but(name="handguard", density=12, edge=.3)
    r = []
    for x, y, k in ((4.15, 8.75, .0), (3.35, 9.55, .0), (2.65, 11.0, .0), (2.5, 11.45, -.1)):
        r.append([W(x + .75, y - .12, -2.75 - k), W(x + .1, y, -1.6), W(x, y, .6), W(x, y, 2.4), W(x + .35, y - .06, 3.75 + k)])
    V = [p for q in r for p in q]
    F = [f for k, f in enumerate(grid(4, 5)) if k not in (5, 6)]
    plate = skin(g, V, F, HG, out=(-1, .25, 0), along=(0, 0, 1), th=.3, ew=.3, name="guard", crease=10)
    g.beam(W(4.95, 8.75, -2.7), W(6.6, 6.9, -2.72), .3, .75, HG, name="guardarm", ext=.1)
    g.beam(W(4.5, 8.75, 3.7), W(5.2, 8.0, 3.0), .3, .6, HG, name="guardarm", ext=.12)
    g.beam(W(5.2, 8.0, 3.0), W(6.0, 6.8, 2.6), .3, .6, HG, name="guardarm", ext=.12)
    for w in (-2.9, 2.85):
        g.cyl(W(6.5, 6.95, w), "z", .3, .2, BOLT, sides=8, name="pivot")
    # pictogram on the rear side, readable for the operator
    stop = art(".55555.", "5.....5", "5.5.5.5", "5.555.5", "5.5.5.5", "5.....5", ".55555.")
    on_facet(g, plate[5], stop, .1, back=True, name="picto")


def rear(g):
    """Fuel tank and rear handle: one moulding, hung on springs."""
    T = PLASTIC.but(name="tank", density=6, color=(46, 47, 52))
    rows = [[W(x, .7, -w), W(x, y - .5, -w - .12), W(x, y, -w + .45), W(x, y, w - .45), W(x, y - .5, w + .12), W(x, .7, w)] for x, y, w in ((11.05, 4.4, 2.1), (13.2, 4.4, 2.1), (14.3, 3.2, 1.7))]
    loft(g, rows, T, W(12.5, 2.4), closed=True, name="tank")
    cap(g, W(12.55, 2.15, 2.16), (0, 0, 1), .82, .4)
    decal(g, W(12.55, 3.3, 2.18), (0, 0, 1), small("MIX"), .075, color=(206, 206, 200))
    # AV springs in the gap between engine and handle
    spr = M.STEEL.but(name="avspring", color=(186, 190, 198), density=10, wear=0, edge=.3)
    g.coil(W(11.1, 4.86, 1.75), W(13.0, 4.86, 1.75), .34, .16, 4, spr, segs=6, name="avspring")
    g.coil(W(11.1, 4.86, -1.75), W(13.0, 4.86, -1.75), .34, .16, 4, spr, segs=6, name="avspring")
    # handle: neck, grip, rear post, foot plate
    a, b = W(13.0, 6.15), W(18.0, 5.75)
    g.box(W(12.2, 4.35, -1.05), W(13.7, 6.6, 1.05), T, rot_=(0, 0, -4), name="neck")
    g.tube(W(13.5, 6.0), W(17.7, 5.7), .66, ribs(a, b, .42), sides=8, name="reargrip", cap=SOFT)
    g.path([W(17.6, 5.75), W(18.35, 5.2), W(18.55, 4.2), W(18.2, 1.9), W(17.75, 1.0)], 1.12, T, round_=True, name="post")
    rows = [[W(x, .4, w0), W(x, .95, w0), W(x, .95, w1), W(x, .4, w1)] for x, w0, w1 in ((13.6, -1.6, 1.6), (14.8, -2.5, 1.7), (17.6, -2.5, 1.7), (18.4, -1.5, 1.2))]
    loft(g, rows, T, W(16, .7), closed=True, name="footplate")
    for k in range(6):
        g.box(W(14.75 + k * .5, .93, -2.2), W(14.95 + k * .5, 1.06, 1.4), SOFT, name="tread")
    # trigger, throttle lock, choke / stop lever
    tr = M.ACCENT.but(name="trigger", density=10, wear=0, edge=.3, paint="primary")
    g.beam(W(14.5, 5.45), W(14.2, 4.55), .62, .5, tr, up=(1, 0, 0), name="trigger")
    g.beam(W(14.22, 4.62), W(14.5, 4.22), .62, .42, tr, up=(1, 0, 0), name="trigger")
    g.beam(W(13.95, 6.72), W(16.2, 6.62), .6, .34, PLASTIC, name="lock")
    g.beam(W(15.4, 6.68), W(16.5, 6.4), .6, .3, PLASTIC, name="lock")
    g.box(W(12.75, 5.75, 1.0), W(13.35, 6.1, 1.5), PLASTIC, name="chokepod")
    g.beam(W(13.05, 5.95, 1.45), W(13.75, 6.35, 1.55), .24, .34, tr, name="choke", ext=.08)


def cord(v, seat=(9.5, 6.7, 11.05)):
    """Starter handle at the top rear of the starter cover: seated / pulled."""
    seat = v3(seat)
    d = v3((.22, 1, .12))
    d /= np.linalg.norm(d)
    body = v.find("Body")
    body.cyl(seat - d * .22, d, .42, .3, PLASTIC, sides=8, name="cordguide")

    def handle(g, c):
        g.beam(c + v3((-.85, .08, 0)), c + v3((.85, -.12, 0)), .5, .44, SOFT, up=d, name="cordgrip")
        g.beam(c + v3((-.5, .24, 0)), c + v3((.5, .10, 0)), .36, .28, M.ACCENT.but(name="cordlogo", density=10, wear=0, paint="primary"), up=d, name="cordgrip")
        g.cyl(c - d * .3, d, .26, .3, SOFT, sides=8, name="cordneck")
    far = v3((4.6, 8.2, 1.6))
    e = far / np.linalg.norm(far)
    rope = M.WHITE.but(name="rope", color=(206, 200, 184), density=12, pattern=lambda c: np.where(((c.P @ e) * 2.6 + c.st[:, 1] * 3) % 1 < .35, .7, 1.05))
    for k, name in enumerate(CORD):
        g, end = v.group(name, seat), seat + far * k / 3
        if k:
            g.tube(seat - e * .1, end, .1, rope, sides=4, name="rope")
        handle(g, end + d * .4)
    return seat + v3((.1, .45, .05)), seat + far + d * .4


def build():
    v = Vehicle("chainsaw")
    g = v.group("Body", W(8, 4))
    engine(g)
    front_handle(g)
    guard(g)
    rear(g)
    guide_bar(g, NOSE, 8.2, BAR_Y, BAR_Z, BAR_R)
    th = .34
    etch(g, -3.2, BAR_Y, BAR_Z, th, "FALX", .115, big=True)
    etch(g, .9, BAR_Y + .28, BAR_Z, th, "18 IN", .08)
    etch(g, .9, BAR_Y - .28, BAR_Z, th, ".325-72", .07)
    lp = Loop(NOSE, SPROCKET, BAR_Y, BAR_Z, BAR_R + .20)
    p, n = chain(v, [f"Chain{k}" for k in range(4)], lp, 72, visible=lambda c: c[0] < 4.0, pivot=W(0, BAR_Y, -2.75))
    c0, c1 = cord(v)
    settle(v, "lock", "trigger", "guardarm")
    boxes = sum(len(q.parts) for q in v.groups())
    print(f"chain: pitch {p:.4f} px, {n} boxes a phase; drawn at a time {boxes - 3 * n}")
    opts = dict(density=6, dirt=.15, ground=False,
                variants={"Chain": [f"Chain{k}" for k in range(4)], "Cord": CORD},
                anchors=dict(gripR=W(15.7, 5.85), gripRdir=(-1, .07, 0), gripL=W(5.25, 10.2, .6), gripLdir=(0, 0, -1),
                             cut=(-2.5, BAR_Y - BAR_R - .4, BAR_Z), exhaust=W(2.1, 4.95, -.2), exhaustDir=(-.96, -.12, -.24), cord=c0, cordEnd=c1,
                             barTip=(NOSE - BAR_R - .5, BAR_Y, BAR_Z)))
    return [(v, opts)]
