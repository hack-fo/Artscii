"""New Year's Eve, scene by scene: shells on the drums, a clock that strikes on the drop, corks, a toast, a rocket through the streets."""
import math

import numpy as np

from . import newyear as Y
from .kernels import OY
from .score import *          # noqa: F401,F403
from .score import PI, TAU, Span, _r

KIND = dict(peony=Y.PEONY, willow=Y.WILLOW, ring=Y.RING, palm=Y.PALM, crackle=Y.CRACKLE, star=Y.STARRY, fan=Y.FAN, heart=Y.HEART)
STARS = dict(peony=190, willow=135, ring=150, palm=26, crackle=150, star=110, fan=60, heart=100)
BLOCK = 1.35                                                 # from one street to the next (newyear.town)


def around(yaw, x, z):
    """From left-right and near-far as the camera sees them to places in the room."""
    c, s = np.cos(yaw), np.sin(yaw)
    return c * x - s * z, s * x + c * z


def full(s, haze=.40, tint=(.30, .95, 1.75), sat=1.15):
    """For a whole film: there is colour in the sky up to the very edge of the picture, letters that grow big stand on clean black,
    and what loses its colour turns to ice, never to grey."""
    for C in (s.C, s.base):
        C[:, [IDX[n] for n in ("HAZE", "CLEAN", "SAT", "TINTR", "TINTG", "TINTB")]] = (haze, 1., sat, *tint)
    return s


# ==================================================================== the sky

def shell(s, bar, x, y, z=-4., kind="peony", c=0, c2=None, size=1.8, n=None, power=1., climb=True):
    """One firework that opens on `bar`. x: left-right as the camera sees it at that moment; climb: a comet leads up to it."""
    if not hasattr(s, "sky"):
        s.sky = []
        ix, iz, iy, sc = (IDX[k] for k in ("TOWNX", "TOWNZ", "YAW", "TOWNS"))

        def fn(i, C):
            rows, t = [], s.t[i]
            for m, (bar, x, y, z, kind, c, c2, size, n, power, climb) in enumerate(s.sky):
                age = t - bar * 4 * s.spb
                if age > 3.9 or age < (-.85 if climb else 0):
                    continue
                f = min(max(s.frame(bar), 0), s.n - 1)
                X, Z = around(s.C[f, iy], x, z)
                L, _ = around(s.C[f, iy], x * .55, z)
                if C[sc] == 1:                               # it hangs over the houses it was fired from
                    X, Z = X - (C[ix] - s.C[f, ix]), Z - (C[iz] - s.C[f, iz])
                rows.append((X, y, Z, age, KIND[kind], c, c if c2 is None else c2, size, m * 1.37 + 1, n or STARS[kind], power, L))
            return dict(works=np.array(rows, np.float32)) if rows else None
        s.extras.append((0, s.n, fn))
    if kind in ("willow", "palm"):                           # falling fire is gold, silver or ice; pink and green turn brown in it
        c = (0, 3, 2, 3, 0, 2, 0)[c % 7]
    s.sky.append((bar, x, y, z, kind, c, c2, size, n, power, climb))
    return s


HIGH = [(-1.5, 3.7), (1.6, 4.1), (.1, 4.9), (-2.1, 2.9), (2.1, 3.1), (.8, 3.6), (-.8, 4.4), (1.3, 2.7)]
MENU = ["peony", "willow", "ring", "crackle", "palm", "peony", "star", "willow"]


def salute(s, b0, b1, on="snares", menu=MENU, size=1.8, power=1., seed=0, z=-4., climb=True, up=0., skip=0):
    """A shell on every drum of that kind, left and right in turn."""
    ts = sorted({t for t in getattr(s, on) if b0 * 4 - 1e-6 <= t < b1 * 4 - 1e-6})[::skip + 1]
    for j, t in enumerate(ts):
        x, y = HIGH[(j + seed) % len(HIGH)]
        shell(s, t / 4, x, y + up, z - .8 * ((j * 3 + seed) % 3), menu[(j + seed) % len(menu)], (j * 2 + seed) % 7, (j * 2 + seed + 3) % 7, size * (.85 + .3 * _r(j, seed, 1)), None, power, climb)
    return s


def volley(s, b0, b1, every=.5, menu=("peony", "ring", "willow", "crackle", "star", "peony", "palm", "heart"), size=2., power=1., seed=0, z=-4.5, up=.2):
    """The end of the show: one shell after another, right across the sky, every so many beats."""
    for j, b in enumerate(np.arange(b0 * 4, b1 * 4 - 1e-6, every)):
        x = (-1.9, .6, 1.9, -.7, 1.2, -1.4, .0, 2.2)[(j + seed) % 8] * (1 + .15 * _r(j, seed, 1))
        shell(s, b / 4, x, 3.0 + 2.1 * _r(j, seed, 2) + up, z - 2.2 * _r(j, seed, 3), menu[(j + seed) % len(menu)], (j + seed) % 7, (j + seed + 2) % 7, size * (.8 + .45 * _r(j, seed, 4)), None, power)
    return s


