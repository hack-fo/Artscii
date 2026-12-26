"""Effects from the days of the Amiga and of the first ASCII demos. Every one paints a single clear thing as light; the letters come from the same press as everything else."""
import ctypes as ct
import math

import numpy as np

from . import drone as D
from .air import air, paint, path, salvo, tint
from .drone import F, beat, fr, lin, smooth, surge
from .score import lerp

PI, TAU = math.pi, 2 * math.pi
L, f_, i_, fp = D.lib, ct.c_float, ct.c_int, F.fp
P_ = F.FP
for name, types in dict(demo_clear=[P_, P_], demo_copper=[P_, i_, f_, f_], demo_plasma=[f_, P_, i_, f_, f_, f_, f_], demo_roto=[P_, i_, i_] + [f_] * 7, demo_rings=[f_] * 5 + [P_, P_, f_], demo_tunnel=[f_] * 4 + [P_, i_, f_, f_, i_] + [f_] * 4, demo_fire=[f_] * 4, demo_grid=[f_] * 3 + [P_] + [f_] * 3,
                        demo_donut=[P_] + [f_] * 4 + [P_, i_] + [f_] * 5, demo_fractal=[ct.c_double] * 3 + [f_, i_, P_, i_] + [f_] * 6, demo_tower=[f_] * 9, demo_rain=[f_, P_, f_, f_, i_, i_, f_], demo_box=[P_, i_, i_, P_] + [f_] * 4 + [P_, f_], demo_dim=[f_], canvas=[i_, i_], demo_kefrens=[f_, P_, i_, f_, f_, f_], demo_boing=[f_] * 5 + [P_, P_] + [f_] * 3).items():
    getattr(L, name).argtypes = types
BLACK, WHITE = (0., 0., 0.), (1., 1.05, 1.1)


def vivid(s, n=6):
    """The colours of the song that are colours: white turns into grey as soon as it is dark."""
    c = [np.asarray(h, float) for h in s.look.hues]
    c = [h for h in c if max(h) - min(h) > .45]
    return [c[i % len(c)] for i in range(n)]


# ---------------------------------------------------------------- brushes
def clear(top=BLACK, foot=BLACK):
    t = D.PAGE.use()
    L.canvas(t.w, t.h)
    F.KEEP_NOW.clear()
    L.demo_clear(fp(np.asarray(top, np.float32)), fp(np.asarray(foot, np.float32)))
    return t


def pal(cols):
    return np.asarray(cols, np.float32)[:, :3].copy()


def spin(a, b, c=0.):
    """Turned about the upright, tipped, rolled."""
    ca, sa, cb, sb, cc, sc = math.cos(a), math.sin(a), math.cos(b), math.sin(b), math.cos(c), math.sin(c)
    return (np.array([[cc, -sc, 0], [sc, cc, 0], [0, 0, 1]]) @ np.array([[1, 0, 0], [0, cb, -sb], [0, sb, cb]]) @ np.array([[ca, 0, sa], [0, 1, 0], [-sa, 0, ca]])).astype(np.float32)


def rain(t, col=(.02, .50, .30), gain=.7, speed=26., dens=.75):
    L.demo_rain(t, fp(np.asarray(col, np.float32)), gain, speed, 6, 10, dens)


def donut(R, cols, x=.5, y=.5, size=.30, fat=.46, ph=0., seg=8., ring=2., gain=1.15, amb=.10):
    p = pal(cols)
    L.demo_donut(fp(R), x, y, size, fat, fp(p), len(p), ph, seg, ring, gain, amb)


def tunnel(t, cols, at=(.5, .5), turn=0., seg=16, ring=4., square=False, dark=.16, gain=1.3, bend=(0., 0.)):
    p = pal(cols)
    L.demo_tunnel(t, *at, turn, fp(p), len(p), seg, ring, int(square), dark, gain, *bend)


def plasma(t, cols, scale=5., cyc=0., steps=0., gain=1.):
    p = pal(cols)
    L.demo_plasma(t, fp(p), len(p), scale, cyc, steps, gain)


def fractal(at, span, cols, rot=0., most=220, shift=0., bands=.045, gain=1.15, julia=None):
    p = pal(cols)
    c = julia or (0., 0.)
    L.demo_fractal(at[0], at[1], span, rot, most, fp(p), len(p), shift, bands, gain, float(julia is not None), *c)


def coppers(rows, tilt=0., alpha=1.):
    b = np.asarray(rows, np.float32).reshape(-1, 6)
    L.demo_copper(fp(b), len(b), tilt, alpha)


def bars(t, cols, y=.5, amp=.36, n=None, half=.030, gap=.42, shine=.6):
    n = n or len(cols)
    q = []
    for i in range(n):
        a = t - i * gap
        q.append((math.cos(a), [y + amp * math.sin(a), half * (1 + .25 * math.cos(a)), *cols[i % len(cols)], shine]))
    return [v for _, v in sorted(q, key=lambda v: v[0])]


