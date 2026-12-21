"""FALX 18 V fast charger, a block: drawn at the tools' 32 px = 1 m (a fifth chunkier than real, 22 x 14 x 9 cm) so that the
packs of batterysmall.py sit on it exactly as they are drawn, then halved to the blocks' 16 px = 1 m.

Front -X: the sloping fascia with the badge and the status lights; the rail deck behind it takes a pack upside down (rail
down), its lights towards the front; the mains cord leaves at the back (+X) and lies on the floor ending in its plug.
Variant families: "Pack" PackNone / PackSmall / PackLarge, "Status" StatusOff / StatusCharging / StatusFull (the lights)."""
import numpy as np

from models.batterysmall import CASE, RAIL, SLOT, TOP, pack
from models.blockcommon import scaled
from models.powercommon import octo, shell, vents
from models.sawcommon import SOFT, W, decal, small, word
from vkit import mats as M
from vkit.shape import Vehicle, rot

S = .5                                   # tool scale -> block scale
HOUSING = CASE.but(name="housing", density=9)
DECK = TOP.but(name="deck", density=10)
X0, X1 = 3.8, 12.2                       # housing, front and back (tool px)
RZ = 2.7                                 # half width
YD = 2.85                                # top of the housing under the rail deck
YG = 3.45                                # top of the guides: the pack's case rests here, its rail hangs in the channel
PACKS = {"PackSmall": (4.4, 2.5, 3.0, "2.0AH", 1.02), "PackLarge": (4.4, 3.4, 3.0, "5.0AH", 1.92)}   # as batterysmall / batterylarge
SLOPE, SLOPE_Y = 7.2, 2.73              # the fascia's slope (degrees) and its height at x = 5.15
XC = 9.15                                # centre of a seated pack


def housing(g):
    yb = .22
    secs = [(X0, yb + .95, .95, RZ - .35), (X0 + .45, yb + 1.2, 1.2, RZ), (6.0, yb + 1.31, 1.31, RZ), (X1 - .45, yb + 1.31, 1.31, RZ), (X1, yb + 1.1, 1.1, RZ - .35)]
    shell(g, secs, HOUSING, name="housing")
    for x in (X0 + 1.0, X1 - 1.0):
        for s in (-1, 1):
            g.box(W(x - .45, 0, s * 1.75 - .45), W(x + .45, yb + .12, s * 1.75 + .45), SOFT, name="foot")
    # rail deck: red plate, the two guides, the channel, the terminal block at the back
    g.box(W(6.25, YD - .08, -1.95), W(11.75, YD + .1, 1.95), DECK, name="deck")
    for s in (-1, 1):
        za, zb = sorted((s * 1.2, s * 1.85))
        g.box(W(6.35, YD + .1, za), W(11.65, YG, zb), RAIL, name="guide")
        za, zb = sorted((s * 1.08, s * 1.22))
        g.box(W(6.35, YG - .16, za), W(11.65, YG, zb), RAIL, name="guidelip")
    g.box(W(6.35, YD + .1, -1.2), W(11.65, YD + .14, 1.2), SLOT, name="channel")
    g.box(W(10.3, YD + .1, -.8), W(11.65, YD + .55, .8), RAIL, name="terminals")
    for w in (-.5, 0, .5):
        g.box(W(10.25, YD + .2, w - .05), W(10.9, YD + .5, w + .05), M.BRASS.but(density=16), name="blade")
    g.box(W(6.0, YD - .05, -.7), W(6.4, YD + .35, .7), RAIL, name="stop")
    # sloping fascia: light window and print
    g.box(W(4.55, SLOPE_Y - .07, -1.6), W(5.75, SLOPE_Y + .07, -.05), SLOT, rot_=(0, 0, SLOPE), name="lightwindow")
    # badge on the front end, the red band round the nose
    g.box(W(X0 - .02, .62, -1.75), W(X0 + .6, .82, 1.75), DECK.but(name="band"), name="band")
    decal(g, W(X0 - .02, 1.35, 0), (-1, 0, 0), word("FALX"), .075, color=(232, 232, 226), name="logo")
    # fan vents on both sides, the cord's strain relief at the back
    for s in (-1, 1):
        vents(g, W(7.0, 1.4, s * RZ), 9, (.5, 0, 0), (.2, .85, .12), (0, 0, s))
    g.tube(W(X1 - .2, .95), W(X1 + .7, .9), .42, SOFT, sides=8, name="relief")
    g.tube(W(X1 + .6, .9), W(X1 + 1.1, .85), .3, SOFT, sides=8, name="relief")


def cord(g):
    pts = [W(X1 + 1.0, .85), W(X1 + 1.7, .45, .25), W(X1 + 2.6, .3, 1.1), W(X1 + 3.2, .3, 2.3), W(X1 + 3.35, .3, 3.3)]
    g.path(pts, .32, M.RUBBER.but(name="cord", density=12), name="cord")
    # two-pin plug lying on the floor
    plug = M.PLASTIC_BLACK.but(name="plug", density=14)
    g.box(W(X1 + 2.9, 0, 3.3), W(X1 + 3.85, .78, 4.6), plug, name="plug")
    for dx in (3.15, 3.6):
        g.box(W(X1 + dx - .04, .2, 4.6), W(X1 + dx + .04, .55, 5.25), M.STEEL.but(density=20), name="pin")


def seated(g, name):
    L, H, Wd, cap, split = PACKS[name]

    def draw(t):
        pack(t, 8 - L / 2, 0, L, H, Wd, cap, split, led_off=True)
    # upside down (rail at the bottom), turned end for end so that its lights face the front
    scaled(g, draw, 1.0, (8, H, 8), (XC, YG - .5, 8), rot(0, 0, 180), density=12)


def lights(g, state):
    cols = {"StatusOff": [None, None], "StatusCharging": [(255, 60, 40), None], "StatusFull": [None, (90, 255, 90)]}[state]
    off = [(70, 22, 20), (24, 60, 28)]
    for k, w in enumerate((-1.15, -.45)):
        col = cols[k]
        m = M.Mat("status" + "rg"[k] + ("on" if col else "off"), col or off[k], grain=0, mottle=0, edge=0, dirt=0, ao=0 if col else .4, glow=230 if col else 0, density=24)
        g.box(W(4.9, SLOPE_Y + .02, w - .22), W(5.4, SLOPE_Y + .1, w + .22), m, rot_=(0, 0, SLOPE), pivot=W(5.15, SLOPE_Y, w), name="status")


def build():
    v = Vehicle("charger")
    piv = (8, 0, 8)
    g = v.group("Body", piv)
    scaled(g, lambda t: (housing(t), cord(t)), S, density=9)
    v.group("PackNone", piv)
    for name in PACKS:
        scaled(v.group(name, piv), lambda t, n=name: seated(t, n), S, density=12)
    for st in ("StatusOff", "StatusCharging", "StatusFull"):
        scaled(v.group(st, piv), lambda t, s=st: lights(t, s), S, density=24)

    def b(p):
        return tuple(np.array([8, 0, 8.0]) + (np.asarray(p, float) - (8, 0, 8)) * S)
    anchors = dict(pack=b(W(XC, YG)), lights=b(W(5.15, SLOPE_Y + .1, -.8)), cord=b(W(X1 + 3.35, .3, 4.6)))
    return [(v, dict(density=18, dirt=.12, dirt_height=1.5, ground=True, kind="block", anchors=anchors,
                     variants={"Pack": ["PackNone", "PackSmall", "PackLarge"], "Status": ["StatusOff", "StatusCharging", "StatusFull"]}))]
