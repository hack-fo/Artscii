""""Fuck My Computer" without words: the town is the sound system (rave).

The red and the black houses of the old town stand as a wall of loudspeakers in the harbour. Everything that sounds goes through their cones; the people with the hats dance before them. First all of it is only
wire; at the drop it is blown into colour; at the second drop the whole harbour is one speaker, and the people are thrown about on its membrane."""
import math

import numpy as np

from . import clips_ctrip as Q
from . import drone as D
from . import looks
from . import stack as K
from .drone import Eye
from .ears import ears
from .flights import bang
from .score import Span

__all__ = ["computer_rave"]

PI, TAU = math.pi, 2 * math.pi
F = D.F
BAR = 1.751825                                               # seconds
CY, PK, GO, RED, TAR = (.05, .80, 1.), (1., .07, .50), (1., .62, .08), (1., .060, .045), (.20, .10, .52)
GREEN = (.10, 1.05, .70)


def warehouse():
    look, pal, extra, *rest = looks.neon()
    look.hues = np.array([CY, PK, GO, CY, PK, GO, CY], np.float32)
    return look, pal, extra, *rest


looks.WORLDS[("computer", "rave")] = warehouse


# ==================================================================== the grid of the song
_g = Q.bars_of
CHORD = _g(56, 60, 0, 3, 6, 9, 12, 14)
TOMS = _g(60, 61, 0, 3, 6, 8, 10, 11, 12, 14)
NAME = [61, 61.25, 61.5, 61.75, 62, 62.25, 62.5, 62.75, 63, 63.16, 63.28, 63.41]
KICK = _g(64, 71, 0, 4, 8, 12)
STAB = [71., 71.25, 71.5, 71.75]
RIFF = [b + v / 16 for b in (72, 74, 76) for v in (2, 6, 7, 10, 14)]
HIGH = [.45, 1., 0., 1., .1]                                 # how high each of the five sings
PUSH = [b + v / 16 for b in (73, 75, 77) for v in (0, 2, 4, 7, 8, 12)]
LIFT = [78 + v / 16 for v in (0, 2, 4, 8, 10, 14, 16, 18, 20, 24, 26, 30)]
KICK2 = _g(80, 87, 0, 2, 4, 5, 7, 8, 10, 11, 12)
LAST = [87., 87.25, 87.5, 87.75, 88., 89.]
CLAP = _g(64, 71, 4, 12) + _g(80, 87, 4, 12)
BEEP = _g(80, 87, 1)
MAIN = [v for v in PUSH + KICK2 if abs(v * 4 - round(v * 4)) < 1e-6] + LAST     # only the beats change the light of everything
MAIN.sort()
HITS = sorted(CHORD + TOMS + KICK + STAB + PUSH + KICK2 + LAST)


def lin(b, a, c):
    return min(1., max(0., (b - a) / (c - a)))


def ss(b, a, c):
    t = lin(b, a, c)
    return t * t * (3 - 2 * t)


def out(b, a, c, p=3.):
    return 1 - (1 - lin(b, a, c)) ** p


def mix(a, b, t):
    return np.asarray(a, float) * (1 - t) + np.asarray(b, float) * t


def age(b, hits=HITS):
    """Seconds since the last of them, and which it was."""
    j = int(np.searchsorted(hits, b + 1e-6)) - 1
    return ((b - hits[j]) * BAR, j) if j >= 0 else (99., -1)


def claps(b):
    return sum(b >= c - 1e-6 for c in CLAP)


def slam(b, hits=HITS):
    """A membrane that is hit: out at once, back beyond where it came from, and quiet."""
    a, _ = age(b, hits)
    return math.exp(-a / .085) - .42 * math.exp(-((a - .19) / .07) ** 2)


def blow(b, hits=HITS, fall=.09):
    return math.exp(-age(b, hits)[0] / fall)


# ==================================================================== the wall
N, MID, ARC, STEP = 9, 94., 90., math.radians(11.4)
SIZE = [1., 1.06, .92, 1.10, .94, 1.04, .90, 1.08, .98]
A_, H_, D_, RH, CONE, CY_, TWEET, TY_ = 7.9, 14.6, 8., 8.4, 5.5, 7.5, 1.75, 17.
FALLS = [(3, 1), (5, 1), (3, 2), (5, 2), (1, 1), (7, 1), (5, 3), (3, 3)]       # which storey comes down on which of the toms


class House:
    def __init__(h, i, lev, k):
        h.i, h.lev, h.k = i, lev, k
        t = (i - (N - 1) / 2) * STEP
        rng = np.random.default_rng(100 + k)
        h.size = SIZE[i] * .93 ** lev
        h.yaw = t + (rng.uniform(-.07, .07) if lev else 0.)
        y = 0.
        for j in range(lev):
            y += SIZE[i] * .93 ** j * (H_ + RH * .60)
        r = ARC + rng.uniform(-1.2, 1.2) * (lev == 0)
        h.p = np.array((ARC * math.sin(t) + (rng.uniform(-.7, .7) if lev else 0.), y, MID - r * math.cos(t)))
        h.red = (i + lev) % 2 == 1 if i % 2 else i % 4 == 0
        h.seed = float(rng.uniform(1, 9))
        h.far = rng.normal(0, 1, 3)
        h.spin = rng.uniform(-1, 1, 3)
        h.when = TOMS[FALLS.index((i, lev))] if lev else None

    def axes(h, yaw=None):
        a = h.yaw if yaw is None else yaw
        return np.array(((math.cos(a), 0., math.sin(a)), (0., 1., 0.), (-math.sin(a), 0., math.cos(a))))


HOUSES = [House(i, 0, i) for i in range(N)]
HOUSES += [House(i, lev, N + j) for j, (i, lev) in enumerate(FALLS)]
TOWERS = [1, 3, 5, 7]


def cone(h, y=None):
    """Middle of the membrane, the way it looks, its radius."""
    A = h.axes()
    p = h.p if y is None else np.array((h.p[0], y, h.p[2]))
    return p + A[1] * CY_ * h.size + A[2] * D_ * h.size, A[2], CONE * h.size


BLUE_, PINK_ = (.045, .30, .92), (.92, .045, .38)               # paper of the red and of the black houses
GOLD_, CREAM = (1., .70, .20), (1., .80, .42)


def row(p, A, size, wood, light, disp=0., amp=0., ph=0., done=1., ridge=.6, level=.5, seed=1., glow=.2, paper=None, cap=None, disp2=None):
    q = np.zeros(K.NH)
    q[0:3], q[3:12] = p, np.asarray(A).ravel()
    q[12:16] = A_ * size, H_ * size, D_ * size, RH * size
    q[16:19], q[19:24] = wood, (CONE * size, CY_ * size, disp, amp, ph)
    q[25:28] = TWEET * size, TY_ * size, disp * .8 if disp2 is None else disp2
    q[28:34] = done, ridge, *light, level
    q[34:36] = seed, glow
    q[36:39] = paper if paper is not None else np.asarray(light) * .75
    q[39:42] = cap if cap is not None else (1., .80, .34)
    return q


