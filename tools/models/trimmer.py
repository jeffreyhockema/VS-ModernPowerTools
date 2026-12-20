"""String trimmer: a light 25 cc straight-shaft machine, 32 px = 1 m. Powerhead at the rear, trigger grip round the shaft, loop
handle, bump-feed head with two lines under a dark guard."""
import math

import numpy as np

from models import shaftcommon as S
from models.shaftcommon import BK, BLACK, CASE, P2, PAINT, Head, decal, loft, round_, shaft_axes
from vkit import mats as M
from vkit.shape import Vehicle, v3
from vkit.skin import grid, skin

Y = 10.4                                            # height of the shaft's axis
W = shaft_axes(Y)
SR = .56                                            # shaft radius
GX = -36.2                                          # gear head
CUTR = 8.0
G = Head(W(GX))                                     # gear head axes
H = Head(G(0, -3.5))                                # the same axes, origin in the cutting plane


# ------------------------------------------------------------------ graphics
def cowl_gfx(c):
    x, y = c.P[:, 0], c.P[:, 1] - Y
    out = np.zeros(len(x), int)
    if abs(c.n[0]) > .8 or abs(c.n[2]) < .8:
        return out
    t = np.interp(x, [4.3, 5.8, 9.6, 11.7, 12.5], [2.0, 3.5, 4.15, 3.9, 3.3]) - y          # below the crease along the side
    wd = .22 + .115 * (x - 4.3)
    out[(t > .3) & (t < .3 + wd + .2)] = BK         # swoosh widening to the rear
    out[(t > .3) & (t < .3 + wd)] = P2
    out[(t > .3 + wd + .2) & (x > 10.55) & (y > .9) & ((y / .5) % 1 < .5) & (x < 11.5)] = BK     # cooling slots
    out[x > 12.3] = 0                                # the bevel towards the rear face stays plain
    return out


COWL = PAINT.but(name="cowl", graphics=cowl_gfx)
TANK = S.tank_mat(Y - 4.3, (216, 213, 202), (226, 170, 96), Y - 3.9)
SPOOL = BLACK.but(name="spool", color=(46, 47, 52), edge=.22)
GUARD = S.SHROUD.but(name="guard")


def cowl(g):
    secs = [(4.3, 1.55, .9, 1.45, 2.0, .85, 2.8), (5.8, 2.5, .3, 2.35, 3.5, 1.3, 5.0), (9.6, 2.85, .2, 2.65, 4.15, 1.5, 6.05), (11.7, 2.75, .3, 2.5, 3.9, 1.35, 5.6), (12.5, 2.3, .6, 2.05, 3.3, 1.05, 4.7)]
    V = [[W(x, yb, -w0), W(x, ym, -w1), W(x, yt, -w2), W(x, yt, w2), W(x, ym, w1), W(x, yb, w0)] for x, w0, yb, w1, ym, w2, yt in secs]
    loft(g, V, COWL, closed=False, th=.24, ew=.24, name="cowl", back=BLACK.but(edge=0))
    # intake scoop with its grille on the sloping front
    n = np.array([-2.2, 1.7, 0]) / math.hypot(2.2, 1.7)
    a, b = W(4.6, 3.18), W(5.55, 4.68)
    d = (b - a) / np.linalg.norm(b - a)
    n = np.array([-d[1], d[0], 0])
    g.beam(a + n * .05, b + n * .05, 1.75, .3, BLACK, up=n, name="scoop")
    for k in range(4):
        g.beam(a + d * (.3 + .42 * k) + n * .26 - v3((0, 0, .72)), a + d * (.3 + .42 * k) + n * .26 + v3((0, 0, .72)), .17, .2, M.PLASTIC_GREY, up=n, name="scoopbar")
    # ridge along the top, and the raised spine's accent
    S.bent(g, [W(6.0, 5.1), W(9.6, 6.1), W(11.6, 5.67)], .95, PAINT.but(name="spine", graphics=lambda c: np.where(np.abs(c.P[:, 2] - 8) < .22, BK, 0)), h=.34, name="spine")
    # brand on the sloping upper facets
    bm = S.slanted(S.word("FALX"), 4)
    for s in (-1, 1):
        p0, p1, p2 = W(5.8, 3.5, 2.35 * s), W(9.6, 4.15, 2.65 * s), W(9.6, 6.05, 1.5 * s)
        q0 = W(5.8, 5.0, 1.3 * s)
        cen = (p0 + p1 + p2 + q0) / 4
        nn = np.cross(p1 - q0, p2 - p0)
        nn = nn / np.linalg.norm(nn) * (1 if nn[2] * s > 0 else -1)
        r = (p1 - p0) / np.linalg.norm(p1 - p0) * s
        decal(g, bm, cen + nn * .05, r, np.cross(r, nn) * 1.0, .105, M.PAINT2, lift=.05, name="brand")


