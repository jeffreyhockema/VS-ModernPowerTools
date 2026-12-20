"""The angle grinder: a cordless 125 mm machine, 32 px = 1 m (a third chunkier than real, as small tools vanish in a block hand).

Disc below the gear head, facing down; barrel grip along +x to the battery at the tail; side handle screwed in on the left."""

from models.powercommon import BLACKGRIP, BODY, BOLT, M, P2, PAINT, PAINT2, PLASTIC, SOFT, SPIN, W, Axle, battery, brand, decal, flange, grinding_disc, guard, octo, screw, seam, shell, small, soft_grip, v3, vents
from models.sawcommon import MAG
from vkit.shape import Vehicle

H = Axle(W(0, .95), (0, -1, 0))
R = 2.75
Y = 3.35                                             # centre line of the barrel

def gearhead(g):
    al = MAG.but(name="gearhead", color=(126, 128, 134), density=8)
    g.cyl(W(0, 2.05), "y", 1.45, 1.0, al, sides=16, name="spindlebox")
    shell(g, [(-1.55, 3.2, .75, .95), (-1.0, 3.2, 1.15, 1.45), (1.4, 3.35, 1.35, 1.65), (2.5, 3.35, 1.45, 1.7)], al, name="gearhead")
    for s in (-1, 1):
        for x, y in ((2.2, 4.3), (2.2, 2.4)):
            screw(g, W(x, y, s * 1.62), (0, 0, s), .17)
        for k in range(3):                            # cast ribs
            g.box(W(-.5 + k * .75, 2.75, s * 1.5 - .12), W(-.25 + k * .75, 3.9, s * 1.5 + .12), al, name="rib")
    g.box(W(.2, 4.5, -.45), W(1.1, 4.92, .45), M.ACCENT.but(name="lockpin", density=10, paint="primary"), name="lockpin")
    g.cyl(W(1.0, 3.35, -1.75), "z", .62, .3, M.DARKMETAL, sides=12, name="boss")         # the thread for left-handers
    g.cyl(W(1.0, 3.35, -1.9), "z", .32, .06, M.PLASTIC_BLACK.but(color=(14, 14, 16)), sides=8, name="thread")

def barrel(g):
    P = PAINT.but(name="shell", density=9)
    shell(g, [(2.4, Y, 1.55, 1.75), (3.2, Y, 1.75, 1.9), (5.2, Y, 1.75, 1.9), (6.2, Y, 1.5, 1.6)], P, name="motor", rear=False)
    g.cyl(W(2.75, Y), "x", 1.84, .35, PLASTIC, sides=16, name="collar")
    shell(g, [(6.0, Y, 1.46, 1.55), (6.9, Y - .02, 1.25, 1.32), (10.6, Y - .05, 1.25, 1.32), (11.6, Y, 1.5, 1.6)], BLACKGRIP, name="barrel", front=False)
    for k in range(6):                                # finger rings of the grip
        g.cyl(W(7.4 + k * .55, Y - .04), "x", 1.36, .2, SOFT, sides=12, name="ring")
    for s in (-1, 1):
        vents(g, W(3.55, Y + .75, s * 1.86), 4, (.42, 0, 0), (.18, .9, .12), (0, 0, s))
        vents(g, W(3.55, Y - .75, s * 1.86), 4, (.42, 0, 0), (.18, .7, .12), (0, 0, s))
        brand(g, W(4.2, Y + .02, s * 1.9), (0, 0, s), .052)
    # slide switch on the left, status light
    g.box(W(5.6, Y + .2, 1.5), W(7.3, Y + .85, 1.86), PLASTIC, name="switchbed")
    g.box(W(6.0, Y + .3, 1.8), W(6.7, Y + .75, 2.1), M.ACCENT.but(name="switch", density=12, paint="primary"), name="switch")
    seam(g, [W(2.6, Y + 1.78), W(5.2, Y + 1.77), W(6.6, Y + 1.36), W(10.6, Y + 1.24)])
    # foot that takes the battery
    shell(g, [(11.4, Y, 1.5, 1.6), (12.0, Y - .1, 1.75, 1.75), (13.3, Y - .1, 1.75, 1.75)], BODY, name="foot", front=False)
    battery(g, (12.7, Y - 1.95, -1.6), (16.2, Y + 1.75, 1.6))

def side_handle(g):
    a, b = W(1.0, 3.35, 1.6), W(1.0, 3.6, 2.6)
    g.tube(a, b, .5, M.DARKMETAL, sides=8, name="stud")
    g.cyl(W(1.0, 3.62, 2.7), "z", 1.05, .3, PLASTIC, sides=12, name="handguard")
    soft_grip(g, W(1.0, 3.64, 2.8), W(1.0, 3.95, 6.4), .72, name="sidegrip")
    g.cyl(W(1.0, 3.97, 6.5), "z", .84, .4, PAINT, sides=12, name="handleend")

def build():
    v = Vehicle("grinder")
    g = v.group("Body", W(6, 3))
    gearhead(g)
    barrel(g)
    side_handle(g)
    steel = M.STEEL.but(name="guardsteel", color=(134, 138, 146), density=8, wear=.05)
    guard(g, H, R + .42, 1.0, 95, 265, 8, steel, inner=.45, both=False, u=-.18)
    g.ring(W(0, 1.62), "y", 1.75, .28, .5, steel, sides=16, name="guardclamp")
    g.box(W(1.6, 1.4, -.35), W(2.2, 1.85, .35), steel, name="guardlug")
    screw(g, W(1.9, 1.6, .35), (0, 0, 1), .15)
    grinding_disc(v, H, R, .2, nut=flange(.95, .5))
    opts = dict(density=6, dirt=.12, ground=False, variants={"Spin": SPIN},
                anchors=dict(gripR=W(8.8, Y), gripRdir=(-1, 0, 0), gripL=W(1.0, 3.8, 4.6), gripLdir=(0, 0, -1), cut=W(-R, 1.0), cutRadius=R, cutNormal=(0, 1, 0)))
    return [(v, opts)]