def turned(yaw, tip=0., lean=0.):
    c, s = math.cos(yaw), math.sin(yaw)
    A = np.array(((c, 0., s), (0., 1., 0.), (-s, 0., c)))
    c, s = math.cos(tip), math.sin(tip)
    A = np.array(((1., 0., 0.), (0., c, s), (0., -s, c))) @ A
    c, s = math.cos(lean), math.sin(lean)
    return np.array(((c, s, 0.), (-s, c, 0.), (0., 0., 1.))) @ A


def bands(s, i, k):
    """How high the level meter of house k stands."""
    v = s.spec[min(i, len(s.spec) - 1)]
    n = len(v)
    j = (k * 5 + 2) % n
    return float(np.clip(.16 + 1.0 * v[j], 0, 1))


def wall(s, b, i, E, dark=1.):
    """The houses as they stand at this moment."""
    rows = []
    hit = slam(b)
    a, j = age(b)
    bass = E("bass", b)
    big = 1.25 if b < 60 else 1.
    for h in HOUSES:
        done, p, y = 1., h.p.copy(), 0.
        d = .30 * hit * big
        if 64 <= b < 71:                                      # between the kicks the bass pushes
            d = .26 * hit + .15 * bass
        if b < 56:
            o = FIRST.get(h.i, 55.60 + .05 * ((h.i * 5) % 9))
            done = lin(b, o, o + .085)
            d = .34 * blow(b, [o + .05], .10) if b > o else 0.
        if b < 60 and 56 <= b:                                # every chord has its loudest house
            k = int(round((b - 56) * 16)) if j >= 0 else 0
            d *= .75 + .6 * (((j * 4 + 3) % 9) == h.i)
        if h.lev:
            if b < 60:
                continue
            u = (b - h.when) * BAR
            if u < -.16:
                continue
            fall = min(0., u) / .16
            p[1] += 46. * (fall * fall)
            if u > 0:
                p[1] += 2.2 * math.exp(-u / .06) * math.sin(u * 40) * .6
        if 60 <= b < 61.2 and h.lev < 3 and h.i in TOWERS:    # what stands below is pressed
            pass
        if 71 <= b < 72 and h.i in TOWERS:
            k = TOWERS.index(h.i)
            u = (b - STAB[k]) * BAR
            if 0 <= u:
                z = math.exp(-u / .30)
                y = 17. * math.sin(min(PI, u / .36 * PI)) if u < .36 else 0.
                p[1] += y * (.55 + .45 * h.lev)
                d = .45 * math.exp(-u / .10) + .10 * z
            else:
                d = 0.
        z = .050 * hit * big + (.020 * bass if 64 <= b < 78 else 0.)
        p[1] *= 1 + z
        light = CY if h.red else PK
        wood = RED if h.red else TAR
        glow = .16 + .95 * blow(b, HITS, .13) + (.35 * bass if 64 <= b < 78 else 0.)
        rows.append(row(p, h.axes(), h.size * (1 + .7 * z), wood, light, d, .012 * bass, b * 90, done, dark * (.55 + .8 * blow(b, HITS, .16)), bands(s, i, h.k), h.seed, glow * dark, BLUE_ if h.red else PINK_, GOLD_ if h.red else CREAM))
    return np.array(rows)


# ==================================================================== the people
RAD = .42                                                    # metres from the middle of a head to its edge
STANDS = 12.4 * RAD


def _people(seed=5, gap=4.1):
    rng = np.random.default_rng(seed)
    rows = []
    for j in range(27):
        for i in range(-17, 18):
            u = (i + .5 * (j % 2)) * gap + rng.uniform(-.75, .75)
            w = 25 + j * gap * .88 + rng.uniform(-.75, .75)
            if (u / 60) ** 2 + ((w - 64) / 58) ** 2 < 1 and math.hypot(u, w - MID) < 70:
                rows.append((u, w, *rng.uniform(0, 1, 2)))
    return np.array(rows)


PPL = _people()


def _ring(seed=9, gap=.082):
    """Those on the membrane: places in its radius."""
    rng = np.random.default_rng(seed)
    rows = [(0., .02, *rng.uniform(0, 1, 2))]
    k = 1
    while k * gap < .90:
        n = int(TAU * k + .5)
        for m in range(n):
            a = TAU * (m + rng.uniform(-.22, .22)) / n + k * .7
            r = k * gap + rng.uniform(-.014, .014)
            rows.append((r * math.sin(a), r * math.cos(a), *rng.uniform(0, 1, 2)))
        k += 1
    return np.array(rows)


JUMPERS = _ring()


def waves(b, dist, hits, speed=150., T=.27, high=1.):
    """How high somebody is who stands dist metres from where the blows come from."""
    h = np.zeros(len(dist))
    j = int(np.searchsorted(hits, b + 1e-6)) - 1
    for k in range(max(0, j - 5), j + 1):
        t = (b - hits[k]) * BAR - dist / speed
        h = np.maximum(h, np.where((t > 0) & (t < T), np.sin(PI * np.clip(t / T, 0, 1)), 0.))
    return h * high


def sung(E, b, s0):
    """With every syllable another third of the hats lights up."""
    j = -1
    for k, (w, _) in enumerate(E.words):
        if w <= b + 1e-6 and (j < 0 or w >= E.words[j][0]):
            j = k
    if j < 0:
        return np.zeros(len(s0))
    return ((s0 * 3).astype(int) == j % 3) * math.exp(-(b - E.words[j][0]) * BAR / .20)


def folk(e, p, hop, wire, arms, lit, beat, rim, s0, s1, off=None, legs=1., near=1.5, far=400., paper=(CY, PK, GO), tilt=None, sing=None):
    """p: where their heads are (set)."""
    cam = e.pack(540, 960)
    q = (p - e.p) @ e.R.T
    d = np.linalg.norm(q, axis=1)
    ok = (q[:, 2] > near) & (d < far)
    f = cam[12]
    z = np.where(ok, q[:, 2], 1.)
    r = f * RAD / z
    x, y = cam[14] + q[:, 0] / z * f, cam[15] - q[:, 1] / z * f
    ok &= (x > -4 * r) & (x < 540 + 4 * r) & (y > -14 * r) & (y < 960 + 8 * r)
    o = np.argsort(-d)
    o = o[ok[o]]
    n = math.hypot(e.R[0][1], e.R[1][1]) + 1e-9
    L = np.zeros((len(o), 11))
    if sing is not None:
        L[:, 10] = sing[o]
    L[:, 0], L[:, 1], L[:, 2], L[:, 3], L[:, 4], L[:, 5], L[:, 6] = x[o], y[o], r[o], d[o], s0[o], s1[o], hop[o]
    L[:, 7], L[:, 8] = -e.R[0][1] / n, e.R[1][1] / n
    if tilt is not None:
        a = math.atan2(-e.R[0][1], e.R[1][1]) + tilt[o]
        L[:, 7], L[:, 8] = np.sin(a), np.cos(a)
    if off is not None:
        L[:, 9] = off[o] * r[o] / RAD
    K.folk(F.light(), F.material(), F.depth(), L, np.asarray(paper, float), np.asarray(rim, float), np.array((1. if wire else 0., arms, lit, beat, legs)))


