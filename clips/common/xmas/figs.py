"""Nine hundred mirrors that hang in the air in one figure after another, and do what the drums do."""
import math

import numpy as np

from .ctl import IDX
from .score import PI, TAU
from .showtime import OY, _scatter, _solid, around, base, clip, ease_out

N = 900
ICE, GOLD, PINK, VIOLET, MINT, FIRE = (.24, .84, 1.20), (1.22, .82, .24), (1.28, .30, .78), (.62, .36, 1.34), (.16, 1.12, .62), (1.32, .46, .14)
FACES = np.array([PINK, GOLD, ICE, FIRE, MINT, VIOLET])
PHI = (1 + math.sqrt(5)) / 2


def _edges(V, E, n, fat=.0):
    """n mirrors along the edges E of the points V."""
    j = np.arange(n)
    e, u = j % len(E), ((j // len(E)) + .5) / math.ceil(n / len(E))
    A, B = V[np.array([a for a, _ in E])[e]], V[np.array([b for _, b in E])[e]]
    P = A + (B - A) * u[:, None]
    return P


def still(name, n=N):
    if name in ("ball", "ring", "knot", "burst", "cube", "spiral"):
        return _solid(name, n)
    if name == "gem":                                    # an icosahedron of light, and a smaller one inside it
        V = np.array([v for a in (-1, 1) for b in (-PHI, PHI) for v in ((0, a, b), (a, b, 0), (b, 0, a))], float)
        V /= np.linalg.norm(V[0])
        E = [(i, j) for i in range(12) for j in range(i + 1, 12) if np.linalg.norm(V[i] - V[j]) < 1.06]
        P = _edges(V, E, n)
        P *= np.where((np.arange(n) // len(E)) % 4 == 3, .52, 1.24)[:, None]
    elif name == "helix":                                # two strands and the rungs between them
        j = np.arange(n)
        m = n * 2 // 3
        a = np.where(j < m, (j // 2) / (m / 2), 0)
        t = TAU * 1.9 * a + PI * (j % 2)
        P = np.stack([np.cos(t) * .74, (a - .5) * 3.1, np.sin(t) * .74], 1)
        r = j[m:] - m
        k = 15
        a, u = (r % k + .5) / k, (r // k + .5) / math.ceil((n - m) / k) * 2 - 1
        t = TAU * 1.9 * a
        P[m:] = np.stack([np.cos(t) * .66 * u, (a - .5) * 3.1, np.sin(t) * .66 * u], 1)
        Q = P * [1, 0, 1]
        return P, Q / (np.linalg.norm(Q, axis=1, keepdims=True) + 1e-6)
    elif name == "knot5":                                # five times round
        m = 5
        v, u = TAU * (np.arange(n) % m) / m, TAU * (np.arange(n) + .5) / n
        f = lambda u: np.stack([(.86 + .36 * np.cos(5 * u)) * np.cos(2 * u), (.86 + .36 * np.cos(5 * u)) * np.sin(2 * u), -.42 * np.sin(5 * u)], 1) * 1.02
        T = f(u + .01) - f(u - .01)
        T /= np.linalg.norm(T, axis=1, keepdims=True)
        A = np.cross(T, [[0, 0, 1.]]); A /= np.linalg.norm(A, axis=1, keepdims=True) + 1e-9
        W = A * np.cos(v)[:, None] + np.cross(T, A) * np.sin(v)[:, None]
        return f(u) + .115 * W, W
    else:
        raise KeyError(name)
    return P, P / (np.linalg.norm(P, axis=1, keepdims=True) + 1e-6)


def _turn(axis, a):
    c, s = math.cos(a), math.sin(a)
    x, y = (axis + 1) % 3, (axis + 2) % 3
    R = np.eye(3)
    R[x, x], R[x, y], R[y, x], R[y, y] = c, -s, s, c
    return R


class Still:
    def __init__(self, name, n=N):
        self.P, self.N = still(name, n)

    def at(self, b, i, s):
        return self.P, self.N


class Rubik:
    """The cube everybody knows. On every hit (bars) one of its slices snaps a quarter turn on; apart: how far its small cubes fly from each other on the snares."""

    def __init__(self, hits, n=N, seed=0, took=.085, edge=.84, apart=0., solve=False):
        k = 4
        P, W, C, F = [], [], [], []
        for a in range(3):
            for g in (-1, 1):
                for u in (-1, 0, 1):
                    for v in (-1, 0, 1):
                        for q in range(k * k):
                            c, p, w = [0, 0, 0], [0., 0., 0.], [0., 0., 0.]
                            c[a], c[(a + 1) % 3], c[(a + 2) % 3] = g, u, v
                            p[a] = g * edge
                            p[(a + 1) % 3] = (u + ((q % k + .5) / k - .5) * .80) * edge * 2 / 3
                            p[(a + 2) % 3] = (v + ((q // k + .5) / k - .5) * .80) * edge * 2 / 3
                            w[a] = g
                            P.append(p); W.append(w); C.append(c); F.append(2 * a + (g > 0))
        m = len(P)
        j = np.concatenate([np.arange(m), np.arange(n - m) % m]) if n > m else np.arange(n)
        self.P, self.N, self.C, self.F = np.array(P)[j], np.array(W)[j], np.array(C)[j], np.array(F)[j]
        self.hits, self.took, self.apart, self.edge = list(hits), took, apart, edge
        r = np.random.default_rng(seed)
        P, W, C, last = self.P, self.N, self.C, None
        self.steps = []
        moves = []
        if solve:                                        # the other way round: mixed up first, and whole again on the last hit
            for _ in self.hits:
                while True:
                    mv = int(r.integers(3)), int(r.integers(3)) - 1, int(r.choice([-1, 1]))
                    if last is None or mv[0] != last[0]:
                        break
                last = mv
                moves.append(mv)
                on = C[:, mv[0]] == mv[1]
                R = _turn(mv[0], mv[2] * PI / 2)
                P, W, C = P.copy(), W.copy(), C.copy()
                P[on], W[on], C[on] = P[on] @ R.T, W[on] @ R.T, np.rint(C[on] @ R.T).astype(int)
            moves = [(a, l, -d) for a, l, d in moves[::-1]]
            self.P, self.N, self.C = P, W, C
        for n_ in range(len(self.hits)):
            while not solve:
                mv = int(r.integers(3)), int(r.integers(3)) - 1, int(r.choice([-1, 1]))
                if last is None or mv[0] != last[0]:
                    break
            if solve:
                mv = moves[n_]
            last = mv
            on = C[:, mv[0]] == mv[1]
            self.steps.append((P, W, C, mv, on))
            R = _turn(mv[0], mv[2] * PI / 2)
            P, W, C = P.copy(), W.copy(), C.copy()
            P[on], W[on], C[on] = P[on] @ R.T, W[on] @ R.T, np.rint(C[on] @ R.T).astype(int)
        self.end = P, W, C

    def at(self, b, i, s):
        m = int(np.searchsorted(self.hits, b + 1e-6)) - 1
        if m < 0:
            P, W, C = self.P, self.N, self.C
        else:
            P, W, C, mv, on = self.steps[m]
            u = (b - self.hits[m]) / self.took
            if u >= 1:
                P, W, C = (self.steps[m + 1][:3] if m + 1 < len(self.steps) else self.end)
            else:
                e = 1 - (1 - u) ** 3
                R = _turn(mv[0], mv[2] * PI / 2 * (e + .16 * math.sin(PI * e) * u))
                P, W = P.copy(), W.copy()
                P[on], W[on] = P[on] @ R.T, W[on] @ R.T
        a = self.apart * float(s.S[i]) if not callable(self.apart) else self.apart(b)
        return (P + C * (self.edge * a) if a > .004 else P), W


class Tesseract:
    """A cube in four dimensions, turning through itself."""

    def __init__(self, n=N, speed=1.1):
        V = np.array([[(j >> q & 1) * 2. - 1 for q in range(4)] for j in range(16)])
        E = [(i, j) for i in range(16) for j in range(i + 1, 16) if bin(i ^ j).count("1") == 1]
        self.Q, self.speed = _edges(V, E, n), speed

    def at(self, b, i, s):
        a = self.a[i]
        c, q = math.cos(a), math.sin(a)
        e, f = math.cos(a * .5 + .4), math.sin(a * .5 + .4)
        x, y, z, w = self.Q.T
        x, w = c * x - q * w, q * x + c * w
        y, z = e * y - f * z, f * y + e * z
        k = 1.62 / (2.75 - w)
        P = np.stack([x * k, y * k, z * k], 1) * .92
        return P, P / (np.linalg.norm(P, axis=1, keepdims=True) + 1e-6)

    def start(self, s, push):
        self.a = np.cumsum(self.speed * (.5 + 5.5 * push)) / s.fps


class Speaker:
    """A loudspeaker as big as a house. The cone moves with the sub, and every kick throws it at us."""

    def __init__(self, n=N, r=1.32):
        rings = [(.045, 5), (.10, 11), (.155, 16), (.205, 21)] + [(q, int(20 + 78 * q)) for q in np.linspace(.27, .76, 8)] + [(.825, 86), (.87, 90), (.915, 94), (1.03, 106)]
        P, Z, M, K = [], [], [], []
        for q, m in rings:
            a = TAU * (np.arange(m) + .5 * (len(K) % 2)) / m
            if q < .22:
                z, w, k = -.36 + .13 * (1 - (q / .22) ** 2), 1., 0
            elif q < .78:
                z, w, k = -.40 * (1 - (q - .27) / .49) ** 1.25, 1., 1
            elif q < .95:
                z, w, k = .09 * math.cos((q - .87) / .09 * PI / 2) + .02, 1 - (q - .78) / .17, 2
            else:
                z, w, k = .0, 0., 3
            P.append(np.stack([np.cos(a) * q, np.sin(a) * q, np.full(m, z)], 1)); M.append(np.full(m, w)); K.append(np.full(m, k))
        P, M, K = np.concatenate(P), np.concatenate(M), np.concatenate(K)
        j = np.arange(n) % len(P)
        self.P, self.M, self.K = P[j] * r, M[j], K[j]
        q = np.hypot(self.P[:, 0], self.P[:, 1]) / r
        lean = np.where(self.K == 1, -.62, np.where(self.K == 0, 1.6 * q, np.where(self.K == 2, (q - .87) * 6, 0)))
        W = np.stack([self.P[:, 0] / r / (q + 1e-6) * lean, self.P[:, 1] / r / (q + 1e-6) * lean, np.ones(n)], 1)
        self.W, self.q = W / np.linalg.norm(W, axis=1, keepdims=True), q

    def out(self, i, s):
        return .46 * float(s.K[i]) + .20 * float(s.a["sub"][i]) * math.sin(float(s.t[i]) * 58.) - .10 * float(s.S[i])

    def at(self, b, i, s):
        P = self.P.copy()
        P[:, 2] += self.out(i, s) * self.M * (1 + .25 * (1 - self.q))
        return P, self.W

    def lit(self, b, i, s):
        k, u = float(s.K[i]), float(s.a["sub"][i])
        v = np.choose(self.K, [1.15 + .7 * k, .20 + .22 * u + .62 * k * np.exp(-((self.q - .35) / .30) ** 2), .62 + .55 * k, .85 + .9 * float(s.S[i])])
        return v


def waves(s, r=1.32, colour=GOLD, fast=5.6, n=46):
    """Rings that a loudspeaker throws at us, one on every kick."""
    kk = np.unique(np.array(s.kicks)) * s.spb

    def more(b, i):
        t, o = float(s.t[i]), []
        for k in kk[(kk <= t) & (kk > t - .55)]:
            a = t - k
            e = math.exp(-a / .20) * 1.5
            for j in range(n):
                w = TAU * j / n + k
                o.append([math.cos(w) * r * (1.02 + 1.1 * a), math.sin(w) * r * (1.02 + 1.1 * a), .1 + a * fast, .030, 1., *(c * e for c in colour)])
        return o
    return more


class Equaliser:
    """Columns of lamps in a ring, as high as the music is loud there, and the ball in the middle of them."""

    def __init__(self, columns=36, high=18, r=1.40, ball=.50, n=N):
        m = n - columns * high
        c, k = np.arange(columns * high) // high, np.arange(columns * high) % high
        a = TAU * c / columns
        self.k, self.n, self.high = k, columns * high, high
        f = np.abs((c / columns * 2 + .0) % 2 - 1)        # the bass in front, the treble behind, and back
        self.band = np.minimum(((1 - f) * 25).astype(int), 25)
        P = np.stack([np.sin(a) * r, -1.05 + k * .118, np.cos(a) * r], 1)
        B, W = _solid("ball", m)
        self.P, self.N, self.m, self.B = np.concatenate([P, B * ball]), np.concatenate([np.stack([np.sin(a), 0 * a, np.cos(a)], 1), W]), m, B * ball

    def at(self, b, i, s):
        P = self.P.copy()
        P[self.n:] = self.B * (1 + .55 * float(s.K[i])) + [0, .05 + .30 * abs(math.sin(b * 4 * PI)), 0]
        return P, self.N

    def lit(self, b, i, s):
        h = np.clip(s.spec[i][self.band] ** .9 * (.80 + .5 * float(s.K[i])) * 1.15, 0, 1) * self.high
        v = np.where(self.k < h, 2.7 + .8 * (self.k > h - 1.2), .14)
        return np.concatenate([v, np.full(self.m, 1.2 + .6 * float(s.K[i]))])


class Build:
    """A cube in eight pieces; on every hit (bars) the next one slams into its place, and the others feel it."""

    def __init__(self, hits, n=N, edge=.86, far=2.3, k=6):
        P, W, O = [], [], []
        for o in range(8):
            g = np.array([1 if o >> q & 1 else -1 for q in range(3)])
            for a in range(3):
                for side in (1, 0):                      # the faces outside, and thinner ones inside
                    m = k if side else k // 2
                    for q in range(m * m):
                        p, w = np.zeros(3), np.zeros(3)
                        p[a] = edge if side else edge * .06
                        p[(a + 1) % 3], p[(a + 2) % 3] = ((q % m) + .5) / m * edge * .92 + edge * .05, ((q // m) + .5) / m * edge * .92 + edge * .05
                        w[a] = 1 if side else -1
                        P.append(p * g); W.append(w * g); O.append(o)
        j = np.arange(n) % len(P)
        self.P, self.N, self.O = np.array(P)[j], np.array(W)[j], np.array(O)[j]
        self.hits, self.far = np.array(hits), far
        self.way = np.array([[1 if o >> q & 1 else -1 for q in range(3)] for o in range(8)]) / math.sqrt(3)
        self.turn = np.random.default_rng(5).permutation(8)

    def at(self, b, i, s):
        u = np.maximum(self.hits[self.turn] - b, 0) * 4 * s.spb                     # seconds until it is there
        off = self.far * (1 - np.exp(-u * 4.5))
        last = b - self.hits[self.hits <= b + 1e-6].max() if (self.hits <= b + 1e-6).any() else 9.
        give = .22 * math.exp(-last * 4 * s.spb / .07) * (u <= 0)
        return self.P + self.way[self.O] * (off + give)[self.O][:, None], self.N

    def lit(self, b, i, s):
        u = (b - self.hits[self.turn]) * 4 * s.spb
        return np.where(u < 0, .75, .72 + 1.7 * np.exp(-np.maximum(u, 0) / .10))[self.O]


def show(s, b0, b1, plan, beats=.50, size=.032, spin=.9, tilt=.42, react=.22, bright=1., big=1., grow=.0, solid=.0, at_=(0., OY, 0.), dye=((MINT, ICE),), wild=.6, look=None, more=None):
    """plan: (bar, figure) one after another; each of them is complete exactly on its bar. A figure is a name of still(), or something with at().
    dye: the two colours of every figure, in turn. look: (bar, i) -> how it is turned, round and up; else it spins by itself. more: (bar, i) -> further lights."""
    q = base(s, b0, b1)
    q.set(GROW=-1, OSC=0, LBR=0, LG=0, SPOTS=0, RIG=0, CROWD=0, STARF=0, BREATH=0, STRETCH=0)
    q.vel(SPIN=0)
    figs = [(b, Still(f) if isinstance(f, str) else f) for b, f in plan]
    beat, i0 = q.beat, q.i0
    near, side = np.zeros(len(beat)), np.ones(len(beat))
    for m, (b, _) in enumerate(figs):
        x = b * 4
        near = np.maximum(near, np.exp(-np.maximum(beat - x, 0) / .42) * (beat >= x))
        side = np.where(beat >= x - .02, 1. if m % 2 else -1., side)
    push = np.maximum(np.maximum(s.K[i0:i0 + len(beat)], s.S[i0:i0 + len(beat)]), near * .8)
    for _, f in figs:
        if hasattr(f, "start"):
            f.start(s, np.maximum(s.K, s.S))
    turn = np.cumsum(side * spin * (.55 + 4.2 * push)) / s.fps / s.spb
    late, tw = _scatter(N) * .45, _scatter(N) * TAU
    order = np.array(getattr(s.look, "rainbow", (0, 1, 2, 4)))
    L, H = s.look.hues, len(order)
    band = (np.arange(N) * 7 // 3) % 26
    way = np.stack([np.cos(tw * 3), np.sin(tw * 7), np.sin(tw * 11)], 1)
    sun = np.array([-.42, .62, .66])
    G = big * (ease_out(q.b / grow, 3.) if grow else np.ones(len(beat)))

    def fn(i, C):
        j = i - i0
        b = beat[j]
        m = max(0, sum(1 for x, _ in figs if x * 4 <= b + 1e-6) - 1)
        P, W = figs[m][1].at(b / 4, i, s)
        for x, f in figs[m + 1:m + 2]:                   # the next one is already on its way
            u = clip((b - (x * 4 - beats)) / beats * (1 + .45) - late, 0, 1)
            if u.max() > 0:
                A, B = f.at(b / 4, i, s)
                e = (u * u * u * (u * (u * 6 - 15) + 10))[:, None]
                P = P + (A - P) * e + way * (wild * np.sin(PI * u) * .55)[:, None]
                W = W + (B - W) * e
        W = W / (np.linalg.norm(W, axis=1, keepdims=True) + 1e-6)
        kick, snare = float(s.K[i]), float(s.S[i])
        P = P + W * (react * s.spec[i][band] * (.35 + .9 * kick))[:, None]
        a, t = (turn[j], tilt * math.sin(b * PI / 8 + .6) + .25 * snare * side[j]) if look is None else look(b / 4, i)
        ca, sa, ct, st = math.cos(a), math.sin(a), math.cos(t), math.sin(t)
        R = np.array([[ca, 0, -sa], [0, 1, 0], [sa, 0, ca]]) @ np.array([[1, 0, 0], [0, ct, -st], [0, st, ct]])
        z = (1 + .17 * kick + .20 * near[j]) * G[j]
        P, W = P @ R.T * z, W @ R.T
        yaw = float(C[IDX["YAW"]])
        lx, lz = around(yaw, sun[0], sun[2])
        g = np.maximum(W @ np.array([lx, sun[1], lz]), 0)
        F = getattr(figs[m][1], "F", None)
        if F is not None:                                # six faces, six colours
            col = FACES[F]
        else:
            A, B = (np.array(v) for v in dye[m % len(dye)])
            f = (.5 + .5 * np.sin(np.arctan2(W[:, 2], W[:, 0]) + 2.2 * W[:, 1] + b * PI / 4))[:, None]
            col = A * (1 - f) + B * f
        lit = getattr(figs[m][1], "lit", None)
        flash = g ** 14 * 1.1 + np.maximum(np.sin(b * 5.1 + tw * 11), 0) ** 24 * 1.4
        e = (.42 + .62 * g + .22 * near[j] + .20 * snare) * bright
        if lit is not None:                              # it says itself how bright each of them is
            v = lit(b / 4, i, s)
            col = col * (e * v)[:, None] + (flash * np.minimum(v, 1))[:, None] * np.array([.8, .8, .85])
        else:
            col = col * e[:, None] + flash[:, None] * np.array([1.05, 1.05, 1.1])
        if solid:                                        # the far side does not shine through
            vx, vz = around(yaw, 0., 1.)
            col = col * (1 - solid + solid * clip(.10 + 2.2 * (W @ np.array([vx, 0., vz])), .05, 1.25))[:, None]
        rows = np.concatenate([P + np.array(at_), np.full((N, 1), size), np.ones((N, 1)), col], 1)
        if more is not None:
            X = more(b / 4, i)
            if len(X):
                X = np.array(X, float); X[:, :3] = X[:, :3] @ R.T * z + np.array(at_)
                rows = np.concatenate([rows, X])
        return dict(lamps=rows.astype(np.float32))
    q.extra(fn)
    return q


def _here(C):
    """Where the camera is when it looks straight ahead: height of the middle of the picture, distance."""
    from .ctl import TALL
    return float(C[IDX["TY"]]) * (1 + .8 * (TALL - 1)), float(C[IDX["DIST"]])


def tunnel(s, b0, b1, rings=30, speed=5.2, r=1.24, gap=.56, size=.060, bright=1.9, dye=(ICE, VIOLET)):
    """Through rings of mirrors, fast; the way bends, every kick runs down it as a wave, every snare changes its colours and which way it turns."""
    q = base(s, b0, b1)
    q.set(GROW=-1, OSC=0, LBR=0, LG=0, SPOTS=0, RIG=0, CROWD=0, STARF=0, BREATH=0, STRETCH=0, YAW=0, PITCH=0, ROLL=0, DIST=4., FOV=.85, CX=0, CY=0, TOWN=0, BGI=.0)
    q.vel(SPIN=0)
    i0, beat = q.i0, q.beat
    per = N // rings
    j = np.arange(rings * per)
    ring, a0 = j // per, TAU * (j % per) / per
    K, Sn = s.K[i0:i0 + len(beat)], s.S[i0:i0 + len(beat)]
    sn = np.unique(np.array(s.snares))
    kk = np.unique(np.array(s.kicks))
    go = np.cumsum(speed * (.55 + 1.8 * np.maximum(K, .7 * Sn))) / s.fps / s.spb * .5
    side = np.where(np.searchsorted(sn, beat + 1e-6) % 2, 1., -1.)
    turn = np.cumsum(side * (.25 + 2.4 * Sn)) / s.fps / s.spb
    order = np.array(getattr(s.look, "rainbow", (0, 1, 2, 4)))
    L = s.look.hues

    def fn(i, C):
        n = i - i0
        b, z = beat[n], go[n]
        y0, d0 = _here(C)
        no = np.floor(z / gap)                           # rings keep their number while they come nearer
        d = (ring + 1 - (z / gap - no)) * gap * 1.0 - .2
        me = ring + no
        wave = np.zeros(len(j))
        for k in kk[(kk <= b) & (kk > b - 3)]:
            wave += np.exp(-((d - (b - k) * s.spb * 26.) / .9) ** 2) * math.exp(-(b - k) * .55)
        w = (d / 6.) ** 1.6
        px = .95 * w * math.sin(b * .55) + .30 * w * math.sin(b * 1.3 + 1)
        py = .80 * w * math.sin(b * .43 + 2)
        a = a0 + turn[n] * 1.6 + me * .21
        rr = r * (1 - .30 * wave) * (1 + .16 * s.spec[i][(me.astype(int) * 5) % 26])
        x, y = px + np.cos(a) * rr, py + np.sin(a) * rr
        c = np.array(dye)[(me.astype(int) // 3 + np.searchsorted(sn, b + 1e-6)) % len(dye)]
        e = np.exp(-d * .10) * (.40 + 1.5 * wave + .5 * float(s.S[i])) * bright
        col = c * e[:, None] + (.55 * wave ** 2)[:, None]
        P = np.stack([x, y0 + y, d0 - d], 1)
        return dict(lamps=np.concatenate([P, np.full((len(j), 1), size), np.ones((len(j), 1)), col], 1)[d > .32].astype(np.float32))
    q.extra(fn)
    return q


def sea(s, b0, b1, rows=30, wide=5.6, deep=7.5, high=1.5, size=.040, low=-1.05, bright=1., pace=9., dye=(ICE, PINK)):
    """The music as a sea: every row of mirrors is what the song sounded like a moment ago, and rolls away from us; a kick lifts all of the first one."""
    q = base(s, b0, b1)
    q.set(GROW=-1, OSC=0, LBR=0, LG=0, SPOTS=0, RIG=0, CROWD=0, STARF=0, BREATH=0, STRETCH=0, TOWN=0)
    q.vel(SPIN=0)
    cols = N // rows
    i0 = q.i0
    j = np.arange(rows * cols)
    row, c = j // cols, (j % cols) / (cols - 1)
    fold = np.abs(c * 2 - 1)                             # the bass in the middle
    bnd = np.minimum((fold ** .9 * 25).astype(int), 25)
    order = np.array(getattr(s.look, "rainbow", (0, 1, 2, 4)))
    L = s.look.hues

    def fn(i, C):
        t = i / s.fps
        no = math.floor(t * pace * 2)
        f = t * pace * 2 - no
        old = np.clip(((no - row) / (pace * 2) * s.fps).astype(int), 0, s.n - 1)
        h = s.spec[old, bnd] ** 1.15 * (1 - .35 * fold) + .55 * s.K[old] * np.exp(-(fold / .45) ** 2)
        z = 1.7 - (row + f) / rows * deep
        x = (c - .5) * wide
        y = OY + low + high * h
        k = clip(h * 1.5)[:, None]
        col = np.array(dye[0]) * (1 - k) + np.array(dye[1]) * k
        col = col * (.50 + 1.25 * k) + k ** 4 * .5
        col = col * (np.exp(-row / rows * 1.1) * (1 + .5 * float(s.S[i])) * bright)[:, None]
        return dict(lamps=np.concatenate([np.stack([x, y, z], 1), np.full((len(j), 1), size), np.ones((len(j), 1)), col], 1).astype(np.float32))
    q.extra(fn)
    return q
