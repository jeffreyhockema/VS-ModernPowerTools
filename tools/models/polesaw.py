"""The telescopic pole saw: a 31 cc powerhead at the operator's hip, a two-piece shaft and a small saw head, 32 px = 1 m.

The shaft runs along x at height SY in the centre plane. From the rear: starter, cylinder under its hood, clutch bell, trigger
handle, harness ring, loop and foam sleeve for the left hand, telescope lock, gear head with oil tank, bar and hook."""
import math

import numpy as np

from models.sawcommon import (AC, BK, BOLT, CORD, MAG, P1, P2, PAINT, PAINT2, PLASTIC, SOFT, STEEL, W, Loop, band, cap, chain, decal, etch, guide_bar, hexnut, loft,
                              on_facet, pick, ribs, screw, settle, small, word)
from vkit import mats as M
from vkit.shape import Vehicle, v3
from vkit.skin import grid, skin

SY = 5.2                                             # shaft height
BAR_W, BAR_R = -1.05, .80                            # bar plane, half height
NOSE, SPROCKET = -70.0, -59.45
JOINT = -31.0                                        # telescope lock

TUBE = M.DARKMETAL.but(name="outertube", color=(46, 47, 52), density=7, wear=0, edge=.2, reflect="medium")
INNER = M.ALU.but(name="innertube", color=(180, 183, 188), density=8, edge=.12,
                  pattern=lambda c: np.where((c.P[:, 0] + 36) % 3 < .13, .22, 1.0))                  # length marks
TANK = M.WHITE.but(name="tank", color=(214, 208, 190), density=7, edge=.10, grain=.015, dirt=.4,
                   pattern=lambda c: np.where(c.P[:, 1] < 2.05, .80, np.where(c.P[:, 1] < 2.2, .70, 1.0)))
HC = band((8.9, 5.0), (10.3, 9.8))
HOOD = PAINT.but(name="hood", graphics=pick((lambda c: HC(c) < .16, BK), (lambda c: HC(c) < 0, P2), (lambda c: (HC(c) > .4) & (HC(c) < .64), P2)))
MUFF = M.EXHAUST.but(name="muffler", density=8, edge=.2, color=(134, 126, 120), pattern=lambda c: 1 + .35 * (M.vnoise(c.P, 1.6, 9) - .5))


def octo(x, r, y=SY, w=0.0, k=.414):
    """Octagon cross-section around the shaft axis."""
    q = r * k
    return [W(x, y + a, w + b) for a, b in ((-r, -q), (-q, -r), (q, -r), (r, -q), (r, q), (q, r), (-q, r), (-r, q))]