def powerhead(g):
    S.clutch_housing(g, W, 2.3, 5.1, .98, 2.35, S.DARKCASE, ribs=8)
    # crankcase and cylinder foot
    g.box(W(5.0, -2.3, -2.0), W(11.4, .9, 2.0), CASE, name="crankcase")
    g.box(W(5.6, -2.5, -2.25), W(10.9, -.9, 2.25), CASE, name="casefoot")
    for x in (6.1, 10.3):
        S.bolt(g, W(x, -1.7, 2.3), "z", .24, .4, sym=True)
    g.box(W(5.5, .6, -1.7), W(11.5, 3.2, 1.7), M.ENGINE_FINS, name="cylinder")
    cowl(g)
    S.recoil(g, W, 11.3, 13.2, 2.85, BLACK, M.PLASTIC_BLACK.but(name="recoil", color=(50, 51, 56), density=6), PAINT.but(name="hub", graphics=None))
    # tank, cap, foot
    S.fuel_tank(g, W, 4.5, 12.6, -6.3, -2.55, 2.75, TANK)
    cp = np.array([-.62, .55, .56])
    S.fuel_cap(g, W(5.0, -3.7, 1.75), cp, .92)
    S.bent(g, [W(5.4, -2.75, 1.6), W(6.3, -2.35, 2.45), W(7.6, -2.45, 2.5)], .16, M.RUBBER, name="tether")
    for x in (6.6, 11.2):                             # straps over the tank
        S.bent(g, [W(x, -2.5, 2.1), W(x, -3.2, 2.86), W(x, -5.6, 2.86), W(x, -6.38, 2.1)], .5, BLACK, h=.16, sym=True, name="tankstrap")
    g.box(W(5.5, -6.75, -2.1), W(12.2, -6.3, -1.35), BLACK, name="skid", sym=True)
    g.box(W(6.35, -6.7, -1.5), W(6.9, -6.42, 1.5), BLACK, name="skidbar")
    g.box(W(10.9, -6.7, -1.5), W(11.45, -6.42, 1.5), BLACK, name="skidbar")
    intake(g)
    muffler(g)
    # plug boot on top of the cowl's front, lead going in under the cowl
    S.spark_plug(g, W(5.35, 4.0, -1.25), (-.5, .75, -.45), [W(4.5, 4.6, -1.9), W(4.5, 3.4, -2.35), W(5.2, 2.2, -2.4)], r=.36)


def intake(g):
    """Carburettor, primer, choke and the filter box on the left."""
    g.box(W(5.9, -2.0, 2.0), W(10.4, 2.4, 3.0), S.DARKCASE, name="carb")
    secs = []
    for w, i, c in ((2.95, 0, .55), (4.25, .12, .6), (4.75, .65, .5)):
        secs.append([W(a, b, w) for a, b in S.chamfer(6.1 + i, 10.6 - i, -.75 + i, 2.95 - i, c)])
    fm = BLACK.but(name="filter", pattern=lambda c: np.where((c.n[2] > .8) & (np.abs(c.P[:, 1] - Y - 1.1) > 1.02), np.where(((c.P[:, 1] - Y) / .36) % 1 < .4, .7, 1.12), 1.0))
    loft(g, secs, fm, caps=(False, True), th=.2, ew=.2, name="filter", back=False)
    decal(g, S.word("T25"), W(8.08, 1.1, 4.75), (1, 0, 0), (0, -1, 0), .115, M.WHITE, name="model")
    g.cyl(W(10.0, 1.1, 4.72), "z", .36, .4, M.ACCENT.but(wear=0), sides=8, name="filterknob")
    g.box(W(6.9, 2.75, 3.3), W(7.9, 3.15, 4.0), BLACK, name="clip")
    g.box(W(8.9, 2.75, 3.3), W(9.9, 3.15, 4.0), BLACK, name="clip")
    g.box(W(6.0, -2.15, 2.6), W(10.2, -.85, 3.25), BLACK, name="carbcover")
    S.primer(g, W(6.95, -1.5, 3.3), (0, 0, 1), .5)
    g.box(W(8.5, -1.65, 3.2), W(9.9, -1.35, 3.42), M.PLASTIC_GREY, name="chokeslot")
    g.beam(W(9.5, -1.5, 3.3), W(9.75, -1.5, 4.1), .62, .26, M.Mat("choke", (40, 96, 190), edge=.2, density=6), up=(0, 1, 0), name="choke")


