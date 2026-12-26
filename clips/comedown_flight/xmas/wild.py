""""If you come down" without words: the drone (flight) and the party (rave)."""
import math

import numpy as np

from . import drone as D
from . import sign as G
from .air import BALL, CHURCH, HOUSES, MOOD, air, chase, cliffs, dive, fall, lake, loop, masts, orbit, paint, path, peaks, pin, planet, plunge, salvo, skim, storm, tint, well
from .ctl import IDX
from .demo import bars, box, clear, coppers, cube, deep, donut, dough, flames, map_roto, moire, pipe, plasma, rain, roto, screen, tower, tunnel, vivid, waves
from .drone import Drone, Eye, Sky, View, basis, fr, lin, night, ramp, smooth, surge, unit
from .ears import ears
from .flights import at, bang, closer, crashed, globe, nudge, pumped, quay, switched_off, switched_on
from .score import Span, ease, ease_out, halt, lasers, lerp, shed, stutter

PI, TAU = math.pi, 2 * math.pi

__all__ = ["comedown_flight", "comedown_rave"]


# ==================================================================== solid things for the wild places
PLAIN, GLOW, ROCK = 3, 4, 7
KEEP = {}


class Faces:
    """Faces with a picture on them, for the renderer (the same rows the town is made of)."""

    def __init__(self):
        self.v, self.n, self.a, self.start = [], [], [], []

    def begin(self):
        self.start.append(len(self.n))

    def add(self, P, kind, col, col2=(1, 1, 1), x=0.):
        P = np.asarray(P, float)
        n = len(P)
        N = np.sum([np.cross(P[i], P[(i + 1) % n]) for i in range(n)], axis=0)
        l = np.linalg.norm(N)
        if l < 1e-4:
            return
        u = unit(P[1] - P[0])
        q = np.zeros((5, 3))
        q[:n], q[n:] = P, P[-1]
        self.v.append(q); self.n.append(n); self.a.append([*(N / l), *P[0], *u, kind, *col, *col2, 0., 0., 0., x, 0., 0., 0., 0.])

    def send(self, slot, far=12000.):
        st = np.array(self.start + [len(self.n)], np.int32)
        v = np.array(self.v, np.float32)
        ball = np.zeros((len(st) - 1, 4), np.float32)
        for i in range(len(st) - 1):
            q = v[st[i]:st[i + 1]].reshape(-1, 3)
            m = (q.min(0) + q.max(0)) / 2
            ball[i] = *m, np.linalg.norm(q - m, axis=1).max()
        F = D.F
        D.lib.set_things(slot, F.hold(v.reshape(-1, 15), np.float32), F.hold(np.array(self.n, np.int32), np.int32), F.hold(np.array(self.a, np.float32), np.float32), F.hold(st, np.int32), F.hold(ball, np.float32), len(ball), len(self.n), 0, far)


LIGHT = np.array([-3352., 0., -40262.])                      # where the lighthouse of Kallur stands
TOWER = 58.                                                  # taller than it is, or nobody would see it


def lighthouse(F, p, h, r):
    """A round white tower with a red belt, a gallery and a lantern."""
    F.begin()
    n = 14
    w = np.arange(n) * TAU / n
    ring = lambda R, y: np.stack([p[0] + R * np.cos(w), np.full(n, p[1] + y), p[2] + R * np.sin(w)], 1)
    red, white, dark = (1., .05, .07), (.95, .90, .80), (.05, .05, .07)
    lv = [(-.10, 1.10, white), (.26, .94, white), (.261, .95, red), (.46, .84, red), (.461, .83, white), (.70, .74, white), (.701, 1.45, dark), (.75, 1.45, red)]
    for (a, ra, _), (b, rb, c) in zip(lv[:-1], lv[1:]):
        A, B = ring(ra * r, a * h), ring(rb * r, b * h)
        for i in range(n):
            j = (i + 1) % n
            F.add([A[j], A[i], B[i], B[j]], PLAIN, c, x=.42 if c is white else .62)
    F.add(ring(1.45 * r, .75 * h)[::-1], PLAIN, dark, x=.1) if n < 6 else None
    A, B, C, E = ring(.72 * r, .75 * h), ring(.72 * r, .90 * h), ring(1.05 * r, .90 * h), np.array([p[0], p[1] + 1.06 * h, p[2]])
    for i in range(n):
        j = (i + 1) % n
        F.add([A[j], A[i], B[i], B[j]], GLOW, (1., .74, .30), x=1.1)
        F.add([C[j], C[i], E], PLAIN, red, x=.62)


# ---------------------------------------------------------------- the gate of Drangarnir
GATE = np.array([-33990., 0., -6985.])
WAY = unit((-.862, 0., .507))                              # the way through it leads at the teeth, seen from the side


def hashed(a, *b):
    q = np.sin(np.asarray(a, float) * 127.1 + sum((k + 1) * 311.7 * np.asarray(v, float) for k, v in enumerate(b))) * 43758.5453
    return q - np.floor(q)


def soft(x, y, seed=0):
    """Smooth noise, 0 to 1."""
    i, j = np.floor(x), np.floor(y)
    u, v = x - i, y - j
    u, v = u * u * (3 - 2 * u), v * v * (3 - 2 * v)
    h = lambda a, b: hashed(a, b, seed)
    return (h(i, j) * (1 - u) + h(i + 1, j) * u) * (1 - v) + (h(i, j + 1) * (1 - u) + h(i + 1, j + 1) * u) * v


def gate_mesh(T=58):
    """Corners of the rock: along the arch, and round it."""
    t = np.linspace(0, 1, T)
    out = np.array([(-78, -6), (-74, 14), (-66, 34), (-58, 46), (-55, 64), (-40, 74), (-30, 92), (-14, 96), (-3, 112), (10, 104), (20, 88), (34, 84), (42, 66), (56, 58), (60, 38), (72, 26), (76, 8), (80, -6)], float)
    inn = np.array([(-30, -6), (-31, 12), (-28, 30), (-20, 46), (-8, 56), (6, 57), (17, 48), (25, 32), (29, 14), (30, -6)], float)

    def along(P):
        l = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(P, axis=0).T))])
        return np.stack([np.interp(t * l[-1], l, P[:, k]) for k in (0, 1)], 1)
    A, B = along(inn), along(out)
    loop = np.array([(0, .72), (.12, 1.), (.36, 1.08), (.62, 1.02), (.86, .86), (1., .5), (1.03, 0), (1., -.5), (.86, -.86), (.62, -1.02), (.36, -1.08), (.12, -1.), (0, -.72), (-.03, 0)])
    M = len(loop)
    P = np.zeros((T, M, 3))
    for j, (r, d) in enumerate(loop):
        q = A + (B - A) * r
        thick = 21 + 7 * soft(t * 9, np.full(T, 3.), 5) + 6 * np.exp(-(q[:, 1] / 20) ** 2)
        P[:, j, 0], P[:, j, 1], P[:, j, 2] = q[:, 0], q[:, 1], d * thick
    # beds of basalt: every few metres a ledge
    y = P[..., 1]
    bed = np.floor(y / 11.) + 3
    push = (hashed(bed, 2) - .5) * 5. + (soft(P[..., 0] * .11 + 40, y * .13 + P[..., 2] * .10 + 40, 1) - .5) * 9.
    side = np.sign(P[..., 2]) * (np.abs(P[..., 2]) > 4)
    P[..., 2] += side * push
    P[..., 0] += (hashed(np.arange(T)[:, None] * 1., np.arange(M)[None] * 1.) - .5) * 3.
    P[..., 1] = np.where(y > 0, y + (hashed(np.arange(T)[:, None] + 9., np.arange(M)[None] * 1.) - .5) * 3., y)
    x, z = P[..., 0], P[..., 2]                              # across the way, along the way
    right = np.array([-WAY[2], 0, WAY[0]])
    W = GATE + x[..., None] * right + np.stack([0 * y, P[..., 1], 0 * y], -1) + z[..., None] * WAY
    a, b, c, d = W[:-1], W[1:], np.roll(W, -1, 1)[1:], np.roll(W, -1, 1)[:-1]
    tri = np.concatenate([np.stack([a, b, c], 2).reshape(-1, 3, 3), np.stack([a, c, d], 2).reshape(-1, 3, 3)])
    mid = np.concatenate([np.repeat(((A + B) / 2)[:-1], M, 0)] * 2)            # the middle of the rock there, to tell inside from outside
    core = GATE + mid[:, :1] * right + np.stack([0 * mid[:, 0], mid[:, 1], 0 * mid[:, 0]], -1)
    n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    flip = np.einsum("ij,ij->i", n, tri.mean(1) - core) < 0
    tri[flip] = tri[flip][:, ::-1]
    return tri


def slices(tri, levels, off=.5):
    """Where these heights cut the triangles: rows of two ends."""
    n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-9
    out = []
    for y in levels:
        s = tri[:, :, 1] - y
        up = s > 0
        k = up.sum(1)
        for lone in (1, 2):
            m = np.flatnonzero(k == lone)
            if not len(m):
                continue
            i = np.argmax(up[m] if lone == 1 else ~up[m], axis=1)
            p, a, b = tri[m, i], tri[m, (i + 1) % 3], tri[m, (i + 2) % 3]
            sp, sa, sb = s[m, i], s[m, (i + 1) % 3], s[m, (i + 2) % 3]
            q0 = p + (a - p) * (sp / (sp - sa))[:, None]
            q1 = p + (b - p) * (sp / (sp - sb))[:, None]
            out.append(np.concatenate([q0 + n[m] * off, q1 + n[m] * off], 1))
    return np.concatenate(out) if out else np.zeros((0, 6))


def drawn(seg, col, fat=.5, lim=1.2):
    """Those ends as strokes of light."""
    n = len(seg)
    c = np.tile(np.asarray(col, float), (n, 1))
    return np.concatenate([seg, c, c, np.full((n, 1), fat), np.full((n, 1), lim)], 1)