def crowd(s, b, e, E, wire, lit=.5, arms=.62, near=1.5, hits=HITS, high=1.5, rim=(.45, .55, 1.1), only=None, aisle=None, legs=1.):
    """The people on the quay."""
    P = PPL
    beat = b * 4
    d = np.hypot(P[:, 0], P[:, 1] - 6)
    hop = waves(b, d, hits, high=1.)
    hop = np.maximum(hop, .22 * np.abs(np.sin(PI * (beat + P[:, 2] * .4))))
    x = P[:, 0] + .30 * RAD * np.sin(PI / 2 * beat + P[:, 3] * 6.28)
    ok = np.ones(len(P), bool) if only is None else only
    if aisle:
        ok = ok & (np.hypot(P[:, 0] - e.p[0], P[:, 1] - e.p[2]) > aisle)
    p = np.stack([x, STANDS + hop * high, P[:, 1]], 1)
    folk(e, p[ok], hop[ok], wire, arms, lit, beat, rim, P[ok, 2], P[ok, 3], near=near, legs=legs, sing=sung(E, b, P[ok, 2]))


# ==================================================================== lamps and lasers
def cast(e, rows):
    """Beams (from, to, half width in points, colour, what is left at the end) on the page."""
    cam = e.pack(540, 960)
    f, cx, cy = cam[12], cam[14], cam[15]
    o = []
    for p0, p1, w, col, end in rows:
        a, c = e.R @ (np.asarray(p0, float) - e.p), e.R @ (np.asarray(p1, float) - e.p)
        if a[2] < .5 and c[2] < .5:
            continue
        if a[2] < .5:
            a = a + (c - a) * (.5 - a[2]) / (c[2] - a[2])
        elif c[2] < .5:
            c = c + (a - c) * (.5 - c[2]) / (a[2] - c[2])
        x0, y0, x1, y1 = cx + f * a[0] / a[2], cy - f * a[1] / a[2], cx + f * c[0] / c[2], cy - f * c[1] / c[2]
        if max(x0, x1) < -20 or min(x0, x1) > 560 or max(y0, y1) < -20 or min(y0, y1) > 980:
            continue
        m = max(abs(x0), abs(x1), abs(y0), abs(y1))
        if m > 20000:                                         # an end far beside the picture
            k = 20000 / m
            if max(abs(x0), abs(y0)) > 20000:
                x0, y0 = x1 + (x0 - x1) * k, y1 + (y0 - y1) * k
            else:
                x1, y1 = x0 + (x1 - x0) * k, y0 + (y1 - y0) * k
        o.append((x0, y0, np.linalg.norm(a), x1, y1, np.linalg.norm(c), w, *col, end))
    if o:
        K.beams(F.light(), F.material(), F.depth(), np.array(o, float))


def ridges(b=99.):
    """The front ends of the ridges from which the lasers come: (place, axes, red?)"""
    tops = {}
    for h in HOUSES:
        if h.lev == 0 or b >= (h.when or 0):
            tops[h.i] = h
    r = []
    for i in range(N):
        h = tops[i]
        A = h.axes()
        r.append((h.p + A[1] * (H_ + RH) * h.size + A[2] * D_ * h.size, A, h.red, h))
    return r


def lasers(b, lift, spread, gain, n=1, width=2.2, turn=0., far=260.):
    """lift: how steeply up they go; spread: how far apart one house's beams are; turn: all of them to one side."""
    rows = []
    for k, (p, A, red, h) in enumerate(ridges(b)):
        for m in range(n):
            a = turn + spread * (m - (n - 1) / 2) + (.0 if n > 1 else spread * math.sin(k * 2.1))
            d = A[2] * math.cos(a) * math.cos(lift) + A[0] * math.sin(a) * math.cos(lift) + A[1] * math.sin(lift)
            rows.append((p, p + d * far, width, np.asarray(CY if red else PK) * gain, .12))
    return rows


def fan(b, k, gain, n=5, wide=1.2, col=None, lift=.35, width=2.4):
    """The k-th house of the front row throws a fan of light over the people."""
    p, A, red, h = ridges(b)[k]
    rows = []
    for m in range(n):
        q = wide * (m / (n - 1) - .5) * 2
        d = A[2] * .55 * math.cos(q) + A[0] * math.sin(q) + A[1] * (lift + math.cos(q))
        rows.append((p, p + d / np.linalg.norm(d) * 300, width, np.asarray(col if col is not None else CY if red else PK) * gain, .1))
    return rows


def pulses(b, hits=HITS, speed=150., col=CY, gain=1.5, breadth=2.2, high=.5, n=6, place=(0., 8.), alt=PK):
    """The rings of pressure on the quay."""
    j = int(np.searchsorted(hits, b + 1e-6)) - 1
    rows = []
    for k in range(max(0, j - n + 1), j + 1):
        r = (b - hits[k]) * BAR * speed
        if r > 170:
            continue
        c = col if k % 2 == 0 or alt is None else alt
        rows.append((place[0], place[1], 10 + r, breadth * (1 + r / 90), gain * math.exp(-r / 110.), *c, high))
    return np.array(rows, float) if rows else np.zeros((0, 9))


# ==================================================================== the set in the town
ORIGIN, U_, Y_, W_ = np.array((75., .6, 178.)), np.array((1., 0., 0.)), np.array((0., 1., 0.)), np.array((0., 0., 1.))
BASE = np.array((U_, Y_, W_))
QUAY = (0., 48., 160.)


def outside(e):
    """The same lens in the real town."""
    return Eye(ORIGIN + e.p @ BASE, R=e.R @ BASE, fov=e.fov, k=0., cx=e.cx, cy=e.cy)


NIGHT = dict(NOGRID=1, Z=(.010, .006, .055), H=(.090, .022, .175), MC=(.16, .16, .44), A=(.05, .05, .20), G=(.02, .02, .06), SEA=(.012, .022, .090), WIN=5., LAMP=1.6, FOG=.018, F=(.04, .015, .12), GLINT=1.4)
TINT = np.array((.62, .74, 1.12), np.float32)
GRID = dict(NOGRID=1, WX=20., WZ=20.)


def town(s, b, i, e, wire, gain=1., look=None, **k):
    """The real town from there, in the page (light, material, distance)."""
    v = Q.moment(s, b, i, outside(e), mood="wire" if wire else "town", look={**(GRID if wire else NIGHT), **(look or {})}, **k)
    C, M, Z = Q.taken(v)
    if gain != 1:
        C *= gain
    if not wire:
        C *= TINT
    return C, M, Z


