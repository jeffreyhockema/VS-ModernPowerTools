"""FALX 21 inch walk-behind mower: pressed-steel deck, vertical-shaft four-stroke, rear bag. 32 px = 1 m, blade shaft at (8, 8)."""
import math

import numpy as np

from vkit import mats as M
from vkit.shape import Part, Vehicle, rot, v3
from vkit.skin import skin

XF, XR, RF, RR = 0.9, 16.2, 3.1, 3.7                  # axles and wheel radii (the axle height is the radius)
DECK_TOP = 7.3
H0, H1, H2 = (14.6, 6.5), (43.8, 30.1), (46.6, 32.0)  # handle in the side view: deck bracket, bend, grip bar
FOLD, BAILX, GX = 27.5, 40.6, 37.5                    # x of the fold joint, the bail pivots and the rope guide
W0, W1 = 7.0, 7.9                                     # half distance of the handle tubes: up to the fold, at the bend
GRIP = 4.9                                            # hands, left and right of the centre

HD = v3((H1[0] - H0[0], H1[1] - H0[1], 0)) / math.hypot(H1[0] - H0[0], H1[1] - H0[1])     # along the handle, towards the operator
HN = v3((-HD[1], HD[0], 0))


def tube_at(x, s=1, off=0.0, side=0.0):
    """Point on the axis of the left (s = 1) or right (-1) handle tube, `off` px above it and `side` px outside."""
    w = W0 + (W1 - W0) * max(0.0, (x - FOLD) / (H1[0] - FOLD))
    return v3((x, H0[1] + (x - H0[0]) * HD[1] / HD[0], 8 + s * (w + side))) + HN * off


# ---------------------------------------------------------------- materials
def over(mask, color):
    return np.where(np.asarray(mask)[:, None], np.array([color], float), np.full((1, 3), np.nan))


BIG = {"F": "1111111 1111111 1100000 1100000 1111110 1111110 1100000 1100000 1100000 1100000",
       "A": "0011100 0111110 1110111 1100011 1100011 1111111 1111111 1100011 1100011 1100011",
       "L": "1100000 1100000 1100000 1100000 1100000 1100000 1100000 1100000 1111111 1111111",
       "X": "1100011 1100011 0110110 0111110 0011100 0011100 0111110 0110110 1100011 1100011"}


