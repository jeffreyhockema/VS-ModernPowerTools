"""The circular saw: a cordless 190 mm saw, 32 px = 1 m. Blade on the operator's right (-z) of the base plate, motor across to the left,
D-handle with trigger on top, front knob, battery at the back."""
import math

from models.powercommon import BODY, M, P2, PAINT, PLASTIC, SOFT, SPIN, W, Axle, battery, decal, flange, guard, loft, ribs, screw, small, toothed_blade, trigger, word
from models.sawcommon import MAG, settle
from vkit.shape import Vehicle

R = 3.35
BW = -1.45                                           # plane of the blade
H = Axle(W(0, 3.35, BW), (0, 0, -1))                 # angles from straight ahead over the top
BASE = 1.15                                          # height of the base plate: the blade reaches through it


def base(g):
    s = M.STEEL.but(name="shoe", color=(158, 162, 170), density=8, wear=.04)
    y0, y1 = BASE, BASE + .22
    g.box(W(-4.6, y0, -.95), W(5.2, y1, 3.0), s, name="shoe")                    # left of the blade slot
    g.box(W(-4.6, y0, -3.0), W(5.2, y1, -1.95), s, name="shoe")
    g.box(W(-4.6, y0 + .003, -1.95), W(-3.5, y1 - .003, -.95), s, name="shoe")
    g.box(W(3.9, y0 + .003, -1.95), W(5.2, y1 - .003, -.95), s, name="shoe")
    g.box(W(-4.6, y1, 2.75), W(5.2, y1 + .3, 3.0), s, name="shoeedge")
    for k in range(9):                                # scale on the front edge
        g.box(W(-4.2, y1 - .01, -.7 + k * .4), W(-3.95 + (.25 if k % 4 == 0 else 0), y1 + .025, -.63 + k * .4), M.BLACKMETAL.but(wear=0), name="scale")
    g.box(W(-4.66, y0 + .02, -1.55), W(-4.3, y1 + .05, -1.35), M.ACCENT.but(name="mark", paint="primary", wear=0, density=10), name="cutmark")
    # bevel quadrant in front, depth rail behind
    g.box(W(-3.5, y1, .2), W(-3.2, 2.9, 1.5), s, name="quadrant")
    g.cyl(W(-3.6, 2.3, .85), "x", .45, .4, PLASTIC, sides=8, name="bevelknob")
    g.beam(W(3.6, y1, .4), W(3.9, 4.6, .4), .24, .7, s, name="depthrail")
    g.beam(W(3.75, 3.4, .55), W(4.7, 3.7, 1.1), .3, .4, M.ACCENT.but(name="lever", paint="primary", wear=0, density=10), name="depthlever")