def barrage(s, bar, count=7, power=1.1, spread=.0, menu=MENU, size=2.0, seed=0, z=-4.5):
    """Everything at once, or one after another over `spread` bars."""
    for j in range(count):
        x = -2.3 + 4.6 * (j + .5) / count
        shell(s, bar + spread * j / max(count - 1, 1), x if spread == 0 or seed % 2 == 0 else -x, 3.2 + 1.8 * _r(j, seed, 3), z - 1.5 * _r(j, seed, 4), menu[(j + seed) % len(menu)], j + seed, j + seed + 2, size * (.8 + .4 * _r(j, seed, 5)), None, power)
    return s


def burst(s, bar, hold=2., back=2., amp=1.15, frm="tree", to="tree", seed=1, size=3.3, thin=.80, flash=.6, c=(3, 0), menu=("peony", "willow"), power=1.15, spin=1.6):
    """The thing itself goes off like a shell, and we are standing in it: its stars fly past the lens on every side.
    A few of the mirrors fly along; then it comes together again."""
    q = boom(s, bar, hold, back, amp, seed=seed, frm=frm, to=to, flash=flash, spin=spin)
    q.set(THIN=thin)
    j = Span(s, bar, bar + .5)
    j.mul(ANSI=.5)
    j = Span(s, bar, min(bar + hold / 4, s.b1))
    j.mul(RIG=0)
    f = min(max(s.frame(bar), 0), s.n - 1)
    z = -.4
    for j, kind in enumerate(menu):
        shell(s, bar, 0., 1.25, z, kind, c[j % len(c)], c[(j + 1) % len(c)], size * (1., .78, .6)[j % 3], (300, 170, 90)[j % 3], power * (1., .85, .8)[j % 3], False)
    return q


def cannons(s, bar, power=6.5, count=170, sides=(-1, 1), low=-.35, near=.5, lean=.42):
    """Confetti from both corners."""
    f = min(max(s.frame(bar), 0), s.n - 1)
    i1 = min(s.n, f + int(5.4 * s.fps))

    def fn(i, C):
        yaw = s.C[f, IDX["YAW"]]
        rows = []
        for m, side in enumerate(sides):
            x, z = around(yaw, side * 1.55, near)
            dx, dz = around(yaw, -side * lean, .10)
            rows.append((x, low, z, dx, 1., dz, s.t[i] - bar * 4 * s.spb, bar * 7 + m, count, power, 0, 0))
        return dict(guns=np.array(rows, np.float32))
    s.extras.append((f, i1, fn))
    return s


# ==================================================================== the clock

def strike(s, b0, b1, laps=2., hits=None, power=2.2, crowd=False, seconds=False):
    """A clock on its way to midnight, there on b1. laps: how often the long hand still goes round, faster and faster;
    or hits (bars): it jumps a step nearer on each of them."""
    q = pose(s, b0, b1, "dial", 0., crowd=crowd)
    if hits is None:
        left = laps * (1 - ease_in(q.u, power))
        q.set(CHROMA=2.5 * q.u ** 3, FB=.35 * q.u ** 2)
    else:
        left = np.full(len(q.b), float(len(hits)))
        for h in hits:
            left -= np.where(q.beat >= h * 4, spring(np.maximum(q.beat - h * 4, 0) * 2.2, 9, 6), 0)
        left = np.maximum(left, -.3) * laps / len(hits)
    q.set(HANDS=2 if seconds else 1, MINUTE=-left, HOUR=-left / 12, TREEL=.95 + .30 * q.S, PUMP=0, BREATH=.05 * q.K, STRETCH=0, SNOW=0, SPOTS=0)
    return q


# ==================================================================== champagne

def mouth(C, high=2.38):
    """Where the top of the bottle is, and which way it points."""
    a = C[IDX["ROCK"]]
    h = (high * (1 + C[IDX["STRETCH"]])) * C[IDX["SCALE"]] + C[IDX["LIFT"]]
    yaw = C[IDX["YAW"]]
    x, z = around(yaw, -math.sin(a) * h + C[IDX["MOVEX"]], 0.)
    dx, dz = around(yaw, -math.sin(a), 0.)
    return x, math.cos(a) * h, z, dx, math.cos(a), dz