def stage(s, b, i, e, E, wire, HS=None, RG=None, quay=1., lit=.5, mirror=.75, gain=1., back=1., look=None, grid=.32, mist=None):
    """Town, wall and quay."""
    C, M, Z = town(s, b, i, e, wire, back, look)
    P = np.zeros(16)
    P[0], P[1], P[2], P[3], P[4:7], P[7] = float(wire), lit, b, quay, QUAY, mirror
    P[8] = (.0085 if wire else .0032) if mist is None else mist
    P[9:12] = (0., .012, .008) if wire else (.060, .018, .110)
    P[12], P[13], P[14] = gain, grid, 1.
    K.scene(C, M, Z, e.pack(540, 960), wall(s, b, i, E) if HS is None else HS, pulses(b, col=GREEN if wire else CY, alt=None if wire else PK) if RG is None else RG, P)
    return C, M, Z


# ==================================================================== flights
class Way:
    """Through all the keys, never beyond them (between two keys it does not overshoot), and softened a little: a drone has weight."""

    def __init__(self, t, v, soft=.13):
        t = self.t = np.asarray(t, float)
        v = self.v = np.asarray(v, float).reshape(len(t), -1)
        self.soft = soft
        h, d = np.diff(t)[:, None], np.diff(v, axis=0) / np.diff(t)[:, None]
        m = np.zeros_like(v)
        if len(t) > 2:
            w1, w2 = 2 * h[1:] + h[:-1], h[1:] + 2 * h[:-1]
            with np.errstate(divide="ignore", invalid="ignore"):
                q = (w1 + w2) / (w1 / d[:-1] + w2 / d[1:])
            m[1:-1] = np.where(d[:-1] * d[1:] > 0, q, 0.)
        m[0], m[-1] = d[0], d[-1]
        self.m = m

    def at(self, x):
        t = self.t
        x = min(max(x, t[0]), t[-1])
        k = min(max(int(np.searchsorted(t, x, "right")) - 1, 0), len(t) - 2)
        h = t[k + 1] - t[k]
        u = (x - t[k]) / h
        a, b = self.v[k], self.v[k + 1]
        return a + (b - a) * u * u * (3 - 2 * u) + h * u * (1 - u) * ((1 - u) * self.m[k] - u * self.m[k + 1])

    def __call__(self, x):
        w = min(self.soft, max(0., x - self.t[0]), max(0., self.t[-1] - x))
        if w < 1e-4:
            return self.at(x)
        return sum(self.at(x + w * k / 3) * g for k, g in zip(range(-3, 4), (1, 2, 3, 4, 3, 2, 1))) / 16


def track(*keys):
    """keys: (bar, place, what it looks at, half angle, roll)."""
    f = Way([k[0] for k in keys], [(*k[1], *k[2], k[3], k[4] if len(k) > 4 else 0.) for k in keys])

    def eye(b, cy=.5):
        q = np.asarray(f(b), float).ravel()
        return Eye(q[:3], to=q[3:6], fov=float(q[6]), roll=float(q[7]), k=0., cy=cy)
    return eye


def calm(eye, b0, b1, wide=.17):
    """The same flight, but the lens turns as evenly as a crane: places and looks are means over a third of a bar (never beyond a cut)."""
    def f(b):
        w = min(wide, max(0., b - b0), max(0., b1 - b))
        if w < 1e-3:
            return eye(b)
        E = [(eye(b + w * k / 5), 6 - abs(k)) for k in range(-5, 6)]
        n = sum(g for _, g in E)
        fw, up = sum(e.R[2] * g for e, g in E), sum(e.R[1] * g for e, g in E)
        fw = fw / np.linalg.norm(fw)
        up = up - fw * (up @ fw)
        up /= np.linalg.norm(up)
        return Eye(sum(e.p * g for e, g in E) / n, R=np.array((np.cross(fw, up), up, fw)), fov=sum(e.fov * g for e, g in E) / n, k=0.)
    return f


T3 = [h for h in HOUSES if h.i == 3]
TOP = max(T3, key=lambda h: h.lev)
TOPC, TOPN, TOPR = cone(TOP)


def before(c, n, r, x, y, w):
    """A place before a membrane, measured in its radius."""
    right = np.array((n[2], 0., -n[0]))
    return c + r * (x * right + y * Y_ + w * n)


DEEP = -(.3224 + .10) / (1 - K.CAP)                          # where all the membranes in membranes end


def swing(b):
    """Beside the axis, more and more, and round it: so one looks into the depth of the tube."""
    a, w = .25 + .95 * ss(b, 61., 63.6), 1.7 * (b - 61.) + .7
    return a * math.sin(w), .85 * a * math.cos(w)


def sway(b):
    return .16 * math.sin((b - 61.) * 1.3)


# ---------------------------------------------------------------- 55: plugged in, one by one
TICK = [55., 55.125, 55.25, 55.375, 55.5]
FIRST = {4: 55., 5: 55.125, 3: 55.25, 6: 55.375, 2: 55.5}
GLIDE = calm(track((54.9, (-8., 6., 34.), (0., 10.5, 4.), 27, .05), (55.25, (-3., 6.6, 44.), (2., 11., 5.), 27, .02), (55.6, (1., 7.2, 62.), (1., 12.5, 6.), 27, -.02), (56., (3., 7., 80.), (0., 14., 8.), 26, -.02), (56.45, (0., 6.8, 84.), (-2., 13.5, 7.), 26, .0),
              (57., (-9., 7., 74.), (-3., 12., 6.), 26, .04), (57.6, (-6., 12., 64.), (2., 9., 10.), 26, .0), (58.1, (9., 14., 58.), (8., 8., 12.), 26, -.05), (58.6, (20., 9., 47.), (22., 10., 9.), 26, -.04), (59.1, (14., 7.6, 39.), (6., 10., 6.), 26, .03),
              (59.6, (2., 7.3, 41.), (-3., 13., 6.), 26, .02), (60., (0., 9., 48.), (0., 21., 6.), 27, 0.), (60.3, (-1., 20., 54.), (-4., 33., 6.), 27, 0.), (60.6, (-5., 39., 52.), (-11., 50., 6.), 26, .0),
              (60.82, before(TOPC, TOPN, TOPR, 1.0, -.6, 7.2), TOPC - (0., 3., 0.), 24, .0), (61., before(TOPC, TOPN, TOPR, *swing(61.), 3.4), before(TOPC, TOPN, TOPR, 0, 0, DEEP), 23, sway(61.))), 54.9, 61.)


def s_plug(s, b, i, E):
    e = GLIDE(b)
    said = sum(ss(b, w, w + .05) for w in (55.625, 55.735, 55.85)) / 3
    C, M, Z = stage(s, b, i, e, E, True, lit=1., back=.05 + .30 * ss(b, 55.55, 56.), grid=.10 + .25 * said, RG=np.zeros((0, 9)))
    if said > 0:
        near = np.digitize(PPL[:, 1], (52, 78))
        n = 1 + int(b >= 55.735) + int(b >= 55.85)
        crowd(s, b, e, E, True, only=near >= 3 - n, hits=[99.], arms=.3, aisle=1.9)


