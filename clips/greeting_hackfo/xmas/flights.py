"""The clips with the drone: the real Torshavn, the islands, and what computers did for show when they had sixteen colours."""
import math

import numpy as np

from . import midnight as M
from . import sign as G
from .air import BALL, CHURCH, HOUSES, MOOD, air, chase, cliffs, dive, fall, masts, orbit, paint, path, peaks, pin, planet, plunge, salvo, storm, skim, tint, well
from .ctl import IDX
from .demo import cube, dough, flames, map_roto, pipe, rain, clear, tower, waves
from .drone import Drone, Eye, Sky, View, night, lin, ramp, smooth, surge
from .score import Span, core, ease, ease_out, halt, lasers, lerp, shed, stutter

PI, TAU = math.pi, 2 * math.pi

__all__ = ["computer_hackfo"]


def at(b, *steps):
    return [b + v / 16 for v in steps]


def switched_on(s, b0, b1):
    """A tube warms up: a line, then the picture."""
    q = Span(s, b0, b1)
    u = q.u
    x, y = np.clip(u / .45, 0, 1), np.clip((u - .30) / .70, 0, 1)
    return q.set(SQX=np.maximum(ease_out(x, 3), .004), SQY=np.maximum(ease(y) ** 1.5, .006), CHROMA=6 * (1 - y), EXPO=1 + 1.4 * (1 - y) ** 2)


def bang(s, bar, power=1.):
    """What a drop does to the picture."""
    q = Span(s, bar, min(bar + .5, s.b1))
    q.top(CHROMA=7 * power * np.exp(-q.sec / .20))
    q.mul(EXPO=1 + 1.1 * power * np.exp(-q.sec / .09))       # more of its own light, not white over everything
    return q


def switched_off(s, b0, b1):
    """The same tube, going out: the picture falls into a line, the line into a dot, and it is dark."""
    q = Span(s, b0, b1)
    u = q.u
    y, x = np.clip(u / .34, 0, 1), np.clip((u - .30) / .40, 0, 1)
    return q.set(SQX=np.maximum(1 - ease(x) * .996, .004), SQY=np.maximum((1 - ease_out(y, 2)) ** 1.5, .006), CHROMA=6 * y, EXPO=np.where(u < .72, 1 + 1.6 * y, 0.))


def nudge(s, hits, zoom=.06, chroma=3.):
    """Every one of these hits (bars) knocks the picture."""
    for b in hits:
        q = Span(s, b, min(b + .24, s.b1))
        q.top(CHROMA=chroma * np.exp(-q.sec / .10))
    return s


def closer(s, hits, amount=.10, fall=.10):
    """A factor for the lens: it jumps closer on each of the hits (bars) and lets go again."""
    h = np.asarray(hits, float)

    def f(b):
        a = h[h <= b + 1e-6]
        return 1 - amount * math.exp(-(b - a[-1]) * 4 * s.spb / fall) if len(a) else 1.
    return f


def pumped(eye, f):
    def go(b):
        e = eye(b)
        e.fov = e.fov * f(b)
        return e
    return go


# ==================================================================== Fuck My Computer: a greeting from hack.fo

def hack_sign(s, hits, seat, **o):
    U = 2.52
    cy, pk, wh, vi = (.10, .78, 1.0), (1.1, .08, .50), (.92, 1.0, 1.1), (.72, .56, 1.08)
    rows = [("Happy", 1.40, 52.5, cy, wh, 1.5, 0.), ("new year", 1.04, 33.6, cy, wh, 1., 0.), ("from", .84, 17.8, vi, wh, 1.8, 0.), ("hack.fo", 1.20, -3.4, pk, (1.15, .72, .95), 1., -4.4)]
    lines = [G.Line(*G.typed(t, g), k * U, (y - 33) * U, a, c, x * U) for t, k, y, a, c, g, x in rows]
    lines[3].tints = {4: ((.10, .95, 1.15), (.45, 1.2, 1.25))}
    return G.Sign(s, lines, hits, (14, 103, 78), seat, **(dict(arc=22., flight=(.60, 1.05)) | o))


def crashed(s, b0, b1, blink=4., col=(.55, 1.2, 1.25), size=(.30, .50), **k):
    """Every letter falls off the picture, and on the empty screen the cursor waits."""
    q = shed(s, b0, b1, home=.0001, tall=300.)
    s.rings.pop(); s.ripples.pop()                           # nothing gets up again
    q.set(BGI=1., LBR=0)                                     # the glow of the screen stays, or it would look like a hole in the film
    i0 = q.i0

    def fn(i, C):
        b = float(q.b[i - i0])
        on = b > .75 and (b * blink / 4 * 2) % 1 < .55
        o = dict(copies=[])
        if on:
            x = np.linspace(-.5, .5, 9) * size[0]
            o["strokes"] = np.array([(v, 1.40 - size[1] / 2, 0., v, 1.40 + size[1] / 2, 0.) for v in x]), np.tile(np.array(col, float), (9, 1)), np.full(9, size[0] / 9)
        return o
    q.extra(fn)
    q.set(YAW=0, PITCH=0, DIST=3.5, TY=1.2, ROLL=0, CX=0, CY=0, FOV=1.)
    return q


