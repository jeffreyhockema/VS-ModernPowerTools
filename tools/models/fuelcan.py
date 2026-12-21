"""The 5 litre fuel can: blow-moulded red HDPE, 32 px = 1 m (about a tenth chunkier than real, 34 x 28 x 17 cm).

Front -x. The body is two half shells from the centre plane (the blow mould's parting line runs round it); on top a front tower
with the filler neck, the carry handle over a hand opening and a rear tower with the vent. The flexible pouring nozzle sits on
the neck, bent back and clipped to the top of the front tower (stowed). Fill marks are moulded into both sides, the warning label
is on the left. Single colour: base sheet only. Also picture(): multicoloured pixel-art labels without the paint sheet."""
import numpy as np

from models.sawcommon import PLASTIC, W, decal, dome, facing, loft, small, word
from vkit import mats as M
from vkit.shape import Part, Vehicle, v3

HDPE = M.Mat("hdpe", (182, 30, 24), grain=.025, mottle=.05, edge=.12, reflect="weak", density=10, dirt=.8)
EMBOSS = (206, 58, 48)                                # moulded lettering: catches the light a little
BLACK = PLASTIC.but(name="nozzle", color=(30, 31, 34), density=12)

GHS = {".": None, "k": (24, 24, 26), "y": (236, 186, 36), "r": (200, 30, 26), "w": (236, 236, 230), "g": (70, 70, 72), "o": (226, 112, 28)}


def picture(g, c, out, rows, px, colors=GHS, up=(0, 1, 0), lift=.04, name="label"):
    """A printed label: rows of characters, each a colour of `colors` ('.' cut out), one texel per character. Base sheet only."""
    keys = sorted({ch for r in rows for ch in r})
    lut = np.array([colors[k] or (0, 0, 0) for k in keys], float)
    idx = np.array([[keys.index(ch) for ch in r] for r in rows])
    hole = np.array([[colors[ch] is None for ch in r] for r in rows])
    h, w = idx.shape
    R = facing(out, up)

    def at(ctx):
        i = np.clip((ctx.st[:, 1] / px).astype(int), 0, h - 1)
        j = np.clip((ctx.st[:, 0] / px).astype(int), 0, w - 1)
        return i, j
    m = M.WHITE.but(name=name, density=1 / px, edge=0.0, wear=0.0, grain=.02, mottle=.02, dirt=.5,
                    pattern=lambda q: lut[idx[at(q)]], alpha=lambda q: ~hole[at(q)])
    p = Part(g._name(name), v3(c) + R[:, 2] * (lift - .02), (w * px / 2, h * px / 2, .02), R, m, skip=("north", "east", "west", "up", "down"))
    p.occ = [((0, 0, -.01), (.001, .001, .001))]
    return g._add([p], False)


FLAME = ["......r......",
         ".....rrr.....",
         "....rrwrr....",
         "...rrwkwrr...",
         "..rrwwkkwrr..",
         ".rrwkwkkkwrr.",
         "rrwwkkkkkwwrr",
         ".rrwkkwkkwrr.",
         "..rrwkkkwrr..",
         "...rrkkkrr...",
         "....rrwrr....",
         ".....rrr.....",
         "......r......"]


def warning(text="PETROL", bg="y"):
    """Rows of a warning label: the GHS flammable diamond, the word and two lines of small print."""
    m = M.text_mask(text)
    w = 2 + 13 + 2 + m.shape[1] + 2 + 1
    g = [[bg] * w for _ in range(15)]
    for r in range(15):
        g[r][0] = g[r][-1] = "k"
    g[0] = g[-1] = ["k"] * w
    for r, row in enumerate(FLAME):
        for c, ch in enumerate(row):
            if ch != ".":
                g[1 + r][2 + c] = ch
    x = 2 + 13 + 2
    for r in range(5):
        for c in range(m.shape[1]):
            if m[r, c]:
                g[3 + r][x + c] = "k"
    for r, n in ((10, m.shape[1]), (12, m.shape[1] - 6)):
        for c in range(n):
            g[r][x + c] = "k"
    return ["".join(r) for r in g]


WARN = warning()

X0, X1, YT = 2.6, 13.4, 6.6                          # body: front, rear, top
WB = 2.6                                             # half width


def body(g):
    o = [(X0 + .5, 0), (X1 - .5, 0), (X1, .5), (X1, YT - .5), (X1 - .5, YT), (X0 + .9, YT), (X0, YT - .9), (X0, .5)]
    for s in (-1, 1):
        ins = dome(g, o, 0, s * (WB - .42), .1, HDPE, face=False, name="half")
        dome(g, [tuple(p) for p in ins], s * (WB - .42), s * WB, .38, HDPE, name="side")
    # foot ring
    g.box(W(X0 + .7, -.06, -WB + .55), W(X1 - .7, .04, WB - .55), HDPE.but(name="foot", color=(150, 24, 20)), name="foot")