# ---------------------------------------------------------------- Tindholmur: five teeth
TEETH = ((-34318., 262., 1.9, 5.5), (-34432., 188., 1.1, 3.2), (-34545., 214., 1.5, 3.0), (-34668., 150., 1.0, 2.6), (-34775., 172., 1.35, 2.8), (-34905., 112., .9, 2.4), (-35030., 84., .5, 1.6))      # x, height, how steep to the west and to the east


def teeth_heights(base, X, Z):
    """Slabs of rock that lean: a wall to the south, a long meadow to the north, deep gaps in between."""
    x, z = np.meshgrid(X, Z)
    ridge = np.zeros_like(X)
    for px, h, w, e in TEETH:
        d = X - px
        ridge = np.maximum(ridge, h - np.where(d < 0, -d * w, d * e) - 5 * (np.abs(d) < 0))
    ridge = np.maximum(ridge, 58 * np.clip((X + 35350) / 200, 0, 1) * np.clip((-34236 - X) / 50, 0, 1))
    ridge += (soft(X * .06, X * 0, 7) - .5) * 16 * (ridge > 40)
    line = -6618 + 20 * np.sin((X + 34600) * .011)
    d = z - line
    r = ridge[None]
    rough = (soft(x * .06, z * .012, 3) - .5) * 24 + (soft(x * .15, z * .05, 4) - .5) * 10
    south = r * np.clip(1 - np.clip(d - 3, 0, None) / (16 + .10 * r), 0, 1) ** .45
    north = r - np.clip(-d, 0, None) * (.55 + .0016 * r) + 10 * np.sin(np.clip(-d, 0, 260) * .045)
    h = np.where(d > 0, south, np.maximum(north, 0))
    h = h + rough * np.clip(h / 60, 0, 1) * np.clip(np.abs(d) / 25, 0, 1)
    h = np.where(h > 2, h, -4.)
    return np.maximum(h, base)


def teeth():
    """Vagar with the island as it really stands there, sharp, and the gate in front of it."""
    F = D.F
    lib = D.lib
    F.place("vagar")
    p = F.PLACES["vagar"]
    x0, x1, z0, z1, c = -35500., -34100., -7100., -6400., 2.
    if "teeth" not in KEEP:
        h = F.L_("vagar_h")
        X, Z = x0 + (np.arange(int((x1 - x0) / c)) + .5) * c, z0 + (np.arange(int((z1 - z0) / c)) + .5) * c
        u, v = (X - p["x0"]) / p["cell"] - .5, (Z - p["z0"]) / p["cell"] - .5
        i, j = u.astype(int), v.astype(int)
        a, b = (u - i)[None], (v - j)[:, None]
        g = lambda dj, di: h[np.ix_(j + dj, i + di)]
        base = (g(0, 0) * (1 - a) + g(0, 1) * a) * (1 - b) + (g(1, 0) * (1 - a) + g(1, 1) * a) * b
        q = base.copy()
        old = (Z[:, None] < -6500) & (Z[:, None] > -7000) & (X[None] > -35100)                       # the worn-down one makes room
        q[np.broadcast_to(old, q.shape)] = np.minimum(q, 18)[np.broadcast_to(old, q.shape)]
        KEEP["teeth"] = teeth_heights(q, X, Z).astype(np.float32)
        KEEP["gate"] = gate_mesh()
    h = KEEP["teeth"]
    lib.hole(1, x0 + 6, x1 - 6, z0 + 6, z1 - 6)
    lib.add_layer(F.hold(h, np.float32), None, h.shape[0], h.shape[1], x0, z0, c, 0)
    f = Faces()
    f.begin()
    for t in KEEP["gate"]:
        f.add(t, ROCK, (.19, .17, .17))
    f.send(1)


def kallur():
    D.F.place("kallur")
    LIGHT[1] = D.ground(LIGHT[0], LIGHT[2])
    f = Faces()
    lighthouse(f, LIGHT, TOWER, 7.)
    f.send(1)


OWN = dict(teeth=teeth, kallur=kallur)


def _go(place, old=D.go):
    """The places of this file are built when a flight comes to them."""
    if place in OWN:
        if D.HERE[0] != place:
            OWN[place]()
            D.HERE[0] = place
        return
    if D.HERE[0] != place:
        D.lib.drop_things(1)
    old(place)


if getattr(D.go, "__name__", "") != "_go":
    D.go = _go


def lamp():
    """Where the light of the lighthouse is."""
    return LIGHT + (0, TOWER * .825, 0)


def beams(a, power=1., long=2600., col=(1., .80, .42), n=5, wide=.030):
    """Two beams from the lighthouse, a (turns) round from the north."""
    p = lamp()
    out = []
    for m in (0, 1):
        for j in range(-n, n + 1):
            for k in (-1, 0, 1):
                w = TAU * (a + m / 2) + j * wide / n * 2.2
                d = np.array([math.sin(w), -.010 + k * wide * .5, -math.cos(w)])
                e = power * math.exp(-(j / n) ** 2 * 2.2 - k * k * .8) * .62
                q = np.asarray(col) * e
                last = p + d * 4.
                for f0, f1, l in ((1., .52, .10), (.52, .20, .32), (.20, 0., 1.)):
                    to = p + d * long * l
                    out.append([*last, *to, *(q * f0), *(q * f1), 2.6, .9])
                    last = to
    return np.array(out)


def gate_lines(ph=0., step=9., col=(.10, .95, .80), power=1.2, wave=None):
    """Contour lines on the gate. ph: how far they have climbed, in steps."""
    if "gate" not in KEEP:
        KEEP["gate"] = gate_mesh()
    y = (np.arange(-1, 14) + ph % 1) * step
    y = y[(y > .5) & (y < 116)]
    return drawn(slices(KEEP["gate"], y), np.asarray(col) * power, .45, 1.5)


# ==================================================================== the islands
def keyed(keys, soft=0.):
    """One number through these keys (bar, value), eased from each to the next."""
    t, v = zip(*keys)

    def f(b):
        if b <= t[0]:
            return v[0]
        if b >= t[-1]:
            return v[-1]
        i = int(np.searchsorted(t, b, side="right")) - 1
        return v[i] + (v[i + 1] - v[i]) * smooth((b - t[i]) / (t[i + 1] - t[i]))
    return f


def hit(b, hits, fall=.12, spb=4 * 60 / 134.):
    """1 on every one of these hits (bars), dying away; fall in seconds."""
    q = [a for a in hits if a <= b + 1e-6]
    return math.exp(-(b - q[-1]) * spb / fall) if q else 0.


# ---------------------------------------------------------------- what is heard
BAR = 4 * 60 / 134.                                          # seconds
BRIGHT = (0, 1, 6, 0, 1)                                     # gold and violet: with the green of the sky that is enough


def kicks(s, b0, b1):
    return [b / 4 for b in s.kicks if b0 - 1e-6 <= b / 4 < b1 - 1e-6]


def claps(s, b0, b1):
    return [b / 4 for b in s.snares if b0 - 1e-6 <= b / 4 < b1 - 1e-6]


def tune(s):
    """The melody of the second half as a height from 0 to 1, without gaps."""
    if not hasattr(s, "_tune"):
        e = ears(s)
        t = np.arange(47.9, 64.4, 1 / 200.)
        v = np.array([e.tone("voice", b) for b in t])
        ok = (v > 50) & (v < 64)
        v = np.interp(t, t[ok], v[ok])
        w = np.hanning(9)
        v = np.convolve(np.pad(v, 4, "edge"), w / w.sum(), "valid")
        s._tune = t, np.clip((v - 54.5) / 6.5, 0, 1)
    t, v = s._tune
    return lambda b: float(np.interp(b, t, v))


def stepped(hits, v, tau=.075):
    """A number that jumps to the next value on each of the hits."""
    def f(b):
        x = v[0]
        for h, w in zip(hits, v[1:]):
            if b < h - 1e-6:
                break
            x = x + (w - x) * (1 - math.exp(-(b - h) * BAR / tau))
        return x
    return f


def since(b, hits):
    """How long ago the last of them was, in seconds."""
    q = [a for a in hits if a <= b + 1e-6]
    return (b - q[-1]) * BAR if q else 99.


def pumping(s, power=1.7, low=.45, more=.80):
    """Northern lights that swell with the bass and duck under every kick."""
    e = ears(s)
    return lambda b: power * (low + more * e("bass", b))


def singing(s, power=1.8):
    """Northern lights that sing the melody: they rise and fall with it, and shine as loud as it is."""
    e, f = ears(s), tune(s)
    return lambda b: dict(AUR=power * (.42 + 1.15 * e("voice", b)), AUY=.09 + .36 * f(b))


def ring_of_light(b, hits, col, centre=(18., 46.), speed=430., power=1.3, wide=16., start=12.):
    """A ring of light that runs outwards over water and town from the last of the hits."""
    age = since(b, hits)
    if age > 3:
        return {}
    return dict(SX=centre[0], SZ=centre[1], SHR=start + speed * age, SHW=wide * (1 + 1.6 * age), SHA=power * math.exp(-age * 1.6), SH=tuple(np.asarray(col, float)))


def jump(b, hits, high=9., speed=300., wide=34., start=10.):
    """The houses jump as the shock of the last of the hits runs under them. For bend=, with the town flat."""
    age = min(since(b, hits), 9.)
    return (0., 20., 40., 0., -1., 0., 1e9, 4.2, high * math.exp(-age * 2.2), start + speed * age, wide, 0., .02, 0.)


def shells(rows, power=3., n=260, seed=5):
    """Fireworks by hand: bar, place, kind, size, colours."""
    return [(b, p, k, z, c, dict(n=n, power=power, seed=seed + 7 * j, rise=False)) for j, (b, p, k, z, c) in enumerate(rows)]


