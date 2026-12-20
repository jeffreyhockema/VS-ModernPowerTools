"""Spare mower blade: 21 inch bar blade (16 px), centre hole with two drive holes, sharpened leading edges, lifted wing tips."""
import numpy as np

from vkit import mats as M
from vkit.shape import Vehicle, v3

L, W, T, Y = 8.2, 1.15, .22, 2.2                      # half length, half width, half thickness, height of the bar


def build():
    v = Vehicle("mowerblade")
    g = v.group("Blade", (8, Y, 8))

    def holes(q):
        x, z = q.P[:, 0] - 8, q.P[:, 2] - 8
        return ~((np.hypot(x, z) < .52) | (np.hypot(np.abs(x) - 1.35, z) < .30))

    def bar(q):
        """Milled steel: brushed along the bar, worn black paint in the middle, a ring where the bolt clamps."""
        x, z = q.P[:, 0] - 8, q.P[:, 2] - 8
        r = np.hypot(x, z)
        m = 1 + .16 * (M.vnoise(q.P * [.10, 1, 1], .22, 5) - .5)
        col = np.full((len(x), 3), np.nan)
        worn = np.abs(x) + 2.2 * (M.fbm(q.P, 1.4, 9) - .5) < 3.9
        col[worn] = (54, 56, 61)
        ring = (r > .60) & (r < 1.12)
        col[ring] = (142, 145, 151)
        return np.where(ring, .9 + .2 * ((r * 5) % 1 < .5), m), col
    steel = M.STEEL.but(name="blade", color=(150, 154, 161), density=9, pattern=bar, alpha=holes, edge=.12, wear=0, seamless=True)
    plain = steel.but(name="bladeend", alpha=None, edge=.16)
    edge = M.STEEL.but(name="ground", color=(222, 226, 232), density=9, grain=.03, edge=.10, wear=0, reflect="strong",
                       pattern=lambda q: np.where((q.P[:, 0] * 2.2 + q.P[:, 2] * .8) % 1 < .3, .93, 1.02))
    inner = M.DARKMETAL.but(name="hole", density=9)
    # flat bar: the drilled middle, then the plain arms
    g.box((8 - 2.6, Y - T, 8 - W), (8 + 2.6, Y + T, 8 + W), steel, name="middle", skip=("east", "west"))
    for c, r, n in ((0, .50, 10), (-1.35, .29, 8), (1.35, .29, 8)):            # walls of the holes
        g.ring((8 + c, Y, 8), "y", r + .16, .14, 2 * T - .04, inner, sides=n, name="holewall")

    def arm(h):
        # outer bar, narrower where the ground edge starts
        h.box((8 + 2.55, Y - T + .004, 8 - W), (8 + 4.1, Y + T - .004, 8 + W), plain, name="arm")
        h.box((8 + 4.0, Y - T + .008, 8 - W + .55), (8 + L, Y + T - .008, 8 + W), plain, name="arm")
        # ground cutting edge on the leading side: slopes down to the lower face
        h.beam((8 + 4.05, Y - .02, 8 - W + .30), (8 + L - .02, Y - .02, 8 - W + .30), .74, .13, edge, up=(0, 1, -.62), name="cut")
        h.box((8 + 3.8, Y - T + .012, 8 - W + .02), (8 + 4.2, Y + T - .012, 8 - W + .75), plain.but(edge=0), rot_=(0, 24, 0), name="runout")
        # wing on the trailing side, bent up in three steps
        P = [(W - .25, 0.0), (W + .22, .16), (W + .62, .62), (W + .82, 1.22)]
        for k, (a, b) in enumerate(zip(P[:-1], P[1:])):
            x0 = 8 + 4.5 + (0, .22, .3)[k]
            n = v3((0, b[0] - a[0], -(b[1] - a[1])))
            h.beam(((x0 + 8 + L) / 2, Y + a[1], 8 + a[0]), ((x0 + 8 + L) / 2, Y + b[1], 8 + b[0]), 8 + L - x0 - .01 * k, 2 * T - .05, plain, up=n, name="wing", ext=.05)
    g.radial((8, Y, 8), "y", 2, arm)
    return [(v, dict(density=9, dirt=.0, ground=False, anchors=None))]