def big(text="FALX"):
    """Bold slanted 7x10 capitals as a boolean array."""
    m = np.array([[q == "1" for q in "0".join(BIG[ch].split()[r] for ch in text)] for r in range(10)])
    out = np.zeros((10, m.shape[1] + 3), bool)
    for r in range(10):
        out[r, (9 - r) // 3:(9 - r) // 3 + m.shape[1]] = m[r]
    return out


def art(*rows):
    return np.array([[q == "1" for q in r] for r in rows])


WHITE = (236, 236, 230)


def decal(g, c, right, down, img, px, color=WHITE, mat=None, lift=.035, name="decal"):
    """Pixel art laid on a surface, centred at c, one texel per pixel. mat: a painted material instead of the fixed colour."""
    img = np.asarray(img, bool)
    h, w = img.shape
    r, d = v3(right) / np.linalg.norm(right), v3(down) / np.linalg.norm(down)
    n = np.cross(d, r)

    def alpha(q):
        return img[np.clip((q.st[:, 1] / px).astype(int), 0, h - 1), np.clip((q.st[:, 0] / px).astype(int), 0, w - 1)]
    kw = dict(density=1 / px, edge=0.0, wear=0.0, alpha=alpha, asym=True, ao=.3)
    m = mat.but(**kw) if mat else M.Mat("decal", color, grain=.02, mottle=.02, dirt=.5, **kw)
    # the up face: s runs along local x, t along local z
    g.parts.append(Part(g._name(name), v3(c) + n * (lift - .03), (w * px / 2, .03, h * px / 2), np.stack([r, n, d], 1), m, skip=("north", "south", "east", "west", "down")))
    g.parts[-1].occ = [((0, 0, 0), (.001, .001, .001))]                        # no shadow on what it is stuck to


def drum(g, c, axis, r, length, mat, **kw):
    """Cylinder whose end caps have no highlights at the box edges."""
    return g.cyl(c, axis, r, length, mat, cap=mat.but(edge=0.0, wear=0.0), **kw)


GRASS = np.array([(92, 124, 44), (116, 146, 58), (74, 104, 36), (150, 152, 78), (186, 172, 104)], float)


def clippings(c, amount, top):
    """Bits of grass stuck to a surface, fewer towards `top`."""
    return M.vnoise(c.P * [1.0, 0.55, 1.0], 0.42, 61) > 1.02 - amount * (1 - M.smooth(c.P[:, 1], 1.6, top))


def skirt_gfx(c):
    x, y = c.P[:, 0], c.P[:, 1]
    out = np.zeros(len(x), int)
    if abs(c.n[2]) > .9 and 5 < x.mean() < 11 and y.mean() < 5:
        out[np.abs(y - 2.90) < .13] = 2
        out[(y > 2.3) & (y < 2.64)] = 3
    return out


def skirt_pat(c):
    return 0.95 + 0.08 * M.smooth(c.P[:, 1], 2, 6), over(clippings(c, .20, 5.0), GRASS[0] * .85)


PAINT = M.PAINT.but(density=7, wear=0.0, edge=.13)
SKIN = PAINT.but(name="deckskin", edge=0.0, wear=0.0, ao=.8)
SKIRT = SKIN.but(name="skirt", graphics=skirt_gfx, pattern=skirt_pat, density=8, dirt=1.2)
UNDER = M.Mat("under", (70, 72, 70), grain=.07, mottle=.1, edge=0, density=3,
              pattern=lambda c: (1.0, over(M.fbm(c.P, 2.2, 14) > .54, (86, 96, 46))))
TUBE = M.Mat("tube", (164, 167, 173), grain=.025, edge=.12, reflect="medium", dirt=.5)
BLACK = M.PLASTIC_BLACK.but(name="black", dirt=.6)
SATIN = M.Mat("satin", (44, 45, 50), grain=.025, mottle=.03, edge=.16, dirt=.4, reflect="mild")
FOAM = M.Mat("foam", (33, 33, 36), grain=.16, mottle=.06, edge=.06, dirt=.2)
CAST = M.CASTALU.but(name="cast", dirt=.7)
ROD = M.Mat("rod", (120, 123, 130), grain=.03, edge=.14, reflect="medium", dirt=.5)
HUB = M.Mat("hubplastic", (204, 204, 198), grain=.02, mottle=.03, edge=.10, dirt=1.0)
ORANGE = M.Mat("orange", (232, 112, 28), grain=.03, edge=.14)
REDP = M.Mat("redplastic", (190, 40, 34), grain=.03, edge=.14)
YELLOWP = M.Mat("yellowplastic", (232, 188, 40), grain=.03, edge=.14)
PORCELAIN = M.Mat("porcelain", (236, 234, 226), grain=.01, edge=.1)
ROPE = M.Mat("rope", (222, 216, 200), grain=.04, density=8, dirt=.2, pattern=lambda c: np.where(((c.P[:, 0] * 2.2 + c.P[:, 1]) % 1) < .4, .55, 1.0))


# ---------------------------------------------------------------- outlines
def loop(half):
    """Closed outline (x, z) from a half outline (x, distance from the centre plane), front to rear."""
    return [(x, 8 + h) for x, h in half] + [(x, 8 - h) for x, h in reversed(half)]


def inset(outline, d):
    """Parallel offset of a closed outline, d > 0 = smaller."""
    P = np.array(outline, float)
    n = len(P)
    area = sum(P[i][0] * P[(i + 1) % n][1] - P[(i + 1) % n][0] * P[i][1] for i in range(n))
    s = 1 if area > 0 else -1
    out = []
    for i in range(n):
        a, b, c = P[i - 1], P[i], P[(i + 1) % n]
        e0, e1 = (b - a) / np.linalg.norm(b - a), (c - b) / np.linalg.norm(c - b)
        n0, n1 = s * np.array([-e0[1], e0[0]]), s * np.array([-e1[1], e1[0]])
        out.append(b + (n0 + n1) * d / (1 + n0 @ n1))
    return out


def shell(g, half, levels, mat, cap=None, cx=8.0, back=UNDER, **kw):
    """Pressed shell: the outline `half` at levels [(y, inset)] and a flat cap."""
    L = [inset(loop(half), d) for _, d in levels]
    n = len(L[0])
    V = [(x, y, z) for (y, _), l in zip(levels, L) for x, z in l]
    F = [(k * n + i, k * n + (i + 1) % n, k * n + n + (i + 1) % n, k * n + n + i) for k in range(len(levels) - 1) for i in range(n)]
    skin(g, V, F, mat, out=lambda c: (c[0] - cx, 2.0, c[2] - 8), back=back, rim=False, flat=False, **kw)
    if cap is not None:
        y = levels[-1][0]
        bands(g, inset(L[-1], .10), y - .115, cap, w=.3, h=.26, name="capedge", ext=.0)
        H = L[-1][:n // 2]
        for i, (a, b) in enumerate(zip(H[:-1], H[1:])):
            if b[0] - a[0] > .05:
                lo, hi = sorted((a[1] - 8, b[1] - 8))
                for j in range(3 if hi - lo > .3 else 1):                      # slanted corners in three steps
                    m = 3 if hi - lo > .3 else 1
                    xa, xb = a[0] + (b[0] - a[0]) * j / m, a[0] + (b[0] - a[0]) * (j + 1) / m
                    w = min(np.interp(q, (a[0], b[0]), (a[1] - 8, b[1] - 8)) for q in (xa, xb))
                    g.box((xa - .02, y - .22 - .006 * ((i + j) % 2), 8 - w), (xb + .02, y - .006 * ((i + j) % 2), 8 + w), cap, name="cap", face_mats={"down": back} if back else None)
    return L


def bands(g, L, y, mat, w=.3, h=.26, name="crease", pick=None, ext=.06):
    """Beams along an outline."""
    n = len(L)
    for i in pick or range(n):
        a, b = L[i % n], L[(i + 1) % n]
        e = .006 * (i % 3)
        g.beam((a[0], y - e, a[1]), (b[0], y - e, b[1]), w, h, mat, name=name, ext=ext)


# ---------------------------------------------------------------- deck
DECK = [(-2.4, 3.5), (-1.5, 5.7), (0.4, 6.7), (4.0, 6.7), (5.0, 8.2), (11.3, 8.2), (12.3, 7.0), (17.4, 7.0)]


def deck(g):
    shell(g, DECK, [(2.0, 0), (5.2, .22), (6.0, .95), (6.3, 1.9), (DECK_TOP, 2.5)], SKIRT, cap=SKIN)
    bands(g, inset(loop(DECK), -.12), 2.1, PAINT.but(name="lip", dirt=1.6), w=.5, h=.5, name="lip", ext=.14)      # rolled lip
    # front bumper: black moulding with a badge
    n = 2 * len(DECK)
    bands(g, inset(loop(DECK), -.34), 3.75, BLACK, w=.75, h=1.2, name="bumper", pick=[n - 2, n - 1, n], ext=.16)
    bands(g, inset(loop(DECK), -.42), 4.28, SATIN, w=.85, h=.22, name="bumperlip", pick=[n - 2, n - 1, n], ext=.16)
    decal(g, (-3.12, 3.62, 8), (0, 0, 1), (0, -1, 0), big(), .085)
    for s in (-1, 1):
        decal(g, (8.1, 4.12, 8 + s * 8.125), (s, 0, 0), (0, -1, s * .068), big(), .172, mat=M.PAINT2)
    for x in (6.2, 8.2, 10.2):                                                # pressed ribs on the shoulders
        g.box((x - .28, 5.75, 14.5), (x + .28, 6.4, 15.35), PAINT, name="rib", sym=True, rot_=(20, 0, 0))
    # chute tunnel rising to the rear
    V = [(11.2, 7.2, 8 - 4.6), (11.2, 7.2, 8 + 4.6), (17.5, 10.3, 8 + 4.6), (17.5, 10.3, 8 - 4.6),
         (11.2, 6.9, 8 - 5.1), (11.2, 6.9, 8 + 5.1), (17.5, 6.0, 8 + 5.5), (17.5, 6.0, 8 - 5.5)]
    skin(g, V, [(0, 1, 2, 3), (1, 2, 6, 5), (0, 3, 7, 4)], SKIN, out=lambda c: (0, 1, (c[2] - 8) * 3), back=UNDER, rim=False)
    g.box((17.25, 5.4, 2.3), (17.75, 10.35, 2.95), PAINT, name="mouth", sym=True)
    g.box((17.2, 10.0, 2.28), (17.8, 10.6, 13.72), PAINT, name="mouthtop")
    # hinge rod with torsion spring, trailing shield
    g.tube((17.55, 10.95, 1.9), (17.55, 10.95, 14.1), .22, M.STEEL, name="hinge")
    g.coil((17.55, 10.95, 6.4), (17.55, 10.95, 8.2), .42, .14, 5, M.STEEL, segs=5)
    g.box((17.35, .95, 1.4), (17.7, 3.2, 14.6), M.RUBBER, name="shield")
    g.box((17.45, 2.9, 1.2), (17.85, 3.35, 14.8), M.STEEL, name="shieldbar")


# ---------------------------------------------------------------- wheels
TREAD = M.TREAD.but(name="treadband", dirt=1.5)


def wheels(v):
    """Plastic wheels: turf tyre with staggered shoulder bars, six spokes, painted cap."""
    for name, x, r, w in (("WheelsFront", XF, RF, 1.8), ("WheelsRear", XR, RR, 2.0)):
        g = v.group(name, (x, r, 8))
        c = v3((x, r, 8 + 7.55 + w / 2))
        rim, zf = r * .67, c[2] + w * .2
        g.ring(c, "z", r - .14, r - .14 - rim, w * .93, TREAD, cap=M.RUBBER, sides=16, name="carcass")
        p = r * math.sin(math.pi / 16) * .90                                   # tread blocks flush with the 16 sides, chevrons cut into them
        top = 2 * r * 1.0 - r * (1 - math.cos(math.pi / 16))
        block = M.TREAD.but(name="block", edge=.12, density=8, dirt=1.4, pattern=lambda q: np.where(((q.P[:, 0] - x + np.abs(q.P[:, 2] - c[2]) * .9) / .62) % 1 < .3, .5, 1.1))
        for s in (-1, 1):
            g.radial(c, "z", 16, lambda h: h.box((x - p, top - .5, c[2] + min(s * .08, s * w * .48)), (x + p, top, c[2] + max(s * .08, s * w * .48)), block, name="bar"))
        g.ring(c + (0, 0, .03), "z", rim + .14, .38, w * .92, HUB, sides=16, name="rim")
        drum(g, (x, r, zf - .4), "z", rim, .3, HUB.but(name="dish", color=(150, 150, 146)), sides=8, name="dish")
        g.radial(c, "z", 6, lambda h: h.beam((x, r + .4, zf + .1), (x, r + rim - .1, zf - .02), .55, .5, HUB, up=(0, 0, 1), name="spoke"))
        drum(g, (x, r, zf + .15), "z", rim * .42, .7, HUB, sides=8, name="boss")
        drum(g, (x, r, zf + .46), "z", rim * .27, .4, M.ACCENT.but(density=7, wear=0), sides=8, name="capnut")
        drum(g, (x, r, c[2] - w * .3), "z", rim * .5, w * .5, BLACK, sides=8, name="inner")
        g.parts += [q.mirrored(q.name + "M") for q in g.parts]


def adjusters(g):
    """Height adjustment: notched quadrant on the deck, spring lever with a knob, axle stub."""
    plate = M.DARKMETAL.but(name="quadrant", color=(84, 87, 94), dirt=.6)
    for x, r, R, out, lever in ((XF, RF, 3.75, 6.75, 82), (XR, RR, 4.35, 7.05, 101)):
        z = 8 + out
        g.cyl((x, r, z + .35), "z", .5, 1.0, M.STEEL, sides=8, name="axle", sym=True)
        c = v3((x, r + .1, z + .18))
        for k, a in enumerate(np.linspace(66, 114, 4)):                                      # the quadrant and its teeth
            p, q = (c + (R * math.cos(math.radians(a + e)), R * math.sin(math.radians(a + e)), 0) for e in (-8.2, 8.2))
            nrm = v3((math.cos(math.radians(a)), math.sin(math.radians(a)), 0))
            g.beam(p, q, .26 - .02 * (k % 2), .8, plate, up=nrm, name="quadrant", sym=True, ext=.03)
            g.beam((p + q) / 2 + nrm * .35, (p + q) / 2 + nrm * .68, .26, .42, plate, up=(0, 0, 1), name="tooth", sym=True)
        a = math.radians(lever)
        d, o = v3((math.cos(a), math.sin(a), 0)), v3((0, 0, .3))
        g.beam(c + o, c + d * (R + 1.15) + o, .62, .22, M.STEEL, up=(0, 0, 1), name="lever", sym=True)
        g.beam(c + d * (R + .9) + o, c + d * (R + 2.4) + o, .9, .6, BLACK, up=(0, 0, 1), name="knob", sym=True)


# ---------------------------------------------------------------- engine
def slots(c):
    """Air slots of the recoil starter."""
    r, a = np.hypot(c.P[:, 0] - 8, c.P[:, 2] - 8), np.arctan2(c.P[:, 2] - 8, c.P[:, 0] - 8)
    t = (a / (2 * math.pi) * 16) % 1
    return np.where((r > 1.75) & (r < 3.05) & (np.abs(t - .5) * r * .39 < .18) & (c.n[1] > .5), .12, 1.0)


SHROUD = M.Mat("shroud", (41, 42, 47), grain=.03, mottle=.03, density=6, edge=.16, reflect="mild", dirt=.3)
TANK = M.Mat("tank", (214, 210, 194), grain=.02, mottle=.04, edge=.08, dirt=.5, density=5,
             pattern=lambda c: (np.where(np.abs(c.P[:, 1] - 11.1) < .1, .86, 1.0), over(c.P[:, 1] < 11.05, (206, 178, 118))))


def engine(g):
    # sump, crankcase
    drum(g, (8, 7.75, 8), "y", 4.0, 1.0, CAST, sides=16, name="sump")
    g.radial((8, 8, 8), "y", 6, lambda h: h.box((7.7, 8.1, 11.2), (8.3, 8.55, 11.8), M.STEEL, name="sumpbolt"), start=30)
    g.box((4.9, 8.1, 5.2), (11.0, 11.4, 10.8), CAST, name="case")
    g.box((5.5, 8.5, 4.9), (10.4, 10.6, 11.1), CAST.but(name="case2", color=(126, 129, 134)), name="caseside")
    # cylinder towards the front: barrel and cooling fins
    g.box((1.2, 8.6, 5.9), (5.0, 11.2, 10.1), CAST.but(name="barrel", color=(104, 106, 111)), name="barrel")
    for k in range(6):
        x, e = 1.35 + .62 * k, .12 * (k % 2)
        g.box((x, 8.15 + e, 5.35 + e), (x + .27, 11.5, 10.65 - e), CAST, name="fin")
    g.box((.35, 8.35, 5.7), (1.05, 11.4, 10.3), CAST, name="head")
    for y in (8.8, 10.35):
        for z in (6.3, 9.7):
            g.box((.12, y - .22, z - .22), (.45, y + .22, z + .22), M.STEEL, name="headbolt")
    # spark plug and lead
    g.cyl((-.0, 9.75, 8), "x", .52, .5, M.STEEL, sides=8, name="plughex")
    g.cyl((-.45, 9.75, 8), "x", .3, .6, PORCELAIN, sides=8, name="porcelain")
    g.box((-1.2, 9.4, 7.65), (-.6, 10.6, 8.35), BLACK, name="boot")
    g.path([(-.9, 10.5, 8), (-.85, 11.1, 7.6), (-.1, 11.6, 5.4), (1.6, 11.5, 3.9), (3.6, 11.2, 3.6)], .34, M.RUBBER, name="lead")
    # blower housing
    S = [(.5, 2.3), (1.6, 3.6), (4.4, 4.3), (9.4, 4.5), (11.2, 3.3)]
    shell(g, S, [(10.9, -.1), (12.75, .05), (13.35, .55)], SHROUD, cap=SHROUD.but(edge=0.0), cx=6.5, back=BLACK)
    bands(g, inset(loop(S), -.22), 11.05, SATIN, w=.32, h=.4, name="shroudlip")
    decal(g, (2.55, 13.35, 8), (0, 0, -1), (1, 0, 0), big(), .115)
    for s in (-1, 1):
        decal(g, (7.3, 12.2, 8 + s * 4.48), (s, 0, 0), (0, -1, s * .08), M.text_mask("160 CC"), .16)
    # recoil starter
    g.cyl((8, 13.75, 8), "y", 3.75, .9, PAINT, sides=16, name="recoil")
    g.cyl((8, 14.3, 8), "y", 3.35, .8, PAINT, cap=PAINT.but(name="recoiltop", pattern=slots, density=9, edge=0.0), sides=16, name="recoiltop")
    drum(g, (8, 14.75, 8), "y", 1.55, .5, SATIN, sides=12, name="recoilhub")
    drum(g, (8, 15.0, 8), "y", .95, .3, M.PAINT2.but(density=8, wear=0), sides=12, name="recoilbadge")
    g.cyl((8, 13.42, 8), "y", 3.9, .2, M.ACCENT.but(density=7, wear=0), sides=16, name="recoilband")
    g.radial((8, 14, 8), "y", 4, lambda h: h.box((7.7, 13.4, 11.5), (8.3, 14.05, 12.15), SATIN, name="ear"), start=20)
    # fuel tank behind the housing, filler cap on the operator's left
    V = []
    for z, d in ((-4.9, .6), (-4.4, 0), (4.4, 0), (4.9, .6)):
        V += [(11.3 + d * .4, 8.5 + d, 8 + z), (11.3 + d * .4, 12.5 - d * .6, 8 + z), (12.0, 13.0 - d, 8 + z), (14.3 - d * .5, 12.8 - d, 8 + z),
              (14.95 - d, 12.1 - d * .6, 8 + z), (14.95 - d, 9.6 + d * .5, 8 + z)]
    n = 6
    F = [(r * n + c, r * n + (c + 1) % n, (r + 1) * n + (c + 1) % n, (r + 1) * n + c) for r in range(3) for c in range(n)]
    F += [tuple(range(n)), tuple(range(3 * n, 4 * n))]
    skin(g, V, F, TANK, out=lambda c: c - v3((13.1, 10.8, 8 + np.clip(c[2] - 8, -4.0, 4.0))), back=False, rim=False)
    g.cyl((13.1, 12.95, 10.6), "y", 1.0, .6, TANK, sides=12, name="neck")
    drum(g, (13.1, 13.5, 10.6), "y", 1.25, .75, BLACK, sides=12, name="fuelcap")
    g.radial((13.1, 13.5, 10.6), "y", 8, lambda h: h.box((12.9, 13.15, 11.7), (13.3, 13.82, 12.0), BLACK, name="knurl"))
    g.box((12.3, 13.75, 10.4), (13.9, 14.15, 10.8), ORANGE, name="capgrip")
    # muffler with its heat shield, front left
    drum(g, (4.1, 9.7, 12.9), "x", 1.25, 4.4, M.EXHAUST, sides=12, name="muffler")
    g.tube((3.0, 9.6, 10.4), (3.4, 9.6, 12.6), .55, M.EXHAUST, name="header")
    shield = M.STEEL.but(name="heatshield", color=(128, 130, 136), density=8, wear=0, pattern=lambda c: np.where(
        (((c.P[:, 0] - 1.9) / .72) % 1 < .42) & (np.abs(c.P[:, 1] - 9.75) < .85) & (c.P[:, 0] > 1.9) & (c.P[:, 0] < 6.1), .18, 1.0))
    g.box((1.75, 8.5, 14.25), (6.45, 11.0, 14.5), shield, name="shield")
    g.box((1.75, 10.96, 12.4), (6.45, 11.22, 14.52), shield.but(pattern=None), name="shieldtop")
    g.tube((2.2, 8.9, 13.2), (1.2, 8.75, 13.9), .42, M.EXHAUST.but(color=(92, 84, 78)), name="outlet")
    # carburettor, air filter, primer bulb, front right
    g.box((6.8, 8.9, 2.6), (8.6, 10.7, 5.0), CAST, name="carb")
    g.cyl((7.7, 8.5, 3.4), "y", .8, 1.0, M.STEEL, sides=8, name="bowl")
    vent = BLACK.but(name="filter", density=7, pattern=lambda c: np.where((np.abs(c.n[2]) > .5) & ((c.P[:, 1] / .5) % 1 < .42) &
                                                                           (np.abs(c.P[:, 1] - 10.2) < 1.1) & (np.abs(c.P[:, 0] - 4.1) < 1.35), .35, 1.0))
    g.box((2.1, 8.6, 1.9), (6.6, 11.6, 4.1), BLACK, name="filterbox")
    g.box((2.35, 11.5, 2.1), (6.35, 11.85, 3.9), SATIN, name="filterlid")
    g.box((2.35, 8.85, 1.6), (5.95, 11.35, 1.95), vent, name="filtercover")
    g.cyl((6.25, 10.0, 1.8), "z", .36, .6, M.STEEL, sides=8, name="wing")
    g.cyl((9.6, 9.4, 4.2), "z", .85, .9, BLACK, sides=12, name="primerbase")
    g.cyl((9.6, 9.4, 3.75), "z", .58, .6, REDP, sides=8, name="primer")
    # oil filler with the yellow dipstick
    g.tube((9.2, 8.0, 12.2), (9.5, 10.5, 12.9), .45, BLACK, name="oiltube")
    g.cyl((9.53, 10.75, 12.97), (.12, 1, .28), .72, .5, YELLOWP, sides=8, name="dipstick")


# ---------------------------------------------------------------- handle
def star(g, c, r=.95, mat=BLACK):
    """Plastic star knobs on both sides, studs pointing outwards."""
    c = v3(c)
    g.cyl(c + (0, 0, .35), "z", r * .72, .7, mat, sides=8, name="starhub", sym=True)
    out = g.radial(c, "z", 5, lambda h: h.box(c + (-r * .25, r * .45, .05), c + (r * .25, r, .65), mat, name="starlobe"))
    g.parts += [p.mirrored(p.name + "M") for p in out]


def handle(g):
    P0, PJ, B = tube_at(H0[0]), tube_at(FOLD), tube_at(H1[0])
    g.tube(P0, PJ + HD * .9, .5, TUBE, name="lower", sym=True, cap=BLACK)
    # brackets on the deck
    z = 8 + W0
    g.box((12.9, 5.6, z - .85), (15.8, 7.6, z - .55), M.BLACKMETAL, name="bracket", sym=True)
    g.box((12.8, 5.5, z - 1.5), (15.9, 5.95, z - .5), M.BLACKMETAL, name="foot", sym=True)
    star(g, (14.9, 6.75, z + .4), .8)
    # fold joint
    g.beam(PJ - HD * .9, PJ + HD * 1.3, 1.16, 1.12, SATIN, up=HN, name="collar", sym=True)
    star(g, PJ + (0, 0, .5), 1.05)
    # upper handle, flared, and the grip bar
    C1, C2 = v3((45.6, 31.4, B[2] - .25)), v3((H2[0], H2[1], B[2] - 1.0))
    g.tube(PJ + HD * .5, B, .5, TUBE, name="upper", sym=True, ext=.06)
    g.tube(B, C1, .5, TUBE, name="bend", sym=True, ext=.12)
    g.tube(C1, C2, .5, TUBE, name="bend2", sym=True, ext=.12)
    g.tube(C2 * [1, 1, -1] + [0, 0, 16], C2, .5, TUBE, name="bar")
    f0, f1 = GRIP - 2.3, GRIP + 1.85
    g.tube((H2[0], H2[1], 8 + f0), (H2[0], H2[1], 8 + f1), .76, FOAM, sides=12, name="foam", sym=True)
    g.cyl((H2[0], H2[1], 8 + f0), "z", .86, .24, BLACK, sides=12, name="foamend", sym=True)
    # cross brace with the instruction plate
    a = tube_at(37.8)
    g.tube(a * [1, 1, -1] + [0, 0, 16], a, .4, TUBE, name="brace")
    c = v3((a[0], a[1], 8)) + HN * .35
    W = v3((0, 0, -1))
    g.beam(c - HD * 1.8, c + HD * 1.8, 6.2, .34, M.Mat("plate", (33, 34, 38), grain=.02, edge=.16, density=6), up=HN, name="plate")
    top = c + HN * .17
    decal(g, top - HD * .55, W, HD, big(), .145)
    decal(g, top + HD * 1.05, W, HD, np.ones((8, 46)), .12, color=(206, 206, 200))
    decal(g, top + HD * 1.05 + HN * .02, W, HD, M.text_mask("21 IN  160 CC"), .10, color=(30, 30, 34))
    g.beam(c - HD * 1.4 - HN * .3, c + HD * 1.4 - HN * .3, 5.2, .5, BLACK, up=HN, name="plateback")
    # bail pivots, stop cable down the left tube to the engine, with clips
    g.cyl(tube_at(BAILX, 1, 0, .6), "z", .58, .5, BLACK, sides=8, name="pivot", sym=True)
    K = [tube_at(x, 1, .62, -.45) for x in (BAILX - .4, 34, 29.3, 25.5, 21, 17.5)]
    g.path([*K, (14.9, 10.4, 13.6), (12.2, 8.6, 13.3), (10.4, 9.2, 11.2)], .3, M.RUBBER, name="cable")
    for x in (36.0, 21.5):
        p = tube_at(x, 1, .1, -.08)
        g.beam(p - HD * .3, p + HD * .3, 1.4, 1.5, BLACK, up=HN, name="clip")
    # throttle lever on the right tube
    t = tube_at(35.4, -1, .75)
    g.beam(t - HD * 1.3, t + HD * 1.3, 1.3, .8, BLACK, up=HN, name="throttlebox")
    g.beam(t + HN * .3, t + HN * 1.5 - HD * .7, .5, .22, M.STEEL, up=HD, name="throttlelever")
    g.beam(t + HN * 1.3 - HD * .6, t + HN * 2.0 - HD * 1.0, .75, .55, ORANGE, up=HD, name="throttleknob")
    # rope guide: a curl of wire on the right tube
    G = tube_at(GX, -1)
    g.cyl(G, HD, .68, .5, SATIN, sides=8, name="guideclamp")
    g.path([G + HN * .5 - (0, 0, .5), G + HN * 1.2 - (0, 0, .6), G + HN * 1.9 - (0, 0, .35), G + HN * 2.1 + (0, 0, .2),
            G + HN * 1.7 + (0, 0, .62), G + HN * 1.1 + (0, 0, .5)], .22, M.STEEL, name="guide")


GUIDE = tube_at(GX, -1, 1.5) + (0, 0, .05)
EYE = v3((10.6, 14.0, 4.9))


def bail(g, on):
    """Engine stop bar; `on` = held against the grip."""
    p = tube_at(BAILX, 1, 0, .62)
    B = tube_at(H1[0], 1, .95, .62)
    P = [p, B - HD * .1, v3((45.35, 32.5, B[2] - .55)), v3((45.9, 33.1, B[2] - 1.8))]
    R = np.eye(3) if on else rot(0, 0, 44)
    P = [p + R @ (q - p) for q in P]
    bar = M.Mat("bail", (38, 39, 43), grain=.03, edge=.22, dirt=.2, reflect="mild")
    for a, b in zip(P[:-1], P[1:]):
        g.tube(a, b, .34, bar, name="bail", sym=True, ext=.08)
    x, y = P[-1][:2]
    w = P[-1][2] - 8
    g.tube((x, y, 8 - w), (x, y, 8 + w), .36, bar, name="bailbar", ext=.05)
    g.tube((x, y, 8 - 2.3), (x, y, 8 + 2.3), .48, REDP, name="bailgrip")


def cord(g, out):
    """Starter handle, seated in the guide or pulled out (0 to 1), and the rope. Returns the grip's middle."""
    d = v3((.86, .50, -.10))
    d /= np.linalg.norm(d)
    k = d if out else HD
    h = GUIDE + (d * 8.5 * out if out else HD * .75)
    g.beam(EYE, GUIDE, .24, .24, ROPE, name="rope", ext=.05)
    g.beam(GUIDE, h, .24, .24, ROPE, name="rope2", ext=.05)
    g.tube(h, h + k * .9, .36, BLACK, name="ferrule")
    side = np.cross(k, (0, 0, 1.0))
    c = h + k * 1.25
    g.beam(c - side * 1.6, c + side * 1.6, .8, .85, BLACK, up=k, name="tgrip")
    for s in (-1, 1):
        g.beam(c + side * s * 1.2, c + side * s * 1.75, .95, 1.0, BLACK, up=k, name="tend")
    g.beam(c - side * .6 + k * .4, c + side * .6 + k * .4, .5, .12, REDP, up=k, name="tbadge")
    return c


# ---------------------------------------------------------------- grass bag
def mesh(c):
    """Woven mesh."""
    a, b = ((c.P[:, 0] + c.P[:, 2] * .97) / .42) % 1, ((c.P[:, 1] + c.P[:, 2] * .31) / .42) % 1
    return np.where((a < .5) & (b < .5), .72, 1.08) * (.92 + .2 * M.fbm(c.P, 4.5, 33))


def side_panel(c):
    x, y = c.P[:, 0], c.P[:, 1]
    seam = 6.6 + .04 * (x - 18)
    m = np.where(y < seam, .9 + .2 * M.fbm(c.P, 3.0, 8), mesh(c))
    col = np.full((len(x), 3), np.nan)
    col[(np.abs(y - seam - .1) < .08) & ((x / .5) % 1 < .6)] = (150, 150, 146)
    return m, col


FABRIC = M.Mat("fabric", (54, 56, 60), grain=.07, edge=0.0, pattern=mesh, density=6, dirt=.8)
FABSIDE = FABRIC.but(name="fabside", pattern=side_panel)
STRAP = M.Mat("strap", (72, 74, 78), grain=.09, mottle=.08, edge=.05, dirt=.8)
PIPE = PAINT.but(name="piping", density=6, edge=.06)
LINING = M.Mat("lining", (58, 60, 58), grain=.08, edge=0, pattern=mesh)

BAG = [(18.2, 10.6), (21.6, 13.1), (29.4, 15.1), (31.4, 14.6), (32.3, 12.6), (31.7, 6.4), (30.2, 4.5), (20.0, 3.9), (18.2, 5.0)]   # side view
OPEN = 1                                             # facet of the profile that is left open


def bag(g, full):
    mid = v3((25.2, 9.4, 8))
    prof = [v3((*p, 8)) for p in BAG]
    inn = [v3((*q, 8)) for q in inset(BAG, .95)]
    n, bul = len(prof), .35 if full else 0.0
    w0, w1 = v3((0, 0, 5.2 + bul * .5)), v3((0, 0, 6.2 + bul))
    skin(g, [p - w0 for p in prof] + [p + w0 for p in prof], [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n) if i not in (OPEN, n - 1)],
         FABRIC, out=lambda c: c - mid, back=LINING, rim=False, crease=80, along=(0, 0, 1))
    for s in (-1, 1):
        skin(g, [p + s * w0 for p in prof] + [p + s * w1 for p in inn], [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)],
             FABRIC, out=lambda c: c - mid, back=LINING, rim=False, crease=80)
        skin(g, [p + s * w1 for p in inn], [tuple(range(n))], FABSIDE, out=(0, 0, s), back=LINING, rim=False)
    for s in (-1, 1):
        decal(g, mid + s * w1 + (.1, .3, 0), (s, .05 * s, 0), (.05, -1, 0), big(), .27, color=(212, 212, 206))
    for i in range(n):                                                         # piping along the side seams
        o = (0, 0, .09)
        g.beam(inn[i] + w1 + o, inn[(i + 1) % n] + w1 + o, .3, .3, PIPE, name="piping", ext=.06, sym=True)
    # wire frame round the opening and the mouth
    u = v3((0, .12, 0))
    a, b, m0, m1 = prof[OPEN] + u, prof[OPEN + 1] + u, prof[0] - (.05, 0, 0), prof[-1] - (.05, 0, 0)
    for p, q in ((a, b), (m0, a), (m0, m1)):
        g.tube(p + w0, q + w0, .27, ROD, name="frame", ext=.1, sym=True)
    for p in (a, b, m0):
        g.tube(p - w0, p + w0, .27, ROD, name="frame", ext=.1)
    # carry handle over the opening
    u = (b - a) / np.linalg.norm(b - a)
    up = v3((-u[1], u[0], 0))
    q = [a, a + u * 1.0 + up * 2.1, b - u * 1.0 + up * 2.1, b]
    g.path(q, .36, ROD, round_=True, name="carry")
    m = (q[1] + q[2]) / 2
    g.tube(m - u * 2.1, m + u * 2.1, .5, BLACK, name="carrygrip")
    # straps with buckles on the back
    for i in (3, 4, 5):
        a_, b_ = prof[i] + (0, 0, 2.9), prof[i + 1] + (0, 0, 2.9)
        nn = v3(((b_ - a_)[1], -(b_ - a_)[0], 0)) / np.linalg.norm(b_ - a_)
        nn = nn if nn @ (a_ - mid) > 0 else -nn
        g.beam(a_ + nn * .06, b_ + nn * .06, .8, .2, STRAP, up=nn, name="strap", ext=.04, sym=True)
    g.box((31.9, 8.9, 10.3), (32.35, 9.9, 11.5), BLACK, name="buckle", rot_=(0, 0, -5.5), sym=True)
    if full:
        heap(g, prof[OPEN], prof[OPEN + 1], w0[2])