def strewn(hits, where, spread, size, power=3., seed=0, kinds=("chrys", "peony", "chrys", "ring"), colours=BRIGHT, n=260):
    """A shell on each of these hits, each in its own place."""
    out = []
    for j, b in enumerate(hits):
        r = np.random.default_rng(seed * 101 + j).uniform(-1, 1, 4)
        r[0] = (-1 if j % 2 else 1) * (.25 + .75 * abs(r[0]))
        w = np.asarray(where(b) if callable(where) else where, float)
        out.append((float(b), tuple(w + np.asarray(spread) * r[:3]), kinds[(j + seed) % len(kinds)], size * (1 + .2 * r[3]), (colours[j % len(colours)], colours[(j + 2) % len(colours)])))
    return shells(out, power, n, seed * 37 + 3)


def tilted(p, yaw=0., down=0., roll=0., fov=50.):
    """An eye that may look straight down without losing its way. yaw 0: north; down: from the horizon, radians."""
    h = np.array([math.sin(yaw), 0., -math.cos(yaw)])
    y = np.array([0., 1., 0.])
    r = np.cross(h, y)
    f, u = h * math.cos(down) - y * math.sin(down), h * math.sin(down) + y * math.cos(down)
    c, s = math.cos(roll), math.sin(roll)
    return Eye(p, R=np.stack([r * c + u * s, u * c - r * s, f]), fov=fov)


def only(f):
    """What of the light gets through: f(bar, x, y, sky) -> a factor for every point. x, y: from the middle, half a width is 1; sky: where there is nothing but sky."""
    grid = {}

    def go(b, i):
        a = D.F.light()
        if a.shape not in grid:
            h, w = a.shape[:2]
            y, x = np.mgrid[:h, :w].astype(np.float32)
            grid[a.shape] = (x + .5 - w / 2) / (w / 2), (h / 2 - y - .5) / (w / 2)
        m = f(b, *grid[a.shape], D.F.depth() > 1e8)
        if m is not None:
            a *= np.asarray(m, np.float32)[..., None]
    return go


def clean(b, i):
    """A point of light without a value would grow into a white block when the glow is laid over the picture: put it out."""
    a = D.F.light()
    bad = ~np.isfinite(a) | (np.abs(a) > 1e4)
    if bad.any():
        KEEP.setdefault("bad", []).append((round(b, 3), int(bad.sum()), [int(v) for v in np.argwhere(bad)[0]]))
        a[bad.any(-1)] = 0


def air(s, b0, b1, eye, _air=air, **o):
    """Every shot of these films, with that put out."""
    over = o.pop("over", None)

    def go(b, i):
        clean(b, i)
        if over:
            over(b, i)
    return _air(s, b0, b1, eye, over=go, **o)


# ==================================================================== the flight, scene by scene
def over_the_edge(s, a, b0, b1):
    """Dark. Every drum of the broken beat lights the wall of Kallur for a moment. A chord, silence, and it swells: straight up the wall, over the edge on the drop, and there is the lighthouse, and the whole sky."""
    e = ears(s)
    L = np.array((-3352., 219., -40262.))
    broken, H, hook = at(31, 0, 2, 4, 6, 7), kicks(s, b0, b1), e.hits("lead", b0, b1, .15)
    K = [(a, (-3290, 8, -40668), dict(to=(-3358, 128, -40330), fov=48)), (a + .5, (-3318, 9, -40600), dict(to=(-3356, 150, -40330), fov=50)), (a + .84, (-3344, 92, -40466), dict(to=(-3352, 250, -40330), fov=56)),
         (b0, (-3346, 262, -40425), dict(to=L + (0, 74, 0), fov=54)), (b0 + .22, (-3340, 303, -40416), dict(to=L + (0, 66, 0), fov=44)), (b0 + .9, (-3300, 300, -40404), dict(to=L + (0, 62, 0), fov=39)), (b1, (-3236, 288, -40372), dict(to=L + (0, 58, 0), fov=36))]
    f = Drone(K, bar=4 * s.spb, bank=0.)
    sky = pumping(s)
    turn = lambda b: .22 + .5 * surge(b, .85)
    flash = lambda b: max(hit(b, broken, .15) if b < 31.5 - 1e-6 else 0., 1.15 * hit(b, [31.5], .28))
    swell = lambda b: lin(b, 31.5, b0) ** 2.2

    def look(b, i):
        if b < b0 - 1e-6:
            return dict(AUR=.12 + 1.5 * flash(b) + .9 * swell(b), CONT=.14 + 2.5 * flash(b) + 2.2 * swell(b), CONTPH=-5. * swell(b), MOON=0., LAMP=2., CONTD=22.)
        return dict(AUR=sky(b), CONT=.9 + 1.0 * hit(b, H, .16) + 1.7 * e("voice", b), MOON=0., LAMP=2., CONTD=22.)

    def light(b, i):
        q = beams(turn(b), (1.5 * flash(b) + .5 * swell(b)) if b < b0 else .9 + .6 * hit(b, H, .2))
        p = f(b).p                                           # a beam that points at the lens must not blind it
        w = unit((q[:, 3:6] - q[:, 0:3]).mean(0) if False else p - lamp())
        d = q[:, 3:6] - q[:, 0:3]
        d /= np.linalg.norm(d, axis=1, keepdims=True) + 1e-9
        q[:, 6:12] *= np.clip((1 - d @ w) / .06, .06, 1)[:, None]
        return q
    air(s, a, b1, pumped(f, closer(s, broken + [31.5] + H, .06)), mood="isles", place="kallur", detail=2., look=look, lines=light,
        bangs=strewn(hook, (-3385, 440, -39960), (210, 60, 50), 205, 2.6, seed=3))
    return bang(s, b0, .7)


def through_the_gate(s, b0, b1):
    """The gate of Drangarnir, on the beat; behind it Tindholmur, and straight up its highest tooth into the sky."""
    e = ears(s)
    f = (b1 - b0) / 2
    K = [(0, (-33852, 15, -7057), dict(to=(-34020, 46, -6962), fov=46)), (.5 * f, (-33900, 18, -7034), dict(to=(-34130, 58, -6900), fov=48)), (.98 * f, (-33992, 25, -6984), dict(to=(-34420, 105, -6690), fov=52)),
         (1.36 * f, (-34096, 74, -6880), dict(to=(-34330, 190, -6640), fov=52)), (1.70 * f, (-34190, 196, -6764), dict(to=(-34330, 300, -6610), fov=55)), (2. * f, (-34290, 330, -6650), dict(to=(-34420, 560, -6480), fov=60))]
    H = kicks(s, b0, b1)
    sky = pumping(s)
    gold = (1., .50, .12)
    fill = at(b1 - 1, 14, 15)
    air(s, b0, b1, pumped(path(s, b0, K, bank=.0), closer(s, H + fill, .05)), mood="isles", place="teeth", detail=2.,
        lines=lambda b, i: gate_lines(surge(b, .9) * 2, 13., gold, 1.3 + 2.4 * hit(b, H, .20)), look=lambda b, i: dict(CO=(.14, .66, 1.), CONT=1.0 + 1.5 * hit(b, H, .16) + 1. * e("voice", b), AUR=sky(b), MOON=0., SEA=(.012, .055, .095), GLINT=.30, Z=(.024, .010, .100)),
        shine=.28, bangs=strewn(e.hits("lead", b0, b1 - .1, .15), (-34750, 760, -6500), (330, 90, 60), 300, 2.4, seed=4))
    return bang(s, b0 + f, .4)


SPACE = np.array([-12800., 66000., 12500.])                  # from here the whole country fills the picture


def down(b0, b1, start=SPACE, end=(-30., 300., 60.), fov=(27.5, 50.), turn=.10, tilt=.06, ease_=.35):
    """From space to the harbour, every bit of time the same factor nearer; the lens opens on the way."""
    a, z = np.asarray(start, float), np.asarray(end, float)
    l0, l1 = math.log(a[1]), math.log(z[1])

    def eye(b):
        u = lin(b, b0, b1)
        w = u * u * (3 - 2 * u) * ease_ + u * u * (1 - ease_) if ease_ > 0 else u
        y = math.exp(lerp(l0, l1, w))
        m = (y - z[1]) / (a[1] - z[1])
        p = z + (a - z) * m
        p[1] = y
        return Eye(p, to=(p[0] + 1e-3, 0, p[2] - tilt * y - 1), roll=TAU * turn * (1 - w), fov=lerp(*fov, w ** .8))
    return eye


def sonar(b, eye, hits, col, power=1.):
    """A ring of light that runs out from the harbour over the whole country, on every kick; as fast in the picture from any height."""
    age = since(b, hits)
    if age > 2:
        return {}
    v = eye(b)
    wide = v.p[1] * math.tan(math.radians(v.fov))
    r = wide * (.03 + 3.0 * age)
    return dict(SX=0., SZ=0., SHR=r, SHW=wide * .055, SHA=power * math.exp(-age * 2.6), SH=tuple(np.asarray(col, float)))


VILLAGES = ((-7000, -26500), (13500, -18500), (-29800, -5200), (4500, 7800), (-21500, 18500), (-15500, 27500), (-24500, 52500), (-19000, 60500), (-12000, -21500), (18500, -27500), (-3000, -9500), (-38500, -6500), (9500, -31500), (-26500, -18500), (-6500, 13000))


