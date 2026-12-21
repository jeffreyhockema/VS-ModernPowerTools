"""FALX 2200 inverter generator, a block: 16 px = 1 m, a little chunkier than the real 51 x 29 x 45 cm.

Long side along z, the control panel and the recoil grip on the front (-X), the carry handle and the fuel cap on top, intake
louvres on the +z end, the exhaust with its spark arrester screen on the -z end, the service cover with the badge at the back."""
import numpy as np

from models.blockcommon import BRASS, PANEL, RUBBERCAP, drum, duplex, knob, led, louvres, mesh, rocker
from models.sawcommon import P2, cap, decal, loft, small, word
from vkit import mats as M
from vkit.shape import Vehicle, v3
from vkit.skin import skin

D = 12
RED = M.PAINT.but(name="shell", density=D, wear=.0, edge=.12, grain=.012, mottle=.025)
GREY = M.Mat("shellgrey", (118, 120, 124), grain=.03, mottle=.04, edge=.14, density=D, dirt=1.2)
DARK = M.Mat("shelldark", (40, 41, 46), grain=.03, mottle=.03, edge=.14, density=D, dirt=.6)
SEAM = M.Mat("seam", (22, 22, 25), edge=0, density=D)

Z0, Z1 = 3.4, 12.6                 # ends of the red shell
YB, YT = 1.0, 6.6                  # its bottom (inside the grey base) and its flat top
SEC = [(-2.55, YB), (2.55, YB), (2.62, 4.3), (2.48, 5.6), (2.0, 6.3), (1.2, YT), (-1.2, YT), (-2.0, 6.3), (-2.48, 5.6), (-2.62, 4.3)]
XF = 8 - 2.62                      # the upright front face


def section(z, kx=1.0, ky=1.0, sec=SEC, yb=YB):
    return [v3((8 + dx * kx, yb + (y - yb) * ky, z)) for dx, y in sec]


def front_x(y):
    """x of the front face at height y (upright up to 4.3, then sloping in)."""
    return 8 - np.interp(y, [YB, 4.3, 5.6, 6.3, YT], [2.55, 2.62, 2.48, 2.0, 1.2])


def body(g):
    rows = [section(Z0, .70, .88), section(Z0 + .5, .955, .985), section(Z1 - .5, .955, .985), section(Z1, .70, .88)]
    loft(g, rows, RED, (8, 3.6, 8), closed=True, name="shell", rear=True, front=True, th=.22, ew=.22)
    # grey base: proud of the shell, rounded ends in plan
    B = [(-2.5, .35), (2.5, .35), (2.76, .7), (2.76, 1.62), (-2.76, 1.62), (-2.76, .7)]
    rows = [section(z, k, 1.0, B, .35) for z, k in ((Z0 - .22, .74), (Z0 + .3, .97), (Z1 - .3, .97), (Z1 + .22, .74))]
    loft(g, rows, GREY, (8, 1.0, 8), closed=True, name="base", th=.22, ew=.22)
    for x in (6.2, 9.8):
        for z in (4.4, 11.6):
            g.box((x - .45, 0, z - .45), (x + .45, .45, z + .45), M.RUBBER.but(density=D), name="foot")
    # parting line between the base and the shell, all round
    g.box((XF - .02, 1.62, Z0 + .3), (XF + .1, 1.72, Z1 - .3), SEAM, name="seam")
    g.box((16 - XF - .1, 1.62, Z0 + .3), (16 - XF + .02, 1.72, Z1 - .3), SEAM, name="seam")


