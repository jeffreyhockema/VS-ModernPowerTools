"""Brush cutter: a professional 45 cc machine, 32 px = 1 m. Finned cylinder and big muffler in the open, bicycle handlebar, harness
rail with hip pad, heavy gear head with a three-tooth brush knife."""
import math

import numpy as np

from models import shaftcommon as S
from models.shaftcommon import BK, BLACK, CASE, P2, PAINT, Head, chamfer, decal, loft, round_, shaft_axes
from vkit import mats as M
from vkit.shape import Vehicle, v3
from vkit.skin import grid, skin

Y = 11.8                                            # height of the shaft's axis
W = shaft_axes(Y)
SR = .74
GX = -35.6
CUTR = 6.2
G = Head(W(GX))
H = Head(G(0, -3.3))                                # origin in the cutting plane


# ------------------------------------------------------------------ graphics
def cowl_gfx(c):
    x, y = c.P[:, 0], c.P[:, 1] - Y
    out = np.zeros(len(x), int)
    if abs(c.n[2]) < .75:
        return out
    t = np.interp(x, [5.2, 7.8, 12.0, 13.3, 14.0], [5.9, 5.9, 5.6, 5.0, 4.4]) - y           # below the crease
    k = t + .42 * (x - 13.2)                         # two slashes across the flank
    out[(k > -.9) & (k < .75) & (t > 0)] = P2
    out[((np.abs(k + 1.05) < .16) | (np.abs(k - .9) < .16)) & (t > 0)] = BK
    out[(np.abs(k - 1.45) < .17) & (t > 0)] = P2
    out[x > 13.8] = 0                                # the bevel towards the rear face stays plain
    return out


COWL = PAINT.but(name="cowl", graphics=cowl_gfx)
TANK = S.tank_mat(Y - 5.5, (168, 170, 166), (204, 142, 70), Y - 4.9)
FIN = M.CASTALU.but(name="fin", color=(158, 161, 166), grain=.03, density=5, edge=.2)
ARMOUR = M.DARKMETAL.but(name="armour", color=(92, 95, 102), density=6, grain=.035, edge=.16, wear=.15, wear_color=(172, 174, 178))
BAR = M.DARKMETAL.but(name="handlebar", color=(58, 60, 66), density=5, wear=.0, edge=.14, reflect="weak", seamless=True)


# ------------------------------------------------------------------ powerhead
def cylinder(g):
    """Finned barrel and head, standing in the open ahead of the cowl."""
    g.box(W(5.0, 1.0, -1.85), W(8.7, 5.5, 1.85), S.DARKCASE.but(color=(60, 62, 68)), name="barrel")
    for k in range(6):
        y = 1.55 + .7 * k
        i = (.16 if k % 2 else 0) + (.3 if k == 4 else .55 if k == 5 else 0)        # the top ones slip under the cowl
        g.box(W(4.54 + (i if k < 4 else .16 * (k % 2)), y, -2.5 + i), W(9.0, y + .32, 2.5 - i), FIN, name="fin")
    g.box(W(4.8, 5.55, -1.6), W(8.7, 5.95, 1.6), FIN, name="head")
    for s in (-1, 1):
        S.bolt(g, W(4.75, 1.25, 1.5 * s), "x", .26, .5)
        g.tube(W(4.62, 1.3, 2.05 * s), W(4.62, 5.6, 2.05 * s), .17, M.STEEL, sides=4, name="stud")
    S.spark_plug(g, W(5.0, 5.75, .55), (-.62, .78, .0), [W(3.9, 6.75, 1.2), W(3.95, 6.0, 2.1), W(4.2, 4.6, 2.75), W(5.0, 2.6, 2.8), W(6.2, 1.35, 2.75)], r=.46)