def globe(at_, r, turn=0., done=1., col=(.06, .95, .72), fat=.32, glow=1.5, ways=12, rings=7, fine=28):
    """The ball as a computer draws it before it has colours: meridians and parallels, as many of them as are `done` (0 to 1)."""
    if done <= 0:
        return np.zeros((0, 14))
    a = np.linspace(0, TAU, fine * 2 + 1)
    out = []
    for j in range(ways):
        w = TAU * (j / ways / 2 + turn)
        q = np.stack([np.sin(a) * math.cos(w), np.cos(a), np.sin(a) * math.sin(w)], 1)
        out.append((q[:-1], q[1:]))
    for j in range(rings):
        v = PI * (j + 1) / (rings + 1)
        q = np.stack([math.sin(v) * np.cos(a), np.full(len(a), math.cos(v)), math.sin(v) * np.sin(a)], 1)
        out.append((q[:-1], q[1:]))
    p, q = (np.concatenate(v) * r + np.asarray(at_, float) for v in zip(*out))
    n = len(p)
    keep = np.arange(n) < done * n
    c = np.tile(np.asarray(col, float), (n, 1))
    rows = np.concatenate([p, q, c, c, np.full((n, 1), fat), np.full((n, 1), glow)], 1)[keep]
    rope = np.array([[at_[0], at_[1] + r, at_[2], at_[0], at_[1] + r * 6, at_[2], *col, *col, fat, glow]])
    return np.concatenate([rows, rope])


def quay(s, b0, b1, seed=9, kind="fan", power=3.2, every=.5, way=1, r=25., at_=(2., 44., 70.), **k):
    """The whole town is out on the quay, and the ball hangs over the harbour."""
    o = dict(mood="disco", ball=dict(at=at_, r=r), dots=9, bangs=salvo(s, b0, b1, every, where=(0, 270, -200), spread=(190, 30, 60), size=110, power=power, seed=seed), CROWD=1., ARMS=.85, JUMP=1.) | k
    hits = [v / 4 for v in s.kicks if b0 <= v / 4 < b1]
    c = np.asarray(at_)
    air(s, b0, b1, pumped(lambda b: Eye((-44 * way + 3 * way * (b - b0), 7., 122.), to=(c[0], c[1] - 6, c[2]), fov=46), closer(s, hits, .06)), **o)
    if kind:
        lasers(s, b0, b1, kind)
    return s