def cork(s, b0, b1, pop, lean=-.38, shake=1., drops=5200, power=9., last=2.8, crowd=False, at_lens=True, aim=(0., .35)):
    """A bottle, shaken harder and harder, and then the cork. It comes straight at the lens."""
    q = pose(s, b0, b1, "bottle", 0., crowd=crowd)
    p = pop * 4
    x = q.beat - p
    before = clip((q.beat - b0 * 4) / max(p - b0 * 4, .01)) if p > b0 * 4 else np.ones(len(q.b))
    w = np.where(x < 0, shake * (.05 + .20 * before ** 2) * np.sin(q.b * TAU * 2), 0.)
    after = np.maximum(x, 0) * s.spb
    kick = np.where(x >= 0, np.exp(-after / .16), 0.)
    q.set(ROCK=lean * np.where(x < 0, .35 + .65 * before, 1.) + w + .10 * kick * np.sin(after * 40), LIFT=np.where(x < 0, .10 * np.abs(np.sin(q.b * TAU * 2)) * before ** 2, -.22 * kick), STRETCH=np.where(x < 0, .05 * before * np.sin(q.b * TAU * 4), -.10 * kick),
          JIT=np.where(x < 0, .012 * before ** 3, 0.), HEAT=np.where(x < 0, .10 * before ** 4, .20 * kick), CHROMA=np.maximum(3 * q.S, 6 * kick), TREEL=.95 + .25 * q.S + .4 * kick, BREATH=0, PUMP=.25 * kick)
    i0, seed = q.i0, pop * 3 + 1
    t0 = p * s.spb
    f0 = min(max(s.frame(pop), 0), s.n - 1)

    def fn(i, C):
        x, y, z, dx, dy, dz = mouth(C)
        t = s.t[i] - t0
        yaw = C[IDX["YAW"]]
        out = {}
        if t >= 0:
            if t < last + 1.4:
                out["foam"] = np.array([(x, y, z, dx, dy, dz, t, power, seed, drops, last, .62)], np.float32)
            if at_lens and t < 1.2:
                x, y, z, dx, dy, dz = mouth(s.C[f0])
                lx, lz = around(yaw, C[IDX["CX"]] * -1. + aim[0], C[IDX["DIST"]])
                e = 1 - math.exp(-t * 3.4)
                ly = C[IDX["TY"]] * 1.136 + aim[1]
                out["corks"] = np.array([(x + dx * e * .5 + (lx - x) * e, y + dy * .55 * e + (ly - y) * e, z + (lz - z) * e, t * 15., .27)], np.float32)
        else:
            out["corks"] = np.array([(x + dx * .06, y + dy * .06, z + dz * .06, C[IDX["ROCK"]], .27 * C[IDX["SCALE"]])], np.float32)
        return out
    q.extra(fn)
    s.ring(pop, 1.2, 3.0, .15); s.ripple(pop, .5)
    return q


def toast(s, b0, b1, hits, crowd=False, spark=1.):
    """Two glasses, meeting on the named hits (bars)."""
    q = pose(s, b0, b1, "flutes", 0., crowd=crowd)
    h = np.array(sorted(hits)) * 4.
    k = np.searchsorted(h, q.beat, side="right")
    nxt = np.where(k < len(h), h[np.minimum(k, len(h) - 1)], h[-1] + 99) - q.beat
    ago = np.where(k > 0, q.beat - h[np.maximum(k - 1, 0)], 99.)
    apart = np.where(ago < 50, .55 * (1 - np.exp(-ago * 3.)), 1.) * ease_out(nxt / .55, 2.)
    apart = np.where(nxt > 50, .30 * (1 - np.exp(-ago * 2.5)), apart)
    hit = np.exp(-ago * 3.2) * (ago < 50)
    q.set(PUMP=2.1 * apart, ROCK=.05 * hit * np.sin(ago * 22), CHROMA=5 * hit, TREEL=.95 + .5 * hit, BREATH=0, STRETCH=0, LIFT=.03 * np.sin(q.b * PI / 2))
    for j, b in enumerate(sorted(hits)):
        s.ring(b, .8, 2.6, .10)
        q2 = min(max(s.frame(b), 0), s.n - 1)

        def fn(i, C, f=q2, b=b, j=j):
            t = s.t[i] - b * 4 * s.spb
            top = OY + .82
            return dict(works=np.array([(0, top, 0, t, Y.CRACKLE, 0, 3, .75 * spark, j + 40, 70, 1.2, 0)], np.float32),
                        foam=np.array([(0, top + .06, 0, 0, 1., 0, t, 2.6 * spark, j + 9, 420, .10, 1.7)], np.float32))
        s.extras.append((q2, min(s.n, q2 + int(1.5 * s.fps)), fn))
    return q


