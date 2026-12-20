"""Spares: a spool of trimmer line and the brush cutter's loose three-tooth knife. Plain items, no colour variants."""
import math

import numpy as np

from models import brushcutter as B
from models import shaftcommon as S
from models.shaftcommon import Head
from vkit import mats as M
from vkit.shape import Vehicle


# ------------------------------------------------------------------ the spool, standing on its rim
def trimmerline():
    """Reel about 10 px across, standing on its rim with the axle along z; the loose end hangs in a wide curl to the front."""
    v = Vehicle("trimmerline")
    g = v.group("Spool", (8, 5, 8))
    c = np.array([8.8, 5.0, 8.0])
    R, hw = 4.6, 1.75                                # flange radius, half width
    black = S.BLACK.but(name="reel", color=(50, 51, 56), density=7, edge=.18)

    def wound(q):
        """Turns of line side by side, crossing over here and there."""
        z = q.P[:, 2] - c[2]
        a = np.arctan2(q.P[:, 1] - c[1], q.P[:, 0] - c[0])
        t = (z + .10 * np.sin(a * 2 + 1)) / .30
        k = t % 1
        tone = .90 + .12 * np.sin(np.floor(t) * 2.4)
        return np.where(k < .22, .58, np.where((k > .45) & (k < .75), 1.18, 1.0)) * tone
    line = S.LINE.but(name="wound", density=10, pattern=wound, edge=.0, grain=.03)
    g.cyl(c, "z", 3.55, 2 * hw - .3, line, caps=False, sides=20, name="line")

    for s in (-1, 1):
        z = c[2] + s * hw
        holes = 5

        def web(q, s=s):
            x, y = q.P[:, 0] - c[0], q.P[:, 1] - c[1]
            r = np.hypot(x, y)
            return np.where((r > 3.95) & (r < 4.12), 1.5, 1.0) * np.where((r > 1.75) & (r < 1.95), .65, 1.0)
        g.ring((c[0], c[1], z), "z", R, 1.75, .34, black, cap=black.but(pattern=web, edge=.08), sides=20, name="flange")
        g.ring((c[0], c[1], z + s * .06), "z", R + .04, .34, .44, black, sides=20, name="rim")
        g.ring((c[0], c[1], z + s * .03), "z", 1.75, .75, .42, black, sides=10, name="hub")
        g.radial((c[0], c[1], z), "z", holes, lambda h: h.beam((c[0], c[1] + 1.3, z), (c[0], c[1] + 3.2, z), .95, .30, black, up=(0, 0, 1), name="spoke"), start=18)
    g.ring(c, "z", 1.25, .22, 2 * hw + .1, M.PLASTIC_GREY, sides=10, name="core")
    # the sector label
    lab = np.full((13, 37, 3), S._Y, float)
    lab[0, :] = lab[-1, :] = lab[:, 0] = lab[:, -1] = S._K
    tx = M.text_mask("LINE 2.7")
    lab[4:9, 3:3 + tx.shape[1]][tx] = S._K
    p0 = c + np.array([0, 2.85, hw + .17])
    S.decal(g, lab, p0, (1, 0, 0), (0, -1, 0), .105, S.LABEL, lift=.05, name="gauge")
    S.decal(g, lab, c + np.array([0, 2.85, -hw - .17]), (-1, 0, 0), (0, -1, 0), .105, S.LABEL, lift=.05, name="gauge")
    # the loose end: leaves the drum at the top front, sweeps down and curls up on the ground
    pts = []
    for t in (0, .1, .2):
        b = math.radians(95 + 150 * t)
        pts.append(c + [3.62 * math.cos(b) - .1, 3.62 * math.sin(b), .3 + .9 * t])
    tail = [(5.35, 7.6, .55), (4.35, 6.2, .8), (3.75, 4.5, 1.1), (3.35, 2.6, 1.5), (2.75, 1.0, 2.0), (1.6, .28, 2.5), (.3, .2, 2.5), (-.5, .22, 1.7), (-.6, .24, .7), (.1, .27, -.1), (1.1, .3, -.2), (1.9, .34, .45), (2.0, .62, 1.3), (1.4, 1.0, 1.9), (.5, 1.5, 2.1)]
    pts += [np.array([x, y, 8 + w]) for x, y, w in tail]
    S.bent(g, pts, .34, S.LINE.but(edge=.22), name="tail")
    # notch clips that hold the end on the flange
    for a in (205, 335):
        r = math.radians(a)
        d = np.array([math.cos(r), math.sin(r), 0])
        g.beam(c + d * (R - .1) + [0, 0, hw], c + d * (R + .22) + [0, 0, hw], .9, .5, black, up=(0, 0, 1), name="clip")
    return v, dict(ground=True, dirt=.08, density=5)


def cutterblade():
    """The brush cutter's knife as it comes out of the box: same size and steel, lying flat, its bore open."""
    v = Vehicle("cutterblade")
    B.blade_parts(Head((8, .3, 8), tilt=0), v.group("Blade", (8, .3, 8)), bore=.75)
    return v, dict(ground=True, dirt=.08, density=6)


def build():
    return [trimmerline(), cutterblade()]