def first_hackfo(s):
    """A computer is switched on. It draws a town, line by line; then somebody turns the colours on, and it shows everything it can do, until it is too much for it.
    In the end the lamps of the town write a greeting."""
    a = s.b0 - .01
    # 55: on. The machine draws the church
    air(s, a, 56.5, orbit(55, 56.5, CHURCH, (25., 15.), (13., 36.), -.12, .50, fov=(47., 50.), aim=4., su=.6), mood="wire", look=lambda b, i: dict(WX=CHURCH[0], WZ=CHURCH[2], WBAND=2 + 700 * lin(b, 55.02, 56.1) ** 2.2), expo=2.2, kick=.03)
    switched_on(s, 55, 55.14); Span(s, a, 55).set(EXPO=0)
    air(s, 56.5, 57.5, well(56.5, 57.5, (8., 7., 20.), (8., 7., 20.), turns=.45), mood="wire", expo=2.2)
    air(s, 57.5, 59, planet(57.5, 59, (-10., 46., -10.), turns=.6, fov=(74., 102.), su=.8), mood="wire", reflect=False, expo=2.2)
    # 59: what computers did for show
    dough(s, 59, 61, size=(.27, .34))
    tower(s, 61, 62, half=.25)
    waves(s, 62, 63)
    pipe(s, 63, 64, hero=False, speed=9.); switched_off(s, 63.75, 64)
    # 64: colour. After the ball, over the harbour and the roofs
    e, c = chase(s, 64, [(-.6, (-95, 1, 235)), (0, (-60, 1, 190)), (.6, (-10, 1, 128)), (1.15, (40, 6, 80)), (1.6, (34, 20, 20)), (2.1, (-10, 24, -60)), (2.6, (-60, 26, -120))])
    beats = [64 + j / 4 for j in range(28)]
    air(s, 64, 66, pumped(e, closer(s, beats, .05)), ball=c, dots=7, bangs=salvo(s, 64, 66, .5, where=(20, 200, -200), size=110, power=3.4)); bang(s, 64)
    air(s, 66, 67, pumped(orbit(66, 67, CHURCH, (30., 21.), (24., 40.), -.06, .30, fov=(46., 48.), aim=6., su=.5), closer(s, beats, .04)), mood="disco", ball=dict(at=(CHURCH[0] + 6, 60., CHURCH[2] - 10), r=10), dots=8, look=lambda b, i: dict(FLOOD=.30))
    e, f = storm(s, 67, 69); air(s, 67, 69, pumped(e, closer(s, beats, .04)), bangs=f)
    air(s, 69, 71, plunge(69, 71, (18., 60., 46.)), mood="map", ball=dict(at=(18, 60, 46), r=13), dots=5, bangs=salvo(s, 69, 69.8, .25, where=(-20, 120, 30), spread=(260, 30, 260), size=70, seed=4, power=3.2))
    # 71: four stabs, four places
    where = [(18., 60., 46.), (-77.5, 62., -115.), (40., 40., 120.), (18., 60., 46.)]
    looks_ = [((30., 26.), (50., 54.), .0, .10, 48.), ((34., 28.), (58., 62.), .55, .45, 48.), ((30., 25.), (22., 26.), .02, -.06, 48.), ((24., 19.), (84., 88.), .3, .5, 56.)]
    for j in range(4):
        r, y, a0, a1, fov = looks_[j]
        air(s, 71 + j / 4, 71.25 + j / 4, orbit(71 + j / 4, 71.25 + j / 4, where[j], r, y, a0, a1, fov=fov), mood="disco", ball=dict(at=where[j], r=13), dots=9)
    nudge(s, at(71, 0, 2, 4, 6, 8, 10, 12, 14))
    # 72: broken rhythm: the machine shows what it can do
    pipe(s, 72, 73.5)
    g = orbit(73.5, 75, CHURCH, (30., 19.), (24., 36.), -.06, .55, fov=(42., 44.), aim=2.)
    cube(s, 73.5, 75, lambda b, i: View("town", g(b), night(s.look, **MOOD["wire"]), reflect=False))
    map_roto(s, 75, 76.5)
    flames(s, 76.5, 78, h=(.42, .80))
    nudge(s, [b + v / 16 for b in range(72, 78) for v in (0, 2, 4, 6, 8, 10, 14)], chroma=2.)
    # 78: too much. It crashes
    crashed(s, 78, 79.375)
    air(s, 79.375, 80, lambda b: Eye((-44 + 3 * (b - 80), 7., 122.), to=(2, 38, 70), fov=46), mood="wire", look=lambda b, i: dict(WX=-44, WZ=122, WBAND=20 + 900 * lin(b, 79.375, 79.9) ** 2), expo=2.2,
        lines=lambda b, i: globe((2., 44., 70.), 25., .25 * (b - 80), lin(b, 79.36, 79.8)))
    # 80: the whole town is out
    quay(s, 80, 82); bang(s, 80)
    # 82: the lamps of the town rise and write, a letter on every hit
    H = at(82, 0, 2, 4, 7, 10) + at(83, 0, 2, 4, 7, 10, 11, 12) + at(84, 0, 2, 4, 7) + at(85, 0, 2, 4, 7, 10, 11, 12)
    seat = np.array([14., 9., 196.])
    sign = hack_sign(s, H, seat)
    kick = closer(s, H, .035, .08)

    def eye(b):
        w = float(np.mean([np.interp(b + d, [82, 83, 84, 85, 86, 87, 88, 89.1], [-.62, -.16, .46, .20, .0, -.05, .04, .0]) for d in np.linspace(-.35, .35, 9)]))
        r = 118 + 6 * math.sin((b - 82) * .9)
        p = np.array([14., 0., 78.]) + np.array([math.sin(w) * r, 9. + 3 * abs(w), math.cos(w) * r])
        return Eye(p, to=(14, 83, 78), fov=33 * kick(b), k=.3, roll=-.16 * w)
    jump = [((j,), 87 + j / 4, 9., .10) for j in range(4)] + [((0, 1, 2, 3), 88., 12., .12)]
    air(s, 82, s.b1, eye, sign=lambda b, i: G.all_of(sign(b, i, jump=jump), sign.cursor(b, start=81.9)), lines=lambda b, i: sign.trails(b), expo=1.7, kick=.0,
        bangs=salvo(s, 82, 86, .5, where=(14, 640, -60), spread=(210, 50, 40), size=150, power=3.4, seed=10) + salvo(s, 86, 88, .25, where=(14, 650, -60), spread=(230, 50, 40), size=160, power=3.6, seed=11) + salvo(s, 88, 88.2, .04, where=(14, 650, -60), spread=(260, 60, 40), size=190, power=4., seed=12),
        CROWD=1., ARMS=.85, JUMP=1.)
    Span(s, 84.75, s.b1).set(ARMS=.66)                       # the sparklers go down before the words come within their reach
    bang(s, 88, .5)



from .hackfo import computer_hackfo                        # noqa: E402  (it needs what stands above)