def cowl(g):
    secs = [(5.2, 2.05, 5.35, 1.95, 5.9, 1.2, 6.65), (7.8, 3.0, 3.9, 2.8, 5.9, 1.65, 7.75), (12.0, 3.3, 1.4, 3.1, 5.6, 1.8, 7.65), (13.3, 3.3, .7, 3.0, 5.0, 1.7, 6.95), (14.0, 2.8, 1.0, 2.5, 4.4, 1.25, 6.0)]
    V = [[W(x, yb, -w0), W(x, ym, -w1), W(x, yt, -w2), W(x, yt, w2), W(x, ym, w1), W(x, yb, w0)] for x, w0, yb, w1, ym, w2, yt in secs]
    loft(g, V, COWL, closed=False, th=.26, ew=.28, name="cowl", back=BLACK.but(edge=0))
    # armoured spine with a vent
    sp = BLACK.but(name="spine", density=7)
    S.bent(g, [W(6.0, 7.05), W(7.8, 7.83), W(12.0, 7.73), W(13.1, 7.08)], 1.7, sp, h=.34, name="spine")
    for k in range(5):
        g.box(W(8.75 + .55 * k, 7.85, -.6), W(9.0 + .55 * k, 8.06, .6), M.PLASTIC_GREY, name="spinerib")
    for x, u in ((6.5, 7.48), (12.3, 7.65)):
        S.bolt(g, W(x, u, 0), "y", .27, .3)
    bm = S.slanted(S.word("FALX"), 4)
    for s in (-1, 1):                                # brand on the sloping upper facets
        q = [W(7.8, 5.9, 2.8 * s), W(12.0, 5.6, 3.1 * s), W(12.0, 7.65, 1.8 * s), W(7.8, 7.75, 1.65 * s)]
        cen = sum(q) / 4
        nn = np.cross(q[1] - q[3], q[2] - q[0])
        nn = nn / np.linalg.norm(nn) * (1 if nn[2] * s > 0 else -1)
        r = (q[1] - q[0]) / np.linalg.norm(q[1] - q[0]) * s
        decal(g, bm, cen + nn * .05, r, np.cross(r, nn), .115, M.PAINT2, lift=.05, name="brand")


def powerhead(g):
    S.clutch_housing(g, W, .9, 4.4, 1.35, 3.0, CASE, ribs=8)
    g.cyl(W(.95), "x", 1.5, .5, round_(M.RUBBER), sides=12, name="damper")
    g.box(W(4.48, -2.9, -2.5), W(12.4, 1.5, 2.5), S.DARKCASE, name="crankcase")
    g.box(W(5.0, -3.15, -2.8), W(12.0, -1.4, 2.8), S.DARKCASE, name="casefoot")
    for k in range(5):
        g.box(W(5.2 + .72 * k, -1.2, -2.75), W(5.5 + .72 * k, 1.2, 2.75), S.DARKCASE, name="caserib")
    for x in (5.5, 8.4, 11.5):
        S.bolt(g, W(x, -2.3, 2.85), "z", .28, .36, sym=True)
    cylinder(g)
    cowl(g)
    S.recoil(g, W, 12.5, 14.9, 3.55, PAINT.but(name="rimpaint"), BLACK.but(name="recoil", color=(50, 51, 56)), PAINT.but(name="hub"), n=14, hubr=.36)
    g.cyl(W(13.55), "x", 3.62, .5, round_(BLACK), sides=16, name="rimband")
    for k in range(4):
        a = math.pi / 4 + k * math.pi / 2
        S.bolt(g, W(15.14, 3.2 * math.cos(a), 3.2 * math.sin(a)), "x", .24, .2)
    S.fuel_tank(g, W, 3.6, 12.6, -7.9, -3.2, 3.3, TANK, ch=.9)
    S.fuel_cap(g, W(5.6, -4.1, 3.1), (0, .5, .86), 1.05, mat=PAINT.but(name="fuelcap"))
    S.bent(g, [W(6.4, -3.5, 3.6), W(7.6, -3.0, 3.3), W(8.6, -2.6, 2.95)], .18, M.RUBBER, name="tether")
    # crash bars round the tank
    b = M.DARKMETAL.but(name="crashbar", wear=.1, density=5)
    for s in (-1, 1):
        S.bent(g, [W(4.2, -1.9, 2.3 * s), W(3.0, -3.4, 2.5 * s), W(3.0, -7.6, 2.5 * s), W(4.2, -8.35, 2.5 * s), W(11.8, -8.35, 2.5 * s), W(13.0, -7.2, 2.5 * s), W(13.0, -3.2, 2.5 * s)], .5, b, name="crashbar")
        g.box(W(5.6, -8.72, 2.5 * s - .42), W(7.2, -8.2, 2.5 * s + .42), M.RUBBER, name="foot")
        g.box(W(9.4, -8.72, 2.5 * s - .42), W(11.0, -8.2, 2.5 * s + .42), M.RUBBER, name="foot")
    for x, u in ((3.0, -6.6), (12.2, -8.1)):
        g.beam(W(x, u, -2.5), W(x, u, 2.5), .46, .46, b, name="crossbar")
    intake(g)
    muffler(g)


