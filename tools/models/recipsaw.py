"""The reciprocating saw: a cordless demolition saw, 32 px = 1 m. Blade and shoe along -x, rubber boot for the left hand, motor,
D-handle with trigger, battery below the handle."""
import numpy as np

from models.powercommon import BLACKGRIP, BODY, M, PAINT, PAINT2, PHASES, PLASTIC, SOFT, STEEL, W, battery, brand, screw, seam, shell, soft_grip, trigger, vents
from models.sawcommon import MAG, settle
from vkit.shape import Vehicle

Y = 4.6
STROKE = (0.0, .55, 1.0, .5)


def blade(v):
    """Bimetal demolition blade with coarse teeth on its lower edge, in four positions of the stroke."""
    def face(c):
        x, y = c.P[:, 0], c.P[:, 1]
        s = M.vnoise(np.stack([x * .4, y * 3, y * 0], 1), .4, 4)
        m = np.array([[226., 224, 214]]) * (.92 + .14 * s)[:, None]
        m = np.where(((y < Y - .34))[:, None], np.array([[150., 154, 162]]) * (.9 + .2 * s)[:, None], m)
        txt = (np.abs(y - Y - .12) < .14) & (x > -6.6) & (x < -3.4) & ((x * 3.1) % 1 < .6)
        return np.where(txt[:, None], np.array([[176., 40, 32]]), m)
    steel = M.STEEL.but(name="recipblade", density=13, pattern=face, grain=.02, mottle=.02, wear=0, edge=.1, reflect="medium")
    tooth = M.STEEL.but(name="reciptooth", color=(186, 190, 198), density=13, wear=0)
    for k, d in enumerate(STROKE):
        g = v.group(PHASES[k], W(-4, Y))
        if k:
            for p in base:
                q = p.copy(p.name + f"c{k}")
                q.c = q.c + np.array([-d, 0, 0])
                g.parts.append(q)
            continue
        g.box(W(-7.2, Y - .5, -.07), W(-.6, Y + .5, .07), steel, name="blade")
        g.beam(W(-7.25, Y + .16, 0), W(-8.2, Y - .16, 0), .14, .62, steel, up=(0, 1, 0), name="bladetip")
        n = 15
        for j in range(n):
            x = -7.75 + j * .42
            g.beam(W(x + .3, Y - .46, 0), W(x, Y - .72, 0), .12 if j % 2 else .17, .2, tooth, up=(0, 1, 0), name="tooth")
        base = g.parts


def saw(g):
    al = MAG.but(name="nose", color=(128, 130, 136), density=8)
    P = PAINT.but(name="shell", density=9)
    # pivoting shoe on its two arms
    s = M.STEEL.but(name="shoe", color=(150, 154, 162), density=8, wear=.05)
    for a, b in (((-2.15, Y - 1.35, -.95), (-1.85, Y + 1.15, -.35)), ((-2.15, Y - 1.35, .35), (-1.85, Y + 1.15, .95)), ((-2.15, Y + .75, -.4), (-1.85, Y + 1.15, .4)), ((-2.15, Y - 1.35, -.4), (-1.85, Y - 1.0, .4))):
        g.box(W(*a), W(*b), s, name="shoe")
    for w in (-.8, .8):
        g.beam(W(-1.95, Y - .95, w), W(.2, Y - .7, w), .2, .5, s, name="shoearm")
    # clamp and front end under a rubber boot
    g.cyl(W(-.85, Y), "x", .62, 1.0, STEEL, sides=12, name="clamp")
    g.cyl(W(-.6, Y), "x", .78, .4, M.ACCENT.but(name="clampring", paint="primary", density=10, wear=0), sides=12, name="clampring")
    shell(g, [(-.3, Y, .8, .85), (.3, Y, 1.15, 1.15), (1.3, Y, 1.25, 1.25)], al, name="nose")
    shell(g, [(.9, Y, 1.3, 1.3), (1.6, Y + .02, 1.5, 1.45), (4.6, Y + .05, 1.45, 1.4), (5.6, Y + .05, 1.75, 1.65)], BLACKGRIP, name="boot")
    for k in range(6):
        g.cyl(W(1.9 + k * .5, Y + .03), "x", 1.6, .2, SOFT, sides=12, name="bootrib")
    g.box(W(5.1, Y - 2.3, -.9), W(5.6, Y - 1.3, .9), BLACKGRIP, name="fingerstop")
    # motor housing
    shell(g, [(5.4, Y + .05, 1.75, 1.65), (6.1, Y + .1, 1.95, 1.8), (9.6, Y + .25, 1.95, 1.8), (10.4, Y + .3, 1.7, 1.6)], P, name="motor")
    g.cyl(W(5.75, Y + .05), "x", 1.84, .3, PLASTIC, sides=16, name="collar")
    for w in (-1, 1):
        brand(g, W(7.7, Y + .35, w * 1.8), (0, 0, w), .085)
        vents(g, W(8.4, Y - .85, w * 1.5), 4, (.4, 0, 0), (.18, .7, .5), (0, 0, w))
        screw(g, W(6.4, Y - .6, w * 1.78), (0, 0, w), .16)
        screw(g, W(9.6, Y + 1.0, w * 1.76), (0, 0, w), .16)
        g.box(W(6.2, Y + 1.0, w * 1.80 - .05), W(9.3, Y + 1.22, w * 1.80 + .05), PAINT2, name="stripe")
    seam(g, [W(6.1, Y + 2.06), W(9.6, Y + 2.21), W(10.4, Y + 2.01)])
    lamp = M.Mat("lamp", (255, 250, 226), grain=0, edge=0, dirt=0, ao=0, glow=120, density=10)
    g.cyl(W(5.5, Y - 1.35, 0), (-1, -.25, 0), .28, .2, lamp, sides=8, name="lamp")
    # handle: upper arm back, upright grip, lower arm to the foot
    g.path([W(10.1, Y + .9), W(12.6, Y + 1.15), W(14.0, Y + .8), W(14.5, Y + .1)], 1.35, P, round_=True, name="yoke")
    soft_grip(g, W(14.45, Y + .25), W(13.9, Y - 2.9), .68, period=.4)
    g.box(W(9.6, Y - 1.5, -1.2), W(11.4, Y + 1.5, 1.2), BODY, name="back")
    g.path([W(10.6, Y - 1.3), W(10.9, Y - 2.6), W(11.6, Y - 3.2)], 1.3, BODY, round_=True, name="strut")
    g.box(W(10.4, Y - 3.9, -1.35), W(15.0, Y - 2.75, 1.35), BODY, name="foot")
    trigger(g, W(13.75, Y - .1), W(13.6, Y - 1.5), .6)
    g.box(W(13.1, Y + .25, -.85), W(13.7, Y + .6, .85), M.ACCENT.but(name="lockoff", density=10, paint="primary", wear=0), name="lockoff")
    battery(g, (10.1, 0, -1.75), (15.5, Y - 3.3, 1.75))


def build():
    v = Vehicle("recipsaw")
    g = v.group("Body", W(7, 4))
    saw(g)
    blade(v)
    settle(v, "trigger", "yoke", "strut")
    opts = dict(density=6, dirt=.14, ground=False, variants={"Chain": PHASES},
                anchors=dict(gripR=W(14.2, Y - 1.2), gripRdir=(0, 1, 0), gripL=W(3.2, Y - .1), gripLdir=(-1, 0, 0), cut=W(-5.0, Y - .6)))
    return [(v, opts)]