def muffler(g):
    body = [[W(a, b, -w) for a, b in S.chamfer(5.6 + i, 10.2 - i, -.7 + i, 3.0 - i, .6)] for w, i in ((2.55, 0), (4.0, 0), (4.35, .4))]
    loft(g, body, S.MUFFLER, caps=(False, True), th=.2, ew=.2, name="muffler", back=False)
    g.box(W(5.3, -.9, -2.71), W(10.5, 3.17, -2.5), M.DARKMETAL, name="heatplate")
    # guard: frame and louvres standing clear of the can
    z0, z1 = -5.0, -4.72
    for a, b in ((-1.0, -.55), (2.85, 3.3)):
        g.box(W(5.2, a, z0), W(10.6, b, z1), BLACK, name="guardrail")
        for x in (5.2, 10.15):
            g.box(W(x, a, z1 - .03), W(x + .45, b, -2.6), BLACK, name="guardpost")
    for x in (5.2, 10.15):
        g.box(W(x, -.58, z0 + .01), W(x + .45, 2.88, z1 - .01), BLACK, name="guardside")
    for k in range(3):
        y = -.02 + 1.0 * k
        g.box(W(5.6, y, z0 + .02), W(10.2, y + .38, z1), BLACK, rot_=(-24, 0, 0), name="guardslat")
    for k in range(3):                                 # over the top
        g.box(W(6.2 + 1.35 * k, 2.95, -4.9), W(6.75 + 1.35 * k, 3.2, -2.6), BLACK, name="guardtop")
    g.tube(W(5.75, .2, -3.5), W(4.75, -.15, -3.85), .5, S.MUFFLER, sides=8, cap=S.SOOT, name="outlet")
    g.cyl(W(4.9, -.09, -3.8), (-1, -.35, -.35), .62, .22, M.DARKMETAL, cap=S.SOOT, sides=8, name="outletlip")


def rear_grip(g):
    """Trigger grip round the shaft ahead of the engine."""
    g.tube(W(2.4), W(-5.3), SR + .25, M.DARKMETAL, sides=8, name="inner")
    a, b = -4.5, .9
    rub = M.RUBBER.but(name="reargrip", density=7, edge=.1, seamless=True, pattern=lambda c: np.where((c.P[:, 0] / .58 % 1 < .3), .55, 1.12))
    g.tube(W(a), W(b), 1.06, rub, sides=8, name="grip")
    g.tube(W(-3.2), W(-.6), 1.13, rub, sides=8, name="gripswell", cap=M.RUBBER)
    for x, r, w in ((a - .2, 1.24, .6), (b + .5, 1.27, 1.2), (b + 1.35, 1.02, .6)):
        g.cyl(W(x), "x", r, w, round_(M.RUBBER), sides=8, name="gripend")
    # trigger housing, trigger, lockout on top
    g.box(W(-.4, -1.75, -.5), W(1.5, -.7, .5), BLACK, name="trighousing")
    S.bent(g, [W(-4.4, -.8), W(-4.75, -1.7), W(-4.5, -2.75), W(-3.9, -3.0)], .62, BLACK, h=.4, name="fingerguard")
    t = PAINT.but(name="trigger")
    g.beam(W(-.1, -1.35), W(-3.1, -1.45), .56, .85, t, name="trigger")
    g.beam(W(-.6, -1.75), W(-2.5, -1.95), .5, .4, t, name="trigger")
    g.beam(W(-2.4, -1.8), W(-3.5, -2.35), .54, .42, t, name="trigger")
    g.beam(W(-3.5, 1.12), W(-.9, 1.42), .55, .34, t, name="lockout")
    g.box(W(-.95, 1.0, -.4), W(-.45, 1.55, .4), BLACK, name="lockhinge")
    # stop switch on the left of the housing
    g.box(W(.95, -.2, 1.0), W(1.95, .75, 1.42), BLACK, name="switchbox")
    g.box(W(1.2, .05, 1.4), W(1.6, .5, 1.62), M.SPRING.but(name="stop", density=7), name="stopswitch")
    S.bent(g, [W(1.4, -1.3, .3), W(2.5, -1.75, 1.2), W(4.2, -2.2, 2.35), W(5.6, -1.6, 2.75), W(6.2, -1.2, 2.7)], .24, M.RUBBER, name="throttlecable")
    S.bent(g, [W(1.8, .3, 1.2), W(2.7, .1, 1.45), W(4.0, .0, 2.2), W(5.1, .0, 2.5), W(6.0, .0, 2.5)], .2, M.RUBBER, name="stopwire")