def intake(g):
    g.box(W(9.2, -2.9, 2.4), W(13.0, 3.0, 3.35), S.DARKCASE, name="carb")
    secs = [[W(a, b, w) for a, b in chamfer(8.9 + i, 13.5 - i, -1.0 + i, 3.5 - i, c)] for w, i, c in ((3.3, 0, .6), (4.8, .1, .65), (5.4, .7, .55))]
    loft(g, secs, BLACK.but(name="filter"), caps=(False, True), th=.2, ew=.22, name="filter", back=False)
    decal(g, S.word("B45"), W(11.2, 1.55, 5.4), (1, 0, 0), (0, -1, 0), .125, M.WHITE, name="model")
    for k in range(3):
        g.box(W(9.9, -.02 - .3 * k + .25, 5.3), W(12.5, .10 - .3 * k + .25, 5.52), BLACK, name="filterrib")
    for a in (9.5, 12.0):                             # over-centre clips
        g.box(W(a, 3.3, 3.7), W(a + .9, 3.72, 4.7), M.STEEL, name="clip")
    g.box(W(9.0, -2.75, 3.0), W(12.9, -1.1, 3.75), BLACK, name="carbcover")
    S.primer(g, W(9.9, -1.95, 3.8), (0, 0, 1), .58)
    g.box(W(11.1, -2.1, 3.7), W(12.6, -1.75, 3.9), M.PLASTIC_GREY, name="chokeslot")
    g.beam(W(11.6, -1.92, 3.8), W(11.5, -1.92, 4.7), .66, .28, M.Mat("choke", (40, 96, 190), edge=.2, density=6), name="choke")


def muffler(g):
    body = [[W(a, b, -w) for a, b in chamfer(3.9 + i, 9.8 - i, -1.5 + i, 4.2 - i, .8)] for w, i in ((2.7, 0), (5.0, 0), (5.5, .45))]
    loft(g, body, S.MUFFLER, caps=(False, True), th=.22, ew=.26, name="muffler", back=False)
    g.ring(W(6.85, 1.35, -5.52), "z", 0.0 + 1.0, .3, .3, M.STEEL, sides=8, name="muffring")
    g.box(W(3.8, -1.6, -4.12), W(9.9, 4.3, -3.88), S.MUFFLER, name="muffseam")
    # stamped heat shield with slots
    def holes(c):
        x, y = c.P[:, 0], c.P[:, 1] - Y
        return ~(((x / .86) % 1 < .46) & ((y / 1.0 + .06) % 1 < .66) & (x > 4.7) & (x < 9.0) & (y > -.5) & (y < 3.2))
    sh = ARMOUR.but(name="shield", alpha=holes, density=7, wear=0)
    g.box(W(4.3, -1.0, -6.05), W(9.4, 3.7, -5.87), sh, name="shield")
    g.box(W(4.3, 3.45, -6.0), W(9.4, 3.72, -2.9), ARMOUR, rot_=(6, 0, 0), name="shieldtop")
    for x in (4.15, 9.2):
        g.box(W(x, -1.05, -6.1), W(x + .36, 3.75, -5.5), ARMOUR, name="shieldedge")
    for y in (-1.1, 3.45):
        g.box(W(4.2, y, -6.08), W(9.5, y + .32, -5.6), ARMOUR, name="shieldedge")
    for x, y in ((4.33, -.94), (9.38, -.94), (4.33, 3.61), (9.38, 3.61)):
        S.bolt(g, W(x, y, -6.15), "z", .2, .2)
    g.tube(W(4.6, -.2, -4.6), W(3.0, -.75, -5.05), .62, S.MUFFLER, sides=8, cap=S.SOOT, name="outlet")
    g.cyl(W(3.1, -.715, -5.02), (-1.6, -.55, -.45), .78, .36, M.DARKMETAL, cap=S.SOOT, sides=8, name="outletlip")
    g.box(W(3.95, -1.2, -2.8), W(9.9, 4.0, -2.45), M.DARKMETAL, name="gasket")