def grass(c):
    i = (M.vnoise(c.P * [1, 1, .6], .30, 71) * 9 + M.vnoise(c.P, 1.7, 5) * 3 + c.rnd * 1.2).astype(int) % 5
    return .75 + .5 * M.vnoise(c.P, .6, 44), GRASS[i]


CLIP = M.Mat("clippings", (104, 134, 52), grain=.12, edge=0, pattern=grass, density=6, dirt=0, seamless=True)
BLADES = [CLIP.but(name=f"blade{k}", pattern=None, color=tuple(GRASS[k] * 1.05)) for k in range(5)]


def heap(g, a, b, w0):
    """Clippings heaped over the rim of the bag."""
    rng = np.random.RandomState(5)

    def top(s, t):
        return 1.9 * (max(0, 1 - (2 * s - 1) ** 2) * max(0, 1 - t * t)) ** .6 - .25
    n = 6
    V = []
    for i in range(n):
        for k in range(n):
            s, t = i / (n - 1), k / (n - 1) * 2 - 1
            V.append(a + (b - a) * (.02 + .96 * s) + (0, top(s, t) + rng.uniform(-.22, .22), t * (w0 - .1)))
    F = []
    for i in range(n - 1):
        for k in range(n - 1):
            p = i * n + k
            F += [(p, p + 1, p + n + 1), (p, p + n + 1, p + n)]
    skin(g, V, F, CLIP, out=(0, 1, 0), back=False, rim=False, crease=999, flat=False, th=.3)
    for k in range(46):                                                        # single blades and straws
        s, t = rng.uniform(.04, .96), rng.uniform(-.96, .96)
        q = a + (b - a) * s + (0, top(s, t), t * w0)
        az, el = rng.uniform(0, 6.28), rng.uniform(.1, .8)
        d = v3((math.cos(az) * math.cos(el), math.sin(el), math.sin(az) * math.cos(el)))
        g.beam(q - d * .25, q + d * rng.uniform(.9, 1.8), .24, .12, BLADES[k % 5], name="blade")


