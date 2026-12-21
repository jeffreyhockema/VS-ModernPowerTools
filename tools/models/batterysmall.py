"""The loose 18 V slide-on battery packs, 32 px = 1 m (a fifth chunkier than real): the slim 2 Ah pack (five cells, one layer) here,
the tall 5 Ah pack (ten cells, two layers) in batterylarge.py, and pack() for the flashlight, which stands on either of them.

Front -x (the end that slides in first, with the terminals), the rail on top, the release button and the charge lights at the rear
(+x). One colour for every pack whatever the tool's paint: black case, house-red top, so no paint sheet is baked (base sheet only).
The charge lights are the variant family "Charge": Charge0 (all dark, the default) .. Charge4 (all four lit)."""
import numpy as np

from models.sawcommon import SOFT, W, decal, loft, small, word
from vkit import mats as M
from vkit.shape import Vehicle

CASE = M.PLASTIC_BLACK.but(name="packcase", color=(38, 39, 43), density=12, edge=.2, grain=.04, mottle=.04)
TOP = M.Mat("packred", (186, 30, 27), grain=.02, mottle=.03, edge=.16, reflect="mild", density=12)
RAIL = M.PLASTIC_BLACK.but(name="packrail", color=(30, 31, 34), density=12, edge=.22)
SLOT = M.PLASTIC_BLACK.but(name="packslot", color=(12, 12, 14), edge=0, density=12)
BRASS = M.BRASS.but(name="contact", color=(206, 164, 82), density=16, edge=.1)
FOOT = SOFT.but(name="packfoot", density=12)
LED_ON = M.Mat("packled", (110, 255, 110), grain=0, mottle=0, edge=0, dirt=0, ao=0, glow=200, density=16)
LED_OFF = M.Mat("packledoff", (34, 52, 38), grain=0, mottle=0, edge=.05, dirt=0, density=16)
INK = (226, 226, 220)
CHARGE = ["Charge0", "Charge1", "Charge2", "Charge3", "Charge4"]
HR = .5                                               # height of the slide rail on top


def plan(y, x0, x1, rz, c, w=0.0):
    """Outline of a case seen from above at height y: x0..x1, half width rz, vertical corners cut by c."""
    return [W(x0, y, w - rz + c), W(x0 + c, y, w - rz), W(x1 - c, y, w - rz), W(x1, y, w - rz + c),
            W(x1, y, w + rz - c), W(x1 - c, y, w + rz), W(x0 + c, y, w + rz), W(x0, y, w + rz - c)]


def case(g, x0, x1, rz, levels, mat, name, c=.42):
    """Moulded case stacked from plan() outlines: levels [(y, inset)], bottom to top."""
    rows = [plan(y, x0 + d, x1 - d, rz - d, max(.12, c - d * .6)) for y, d in levels]
    y = [l[0] for l in levels]
    return loft(g, rows, mat, W((x0 + x1) / 2, (y[0] + y[-1]) / 2), closed=True, name=name)