def country_fire(hits, eye, scale=.16, seed=1, power=3., near=True):
    """Every village has its own fireworks: a shell over one of them on each of these hits, as large in the picture from any height."""
    out, last = [], -1
    for j, b in enumerate(hits):
        v = eye(b + .1)
        wide = v.p[1] * math.tan(math.radians(v.fov))
        foot = v.p + v.R[2] * (v.p[1] / max(-v.R[2][1], .2))
        q = [(abs((x - foot[0]) / wide) + abs((z - foot[2]) / wide * .6), k) for k, (x, z) in enumerate(VILLAGES) if abs(x - foot[0]) < .75 * wide and abs(z - foot[2]) < 1.2 * wide and k != last]
        r = np.random.default_rng(seed * 57 + j)
        if q:
            k = q[int(r.integers(len(q)))][1]
            last, (x, z) = k, VILLAGES[k]
        else:
            x, z = foot[0] + wide * r.uniform(-.55, .55), foot[2] + wide * r.uniform(-.8, .8)
        out.append((b, (x, wide * .10, z), ("chrys", "peony", "chrys", "ring")[j % 4], wide * scale * 2 * r.uniform(.85, 1.2), (BRIGHT[j % 5], BRIGHT[(j + 2) % 5])))
    return shells(out, power, 260, seed * 11)


def lines_apart(v):
    """Contour lines as far apart as suits the height one looks from; the coast is always one of them."""
    return 1500. / 2 ** max(0, min(4, math.floor(math.log2(52000. / max(v.p[1], 1.)) * .62 + .001)))


def home(s, b0, b1):
    """The whole country from space: its coasts swell with the bass, every kick runs over it as a ring of light, its villages answer the chords. And down into the streets of the capital."""
    e = ears(s)
    H = kicks(s, b0, b1)
    fill = at(39, 11, 13, 14, 15)
    g = down(b0 - .25, 39.55)
    near = stepped(fill, (1., .80, .64, .50, .39), .05)
    eye = pumped(g, near)
    air(s, b0, b1, pumped(eye, closer(s, H, .045)), mood="map", far=300000., detail=1.5,
        look=lambda b, i: dict(CONT=(1.0 + 1.5 * e("bass", b) + 2.2 * hit(b, [b0], .35)) * ramp(b, 38.9, 38.0), CONTD=lines_apart(eye(b)), CO=(.10, .95, .80), MOON=0., GLINT=.30, Z=(.004, .004, .016), H=(.004, .006, .020), SEA=(.014, .055, .15), LAMP=5.2 + 5. * hit(b, claps(s, b0, b1), .12), **sonar(b, eye, H, (.20, .85, 1.), .9)),
        lines=lambda b, i: curtains(b, (.5 + .9 * e("bass", b)) * ramp(b, b0 + 1.4, b0 + .9)) if b < b0 + 1.4 else (), bangs=country_fire(e.hits("lead", b0, 38.6, .15), eye, .13))
    nudge(s, fill)
    return bang(s, b0, .5)


def columns(b, hits, rows, col=(.10, 1., .75), high=240., fat=2.6, fall=.34):
    """Shafts of light that shoot up from the streets: on every one of the hits the next few of them. rows: places (x, z)."""
    out = []
    for j, h in enumerate(hits):
        age = (b - h) * BAR
        if age < -1e-6 or age > 1.1:
            continue
        up = high * (1 - math.exp(-age / .05))
        e = 1.5 * math.exp(-age / fall)
        for k in range(4):
            x, z = rows[(j * 3 + k) % len(rows)]
            y = max(D.ground(x, z), 0.)
            c = np.asarray(col) * e
            out.append([x, y, z, x, y + up * .5, z, *c, *(c * .6), fat, 2.2])
            out.append([x, y + up * .5, z, x, y + up, z, *(c * .6), *(c * .0), fat, 2.2])
    return np.array(out) if out else ()


STREETS = ((30, 44), (6, 6), (62, 20), (-20, -30), (44, -36), (12, -62), (-44, -70), (24, -100), (-70, -96), (-10, -120), (-104, -140), (-40, -150), (40, -140), (-90, -60), (0, -170), (-130, -100))


def wire_flight(s, b0, b1, end=(-60., 9., -14.)):
    """The town as a machine sees it. Low over its roofs; every kick runs through it as a wave that lifts the houses; the low drums send light up from the streets. In the end down between the houses, and look up."""
    e = ears(s)
    H = kicks(s, b0, b1)
    toms = [b + v / 16 for b in range(int(b0), int(b1)) for v in (3, 6, 11, 14)]
    f = (b1 - b0) / 4
    c = (CHURCH[0], 27., CHURCH[2])
    K = [(0, (118, 22, 134), dict(to=(84, 10, 88), fov=52)), (.55 * f, (82, 21, 86), dict(to=(54, 8, 44), fov=54)), (1.1 * f, (48, 21, 38), dict(to=(22, 6, -12), fov=56)), (1.7 * f, (17, 23, -20), dict(to=(-14, 12, -80), fov=56)),
         (2.25 * f, (-18, 22, -70), dict(to=c, fov=54)), (2.75 * f, (-55, 20, -90), dict(to=c, fov=50)), (3.15 * f, (-88, 25, -84), dict(to=(-76, 26, -118), fov=52)), (3.45 * f, (-100, 30, -76), dict(to=(-66, 12, -30), fov=60)),
         (3.76 * f, (-76, 15, -44), dict(to=(-60, 32, -8), fov=72)), (4. * f, end, dict(to=(end[0], 60, end[2] - 4), fov=80))]
    g = path(s, b0, K, bank=.02, surge=.35)
    eye = pumped(g, closer(s, H, .05))

    def look(b, i):
        p = g(b).p
        age = since(b, H)
        return dict(WX=p[0], WZ=p[2], WBAND=60 + 620 * (age / .22) ** 1.5, WIN=2.5 + 7 * hit(b, claps(s, b0, b1), .12))
    air(s, b0, b1, eye, mood="wire", expo=2.2, look=look, bend=lambda b: jump(b, H, 7., 330., 30., 20.), lines=lambda b, i: columns(b, toms, STREETS))


def looking_up(s, b0, b1, stop=47.):
    """Between the houses, looking up: the northern lights swell with the bass, the chords burst in the middle of them, the houses round the rim jump on the kicks.
    Then the drums are gone, and the lights of the town with them. Only the sky goes on, with the chord that rises. Four hits, and quarter by quarter the town is back."""
    e = ears(s)
    H = kicks(s, b0, stop + .05)
    toms = [b + v / 16 for b in range(int(b0), int(stop)) for v in (3, 6, 11, 14)]
    back = at(47, 12, 13, 14.5, 15.5)
    base = well(b0, b1, (-60., 9., -14.), (-60., 9., -24.), turns=1.0, fov=(80., 90.), su=.7)
    calm = lambda b: b if b < stop + .06 else stop + .06 + (b - stop - .06) * .30
    sky = pumping(s, 1.9)
    dark = stop + .25

    def f(b, x, y, sky_):
        if b < dark:
            return None
        a = (np.arctan2(x, y) / TAU + .125) % 1
        lit = np.zeros_like(x)
        for j, h in enumerate(back):
            if b >= h - 1e-6:
                lit = np.where(np.floor(a * 4) == j, 1.1 + 1.7 * math.exp(-(b - h) * BAR / .10), lit)
        fade = math.exp(-(b - dark) * BAR / .07)
        return np.where(sky_, 1., .03 + .97 * fade * (lit == 0) + lit)

    def look(b, i):
        rise = lin(b, dark, back[0])
        a = sky(b) if b < dark else lerp(.75, 2.6, rise ** 1.5) if b < back[0] else 1.5 + .9 * hit(b, back, .15)
        return dict(AUR=a, LAMP=.9 + 1.6 * hit(b, claps(s, b0, stop), .12), FLOOD=.12, AUY=.20 + (.34 * rise ** 1.4 if b < back[0] else .34 * (1 - ramp(b, back[0], b1))), WIN=5. + 6. * hit(b, claps(s, b0, stop), .12) + 5. * hit(b, toms, .08) * (b < stop))
    air(s, b0, b1, pumped(lambda b: base(calm(b)), closer(s, H + back, .045)), mood="disco", look=look, bend=lambda b: jump(b, H, 5., 200., 26., 4.) if b < dark else jump(b, [0], 0.),
        bangs=strewn(e.hits("lead", b0, stop, .11), (-58, 172, -20), (84, 30, 84), 92, 2.6, seed=2), over=only(f), shine=.15)
    return bang(s, b0, 1.)


def hoops(b, hits, where, r=105., mid=(228., 40.), col=(.08, 1., .60), power=1., n=44):
    """Rings of light across the tunnel, one for every hit: the lens goes through it on the hit. where: bar -> how far along it is."""
    out = []
    w = np.arange(n + 1) * TAU / n
    y, z = mid[0] + r * np.sin(w), mid[1] + r * np.cos(w)
    for h in hits:
        far = b - h
        if far > .02 or far < -.95:
            continue
        x = where(h)
        e = power * (.22 + 1.1 * math.exp(far * 5.)) * lin(far, -.95, -.6)
        c = np.asarray(col) * e
        P = np.stack([np.full(n + 1, x), y, z], 1)
        out.append(np.concatenate([P[:-1], P[1:], np.tile(c, (n, 2)), np.full((n, 1), 3.2), np.full((n, 1), 1.6)], 1))
    return np.concatenate(out) if out else ()


