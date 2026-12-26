"""A drone over the real Torshavn and the rest of the Faroe Islands, and effects from the days of the Amiga.

Both only make light. The letters come from the same press as everything else."""
import math
import sys

import numpy as np
from numba import njit

from . import ENGINE

sys.path.insert(0, str(ENGINE / "drone"))
import fly as F                                            # noqa: E402  (engine/drone/fly.py; setup_engine.py makes what it needs)
from fly import Eye, Look, basis, ground, lib, unit        # noqa: E402

from .ctl import IDX, SH, SW                               # noqa: E402
from .kernels import BG, JIT_OPTS, SPARKM                  # noqa: E402

PI, TAU = math.pi, 2 * math.pi
#                sky  grass rock road water wall roof light metal folk aurora fx     wire
MATS = np.array([BG, 0, 1, 8, 2, 4, 5, 3, 4, 12, 14, SPARKM, 2], np.uint8)
PAGE = F.Type(12, 20)                                      # two dots for every sample
lib.blur.argtypes = [F.FP, F.F, F.F]
lib.set_globes.argtypes = [F.FP, F.I, F.F, F.I]


# ---------------------------------------------------------------- time
def fr(x):
    return x - math.floor(x)


def smooth(x):
    x = min(1., max(0., x))
    return x * x * (3 - 2 * x)


def ramp(b, a, c):
    return smooth((b - a) / (c - a)) if c != a else float(b >= a)


def lin(b, a, c):
    return min(1., max(0., (b - a) / (c - a)))


def beat(b, fall=3.2):
    """1 on every beat, dying away; b in bars."""
    return math.exp(-fr(b * 4 + 1e-6) * fall)


def surge(b, k=.45, n=4):
    """Time that rushes on every beat and hangs before the next."""
    f = fr(b * n)
    return b + k * (1 - (1 - f) ** 3 - f) / n


def last(b, hits, fall=9.):
    """The last of these moments (bars), dying away."""
    q = [a for a in hits if a <= b + 1e-6]
    return math.exp(-(b - q[-1]) * fall) if q else 0.


# ---------------------------------------------------------------- the drone
class Spline:
    """Smooth to the second derivative: a drone has weight."""

    def __init__(self, t, v):
        t = self.t = np.asarray(t, float)
        v = self.v = np.asarray(v, float).reshape(len(t), -1)
        n, h = len(t), np.diff(t)
        A, r = np.eye(n), np.zeros_like(v)
        for i in range(1, n - 1):
            A[i, i - 1], A[i, i], A[i, i + 1] = h[i - 1], 2 * (h[i - 1] + h[i]), h[i]
            r[i] = 6 * ((v[i + 1] - v[i]) / h[i] - (v[i] - v[i - 1]) / h[i - 1])
        self.m = np.linalg.solve(A, r)

    def __call__(self, x):
        t, v, m = self.t, self.v, self.m
        if x <= t[0] or x >= t[-1]:
            i, j, k = (0, 1, 0) if x <= t[0] else (-2, -1, -1)
            h = t[j] - t[i]
            d = (v[j] - v[i]) / h - h / 6 * ((2 * m[i] + m[j]) if k == 0 else (-m[i] - 2 * m[j]))
            return v[k] + d * (x - t[k])
        i = int(np.searchsorted(t, x)) - 1
        h = t[i + 1] - t[i]
        a, b = (t[i + 1] - x) / h, (x - t[i]) / h
        return a * v[i] + b * v[i + 1] + ((a ** 3 - a) * m[i] + (b ** 3 - b) * m[i + 1]) * h * h / 6