# ------------------------------------------------------------------ shaft, harness, handlebar
def shaft(g):
    g.tube(W(1.06), W(GX + 2.6), SR, S.TUBE.but(color=(176, 179, 185)), sides=8, name="shaft")
    sl = PAINT.but(name="sleeve", seamless=True, graphics=lambda c: np.select([np.abs(c.P[:, 0] + 16.1) < .5, np.abs(c.P[:, 0] + 16.1) < .72, np.abs(c.P[:, 0] + 17.5) < .22], [P2, BK, P2], 0))
    g.tube(W(-15.0), W(-23.2), SR + .07, sl, sides=8, name="sleeve")
    for x in (-14.95, -23.25):
        g.cyl(W(x), "x", SR + .22, .42, round_(BLACK), sides=8, name="sleevering")
    lab = S.LABEL.but(name="tag", density=8, seamless=True, pattern=lambda c: np.where((((c.P[:, 0] + c.P[:, 1] * 1.0) / 1.1) % 1 < .5)[:, None], np.array([[240., 196, 30]]), np.array([[34., 34, 36]])))
    g.tube(W(-27.2), W(-29.2), SR + .04, lab, sides=8, name="tag")
    # transport coupling with its knob
    g.cyl(W(-25.2), "x", 1.1, 1.9, round_(CASE), sides=8, name="coupling")
    g.box(W(-26.0, -1.7, -.55), W(-24.4, -.8, .55), CASE, name="couplinglug")
    g.cyl(W(-25.2, -1.3, 1.0), "z", .55, .9, BLACK, sides=8, name="couplingknob")


def harness(g):
    """Perforated rail above the shaft with the carabiner eye, and the hip pad on the operator's side (left)."""
    rail = M.STEEL.but(name="rail", density=7, alpha=lambda c: (np.abs(c.n[2]) < .5) | (np.hypot((c.P[:, 0] + .4) % 1.15 - .575, c.P[:, 1] - Y - 1.75) > .30))
    for x in (-5.0, -.6):
        S.clamp(g, W, x, 1.12, .9, BLACK)
        g.box(W(x - .4, .8, -.42), W(x + .4, 1.5, .42), BLACK, name="railfoot")
    g.box(W(-5.9, 1.25, -.14), W(.3, 2.25, .14), rail, name="rail")
    g.ring(W(-2.9, 2.75), "x", .78, .24, .26, M.STEEL, sides=8, name="carabiner")
    g.box(W(-3.2, 2.0, -.3), W(-2.6, 2.4, .3), M.STEEL, name="carabinerfoot")
    # pad: padded cover over a plastic plate, hung from the clamps
    V = []
    for w, i in ((1.45, .0), (1.95, .0), (2.35, .5)):
        V.append([W(a, b - .25 * (w - 1.45), w) for a, b in chamfer(-6.0 + i, .4 - i, -4.4 + i, 1.0 - i, 1.0)])
    pad = M.SEAT.but(name="hippad", density=6, grain=.03, mottle=.03, seamless=True, pattern=lambda c: np.where((np.abs(c.n[2]) > .8) & ((c.P[:, 1] / 1.05) % 1 < .16), .62, 1.04))
    loft(g, V, pad, th=.2, ew=.26, name="pad", ridge=pad.but(color=(62, 63, 69)), back=False)
    decal(g, np.pad(np.where(S.word("FALX"), 2, 1), 2, constant_values=1), W(-2.8, -1.9, 2.35), (1, 0, 0), (0, -1, 0), .105, PAINT, lift=.06, name="padlabel")
    for x in (-4.9, -.7):
        g.box(W(x - .45, .3, 1.0), W(x + .45, 1.15, 2.1), BLACK, name="padstrap")


