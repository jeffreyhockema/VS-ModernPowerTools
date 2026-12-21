"""FALX 5500 open-frame generator, a block: 16 px = 1 m, a little chunkier than the real 70 x 55 x 55 cm.

Long side along z. Tubular black frame (two end loops, base rails), the tank on top with its gauge and cap, the alternator at the
-z end with the control panel in front of it (facing -X), the four-stroke engine at the +z end: crankcase, cylinder leaning
back, blower housing with the recoil starter facing +z, air filter in front, muffler and spark arrester at the back (+X).
Two wheels under the engine end, the handle folded down at the alternator end."""
import math

import numpy as np

from models.blockcommon import BRASS, PANEL, RUBBERCAP, drum, duplex, half_turn, knob, led, mesh, rocker, rounded, twistlock
from models.sawcommon import P2, cap, decal, loft, small, word
from vkit import mats as M
from vkit.shape import Vehicle, v3
from vkit.skin import skin

D = 10
TANK = M.PAINT.but(name="tank", density=D, wear=.04, edge=.12, grain=.012, mottle=.03)
RED = M.PAINT.but(name="cover", density=D, wear=.05, edge=.14)
FRAME = M.BLACKMETAL.but(name="frame", density=D, wear=.14, edge=.2, reflect="mild")
CAST = M.CASTALU.but(name="cast", density=D, dirt=.8)
FINS = CAST.but(name="fins")
SHROUD = M.Mat("shroud", (38, 39, 44), grain=.03, mottle=.03, edge=.16, density=D, dirt=.4, reflect="mild")
BLACK = M.PLASTIC_BLACK.but(density=D)
STEELP = M.STEEL.but(density=D, wear=0)

ZA, ZB = 2.3, 13.7                  # end loops
XL, XR = 3.5, 12.5                  # front and back rails
BY, TOP = .95, 9.45                 # base rail and loop top (tube centres)
TR = .34                            # frame tube radius
CX, CY = 8.2, 3.95                  # crankshaft / alternator axis (along z)
ZW, WR = 12.55, 1.55                # wheel axle, wheel radius
TY0, TY1 = 6.9, 9.25                # tank bottom, top


def bent(g, pts, r, mat, name):
    """Round tube through points; every second piece a hair slimmer so the overlapping elbows never share a plane."""
    for k, (a, b) in enumerate(zip(pts[:-1], pts[1:])):
        g.tube(a, b, r - .012 * (k % 2), mat, sides=8, ext=r * .35, name=name)


def frame(g):
    n0 = len(g.parts)
    z = ZA
    loop = [(XL, BY), (XL, 8.6), (XL + .3, 9.15), (XL + .95, TOP), (XR - .95, TOP), (XR - .3, 9.15), (XR, 8.6), (XR, BY), (XL, BY)]
    bent(g, [v3((x, y, z)) for x, y in loop], TR, FRAME, "loop")
    bent(g, [v3((XL, BY, ZA)), v3((XL, BY, ZB))], TR, FRAME, "rail")
    g.tube((XL, 6.55, z), (XR, 6.55, z), TR * .85, FRAME, sides=8, name="tankbar")
    g.tube((XL + .2, BY, 3.35), (XR - .2, BY, 3.35), TR * .85, FRAME, sides=8, name="cross")
    # rubber foot under the rail at this end (the other end stands on the wheels: its copy is removed below)
    foot = g.box((XL - .42, 0, 2.75), (XL + .42, BY - TR + .05, 3.6), M.RUBBER.but(density=D), name="foot")
    half_turn(g, g.parts[n0:])
    g.parts.remove(g.parts[-1])                                              # the copied foot would sit under the wheels
    g.box((XR - .42, 0, 2.75), (XR + .42, BY - TR + .05, 3.6), M.RUBBER.but(density=D), name="foot")
    # cradle: the steel tray the engine and the alternator stand on, with rubber mounts
    tray = M.DARKMETAL.but(name="tray", density=D, wear=.1)
    g.box((4.4, 1.25, 3.0), (12.0, 1.45, 12.9), tray, name="tray")
    for x0, x1 in ((XL, 4.45), (11.95, XR)):
        g.box((x0, 1.05, 3.0), (x1, 1.3, 3.7), tray, name="traybracket")
        g.box((x0, 1.05, 12.2), (x1, 1.3, 12.9), tray, name="traybracket")
    for x in (5.6, 10.8):
        for z in (4.2, 10.6):
            drum(g, (x, 1.6, z), "y", .38, .32, M.RUBBER.but(density=D), sides=8, name="mount")