def top(g):
    """Front tower (filler neck), rear tower (vent) and the handle between them over the hand opening."""
    WT = WB - .38                                    # the towers carry on from the body's top bevel
    front = [(3.1, 6.2), (6.2, 6.2), (6.95, 7.6), (6.95, 8.45), (6.55, 8.85), (4.0, 8.85), (3.0, 7.85)]
    rear = [(9.8, 6.2), (12.9, 6.2), (12.9, 8.35), (12.4, 8.85), (9.85, 8.85), (9.45, 8.45), (9.45, 7.6)]
    for o in (front, rear):
        for s in (-1, 1):
            ins = dome(g, o, 0, s * (WT - .36), .04, HDPE, face=False, name="tower")
            dome(g, [tuple(p) for p in ins], s * (WT - .36), s * WT, .32, HDPE, name="towerside")

    def sec(x, ya, yb, rz):
        c = min(.36, (yb - ya) * .3, rz * .45)
        return [W(x, ya, -rz + c), W(x, ya + c, -rz), W(x, yb - c, -rz), W(x, yb, -rz + c), W(x, yb, rz - c), W(x, yb - c, rz), W(x, ya + c, rz), W(x, ya, rz - c)]
    H0, H1 = 7.65, 8.85                              # handle: underside, top
    loft(g, [sec(6.5, H0, H1, .84), sec(9.9, H0, H1, .84)], HDPE, W(8.2, 8.2), closed=True, front=False, rear=False, name="handle")
    for k in range(4):                               # finger ridges under the handle
        g.box(W(7.35 + k * .5, H0 - .07, -.5), W(7.53 + k * .5, H0 + .05, .5), HDPE, name="fingerridge")


def neck(g):
    a = np.array([-.6, .8, 0])                        # neck axis: square to the tower's front bevel
    b = W(3.5, 8.35)
    g.cyl(b + a * .3, a, .72, .7, HDPE, sides=12, name="neck")
    o = b + a * .95
    kn = BLACK.but(name="collar", pattern=lambda q: np.where((np.arctan2(q.P[:, 2] - 8, (q.P[:, :2] - o[:2]) @ np.array([.8, .6])) * 28 / 6.283) % 1 < .45, .72, 1.12))
    g.cyl(o, a, .9, .5, kn, cap=BLACK, sides=16, name="collar")
    g.cyl(b + a * 1.3, a, .58, .36, BLACK, sides=12, name="nozzlebase")
    # the flexible nozzle: corrugated, bent back over the tower, its capped tip pushed into a clip
    p0 = b + a * 1.42
    corr = BLACK.but(name="corrugated", pattern=lambda q: np.where(((q.P[:, 0] * .8 + q.P[:, 1] * .6) * 3.2) % 1 < .4, .8, 1.06))
    c = [p0, p0 + a * .9, W(3.4, 10.55), W(5.0, 9.85)]          # a cubic curve through the bend
    pts = [sum(k * q for k, q in zip(((1 - t) ** 3, 3 * t * (1 - t) ** 2, 3 * t * t * (1 - t), t ** 3), c)) for t in np.linspace(0, 1, 8)]
    g.path(pts, .56, corr, round_=True, name="hose")
    g.tube(W(5.0, 9.8), W(5.75, 9.45), .4, PLASTIC.but(name="tipcap", color=(214, 170, 40)), sides=8, name="tipcap")
    for s in (-1, 1):
        g.box(W(5.35, 8.8, s * .46 - .1), W(6.05, 9.62, s * .46 + .1), HDPE, name="clip")
    g.box(W(5.35, 8.8, -.56), W(6.05, 9.05, .56), HDPE, name="clip")


def vent(g):
    g.cyl(W(12.15, 8.95), "y", .45, .28, BLACK, sides=12, name="vent")
    g.box(W(11.8, 9.08, -.08), W(12.5, 9.2, .08), BLACK, name="ventbar")


def marks(g):
    """Moulded fill marks at the rear of both sides, the moulded FALX and 5L, the warning label on the left."""
    ink = EMBOSS
    for s in (-1, 1):
        z = s * WB
        xs = X1 - 1.3 if s > 0 else X1 - 1.3
        for k, n in enumerate(("1", "2", "3", "4", "5")):
            y = .9 + k * 1.05
            g.box(W(xs - .35, y - .04, z - .02), W(xs + .15, y + .04, z + .03), HDPE.but(name="tick", color=ink, edge=0), name="tick")
            decal(g, W(xs + .45 * (1 if s > 0 else -1), y, z), (0, 0, s), small(n + "L" if n in "15" else n), .085, color=ink, name="fillmark")
        g.box(W(xs - .08, .85, z - .02), W(xs - .01, 5.15, z + .03), HDPE.but(name="tick", color=ink, edge=0), name="scale")
        decal(g, W(X0 + 2.0 if s > 0 else X0 + 2.0, 5.25, z), (0, 0, s), word("FALX"), .07, color=ink, name="logo")
    picture(g, W(7.1, 2.9, WB), (0, 0, 1), WARN, .12, name="warning")
    picture(g, W(7.1, 2.9, -WB), (0, 0, -1), WARN, .12, name="warning")


def build():
    v = Vehicle("fuelcan")
    g = v.group("Body", W(8, 4))
    body(g)
    top(g)
    neck(g)
    vent(g)
    marks(g)
    opts = dict(density=10, dirt=.2, ground=False,
                anchors=dict(gripR=W(8.25, 8.25), gripRdir=(-1, 0, 0), base=W(8, -.06), spout=W(5.75, 9.45), spoutDir=(.9, -.43, 0)))
    return [(v, opts)]