def engine(g):
    # ---- clutch bell and crankcase round the shaft axis
    g.cyl(W(4.0, SY), "x", .95, 1.5, MAG, sides=12, name="clampneck")
    g.box(W(3.5, SY + .6, -.45), W(4.5, SY + 1.15, .45), MAG, name="pinch")
    screw(g, W(4.0, SY + .88, .45), (0, 0, 1), .17)
    loft(g, [octo(4.5, 1.15), octo(6.1, 2.35), octo(7.0, 2.45)], MAG.but(name="bell", density=8, edge=.12), W(5.8, SY), closed=True, rear=False, back=False, name="bell")
    g.box(W(6.8, 3.2, -2.1), W(10.8, 6.6, 2.1), MAG, name="case")
    for x in (7.35, 8.35, 9.35):                      # ribs on the case
        g.box(W(x, 3.2, 2.05), W(x + .24, 5.35, 2.26), MAG, name="caserib", sym=True)
    for s in (-1, 1):
        g.box(W(7.0, 3.25, s * 2.05 - .2), W(10.5, 3.6, s * 2.05 + .2), MAG.but(name="flange", color=(122, 124, 130)), name="flange")
    # ---- cylinder
    g.box(W(7.2, 6.4, -1.35), W(10.0, 9.2, 1.35), M.ENGINE.but(density=6), name="barrel")
    fin = M.ENGINE.but(name="fins", color=(168, 170, 176), density=8, edge=.25, ao=.7)
    for k in range(5):
        y = 6.55 + k * .46
        g.box(W(6.75, y, -1.9 + .05 * k), W(10.3, y + .2, 1.9 - .05 * k), fin, name="fin")
    # ---- hood
    rows = []
    for x, yt, wt, ys, ws, yb, wb in ((6.3, 8.7, .95, 8.1, 1.55, 6.9, 1.8), (7.3, 9.75, 1.25, 8.95, 2.0, 6.55, 2.35), (10.3, 9.7, 1.25, 8.9, 2.05, 6.4, 2.45), (11.75, 8.6, .95, 7.95, 1.6, 6.4, 1.95)):
        rows.append([W(x, yb, -wb), W(x, ys, -ws), W(x, yt, -wt), W(x, yt, wt), W(x, ys, ws), W(x, yb, wb)])
    hood = loft(g, rows, HOOD, W(9, 7.5), leave=((1, 0),), back=PLASTIC, name="hood")
    on_facet(g, hood[7], small("P31"), .115, dx=-.35, name="model")
    on_facet(g, hood[5], small("P31"), .115, dx=.35, name="model")
    for k in range(4):                                # slots on top
        x = 7.6 + k * .42
        g.box(W(x, 9.68, -.8), W(x + .2, 9.78, .8), M.PLASTIC_BLACK.but(name="slot", color=(20, 20, 22), edge=0, density=8), rot_=(0, 0, -1), name="slot")
    # ---- muffler on the right behind its guard
    g.box(W(7.5, 6.35, -3.05), W(10.2, 8.5, -1.9), MUFF, name="muffler")
    g.box(W(7.7, 6.2, -2.95), W(10.0, 8.65, -1.9), MUFF, name="muffler")
    grd = PLASTIC.but(name="mufflerguard", density=10, color=(48, 49, 54))
    for y in (6.35, 7.0, 7.65, 8.3):
        g.box(W(7.3, y, -3.35), W(10.4, y + .26, -3.1), grd, name="guardbar")
    for x in (7.2, 10.15):
        g.box(W(x, 6.15, -3.3), W(x + .34, 8.75, -2.2), grd, name="guardend")
    d = v3((-.75, -.1, -.65))
    d /= np.linalg.norm(d)
    o = W(7.6, 7.45, -3.0)
    g.tube(o, o + d * .85, .34, M.EXHAUST.but(name="outlet", density=10, color=(120, 108, 100)), sides=8, name="outlet",
           cap=M.DARKMETAL.but(name="spark", color=(26, 24, 24), density=14, wear=0, edge=0))
    # ---- air filter box and carburettor on the left
    g.box(W(8.0, 5.7, 1.9), W(9.2, 6.9, 2.5), M.CASTALU.but(density=8), name="carb")
    af = PLASTIC.but(name="filterbox", density=10, color=(50, 51, 56))
    V = [(7.15, 6.35), (7.0, 7.2), (7.6, 8.35), (9.9, 8.35), (10.4, 7.6), (10.2, 6.35), (9.6, 5.75), (7.8, 5.75)]
    from models.sawcommon import dome
    dome(g, V, 2.2, 3.15, .42, af, name="filter", back=False)
    for k in range(3):
        g.box(W(7.95, 6.5 + k * .28, 3.12), W(9.4, 6.62 + k * .28, 3.2), M.PLASTIC_BLACK.but(name="slot", color=(20, 20, 22), edge=0, density=10), name="filterslot")
    g.cyl(W(8.7, 7.7, 3.15), "z", .3, .25, PAINT, sides=8, name="filterknob")
    g.box(W(7.55, 5.35, 2.35), W(7.85, 6.0, 2.75), M.PAINT.but(name="choke", density=10, wear=0), rot_=(0, 0, 18), name="choke")
    g.cyl(W(8.6, 5.35, 2.5), "y", .32, .55, M.PLASTIC_GREY.but(name="primer", color=(196, 178, 120), density=10), sides=8, name="primer")
    # ---- starter at the rear: dish with fan vanes, axis = crankshaft
    loft(g, [octo(10.4, 2.75), octo(11.5, 2.75), octo(12.6, 2.1)], PAINT.but(name="starter"), W(11.2, SY), closed=True, front=True, rear=True, name="starter")
    c = W(12.6, SY)
    g.cyl(c + v3((.02, 0, 0)), "x", 1.62, .08, M.PLASTIC_BLACK.but(name="fanwell", color=(19, 19, 22), edge=0, density=6), sides=16, name="fanwell")
    g.ring(c + v3((.08, 0, 0)), "x", 1.76, .22, .32, PAINT, sides=16, name="fanring", skip=("down",))
    g.radial(c, "x", 12, lambda h: h.beam(c + v3((.09, .62, .14)), c + v3((.09, 1.6, .42)), .14, .16, PAINT, up=(1, 0, 0), name="vane", skip=("east", "west", "down")))
    g.cyl(c + v3((.16, 0, 0)), "x", .6, .28, PAINT2.but(ao=.12), sides=12, name="fanhub")
    # ---- fuel tank with skid
    rows = [[W(x, y0, -w), W(x, y1 - .35, -w), W(x, y1, -w + .4), W(x, y1, w - .4), W(x, y1 - .35, w), W(x, y0, w)]
            for x, y0, y1, w in ((6.3, 1.25, 2.9, 1.7), (7.0, .95, 3.25, 2.25), (11.4, .95, 3.25, 2.25), (12.2, 1.35, 2.9, 1.7))]
    loft(g, rows, TANK, W(9.2, 2.1), closed=True, back=False, name="tank")
    cap(g, W(8.1, 2.15, 2.22), (0, 0, 1), .72, .38)
    decal(g, W(10.2, 2.45, 2.25), (0, 0, 1), small("MIX"), .09, color=(54, 54, 60), name="mix")
    for w in (-1.75, 1.75):                           # straps and runners
        g.path([W(6.0, 3.3, w), W(6.1, .95, w), W(6.8, .55, w), W(11.8, .55, w), W(12.5, 1.0, w), W(12.45, 2.6, w)], .34, PLASTIC, h=.3, name="skid")
    for x in (6.9, 11.6):
        g.box(W(x - .16, .42, -1.8), W(x + .16, .68, 1.8), PLASTIC, name="crossbar")