def wheels(g):
    n0 = len(g.parts)
    x0, x1 = XL - TR - 1.15, XL - TR - .25
    c = v3(((x0 + x1) / 2, WR, ZW))
    tread = M.TREAD.but(name="tread", density=D, pattern=lambda q: np.where((np.degrees(np.arctan2(q.P[:, 1] - WR, q.P[:, 2] - ZW)) / 360 * 18) % 1 < .45, .55, 1.1))
    g.ring(c, "x", WR, .5, x1 - x0, tread, cap=M.RUBBER.but(density=D), sides=16, name="tyre")
    rim = M.Mat("rim", (64, 66, 72), grain=.03, edge=.14, density=D)
    g.ring(c, "x", WR - .45, .3, (x1 - x0) * .9, rim, sides=16, name="rim")
    drum(g, c + (-.05, 0, 0), "x", WR - .7, (x1 - x0) * .55, rim.but(name="dish", color=(52, 54, 60)), sides=12, name="dish")
    g.radial(c, "x", 6, lambda h: h.beam(c + (-.12, .32, 0), c + (-.12, WR - .72, 0), .38, .3, rim, up=(1, 0, 0), name="spoke"))
    drum(g, c + (-.32, 0, 0), "x", .35, .3, STEELP, sides=8, name="hub")
    half_turn(g, g.parts[n0:], (8, 0, ZW))
    g.tube((x0 + .3, WR, ZW), (16 - x0 - .3, WR, ZW), .18, STEELP, sides=8, name="axle")
    for x in (XL, XR):                                                       # brackets from the rails down to the axle
        g.box((x - .1, BY - .2, ZW - .45), (x + .1, WR + .35, ZW + .45), FRAME, name="axlebracket")


def handle(g):
    """The handle folded down outside the alternator end loop: two arms, the cross bar with its grip."""
    z = ZA - TR - .32
    for x in (XL, XR):
        g.tube((x, 6.3, z), (x, 2.55, z), .27, FRAME, sides=8, name="arm", ext=.1)
        drum(g, (x, 6.3, z + .32), "z", .3, .9, FRAME, sides=8, name="pivot")
        g.cyl((x, 6.3, z - .2), "z", .2, .12, STEELP, sides=8, name="pivotbolt")
    g.tube((XL - .05, 2.45, z), (XR + .05, 2.45, z), .27, FRAME, sides=8, name="handlebar", ext=.12)
    g.tube((5.4, 2.45, z), (10.6, 2.45, z), .42, M.Mat("foam", (33, 33, 36), grain=.14, density=D), sides=12, name="grip",
           cap=M.RUBBER.but(density=D))


def tank(g):
    S = [(-3.5, TY0), (3.5, TY0), (3.72, 7.3), (3.72, 8.65), (3.2, TY1), (-3.2, TY1), (-3.72, 8.65), (-3.72, 7.3)]

    def sec(z, k):
        return [v3((8 + dx * k, TY0 + (y - TY0) * (.82 + .18 * k), z)) for dx, y in S]
    rows = [sec(2.75, .9), sec(3.25, 1.0), sec(12.75, 1.0), sec(13.25, .9)]
    loft(g, rows, TANK, (8, 8, 8), closed=True, name="tank", th=.22, ew=.22)
    # flange round the bottom seam, rubber pads on the frame's tank bars
    g.box((4.45, TY0 - .14, ZA + .1), (11.55, TY0 + .02, ZB - .1), TANK.but(name="flange", graphics=None), name="flange")
    for x in (5.0, 11.0):
        for z in (ZA, ZB):
            g.box((x - .35, 6.85, z - .3), (x + .35, TY0 - .1, z + .3), M.RUBBER.but(density=D), name="pad")
    # filler cap near the engine end, gauge near the other
    g.cyl((8, TY1 + .05, 11.3), "y", .9, .16, STEELP, sides=12, name="neck")
    cap(g, (8, TY1 + .1, 11.3), (0, 1, 0), .78, .42, mat=BLACK.but(density=20, edge=.2))
    gface = M.Mat("gauge", (228, 226, 214), density=40, edge=0, grain=.01, mottle=.0, pattern=_gauge(8.0, 4.6))
    drum(g, (8, TY1 + .07, 4.6), "y", .62, .14, M.CHROME.but(density=24), sides=12, name="gaugering")
    g.cyl((8, TY1 + .1, 4.6), "y", .48, .14, gface.but(name="gaugeside", pattern=None), cap=gface, sides=12, name="gauge")
    # warning label on top
    lab = M.Mat("label", (226, 224, 214), density=24, edge=.0, grain=.01, mottle=.0, dirt=.5, pattern=_label)
    g.box((6.9, TY1 - .05, 6.3), (9.1, TY1 + .03, 8.9), lab, name="label")
    # badge on both long sides
    decal(g, (8 - 3.72 - .005, 7.95, 8.0), (-1, 0, 0), word("FALX"), .115, slot=P2)
    decal(g, (8 + 3.72 + .005, 7.95, 8.0), (1, 0, 0), word("FALX"), .115, slot=P2)
    decal(g, (8 - 3.72 - .005, 7.15, 11.4), (-1, 0, 0), small("5500"), .085, color=(226, 226, 220))