def flap(g):
    """Spring-loaded rear door that rests on the bag's front, with the warning label."""
    a, b = v3((17.45, 11.35, 8)), v3((21.9, 14.05, 8))
    d = (b - a) / np.linalg.norm(b - a)
    n = v3((-d[1], d[0], 0))
    right, c0 = v3((0, 0, -1)), a + d * 2.5 + n * .18
    g.beam(a, b, 10.4, .36, M.Mat("flap", (42, 43, 47), grain=.04, edge=.16, density=6, dirt=.5), up=n, name="flap")
    decal(g, c0 - right * 1.35, right, d, np.ones((13, 13)), .2, color=(240, 178, 32), name="label")
    decal(g, c0 - right * 1.35 - d * .05, right, d, art("00000100000", "00001110000", "00001110000", "00011011000", "00011011000", "00111011100",
                                                       "00111111100", "01111011110", "11111111111"), .2, color=(28, 28, 30), lift=.06)
    decal(g, c0 + right * 1.35, right, d, np.ones((13, 13)), .2, color=(236, 236, 228), name="label")
    decal(g, c0 + right * 1.35, right, d, art("11111111", "00000000", "11111110", "00000000", "11111111", "00000000", "11111000", "00000000", "11111110"),
          .25, color=(74, 74, 76), lift=.06)
    for z in (2.6, 4.4):
        g.beam(a + (0, 0, z) + n * .25, b + (0, 0, z) + n * .25 - d * .3, .3, .3, BLACK, up=n, name="flaprib", sym=True)
    g.beam(b - (0, 0, 5.25), b + (0, 0, 5.25), .5, .6, BLACK, up=n, name="flapedge")
    g.box((17.0, 10.45, 11.9), (18.0, 11.5, 12.9), BLACK, name="knuckle", sym=True)