def roto(tex, ang, zoom, at=(.5, .5), gain=1., bend=0., t=0.):
    L.demo_roto(fp(tex), tex.shape[1], tex.shape[0], *at, ang, zoom, gain, bend, t)


def box(tex, R, x=.5, y=.5, size=.27, gain=1., edge=WHITE, ew=.05):
    L.demo_box(fp(tex), tex.shape[1], tex.shape[0], fp(R), x, y, size, gain, fp(np.asarray(edge, np.float32)), ew)


# ---------------------------------------------------------------- pictures to put on things
SMALL = F.Type(12, 20, sx=3, sy=5)
KEPT = {}


def screen(v, expo=1., typ=None):
    """A view of the drone as a picture, to be put on something else."""
    typ = typ or SMALL
    typ.use()
    D.go(v.place)
    g = np.zeros((0, 8), np.float32) if v.globes is None else np.ascontiguousarray(v.globes, np.float32)
    D.lib.set_globes(g.ctypes.data_as(F.FP), len(g), .80, 14)
    D.shoot(v, typ)
    return np.minimum(F.light().copy() * expo, 3.)


def chart(look, half=900., n=1024):
    """The town from straight above as one big square picture."""
    key = (half, n)
    if key not in KEPT:
        t = F.Type(12, 20)
        t.w = t.h = n
        t.use()
        D.go("town")
        h = half / math.tan(math.radians(8))
        D.lib.set_globes(F.fp(np.zeros(8, np.float32)), 0, 0., 14)          # the map is painted once and kept: no lamps of the scene before in it
        a = F.shot(D.Eye((0., h, -60.), pitch=-PI / 2 + 1e-4, yaw=0., fov=8., k=0.), look, typ=t, raw=True, detail=2., reflect=False, far_=90000.)
        KEPT[key] = np.minimum(a.copy(), 3.)
        D.PAGE.use()
        F.Type.now = None
    return KEPT[key]


# ---------------------------------------------------------------- scenes
def dough(s, b0, b1, back="rain", size=(.27, .27), y=.47, turns=1., **k):
    """The spinning doughnut every ASCII artist starts with, as big as the screen."""
    hue = vivid(s)

    def draw(b, i):
        u, w = lin(b, b0, b1), surge(b, .8)
        clear(np.asarray(s.look.glow) * 1.2, np.asarray(s.look.glow) * 2.2)
        if back == "rain":
            rain(float(s.t[i]), gain=.55)
        elif back == "bars":
            coppers(bars(w * TAU * .5, [tuple(np.asarray(c) * .45) for c in hue[:5]], amp=.42, half=.034))
        pulse = 1 + .10 * float(s.Kslow[i])
        donut(spin(w * TAU * .25 * turns, .9 + w * TAU * .37 * turns, .3 * math.sin(w * 2.1)), hue[:5], .5, y, lerp(*size, smooth(u)) * pulse, ph=-w * 1.5, gain=1.1 + .35 * float(s.K[i]))
    return paint(s, b0, b1, draw, **k)


def pipe(s, b0, b1, square=False, hero=True, speed=5., seg=16, **k):
    """Down a chequered pipe, faster on every beat."""
    hue = vivid(s)
    k = dict(expo=.62) | k

    def draw(b, i):
        w = surge(b, .9)
        clear()
        a = b * 1.7
        tunnel(w * speed, hue, (.5 + .13 * math.sin(a), .5 + .07 * math.cos(a * 1.3)), .16 * w + .04 * math.sin(b * 2), seg, 3.6, square, .10, 1.15 + .35 * float(s.K[i]), (1.8 * math.sin(a * .7), 1.8 * math.cos(a * .9)))
    return paint(s, b0, b1, draw, hero=hero, **k)


def map_roto(s, b0, b1, zoom=(1.6, .75), turns=.4, live=None, **k):
    """The town from above, turned and zoomed, for ever."""
    from .air import MOOD, night

    def draw(b, i):
        tex = chart(night(s.look, **{**MOOD["map"], "LAMP": 6., "CALM": 1.2})) if live is None else screen(live(b, i), 1.2)
        t = D.PAGE.use()
        L.canvas(t.w, t.h)
        w = surge(b, .9)
        u = (w - b0) / (b1 - b0)
        z = lerp(*zoom, .5 - .5 * math.cos(PI * 2 * u)) * (1 + .10 * float(s.Kslow[i]))
        roto(tex, TAU * turns * u + .35 * math.sin(w * PI), z * (1. if live is None else 2.), (.5 + .10 * math.sin(w), .5 + .10 * math.cos(w * .8)), 1.5 + .5 * float(s.S[i]), 0., w)
    return paint(s, b0, b1, draw, **k)