def loop_handle(g):
    """D loop: bracket on the shaft, bow above it leaning back to the operator."""
    x0 = -16.6
    S.clamp(g, W, x0, 1.02, 1.5, BLACK, up=0)
    g.box(W(x0 - .79, .6, -1.35), W(x0 + .79, 1.55, 1.35), BLACK, name="loopbase")
    lean = .22
    prof = [(1.1, 1.0), (1.35, 2.5), (2.9, 3.45), (6.1, 3.2), (7.35, 2.0), (7.6, 0)]        # up, left
    bar = BLACK.but(name="bow", edge=.2)
    L = [W(x0 + u * lean, u, w) for u, w in prof]
    S.bent(g, L[:4], .92, bar, round_=True, sym=True, name="bow")
    rub = M.RUBBER.but(name="bowgrip", density=7, edge=.06, pattern=lambda c: np.where((c.P[:, 2] / .5) % 1 < .34, .62, 1.16))
    g.tube(L[4] * [1, 1, 0] + [0, 0, 8 - 2.1], L[4] * [1, 1, 0] + [0, 0, 8 + 2.1], .62, rub, sides=8, name="bowgrip", cap=M.RUBBER)
    g.tube(L[3], W(x0 + 7.33 * lean, 7.33, 1.95), .62, M.RUBBER, sides=8, ext=.14, sym=True, name="bowcorner", cap=M.RUBBER)
    g.cyl(L[3], L[3] - L[2], .64, .24, M.RUBBER, sides=8, name="bowring", sym=True)
    g.beam(W(x0 + .3, 1.45, -2.2), W(x0 + .3, 1.45, 2.2), .5, .5, bar, name="bowfoot")
    for s in (-1, 1):
        S.bolt(g, W(x0, 1.62, s * .85), "y", .26, .34)
    return W(x0 + 7.35 * lean, 7.35, 0)


def shaft(g):
    g.tube(W(2.5), W(GX + 2.2), SR, S.TUBE, sides=8, name="shaft")
    # painted sleeve with the stripes of the cowl, warning label, hanger for the strap
    sl = PAINT.but(name="sleeve", graphics=lambda c: np.select([np.abs(c.P[:, 0] + 24.3) < .32, np.abs(c.P[:, 0] + 24.3) < .5, np.abs(c.P[:, 0] + 23.3) < .16], [P2, BK, P2], 0))
    g.tube(W(-22.6), W(-28.6), SR + .06, sl, sides=8, name="sleeve")
    g.cyl(W(-22.5), "x", SR + .16, .3, BLACK, sides=8, name="sleevering")
    g.cyl(W(-28.7), "x", SR + .16, .3, BLACK, sides=8, name="sleevering")
    lab = S.LABEL.but(name="tag", density=8, pattern=lambda c: np.where(((np.abs(c.P[:, 0] + 8.0) > 1.0) | ((c.P[:, 0] * 4).astype(int) % 2 == 0) & (np.abs(c.n[1]) < .5))[:, None], np.array([[240., 196, 30]]), np.array([[34., 34, 36]])))
    g.tube(W(-6.6), W(-9.6), SR + .035, lab, sides=8, name="tag")
    g.cyl(W(-11.6), "x", .86, .62, BLACK, sides=8, name="hanger")
    g.ring(W(-11.6, 1.35), "x", .62, .2, .22, M.STEEL, sides=8, name="hangring")