HB = -9.6                                           # handlebar clamp
BARS = [(0, 2.35, 0), (0, 2.35, 1.3), (.9, 4.3, 4.6), (1.9, 6.6, 8.0), (2.8, 7.4, 8.9)]
GD = v3((.78, .46, .20)) / np.linalg.norm((.78, .46, .20))      # grip direction on the left side
G0 = W(HB + 2.7, 7.3, 8.85)                        # inner end of the left grip
GL, GLEN = G0 + GD * 2.9, 5.2


def handlebar(g):
    S.clamp(g, W, HB, 1.3, 2.0, CASE)
    g.box(W(HB - 1.04, .9, -1.2), W(HB + 1.04, 2.1, 1.2), CASE, name="barfoot")
    g.box(W(HB - .95, 1.95, -1.35), W(HB + .95, 3.0, 1.35), CASE, name="barclamp")
    g.cyl(W(HB, 3.3), "y", .95, .5, round_(BLACK), sides=8, name="barknob")
    g.radial(W(HB, 3.3), "y", 4, lambda h: h.box(W(HB - .22, 3.1, .8), W(HB + .22, 3.5, 1.15), BLACK, name="barknobwing"))
    for x in (-.72, .72):
        S.bolt(g, W(HB + x, 3.05, 1.0), "y", .22, .2, sym=True)
    S.bent(g, [W(HB + x, u, w) for x, u, w in BARS[1:]], 1.0, BAR, round_=True, sym=True, name="bar")
    g.tube(W(HB, 2.35, -1.5), W(HB, 2.35, 1.5), .5, BAR, sides=8, name="bar")
    # pad with the brand across the middle of the bar
    S.rubber_grip(g, G0 - GD * .1, G0 + GD * GLEN, .74, ridges=8, name="gripL")
    a = G0 * [1, 1, -1] + [0, 0, 16]
    d = GD * [1, 1, -1]
    S.rubber_grip(g, a - d * .1, a + d * GLEN, .74, ridges=8, name="gripR")
    # control housing at the root of the right grip: trigger in front, lockout behind, stop button
    n = np.cross(d, (0, 0, 1.0))
    n /= np.linalg.norm(n)
    n = n if n[0] < 0 else -n                         # forward / down, where the fingers are
    g.beam(a - d * 1.15, a + d * .35, 1.5, 1.9, BLACK, up=n, name="control")
    tr = PAINT.but(name="trigger")
    g.beam(a + d * .3 + n * 1.0, a + d * 2.4 + n * 1.15, .6, .5, tr, up=n, name="trigger")
    g.beam(a + d * 2.2 + n * 1.15, a + d * 3.2 + n * 1.65, .58, .4, tr, up=n, name="trigger")
    g.beam(a + d * .2 - n * .95, a + d * 3.0 - n * 1.05, .5, .32, tr, up=n, name="lockout")
    side = np.cross(n, d)
    side = side if side[2] > 0 else -side            # towards the middle of the machine
    g.beam(a - d * .4 + side * .7, a - d * .4 + side * 1.05, .5, .5, M.SPRING.but(name="stop", density=8), name="stopbutton")
    S.bent(g, [a - d * 1.0 + n * .2, a - d * 1.6 + n * .9] + [W(HB + x - .75, u - .1, -w) for x, u, w in BARS[1:4][::-1]] + [W(HB + 1.2, 1.4, -1.55), W(-5, .95, -1.3), W(-.5, .95, -1.35), W(2.2, 1.6, -1.8), W(4.6, 1.2, -2.7)], .26, M.RUBBER, name="throttlecable")