def folding(s, b0, b1):
    """The second groove. On every kick the town folds further up over the harbour, until its streets hang overhead; the melody bursts in front of it, high notes high. Then it rolls up altogether, and we fly through."""
    e, f = ears(s), tune(s)
    H = kicks(s, b0, b1)
    m = b0 + 2.
    R = stepped(H[:10], (760., 520., 400., 330., 290., 262., 250., 242., 236., 231., 228.), .10)
    shut = stepped([h for h in H if h >= m - .4][:6], (4.2, 4.6, 5.0, 5.4, 5.8, 6.0, 6.1), .12)
    K = [(0, (-46, 58, 250), dict(to=(20, 118, -60), fov=50)), (.9, (-34, 60, 214), dict(to=(20, 178, -60), fov=55)), (1.5, (-10, 116, 142), dict(to=(-60, 214, -60), fov=58)), (1.95, (40, 196, 54), dict(to=(-300, 226, -10), fov=60)),
         (2.35, (-10, 222, 24), dict(to=(-600, 226, 8), fov=61)), (3., (-200, 223, 22), dict(to=(-900, 226, 10), fov=61, roll=-.35)), (4., (-560, 222, 20), dict(to=(-1300, 226, 10), fov=60, roll=-1.1))]
    rail = path(s, b0, K, bank=0.)
    eye = pumped(rail, closer(s, H, .055))
    notes = e.hits("voice", b0, b1)
    fire = []
    for j, b in enumerate(notes):
        v = f(b + .05)
        if b < m - .1:
            p, z = (-70 + 150 * fr((b - b0) * .5 + .02), 74 + 150 * v, 40 - 60 * v), 62.
        else:
            q = eye(b).p
            a = TAU * (.05 + .55 * v) + 2.1 * (j % 2)
            p, z = (q[0] - 230, 226 + 70 * math.sin(a), 24 + 70 * math.cos(a)), 52.
        fire.append((b, p, ("chrys", "peony", "chrys")[j % 3], z, (BRIGHT[j % 5], BRIGHT[(j + 2) % 5])))
    wave = lambda b: {} if b < m else ring_of_light(b, H, (1., .56, .16), (eye(b).p[0] - 60., -640.), 1700., .75, 26.)
    air(s, b0, b1, eye, mood="map", reflect=False, bend=lambda b: (1., 20., 40., 0., -1., 0., R(b), shut(b), 0., 0., 40., 0., .02, 0.),
        look=lambda b, i: dict(WIN=9., LAMP=4.4 + 3.2 * e("voice", b) + 4.0 * hit(b, claps(s, b0, b1), .10), GLINT=.30, **singing(s)(b), **wave(b)), shine=.3, bangs=shells(fire, 2.5),
        lines=lambda b, i: hoops(b, kicks(s, m + .4, b1 + .01), lambda h: float(rail(h).p[0]), power=.7 + .8 * e("voice", b)) if b > m - .3 else ())
    return bang(s, b0, 1.)


GOLD = ((1., .55, .08), (1., .36, .04), (1., .70, .20), (1., .20, .30), (1., .50, .10))
SOLO = np.array((18., 72., 46.))                             # where the ball hangs over the harbour


def dotted(cols, then=None):
    """The mirror ball throws its lights in these colours only. Call it from bend=, that is the last thing before a picture is drawn."""
    c = np.array(cols, np.float32)
    D.lib.dot_colours(D.F.fp(c), len(c))
    return then


def painted(s, b0, b1):
    """The town as a machine sees it, and a melody that paints it: as far as the note carries, the wire turns into golden windows and lamps, and the houses dance to what is heard.
    Every kick runs through it as a wave. Then it holds its breath, and out of the harbour comes the ball."""
    e, f = ears(s), tune(s)
    H = kicks(s, b0, b1)
    hold = b1 - .42
    s.look.lights = np.array(GOLD, np.float32)
    K = [(0, (-92, 40, 116), dict(to=(34, 20, 14), fov=42)), (1.3, (-34, 44, 142), dict(to=(38, 20, 12), fov=41)), (2.5, (34, 60, 142), dict(to=(34, 26, 4), fov=43)), (3.58, (16, 88, 118), dict(to=(14, 62, 10), fov=49)), (4., (10, 97, 106), dict(to=(0, 87, 7), fov=50))]
    reach = lambda b: 20. + 74. * e("voice", b) * (.45 + .75 * f(b)) + 12. * hit(b, H, .12)
    up = lambda b: ease_out(lin(b, hold, b1 - .06))
    lens = pumped(path(s, b0, K, bank=.03, surge=.3), closer(s, H, .055))
    for a, z, o in ((b0, hold, {}), (hold, b1, dict(ball=dict(at=lambda b: (18., lerp(-60., 102., up(b)), 46.), r=25), TREEL=.30, LBR=2.0, LG=1.4, GLOSS=.9))):
        air(s, a, z, lens, mood="wire", expo=2.1, look=lambda b, i: {**dict(WX=36., WZ=10., WRAD=reach(b), WBAND=900., EQ=.75, LAMP=6. + 3. * hit(b, claps(s, b0, b1), .1), WIN=9., MC=(.14, .18, .36), A=(.05, .07, .16)), **singing(s, 1.5)(b)},
            bend=lambda b: jump(b, H, 8., 300., 34., 12.), **o)


def everything(s, b0, b1):
    """All of it. The ball bursts, and we fly through its mirrors into the fireworks over the town; then the lens is turned down, the horizon curls up, and the town is a little globe in the northern lights."""
    e, f = ears(s), tune(s)
    H = kicks(s, b0, b1)
    m = b0 + 1.5
    where = Drone([(b0, (10, 97, 106)), (b0 + .22, (12, 112, 66)), (b0 + .62, (6, 176, 14)), (b0 + 1.5, (-34, 190, -96)), (b0 + 2.3, (-48, 158, -58)), (b1, (-40, 128, -20))], bar=BAR, bank=0.)
    way = np.array((-.10, 0., -1.))

    def eye(b):
        q = surge(b, .45)
        w = smooth(lin(b, m, m + .85))
        u = lin(q, m, b1)
        return tilted(where.p(q), -.10 + TAU * .62 * u * w, lerp(.10 + .32 * smooth(lin(b, b0 + .12, b0 + .7)), PI / 2 - .015, w), -.24 * math.sin((b - b0) * PI * 1.1) * (1 - w), lerp(50., 96. - 8. * smooth(lin(b, m + .9, b1)), w))
    fire = []
    r = np.random.default_rng(8)
    notes = sorted(e.hits("voice", b0 + .05, b1) + [h for h in H if h >= m or h < b0 + .01])
    for j, b in enumerate(notes):
        if b < m + .1:
            p = where.p(b + .25) + way * r.uniform(110, 170) + np.array((1., 0., 0.)) * (30 + 44 * r.uniform()) * (1 if j % 2 else -1) + (0, -30 + 74 * f(b + .05), 0)
            z = 52 * r.uniform(.8, 1.2)
        else:
            a = TAU * (j * .381)
            d = r.uniform(300, 390)
            p, z = np.array([-40 + (d + 90) * math.sin(a), 210 + 210 * f(b + .05), -20 + (d + 90) * math.cos(a)]), 130.
        fire.append((b, tuple(p), ("chrys", "peony", "ring", "chrys", "crackle")[j % 5], z, (BRIGHT[j % 5], BRIGHT[(j + 2) % 5])))
    gone = b0 + .62
    for a, z, o in ((b0, gone, dict(ball=dict(at=SOLO + (0, 30, 0), r=25), TREEL=.30, LBR=1.6, LG=1.3, GLOSS=.9)), (gone, b1, {})):
        air(s, a, z, pumped(eye, closer(s, H, .055)), mood="map", reflect=False, far=300000.,
            look=lambda b, i: dict(LAMP=5. + 4. * hit(b, claps(s, b0, b1), .1), **singing(s, 1.9)(b)), bangs=shells(fire, 2.5), bend=lambda b: jump(b, H, 10., 300., 40., 10.), **o)
    q = Span(s, b0, gone)
    a = q.beat / 4 - b0
    q.set(CHUNK=2.4 * (1 - np.exp(-a / .20)), CHSPIN=2.2 * (1 - np.exp(-a / .2)), RAD=.5 + .8 * a, OSC=0.)
    return bang(s, b0, .30)


LANES = (dict(x=-43000., z=(-52000., 80000.), sway=5000., low=6000., high=36000., ph=0.), dict(x=18500., z=(-62000., 72000.), sway=5000., low=6000., high=36000., ph=2.4))


def curtains(b, power=1., lanes=LANES, foot=(.05, 1., .46), head=(.50, .10, 1.), n=150, up=0.):
    """Northern lights as one sees them from space: rays that stand on moving lines beside the country."""
    out = []
    for j, l in enumerate(lanes):
        m = int(n * (l["z"][1] - l["z"][0]) / 50000.)
        u = np.linspace(0, 1, m)
        z = l["z"][0] + (l["z"][1] - l["z"][0]) * u
        w, q = b * 1.1 + l["ph"], z / 20000.
        x = l["x"] + l["sway"] * (np.sin(q * 1.0 + w * .8) + .42 * np.sin(q * 2.6 - w * 1.1 + 1.)) + 900 * np.sin(q * 7. + w * 1.7)
        i = np.arange(m)
        ray = .5 + .5 * np.sin(i * 7.18 + 1.7 * np.sin(i * .37 + w * 2.)) * np.sin(i * .61 - w * 2.6)
        gap = np.clip(.70 + .55 * np.sin(q * .9 + w * .8 + l["ph"]), .15, 1) * np.minimum(1, np.minimum(u, 1 - u) / .08)
        e = (power * gap * (.25 + .75 * ray))[:, None]
        low = l["low"] * (1 + up)
        tall = (l["high"] - l["low"]) * (.50 + .50 * ray)
        f, k = np.asarray(foot, float), np.asarray(head, float)
        at_ = lambda v: np.stack([x, low + tall * v, z], 1)
        stops = ((0., f * 1.15), (.12, f * .80), (.45, f * .20 + k * .22), (1., k * 0.))
        for (v0, c0), (v1, c1) in zip(stops[:-1], stops[1:]):
            out.append(np.concatenate([at_(v0), at_(v1), c0 * e, c1 * e, np.full((m, 1), 260.), np.full((m, 1), 1.6)], 1))
    return np.concatenate(out)