def gear_head(g):
    RC = round_(CASE)
    g.cyl(W(GX + 2.9), "x", .98, 1.9, RC, sides=12, name="socket")
    g.cyl(W(GX + 3.95), "x", 1.1, .36, RC, sides=12, name="socketlip")
    g.box(W(GX + 2.2, -.85, -1.25), W(GX + 3.6, -.35, 1.25), CASE, name="pinch")
    S.bolt(g, W(GX + 2.9, -.6, 1.3), "z", .26, .3, sym=True)
    g.beam(W(GX + 2.3), G(.25, .1), 1.75, 1.7, CASE, name="neck")
    g.cyl(G(0, .0), G.U, 1.36, 2.1, RC, sides=12, name="gearcase")
    g.cyl(G(0, 1.12), G.U, 1.1, .34, RC, sides=12, name="gearcap")
    S.bolt(g, G(0, 1.35), G.U, .3, .3)
    g.box(G(0, 0)[:] + [-.3, -.2, 1.2], G(0, 0) + [.3, .4, 1.5], CASE, name="boss")
    S.bolt(g, G(0, 0) + [0, .1, 1.55], "z", .24, .26, M.BRASS)
    g.cyl(G(0, -1.2), G.U, 1.62, .4, S.DARKCASE, sides=12, name="dustcup")
    g.cyl(G(0, -1.6), G.U, .5, .6, M.STEEL, sides=8, name="arbor")


def guard(g):
    ang = [-74, -56, -18, 18, 56, 74]
    rows = [(2.2, 2.25), (5.0, 2.15), (7.4, 1.55), (8.75, .75), (8.95, -.55)]
    V = [H.polar(r, 180 - a, u) for r, u in rows for a in ang]
    skin(g, V, grid(len(rows), len(ang)), GUARD, out=lambda c: np.array([0, 0, 0]) + (c - H(0, -6)), th=.22, ew=.26, name="guard", along=H.Z)
    for a in (-60, -14, 14, 60):                      # stiffening ribs on top
        g.beam(H.polar(3.0, 180 - a, 2.42), H.polar(7.1, 180 - a, 1.86), .22, .34, GUARD, up=H.U, name="guardrib")
    # bracket to the gear head's socket
    H.box(g, (-4.4, -1.3), (2.2, 2.75), (-1.25, 1.25), BLACK, name="bracket")
    g.beam(W(GX + 3.0, -.7), H(-3.6, 2.5), 1.5, .5, BLACK, up=(-1, 0, 0), name="bracketarm")
    for s in (-1, 1):
        S.bolt(g, H(-3.6, 2.85, s * .8), H.U, .27, .3)
        S.bolt(g, H(-1.9, 2.85, s * .85), H.U, .27, .3)
    # line cutter on the skirt's right end
    a = 180 + 66
    t = H.polar(1, a + 90) - H.o
    r = H.polar(1, a) - H.o
    p = H.polar(8.78, a, .05)
    g.beam(p - t * .9 - r * .3, p + t * .75 - r * .3, 1.5, .14, M.STEEL.but(name="knife", density=7, pattern=lambda c: np.where((H.polar(1, a) - H.o) @ (c.P - p).T < -.45, 1.25, .95)), up=H.U, name="linecutter")
    S.bolt(g, p + r * .35 + H.U * .12, H.U, .22, .2)
    # warning label on the left half, distance pictogram on the right half
    for bm, ang_, px in ((S.WARNING, 180 - 37, .094), (S.DISTANCE, 180 + 37, .13)):
        c0, c1 = H.polar(5.0, ang_, 2.15), H.polar(7.4, ang_, 1.55)
        rr = (c1 - c0) / np.linalg.norm(c1 - c0)
        tt = np.cross(rr, H.U)
        tt = H.polar(1, ang_ + 90) - H.o
        up = np.cross(tt, rr)
        up = up if up @ H.U > 0 else -up
        # read from behind, by the operator: text's down points towards the rear
        right = -tt if (-tt) @ H.Z < 0 else tt
        down = np.cross(right, up)
        right, down = (right, down) if down @ H.F < 0 else (-right, -down)
        decal(g, bm, (c0 + c1) / 2 + up * .0, right, down, px, S.LABEL, lift=.06, name="warning")