class Drone:
    """keys: bar, (x, y, z), {to: look there (a place or a function of the bar); fov; roll: extra turns, radians; k: 1 action lens, 0 plain}.

    It leans into its turns by itself. bar: seconds in a bar."""

    def __init__(self, keys, bar=1.79, bank=1., lead=.10, fov=54., k=1., surge=0., g=9.8, soft=.10):
        self.keys = [(q[0], q[1], q[2] if len(q) > 2 else {}) for q in keys]
        self.t = [q[0] for q in self.keys]
        self.p = Spline(self.t, [q[1] for q in self.keys])
        self.bar, self.bank, self.lead, self.fov, self.k, self.su, self.g, self.soft = bar, bank, lead, fov, k, surge, g, soft

    def between(self, b, name, default):
        i = max(0, min(len(self.t) - 2, int(np.searchsorted(self.t, b)) - 1))
        return smooth((b - self.t[i]) / (self.t[i + 1] - self.t[i])), self.keys[i][2].get(name, default), self.keys[i + 1][2].get(name, default)

    def val(self, b, name, default):
        w, a, c = self.between(b, name, default)
        return a * (1 - w) + c * w

    def at(self, b):
        return self.p(surge(b, self.su) if self.su else b)

    def __call__(self, b):
        q, e = surge(b, self.su) if self.su else b, self.soft
        v0, p, v2 = self.p(q - e), self.p(q), self.p(q + e)
        way = self.p(q + self.lead) - self.p(q - self.lead * .3)
        push = (v2 - 2 * p + v0) / (e * self.bar) ** 2
        w, A, B = self.between(b, "to", None)
        aim = lambda T: unit(way) if T is None else unit(np.asarray(T(b) if callable(T) else T, float) - p)
        f = unit(aim(A) * (1 - w) + aim(B) * w)
        up = push * self.bank + np.array([0, self.g, 0])
        up = up - f * (up @ f)
        if np.linalg.norm(up) < .8:
            up = up + np.array([0, 1e-3, 0])
        return Eye(p, R=basis(f, self.val(b, "roll", 0.), up), fov=self.val(b, "fov", self.fov), k=self.val(b, "k", self.k))


# ---------------------------------------------------------------- fireworks, in metres
KIND = dict(peony=0, chrys=1, willow=2, ring=3, crackle=5, mine=6, kamuro=7)


class Sky:
    """bangs: bar, (x, y, z), kind, size, colour, {n, seed, power, src: (x, z), rise}. They climb first, and burst on the bar."""

    def __init__(self, bangs, bar, hues):
        self.b, self.bar, self.hues = [], bar, hues
        for i, q in enumerate(bangs):
            o = {**dict(n=240, power=3.4, src=None, rise=True, seed=11 + 7 * i), **(q[5] if len(q) > 5 else {})}
            c = q[4] if isinstance(q[4], tuple) else (q[4], q[4])
            self.b.append((q[0], q[1], KIND[q[2]], q[3], np.asarray(hues[c[0] % len(hues)], float), np.asarray(hues[c[1] % len(hues)], float), o))

    def __call__(self, b, glow=1.):
        shells, lights = [], []
        for t, p, kind, size, c1, c2, o in self.b:
            age = (b - t) * self.bar
            if age < (-1.6 if o["rise"] and kind != 6 else 0) or age > 4.6:
                continue
            src = o["src"] or (p[0], p[2])
            pale = .25 + .75 * c2
            shells.append([*p, age, kind, size, *c1, *pale, o["n"], o["seed"], o["power"], *src, 0.])
            if 0 <= age < 1.6:
                e = glow * (1.9 * math.exp(-age * 2.6) + .5 * math.exp(-age * 1.1))
                lights.append([*p, *((c1 * .75 + pale * .25) * e), size * 1.25, 0])
        lights.sort(key=lambda v: -sum(v[3:6]))
        return shells, lights[:10]


# ---------------------------------------------------------------- one moment
def night(look, **k):
    """The colours of the song on the town: its glow is the sky, the lamps stay warm."""
    g = np.asarray(look.glow, float)
    base = Look(M=unit((-.45, .55, .55)), MC=tuple(.10 + 2.6 * g + .06), A=tuple(.055 + 1.5 * g), G=tuple(.03 + .6 * g), LAMP=2.4, WIN=3.2, WINP=1., FLOOD=1.6, FOG=.035, F=tuple(.75 * g), Z=tuple(1.35 * g), H=tuple(2.2 * g),
                WAVE=1., REFL=1.15, STARS=0., AU1=(.10, 1., .42), AU2=(.45, .16, .95), SEA=tuple(.16 * g + (.001, .003, .006)), GRASS=1., HOURS=12., MINUTES=0., MISTY=30.)
    return base.but(**k)