def _label(c):
    """Warning sticker seen from above: a yellow band with the triangle, lines of small print."""
    s, t = c.st[:, 0] / c.size[0], c.st[:, 1] / c.size[1]
    out = np.full((len(s), 3), np.nan)
    if c.n[1] < .5:
        return 1.0, out
    out[t < .26] = (232, 190, 40)
    tri = (t < .23) & (t > .04) & (np.abs(s - .14) < (t - .04) * .5)
    out[tri] = (30, 30, 32)
    lines = (t > .34) & (t < .94) & ((t * 22) % 2 < .9) & (s > .07) & (s < .93 - .3 * ((t * 11).astype(int) % 3 == 2))
    out[lines] = (70, 70, 74)
    return 1.0, out


def _gauge(cx, cz):
    """Fuel gauge seen from above: E (red) to F arc, the needle at three quarters."""
    def f(c):
        dx, dz = c.P[:, 0] - cx, c.P[:, 2] - cz
        r = np.hypot(dx, dz)
        a = np.degrees(np.arctan2(dx, dz))                 # 0 = towards +z
        out = np.full((len(r), 3), np.nan)
        arc = (np.abs(r - .34) < .05) & (np.abs(a) < 70)
        out[arc] = (40, 40, 44)
        out[arc & (a < -40)] = (200, 40, 34)
        t = math.radians(35)
        u = dx * math.sin(t) + dz * math.cos(t)
        v = -dx * math.cos(t) + dz * math.sin(t)
        needle = (np.abs(v) < .035) & (u > -.05) & (u < .36)
        out[needle] = (210, 40, 30)
        out[r < .07] = (30, 30, 34)
        return 1.0, out
    return f


def alternator(g):
    z0, z1 = 3.3, 7.45
    ribs = M.DARKMETAL.but(name="stator", density=D, pattern=lambda q: np.where(((q.P[:, 2] - z0) / .42) % 1 < .3, .55, 1.08) if abs(q.n[2]) < .5 else np.ones(len(q.P)))
    g.cyl((CX, CY, (z0 + z1) / 2), "z", 2.0, z1 - z0, ribs, cap=M.DARKMETAL.but(density=D), sides=16, name="stator")
    # end cover with its vent slots, painted
    slots = RED.but(name="endcover", density=14, pattern=lambda q: np.where(
        (np.abs(np.hypot(q.P[:, 0] - CX, q.P[:, 1] - CY) - 1.25) < .42) & ((np.degrees(np.arctan2(q.P[:, 1] - CY, q.P[:, 0] - CX)) / 360 * 12) % 1 < .5) & (q.n[2] < -.5),
        .18, 1.0))
    g.cyl((CX, CY, z0 - .3), "z", 2.08, .6, RED, cap=slots, sides=16, name="endcover")
    g.cyl((CX, CY, z0 - .66), "z", .55, .14, CAST.but(edge=0), sides=12, name="bearingcap")
    g.cyl((CX, CY, z1 + .2), "z", 2.12, .4, RED, cap=RED.but(edge=0), sides=16, name="adapter")
    for s in (-1, 1):                                                       # feet to the mounts
        g.box((CX + s * 2.6 - .5, 1.45, 3.9), (CX + s * 2.6 + .5, 1.75, 4.5), CAST, name="altfoot")
        g.box((CX + s * 1.6 - .5, 1.45, 3.9), (CX + s * 2.6 + .1, 2.6, 4.5), CAST, name="altleg", rot_=(0, 0, 0))
    for k in range(4):                                                      # through bolts
        a = math.radians(45 + 90 * k)
        drum(g, (CX + 2.0 * math.cos(a), CY + 2.0 * math.sin(a), z0 - .66), "z", .13, .12, STEELP, sides=8, name="thrubolt")