def s_chords(s, b, i, E):
    e = GLIDE(b)
    stage(s, b, i, e, E, True, lit=1., back=.55)
    crowd(s, b, e, E, True, aisle=1.9)
    a, j = age(b, CHORD)
    if j >= 0:
        cast(e, fan(b, (j * 4 + 3) % 9, 1.1 * math.exp(-a / .24), 5, .95 + .25 * math.exp(-a / .10), GREEN))


def s_toms(s, b, i, E):
    e = GLIDE(b)
    stage(s, b, i, e, E, True, lit=1., back=.55)
    crowd(s, b, e, E, True, aisle=1.9)


# ---------------------------------------------------------------- 61 to 64: a speaker in a speaker in a speaker
def level(b):
    """How many membranes deep the lens hangs: an even fall that comes to rest when only the voice is left."""
    return 4 * (b - 61.) if b < 63.3 else 9.2 + .8 * (1 - math.exp(-(b - 63.3) * 5))


def throat(e, V, wire):
    Q.canvas()
    Z = F.depth()
    Z[:] = 1e9
    P = np.zeros(4)
    P[0] = float(wire)
    K.throat(F.light(), F.material(), Z, e.pack(540, 960), V, P)


def nest(b, q, n, hole, disp, amp, ph, light, wire, turn=0., fresh=0., mist=.10, off=(0., 0.), fov=23., roll=0., cols=None, near=0., wood=TAR):
    size = K.CAP ** q
    w = DEEP + (3.4 - near - DEEP) * size
    e = Eye(np.array((off[0] * size, off[1] * size, w)), to=np.array((0., 0., DEEP)), fov=fov, k=0.)
    e.R = Eye(np.zeros(3), to=np.array((-off[0], -off[1], -(3.4 - DEEP))), fov=fov, roll=roll, k=0.).R
    paper, rim, cap = cols or (BLUE_, CY, GOLD_)
    V = np.array((n, hole, disp, amp, ph, light, *paper, *rim, *cap, turn, fresh, mist, *wood, *rim, *(BLUE_, CY, GOLD_)[0], *CY, *GOLD_), float)
    throat(e, V, wire)


def s_names(s, b, i, E):
    q = level(b)
    a, j = age(b, NAME)
    if b < 63.5:
        hole = out(b, NAME[j], NAME[j] + .05, 2.) if j >= 0 else 0.
        n, hole = (j + 1, 0.) if hole >= 1 else (j, hole)
        disp = .22 * math.exp(-a / .07) - .10 * math.exp(-((a - .16) / .07) ** 2)
        nest(b, q, n, hole, disp, .020 * E("voice", b), b * 80, .30 + .9 * math.exp(-a / .12), True, turn=.55 * b * TAU / 4, fresh=1.2 * math.exp(-a / .10), off=swing(b), roll=sway(b))
    else:                                                     # nothing but the voice
        v = E("voice", b)
        breath = -.16 * ss(b, 63.80, 63.99)
        nest(b, q, 12, 0., breath, .035 * v, b * 60, .06 + .55 * v, True, turn=.55 * 63.5 * TAU / 4, fresh=0., off=swing(b), roll=sway(b))


# ---------------------------------------------------------------- 64: blown out of it
OUT_ = 64.24
OVER = 69.                                                   # here is a clean cut
ROUND = calm(track((OUT_, before(TOPC, TOPN, TOPR, 0, 0, 3.4), TOPC, 23, 0.), (64.45, before(TOPC, TOPN, TOPR, .5, -.1, 8.5), TOPC - (0, 1.5, 0), 24, .01), (64.8, (-6, 57, 82), (-13, 45, 6), 26, .03), (65.25, (4, 40, 112), (-4, 27, 8), 27, .02),
                   (65.7, (14, 20, 102), (0, 19, 9), 27, -.03), (66.1, (16, 8.6, 78), (7, 15, 8), 27, -.03), (66.45, (30, 8.2, 60), (34, 13, 12), 28, .0), (66.8, (58, 9.5, 54), (58, 14, 20), 28, .03), (67.15, (84, 15, 32), (50, 18, 4), 29, .06), (67.5, (76, 23, -10), (32, 23, -4), 29, .08),
                   (67.85, (46, 29, -42), (12, 27, -6), 28, .06), (68.2, (12, 33, -50), (0, 30, 10), 27, .02), (68.55, (0, 33.5, -22), (0, 24, 50), 27, 0.), (69., (0, 30, 18), (0, 4, 66), 27, 0.)), OUT_, OVER)
AMONG = calm(track((69., (-34, 7.4, 52), (-20, 17, 9), 27, -.03), (69.5, (-25, 7.0, 64), (-14, 18, 8), 27, -.01), (70., (-14, 6.8, 78), (-8, 20, 8), 28, .0), (70.5, (-5, 7.2, 93), (-3, 22, 8), 30, .01), (71., (2, 9.5, 108), (0, 23, 9), 32, .01), (71.5, (6, 12.5, 118), (0, 23, 10), 33, .01), (72., (9, 15.5, 126), (0, 23, 10), 33, .01)), OVER, 72.)


def FLIGHT(b):
    return ROUND(b) if b < OVER else AMONG(b)


def siren(b, E, b0, b1):
    if not hasattr(E, "_glide"):
        E._glide = {}
    if (b0, b1) not in E._glide:
        E._glide[b0, b1] = E.glide("lead", b0, b1)
    return E._glide[b0, b1](b)


def s_drop(s, b, i, E):
    if b < OUT_:
        u = (b - 64.) / (OUT_ - 64.)
        q = 2 * (1 - u) ** 1.15
        n = max(1, int(math.ceil(q + 1.6 * (1 - u) - .02)))
        n, hole = (n, 0.) if u < .55 else (0, 1 - ss(u, .55, .95))    # the gold cap closes behind us
        k = 1 - u
        nest(b, q, n, hole, .30 * k, .02, b * 90, 1.1, False, turn=1.2 * u, fresh=.5, off=tuple(v * k for v in swing(64.)), roll=sway(64.) * k, mist=.05,
             cols=(PINK_, PK, CREAM))
        return
    e = FLIGHT(b)
    k = blow(b, KICK, .16)
    lit = .28 + .85 * k
    up = 0.
    if 67.4 <= b < 68.06:
        up = siren(b, E, 67.4, 68.)
    slide = ss(b, 70.74, 71.)
    stage(s, b, i, e, E, False, lit=lit, gain=1.05 * (1 - .45 * slide))
    crowd(s, b, e, E, False, lit=lit, aisle=1.9)
    if 67.4 <= b < 68.06:
        cast(e, lasers(b, .06 + 1.15 * up, .30 + .35 * up, .9, 3, 2.2))
    else:
        half = claps(b) % 2                                    # on every clap they stand differently
        bend = .12 + .10 * math.sin(b * TAU / 4) if half else .34
        cast(e, lasers(b, bend * (1 - 1.4 * slide), .55, .55 + .75 * k, 1, 2.4, turn=.5 * math.sin(b * TAU / 2)))