def spool_head(g):
    """Bump-feed head: body with grip ribs, two eyelets, bump knob."""
    prof = [(1.45, 1.75), (2.15, 1.35), (2.3, .5)]
    n = 12
    loft(g, [[H.polar(r, 360 * (k + .5) / n, u) for k in range(n)] for r, u in prof], SPOOL, caps=(True, False), th=.24, ew=.2, name="spooltop", crease=40, back=False)
    g.cyl(H(0, 0), H.U, 2.14, 1.1, round_(SPOOL), sides=12, name="spoolband")
    g.cyl(H(0, -.75), H.U, 2.3, .55, round_(SPOOL), sides=12, name="spoolbase")
    out = H.box(g, (2.0, 2.36), (-1.0, .62), (.95, 1.35), SPOOL, name="spoolrib")
    for a in (60, 120, 180, 240, 300):
        H.turned(g, out, a, f"r{a}")
    e = g.cyl(H(2.25, 0), H.F, .42, .55, M.BRASS, cap=S.SOOT, sides=8, name="eyelet")
    H.turned(g, e, 180, "e")
    g.cyl(H(0, -1.2), H.U, 1.55, .5, PAINT.but(name="knobring"), sides=12, name="knobring")
    g.cyl(H(0, -1.6), H.U, 1.28, .8, round_(SPOOL), sides=12, name="knob")
    g.cyl(H(0, -2.0), H.U, .85, .5, SPOOL, sides=8, name="knobtip")


def spin(v):
    idle = v.group("SpinIdle", H.o)
    spool_head(idle)
    droop = [(2.4, 0), (3.6, -.05), (4.9, -.45), (6.0, -1.1), (6.8, -2.0)]
    line = S.bent(idle, [H(f, u, .25 * k * .3) for k, (f, u) in enumerate(droop)], .27, S.LINE, name="line")
    H.turned(idle, line, 180, "l")
    g0 = v.group("Spin0", H.o)
    spool_head(g0)
    line = g0.beam(H(2.4), H(CUTR), .24, .24, S.LINE, up=H.U, name="line")
    H.turned(g0, line, 180, "l")
    blur(g0)
    for k in range(1, 4):
        H.turned(v.group(f"Spin{k}", H.o), g0.parts, 45 * k, f"s{k}")
    worn = v.group("SpinWorn", H.o)        # the line is used up: two frayed stubs
    spool_head(worn)
    stub = S.bent(worn, [H(2.4), H(2.9, -.1), H(3.2, -.35, .12)], .27, S.LINE, name="line")
    H.turned(worn, stub, 180, "l")


def blur(g):
    c = (255, 168, 92)
    S.blur_disc(g, H, .03, CUTR, 2, c, density=7, r0=2.6, seed=5, fill=.34)


def build():
    v = Vehicle("trimmer")
    body = v.group("Body", W(8))
    powerhead(body)
    rear_grip(body)
    shaft(body)
    gl = loop_handle(body)
    gear_head(body)
    guard(body)
    spin(v)
    seat = W(13.1, 1.75, 1.6)
    end = S.starter_cord(v, seat, (1, .18, .12), 9.0, .85)
    body.beam(seat - [1.0, .18, .12], seat + [.12, .02, .015], 1.35, 1.2, BLACK, name="pullseat")
    anchors = dict(gripR=W(-1.8), gripL=gl, gripRdir=(-1, 0, 0), gripLdir=(0, 0, -1), cut=H.o, cutRadius=CUTR, cutNormal=H.U,
                   exhaust=W(4.6, -.2, -3.9), exhaustDir=v3((-.9, -.3, -.32)) / np.linalg.norm((-.9, -.3, -.32)), cord=seat, cordEnd=end)
    return [(v, dict(ground=False, dirt=.12, density=4, anchors=anchors,
                     variants={"Spin": ["SpinIdle", "Spin0", "Spin1", "Spin2", "Spin3", "SpinWorn"], "Cord": S.CORD}))]
