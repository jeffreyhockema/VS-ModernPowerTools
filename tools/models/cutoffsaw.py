"""The cut-off saw: a 74 cc petrol saw with a 350 mm disc for rock, 32 px = 1 m.

Handles, tank and starter cord are the chainsaw's (same maker, same grip positions); tall filter housing, belt arm on the operator's
right (-z), disc at its end in an adjustable guard. W(x, y, w): w = distance to the left."""
import numpy as np

from models import chainsaw as C
from models.powercommon import M, P2, PAINT, PAINT2, PLASTIC, SOFT, SPIN, W, Axle, decal, flange, grinding_disc, guard, loft, screw, small, v3, word
from models.sawcommon import BK, CORD, MAG, band, cap, dome, hexnut, on_facet, pick, settle
from vkit.shape import Vehicle

R = 5.7
H = Axle(W(-4.4, 5.9, -2.9), (0, 0, -1))             # angles run from straight ahead over the top to the rear
CUT = band((8.4, 4.6), (9.6, 10.0))
HOOD = PAINT.but(name="hood", graphics=pick((lambda c: CUT(c) < .14, BK), (lambda c: CUT(c) < 0, P2)))
DARK = M.PLASTIC_BLACK.but(name="well", color=(19, 19, 22), edge=0, density=6)


def engine(g):
    g.box(W(3.6, .9, -2.1), W(11.2, 5.2, 2.35), MAG, name="case")
    g.box(W(3.9, .7, -1.7), W(11.0, 1.1, 2.0), MAG.but(name="sump", color=(84, 86, 91)), name="sump")
    for x in (4.6, 6.2, 7.8, 9.4):
        g.box(W(x, .5, -1.6), W(x + .3, .9, 1.9), MAG, name="rib")
    g.box(W(5.2, 4.9, -1.6), W(8.2, 7.6, 1.6), M.ENGINE.but(name="barrel", density=6), name="barrel")
    for k in range(5):
        g.box(W(4.9, 5.3 + k * .48, -2.0), W(8.5, 5.5 + k * .48, 2.0), C.FINS, name="fin")
    # muffler in front, outlet to the right and down, away from the operator
    g.box(W(2.3, 3.4, -1.2), W(4.2, 6.3, 1.7), C.MUFF, name="muffler")
    g.box(W(2.1, 3.65, -.95), W(2.4, 6.05, 1.45), C.MUFF, name="mufflerface")
    for k in range(4):
        g.box(W(2.02, 4.0 + k * .5, -.2), W(2.14, 4.16 + k * .5, 1.2), C.MUFF.but(name="press", color=(110, 102, 98)), name="press")
    g.box(W(2.0, 6.35, -1.6), W(4.6, 6.5, 2.0), M.DARKMETAL.but(wear=0, density=6), rot_=(0, 0, 5), name="shield")
    d = v3((-1, -.3, .2)) / np.linalg.norm((-1, -.3, .2))
    o = W(2.1, 5.3, -.6)
    g.tube(o, o + d * .5, .36, M.EXHAUST.but(name="outlet", density=10, color=(120, 108, 100)), sides=8, name="outlet")
    # hood and the tall filter housing in one sweep: five-sided sections
    rows = []
    for x, yt, wt, ys, ws, yb, wb in ((3.9, 7.5, 1.3, 6.9, 1.8, 5.5, 2.0), (5.0, 8.8, 1.6, 7.9, 2.35, 5.35, 2.5), (8.8, 9.5, 1.8, 8.6, 2.6, 5.2, 2.7),
                                      (11.8, 9.3, 1.7, 8.4, 2.5, 5.2, 2.6), (12.7, 8.3, 1.3, 7.6, 2.0, 5.4, 2.1)):
        rows.append([W(x, yb, -wb), W(x, ys, -ws), W(x, yt, -wt), W(x, yt, wt), W(x, ys, ws), W(x, yb, wb)])
    f = loft(g, rows, HOOD, W(8.3, 6.6), leave=((1, 4),), back=PLASTIC, name="hood")
    for k in range(2):
        y = 6.0 + k * 1.0
        g.beam(W(4.95, y, 2.48 - .05 * k), W(8.85, y, 2.66 - .05 * k), .2, .22, PAINT, name="slat")
    for k in (6, 8):
        on_facet(g, f[k], small("740"), .12, dx=-.6 if k == 8 else .6, name="model")
    for k in range(6):                                 # air intake louvres on the housing's back edge
        g.box(W(9.5 + k * .38, 9.36, -1.2), W(9.68 + k * .38, 9.52, 1.2), DARK, rot_=(0, 0, -3.5), name="louvre")
    clip = M.BLACKMETAL.but(name="clip", density=10, wear=0, edge=.4, color=(52, 54, 60))
    for x in (9.3, 11.2):
        g.box(W(x, 6.1, 2.52), W(x + .55, 7.4, 2.78), clip, rot_=(-3, 0, 0), name="clip", sym=True)
    # starter with the fan grille
    out = [(6.3, .95), (4.2, 3.2), (4.1, 5.2), (5.1, 6.35), (10.4, 6.3), (11.5, 5.2), (11.7, 2.2), (10.6, .95)]
    dome(g, out, 2.35, 3.75, .62, PAINT.but(name="starter"), name="starter", back=False)
    F = 3.75
    gc = W(8.5, 2.95, F)
    g.cyl(gc + v3((0, 0, .01)), "z", 1.48, .08, DARK, sides=16, name="fanwell")
    g.ring(gc + v3((0, 0, .06)), "z", 1.62, .22, .3, PAINT2, sides=16, name="fanring", skip=("down",))
    g.radial(gc, "z", 12, lambda h: h.beam(gc + v3((.1, .58, .08)), gc + v3((-.2, 1.46, .08)), .15, .16, PAINT, up=(0, 0, 1), name="vane", skip=("east", "west", "down")))
    g.cyl(gc + v3((0, 0, .14)), "z", .56, .26, PAINT, sides=12, name="fanhub")
    decal(g, W(8.25, 5.2, F), (0, 0, 1), word("FALX"), .1, slot=P2, name="logo")
    for x, y in ((5.15, 3.95), (6.6, 1.75), (10.85, 2.35), (10.75, 5.3)):
        screw(g, W(x, y, F - .01), (0, 0, 1), .17)
    # water connection on the left: union, tap and a stub of hose
    g.tube(W(4.6, 2.1, 2.3), W(4.6, 2.1, 3.1), .42, M.Mat("brass", (196, 158, 76), grain=.04, edge=.3, density=8), sides=8, name="union")
    g.tube(W(4.6, 2.1, 3.0), W(3.7, 1.7, 3.2), .34, SOFT, sides=8, name="hose")