class View:
    """What the drone sees at one moment. draw: a function that paints an effect instead."""

    def __init__(self, place="town", eye=None, look=None, prev=None, shells=(), lights=(), lines=(), bend=None, sea=0., reflect=True, detail=1., far=90000., draw=None, over=None, expo=1.8, blur=1., spec=None, globes=None, quads=None, slices=None):
        self.__dict__.update({k: v for k, v in locals().items() if k != "self"})


HERE = [None]


def go(place):
    """Load a world only when it changes."""
    if HERE[0] == place:
        return
    if place == "town":
        F.town()
    elif place:
        F.place(place)
    HERE[0] = place


@njit(**JIT_OPTS)
def page(light, mat, expo, table, rgb, out):
    """Four dots to a sample; whatever shines decides what the sample is made of."""
    for y in range(SH):
        for x in range(SW):
            r = g = b = 0.
            m, n = 99, 0
            for j in range(2):
                for i in range(2):
                    a, c = 2 * y + j, 2 * x + i
                    r, g, b = r + light[a, c, 0], g + light[a, c, 1], b + light[a, c, 2]
                    q = mat[a, c]
                    if q == 11:
                        n += 1
                    if m == 99 or q == 7 or (m == 0 and q != 0):
                        m = q
            if n and m in (0, 10):
                m = 11
            f = .25 * expo
            rgb[y, x, 0], rgb[y, x, 1], rgb[y, x, 2] = r * f, g * f, b * f
            out[y, x] = table[m]


@njit(**JIT_OPTS)
def before(depth, d, out):
    for y in range(SH):
        for x in range(SW):
            out[y, x] = 1 if (depth[2 * y, 2 * x] < d) + (depth[2 * y, 2 * x + 1] < d) + (depth[2 * y + 1, 2 * x] < d) + (depth[2 * y + 1, 2 * x + 1] < d) >= 2 else 0


def shoot(v, typ):
    """The place, and whatever stands in it that is not part of the town. quads: rows of the engine's quads.h, the picture on the screens (or None), light on their sides, how well the water shows them."""
    F.shot(v.eye, v.look, v.spec, v.lights, v.shells, v.lines, (), typ, None, v.reflect, v.sea, v.bend, v.detail, v.far, raw=True, **({} if v.slices is None else dict(slices=v.slices)))
    if v.quads is not None and len(v.quads[0]):
        q, tex, amb, sway = (*v.quads, None, .3, 0.)[:4] if len(v.quads) < 4 else v.quads
        q = np.ascontiguousarray(q, np.float32)
        z = np.zeros((2, 2, 3), np.float32) if tex is None else np.ascontiguousarray(tex, np.float32)
        lib.world_quads(q.ctypes.data_as(F.FP), len(q), z.ctypes.data_as(F.FP), z.shape[1], z.shape[0], amb, sway)


def sound(a):
    """Once in a while one point of the wire is not a number; the glow would make a white block of it."""
    if not np.isfinite(a).all():
        np.nan_to_num(a, copy=False, nan=0., posinf=4., neginf=0.)
    return a


def light(v, rgb, mat, hide=None):
    """Paint one moment into the light the letters are set from. hide: gets a 1 wherever something stands in front of the ball (v.nearer metres away)."""
    PAGE.use()
    if v.draw is not None:
        v.draw()
    else:
        go(v.place)
        g = np.zeros((0, 8), np.float32) if v.globes is None else np.ascontiguousarray(v.globes, np.float32)
        lib.set_globes(g.ctypes.data_as(F.FP), len(g), .80, 14)
        shoot(v, PAGE)
        if hide is not None:
            hide[:] = 0
            if getattr(v, "nearer", 0):
                before(F.depth(), np.float32(v.nearer), hide)
        if v.prev is not None and v.blur:
            lib.blur(F.fp(v.prev.pack(PAGE.w, PAGE.h)), v.blur, 40.)
    sound(F.light())
    if v.over is not None:
        v.over()
    page(F.light(), F.material(), v.expo, MATS, rgb, mat)
    if hide is not None and v.draw is not None:              # a painted scene: what hid the ball in the last flight must not hide it here
        hide[:] = 0
        if getattr(v, "nearer", 0):
            before(F.depth(), np.float32(v.nearer), hide)