# ------------------------------------------------------------------ cutting head
def gear_head(g):
    RC = round_(CASE)
    g.cyl(W(GX + 3.7), "x", 1.25, 2.6, RC, sides=12, name="socket")
    g.cyl(W(GX + 5.0), "x", 1.42, .46, RC, sides=12, name="socketlip")
    g.box(W(GX + 2.7, -1.1, -1.6), W(GX + 4.6, -.4, 1.6), CASE, name="pinch")
    for x in (3.1, 4.2):
        S.bolt(g, W(GX + x, -.75, 1.65), "z", .26, .3, sym=True)
    g.beam(W(GX + 2.9), G(.3, .1), 2.3, 2.15, CASE, name="neck")
    g.cyl(G(0, .05), G.U, 1.72, 2.5, RC, sides=12, name="gearcase")
    for k in range(3):                                # cooling ribs
        g.cyl(G(0, .95 - .55 * k), G.U, 1.86, .2, RC, sides=12, name="gearrib")
    g.cyl(G(0, 1.4), G.U, 1.35, .4, RC, sides=12, name="gearcap")
    S.bolt(g, G(0, 1.66), G.U, .36, .3)
    g.cyl(W(GX - .1, .35, 1.85), "z", .4, .5, M.BRASS, sides=8, name="greaseplug")
    g.box(W(GX - .35, .2, 2.05), W(GX + .15, .5, 2.2), M.BRASS, name="greasehex")
    g.cyl(G(0, -1.45), G.U, 2.05, .5, round_(ARMOUR), sides=12, name="dustcup")


def hazard(c):
    f, u, w = H.local(c.P)
    k = (np.degrees(np.arctan2(w, -f)) / 9.0 + u * .5) % 1 < .5
    return np.where(k[:, None], np.array([[238., 190, 28]]), np.array([[36., 36, 40]]))


def guard(g):
    ang = [-64, -44, -16, 16, 44, 64]
    rows = [(2.1, 2.05), (4.9, 2.05), (6.5, 1.35), (7.0, .75)]
    V = [H.polar(r, 180 - a, u) for r, u in rows for a in ang]
    skin(g, V, grid(len(rows), len(ang)), ARMOUR, out=lambda c: c - H(0, -6), th=.24, ew=.28, name="guard", along=H.Z)
    sk = [(7.0, .75), (7.15, -.85)]
    skin(g, [H.polar(r + .02, 180 - a, u) for r, u in sk for a in ang], grid(2, len(ang)), M.WHITE.but(name="hazard", density=7, pattern=hazard, wear=.2, edge=.1),
         out=lambda c: c - H(0, 0), th=.24, ew=.28, name="skirt", along=H.Z, back=ARMOUR, rimmat=ARMOUR, ridge=ARMOUR)
    for a in (-54, 0, 54):
        g.beam(H.polar(2.4, 180 - a, 2.2), H.polar(5.0, 180 - a, 2.2), .36, .3, ARMOUR, up=H.U, name="guardrib")
    # clamp to the shaft's end
    H.box(g, (-4.6, -1.6), (2.0, 2.65), (-1.7, 1.7), CASE, name="bracket")
    g.beam(W(GX + 3.6, -.9), H(-3.6, 2.5), 2.0, .8, CASE, up=(-1, 0, 0), name="bracketarm")
    for s in (-1, 1):
        for f in (-4.2, -2.2):
            S.bolt(g, H(f, 2.75, s * 1.3), H.U, .3, .3)
    for bm, a, px in ((S.WARNING, 180 - 31, .084), (S.DISTANCE, 180 + 31, .10)):
        c0, c1 = H.polar(4.9, a, 2.05), H.polar(6.5, a, 1.35)
        rr = (c1 - c0) / np.linalg.norm(c1 - c0)
        tt = H.polar(1, a + 90) - H.o
        up = np.cross(tt, rr)
        up = up if up @ H.U > 0 else -up
        right = -tt if tt @ H.Z > 0 else tt
        down = np.cross(right, up)
        right, down = (right, down) if down @ H.F < 0 else (-right, -down)
        mid = (c0 + c1) / 2 - rr * .17
        decal(g, bm, mid, right, down, px, S.LABEL, lift=.05, name="warning")