def front(g):
    """Everything on the shaft."""
    # ---- tubes
    g.tube(W(4.6, SY), W(JOINT, SY), .5, TUBE, sides=8, name="outer")
    g.tube(W(JOINT + .5, SY), W(-57.2, SY), .40, INNER, sides=8, name="inner")
    # sticker on the outer tube
    band_ = M.PAINT.but(name="sleeve", density=10, wear=0, edge=.05, graphics=pick((lambda c: np.abs(c.P[:, 0] + 9.6) > 2.55, P2), (lambda c: np.abs(c.P[:, 0] + 9.6) > 2.8, P1)))
    g.tube(W(-6.5, SY), W(-12.7, SY), .72, band_, sides=8, name="sleeve")
    for s in (-1, 1):
        decal(g, W(-9.6, SY, s * .72), (0, 0, s), word("FALX"), .057, slot=P2, name="logo")
    # ---- trigger handle: a moulding clamped round the shaft
    a, b = W(1.9, SY), W(-3.4, SY)
    g.tube(W(1.5, SY), W(-2.9, SY), .82, ribs(a, b, .42), sides=8, name="reargrip", cap=SOFT)
    H = PLASTIC.but(name="handle", density=8, color=(46, 47, 52))
    g.cyl(W(1.9, SY), "x", 1.0, .9, H, sides=12, name="collar")
    g.cyl(W(-3.2, SY), "x", .98, .8, H, sides=12, name="collar")
    g.path([W(1.9, SY - .6), W(1.75, 3.1), W(1.2, 2.75), W(-2.4, 2.75), W(-3.1, 3.2), W(-3.3, SY - .6)], .55, H, h=.42, name="triggerguard")
    tr = PAINT.but(name="trigger", edge=.3)
    g.beam(W(-2.2, SY - .6), W(-1.85, SY - 1.55), .5, .46, tr, up=(1, 0, 0), name="trigger")
    g.beam(W(-1.9, SY - 1.4), W(-2.25, SY - 1.85), .5, .4, tr, up=(1, 0, 0), name="trigger")
    g.beam(W(-2.6, SY + .88), W(.1, SY + .92), .56, .34, H, name="lock")
    g.beam(W(-2.9, SY + 1.08), W(-2.2, SY + .94), .56, .28, H, name="lock")
    g.box(W(1.6, SY + .8, -.4), W(2.3, SY + 1.35, .4), H, name="switchbox")
    g.box(W(1.72, SY + 1.3, -.2), W(2.12, SY + 1.52, .2), tr, rot_=(0, 0, 14), name="stopswitch")
    g.path([W(2.2, SY - .7, .35), W(3.4, SY - 1.15, .55), W(5.0, SY - 1.7, 1.1), W(6.8, SY - .6, 2.35), W(8.1, SY + .75, 2.5)], .2, M.RUBBER.but(dirt=0), name="cable")
    # ---- harness ring
    g.cyl(W(-4.9, SY), "x", .72, .62, STEEL.but(name="ringclamp", color=(120, 123, 130)), sides=12, name="ringclamp")
    g.box(W(-5.1, SY + .6, -.2), W(-4.7, SY + 1.1, .2), STEEL, name="ringlug")
    g.ring(W(-4.9, SY + 1.65), "x", .78, .2, .2, STEEL, sides=10, name="harnessring")
    # ---- loop handle and foam sleeve
    x = -15.0
    g.box(W(x - .7, SY - .8, -.8), W(x + .7, SY + 1.0, .8), H, name="loopclamp")
    for w in (-.5, .5):
        g.box(W(x - .35, SY + .95, w - .16), W(x + .35, SY + 1.1, w + .16), BOLT, name="loopbolt")
    lp = [(0, 0, -.7), (.15, .25, -1.9), (.5, 1.4, -2.5), (.95, 2.9, -2.2), (1.1, 3.5, -1.4), (1.1, 3.5, 1.4), (.95, 2.9, 2.2), (.5, 1.4, 2.5), (.15, .25, 1.9), (0, 0, .7)]
    P = [W(x + a_, SY + .35 + y, w) for a_, y, w in lp]
    for k, (p, q) in enumerate(zip(P[:-1], P[1:])):
        g.tube(p, q, .36 if k != 4 else .44, ribs(p, q) if k == 4 else M.BLACKMETAL.but(name="loop", color=(36, 37, 41), density=8, wear=0, edge=.25), sides=8, ext=.1, name="loop")
    foam = M.RUBBER.but(name="foam", color=(42, 42, 46), density=8, grain=.16, mottle=.12, edge=.15, dirt=.6)
    g.tube(W(-16.4, SY), W(-25.6, SY), .86, foam, sides=8, name="foam", cap=foam)
    for q in (-16.3, -25.7):
        g.cyl(W(q, SY), "x", .95, .4, PLASTIC, sides=8, name="foamend")
    # ---- telescope lock
    g.cyl(W(JOINT + 1.1, SY), "x", .84, 2.6, H, sides=8, name="lockbody")
    kn = H.but(name="knurl", density=10, pattern=lambda c: np.where((np.arctan2(c.P[:, 1] - SY, c.P[:, 2] - 8) / (2 * math.pi) * 18) % 1 < .42, .6, 1.2) if abs(c.n[0]) < .5 else np.ones(len(c.P)))
    g.cyl(W(JOINT - .3, SY), "x", 1.08, 1.2, kn, cap=H, sides=12, name="locknut")
    g.cyl(W(JOINT - 1.05, SY), "x", .78, .4, PAINT, sides=12, name="lockring")
    g.beam(W(JOINT + .6, SY + 1.0, .0), W(JOINT + 2.7, SY + 1.12, .0), .62, .3, PAINT, name="locklever")
    g.cyl(W(JOINT + .55, SY + .92), "z", .34, .9, BOLT, sides=8, name="leverpivot")