def engine(g):
    za, zb = 7.4, 11.4
    # crankcase and sump
    g.box((6.1, 1.75, za + .2), (10.4, 5.15, zb), CAST, name="crankcase")
    g.box((5.85, 2.05, za + .45), (10.65, 4.85, zb - .25), CAST.but(name="case2", color=(128, 131, 137)), name="caseside")
    g.box((6.2, 1.45, za + .4), (10.2, 1.8, zb - .2), CAST, name="enginefoot")
    for x in (6.6, 9.8):
        for z in (za + .8, zb - .6):
            drum(g, (x, 1.83, z), "y", .16, .1, STEELP, sides=8, name="footbolt")
    # cylinder leaning 28 degrees towards the back, cooling fins, head, valve cover
    tilt = -28.0
    zc = (za + zb) / 2 + .2
    piv = (CX + .3, CY + .6, zc)

    def tb(lo, hi, mat, name):
        g.box(lo, hi, mat, rot_=(0, 0, tilt), pivot=piv, name=name)
    x, y = piv[0], piv[1]
    tb((x - 1.2, y + .2, zc - 1.25), (x + 1.2, y + 2.0, zc + 1.25), CAST.but(name="barrel", color=(110, 112, 118)), "barrel")
    for k in range(5):
        e = .1 * (k % 2)
        tb((x - 1.55 + e, y + .45 + k * .33, zc - 1.6 + e), (x + 1.55 - e, y + .62 + k * .33, zc + 1.6 - e), FINS, "fin")
    tb((x - 1.35, y + 2.0, zc - 1.4), (x + 1.35, y + 2.55, zc + 1.4), CAST, "head")
    tb((x - 1.1, y + 2.55, zc - 1.15), (x + 1.1, y + 2.95, zc + 1.15), M.Mat("valvecover", (58, 60, 66), grain=.04, edge=.18, density=D, reflect="mild"), "valvecover")
    for dx in (-.7, .7):
        for dz in (-.75, .75):
            tb((x + dx - .12, y + 2.95, zc + dz - .12), (x + dx + .12, y + 3.08, zc + dz + .12), STEELP, "vcbolt")
    # spark plug on the head's front face, lead to the coil
    a = math.radians(tilt)
    up, fw = v3((-math.sin(a), math.cos(a), 0)), v3((math.cos(a), math.sin(a), 0))
    hp = v3(piv) + up * 2.25 - fw * 1.35 + v3((0, 0, -.5))
    g.tube(hp, hp - fw * .45, .22, STEELP, sides=8, name="plughex")
    g.tube(hp - fw * .4, hp - fw * .85, .16, M.Mat("porcelain", (236, 234, 226), density=20), sides=8, name="porcelain")
    g.tube(hp - fw * .8, hp - fw * 1.3, .26, BLACK, sides=8, name="boot")
    g.path([hp - fw * 1.25, hp - fw * 1.3 - up * .6, v3((6.4, 5.4, 11.0))], .2, M.RUBBER.but(density=D), name="lead")
    # blower housing over the flywheel, recoil starter facing +z
    out = rounded(5.55, 11.0, 2.4, 6.55, .9, 2)
    zf, zr = zb - .1, 12.5
    V = [v3((x_, y_, zf)) for x_, y_ in out] + [v3((x_, y_, zr)) for x_, y_ in out]
    n = len(out)
    F = [tuple(range(n, 2 * n))] + [(k, (k + 1) % n, n + (k + 1) % n, n + k) for k in range(n)]
    c0 = v3((8.3, 4.4, zf - .5))
    skin(g, V, F, SHROUD, out=lambda q: q - c0, th=.2, ew=.22, name="blower")
    rec = M.PAINT.but(name="recoil", density=14, wear=.05, pattern=lambda q: np.where(
        (q.n[2] > .5) & (np.abs(np.hypot(q.P[:, 0] - CX, q.P[:, 1] - CY) - 1.05) < .22) & ((np.degrees(np.arctan2(q.P[:, 1] - CY, q.P[:, 0] - CX)) / 360 * 16) % 1 < .45), .2, 1.0))
    g.cyl((CX, CY, zr + .2), "z", 1.5, .4, RED, cap=rec, sides=16, name="recoil")
    drum(g, (CX, CY, zr + .48), "z", .55, .2, SHROUD, name="recoilhub")
    g.radial((CX, CY, zr + .2), "z", 4, lambda h: h.box((CX - .2, CY + 1.35, zr - .05), (CX + .2, CY + 1.75, zr + .35), SHROUD, name="ear"), start=45)
    # starter grip at the top front of the housing, its cord into the guide
    gp = v3((5.95, 5.55, zr + .45))
    g.box(gp + (-.22, -.35, -.25), gp + (.22, .05, .25), SHROUD, name="ropeguide")
    g.beam(gp + (-.75, .35, 0), gp + (.75, .35, 0), .45, .42, BLACK.but(name="startgrip", density=20, edge=.2), name="startgrip")
    g.tube(gp + (0, .02, 0), gp + (0, .2, 0), .09, M.Mat("cord", (214, 204, 172), density=30), sides=4, name="cord")