ARM = [(.9, -2.25), (5.75, -1.15), (6.15, .75), (3.7, 1.65), (.9, 2.25)]        # one wing: (outwards, in turning direction)
SNAPPED = [(.9, -2.25), (4.5, -1.4), (3.9, .2), (3.05, 1.6), (.9, 2.25)]        # the same, broken off at its hole


def blade_parts(H, g, bore=None, arms=(ARM, ARM, ARM)):
    """The three-tooth knife: wings with ground and nicked leading edges, hub disc. bore: radius of the open hole (loose blade)."""
    a, b = np.array(ARM[2]), np.array(ARM[3])
    e = (b - a) / np.linalg.norm(b - a)

    def steel(c):
        f, _, w = H.local(c.P)
        d1 = np.abs((f - a[0]) * e[1] - (w - a[1]) * e[0])
        t = (f - a[0]) * e[0] + (w - a[1]) * e[1]
        ground = (d1 < .72) & (f > 3.45)
        r = np.hypot(f, w)
        base = np.array([[134., 138, 146]]) * (1 + .16 * (M.vnoise(np.stack([r * 3.2, w * .18, f * 0], 1), .7, 4) - .5))[:, None]
        if not bore:
            base = np.where((M.fbm(c.P, 1.3, 31) > .70)[:, None], np.array([[132., 98, 72]]), base)        # a little rust
        nick = M.vnoise(c.P, .35, 8) > .80
        edge = np.where((d1 < .24)[:, None], np.array([[240., 244, 248]]), np.array([[192., 197, 205]]) * np.where((t / .2) % 1 < .5, .93, 1.05)[:, None])
        edge = np.where((d1 > .62)[:, None], np.array([[92., 95, 102]]), edge)
        edge = np.where((nick & (d1 < .28))[:, None], np.array([[120., 122, 128]]), edge)
        tip = (f > 5.5) & ~ground
        base = np.where(tip[:, None], np.array([[178., 182, 188]]), base)
        return np.where(ground[:, None], edge, base)
    m = M.STEEL.but(name="knife", density=10, pattern=steel, grain=.03, mottle=.03, edge=.1, wear=0, ao=.6, reflect="medium")

    def cut(old):
        def f_(c):
            f, _, w = H.local(c.P)
            return old(c) & (np.hypot(f - 4.1, w - .05) > .52)
        return f_
    done = []
    for k, arm in enumerate(arms):
        if arm in done:
            H.turned(g, first, 120 * k, f"w{k}")
            continue
        n = len(g.parts)
        ps = skin(g, [H(f, .11, w) for f, w in arm], [tuple(range(5))], m, out=H.U, th=.22, ew=.2, name="wing" if not done else f"wing{k}", along=H.F, flat=False, rimmat=m.but(reflect="strong"))
        p = ps[0]
        p.mat = p.mat.but(alpha=cut(p.mat.alpha))
        p.face_mats = {"down": p.face_mats["down"].but(alpha=cut(p.face_mats["down"].alpha))}
        if done:
            for q, t in zip(ps, H.turned(g, ps, 120 * k)):
                q.c, q.R = t.c, t.R
            del g.parts[n + len(ps):]
        else:
            first = ps
        done.append(arm)
    dk = M.STEEL.but(name="knifehub", density=7, color=(120, 124, 132), reflect="medium", seamless=True)
    if bore:
        ring = dk.but(name="stamped", density=9, color=(92, 96, 104), edge=.06, pattern=lambda c: np.where(np.abs(np.hypot(*H.local(c.P)[::2]) - 2.0) < .07, .6, 1.0))
        g.ring(H(0, 0), H.U, 2.45, 2.45 - bore, .42, ring, sides=12, name="knifehub")
        S.decal(g, S.word("FALX"), H(1.38, .21, 0), -H.Z, -H.F, .06, M.WHITE, lift=.02, name="stamp")
    else:
        g.cyl(H(0, 0), H.U, 2.45, .42, dk, sides=12, name="knifehub")