def pack(g, x0, y0, L, H, Wd, cap="2.0AH", split=None, led_off=True):
    """One pack: front x0, bottom y0, length L, height H (with the rail), width Wd. split: height of the black lower case (the
    rest up to the rail is red). led_off: draw the four lights dark in g (else draw them with led_groups()). Returns the light
    positions [(lo, hi)]."""
    x1, rz = x0 + L, Wd / 2
    yt = y0 + H - HR                                  # top of the case, foot of the rail
    ys = y0 + (split if split is not None else (H - HR) * .56)
    if split is not None and split > 1.6:            # the two layers of cells: two mouldings, a parting line between them
        yc = y0 + split * .5
        case(g, x0, x1, rz, [(y0, .2), (y0 + .22, 0), (yc, 0)], CASE, "packcase")
        case(g, x0, x1, rz, [(yc, 0), (ys, 0)], CASE, "packcase")
    else:
        yc = y0 + .22
        case(g, x0, x1, rz, [(y0, .2), (y0 + .22, 0), (ys, 0)], CASE, "packcase")
    case(g, x0, x1, rz, [(ys, 0), (yt - .2, 0), (yt, .2)], TOP, "packtop")
    # slide rail: spine, overhanging lips, terminal slots in front, the catch near the back
    sw = rz - .72
    g.box(W(x0 + .3, yt - .05, -sw), W(x1 - .75, yt + HR - .14, sw), RAIL, name="spine")
    for s in (-1, 1):
        za, zb = sorted((s * (sw - .2), s * (sw + .26)))
        g.box(W(x0 + .3, yt + HR - .16, za), W(x1 - .75, yt + HR, zb), RAIL, name="raillip")
        g.box(W(x0 + .4, yt + .02, s * (sw + .02) - .04), W(x1 - .85, yt + HR - .2, s * (sw + .02) + .04), SLOT, name="railgroove")
    for k, w in enumerate((-.55, 0, .55)):
        g.box(W(x0 + .26, yt + .06, w - .1), W(x0 + 1.5, yt + HR + .012, w + .1), SLOT, name="terminal")
        g.box(W(x0 + .5, yt + .12, w - .04), W(x0 + 1.3, yt + HR - .04, w + .04), BRASS, name="contact")
    g.box(W(x1 - 1.55, yt + HR - .1, -.55), W(x1 - 1.05, yt + HR + .22, .55), TOP.but(name="catch", edge=.25), name="catch")

    # rear: the release button over the lights and the button that shows the charge
    btn = TOP.but(name="release", density=16, pattern=lambda c: np.where((c.P[:, 1] * 4.2) % 1 < .45, .78, 1.08) if abs(c.n[0]) > .5 else np.ones(len(c.P)))
    g.box(W(x1 - .1, yt - .62, -.85), W(x1 + .12, yt - .1, .85), btn, name="release")
    yl = y0 + min(.42, (ys - y0) * .35)
    g.box(W(x1 - .06, yl - .1, -.98), W(x1 + .04, yl + .32, .45), SLOT, name="ledwindow")
    lights = [(W(x1 + .02, yl, -.86 + .34 * k), W(x1 + .1, yl + .22, -.66 + .34 * k)) for k in range(4)]
    if led_off:
        for lo, hi in lights:
            g.box(lo, hi, LED_OFF, name="led")
    g.cyl(W(x1 + .05, yl + .11, .76), "x", .18, .18, M.PLASTIC_GREY.but(name="gaugebtn", density=16), sides=8, name="gaugebtn")

    # sides: grip ribs at the front, rating on the black case, logo on the red top (clear of the bevels at their edges)
    for s in (-1, 1):
        for k in range(4):
            x = x0 + .55 + .26 * k
            g.box(W(x, y0 + .42, s * rz - .06), W(x + .12, ys - .14, s * rz + .07), FOOT.but(name="packrib"), name="packrib")
        yv = (yc + ys) / 2
        a, b = (.45, .72) if s > 0 else (.735, .46)        # read from the ribs at the front on both sides
        decal(g, W(x0 + L * a, yv, s * rz), (0, 0, s), small("18V"), .095, color=INK, lift=.05, name="volts")
        decal(g, W(x0 + L * b, yv - .1, s * rz), (0, 0, s), small(cap), .055, color=(172, 174, 178), lift=.05, name="cap")
        decal(g, W(x0 + L * .5, (ys + yt - .2) / 2, s * rz), (0, 0, s), word("FALX"), .05, color=INK, lift=.05, name="logo")
    # rubber feet
    for x in (x0 + .7, x1 - .7):
        for s in (-1, 1):
            g.box(W(x - .35, y0 - .06, s * (rz - .65) - .3), W(x + .35, y0 + .05, s * (rz - .65) + .3), FOOT, name="foot")
    return lights


def led_groups(v, lights, pivot, names=CHARGE):
    """Root groups names[n] with the first n of the four lights lit."""
    for n, name in enumerate(names):
        g = v.group(name, pivot)
        for k, (lo, hi) in enumerate(lights):
            g.box(lo, hi, LED_ON if k < n else LED_OFF, name="led")


def build_pack(name, L, H, Wd, cap, split=None):
    v = Vehicle(name)
    x0 = 8 - L / 2
    g = v.group("Body", W(8, H / 2))
    lights = pack(g, x0, 0, L, H, Wd, cap, split, led_off=False)
    led_groups(v, lights, W(8, H / 2))
    opts = dict(density=12, dirt=.18, ground=False, variants={"Charge": CHARGE},
                anchors=dict(base=W(8, -.06), gripR=W(8, H * .45), gripRdir=(-1, 0, 0), top=W(8, H)))
    return [(v, opts)]


def build():
    return build_pack("batterysmall", 4.4, 2.5, 3.0, "2.0AH", split=1.02)