# ---------------------------------------------------------------- 71: four towers jump
def s_stabs(s, b, i, E):
    a, j = age(b, STAB)
    e = FLIGHT(b)
    quiet = ss(b, 71.36, 71.39) * (1 - ss(b, 71.49, 71.5))
    lit = (.22 + 1.0 * math.exp(-a / .16)) * (1 - .9 * quiet)
    stage(s, b, i, e, E, False, lit=lit, gain=1.05 - .5 * quiet)
    crowd(s, b, e, E, False, lit=lit, hits=STAB, aisle=1.9)
    cast(e, fan(b, TOWERS[j], 1.3 * math.exp(-a / .17), 5, 1.0))


# ---------------------------------------------------------------- 72, 74, 76: the membrane sings; 73, 75, 77: it throws us back over the people
SINGER = {72: HOUSES[3], 74: next(h for h in HOUSES if h.i == 5 and h.lev == 1), 76: next(h for h in HOUSES if h.i == 3 and h.lev == 2)}
POSES = {72: [(.12, .42, 1.40, -.08, .45), (-.16, .16, 1.02, .06, .45), (.04, -.06, 1.10, .14, .45), (.0, .22, 1.70, .08, .45)],               # x, y, distance, roll, how far across the cap it looks
         74: [(-.14, .34, 1.45, .08, .45), (.20, .06, 1.05, -.06, .45), (-.02, -.10, 1.05, -.14, .45), (.0, .22, 1.70, -.08, .45)],
         76: [(.50, .10, 1.05, .10, .0), (.36, .40, .90, .06, .0), (.10, .46, 1.05, .02, .15), (.0, .22, 1.70, .0, .45)]}
DRIFT = {k: Way([0., .38, .70, 1.], v, soft=.16) for k, v in POSES.items()}


def pose(b0, b):
    """Where the lens is before the singing membrane (measured in its radius), where it looks, how it leans, its half angle, and the note."""
    a, j = age(b, [h for h in RIFF if int(h) == b0])
    x, y, d, roll, across = np.ravel(DRIFT[b0](b - b0))
    return np.array((x, y, d)), np.array((-across * x, -across * y, -.10)), float(roll), 30., j, a, math.exp(-a / .08) if j >= 0 else 0.


def facing(b0, b=None):
    """The same place in the set."""
    h = SINGER[b0]
    c, n, r = cone(h)
    p, t, roll, fov, *_ = pose(b0, b0 if b is None else b)
    return Eye(before(c, n, r, *p), to=before(c, n, r, *t), roll=roll, fov=fov, k=0.)


def between(e, f, t):
    """From one lens to the other: places straight, looks round."""
    A, B = e.R, f.R
    R = A * (1 - t) + B * t
    fw = R[2] / np.linalg.norm(R[2])
    up = R[1] - fw * (R[1] @ fw)
    up /= np.linalg.norm(up)
    return Eye(mix(e.p, f.p, t), R=np.array((np.cross(fw, up), up, fw)), fov=e.fov * (1 - t) + f.fov * t, k=0.)


def s_riff(s, b, i, E):
    b0 = int(b)
    p, t, roll, fov, j, a, push = pose(b0, b)
    high = HIGH[j] if j >= 0 else 0.
    loud = math.exp(-a / .20) if j >= 0 else 0.
    e = Eye(p, R=D.basis(t - p, roll, (0, 1, 0)), fov=fov, k=0.)
    red = SINGER[b0].red
    cols = (BLUE_, CY, GOLD_, PK) if red else (PINK_, PK, CREAM, CY)
    V = np.array((0, 0., .26 * push, .07 * loud, b * BAR * (30 + 26 * high), .25 + .8 * push, *cols[0], *cols[1], *cols[2], 0., 0., .06, *(RED if red else TAR), *cols[3], *cols[0], *cols[1], *cols[2]), float)
    throat(e, V, False)


def path_(b0, *keys):
    """The way back from that membrane. keys: (how far, place, what it looks at, half angle, roll)"""
    e = facing(b0, b0 + .9999)
    x, y, d, roll, across = np.ravel(DRIFT[b0](1.))
    return Way([0.] + [k[0] for k in keys], [(*e.p, *(e.p + e.R[2] * d * SINGER[b0].size * CONE), e.fov, roll)] + [(*k[1], *k[2], k[3], k[4]) for k in keys], soft=.10)


BACK = {73: path_(72, (.25, (-16., 8., 33.), (-17., 9., 8.), 28, .0), (.60, (-10., 7.4, 54.), (-9., 14., 8.), 27, .02), (1., (0., 7., 74.), (0., 19., 8.), 27, .03)),
        75: path_(74, (.25, (17., 27., 35.), (17., 22., 8.), 28, .02), (.60, (13., 28., 62.), (8., 11., 22.), 27, .05), (1., (3., 28., 88.), (-3., 10., 32.), 27, .04)),
        77: path_(76, (.25, (-15., 41., 35.), (-16., 34., 8.), 28, .0), (.60, (-7., 64., 66.), (-8., 20., 20.), 27, .03), (1., (0., 92., 92.), (0., 6., 40.), 27, .05))}


def backed_(b, b0):
    u = b - b0
    q = np.ravel(BACK[b0](u - .62 * math.sin(TAU * u) / TAU))  # slowly off, slowly to a rest
    return Eye(q[:3], to=q[3:6], fov=float(q[6]), roll=float(q[7]), k=0.)


BACKED = {k: calm(lambda b, k=k: backed_(b, k), k, k + 1., .12) for k in BACK}


def backed(b):
    return BACKED[int(b)](b)


def s_people(s, b, i, E):
    e = backed(b)
    k = blow(b, MAIN, .16)
    lit = .32 + .8 * k
    stage(s, b, i, e, E, False, lit=lit, gain=1.05)
    crowd(s, b, e, E, False, lit=lit, arms=.75, aisle=1.9, hits=PUSH)
    if b >= 77.4:
        up = siren(b, E, 77.4, 78.)
        cast(e, lasers(b, .06 + 1.3 * up, .30 + .3 * up, .95, 3, 2.2))
    else:
        cast(e, lasers(b, .20 + .14 * k, .5, .55 + .7 * k, 1, 2.4, turn=.5 * math.sin(b * TAU)))


# ---------------------------------------------------------------- 78 to 80: weightless
FLOAT = calm(track((78., (0., 92., 92.), (0., 6., 40.), 27, .05), (78.35, (0., 83., 78.), (-5., 48., 30.), 27, .03), (78.75, (0., 70., 64.), (-17., 60., 28.), 27, -.03), (79.15, (1., 61., 62.), (-18., 60., 26.), 27, -.05), (79.5, (1., 57., 76.), (-2., 58., 34.), 27, .0),
              (79.8, (0., 56., 94.), (0., 52., 54.), 27, -.03), (80., (0., 54., 99.), (0., 38., 57.), 27, -.06)), 78., 80.)