def head(g):
    """Gear head, oil tank, sprocket cover, bar and hook."""
    g.cyl(W(-56.9, SY), "x", .78, 2.2, MAG, sides=12, name="socket")
    g.box(W(-57.6, SY - 1.15, -.42), W(-56.2, SY - .5, .42), MAG, name="socketlug")
    for x in (-57.2, -56.6):
        screw(g, W(x, SY - .82, .42), (0, 0, 1), .16)
    rows = [[W(x, SY - d - .2, -w0), W(x, SY + u, -w0), W(x, SY + u + .35, -w0 + .4), W(x, SY + u + .35, w1 - .4), W(x, SY + u, w1), W(x, SY - d - .2, w1)]
            for x, d, u, w0, w1 in ((-61.0, .75, .55, .68, .55), (-60.2, 1.1, .9, .68, .9), (-58.4, 1.1, .9, .68, .9), (-57.5, .55, .55, .6, .6))]
    loft(g, rows, MAG.but(name="gearcase", density=8, edge=.14), W(-59.2, SY), closed=True, back=False, name="gearcase")
    g.cyl(W(-59.5, SY - .2, .85), "z", .62, .5, MAG, sides=12, name="bearing")
    g.cyl(W(-59.5, SY - .2, 1.12), "z", .28, .12, BOLT, sides=8, name="bearingcap")
    # oil tank, half see-through with the oil showing
    oil = M.WHITE.but(name="oiltank", color=(206, 196, 168), density=9, edge=.12, pattern=lambda c: np.where(c.P[:, 1] < SY + 1.95, .78, 1.0))
    rows = [[W(x, SY + 1.1, -w), W(x, y - .3, -w), W(x, y, -w + .3), W(x, y, w - .3), W(x, y - .3, w), W(x, SY + 1.1, w)] for x, y, w in ((-60.6, SY + 2.0, .55), (-59.9, SY + 2.45, .8), (-58.0, SY + 2.45, .8), (-57.3, SY + 2.1, .6))]
    loft(g, rows, oil, W(-59, SY + 1.6), back=False, name="oiltank")
    cap(g, W(-59.0, SY + 2.42), (0, 1, 0), .5, .28)
    # sprocket cover on the right
    from models.sawcommon import dome
    y = SY - .05
    co = [(-61.4, y - 1.5), (-61.4, y + 1.45), (-59.4, y + 1.6), (-58.0, y + 1.05), (-57.6, y), (-58.0, y - 1.1), (-59.4, y - 1.6)]
    dome(g, co, -.72, -1.95, .34, PAINT.but(name="cover", graphics=pick((lambda c: c.P[:, 1] < y - .62, BK), (lambda c: c.P[:, 1] < y - .74, P2))), leave=(0,), back=PLASTIC, name="cover")
    hexnut(g, W(-60.1, y + .12, -1.95), (0, 0, -1), .36, .32)
    g.cyl(W(-58.9, y, -1.97), "z", .5, .1, PLASTIC, sides=12, name="drumcap")
    # bar
    z = 8 + BAR_W
    guide_bar(g, NOSE, -58.8, SY, z, BAR_R)
    etch(g, -66.2, SY, z, .34, "FALX", .085, big=True)
    etch(g, -63.0, SY, z, .34, "12 IN", .075)
    # spike and branch hook
    hook = STEEL.but(name="hook", color=(150, 153, 160), edge=.25, density=9)
    g.path([W(-59.6, SY - 1.1, -.1), W(-60.6, SY - 2.0, -.1), W(-61.0, SY - 3.0, -.1), W(-60.5, SY - 3.85, -.1), W(-59.6, SY - 4.05, -.1)], .24, hook, h=.46, name="hook")
    g.beam(W(-59.7, SY - 4.03, -.1), W(-58.9, SY - 3.8, -.1), .2, .28, hook, name="hooktip")