# ---------------------------------------------------------------- blade
BLADE_Y, BLADE_R = 3.0, 7.5


def streaks(c):
    """Arcs of motion blur, 1-bit."""
    x, z = c.P[:, 0] - 8, c.P[:, 2] - 8
    r, a = np.hypot(x, z), np.arctan2(z, x)
    ring = (r / .55).astype(int)
    ph, L = (np.modf(np.sin(ring * p) * q)[0] % 1 for p, q in ((12.9, 43.7), (7.3, 91.1)))
    return (r > 1.3) & (r < BLADE_R) & ((a / math.pi + ph) % 1 < .30 + .35 * L) & ((r / .55) % 1 < .62)


STREAK = M.Mat("streak", (176, 180, 184), grain=.05, edge=0, ao=0, dirt=0, alpha=streaks, density=4,
               pattern=lambda c: np.where(np.hypot(c.P[:, 0] - 8, c.P[:, 2] - 8) > BLADE_R - 1.3, 1.15, .85))


def blade(v):
    c = (8, BLADE_Y, 8)
    idle = v.group("SpinIdle", c)
    idle.box((8 - BLADE_R, BLADE_Y - .14, 7.15), (8 + BLADE_R, BLADE_Y + .14, 8.85), M.STEEL, name="bar", rot_=(0, 25, 0), pivot=c)
    for s in (-1, 1):
        idle.box((8 + s * 5.6 - 1.9, BLADE_Y + .05, 8 - s * .95 - .3), (8 + s * 5.6 + 1.9, BLADE_Y + .6, 8 - s * .95 + .3), M.STEEL, rot_=(0, 25, 0), pivot=c, name="wing")
    hub = idle.cyl((8, BLADE_Y - .25, 8), "y", .75, .5, M.DARKMETAL, sides=8, name="bladebolt") + idle.cyl((8, BLADE_Y + .2, 8), "y", 1.2, .5, M.BLACKMETAL, sides=12, name="adapter")
    disc = None
    for k in range(4):
        g = v.group(f"Spin{k}", c)
        if disc is None:
            disc = g.box((8 - BLADE_R, BLADE_Y - .01, 8 - BLADE_R), (8 + BLADE_R, BLADE_Y + .01, 8 + BLADE_R), STREAK, name="blur", skip=("north", "south", "east", "west"))[0]
        else:
            p = disc.copy(f"blur{k}")
            p.R = rot(0, 45.0 * k, 0)
            g.parts.append(p)
        g.parts += [p.copy(p.name + f"s{k}") for p in hub]