HANG = []
_r = np.random.default_rng(21)
for _k in range(17):                                          # (angle, height, how far, how it turns, size); where the lens leaves, in front, nothing hangs
    HANG.append((PI + PI * (-.74 + 1.30 * ((_k * .618) % 1.)), 20. + 62. * ((_k * .382 + .12) % 1.), 30. + 11. * (_k % 3) + _r.uniform(-3, 3), *_r.uniform(-1, 1, 3), .80 + .24 * _r.random()))
SWIM = np.array([(PI + PI * (-.8 + 1.5 * ((k * .618) % 1.)), _r.uniform(24., 88.), 9. + 15. * (k * .271 % 1.), _r.random(), _r.random(), _r.uniform(-1.6, 1.6)) for k in range(70)])


def lifted(b):
    """0 on the ground; every small slide of the synth lets everything rise a little."""
    return sum(1 - math.exp(-max(0., b - h) / .035) for h in LIFT) / len(LIFT)


def s_float(s, b, i, E):
    n, pull = lifted(b), lin(b, 79.60, 79.98) ** 1.9
    e = FLOAT(b)
    a, j = age(b, LIFT)
    k = math.exp(-a / .14)
    c0 = np.array((0., 56. - 48. * max(0., pull * 2 - 1), 56.))
    go, spin_ = ss(b, 78., 78.75), .34 * (b - 78.)
    rows = []
    for h, (t, y, r, s0, s1, s2, size) in zip(HOUSES, HANG):
        t = t + spin_
        q = np.array((r * math.sin(t), y + 10. * (n - .5) + 1.5 * math.sin(b * 3 + s0 * 9), r * math.cos(t))) + (0., 0., 52.)
        p = mix(h.p, q, go)
        p = mix(p, c0 + (p - c0) * .16, pull)
        w = n * (1 + 4 * pull)
        A = turned((1 - go) * h.yaw + go * (PI - t) + .40 * s0 * w, .35 * s1 * w, .55 * s2 * w)
        rows.append(row(p, A, mix(h.size, size, go), RED, GREEN, .24 * k + .10 * E("lead", b), .02 * k, b * 50, 1., .5 + .6 * k, .15 + .8 * E("lead", b), h.seed, .15 + .85 * k))
    C, M, Z = stage(s, b, i, e, E, True, HS=np.array(rows, float), RG=pulses(b, [78.], 120., GREEN, 1.7, 3., alt=None), lit=1., back=.30, quay=1. - ss(b, 78.3, 78.9), mirror=.3, grid=.15, mist=.0035, gain=1.45 + 1.0 * pull)
    t = SWIM[:, 0] + .5 * spin_
    p = np.stack([SWIM[:, 2] * np.sin(t), SWIM[:, 1] * go + (1 - go) * STANDS + 9 * (n - .5) * go, 52 + SWIM[:, 2] * np.cos(t)], 1)
    p = mix(p, c0 + (p - c0) * .12, pull)
    folk(e, p, .5 + .5 * np.sin(b * 7 + SWIM[:, 3] * 6.28), True, .9, .6, b * 1., GREEN, SWIM[:, 3], SWIM[:, 4], off=(.3 + 2.2 * SWIM[:, 4]) * n * (1 - pull), near=5., tilt=SWIM[:, 5] * go * (.45 * n + 2 * pull))


# ---------------------------------------------------------------- 80: the harbour is one speaker
BIG, BR = (0., 58.), 62.
NR = 16
CIRCLE = [(TAU * (k + .5) / NR, [1.0, .86, 1.10, .92, 1.04, .84, 1.12, .95][k % 8], k % 2 == 0, 1.5 + k * .77) for k in range(NR)]


def round_(b0, b1, *keys):
    """Flights round the great membrane. keys: (bar, angle in turns, distance, height, what it looks at: angle, distance, height, half angle, roll)"""
    f = Way([k[0] for k in keys], [k[1:] for k in keys])

    def eye(b):
        a, r, y, a2, r2, y2, fov, roll = np.ravel(f(b))
        p = np.array((BIG[0] + r * math.sin(a * TAU), y, BIG[1] + r * math.cos(a * TAU)))
        t = np.array((BIG[0] + r2 * math.sin(a2 * TAU), y2, BIG[1] + r2 * math.cos(a2 * TAU)))
        return Eye(p, to=t, fov=fov, roll=roll, k=0.)
    return eye


RISE80 = round_(80, 90, (79.9, 0., 18., 17., 0., 0., 0., 30, -.06), (80.2, .0, 30., 40., 0., 0., 0., 29, -.05), (80.6, .02, 52., 78., 0., 0., 0., 28, -.02), (81.1, .08, 70., 92., 0., 0., 0., 27, .02), (81.6, .20, 84., 78., .0, 0., 0., 27, .05),
                (82.05, .34, 96., 47., .40, 4., 2., 27, .06), (82.4, .425, 99., 21., .4375, 5., 5., 28, .03), (82.65, .4375, 89., 13.5, .4375, 0., 5., 29, .0), (82.95, .4375, 73., 11.5, .4375, -5., 5., 29, .0), (83.45, .4375, 44., 10.5, .4375, -18., 5., 29, .0),
                (83.95, .4375, 11., 18., .4375, -40., 5., 29, .0), (84.4, .445, -22., 13.5, .465, -62., 7., 29, .02), (84.8, .46, -41., 11., .53, -66., 8., 29, .03), (85.25, .505, -48., 9.5, .59, -66., 9., 29, .05), (85.7, .565, -49., 9., .645, -62., 8., 29, .045),
                (86.05, .615, -52., 11.5, .685, -47., 6., 29, .03), (86.4, .665, -56., 19., .71, -30., 3., 28, .01), (86.85, .70, -58., 33., .73, -14., 1., 28, .0), (87.2, .72, -56., 56., .735, 0., 0., 28, 0.), (87.6, .73, -46., 86., .735, 0., 0., 28, 0.),
                (88., .735, -30., 112., .74, 0., 0., 28, 0.), (88.4, .74, -25., 113., .74, 0., 0., 28, .02), (88.8, .75, -18., 92., .75, 0., 0., 28, .06), (89.2, .76, -10., 60., .76, 0., 0., 28, .10))
RISE80 = calm(RISE80, 79.98, 90.)


def struck(b):
    return KICK2 + LAST


ALL2 = KICK2 + LAST


PULLED = [88.23, 88.34, 88.45, 88.62]