# ==================================================================== fire in the hand and on the stage

def fountains(s, bars, sides=(-1, 1), near=.1, wide=1.05, low=-.45, power=8.5, last=.36, lean=.05, drops=2200):
    """Stage fireworks: a jet of golden sparks on both sides, on the named hits (bars)."""
    for m, b in enumerate(bars):
        f = min(max(s.frame(b), 0), s.n - 1)

        def fn(i, C, f=f, m=m, b=b):
            yaw = s.C[f, IDX["YAW"]]
            rows = []
            for side in (sides if not callable(sides) else sides(m)):
                x, z = around(yaw, side * wide, near)
                dx, dz = around(yaw, -side * lean, 0.)
                rows.append((x, low, z, dx, 1., dz, s.t[i] - b * 4 * s.spb, power, b * 7 + side, drops, last, .30))
            return dict(foam=np.array(rows, np.float32))
        s.extras.append((f, min(s.n, f + int((last + 1.3) * s.fps)), fn))
    return s


FIGURES = dict(
    star=[(math.sin(j * PI / 5) * (1.18, .50)[j % 2], 1.18 + math.cos(j * PI / 5) * (1.18, .50)[j % 2]) for j in range(-1, 10)],      # one point of it a stroke
    heart=[(1.05 * math.sin(a) ** 3, 1.30 + .88 * (.8125 * math.cos(a) - .3125 * math.cos(2 * a) - .125 * math.cos(3 * a) - .0625 * math.cos(4 * a)) * 1.05) for a in np.linspace(0, TAU, 49)],
    glass=[(-.60, 2.25), (-.42, 1.10), (-.12, .80), (-.05, .12), (-.52, .0), (.52, .0), (.05, .12), (.12, .80), (.42, 1.10), (.60, 2.25), (-.60, 2.25)],
)