def nuts(H, g):
    g.cyl(H(0, .42), H.U, 1.55, .6, round_(M.DARKMETAL), sides=12, name="washer")
    g.cyl(H(0, -.4), H.U, 1.6, .6, round_(M.DARKMETAL), sides=12, name="rider")
    g.cyl(H(0, -.85), H.U, 1.0, .5, M.STEEL, sides=8, name="nutplate")
    g.cyl(H(0, -1.2), H.U, .62, .8, M.STEEL, sides=8, name="nut")
    for k in range(3):
        S.bolt(g, H.polar(1.95, 60 + 120 * k, .16), H.U, .2, .2)


def spin(v):
    idle = v.group("SpinIdle", H.o)
    blade_parts(H, idle)
    nuts(H, idle)
    g0 = v.group("Spin0", H.o)
    g0.cyl(H(0, 0), H.U, 2.1, .2, round_(M.STEEL), sides=12, name="hub")
    nuts(H, g0)

    def ghost(r, d):
        """Blade wings broken up into arcs."""
        lead = np.degrees(np.interp(r, [2, 3.7, 5, 6.2], [1.0, .42, .23, .13]))
        trail = np.degrees(np.interp(r, [2, 3.7, 5, 6.2], [1.0, .48, .28, .17]))
        ring = (r * 8).astype(int)
        keep = (ring * 7 % 5 < 3) | (r > 5.9)
        return ((d < trail) | (d > 120 - lead)) & keep
    S.blur_disc(g0, H, .0, CUTR, 3, (206, 211, 218), density=8, r0=2.0, seed=11, fill=.36, solid=ghost, reach=.95)
    for k in range(1, 4):
        H.turned(v.group(f"Spin{k}", H.o), g0.parts, 30 * k, f"s{k}")
    worn = v.group("SpinWorn", H.o)
    blade_parts(H, worn, arms=(SNAPPED, ARM, SNAPPED))
    nuts(H, worn)


def build():
    v = Vehicle("brushcutter")
    body = v.group("Body", W(8))
    powerhead(body)
    shaft(body)
    harness(body)
    handlebar(body)
    gear_head(body)
    guard(body)
    spin(v)
    pull = v3((1, .22, .14))
    seat = W(14.7, 2.35, 2.15)
    end = S.starter_cord(v, seat, pull, 10.0, 1.0)
    body.beam(seat - pull * 1.4, seat + pull * .1, 1.6, 1.45, BLACK, name="pullseat")
    gr = GL * [1, 1, -1] + [0, 0, 16]
    ex = v3((-1.6, -.55, -.45))
    anchors = dict(gripR=gr, gripL=GL, gripRdir=GD * [1, 1, -1], gripLdir=GD, cut=H.o, cutRadius=CUTR, cutNormal=H.U,
                   exhaust=W(2.95, -.77, -5.06), exhaustDir=ex / np.linalg.norm(ex), cord=seat, cordEnd=end)
    return [(v, dict(ground=False, dirt=.15, density=4, anchors=anchors,
                     variants={"Spin": ["SpinIdle", "Spin0", "Spin1", "Spin2", "Spin3", "SpinWorn"], "Cord": S.CORD}))]