def bowl(s, b, i, e, E, wire, lit, end=False):
    """The great membrane, its crown of houses, the town round it."""
    C, M, Z = town(s, b, i, e, wire, .55 if wire else 1.)
    a, j = age(b, ALL2)
    hit = slam(b, ALL2)
    power = 1.35 if b >= 87 else 1.
    bass = E("bass", b)
    disp = (.085 * hit + .030 * bass) * power
    amp = .0045 + .010 * bass * (b < 88)
    B = np.zeros(28)
    B[0:3], B[3], B[4], B[5], B[6] = (*BIG, BR), disp, amp, b * BAR * 40, .25 + 1.0 * blow(b, ALL2, .14)
    B[7:10], B[10:13], B[13:16] = (.16, .10, .75), CY if (int(b * 2) % 2 == 0 or b >= 87) else PK, (1., .62, .16)
    if b >= 88:
        B[6] *= .5
    k = 0
    for m in range(max(0, j - 5), j + 1):
        r = .22 + (b - ALL2[m]) * BAR * 1.75
        if r < 1.05:
            B[16 + 2 * k], B[17 + 2 * k] = r, 1.15 * math.exp(-r * .7)
            k += 1
    rows = []
    for n, (t, size, red, seed) in enumerate(CIRCLE):
        r = BR + 11.5
        x, z = BIG[0] + r * math.sin(t), BIG[1] + r * math.cos(t)
        A = turned(PI + t)                                    # they look to the middle
        A = np.array(((-math.cos(t), 0., math.sin(t)), (0., 1., 0.), (-math.sin(t), 0., -math.cos(t))))
        late = a - .10
        y = 3.4 * math.sin(PI * min(1., late / .16)) if 0 < late < .16 else 0.
        off = 1 - ss(b, PULLED[n % 4], PULLED[n % 4] + .05) if end else 1.
        rows.append(row((x, y, z), A, size, RED if red else TAR, CY if red else PK, .30 * slam(b, ALL2) + .12 * bass, .01, b * 60, off, (.5 + .9 * blow(b, ALL2, .16)) * off, bands(s, i, n) * off, seed,
                        (.15 + .95 * blow(b, ALL2, .13)) * off, BLUE_ if red else PINK_, GOLD_ if red else CREAM))
    P = np.zeros(16)
    P[0], P[1], P[2], P[8] = float(wire), lit, b, .0060 if wire else .0022
    P[9:12] = (0., .012, .008) if wire else (.060, .018, .110)
    P[12], P[14] = 1.05, 1.
    K.bowl(C, M, Z, e.pack(540, 960), np.array(rows), B, P)
    # those on it
    J = JUMPERS
    x = np.hypot(J[:, 0], J[:, 1])
    g = K.dish(x, disp, amp, B[5]) * BR
    hop = np.zeros(len(J))
    T = .40
    for m in range(max(0, j - 5), j + 1):
        t = (b - ALL2[m]) * BAR - x * .07
        mine = ((J[:, 2] * 3).astype(int) == m % 3) | (b >= 87)
        tt = np.clip(t / T, 0, 1)
        hop = np.where(mine & (t > 0), np.maximum(hop, 4 * tt * (1 - tt)), hop)
    high = (4.2 + 5.5 * J[:, 3]) * power
    p = np.stack([BIG[0] + J[:, 0] * BR, g + STANDS + hop * high, BIG[1] + J[:, 1] * BR], 1)
    if end:
        return
    ok = np.hypot(p[:, 0] - e.p[0], p[:, 2] - e.p[2]) > 2.2
    folk(e, p[ok], hop[ok], wire, .85, lit, b * 4, GREEN if wire else (.45, .55, 1.1), J[ok, 2], J[ok, 3], off=((hop * 1.6) ** 2)[ok], near=5., sing=sung(E, b, J[ok, 2]))


def crown(b, high, gain, turn=0., width=2.2):
    """From every house round the membrane one beam, and all of them meet high over its middle: a tent of light."""
    rows = []
    top = np.array((BIG[0], high, BIG[1]))
    for t, size, red, seed in CIRCLE:
        r = BR + 11.5 - D_ * size
        p = np.array((BIG[0] + r * math.sin(t), (H_ + RH) * size, BIG[1] + r * math.cos(t)))
        q = top + turn * 14. * np.array((math.cos(t), 0., -math.sin(t)))
        rows.append((p, p + (q - p) * .82, width, np.asarray(CY if red else PK) * gain, .12))
    return rows


def petals(b, gain=1., far=95.):
    a, j = (b - 87.) * 4 % 1., int((b - 87.) * 4)
    lift = 1.45 * (1 - out(a, 0., .85, 2.)) if j < 3 else 1.45 * a ** 1.5
    rows = []
    for t, size, red, seed in CIRCLE:
        r = BR + 11.5
        p = np.array((BIG[0] + r * math.sin(t), (H_ + RH) * size, BIG[1] + r * math.cos(t)))
        d = np.array((math.sin(t) * math.cos(lift), math.sin(lift), math.cos(t) * math.cos(lift)))
        rows.append((p, p + d * far, 2.6, np.asarray(CY if red else PK) * gain * (1 - .5 * a), .1))
    return rows


def s_big(s, b, i, E):
    e = RISE80(b)
    k = blow(b, MAIN, .15)
    lit = .32 + .75 * k
    bowl(s, b, i, e, E, False, lit)
    if b < 87:
        half = claps(b) % 2
        cast(e, crown(b, 48. + 20. * half + 26. * blow(b, BEEP, .16), .40 + .6 * k, math.sin(b * TAU / 2)))
    else:
        cast(e, petals(b))


def s_out(s, b, i, E):
    """The last ring takes the colour with it, and with every syllable four houses lose their plug."""
    e = RISE80(b)
    r = 4 + (b - 88.) * BAR * 330.
    bowl(s, b, i, e, E, True, 1., True)
    if r > 700:
        C = F.light()
        C *= 1.75 - .60 * ss(b, 88.62, 88.98) + .9 * blow(b, [89.], .2) * (b >= 89)
        return
    C2, M2, Z2 = (np.array(v) for v in (F.light(), F.material(), F.depth()))
    bowl(s, b, i, e, E, False, .4 + .6 * blow(b, ALL2, .2))
    K.reach(F.light(), F.material(), F.depth(), C2, M2, Z2, e.pack(540, 960), np.array((BIG[0], 0., BIG[1])), r, 1.2, np.array((.45, .95, 1.1)), 1.9)


# ==================================================================== all of it
CUTS = [61., 64., 69., 72., 73., 74., 75., 76., 77., 78., 80.]


def paint(s, b, i, E):
    f = (s_plug if b < 56 else s_chords if b < 60 else s_toms if b < 61 else s_names if b < 64 else s_drop if b < 71 else s_stabs if b < 72 else s_riff if b < 78 and int(b) % 2 == 0 else s_people if b < 78
         else s_float if b < 80 else s_big if b < 88 else s_out)
    f(s, b, i, E)


def computer_rave(s):
    E = ears(s)
    b0, b1 = s.b0, s.b1
    Q.show(s, b0, b1, lambda b, i: paint(s, b, i, E), expo=lambda b: 1.55, cut=lambda b: sum(b >= c for c in CUTS) % 2 == 1)
    for b, k in ((64., .5), (80., .25)):
        bang(s, b, k)