def muffler(g):
    shell = M.EXHAUST.but(name="muffler", density=D)
    g.box((10.55, 3.95, 7.9), (11.85, 6.25, 11.2), shell, name="muffler")
    g.tube((10.0, 5.6, 9.4), (10.6, 5.4, 9.4), .35, shell, sides=8, name="header")
    perf = M.STEEL.but(name="heatshield", color=(132, 134, 140), density=16, wear=0, pattern=lambda q: np.where(
        (np.abs(q.n[0]) > .5) & ((q.P[:, 1] / .3) % 1 < .5) & ((q.P[:, 2] / .3) % 1 < .5), .25, 1.0))
    g.box((11.85, 3.8, 7.75), (12.02, 6.45, 11.35), perf, name="shield")
    g.box((10.6, 6.25, 7.75), (12.02, 6.4, 11.35), STEELP, name="shieldtop")
    for y in (4.0, 6.25):
        for z in (7.95, 11.15):
            drum(g, (12.06, y, z), "x", .1, .08, STEELP, sides=8, name="shieldscrew")
    # outlet with the spark arrester screen, pointing back
    g.tube((11.6, 4.35, 8.25), (12.5, 4.35, 8.25), .3, M.EXHAUST.but(name="outlet", color=(96, 86, 78), density=D), sides=8, name="outlet")
    g.cyl((12.52, 4.35, 8.25), "x", .24, .04, M.EXHAUST.but(name="screen", pattern=mesh(.09), density=40), sides=8, name="screen")


def intake(g):
    """Air filter box in front of the engine, choke, fuel valve, oil filler."""
    box = M.PLASTIC_BLACK.but(name="filterbox", density=D)
    g.box((4.75, 3.55, 8.3), (6.15, 6.2, 11.0), box, name="filterbox")
    vent = box.but(name="filtercover", density=14, pattern=lambda q: np.where((q.n[0] < -.5) & ((q.P[:, 1] / .32) % 1 < .45) & (q.P[:, 1] < 5.7) & (q.P[:, 1] > 4.0), .35, 1.0))
    g.box((4.6, 3.7, 8.45), (4.8, 6.05, 10.85), vent, name="filtercover")
    for y in (3.75, 6.0):
        g.box((4.5, y - .14, 9.45), (4.65, y + .14, 9.85), STEELP, name="clip")
    g.box((5.3, 3.05, 9.0), (6.1, 3.6, 10.2), CAST, name="carb")
    g.box((4.8, 3.15, 10.25), (5.3, 3.4, 10.9), M.Mat("choke", (196, 40, 34), density=24), name="choke")
    # fuel valve under the tank, the hose down to the carburettor
    g.box((5.05, 6.35, 9.9), (5.75, 6.8, 10.5), BLACK, name="valve")
    g.box((4.75, 6.45, 10.05), (5.1, 6.65, 10.95), M.Mat("valvelever", (230, 190, 40), density=24), name="valvelever")
    g.path([v3((5.4, 6.35, 10.2)), v3((5.0, 5.0, 11.2)), v3((5.5, 3.4, 10.5))], .2, M.RUBBER.but(density=D), name="fuelhose")
    # oil filler with the yellow dipstick, low on the crankcase front
    g.tube((6.0, 2.1, 8.0), (5.45, 2.55, 8.0), .3, CAST, sides=8, name="oilneck")
    drum(g, (5.35, 2.62, 8.0), (-.77, .64, 0), .38, .35, M.Mat("dipstick", (232, 188, 40), density=24, edge=.15), sides=8, name="dipstick")