def sparkler(s, b0, b1, hits, figure="star", burst_=True, c=(0, 3), keep=9., crowd=False, size=1., glow=1.):
    """Somebody draws in the dark with a sparkler: one stroke on every named hit (bars), and the line stays there burning.
    On the last bar line the whole figure goes off as a shell of the same shape."""
    q = base(s, b0, b1)
    q.set(GROW=-1, OSC=0, LBR=0, LG=0, SPOTS=0, RIG=q.get("RIG") if crowd else 0, CROWD=q.get("CROWD") if crowd else 0, STARF=0)
    P = (np.array(FIGURES[figure], float) - (0, 1.22)) * size + (0, 1.22)
    d = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(P, axis=0).T))])
    d /= d[-1]
    h = np.array(sorted(hits)) * 4.
    n = len(h)
    gap = np.append(np.diff(h), max(.5, b1 * 4 - h[-1]))
    # How far along the line the hand is: a quick stroke on every hit, resting at the corners.
    stops = np.interp(np.linspace(0, len(P) - 1, n + 1), np.arange(len(P)), d) if (len(P) - 1) % n == 0 else np.linspace(0, 1, n + 1)
    at_ = np.zeros(len(q.b))
    for j in range(n):
        at_ += (stops[j + 1] - stops[j]) * ease_out((q.beat - h[j]) / min(gap[j] * .92, 1.1), 2.)
    X, Y = np.interp(at_, d, P[:, 0]), np.interp(at_, d, P[:, 1])
    Z = .25 * np.sin(at_ * TAU)
    on = (q.beat >= h[0]) * 1.
    fresh = np.zeros(len(q.b))
    for v in h:
        fresh = np.maximum(fresh, np.exp(-np.maximum(q.beat - v, 0) * 3.) * (q.beat >= v))
    i0, dt = q.i0, 1 / s.fps
    L = s.look.hues
    ca, cb = L[c[0]], L[c[1]]

    def fn(i, C):
        j = i - i0
        if not on[j]:
            return dict(pen=(X[j], Y[j], .35 + .25 * math.sin(j * 1.9)))
        seg, col, wid = [], [], []
        m = max(2, int(at_[j] * 90))
        u = np.linspace(0, at_[j], m + 1)
        x, y = np.interp(u, d, P[:, 0]), np.interp(u, d, P[:, 1])
        z = .25 * np.sin(u * TAU)
        born = np.searchsorted(at_[:j + 1], u[1:], side="left")
        age = (j - np.minimum(born, j)) * dt
        e = (.80 + 1.2 * np.exp(-age * 3.) + .70 * s.S[i]) * np.exp(-age / keep) * glow
        for a in range(m):
            f = _r(a, 1, i // 4)
            w = e[a] * (.75 + .5 * f)
            v = min(1., age[a] * 1.2)
            t = (ca * (1 - v) + cb * v) * w + .35 * w * (1 - v)
            seg.append((x[a], y[a], z[a], x[a + 1], y[a + 1], z[a + 1]))
            col.append(tuple(t))
            wid.append(.050 + .03 * math.exp(-age[a] * 4))
        for a in range(max(0, j - 34), j + 1):               # what the burning end throws off
            if not on[a]:
                continue
            for k in range(int(4 + 9 * fresh[a])):
                r = [_r(a + i0, k, w) for w in range(5)]
                t = (j - a) * dt
                life = .18 + .45 * r[0]
                if t >= life:
                    continue
                ang, v = TAU * r[1], .5 + 2.4 * r[2] ** 1.5 * (.5 + fresh[a])
                vx, vy, vz = math.cos(ang) * v, math.sin(ang) * v + .3, (r[3] - .3) * v
                px, py, pz = X[a] + vx * t, Y[a] + vy * t - 2.4 * t * t, Z[a] + vz * t
                w = (1 - t / life) * 2.1
                seg.append((px, py, pz, px - vx * .026, py - (vy - 4.8 * t) * .026, pz - vz * .026))
                col.append((1.25 * w, (.75 + .4 * r[4]) * w, (.35 + .4 * r[4]) * w))
                wid.append(.010)
        return dict(strokes=(np.array(seg), np.array(col), np.array(wid)), pen=(X[j], Y[j], 1. + .5 * fresh[j] + .15 * math.sin(j * 2.3)))
    q.extra(fn)
    for v in h:
        s.ring(v / 4, .5, 2.4, .08)
    if burst_:
        shell(s, b1, 0, 1.22, .2, dict(star="star", heart="heart").get(figure, "peony"), c[0], c[1], 1.6 * size, 150, 1.4, False)
    return q


def jive(s, b0, b1, lean=.36, drops=2600, power=8.5):
    """A bottle that dances: over to the other side on every beat, and a gush over the crowd as it gets there."""
    q = pose(s, b0, b1, "bottle", 0.)
    k = np.floor(q.b)
    f = q.b - k
    side = np.where(k % 2 == 0, 1., -1.)
    a = lean * side * spring(f * 1.25, 7, 5.5) + lean * -side * (1 - ease(f * 4)) * .9 * (k > 0)
    q.set(ROCK=-a, LIFT=.22 * np.sin(PI * clip(f * 1.15)) * (f < .87), STRETCH=.10 * np.sin(PI * clip(f * 1.15)) - .14 * np.exp(-f * 9), BEND=.12 * side * np.exp(-f * 3), TREEL=.95 + .30 * q.S, BREATH=0, CHROMA=3 * q.S)
    i0 = q.i0

    def fn(i, C):
        j = i - i0
        x, y, z, dx, dy, dz = mouth(C)
        rows = [(x, y, z, dx, dy, dz, s.t[i] - (b0 * 4 + m) * s.spb, power, b0 * 5 + m, drops, .20, .42) for m in range(max(0, int(k[j]) - 3), int(k[j]) + 1)]
        return dict(foam=np.array(rows[-3:], np.float32))
    q.extra(fn)
    return q


def hats(s, b0, b1, hop=.40):
    """A paper hat for everyone: they jump on every beat and turn in the air."""
    q = pose(s, b0, b1, "hat", 0.)
    k = np.floor(q.b)
    f, g = q.b - k, (q.b + .5) % 1

    def jump(x):
        return np.sin(PI * clip(x * 1.15)) * (x < .87)
    q.set(LIFT=hop * jump(f), STRETCH=.16 * jump(f) - .20 * np.exp(-f * 9), SPIN=(k + ease(f * 1.3)) * PI / 2, ROCK=.12 * np.where(k % 2 == 0, 1., -1.) * jump(f), TREEL=.95 + .3 * q.S)
    q.vel(SPIN=0)
    q.turn = None
    lift2, st2 = hop * jump(g), .16 * jump(g) - .20 * np.exp(-g * 9)
    i0 = q.i0

    def fn(i, C):
        d = C.copy()
        j = i - i0
        d[IDX["LIFT"]], d[IDX["STRETCH"]], d[IDX["ROCK"]] = lift2[j], st2[j], -C[IDX["ROCK"]]
        yaw = float(C[IDX["YAW"]])
        T = [s.T[n][i] for n in ("RAD", "DX", "DY", "ROT")]
        rows = [(0, 0, 1, 1., 0)]
        for m, (x, z) in enumerate(GRID):
            X, Z = around(yaw, x, z)
            rows.append((float(X), float(Z), 2 if -z < 2 else 4 if -z < 5 else 7, max(.5, 1 + z * .06), 1 if m % 2 == 0 else 0))
        return dict(copies=rows, alt=(d, *T))
    q.extra(fn)
    return q


# ==================================================================== the ball

def belts(s, b0, b1, amp=.62):
    """The belts of the ball part on the kick, each turning its own way, and the fire inside shows."""
    q = base(s, b0, b1, 9)
    k = np.floor(q.b)
    f = q.b - k
    w = np.where(k % 2 == 0, 1., .55)
    up = w * np.sin(PI * clip(f * 1.02) ** .62)
    side = (LEVEL - .5) * 2
    q.tier("DY", up[:, None] * amp * side[None])
    q.tier("ROT", ((k + ease(f * 1.6)) * PI / 7)[:, None] * ALT[None])
    q.tier("RAD", 1 + .16 * up[:, None] * (1 - np.abs(side))[None])
    q.set(STARL=1.1 + 1.6 * up, STARF=.9 * up, CHROMA=3 * q.S)
    return q.knock(.05)


def moons(s, b0, b1, amp=1.0):
    """Small mirror balls leave the big one and circle it."""
    q = base(s, b0, b1, 1)
    e = ease(q.b / 1.5) * (1 - ease((q.b - q.n + 1.) / 1.))
    q.set(ORB=amp * e * (1 + .16 * q.k), OSC=1.25 * e * (1 + .30 * q.S), UNSP=.55 * e)
    q.vel(ORBPH=1.15, UNPH=.65, SPIN=.12, LPH=1.)
    q.add(BREATH=.08 * q.k)
    return q.knock()


def descend(s, b0, b1, high=3.6, steps=8, bounce=True):
    """The ball comes down its cable, a step on every beat, and is home on b1."""
    q = base(s, b0, b1, 3)
    x = q.u * steps
    k = np.floor(x)
    e = clip((k + ease_out((x - k) * 1.6, 3.)) / steps)
    q.set(LIFT=high * (1 - e), SPOTS=.2 + 1.2 * e, TREEL=.75 + .3 * e, STARF=.8 * np.exp(-(x - k) * 3.), CROWD=q.get("CROWD"))
    q.vel(SPIN=.25)
    for j in range(steps):
        s.ripple(lerp(b0, b1, j / steps), .3)
    return q


def equaliser(s, b0, b1, dance_=1.5):
    """The whole town is the equaliser."""
    q = equal(s, b0, b1, .85)
    q.set(TOWND=dance_, TOWNW=.62, TOWNH=1.35)
    return q


GRID = [(-2.0, -1.4), (2.0, -1.5), (-1.2, -3.6), (1.35, -3.8), (-3.4, -4.0), (3.5, -4.2), (0., -6.0), (-2.6, -6.6), (2.7, -6.8), (-5.0, -7.2), (5.1, -7.4)]


def swarm(s, b0, b1, hop=.30):
    """One ball for every roof, all of them jumping, every other one on the off-beat."""
    q = base(s, b0, b1)
    f, g = q.b % 1, (q.b + .5) % 1

    def jump(x):
        return np.sin(PI * clip(x * 1.15)) * (x < .87)
    q.set(LIFT=hop * jump(f), STRETCH=.12 * jump(f) - .14 * np.exp(-f * 9), SPOTS=1.2, RIG=0)
    q.vel(SPIN=.30)
    lift2, st2 = hop * jump(g), .12 * jump(g) - .14 * np.exp(-g * 9)
    i0 = q.i0

    def fn(i, C):
        d = C.copy()
        j = i - i0
        d[IDX["LIFT"]], d[IDX["STRETCH"]], d[IDX["SPIN"]] = lift2[j], st2[j], -C[IDX["SPIN"]]
        yaw = float(C[IDX["YAW"]])
        T = [s.T[k][i] for k in ("RAD", "DX", "DY", "ROT")]
        rows = [(0, 0, 1, 1., 0)]
        for m, (x, z) in enumerate(GRID):
            X, Z = around(yaw, x, z)
            rows.append((float(X), float(Z), 2 if -z < 2 else 4 if -z < 5 else 7, max(.5, 1 + z * .06), 1 if m % 2 == 0 else 0))
        return dict(copies=rows, alt=(d, *T))
    q.extra(fn)
    return q.knock(.04)


# ==================================================================== over the houses and between them

def overfly(s, b0, b1, speed=.55, tall=.62, low=-3.0, side=.0):
    """The town slides by underneath. Lay it over any other scene."""
    q = Span(s, b0, b1)
    q.set(TOWNR=-1, TOWNH=tall, TOWNY=low, TOWNW=.56, TOWNV=.9, TOWN=1.35)
    q.vel(TOWNZ=-speed, TOWNX=side * speed)
    s.home[q.sl] = False
    return q


def harbour(s, b0, b1, low=-.42, far=7.6, tall=1.30, dance_=.30, lit=.50, on=1.25):
    """Black water, the town across it, and the whole show a second time, upside down. Lay it over any other scene."""
    q = Span(s, b0, b1)
    q.set(WATER=1, TOWN=on, TOWNR=far, TOWNY=low, TOWNH=tall, TOWNW=lit, TOWNV=.6, TOWND=dance_, TOWNX=0, TOWNZ=0, TOWNS=1)
    s.home[q.sl] = True
    return q


def route(q, turns, speed, lag=.44, W=.80, slow=.56):
    """A way through the streets: heading, bank and place at every moment, and where a camera that follows on the same way stands and looks.
    turns: (beat, -1 left or 1 right), each at a crossing. Corners are taken slowly, so that nobody cuts through a house."""
    n, dt = len(q.b), 1. / 60 / q.s.spb
    head, bank, pace = np.zeros(n), np.zeros(n), np.ones(n)
    for b, d in turns:
        u = clip((q.b - b + W / 2) / W)
        head += d * PI / 2 * ease(u)
        bank += d * np.sin(PI * u) ** 1.4
        pace -= slow * np.exp(-((q.b - b) / (W * .62)) ** 2)
    mids = [t[0] for t in turns]
    legs = len(turns) + 1
    span = np.searchsorted(mids, q.b, side="right")
    along = np.cumsum([0] + [t[1] for t in turns]) * PI / 2                      # heading of every leg
    # Speeds so that every leg is a whole number of blocks long, corner to corner.
    M, want = np.eye(legs), np.full(legs, speed)
    for j in range(1, legs - 1):
        near_ = np.abs(q.b - (mids[j - 1] + mids[j]) / 2) < (mids[j] - mids[j - 1]) / 2 + W
        row = np.array([np.sum((pace * np.cos(head - along[j]))[(span == m) & near_]) * dt for m in range(legs)])
        length = max(1, round(row.sum() * speed / BLOCK)) * BLOCK
        M[j], want[j] = row, length
    v = np.linalg.solve(M, want) if legs > 2 else want
    v = v[span] * pace
    x, z = np.cumsum(np.sin(head) * v) * dt, np.cumsum(-np.cos(head) * v) * dt
    # Down the middle of a street at the first corner and at every one after it.
    if turns:
        j = min(int(np.searchsorted(q.b, mids[0] + W)), n - 1)
        i = max(int(np.searchsorted(q.b, mids[0] - W)), 0)
        x, z = x - x[i], z - z[j]
    way = np.cumsum(np.abs(v)) * dt                          # the camera: the same way, a little behind
    w0 = way - lag
    X, Z = np.interp(w0, way, x), np.interp(w0, way, z)
    X, Z = np.where(w0 < way[0], x[0] + np.sin(head[0]) * (w0 - way[0]), X), np.where(w0 < way[0], z[0] - np.cos(head[0]) * (w0 - way[0]), Z)
    look, far = np.unwrap(np.arctan2(x - X, -(z - Z))), np.hypot(x - X, z - Z)
    return head, bank, x, z, look, far


def street(s, b0, b1, turns=(), speed=1.35, size=5., low=-2.3, high=-2.3, lean=-.98, lag=.44, scale=.55, shape="rocket", tall=1.5, pitch=.13):
    """Chasing a rocket through the streets. turns: (beat, side). low, high: the ground under it at the start and at the end."""
    q = pose(s, b0, b1, shape, 0., crowd=False)
    head, bank, x, z, look, far = route(q, list(turns), speed, lag)
    wob = np.sin(q.b * PI / 2)
    q.set(TOWNS=size, TOWNR=-1, TOWNH=tall, TOWNX=x, TOWNZ=z, TOWNY=lerp(low, high, ease(q.u)), TOWNW=.50, TOWNV=.7, TOWND=0, SCALE=scale, TILT=lean + .10 * wob, TILTD=head - look, SNOW=0, SPOTS=0,
          LIFT=OY * (1 - scale) + .05 * np.sin(q.b * PI), ROCK=.40 * bank + .06 * wob, BREATH=0, STRETCH=.05 * q.S - .04 * q.K,
          YAW=look, PITCH=pitch + .05 * np.sin(q.b * PI / 4), DIST=far * size * (1 - .08 * q.k), TY=1.02, ROLL=-.50 * bank, CX=0, CY=.0, FOV=.92 + .10 * q.S, CHROMA=2.5 * q.S, FB=.30 + .30 * np.abs(bank))
    s.home[q.sl] = True
    q.vel(SPIN=.55)
    return exhaust(q)


def exhaust(q, power=3.0, drops=1500, tail=1.52):
    """The burning end of a rocket."""
    s = q.s

    def fn(i, C):
        yaw, sc = C[IDX["YAW"]], C[IDX["SCALE"]]
        a, b = C[IDX["ROCK"]], C[IDX["TILT"]]
        up, fwd = math.cos(b), math.sin(b)                   # its nose: up, and towards the lens
        y0 = C[IDX["LIFT"]] + OY * sc
        L = -.62 * sc
        x1, y1 = -math.sin(a) * (y0 + up * L), math.cos(a) * (y0 + up * L)
        x, z = around(yaw + C[IDX["TILTD"]], x1, fwd * L)
        dx, dz = around(yaw + C[IDX["TILTD"]], math.sin(a) * up, -fwd)
        t = s.t[i]
        return dict(foam=np.array([(x, y1, z, dx, -up * math.cos(a), dz, 40 + t, power * (.8 + .5 * float(s.K[i])), 5, drops, 999, -.42)], np.float32))
    q.extra(fn)
    return q


def climb_out(s, b0, b1, size=5., speed=9., scale=.55, x=0., z=.675, look=1.02, dist=(2.4, 3.4), low=-2.3, yaw=(0., 1.4)):
    """Straight up out of the streets, seen from above: the houses fall away."""
    q = pose(s, b0, b1, "rocket", 0., crowd=False)
    e = q.u
    q.set(TOWNS=size, TOWNR=-1, TOWNH=1.5, TOWNX=x, TOWNZ=z, TOWNY=low - speed * q.n * s.spb * e ** 2.1, TOWNW=.5, TOWNV=.7, TOWND=0, SCALE=scale, LIFT=OY * (1 - scale), SNOW=0, SPOTS=0,
          TILT=lerp(-1.1, -.12, ease(e * 2.5)), ROCK=.10 * np.sin(q.b * PI), BREATH=0, STRETCH=.10 * e,
          PITCH=lerp(.12, look, ease(e * 1.6)), DIST=lerp(*dist, ease(e)), YAW=lerp(*yaw, e), TY=1.0, ROLL=.25 * np.sin(PI * e), CX=0, CY=.02, FOV=1 + .15 * e, FB=.25 + .4 * e, FBZ=-.01 * e, CHROMA=2 * e)
    q.vel(SPIN=1.1 + 1.5 * e)
    return exhaust(q, 3.4)


# ==================================================================== tubes and patterns

def tube(s, b0, b1, kind=1, rings=2., bend=.55, wide=1.0, spin=.10, roll=.10, pitch=None):
    """Through mirrors (1), clockwork (2) or rings of light (3), in time."""
    q = tunnel(s, b0, b1, rings, bend, wide, pitch or {1: .55, 2: .62, 3: .55}[kind], spin, roll)
    q.set(TUN=kind, SNOW=0)
    return q


def rosette(s, b0, b1, n=8, zoom=(.62, .40), shells=True, far=5.4, seed=0, c=(0, 1, 2, 4), lean=(.45, 2.6), shape="tree", power=.50):
    """The ball and the shells around it, folded into a turning flower: one shell opens on every snare."""
    q = kaleido(s, b0, b1, n, zoom)
    q.vel(SPIN=.25)
    if shape != "tree":
        hold(q, shape)
        q.set(TWIST=0)
        q.vel(SPIN=0).front()
    q.set(DIST=far * (1 - .05 * q.k), TY=1.25, YAW=0, TOWN=0, SNOW=0, SPOTS=0, CY=.0, FB=.34, TREEL=.85 + .25 * q.S, ROLL=lerp(*lean, q.u))
    if shells:
        ts = sorted(t for t in s.snares if b0 * 4 - 1.1 <= t < b1 * 4)
        for j, t in enumerate(ts):
            a, r = lerp(*lean, clip((t / 4 - b0) / (b1 - b0))), (2.15, 1.75, 2.8)[j % 3]
            shell(s, t / 4, r * math.sin(a), 1.2 + r * math.cos(a), (-1.2, -.6, -1.8)[j % 3], ("peony", "willow", "ring", "star")[(j + seed) % 4], c[(j + seed) % len(c)], c[(j + seed + 1) % len(c)], 1.9, (90, 60, 80, 60)[(j + seed) % 4], power, False)
    return q