def the_country(s, b0, b1, last=63.):
    """The globe opens into streets of gold, and up it goes, until the whole country lies between two curtains of northern lights. The last three kicks are for all of it. It stands."""
    e, f = ears(s), tune(s)
    H = kicks(s, b0, last) + at(63, 0, 4, 8)
    a, z = np.array((-40., 128., -20.)), np.array((-12800., 57000., 33000.))
    top = last - .08

    def eye(b):
        q = surge(b, .30) if b < last else b
        u = lin(q, b0, top)
        w = lerp(u, smooth(u), .6) ** 1.15
        y = math.exp(lerp(math.log(a[1]), math.log(z[1]), w))
        p = a + (z - a) * (y - a[1]) / (z[1] - a[1])
        p[1] = y * (1 + .03 * max(0., b - last))
        late = smooth(lin(b, b0 + 1.7, top + .1))
        return tilted(p, -.10 + TAU * .62 + (TAU * .38 + .10) * smooth(lin(b, b0, b0 + 2.4)), PI / 2 - .015 - .41 * late, 0., 88. + (29. - 88.) * smooth(lin(b, b0, b0 + 1.6)))
    g = np.asarray(s.look.glow, float)
    notes = [b for b in e.hits("voice", b0, last) if b < last - .1]
    big = [(63., (-9000, 9000, -4000), "chrys", 23000, (0, 4)), (63.25, (-24000, 8000, 26000), "chrys", 18000, (4, 1)), (63.25, (6000, 9000, -17000), "peony", 16000, (1, 5)),
           (63.5, (-12000, 16000, 2000), "willow", 40000, (0, 0)), (63.5, (-22000, 9000, 44000), "willow", 20000, (0, 0)), (63.5, (7000, 12000, -22000), "kamuro", 24000, (0, 4))]

    def look(b, i):
        up = ramp(b, b0 + .9, b0 + 1.7)
        k = singing(s, 1.9)(b) if b < last else dict(AUR=1.9 * (.5 + .7 * (e("bass", b) if b < 64 else .8)), AUY=.25)
        return dict(CONT=(1.2 + 1.4 * (e("bass", b) if b < 64 else .85)) * ramp(b, b0 + 1.22, b0 + 1.6), CONTD=lines_apart(eye(b)), CO=(.10, .95, .80), MOON=0., GLINT=.30, SEA=(.014, .055, .15), LAMP=5. + 5. * up + 4. * hit(b, claps(s, b0, last), .12),
                    Z=(.012, .020, .085), H=(.016, .040, .150), FOG=.002, **k, **sonar(b, eye, H, (1., .62, .20), .8))
    air(s, b0, b1, pumped(eye, closer(s, H, .055)), mood="map", far=300000., detail=1.5, reflect=False, look=look,
        lines=lambda b, i: curtains(b, (.45 + 1.1 * (e("voice", b) if b < 63 else e("bass", b) if b < 64 else .85)) * ramp(b, b0 + 1.6, b0 + 2.4)), bangs=country_fire(notes, eye, .13, 3) + shells(big, 1.05, 340, 900))
    return bang(s, b0, .4)


def comedown_flight(s):
    """The islands on New Year's Eve, in eight breaths. Out of the dark up the wall of Kallur (31), through the gate of Drangarnir and the teeth of Tindholmur (34), down from space into the streets of Torshavn (36);
    the town as a machine sees it (40), looking up from between its houses until the lights fail (44); it folds up and we fly through it (48), the melody paints it (52), everything at once, until the town is a little globe (56);
    and up again, until the whole country is one picture (60)."""
    over_the_edge(s, s.b0 - .01, 32, 34)
    through_the_gate(s, 34, 36)
    home(s, 36, 40)
    wire_flight(s, 40, 44)
    looking_up(s, 44, 48)
    folding(s, 48, 52)
    painted(s, 52, 56)
    everything(s, 56, 60)
    the_country(s, 60, s.b1)


# ==================================================================== the party
HOT = ((1., .60, .10), (1., .10, .34), (1., .66, .18), (1., .14, .40), (1., .52, .08), (1., .10, .34))      # gold and rose, nothing else
HUNG = np.array((2., 44., 70.))                              # where the ball hangs over the quay


def slam(H):
    """What a ball does that hears the drums: 0 on every kick, thrown up again, and down like a hammer on the next one."""
    H = np.asarray(sorted(H), float)

    def f(b):
        j = int(np.searchsorted(H, b + 1e-6, side="right")) - 1
        if j < 0:
            return 1.
        if j + 1 >= len(H) or H[j + 1] - H[j] > .6:
            return smooth(lin(b, H[j], H[j] + .16))
        u = (b - H[j]) / (H[j + 1] - H[j])
        return smooth(min(u / .46, 1.)) * (1 - max(0., (u - .74) / .26) ** 2)
    return f


def angles(cuts, eyes):
    """The same moment from another side: the lens changes its place on each of the cuts."""
    cuts = np.asarray(sorted(cuts), float)
    return lambda b: eyes[int(np.searchsorted(cuts, b + 1e-6, side="right")) % len(eyes)](b)


def stand(p, to, fov=46., roll=0., move=(0., 0., 0.), b0=0.):
    p, to, move = np.asarray(p, float), np.asarray(to, float), np.asarray(move, float)
    return lambda b: Eye(p + move * (b - b0), to=to, fov=fov, roll=roll)


def aside(hits, eye, side=1, power=2., size=.40, far=330., x=(.42, .84), y=(.72, 1.34), colours=(0, 1), seed=5, n=300):
    """A shell on each of these hits, high up and all on one side of what is in the middle (one on each side would make ears of them), seen from wherever the lens is. x, y and size: half a picture's width is 1."""
    rows = []
    for j, b in enumerate(hits):
        v = eye(b + .06)
        r = np.random.default_rng(seed * 91 + j).uniform(0, 1, 3)
        q = np.array((side * lerp(*x, (r[0] + j * .5) % 1), lerp(*y, (r[1] + j * .38) % 1)))
        if v.fov < 70:
            w = math.tan(math.radians(v.fov))
            d = v.R[2] + v.R[0] * (w * q[0]) + v.R[1] * (w * q[1])
        else:                                                # as the fisheye sees it
            l = np.linalg.norm(q)
            a, w = math.radians(v.fov) * l, .9
            d = v.R[2] * math.cos(a) + (v.R[0] * q[0] + v.R[1] * q[1]) * (math.sin(a) / l)
        rows.append((float(b), tuple(v.p + d * far), ("chrys", "peony", "chrys")[j % 3], w * far * size * (.85 + .35 * r[2]), (colours[j % len(colours)],) * 2))
    return shells(rows, power, n, seed * 13)


def ball_like(s, b0, b1, swell=.30, **o):
    """Gold, and its mirrors spread with the bass."""
    e = ears(s)
    q = Span(s, b0, b1)
    bass = np.array([e("bass", v) for v in q.beat / 4])
    q.set(**(dict(RAD=swell * bass, LBR=1.5 + 1.1 * bass) | o))
    return q


GILT = dict(TREEL=.30, LG=1.4, GLOSS=.9)


ROSY = dict(AU1=(1., .08, .40), AU2=(.50, .06, .80))         # northern lights in the colour of the party


def before_midnight(s, b0, b1):
    """Dark. The town is out on the quay and stands still. Every drum of the broken beat throws light into the sky; a chord, silence, and high up there is a point of gold, and it falls: the ball drops, and it lands on midnight."""
    e = ears(s)
    broken = at(31, 0, 2, 4, 6, 7)
    u = lambda b: lin(b, 31.5, 32.)
    flash = lambda b: hit(b, broken, .16) if b < 31.5 - 1e-6 else .9 * hit(b, [31.5], .22)
    drop = lambda b: np.array((8., 58. + 330. * (1 - u(b) ** 2.2), 76.))

    def eye(b):
        w = smooth(lin(b, 31.42, 31.62)) * (1 - smooth(lin(b, 31.72, 32.)))
        return Eye((-34 + 4 * (b - 31), 13, 186), to=(14, 62 + 92 * w, 70), fov=50)
    for a, z, o in ((b0, 31.5, {}), (31.5, b1, dict(ball=dict(at=drop, r=20), LBR=2.2, **GILT))):
        air(s, a, z, pumped(eye, closer(s, broken + [31.5], .05)), mood="disco", reflect=False, shine=.3, CROWD=1., ARMS=0., JUMP=0.,
            look=lambda b, i: dict(AUR=.10 + 1.7 * flash(b) + .9 * u(b) ** 2, AUY=.10 + .22 * u(b), LAMP=.6 + 3. * flash(b), WIN=1. + 7 * flash(b), **ROSY), bend=lambda b: jump(b, broken, 5., 200., 26., 4.), **o)
    q = Span(s, 31.5, b1)
    q.set(ARMS=.9 * np.clip((q.beat / 4 - 31.6) / .35, 0, 1))