def body(g):
    P = PAINT.but(name="shell", density=9)
    al = MAG.but(name="gearcase", color=(132, 134, 140), density=8)
    g.cyl(W(0, 3.35, -.65), "z", 1.5, .5, al, sides=16, name="gearcase")
    # motor across to the left
    def ring(w, r, y=3.6, x=.2):
        return [W(x + r * math.cos(math.pi / 4 * k + math.pi / 8), y + r * math.sin(math.pi / 4 * k + math.pi / 8), w) for k in range(8)]
    loft(g, [ring(-.5, 1.5), ring(-.1, 1.8), ring(2.2, 1.8), ring(2.5, 1.65)], P, W(.2, 3.6, 1), closed=True, name="motor")
    loft(g, [ring(2.45, 1.6), ring(3.5, 1.55), ring(3.85, 1.2)], BODY, W(.2, 3.6, 3), closed=True, name="motorcap")
    for k in range(8):
        a = math.pi / 4 * k
        g.box(W(.2 + 1.46 * math.cos(a), 3.6 + 1.46 * math.sin(a), 3.0) - .16, W(.2 + 1.46 * math.cos(a), 3.6 + 1.46 * math.sin(a), 3.0) + .16, M.PLASTIC_BLACK.but(name="slot", color=(15, 15, 17)), name="vent")
    g.cyl(W(.2, 3.6, 3.88), "z", .75, .1, PAINT, sides=12, name="capplate")
    # handle: up from the motor, back, and down to the battery foot
    rows = []
    for x, y, r, w in ((-2.6, 5.6, .55, .6), (-1.6, 6.3, .75, .75), (.2, 6.9, .8, .75), (1.2, 7.05, .72, .68)):
        rows.append([W(x, y + a * r, .35 + b * w) for a, b in ((-1, -.5), (-.5, -1), (.5, -1), (1, -.5), (1, .5), (.5, 1), (-.5, 1), (-1, .5))])
    loft(g, rows, P, W(-.7, 6.4, .35), closed=True, name="bridge")
    g.box(W(-1.9, 4.6, -.3), W(-.3, 6.5, 1.0), P, rot_=(0, 0, -12), name="pillar")
    a, b = W(1.1, 7.05, .35), W(5.0, 6.2, .35)
    g.tube(a, b, .68, ribs(a, b, .4), sides=8, name="grip", cap=SOFT)
    g.cyl(a + (b - a) * .02, b - a, .86, .28, SOFT, sides=8, name="gripend")
    g.path([W(4.9, 6.25, .35), W(5.6, 5.8, .35), W(5.7, 4.9, .35), W(5.2, 4.2, .35)], 1.2, BODY, round_=True, name="heel")
    trigger(g, W(2.1, 6.35, .35), W(1.95, 5.5, .35), .6)
    g.box(W(1.3, 7.5, -.15), W(2.1, 7.85, .85), M.ACCENT.but(name="lockoff", density=10, paint="primary", wear=0), rot_=(0, 0, -12), name="lockoff")
    # foot and battery behind the motor
    g.box(W(1.6, 3.1, -.5), W(5.6, 4.7, 1.5), BODY, name="foot")
    battery(g, (2.6, 1.55, -.75), (6.3, 3.75, 2.2))
    # front knob
    g.tube(W(-2.4, 5.5, .35), W(-3.2, 6.1, .35), .45, BODY, sides=8, name="knobneck")
    g.tube(W(-3.1, 6.0, .35), W(-4.0, 6.75, .35), .85, SOFT, sides=12, name="knob", cap=PAINT)
    for s, w in ((-1, .35 - .75), (1, .35 + .75)):
        decal(g, W(-.75, 6.6, w), (0, 0, s), word("FALX"), .062, slot=P2, name="logo")
    for x, y in ((-1.5, 5.4), (-.8, 5.0)):
        screw(g, W(x, y, 1.0), (0, 0, 1), .16)


def guards(g):
    up = MAG.but(name="upperguard", color=(60, 62, 68), density=8)
    guard(g, H, R + .42, 1.15, -8, 190, 11, up, inner=.28, rimmat=up, u=0)
    low = M.STEEL.but(name="lowerguard", color=(176, 180, 188), density=8, wear=.04)
    guard(g, H, R + .24, .8, 186, 262, 5, low, inner=.5, u=0)                       # swung back out of the way
    g.beam(H.polar(R + .3, 190, .55), H.polar(R + 1.1, 196, .7), .3, .3, M.ACCENT.but(name="guardlever", paint="primary", wear=0, density=10), name="guardlever")
    g.tube(W(1.6, 6.3, -1.5), W(3.3, 5.9, -1.3), .5, SOFT, sides=8, name="dustport")
    decal(g, H.polar(R * .72, 100, .575), (0, 0, -1), small("190"), .13, color=(226, 226, 220), name="size")


def build():
    v = Vehicle("circularsaw")
    g = v.group("Body", W(1, 3))
    base(g)
    body(g)
    guards(g)
    toothed_blade(v, H, R, .16, teeth=24, nut=flange(.85, .5))
    settle(v, "trigger", "heel")
    opts = dict(density=6, dirt=.12, ground=False, variants={"Spin": SPIN},
                anchors=dict(gripR=W(3.0, 6.65, .35), gripRdir=(-1, .2, 0), gripL=W(-3.6, 6.5, .35), gripLdir=(0, 0, -1), cut=W(-R + .2, 1.6, BW), cutRadius=R, cutNormal=(0, 0, 1)))
    return [(v, opts)]