def belt_arm(g):
    """Cast arm with the belt cover from the clutch to the disc."""
    arm = M.CASTALU.but(name="arm", color=(142, 145, 151), grain=.04, edge=.2, density=7)
    o = [(10.4, 1.6), (10.4, 4.6), (9.2, 5.5), (3.2, 5.9), (-3.7, 7.1), (-5.0, 7.0), (-5.6, 5.9), (-5.0, 4.7), (-3.7, 4.6), (3.0, 1.6), (8.6, .9)]
    dome(g, o, -3.75, -4.75, .3, arm, name="arm")
    rim = PAINT.but(name="beltcover")
    dome(g, [(9.8, 2.0), (9.8, 4.4), (8.9, 5.0), (3.0, 5.35), (.2, 5.8), (.2, 3.55), (3.3, 2.1), (8.4, 1.4)], -4.7, -5.15, .25, rim, back=False, name="beltcover")
    g.box(W(3.4, 1.5, -3.9), W(10.2, 5.0, -2.0), MAG, name="clutchhouse")
    decal(g, W(6.3, 3.45, -5.15), (0, 0, -1), word("FALX"), .12, slot=P2, name="logo")
    for x, y in ((9.2, 4.2), (9.2, 2.35), (1.2, 5.1), (1.2, 4.1)):
        screw(g, W(x, y, -5.14), (0, 0, -1), .19)
    for x, y in ((-.9, 6.1), (-.9, 5.0)):
        hexnut(g, W(x, y, -4.74), (0, 0, -1), .34, .28)
    g.cyl(W(-4.4, 5.9, -4.8), "z", .75, .25, M.DARKMETAL, sides=12, name="hubcap")
    g.box(W(1.9, 2.75, -5.02), W(3.0, 3.25, -4.7), PAINT2, name="tensioner")
    hexnut(g, W(1.7, 3.6, -4.74), (0, 0, -1), .26, .2, washer=False)


def disc_guard(g):
    s = M.BLACKMETAL.but(name="guard", color=(58, 60, 66), density=8, edge=.3, wear=.05)
    guard(g, H, R + .55, 1.5, 62, 206, 10, s, inner=.30, rimmat=s, u=.0)
    for k in range(3):                                 # rolled stiffener on the outside, an adjusting grip on top
        a = 80 + 40 * k
        g.beam(H.polar(R * .55, a, .78), H.polar(R + .3, a, .78), .22, .12, s, up=H.U, name="guardrib")
    a, b = H.polar(R + .95, 84), H.polar(R + .95, 104)
    g.tube(a, b, .34, SOFT, sides=8, name="guardgrip")
    for p, q in ((a, H.polar(R + .4, 84)), (b, H.polar(R + .4, 104))):
        g.beam(p, q, .4, .4, s, name="guardpost")
    decal(g, H.polar(R * .80, 135, -.75), (0, 0, 1), small("350"), .16, color=(226, 190, 40), name="size")


def build():
    v = Vehicle("cutoffsaw")
    g = v.group("Body", W(8, 4))
    engine(g)
    belt_arm(g)
    disc_guard(g)
    C.front_handle(g)
    C.rear(g)
    grinding_disc(v, H, R, .34, label=(44, 74, 130), nut=flange(1.35, .9), sides=32)
    c0, c1 = C.cord(v)
    settle(v, "lock", "trigger", "guardarm")
    opts = dict(density=6, dirt=.2, ground=False, variants={"Spin": SPIN, "Cord": CORD},
                anchors=dict(gripR=W(15.7, 5.85), gripRdir=(-1, .07, 0), gripL=W(5.25, 10.2, .6), gripLdir=(0, 0, -1), cut=H(R, 0), cutRadius=R, cutNormal=(0, 0, 1),
                             exhaust=W(1.5, 5.1, -.5), exhaustDir=(-.94, -.28, .19), cord=c0, cordEnd=c1))
    return [(v, opts)]