def tower(s, b0, b1, half=.23, **k):
    """A tower of the town's own houses, wrung on every beat."""
    k = dict(expo=.80) | k

    def draw(b, i):
        w = surge(b, .9)
        clear(np.asarray(s.look.glow) * 1.0, np.asarray(s.look.glow) * 2.6)
        rain(float(s.t[i]), col=tuple(np.asarray(s.look.hues[1]) * .30), gain=.5, speed=-0. + 18.)
        L.demo_tower(w * 2.6, .5, half * (1 + .08 * float(s.Kslow[i])), 1.3 + 1.1 * math.sin(w * PI * .5), 2.2 * math.sin(w * PI * .25 + .4), -w * 2.5, .07, 1.1 + 1.3 * float(s.K[i]), 3.)
    return paint(s, b0, b1, draw, **k)


def flames(s, b0, b1, h=(.50, .72), hero=True, cols=None, glow=(2.0, 2.6), **k):
    """The fire every text screen has burned at some time."""
    k = dict(expo=.80) | k

    def draw(b, i):
        clear(np.asarray(s.look.glow) * glow[0], np.asarray(s.look.glow) * glow[1])
        L.demo_fire(float(s.t[i]) * 1.25, lerp(*h, lin(b, b0, b1)) * (.86 + .28 * float(s.Kslow[i])), 1.35, 1.)
    return paint(s, b0, b1, draw, hero=hero, **k)


SPOTS = dict(seahorse=(-.743643887037151, .13182590420533), spiral=(-.761574, -.0847596), mini=(-1.7685736562, .0009642968), dragon=(-.8, .156))


def deep(s, b0, b1, spot="seahorse", span=(2.6, 2e-5), turns=.5, most=420, **k):
    """Into the Mandelbrot set, twice as deep on every beat or so."""
    def draw(b, i):
        w = surge(b, .7)
        u = (w - b0) / (b1 - b0)
        clear()
        fractal(SPOTS[spot], math.exp(lerp(math.log(span[0]), math.log(span[1]), u)), [s.look.hues[j % len(s.look.hues)] for j in (4, 0, 3, 1, 2, 5)], TAU * turns * u, int(lerp(120, most, u)), shift=w * .5, gain=1.05 + .4 * float(s.K[i]))
    return paint(s, b0, b1, draw, **k)


def cube(s, b0, b1, live, size=(.27, .31), back="rain", turns=1., **k):
    """The flight goes on, on every side of a spinning cube. live: bar, frame -> drone.View"""
    hue = s.look.hues

    def draw(b, i):
        tex = screen(live(b, i), 2.6)
        w = surge(b, .8)
        clear(np.asarray(s.look.glow), np.asarray(s.look.glow) * 2.)
        if back == "rain":
            rain(float(s.t[i]), col=tuple(np.asarray(hue[0]) * .30), gain=.6, speed=22.)
        elif back == "bars":
            coppers(bars(w * TAU * .5, [tuple(np.asarray(c) * .40) for c in hue[:5]], amp=.42, half=.034))
        box(tex, spin(w * TAU * .25 * turns, .45 + .35 * math.sin(w * 1.9), .18 * math.sin(w * 1.3)), .5, .47, lerp(*size, smooth(lin(b, b0, b1))) * (1 + .09 * float(s.Kslow[i])), 1.15, tuple(np.asarray(tint(s, int(b * 4))) * 1.3), .06)
    return paint(s, b0, b1, draw, **k)


def waves(s, b0, b1, hero=True, scale=5., gain=.62, **k):
    """Plasma, the oldest of them all, with the ball in front."""
    v = vivid(s)
    k = dict(expo=1.1) | k

    def draw(b, i):
        w = surge(b, .9)
        clear()
        plasma(w * 6., [v[0], np.zeros(3), v[1], np.zeros(3), v[2], np.zeros(3)], scale, w * .5, 0., gain * (1 + .4 * float(s.K[i])))
    return paint(s, b0, b1, draw, hero=hero, **k)


def moire(s, b0, b1, hero=False, **k):
    """Two sets of rings that lie over one another."""
    def draw(b, i):
        w = surge(b, .9)
        clear()
        a, c = tint(s, 4), tint(s, int(b * 2))
        L.demo_rings(.5 + .22 * math.sin(w * 2.3), .5 + .16 * math.cos(w * 1.9), .5 - .22 * math.sin(w * 1.7), .5 - .16 * math.cos(w * 2.6), 26., fp(np.asarray(a * .06, np.float32)), fp(np.asarray(c * .95, np.float32)), w * 1.0)
    return paint(s, b0, b1, draw, hero=hero, **k)