# ----------------------------------------------------------------
def build():
    v = Vehicle("mower")
    g = v.group("Mower", (8, 7, 8))
    deck(g)
    adjusters(g)
    engine(g)
    handle(g)
    flap(g)
    g.tube((8, 3.0, 8), (8, 7.4, 8), .7, M.STEEL, name="crank")
    g.cyl(EYE + (-.25, 0, .15), (.75, .15, -.6), .5, .6, SATIN, sides=8, name="ropeeye")
    wheels(v)
    blade(v)
    names = ["CordIn", "CordA", "CordB", "CordOut"]
    ends = [cord(v.group(n, GUIDE), k / 3) for k, n in enumerate(names)]
    piv = (*tube_at(BAILX)[:2], 8)
    bail(v.group("LeverOff", piv), False)
    bail(v.group("LeverOn", piv), True)
    bag(v.group("BagEmpty", (18, 10.6, 8)), False)
    bag(v.group("BagFull", (18, 10.6, 8)), True)
    anchors = dict(
        gripR=(*H2, 8 - GRIP), gripL=(*H2, 8 + GRIP), gripRdir=(0, 0, 1), gripLdir=(0, 0, -1),
        cut=(8, 2.2, 8), cutRadius=BLADE_R + .5, exhaust=(1.2, 8.75, 13.9), exhaustDir=(-.83, -.15, .53),
        cord=ends[0], cordEnd=ends[3], axleFront=(XF, RF, 8), axleRear=(XR, RR, 8), wheelRFront=RF, wheelRRear=RR,
        bag=((BAG[1][0] + BAG[2][0]) / 2, (BAG[1][1] + BAG[2][1]) / 2, 8), discharge=(17.6, 7.5, 8))
    return [(v, dict(
        density=5, dirt=.35, dirt_height=8.0, ground=True, isolate=("WheelsFront", "WheelsRear"), anchors=anchors,
        variants={"Spin": ["SpinIdle", "Spin0", "Spin1", "Spin2", "Spin3"], "Cord": names, "Lever": ["LeverOff", "LeverOn"],
                  "Bag": ["BagEmpty", "BagFull"]}))]