def panel(g):
    x = 4.0
    z0, z1, y0, y1 = 2.85, 7.75, 1.85, 6.45
    g.box((x, y0, z0), (x + .2, y1, z1), PANEL, name="panel")
    g.box((x + .2, y0 + .2, 3.3), (CX - 1.6, y1 - .1, 3.9), M.DARKMETAL.but(density=D), name="panelbracket")
    g.box((x + .2, y0 + .2, 6.7), (CX - 1.6, y1 - .1, 7.3), M.DARKMETAL.but(density=D), name="panelbracket")
    # top row: hour / volt meter, idle control, engine switch, low oil light
    g.box((x - .08, 5.45, 3.2), (x + .02, 6.2, 4.75), M.Mat("meterbezel", (24, 24, 27), density=30, edge=.1), name="meter")
    g.box((x - .1, 5.62, 3.35), (x - .06, 6.03, 4.6), M.Mat("lcd", (120, 150, 110), density=40, edge=0, grain=.01,
                                                           pattern=lambda q: np.where((((q.st[:, 0] / q.size[0]) * 4) % 1 < .7) & (np.abs(q.st[:, 1] / q.size[1] - .5) < .3), .45, 1.0)), name="lcd")
    rocker(g, x, 5.82, 5.3, w=.45, h=.62)
    rocker(g, x, 5.82, 6.15, w=.45, h=.62, mat=M.Mat("enginesw", (196, 40, 34), density=30, edge=.15))
    led(g, x, 5.82, 6.95, (220, 150, 40), r=.13, name="oillamp")
    # receptacles: two GFCI duplexes, the 30 A twist-lock
    duplex(g, x, 4.05, 3.75, w=.95, h=1.85, gfci=True)
    duplex(g, x, 4.05, 4.95, w=.95, h=1.85, gfci=True)
    twistlock(g, x, 4.25, 6.75, r=.6)
    # breakers, ground lug
    for z in (3.6, 4.4, 5.2, 6.0):
        g.box((x - .08, 2.15, z - .28), (x + .02, 2.75, z + .28), M.PLASTIC_BLACK.but(density=30), name="breakerbase")
        drum(g, (x - .17, 2.45, z), "x", .16, .18, M.Mat("breaker", (30, 30, 33), density=30, edge=.15), sides=8, name="breaker")
    drum(g, (x - .12, 2.45, 7.05), "x", .22, .24, BRASS, sides=8, name="groundlug")
    decal(g, (x - .015, 2.95, 4.35), (-1, 0, 0), small("120V"), .06, color=(222, 222, 216), lift=.0)
    decal(g, (x - .015, 3.25, 6.75), (-1, 0, 0), small("240V"), .06, color=(222, 222, 216), lift=.0)


def build():
    v = Vehicle("generatorlarge")
    g = v.group("Body", (8, 0, 8))
    frame(g)
    wheels(g)
    handle(g)
    tank(g)
    alternator(g)
    engine(g)
    muffler(g)
    intake(g)
    panel(g)
    anchors = dict(exhaust=(12.56, 4.35, 8.25), exhaustDir=(1, 0, 0), panel=(3.9, 4.15, 5.3), fuelCap=(8, TY1 + .65, 11.3))
    return [(v, dict(density=D, dirt=.3, dirt_height=3.0, ground=True, kind="block", anchors=anchors))]