def the_drop(s, b0, b1):
    """Midnight. The ball bursts on the water, once and for all, and what it hits stands up: with every kick the town folds further up behind the people, until its streets of gold hang over their heads. A chord is a firework, a voice is a laser."""
    e = ears(s)
    H = kicks(s, b0, b1)
    fill = at(35, 14, 15)
    R = stepped(H[:14], (1100., 760., 560., 450., 385., 340., 310., 288., 272., 260., 250., 243., 237., 233., 231.), .10)
    K = [(0, (-30, 13, 186), dict(to=(14, 62, 70), fov=50)), (1.2, (-42, 14, 138), dict(to=(-14, 74, 50), fov=52)), (2.4, (-46, 24, 88), dict(to=(-16, 112, 10), fov=55)), (3.4, (-43, 56, 40), dict(to=(-20, 180, -60), fov=58)), (4., (-40, 88, 14), dict(to=(-24, 260, -70), fov=60))]
    lens = path(s, b0, K, bank=0.)
    gone = b0 + .62
    for a, z, o in ((b0, gone, dict(ball=dict(at=(8., 58., 76.), r=20), LBR=2.4, **GILT)), (gone, b1, {})):
        air(s, a, z, pumped(lens, closer(s, H + fill, .06)), mood="map", reflect=False, shine=.25, CROWD=1., ARMS=.9, JUMP=1.2,
            look=lambda b, i: {**dict(LAMP=4. + 3. * e("bass", b) + 4. * hit(b, claps(s, b0, b1) + fill, .11), GLINT=.3, SEA=(.05, .012, .045)), **ring_of_light(b, H, (1., .08, .32), (8., 60.), 520., 1.3, 13.)},
            bend=lambda b: (1., 20., 40., 0., -1., 0., R(b), 4.2, 9. * hit(b, H, .18), 40. + 420. * min(since(b, H), 3.), 40., 0., .02, 0.), bangs=aside(e.hits("lead", b0, b1, .15), lens, 1, 2., .26, seed=3), **o)
    q = Span(s, b0, gone)
    a = q.beat / 4 - b0
    q.set(CHUNK=2.6 * (1 - np.exp(-a / .16)), CHSPIN=2.2 * (1 - np.exp(-a / .2)), RAD=.4 + .8 * a)
    for a, z in chops(b0, b0 + 3):
        lasers(s, a, z, "star", 1.15)
    return bang(s, b0, 1.)


def piano(s, b0, b1):
    """The old town in lines of rose, played like a piano: every house is a key and stands as high as its own note is loud. The kicks run out through it as rings, and it turns faster and faster, until the fill throws it round in four jerks."""
    e = ears(s)
    H = kicks(s, b0, b1)
    fill = at(b1 - 1, 11, 13, 14, 15)
    jerk = stepped(fill, (0., .10, .20, .30, .42), .07)
    c = np.array((34., 16., 20.))

    def eye(b):
        u = lin(b, b0, b1)
        a = TAU * (-.10 + .10 * u + .16 * u ** 3 + jerk(b))
        r, y = lerp(112., 74., smooth(u)), lerp(30., 44., smooth(u))
        return Eye(c + (r * math.sin(a), y - 4, r * math.cos(a)), to=c + (0, 9, 0), fov=40, roll=-.10 * math.sin(PI * u))
    air(s, b0, b1, pumped(eye, closer(s, H + fill, .06)), mood="wire", expo=2.2, reflect=False, shine=.3, bangs=aside(e.hits("lead", b0, b1 - .4, .15), eye, -1, 2., .34, seed=36),
        look=lambda b, i: {**dict(WI=(1., .10, .38), WX=c[0], WZ=c[2], WBAND=40. + 640. * (since(b, H) / .24) ** 1.5, EQ=1.15, LAMP=1.4, WIN=4. + 9. * hit(b, claps(s, b0, b1) + fill, .11), Z=(.020, .002, .014), H=(.05, .008, .030), SEA=(.020, .003, .014)),
                           **ring_of_light(b, H, (1., .42, .08), (c[0], c[2]), 330., .65, 6.)}, bend=lambda b: jump(b, H + fill, 13., 300., 34., 12.))
    return bang(s, b0, .5)


def rolled_up(s, b0, b1):
    """The town has rolled up altogether, and we fly through it with everybody dancing at the front of it; it swirls round us, on every kick a ring of light comes past, the low drums make the streets flare."""
    e = ears(s)
    H = kicks(s, b0, b1)
    toms = [b + v / 16 for b in range(int(b0), int(b1)) for v in (3, 6, 11, 14)]
    K = [(0, (150, 226, 34), dict(to=(-600, 226, 20), fov=58)), (1., (-60, 226, 30), dict(to=(-800, 226, 18), fov=58, roll=-.25)), (2.5, (-430, 224, 24), dict(to=(-1200, 226, 14), fov=59, roll=-1.0)), (4., (-860, 224, 20), dict(to=(-1700, 226, 10), fov=60, roll=-2.3))]
    rail = path(s, b0, K, bank=0.)
    air(s, b0, b1, pumped(rail, closer(s, H, .06)), mood="map", reflect=False, shine=.25, CROWD=1., ARMS=.9, JUMP=1.2,
        look=lambda b, i: dict(LAMP=4.2 + 2.6 * e("bass", b) + 4.4 * hit(b, toms, .09), GLINT=.3, SEA=(.05, .012, .045)), bend=lambda b: (1., 20., 40., 0., -1., 0., 231., 6.1, 10. * hit(b, H, .18), 30. + 500. * min(since(b, H), 3.), 44., 0., .02, 0.),
        lines=lambda b, i: hoops(b, kicks(s, b0 + .25, b1 + .01), lambda h: float(rail(h).p[0]), 120., (228., 24.), (1., .08, .34), .9 + .7 * e("lead", b)))
    for a, z in chops(b0, b0 + 2) + [(b0 + 2., b1)]:
        lasers(s, a, z, "tunnel", .9)
    return bang(s, b0, .6)


def on_the_quay(s, b0, b1, eyes, cuts=(), rest=HUNG, throw=16., power=2., side=1, lase=(), kind="fan", singer=False, r=25., notes=(), size=.40, crowd=1., mood="disco", swell=.30, dots=2., leap=9., bend=None, light=None, **o):
    """The party. The ball comes down on every kick like a hammer: a ring of light runs out over the water, the houses jump, the people jump. The bass spreads its mirrors. A chord is a firework, a voice is a laser."""
    e, f = ears(s), tune(s)
    H = kicks(s, b0, b1)
    fly = slam(H)
    rest = np.asarray(rest, float)
    where = lambda b: rest + (0, throw * fly(b) + (26. * (f(b) - .4) if singer else 0.), 0)
    C = claps(s, b0, b1)
    voice = "voice" if singer else "bass"
    air(s, b0, b1, pumped(angles(cuts, eyes), closer(s, H + C, .06)), mood=mood, dots=1., shine=.3, ball=dict(at=where, r=r), CROWD=crowd, ARMS=.85, JUMP=1.15, **GILT,
        look=lambda b, i: {**dict(DOTS=dots * (.25 + .85 * e(voice, b)), LAMP=1.8 + 3.4 * hit(b, C, .11), WIN=4. + 5. * hit(b, H, .10), AUR=0., GLINT=.3), **ring_of_light(b, H, (1., .08, .32), (rest[0], rest[2]), 330., .95, 9.), **(light(b) if light else {})},
        bangs=aside(notes, angles(cuts, eyes), side, power, size, seed=int(b0)), bend=lambda b: dotted(HOT[:2], bend(b) if bend else jump(b, H, leap, 300., 34., 12.)), **o)
    ball_like(s, b0, b1, swell)
    for a, z in lase:
        lasers(s, a, z, kind, 1.15)


def chops(b0, b1):
    """When the voice says ah."""
    return [(b + u / 16, b + v / 16) for b in range(int(b0), int(b1)) for u, v in ((5, 8), (13, 16))]


def lights_out(s, b0, b1):
    """A kick, a clap, and the town is gone: its houses sink into the ground, its lights are out. Only the sky goes on, a rose light that rises with the chord. Four hits: shafts of light shoot up, and with each of them a quarter of the houses is back."""
    back = at(47, 12, 13, 14.5, 15.5)
    dark = 47.27
    level = stepped(back, (0., .34, .60, .86, 1.25), .05)
    rise = lambda b: lin(b, dark, back[0])
    H = [47., 47.25]

    def shafts(b, i):
        q = [columns(b, [h], [((-1) ** (j + k) * (14 + 22 * k + 9 * j) + 10, 20 - 26 * k) for k in range(4)], ((1., .50, .10), (1., .10, .36))[j % 2], 430., 4.2, .9) for j, h in enumerate(back)]
        q = [v for v in q if len(v)]
        return np.concatenate(q) if q else ()
    air(s, b0, b1, pumped(lambda b: Eye((-40 + 10 * (b - b0), 8, 124), to=(12, 50, 20), fov=50), closer(s, H + back, .07)), mood="disco", reflect=False, shine=.3, CROWD=1., ARMS=.9, JUMP=0., lines=shafts,
        look=lambda b, i: dict(RISE=1.25 if b < dark else max(.004, 1.25 * (1 - lin(b, dark, dark + .10)), level(b)), LAMP=3.4 * (1. if b < dark else level(b)) + .15, WIN=.3 + 7. * (1. if b < dark else level(b)), AUY=.08 + .40 * rise(b) ** 1.3,
                               AUR=.5 if b < dark else .25 + 2.1 * rise(b) ** 1.4 + .8 * hit(b, back, .12), **ROSY), bend=lambda b: jump(b, H + back, 7., 300., 34., 12.))
    q = Span(s, back[0], b1)
    q.set(JUMP=1.1)


def the_sky_sings(s, b0, b1):
    """The biggest party. The sky is the singer: northern lights in rose that rise and fall with the melody. Every kick runs over the harbour as a ring of gold and the houses jump; the notes are fireworks, the claps shafts of light."""
    e, f = ears(s), tune(s)
    H, C = kicks(s, b0, b1), claps(s, b0, b1)
    K = [(0, (-46, 9, 126), dict(to=(4, 46, 30), fov=48)), (1.4, (-12, 11, 136), dict(to=(8, 50, 30), fov=49)), (2.8, (32, 14, 134), dict(to=(14, 52, 24), fov=48)), (4., (52, 22, 124), dict(to=(8, 48, 20), fov=47))]
    lens = path(s, b0, K, bank=.04)
    air(s, b0, b1, pumped(lens, closer(s, H, .06)), mood="disco", reflect=False, shine=.2, CROWD=1., ARMS=.95, JUMP=1.25, bangs=aside(e.hits("voice", b0, b1)[::2], lens, -1, 2., .34, colours=(0, 0), seed=48),
        look=lambda b, i: {**dict(LAMP=2. + 3.4 * hit(b, C, .11), WIN=5. + 5. * hit(b, H, .10), EQ=.7), **singing(s, 1.9)(b), **ROSY, **ring_of_light(b, H, (1., .46, .08), (8., 60.), 360., 1.1, 10.)},
        lines=lambda b, i: columns(b, C, STREETS, (1., .50, .10), 330., 3.4, .40), bend=lambda b: jump(b, H, 11., 300., 34., 12.))
    return bang(s, b0, 1.)


