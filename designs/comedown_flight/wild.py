"""Two wild places in the west, finer than the map has them: the sea gate of Drangarnir and the teeth of Tindhólmur. undersea.py and shelf.py use them."""
import numpy as np

from . import drone as D
from .drone import unit

ROCK = 7                                                     # the kind of face, for the renderer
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


OWN = dict(teeth=teeth)                                      # places that are built when a flight comes to them; shelf.py adds its own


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


def gate_lines(ph=0., step=9., col=(.10, .95, .80), power=1.2, wave=None):
    """Contour lines on the gate. ph: how far they have climbed, in steps."""
    if "gate" not in KEEP:
        KEEP["gate"] = gate_mesh()
    y = (np.arange(-1, 14) + ph % 1) * step
    y = y[(y > .5) & (y < 116)]
    return drawn(slices(KEEP["gate"], y), np.asarray(col) * power, .45, 1.5)