def handle(g):
    """Carry handle moulded onto the top: two sloping posts, the bar with a soft grip, the slot under it."""
    x0, x1 = 7.2, 8.8
    for za, zb, s in ((5.55, 6.75, 1), (10.25, 11.45, -1)):
        # trapezoid post in the z-y plane, extruded along x: sloping outside, upright inside
        if s > 0:
            P = [(za, YT - .05), (zb, YT - .05), (zb, 8.15), (za + .7, 8.15)]
        else:
            P = [(za, YT - .05), (zb, YT - .05), (zb - .7, 8.15), (za, 8.15)]
        V = [v3((x0, y, z)) for z, y in P] + [v3((x1, y, z)) for z, y in P]
        F = [(0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
        c = v3((8, 7.2, (za + zb) / 2))
        skin(g, V, F, RED, out=lambda q, c=c: q - c, th=.2, ew=.2, name="post")
    g.box((x0 + .01, 7.45, 6.7), (x1 - .01, 8.14, 10.3), RED, name="bar")
    g.box((x0 - .06, 7.42, 7.0), (x1 + .06, 7.78, 10.0), DARK, name="gripstrip")
    # the slot under the bar shows the dark recess
    g.box((x0 + .1, YT - .1, 6.7), (x1 - .1, YT + .02, 10.3), DARK, name="slot")


def panel(g):
    x = XF - .14
    g.box((x, 1.85, 4.3), (XF + .05, 4.15, 9.95), PANEL, name="panel")
    # fuel / choke / run dial and the three indicator lights
    drum(g, (x - .03, 2.78, 5.2), "x", .56, .06, M.Mat("dialplate", (186, 188, 190), density=30, edge=.05), name="dialplate")
    knob(g, x - .06, 2.78, 5.2, .42, angle=-35)
    for k, col in enumerate(((60, 210, 80), (220, 50, 40), (240, 190, 40))):
        led(g, x, 3.65, 4.75 + .45 * k, col, r=.11, name="lamp")
    # receptacle, eco switch, ground terminal, parallel sockets, DC outlet
    duplex(g, x, 2.92, 7.0, w=.95, h=1.75)
    rocker(g, x, 3.45, 8.45, w=.45, h=.62, mat=M.Mat("eco", (70, 170, 70), density=30, edge=.15))
    drum(g, (x - .1, 2.4, 8.45), "x", .3, .2, RUBBERCAP, sides=8, name="dccap")
    drum(g, (x - .12, 2.4, 9.4), "x", .2, .24, BRASS, sides=8, name="ground")
    for z in (9.2, 9.65):
        drum(g, (x - .07, 3.45, z), "x", .15, .14, M.Mat("parallel", (200, 40, 34), density=30), sides=8, name="parallel")
    # lettering
    decal(g, (x - .015, 3.99, 7.0), (-1, 0, 0), small("120V"), .055, color=(222, 222, 216), lift=.0)
    decal(g, (x - .015, 2.07, 5.2), (-1, 0, 0), small("FUEL"), .055, color=(222, 222, 216), lift=.0)


def recoil(g):
    """The starter grip in a recess on the upper front, right end (seen from the front)."""
    y, z = 4.95, 11.0
    xf = front_x(y)
    g.box((xf - .05, y - .5, z - 1.0), (xf + .3, y + .5, z + 1.0), DARK, name="cup")
    g.beam((xf - .32, y, z - .72), (xf - .32, y, z + .72), .42, .38, M.PLASTIC_BLACK.but(name="grip", density=24, edge=.2), name="grip")
    g.tube((xf - .32, y, z), (xf - .02, y, z), .1, M.Mat("cord", (210, 200, 170), density=30), sides=4, name="cord")


def top(g):
    cap(g, (8, YT - .05, 4.75), (0, 1, 0), .55, .38, mat=M.PLASTIC_BLACK.but(density=24, edge=.2))
    g.cyl((8, YT, 4.75), "y", .72, .1, DARK, sides=12, name="capring")


def ends_and_back(g):
    # intake louvres on the +z end
    lv = DARK.but(name="intake", pattern=louvres(None, 1, .34), density=18)
    g.box((6.55, 2.1, Z1 - .04), (9.45, 5.0, Z1 + .06), lv, name="intake")
    # exhaust on the -z end: steel bezel, spark arrester screen, louvres above
    ex = M.STEEL.but(name="bezel", color=(150, 152, 156), density=20, wear=0)
    g.box((8.35, 1.95, Z0 - .12), (9.75, 3.3, Z0 + .05), ex, name="exbezel")
    g.box((8.5, 2.1, Z0 - .17), (9.6, 3.15, Z0 - .1), M.EXHAUST.but(name="screen", pattern=mesh(.13), density=32), name="screen")
    for yy in (2.0, 3.25):
        g.box((8.42, yy - .04, Z0 - .2), (8.58, yy + .04, Z0 - .12), M.STEEL.but(density=30), name="exscrew")
    lv2 = DARK.but(name="outlet", pattern=louvres(None, 1, .34), density=18)
    g.box((6.5, 3.7, Z0 - .06), (9.5, 5.05, Z0 + .04), lv2, name="outletlouvre")
    # back: service cover outline, coin screw, badge, a louvre strip
    xb = 16 - XF
    for y0, y1, z0, z1 in ((4.15, 4.23, 4.5, 11.5), (1.9, 1.98, 4.5, 11.5)):
        g.box((xb - .02, y0, z0), (xb + .06, y1, z1), SEAM, name="coverseam")
    for z in (4.5, 11.42):
        g.box((xb - .02, 1.9, z), (xb + .06, 4.23, z + .08), SEAM, name="coverseam")
    drum(g, (xb + .05, 3.75, 10.95), "x", .2, .1, M.STEEL.but(density=30), sides=8, name="coinscrew")
    g.box((xb, 2.2, 4.85), (xb + .08, 3.85, 6.35), DARK.but(name="backlouvre", pattern=louvres(None, 1, .3), density=18), name="backlouvre")


def badges(g):
    # the brand on the sloping upper front and on the back
    n = v3((-1.3, .15, 0))
    n /= np.linalg.norm(n)
    decal(g, (front_x(4.95) - .01, 4.95, 7.15), n, word("FALX"), .072, slot=P2)
    decal(g, (16 - XF + .02, 3.15, 8.6), (1, 0, 0), word("FALX"), .08, slot=P2)
    decal(g, (16 - XF + .02, 2.45, 8.6), (1, 0, 0), small("2200"), .07, color=(226, 226, 220))


def build():
    v = Vehicle("generatorsmall")
    g = v.group("Body", (8, 0, 8))
    body(g)
    handle(g)
    panel(g)
    recoil(g)
    top(g)
    ends_and_back(g)
    badges(g)
    anchors = dict(exhaust=(9.05, 2.62, Z0 - .2), exhaustDir=(0, 0, -1), panel=(XF - .2, 3.0, 7.1), fuelCap=(8, YT + .6, 4.75))
    return [(v, dict(density=D, dirt=.25, dirt_height=3.0, ground=True, kind="block", anchors=anchors))]