ABOVE = np.array((-250., 0., -230.))                         # over the middle of the streets


def overhead(s, b0=52.):
    """How the lens turns over the town from 52 to 60: one jerk on every kick."""
    H = kicks(s, b0, 60)
    turn = stepped(H, [.055 * j for j in range(len(H) + 1)], .16)
    return lambda b: TAU * (turn(b) + .02 * (b - b0))


def breathing(s, b0, b1):
    """Straight above the streets, and the town breathes with the melody: on a high note it curls up into a globe, on a low one it opens again. It turns on every kick, and a ring of light runs over it. Then it holds its breath, as a globe."""
    e, f = ears(s), tune(s)
    H = kicks(s, b0, b1)
    hold = b1 - .42
    yaw, g = overhead(s), max(D.ground(ABOVE[0], ABOVE[2]), 0.)
    w = lambda b: smooth(lin(b, hold, b1))
    shut = lambda b: lerp(smooth(lin(f(min(b, hold)), .10, .85)), 1., w(b))

    def eye(b):
        k = shut(b)
        return tilted(ABOVE + (0, g + lerp(215., 122., k), 0), yaw(b), PI / 2 - .012 + .212 * w(b), 0., lerp(50., 92., k))
    air(s, b0, b1, pumped(eye, closer(s, H, .055)), mood="map", reflect=False, far=300000., shine=.3,
        look=lambda b, i: {**dict(LAMP=(4.4 + 3. * e("voice", b) + 4. * hit(b, claps(s, b0, b1), .11)) * (1 - .5 * w(b)), SEA=(.05, .012, .045), AUR=0.), **ring_of_light(b, H, (1., .08, .32), (ABOVE[0], ABOVE[2]), 460., 1.5, 14.)}, bend=lambda b: jump(b, H, 16., 320., 40., 10.))
    return bang(s, b0, .6)


def the_town_is_the_ball(s, b0, b1):
    """It breathes out, and it is the town itself that hangs over the people now, a globe of golden streets. It jerks round on every kick, a ring of light runs over it, its houses jump; it swells with the voice, and every note bursts beside it."""
    e, f = ears(s), tune(s)
    H = kicks(s, b0, b1)
    yaw = overhead(s)
    mid = ABOVE + (0., max(D.ground(ABOVE[0], ABOVE[2]), 0.) + 122., 0.)

    def eye(b):
        return tilted((mid[0], mid[1] - 16 * e("voice", b), mid[2]), yaw(b), PI / 2 + .20, 0., 92.)
    air(s, b0, b1, pumped(eye, closer(s, H, .055)), mood="map", reflect=False, far=300000., shine=.3, CROWD=1., ARMS=.95, JUMP=1.25,
        look=lambda b, i: {**dict(LAMP=4.6 + 3.4 * e("voice", b) + 4. * hit(b, claps(s, b0, b1), .11), SEA=(.05, .012, .045)), **singing(s, 1.7)(b), **ROSY, **ring_of_light(b, H, (1., .08, .32), (mid[0], mid[2]), 420., 1.5, 14.)},
        bangs=aside(e.hits("voice", b0, b1), eye, 1, 2., .40, 330., (.35, .85), (1.12, 1.45), seed=8), bend=lambda b: jump(b, H, 16., 320., 40., 10.))


def back_to_the_quay(s, b0, b1):
    """The globe opens and we fall into it, over the roofs and backwards out over the harbour, and stand between the people again. The notes burst round us, every kick runs out below."""
    e, f = ears(s), tune(s)
    H = kicks(s, b0, b1)
    g = max(D.ground(ABOVE[0], ABOVE[2]), 0.)
    P = Drone([(b0, tuple(ABOVE + (0, g + 122., 0))), (b0 + .9, (-190, 150, -90)), (b0 + 1.9, (-110, 84, 60)), (b1, (-34, 9, 128))], bar=BAR, bank=0.)
    y0 = overhead(s)(b0) % TAU

    def eye(b):
        w = smooth(lin(surge(b, .35), b0, b1 - .1))
        return tilted(P.p(b), lerp(y0, TAU + .42, w), lerp(PI / 2 + .20, -.30, w), 0., lerp(92., 49., smooth(lin(b, b0, b0 + 1.5))))
    air(s, b0, b1, pumped(eye, closer(s, H, .055)), mood="map", reflect=False, far=300000., shine=.2, ARMS=.95, JUMP=1.2, bangs=aside([b for b in e.hits("voice", b0, b1) if b > b0 + .7], eye, -1, 2., .34, colours=(0, 1), seed=60),
        look=lambda b, i: {**dict(LAMP=4.6 + 3. * e("voice", b) + 4. * hit(b, claps(s, b0, b1), .11), SEA=(.05, .012, .045)), **singing(s, 1.6)(b), **ROSY, **ring_of_light(b, H, (1., .08, .32), (-80., -60.), 460., 1.4, 14.)}, bend=lambda b: jump(b, H, 13., 320., 40., 10.))
    q = Span(s, b0, b1)
    b = q.beat / 4
    q.set(CROWD=np.clip(1 - (b - b0) / .35, 0, 1) + np.clip((b - b1 + .55) / .5, 0, 1))
    return bang(s, b0, .4)


def the_last_picture(s, b0, b1):
    """Three kicks, three fireworks, the last one a willow of gold that fills the sky over the town; everybody has their arms up, the northern lights are rose, and so it stands."""
    e = ears(s)
    H = at(63, 0, 4, 8)
    calm = lambda b: b if b < 63.6 else 63.6 + (b - 63.6) * .4
    air(s, b0, b1, pumped(lambda b: Eye((-34 + 4 * (calm(b) - b0), 9., 128 - 5 * (calm(b) - b0)), to=(12, 52, 26), fov=49), closer(s, H, .07)), mood="map", reflect=False, shine=.2, CROWD=1., ARMS=.95, JUMP=1.2,
        look=lambda b, i: {**dict(LAMP=5. + 3. * hit(b, H, .2), WIN=7., AUR=1.1 + .7 * lin(b, 63.5, 64.), AUY=.14 + .10 * lin(b, 63.5, 64.), SEA=(.05, .012, .045)), **ROSY, **ring_of_light(b, H, (1., .46, .08), (8., 60.), 360., 1.3, 11.)},
        bangs=shells([(63., (-150, 330, -90), "chrys", 170, (0, 0)), (63.25, (240, 360, -100), "chrys", 170, (1, 1)), (63.5, (70, 330, -130), "willow", 380, (0, 0))], 1.7, 340, 77), bend=lambda b: jump(b, H, 12., 300., 34., 12.))
    q = Span(s, b0, b1)
    q.set(JUMP=1.2 * np.clip((63.9 - q.beat / 4) / .3, .12, 1))


def comedown_rave(s):
    """Midnight on the quay, in rose and gold. Dark and still, and the ball falls out of the sky (31); on midnight it bursts, and the town stands up behind the people and folds over their heads (32). The old town is played like a piano (36);
    it rolls up and swirls round the dancers (40); through the fireworks (44); the town is gone, and four hits bring it back (47). The sky sings (48), the town breathes in and out of a globe (52), the globe hangs over the party (56), we fall back into it (60), and the last picture stands (63)."""
    s.look.glow = (.040, .008, .030)
    s.look.haze = np.array((.80, .12, .42), np.float32)
    s.look.paper = np.array(((1., .62, .12), (1., .16, .46), (1., .36, .14), (1., .50, .10), (1., .20, .40)), np.float32)
    s.look.laser = ((1., .62, .14), (1., .12, .46), (1., .40, .10))
    s.look.lights = np.array(((1., .55, .08), (1., .36, .04), (1., .70, .20), (1., .12, .36), (1., .50, .10)), np.float32)
    s.look.hues = np.resize(np.array(HOT, np.float32), (len(s.look.hues), 3))
    e = ears(s)
    hook = lambda a, z: e.hits("lead", a, z, .15)
    before_midnight(s, s.b0 - .01, 32)
    the_drop(s, 32, 36)
    piano(s, 36, 40)
    rolled_up(s, 40, 44)
    H = kicks(s, 44, 47)
    lens, fires = storm(s, 44, 47, a=(-150., 120., 260.), z=(20., 190., -170.), down=.30, fov=50., every=.25, size=66., near=40., ahead=74., seed=4, colours=(0, 1), power=2.2, sway=12.)
    air(s, 44, 47, pumped(lens, closer(s, H, .07)), mood="map", reflect=False, shine=.25, bangs=fires + strewn(hook(44, 47), lambda b: lens(b + .12).p + lens(b + .12).R[2] * 190., (70, 50, 10), 84., 2.2, seed=9, colours=(1, 0)),
        look=lambda b, i: {**dict(LAMP=4. + 4. * e("bass", b), AUR=0.), **ring_of_light(b, H, (1., .08, .32), (lens(b).p[0], lens(b).p[2] - 60.), 420., 1.1, 14.)}, bend=lambda b: jump(b, H, 12., 320., 40., 10.))
    bang(s, 44, .5)
    lights_out(s, 47, 48)
    the_sky_sings(s, 48, 52)
    breathing(s, 52, 56)
    the_town_is_the_ball(s, 56, 60)
    bang(s, 56, 1.)
    back_to_the_quay(s, 60, 63)
    the_last_picture(s, 63, s.b1)
    bang(s, 63, .7)
