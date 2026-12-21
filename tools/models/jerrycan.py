"""The 20 litre steel jerrycan, 32 px = 1 m (47 x 35 x 17 cm, handles a little chunkier).

Front -x. Two pressed halves welded round the centre plane (the seam bead runs all round), the pressed X on both faces, three
handles across the top (one to carry it, two to hand it on), the spout on the bevelled front corner closed by the hinged lid
and its cam lever lying back along the top. Red paint worn through on the edges; single colour, base sheet only."""
import numpy as np

from models.fuelcan import picture
from models.sawcommon import W, decal, dome, small
from vkit import mats as M
from vkit.shape import Vehicle
from vkit.skin import poly

X0, X1, YT, WB = 2.4, 13.6, 14.0, 2.7
RED = M.Mat("canpaint", (168, 30, 24), grain=.03, mottle=.07, edge=.14, wear=.3, wear_color=(118, 112, 104), reflect="mild", density=8, dirt=1.0)
CHIPPED = RED.but(name="canedge", wear=.36, edge=.2)
FIELD = RED.but(name="fieldedge", wear=.12, edge=.18)
STENCIL = (222, 216, 198)
OUTLINE = [(X0 + .6, 0), (X1 - .6, 0), (X1, .6), (X1, YT - .6), (X1 - .6, YT), (X0 + 1.5, YT), (X0, YT - 1.5), (X0, .6)]
HANDLES = (6.3, 8.9, 11.5)


def halves(g):
    for s in (-1, 1):
        ins = dome(g, OUTLINE, 0, s * (WB - .5), .06, RED, face=False, ridge=CHIPPED, name="half")
        dome(g, [tuple(p) for p in ins], s * (WB - .5), s * WB, .42, RED, ridge=CHIPPED, name="face")
        stamp_x(g, s)
    # the weld bead all round the centre plane
    bead = CHIPPED.but(name="bead", density=10)
    g.path([W(x, y) for x, y in OUTLINE + [OUTLINE[0]]], .34, bead, h=.5, name="bead")


def stamp_x(g, s):
    """Four raised fields between the arms of the X and inside the border groove; returns nothing."""
    x0, x1, y0, y1 = X0 + 1.25, X1 - 1.25, 1.2, YT - 2.1
    c = np.array([(x0 + x1) / 2, (y0 + y1) / 2])
    gap = .32
    corners = [np.array(p, float) for p in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
    z = s * (WB + .2)
    for k in range(4):
        a, b = corners[k], corners[(k + 1) % 4]
        tri = [a, b, c]
        m = sum(tri) / 3                               # shrink towards the centre of the field: grooves all round
        pts = []
        for p in tri:
            d = p - m
            pts.append(m + d * (1 - gap / max(np.linalg.norm(d) * .5, 1e-3)))
        poly(g, [W(p[0], p[1], z) for p in pts], RED, out=(0, 0, s), th=.3, ew=.22, rimmat=FIELD, name="xfield")
    return c


def handles(g):
    h = RED.but(name="handle", wear=.2, density=10)
    for x in HANDLES:                                # an arch across the top, welded to both halves
        pts = [W(x, YT - .35, -2.15), W(x, 14.55, -2.0), W(x, 14.98, -1.5), W(x, 15.08, 0), W(x, 14.98, 1.5), W(x, 14.55, 2.0), W(x, YT - .35, 2.15)]
        g.path(pts, .9, h, round_=True, name="handle")
    # the dished top between the handles, and the air pipe stub under the middle one
    g.box(W(5.4, YT - .02, -1.4), W(12.4, YT + .06, 1.4), RED.but(name="dish", color=(150, 26, 21), wear=0), name="dish")


def spout(g):
    a = np.array([-.707, .707, 0])
    b = W(X0 + .75, YT - .75)
    steel = M.STEEL.but(name="spoutsteel", color=(140, 140, 136), density=12, wear=0)
    g.cyl(b + a * .35, a, 1.0, .7, RED, sides=12, name="neck")
    g.cyl(b + a * .78, a, 1.12, .22, steel, sides=12, name="mouth")
    lid = b + a * 1.15
    g.cyl(lid, a, 1.22, .55, CHIPPED.but(name="lid"), sides=16, name="lid")
    g.cyl(lid + a * .32, a, .8, .14, RED, sides=12, name="liddome")
    # hinge on the handle side and the cam lever folded back along the top to its catch
    t = np.array([.707, .707, 0])
    hinge = lid + t * 1.15
    g.cyl(hinge, "z", .3, 1.5, steel, sides=8, name="hinge")
    g.beam(lid + a * .45 + t * .2, W(5.3, YT + .62), .62, .26, CHIPPED.but(name="lever"), name="lever")
    g.beam(W(4.6, YT + .5), W(5.7, YT + .6), .78, .2, CHIPPED.but(name="lever"), name="levertip")
    g.box(W(5.5, YT, -.32), W(6.0, YT + .55, .32), steel, name="catch")
    g.cyl(W(5.75, YT + .62), "z", .14, 1.1, steel, sides=8, name="catchpin")


def marks(g):
    for s in (-1, 1):
        decal(g, W(8.0, 10.55, s * (WB + .2)), (0, 0, s), small("PETROL"), .19, color=STENCIL, lift=.05, name="stencil")
    # the volume stencilled on the back, the pump sign on the front
    decal(g, W(X1, 9.0, -1.2), (1, 0, 0), small("20L"), .16, color=STENCIL, lift=.04, name="volume")
    picture(g, W(X0, 8.6, -1.2), (-1, 0, 0), PUMP, .16, colors=PUMPC, name="pump")


PUMPC = {".": None, "w": STENCIL, "k": (30, 30, 32)}
PUMP = ["..wwwwww....",
        "..wkkkkw....",
        "..wkkkkw.w..",
        "..wwwwww..w.",
        "..wwwwwww.w.",
        "..wwwwww.ww.",
        "..wwwwww.w..",
        "..wwwwww.w..",
        "..wwwwwwww..",
        ".wwwwwwww...",
        "............"]


def build():
    v = Vehicle("jerrycan")
    g = v.group("Body", W(8, 7))
    halves(g)
    handles(g)
    spout(g)
    marks(g)
    opts = dict(density=8, dirt=.3, ground=False,
                anchors=dict(gripR=W(HANDLES[1], 15.05), gripRdir=(0, 0, 1), base=W(8, -.25), spout=W(X0 - .2, YT + .2), spoutDir=(-.707, .707, 0),
                             handles=[W(x, 15.05) for x in HANDLES]))
    return [(v, opts)]