def cord(v):
    seat = W(11.15, SY + 3.0, 1.95)
    d = v3((.25, 1, .35))
    d /= np.linalg.norm(d)
    v.find("Body").cyl(seat - d * .4, d, .42, .75, PLASTIC, sides=8, name="cordguide")

    def handle(g, c):
        g.beam(c + v3((-.8, .12, 0)), c + v3((.8, -.12, 0)), .48, .44, SOFT, up=d, name="cordgrip")
        g.beam(c + d * .2 + v3((-.48, .07, 0)), c + d * .2 + v3((.48, -.07, 0)), .34, .18, PAINT, up=d, name="cordlogo")
        g.cyl(c - d * .28, d, .25, .3, SOFT, sides=8, name="cordneck")
    far = v3((3.6, 7.6, 2.6))
    e = far / np.linalg.norm(far)
    rope = M.WHITE.but(name="rope", color=(206, 200, 184), density=12, pattern=lambda c: np.where(((c.P @ e) * 2.6 + c.st[:, 1] * 3) % 1 < .35, .7, 1.05))
    for k, name in enumerate(CORD):
        g, end = v.group(name, seat), seat + far * k / 3
        if k:
            g.tube(seat - e * .1, end, .1, rope, sides=4, name="rope")
        handle(g, end + d * .4)
    return seat + d * .42, seat + far + d * .4


def build():
    v = Vehicle("polesaw")
    g = v.group("Body", W(8, SY))
    engine(g)
    front(g)
    head(g)
    names = [f"Chain{k}" for k in range(4)]
    p, n = chain(v, names, Loop(NOSE, SPROCKET, SY, 8 + BAR_W, BAR_R + .20), 48, visible=lambda c: c[0] < -60.8, pivot=W(-65, SY, BAR_W))
    c0, c1 = cord(v)
    settle(v, "triggerguard", "skid", "hook", "lock", "trigger", "muffler")
    print(f"chain: pitch {p:.4f} px, {n} boxes a phase; drawn at a time {sum(len(q.parts) for q in v.groups()) - 3 * n}")
    opts = dict(density=6, dirt=.15, ground=False, variants={"Chain": names, "Cord": CORD},
                anchors=dict(gripR=W(-.6, SY), gripRdir=(-1, 0, 0), gripL=W(-20.8, SY), gripLdir=(-1, 0, 0), cut=W(-65.8, SY - BAR_R - .4, BAR_W),
                             exhaust=W(6.85, 7.35, -3.7), exhaustDir=(-.75, -.1, -.65), cord=c0, cordEnd=c1, barTip=W(NOSE - BAR_R - .5, SY, BAR_W)))
    return [(v, opts)]
