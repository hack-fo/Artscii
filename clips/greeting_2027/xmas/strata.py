"""Mountains cut into slices. Every line of height of a real island is a plate of its own: the plates can fly apart, breathe, turn, get wet, drip and flow into the sea.
Only light is made here; the letters come from the same press as everything else."""
import math

import numpy as np
from numba import njit

from . import drone as D
from .demo import clear
from .drone import F
from .kernels import JIT_OPTS

PI, TAU = math.pi, 2 * math.pi
IN = dict(inline="always", fastmath=True, error_model="numpy")
SKY, ROCK, WATER, WALL, LAMP, WIRE = 0, 2, 4, 5, 7, 12
GOLD, ICE, VIOLET, TEAL = (1., .68, .20), (.30, .85, 1.), (.60, .34, 1.), (.10, .95, .80)


def arr(v):
    return np.ascontiguousarray(v, np.float32)


def sound(C):
    """No broken points in the light."""
    bad = ~np.isfinite(C).all(2)
    if bad.any():
        C[bad] = 0.
    np.clip(C, 0., 6., out=C)


def packed(e):
    t = D.PAGE
    return e.pack(t.w, t.h).astype(np.float32)


@njit(**IN)
def _sat(x):
    return 0. if x < 0. else 1. if x > 1. else x


@njit(**IN)
def _ss(a, b, x):
    t = (x - a) / (b - a)
    t = 0. if t < 0. else 1. if t > 1. else t
    return t * t * (3 - 2 * t)


@njit(**IN)
def _fr(x):
    return x - math.floor(x)


@njit(**IN)
def _ray(x, y, cam):
    """The direction a point of the picture looks into; cam: Eye.pack()."""
    foc, k = cam[12], cam[13]
    g = 1. / (foc * (1 + k))
    qx, qy = (x + .5 - cam[14]) * g, (cam[15] - y - .5) * g
    q2 = qx * qx + qy * qy
    ca, q = 1. / math.sqrt(1 + q2), math.sqrt(q2)
    s = q * k * ca
    c = math.sqrt(max(0., 1 - s * s))
    sn, co = q * ca * c + ca * s, ca * c - q * ca * s
    m = sn / q if q > 1e-7 else 1. + k
    a, b = qx * m, qy * m
    return a * cam[3] + b * cam[6] + co * cam[9], a * cam[4] + b * cam[7] + co * cam[10], a * cam[5] + b * cam[8] + co * cam[11]


# ==================================================================== how far it is to the line of a height
@njit(cache=True)
def _edt(mask):
    """The distance of every cell to the next one that is set, in cells."""
    n, m = mask.shape
    big = 1e12
    g = np.empty((n, m))
    for x in range(m):
        d = big
        for y in range(n):
            d = 0. if mask[y, x] else d + 1
            g[y, x] = d
        d = big
        for y in range(n - 1, -1, -1):
            d = 0. if mask[y, x] else d + 1
            g[y, x] = min(g[y, x], d)
    out = np.empty((n, m), np.float32)
    v, z = np.empty(m, np.int64), np.empty(m + 1)
    for y in range(n):
        k = 0
        v[0], z[0], z[1] = 0, -big, big
        for q in range(1, m):
            fq = min(g[y, q], 1e5) ** 2 + q * q
            s = (fq - (min(g[y, v[k]], 1e5) ** 2 + v[k] ** 2)) / (2. * q - 2. * v[k])
            while s <= z[k]:
                k -= 1
                s = (fq - (min(g[y, v[k]], 1e5) ** 2 + v[k] ** 2)) / (2. * q - 2. * v[k])
            k += 1
            v[k], z[k], z[k + 1] = q, s, big
        k = 0
        for q in range(m):
            while z[k + 1] < q:
                k += 1
            out[y, q] = math.sqrt((q - v[k]) ** 2 + min(g[y, v[k]], 1e5) ** 2)
    return out


def smoothed(h, n):
    if n <= 0:
        return h.astype(np.float32)
    r = int(3 * n + 1)
    k = np.exp(-.5 * (np.arange(-r, r + 1) / n) ** 2)
    k /= k.sum()
    q = np.pad(h, r, mode="edge")
    q = np.apply_along_axis(lambda v: np.convolve(v, k, "valid"), 0, q)
    return np.apply_along_axis(lambda v: np.convolve(v, k, "valid"), 1, q).astype(np.float32)


class Rock:
    """An island as a pile of shapes. far[i]: metres to the line of height levels[i], positive inside."""
    ALL = {}

    def __init__(self, place, box, n, tall=1.8, every=1, soft=1.5, sink=None):
        p = F.PLACES[place]
        c = p["cell"]
        x0, x1, z0, z1 = box
        i0, i1, j0, j1 = (int((v - o) / c) for v, o in ((x0, p["x0"]), (x1, p["x0"]), (z0, p["z0"]), (z1, p["z0"])))
        h = np.load(F.W_ + place + "_h.npy")[j0:j1, i0:i1]
        h = smoothed(h, soft)[::every, ::every]
        c *= every
        xs, zs = x0 + np.arange(h.shape[1]) * c, z0 + np.arange(h.shape[0]) * c
        if sink is not None:
            h = h - sink(xs[None], zs[:, None])
        edge = np.minimum.reduce(np.broadcast_arrays(np.arange(h.shape[1])[None], np.arange(h.shape[1])[::-1][None], np.arange(h.shape[0])[:, None], np.arange(h.shape[0])[::-1][:, None]))
        h = np.where(edge < 3, -20., h)
        top = float(h.max())
        self.step = top * tall / (n + .15)
        self.levels = (np.arange(n) + .12) * top / (n + .15)
        self.y = self.levels * tall
        gz, gx = np.gradient(h, c)
        g = np.sqrt(gx * gx + gz * gz) + 1e-3
        far = []
        for L in self.levels:
            m = h >= L
            d = np.where(m, _edt(~m) - .5, .5 - _edt(m)) * c
            near = np.clip((h - L) / g, -1.6 * c, 1.6 * c)
            k = np.clip(2.6 - np.abs(d) / c, 0, 1)
            far.append(smoothed(d * (1 - k) + near * k, .8))
        self.far = np.ascontiguousarray(np.array(far), np.float32)
        w = np.maximum(h, 0)
        self.mx, self.mz = float((w * xs[None]).sum() / w.sum()), float((w * zs[:, None]).sum() / w.sum())
        self.grid = arr([xs[0] - self.mx, zs[0] - self.mz, c])
        self.R = arr([math.sqrt(max(float((m_ >= 0).sum()) * c * c / PI, 1.)) for m_ in self.far])                    # as big as a round one
        X, Z = np.meshgrid(xs - self.mx, zs - self.mz)
        self.wide = arr([float(np.sqrt((X * X + Z * Z)[m_ >= -c]).max()) if (m_ >= 0).any() else 1. for m_ in self.far])
        self.top, self.n = top * tall, n

    def pile(self, light=1., colour=GOLD):
        """The plates where they belong."""
        q = np.zeros((self.n, 23), np.float32)
        q[:, 0], q[:, 1], q[:, 2], q[:, 3], q[:, 4] = np.arange(self.n), self.y + self.step, self.step, 1, 1
        q[:, 9], q[:, 11], q[:, 13:16], q[:, 17], q[:, 19] = .010, light, colour, self.R, 1
        return q


# a plate: 0 which shape, 1 where its upper face is, 2 how thick it is, 3 size, 4 5 turned (cos, sin), 6 7 moved, 8 9 10 waves of its rim (metres, per metre, phase), 11 light of the rim, 12 how long it drips, 13 14 15 colour,
# 16 how round it is, 17 as big as this, 18 swollen by (metres), 19 light of its face
@njit(**IN)
def _far(S, G, q, px, pz):
    """Metres from here to the rim of the plate q, positive inside."""
    x, z = px - q[6], pz - q[7]
    x, z = (q[4] * x + q[5] * z) / q[3], (-q[5] * x + q[4] * z) / q[3]
    d = 0.
    if q[16] < 1.:
        n, m = S.shape[1], S.shape[2]
        u, v = (x + q[20] - G[0]) / G[2], (z + q[21] - G[1]) / G[2]
        a, b = min(max(u, 0.), m - 1.01), min(max(v, 0.), n - 1.01)
        out = abs(u - a) + abs(v - b)
        i, j = int(a), int(b)
        a, b = a - i, b - j
        l = int(q[0])
        d = (S[l, j, i] * (1 - a) + S[l, j, i + 1] * a) * (1 - b) + (S[l, j + 1, i] * (1 - a) + S[l, j + 1, i + 1] * a) * b
        f = q[0] - l
        if f > .001 and l + 1 < S.shape[0]:
            l += 1
            d = d * (1 - f) + f * ((S[l, j, i] * (1 - a) + S[l, j, i + 1] * a) * (1 - b) + (S[l, j + 1, i] * (1 - a) + S[l, j + 1, i + 1] * a) * b)
        d -= .7 * out * G[2]
    if q[16] > 0.:
        d = d * (1 - q[16]) + q[16] * (q[17] - math.sqrt(x * x + z * z))
    if q[8] > 0.:
        k = q[9]
        d += q[8] * (.5 * math.sin(k * x + q[10]) + .5 * math.sin(k * 1.27 * z - q[10] * 1.21 + 1.) + .35 * math.sin(k * 2.1 * (x + z) + q[10] * 1.7))
    return (d + q[18]) * q[3]


@njit(**IN)
def _finger(px, pz, q, t):
    """How far the plate drips here, 0 to 1: round fingers along its rim."""
    a = math.atan2(pz - q[7], px - q[6])
    w = 1.1 * math.sin(a * 5 + q[0] * 1.7) + .8 * math.sin(a * 9 - q[0] * 2.3 + 1.)
    u = _fr((a / TAU + .03 * w) * 15. + q[0] * .37)
    b = 1 - abs(2 * u - 1)
    c = .35 + .65 * (.5 + .5 * math.sin(math.floor((a / TAU + .03 * w) * 15. + q[0] * .37) * 2.399 + q[0]))
    return math.sqrt(max(0., 1 - (1 - _sat(b * 1.5)) ** 2)) * c * _ss(0., .5, b)


@njit(**IN)
def _trace(S, W, G, Q, cam, ox, oy, oz, dx, dy, dz, foc, lw, t, fog):
    """The first plate this ray meets: red, green, blue, how far away it is (0: none) and whether that is its side."""
    n = len(Q)
    down = dy < 0
    if abs(dy) < 1e-5:
        dy = -1e-5 if down else 1e-5
    i = n - 1 if down else 0
    step = -1 if down else 1
    inv = 1. / dy
    hs = math.sqrt(dx * dx + dz * dz) + 1e-6
    while 0 <= i < n:
        q = Q[i]
        i += step
        if q[11] <= 0. and q[19] <= 0.:
            continue
        top, foot = q[1], q[1] - q[2]
        reach = q[2] + q[12]
        s0, s1 = ((top if down else foot) - oy) * inv, ((top - reach if down else top) - oy) * inv
        if s1 <= 0.:
            continue
        s0 = max(s0, 0.)
        px, pz = ox + dx * s0, oz + dz * s0
        # too far away to matter
        l = int(q[0])
        ex, ez = px - q[6], pz - q[7]
        r_ = max(W[l], q[17] * _ss(0., .01, q[16])) * q[3] + q[18] * q[3] + 1.6 * q[8] + 4.
        if s0 > 0. or True:
            b = ex * dx + ez * dz
            far = ex * ex + ez * ez - r_ * r_
            if far > 0. and (b > 0. or b * b < far * hs * hs):
                continue
        d = _far(S, G, q, px, pz)
        if d >= 0. and s0 > 0.:
            w = s0 / foc
            e = 99.
            if d < 60. * w * (1. + abs(inv) * .3):
                a = max(3., w)
                gx, gz = (_far(S, G, q, px + a, pz) - _far(S, G, q, px - a, pz)) / (2 * a), (_far(S, G, q, px, pz + a) - _far(S, G, q, px, pz - a)) / (2 * a)
                g2 = 0.
                for c in (3, 6):
                    k = cam[c + 1] * inv
                    g_ = w * (gx * (cam[c] - dx * k) + gz * (cam[c + 2] - dz * k))
                    g2 += g_ * g_
                e = d / max(math.sqrt(g2), 1e-3)
            f = q[11] * (_sat(lw + .5 - e) + .34 * math.exp(-e / (lw * 2.4))) * (1. if down else .6)
            if q[19] <= 0. and f < .05:                      # only a line on the water
                continue
            m = q[19] * (1. if down else .5)
            k = math.exp(-s0 * fog)
            return (q[13] * f + .022 * m) * k, (q[14] * f + .014 * m) * k, (q[15] * f + .055 * m) * k, s0, 0
        s, was = s0, d
        for _ in range(16):
            s += max(abs(d) * .82, .6 + s0 * .0006) / hs
            if s >= s1:
                break
            px, pz = ox + dx * s, oz + dz * s
            d = _far(S, G, q, px, pz)
            if d >= 0. and was < 0. or abs(d) < .5 + s * .0007 or (d < 0.) != (was < 0.):
                y = oy + dy * s
                deep = top - y
                if deep > q[2] and down or y < foot:
                    k = _finger(px, pz, q, t)
                    if deep > q[2] + q[12] * k or k < .02:
                        was = d
                        s += (4. + s0 * .002) / hs
                        continue
                    v = (deep - q[2]) / max(q[12] * k, 1e-3)
                    c = q[11] * (.26 + .74 * _ss(.45, 1., v))
                else:
                    e = deep * foc / max(s, 1.)
                    c = q[11] * (_sat(lw * .8 + .5 - e) + .30 * math.exp(-e / (lw * 2.6)) + .035)
                k = math.exp(-s * fog)
                return (q[13] * c + .010 * q[19]) * k, (q[14] * c * .95 + .007 * q[19]) * k, (q[15] * c + .030 * q[19]) * k, s, 1
            was = d
    return 0., 0., 0., 0., 0


@njit(**IN)
def _ripple(d, gap, reach, px, t):
    """Thin lines d metres off the shore, moving out. px: points of the picture per metre here."""
    e = abs(_fr(d / gap - t * .42) - .5) * gap * px
    return _sat(1.7 - e) * _ss(3., 9., gap * px) * math.exp(-max(d, 0.) / reach) * _sat(d / gap * 2.)


@njit(**JIT_OPTS)
def k_slices(C, M, Z, S, W, G, Q, cam, sea, rings, sky, t):
    """sea: 0 its height, 1 how much it mirrors, 2 how much gold flows in it, 3 how wild it is, 4 5 middle of the waves, 6 how far the gold reaches, 7 fog per metre. rings: x, z, radius, width, light, r, g, b.
    sky: 0 1 2 the glow behind, 3 4 its place in the picture (y, x), 5 its size, 6 how strong, 7 light at the horizon, 8 width of the lines."""
    h_, w_ = C.shape[0], C.shape[1]
    foc, lw = cam[12], sky[8]
    for y in range(h_):
        for x in range(w_):
            dx, dy, dz = _ray(x, y, cam)
            r, g, b, s, side = _trace(S, W, G, Q, cam, cam[0], cam[1], cam[2], dx, dy, dz, foc, lw, t, sea[7])
            m = WALL if side else ROCK
            ssea = (sea[0] - cam[1]) / dy if abs(dy) > 1e-5 else -1.
            if ssea > 0. and (s <= 0. or ssea < s):
                s = ssea
                px, pz = cam[0] + dx * s, cam[2] + dz * s
                a = sea[3]
                k = 1. / (22. + s * .012)
                wx = a * (math.sin(px * k + pz * k * .6 + t * 2.1) + .7 * math.sin(pz * k * 1.9 - t * 2.9)) * .02
                wz = a * (math.sin(pz * k * 1.3 - px * k * .4 - t * 1.7) + .7 * math.sin(px * k * 2.3 + t * 2.3)) * .02
                r, g, b = .008 * sea[12], .012 * sea[12], .052 * sea[12]
                if sea[8] > 0.:
                    if sea[11] >= 0.:
                        f = math.sqrt(px * px + pz * pz) - sea[11]
                    else:
                        f = -1e9
                        for j in range(len(Q)):
                            if Q[j, 22] > 0.:
                                f = max(f, _far(S, G, Q[j], px, pz))
                        f = -f
                    f = sea[8] * _ripple(f, sea[9], sea[10], foc / s * max(.12, abs(dy)), t)
                    r, g, b = r + .20 * f, g + .42 * f, b + 1.0 * f
                if sea[1] > 0.:
                    r2, g2, b2, s2, _ = _trace(S, W, G, Q, cam, px, sea[0] + .5, pz, dx + wx, max(1e-3, -dy + abs(wz) * .4), dz + wz, foc, lw * 1.2, t, sea[7])
                    f = sea[1] * (.40 + .60 * _sat(1. + dy * 1.4))
                    r, g, b = r + r2 * f, g + g2 * f, b + b2 * f
                if sea[2] > 0.:                              # liquid: lines of height of the waves themselves
                    ex, ez = px - sea[4], pz - sea[5]
                    q = math.sqrt(ex * ex + ez * ez)
                    n = 1.7 * math.sin(q * .0085 - t * 5.) + 1.1 * math.sin(px * .0061 + 1.3 * math.sin(pz * .0047 + t * 1.1) + t * 1.4) + .9 * math.sin(pz * .0073 - px * .002 - t * 1.8)
                    u = _fr(n * 1.35)
                    d = abs(u - .5)
                    ln = _sat((.11 + s * .00004 - d) / .05 + .5) * _sat(2.6 - s / 2200.)
                    v = sea[2] * _sat((sea[6] - q) / 260. + .5)
                    r, g, b = r + v * ln, g + v * ln * .68, b + v * ln * .20
                for j in range(len(rings)):
                    if rings[j, 4] > .004:
                        ex, ez = px - rings[j, 0], pz - rings[j, 1]
                        d = abs(math.sqrt(ex * ex + ez * ez) - rings[j, 2]) / max(rings[j, 3], s * 1.6 / foc)
                        if d < 3.:
                            q = rings[j, 4] * math.exp(-d * d)
                            r, g, b = r + rings[j, 5] * q, g + rings[j, 6] * q, b + rings[j, 7] * q
                m = WATER
            elif s <= 0.:
                u, v = (x - sky[4] * w_) / (w_ * sky[5]), (y - sky[3] * h_) / (w_ * sky[5])
                k = sky[6] * math.exp(-(u * u + v * v))
                l = sky[7] * math.exp(-max(0., dy) * 9.)
                r, g, b = .004 + sky[0] * k + .01 * l, .003 + sky[1] * k + .10 * l, .012 + sky[2] * k + .15 * l
                m, s = SKY, 1e6
            C[y, x, 0], C[y, x, 1], C[y, x, 2] = r, g, b
            M[y, x], Z[y, x] = m, s


NO = np.zeros((0, 8), np.float32)


@njit(cache=True)
def _pieces(m):
    """Numbers the pieces of land, 1, 2, 3 ..."""
    n, k = m.shape
    out = np.zeros((n, k), np.int32)
    todo = np.empty((n * k, 2), np.int32)
    c = 0
    for y in range(n):
        for x in range(k):
            if m[y, x] and not out[y, x]:
                c += 1
                out[y, x], todo[0, 0], todo[0, 1], top = c, y, x, 1
                while top:
                    top -= 1
                    a, b = todo[top, 0], todo[top, 1]
                    for d in range(4):
                        i, j = a + (d == 0) - (d == 1), b + (d == 2) - (d == 3)
                        if 0 <= i < n and 0 <= j < k and m[i, j] and not out[i, j]:
                            out[i, j], todo[top, 0], todo[top, 1] = c, i, j
                            top += 1
    return out, c


class Isles:
    """The country, every island for itself: its shore, and the line of its mountains."""

    def __init__(self, every=4, peaks=430., most=18):
        p = F.PLACES["isles"]
        c = p["cell"]
        h = np.load(F.W_ + "isles_h.npy")
        m = h.shape[0] // every * every, h.shape[1] // every * every
        land = (h[:m[0], :m[1]] > 1.).reshape(m[0] // every, every, m[1] // every, every).mean((1, 3))
        high = np.maximum(h[:m[0], :m[1]], 0).reshape(m[0] // every, every, m[1] // every, every).mean((1, 3))
        c *= every
        x0, z0 = p["x0"] + c / 2, p["z0"] + c / 2
        lab, n = _pieces(land >= .5)
        big = np.bincount(lab.ravel(), minlength=n + 1)[1:]
        order = [int(k) + 1 for k in np.argsort(-big)[:most] if big[k] > 12]
        self.far, self.mid, wide, R, self.kind = [], [], [], [], []
        yy, xx = np.mgrid[0:lab.shape[0], 0:lab.shape[1]]
        for q in order:
            me = lab == q
            cx, cz = x0 + xx[me].mean() * c, z0 + yy[me].mean() * c
            for w in (0, 1):
                m_ = me if w == 0 else me & (smoothed(high, 1.5) > peaks)
                if m_.sum() < (14 if w == 0 else 60):
                    continue
                soft = smoothed(np.where(me, land if w == 0 else m_.astype(np.float32), 0), .9)
                d = np.where(soft >= .5, _edt(soft < .5) - .5, .5 - _edt(soft >= .5)) * c
                gz, gx = np.gradient(soft, c)
                near = np.clip((soft - .5) / (np.sqrt(gx * gx + gz * gz) + 1e-6), -1.6 * c, 1.6 * c)
                k = np.clip(2.4 - np.abs(d) / c, 0, 1)
                d = smoothed(d * (1 - k) + near * k, .7)
                self.far.append(d)
                self.mid.append((cx, cz))
                X, Z = x0 + xx * c - cx, z0 + yy * c - cz
                wide.append(float(np.sqrt((X * X + Z * Z)[d > -c]).max()))
                R.append(math.sqrt(float(me.sum()) * c * c / PI))
                self.kind.append((order.index(q), w))
        self.far = np.ascontiguousarray(np.array(self.far), np.float32)
        self.mid, self.wide, self.R, self.kind = np.array(self.mid), arr(wide), arr(R), np.array(self.kind)
        self.grid, self.n = arr([x0, z0, c]), len(self.far)

    def pile(self):
        q = np.zeros((self.n, 23), np.float32)
        q[:, 0], q[:, 3], q[:, 4] = np.arange(self.n), 1, 1
        q[:, 6:8] = self.mid
        q[:, 20:22] = self.mid
        q[:, 1] = 300 + 1500 * self.kind[:, 1]
        q[:, 2] = 300 + 700 * self.kind[:, 1]
        q[:, 11], q[:, 13:16], q[:, 17], q[:, 19] = np.where(self.kind[:, 1], .5, 1.), GOLD, self.R, 1
        q[:, 22] = 1 - self.kind[:, 1]
        return q


def rocks(which):
    """The two islands this film cuts into slices; metres round their middle."""
    if which not in Rock.ALL:
        Rock.ALL[which] = Isles() if which == "isles" else \
            Rock("kallur", (-3900., -2300., -40700., -38900.), 17, tall=2.3, every=1, soft=2., sink=lambda x, z: np.clip((z + 39560.) * 1.3 + 60. * np.sin(x / 130.), 0, None)) if which == "kallur" else \
            Rock("vagar", (-35900., -33900., -7300., -6200.), 14, tall=3.2, every=1, soft=2.)
    return Rock.ALL[which]


def slices(rock, Q, eye, sea=(0., .55, 0., 1., 0., 0., 9e9, 0.), rings=NO, sky=(.12, .05, .30, .36, .5, .55, 1., .5, 1.6), t=0.):
    clear()
    Q = np.ascontiguousarray(Q[np.argsort(Q[:, 1], kind="stable")], np.float32)
    sea = tuple(sea) + (0., .28, 260., 3200., 700., 1.6)[len(sea) - 7:]
    k_slices(F.light(), F.material(), F.depth(), rock.far, rock.wide, rock.grid, Q, packed(eye), arr(sea), arr(rings).reshape(-1, 8), arr(sky), float(t))
    sound(F.light())


# ==================================================================== a ball of liquid
@njit(**IN)
def _drops(P, B, W, x, y, z):
    """How far it is to the liquid. B: x, y, z, radius of every drop; W: 0 how high its waves are, 1 how close, 2 their phase, 3 how long the spikes are, 4 how it is squeezed (y), 5 how far the drops reach for each other."""
    y_ = (y - B[0, 1]) / W[4] + B[0, 1]
    k = W[5]
    d = 1e9
    for i in range(len(B)):
        if B[i, 3] > .001:
            ex, ey, ez = x - B[i, 0], y_ - B[i, 1], z - B[i, 2]
            e = math.sqrt(ex * ex + ey * ey + ez * ez) - B[i, 3]
            if d > 1e8:
                d = e
            else:
                h = _sat(.5 + .5 * (d - e) / k)
                d = d * (1 - h) + e * h - k * h * (1 - h)
    if d < .6:
        ex, ey, ez = x - B[0, 0], y_ - B[0, 1], z - B[0, 2]
        f = W[1]
        d -= W[0] * (math.sin(ex * f + W[2]) * math.sin(ey * f * 1.1 - W[2] * .8 + 1.) + .6 * math.sin(ez * f * 1.3 + W[2] * 1.1) * math.sin((ex + ey) * f * .9 + 2.) + .4 * math.sin(f * 1.9 * (ey - ez) - W[2] * 1.5))
        if W[3] > .004:
            r = math.sqrt(ex * ex + ey * ey + ez * ez) + 1e-6
            best = 0.
            for i in range(len(P)):
                c = (ex * P[i, 0] + ey * P[i, 1] + ez * P[i, 2]) / r
                if c > best:
                    best = c
            d -= W[3] * math.exp(-(1 - best) * 24.)
    return d * min(1., W[4])


@njit(**IN)
def _meet(P, B, W, ox, oy, oz, dx, dy, dz, cx, cy, cz, big, near):
    """Along a ray to the liquid: how far, or -1."""
    ex, ey, ez = cx - ox, cy - oy, cz - oz
    b = ex * dx + ey * dy + ez * dz
    c = ex * ex + ey * ey + ez * ez - big * big
    q = b * b - c
    if q <= 0.:
        return -1.
    q = math.sqrt(q)
    s, end = max(b - q, near), b + q
    for _ in range(64):
        if s >= end:
            return -1.
        d = _drops(P, B, W, ox + dx * s, oy + dy * s, oz + dz * s)
        if d < .0025 * s * .25 + .001:
            return s
        s += d * .72
    return -1.


@njit(**IN)
def _skin(P, B, W, x, y, z, dx, dy, dz, s, foc, L, t):
    """What the liquid looks like here. L: 0 lines per unit, 1 how they run, 2 their light, 3 width, 4 light of its rim, 5 light of the body."""
    e = .012
    nx = _drops(P, B, W, x + e, y, z) - _drops(P, B, W, x - e, y, z)
    ny = _drops(P, B, W, x, y + e, z) - _drops(P, B, W, x, y - e, z)
    nz = _drops(P, B, W, x, y, z + e) - _drops(P, B, W, x, y, z - e)
    l = 1. / math.sqrt(nx * nx + ny * ny + nz * nz + 1e-12)
    nx, ny, nz = nx * l, ny * l, nz * l
    face = max(0., -(nx * dx + ny * dy + nz * dz))
    k = 2 * (nx * dx + ny * dy + nz * dz)
    rx, ry, rz = dx - k * nx, dy - k * ny, dz - k * nz
    # lines of height, always as wide in the picture
    steep = math.sqrt(max(1e-4, 1 - ny * ny))
    u = y * L[0] + L[1]
    d = abs(_fr(u) - .5) / (L[0] * steep) * foc / s              # points of the picture to the line
    ln = _sat(L[3] + .5 - d) + .32 * math.exp(-d / (L[3] * 2.2))
    ln *= _sat(steep * 3.)
    rim = (1 - face) ** 3
    spot = max(0., rx * .45 + ry * .80 - rz * .40) ** 38
    low = max(0., rx * -.70 + ry * -.10 + rz * .70) ** 6
    a, c = L[2] * ln, L[4]
    return .010 + 1.0 * a + c * rim * .55 + 1.2 * spot + .10 * c * low, .006 + .68 * a + c * rim * .30 + 1.05 * spot + .20 * c * low, .030 + .20 * a + c * rim * 1.05 + .75 * spot + .30 * c * low


@njit(**JIT_OPTS)
def k_ball(C, M, P, B, W, L, cam, sea, rings, sky, t):
    h_, w_ = C.shape[0], C.shape[1]
    foc = cam[12]
    cx, cy, cz, big = 0., 0., 0., 0.
    m = 0.
    for i in range(len(B)):
        w = B[i, 3] + 1e-4
        cx, cy, cz, m = cx + B[i, 0] * w, cy + B[i, 1] * w, cz + B[i, 2] * w, m + w
    cx, cy, cz = cx / m, cy / m, cz / m
    for i in range(len(B)):
        if B[i, 3] > .001:
            big = max(big, math.sqrt((B[i, 0] - cx) ** 2 + ((B[i, 1] - cy) * max(1., W[4])) ** 2 + (B[i, 2] - cz) ** 2) + B[i, 3] * max(1., W[4]))
    big += W[0] * 2 + W[3] + .12
    for y in range(h_):
        for x in range(w_):
            dx, dy, dz = _ray(x, y, cam)
            s = _meet(P, B, W, cam[0], cam[1], cam[2], dx, dy, dz, cx, cy, cz, big, .05)
            ssea = (sea[0] - cam[1]) / dy if dy < -1e-5 else -1.
            if s > 0. and (ssea < 0. or s < ssea):
                r, g, b = _skin(P, B, W, cam[0] + dx * s, cam[1] + dy * s, cam[2] + dz * s, dx, dy, dz, s, foc, L, t)
                m_ = 8
            elif ssea > 0.:
                s = ssea
                px, pz = cam[0] + dx * s, cam[2] + dz * s
                a = sea[3]
                k = 5. / (1. + s * .10)
                wx = a * (math.sin(px * k + pz * k * .6 + t * 2.1) + .7 * math.sin(pz * k * 1.9 - t * 2.9)) * .03
                wz = a * (math.sin(pz * k * 1.3 - px * k * .4 - t * 1.7) + .7 * math.sin(px * k * 2.3 + t * 2.3)) * .03
                r, g, b = .012, .018, .080
                f = sea[7] * _ripple(math.sqrt(px * px + pz * pz) - .6, .62, 9., foc / s * max(.12, abs(dy)), t)
                r, g, b = r + .20 * f, g + .42 * f, b + 1.0 * f
                ex, ey, ez = dx + wx, max(1e-3, -dy + abs(wz) * .4), dz + wz
                l = 1. / math.sqrt(ex * ex + ey * ey + ez * ez)
                ex, ey, ez = ex * l, ey * l, ez * l
                s2 = _meet(P, B, W, px, sea[0], pz, ex, ey, ez, cx, cy, cz, big, .01)
                if s2 > 0.:
                    r2, g2, b2 = _skin(P, B, W, px + ex * s2, sea[0] + ey * s2, pz + ez * s2, ex, ey, ez, s + s2, foc, L, t)
                    f = sea[1] * (.40 + .60 * _sat(1. + dy * 1.4))
                    r, g, b = r + r2 * f, g + g2 * f, b + b2 * f
                if sea[2] > 0.:
                    ex, ez = px - sea[4], pz - sea[5]
                    q = math.sqrt(ex * ex + ez * ez)
                    n = 1.7 * math.sin(q * 3.4 - t * 5.) + 1.1 * math.sin(px * 2.4 + 1.3 * math.sin(pz * 1.9 + t * 1.1) + t * 1.4) + .9 * math.sin(pz * 2.9 - px * .8 - t * 1.8)
                    d = abs(_fr(n * 1.1) - .5)
                    ln = _sat((.12 + s * .012 - d) / .05 + .5) * _sat(2.2 - s / 9.)
                    v = sea[2] * _sat((sea[6] - q) / .8 + .5)
                    r, g, b = r + v * ln, g + v * ln * .68, b + v * ln * .20
                for j in range(len(rings)):
                    if rings[j, 4] > .004:
                        ex, ez = px - rings[j, 0], pz - rings[j, 1]
                        d = abs(math.sqrt(ex * ex + ez * ez) - rings[j, 2]) / max(rings[j, 3], s * 1.2 / foc)
                        if d < 3.:
                            q = rings[j, 4] * math.exp(-d * d)
                            r, g, b = r + rings[j, 5] * q, g + rings[j, 6] * q, b + rings[j, 7] * q
                m_ = WATER
            else:
                u, v = (x - sky[4] * w_) / (w_ * sky[5]), (y - sky[3] * h_) / (w_ * sky[5])
                k = sky[6] * math.exp(-(u * u + v * v))
                l = sky[7] * math.exp(-max(0., dy) * 9.)
                r, g, b = .004 + sky[0] * k + .01 * l, .003 + sky[1] * k + .10 * l, .012 + sky[2] * k + .15 * l
                m_ = SKY
            C[y, x, 0], C[y, x, 1], C[y, x, 2] = r, g, b
            M[y, x] = m_


def sphere(n):
    """n directions, evenly."""
    k = np.arange(n) + .5
    v, w = np.arccos(1 - 2 * k / n), PI * (1 + 5 ** .5) * k
    return np.stack([np.sin(v) * np.cos(w), np.cos(v), np.sin(v) * np.sin(w)], 1).astype(np.float32)


HALF = {}


def liquid(P, B, W, L, eye, sea=(0., .55, 0., 1., 0., 0., 9e9), rings=NO, sky=(.12, .05, .30, .36, .5, .55, 1., .5), t=0.):
    clear()
    p = D.PAGE
    w, h = p.w // 2, p.h // 2
    if (w, h) not in HALF:
        HALF[w, h] = np.zeros((h, w, 3), np.float32), np.zeros((h, w), np.uint8)
    C, M = HALF[w, h]
    k_ball(C, M, arr(P), arr(B), arr(W), arr(L), eye.pack(w, h).astype(np.float32), arr(tuple(sea) + (.26,)), arr(rings).reshape(-1, 8), arr(sky), float(t))
    sound(C)
    big = F.light()
    big[:] = np.repeat(np.repeat(C, 2, 0), 2, 1)
    big[1:-1, 1:-1] = .25 * (big[:-2, :-2] + big[2:, 2:] + big[:-2, 2:] + big[2:, :-2])      # smooth again
    F.material()[:] = np.repeat(np.repeat(M, 2, 0), 2, 1)


# ==================================================================== the town: every house a bar that rises and falls
@njit(cache=True)
def _plots(V, N, A, Z, x0, z0, c, n, m, y0):
    """The ground plan of every house on a grid: its number, or -1. Also its height."""
    out = np.full((n, m), -1, np.int32)
    high = np.zeros(len(A) - 1, np.float32)
    for b in range(len(A) - 1):
        for f in range(A[b], A[b + 1]):
            k = N[f]
            if k < 3:
                continue
            area = 0.
            lo, hi, u0, u1 = 1e9, -1e9, 1e9, -1e9
            for i in range(k):
                j = (i + 1) % k
                area += V[f, i, 0] * V[f, j, 2] - V[f, j, 0] * V[f, i, 2]
                lo, hi = min(lo, V[f, i, 2]), max(hi, V[f, i, 2])
                u0, u1 = min(u0, V[f, i, 0]), max(u1, V[f, i, 0])
                high[b] = max(high[b], V[f, i, 1])
            if abs(area) < 1. or u1 < x0 or u0 > x0 + m * c or hi < z0 or lo > z0 + n * c:
                continue
            for y in range(max(0, int((lo - z0) / c)), min(n, int((hi - z0) / c) + 2)):
                pz = z0 + (y + .5) * c
                for x in range(max(0, int((u0 - x0) / c)), min(m, int((u1 - x0) / c) + 2)):
                    px = x0 + (x + .5) * c
                    inside = False
                    for i in range(k):
                        j = (i + 1) % k
                        if (V[f, i, 2] > pz) != (V[f, j, 2] > pz) and px < (V[f, j, 0] - V[f, i, 0]) * (pz - V[f, i, 2]) / (V[f, j, 2] - V[f, i, 2]) + V[f, i, 0]:
                            inside = not inside
                    if inside:
                        out[y, x] = b
    return out, high


class Town:
    """The middle of Torshavn, flat as a map."""
    ONE = None

    def __init__(self, centre=(10., 10.), half=470., c=1.):
        t = F.W_
        import json
        g = json.load(open(t + "town.json"))
        n = int(2 * half / c)
        x0, z0 = centre[0] - half, centre[1] - half
        V, N, A = np.load(t + "town_v.npy"), np.load(t + "town_n.npy"), np.load(t + "town_start.npy")
        no, high = _plots(V, N, A, 0, x0, z0, c, n, n, 0.)
        # a small gap between neighbours
        for a in (0, 1):
            d = np.diff(no, axis=a) != 0
            k = np.zeros_like(no, bool)
            both = (no[1:] >= 0) & (no[:-1] >= 0) & d if a == 0 else (no[:, 1:] >= 0) & (no[:, :-1] >= 0) & d
            if a == 0:
                k[1:] |= both
            else:
                k[:, 1:] |= both
            no = np.where(k, -1, no)
        used = np.unique(no[no >= 0])
        table = np.full(len(high) + 1, -1, np.int32)
        table[used] = np.arange(len(used))
        self.no = np.ascontiguousarray(np.where(no >= 0, table[no], -1), np.int32)
        m = no >= 0
        self.sd = np.ascontiguousarray(np.where(m, _edt(~m) - .5, .5 - _edt(m)) * c, np.float32)
        yy, xx = np.mgrid[0:n, 0:n]
        k = self.no.ravel()
        w = np.bincount(k[k >= 0], minlength=len(used))
        self.x = x0 + (np.bincount(k[k >= 0], xx.ravel()[k >= 0], len(used)) / w + .5) * c
        self.z = z0 + (np.bincount(k[k >= 0], yy.ravel()[k >= 0], len(used)) / w + .5) * c
        h = np.load(t + "town_h.npy")
        X, Z = (x0 + (np.arange(n) + .5) * c - g["x0"]) / g["cell"], (z0 + (np.arange(n) + .5) * c - g["z0"]) / g["cell"]
        i, j = X.astype(int), Z.astype(int)
        a, b = (X - i)[None].astype(np.float32), (Z - j)[:, None].astype(np.float32)
        cut = lambda h: (h[np.ix_(j, i)] * (1 - a) + h[np.ix_(j, i + 1)] * a) * (1 - b) + (h[np.ix_(j + 1, i)] * (1 - a) + h[np.ix_(j + 1, i + 1)] * a) * b
        self.h = np.ascontiguousarray(smoothed(cut(h), 2.), np.float32)
        self.coast = np.ascontiguousarray(smoothed(cut(np.load(t + "town_sdf.npy")), 1.2), np.float32)
        gz, gx = np.gradient(self.h, c)
        self.slope = np.ascontiguousarray(np.sqrt(gx * gx + gz * gz) + 1e-3, np.float32)
        ground = self.h[np.clip(((self.z - z0) / c).astype(int), 0, n - 1), np.clip(((self.x - x0) / c).astype(int), 0, n - 1)]
        self.tall = np.clip(high[used] - ground, 3., 26.)
        self.grid, self.n = arr([x0, z0, c]), len(used)
        self.size = w * c * c


def town():
    if Town.ONE is None:
        Town.ONE = Town()
    return Town.ONE


@njit(cache=True)
def _roofs(NO, H, out):
    """How high the houses get in every square of 16 cells and the ones next to it."""
    n, m = NO.shape
    a, b = out.shape
    own = np.zeros((a, b), np.float32)
    for y in range(0, n, 2):
        for x in range(0, m, 2):
            k = NO[y, x]
            if k >= 0 and H[k] > own[y >> 4, x >> 4]:
                own[y >> 4, x >> 4] = H[k]
    for y in range(a):
        for x in range(b):
            q = 0.
            for i in range(max(0, y - 1), min(a, y + 2)):
                for j in range(max(0, x - 1), min(b, x + 2)):
                    q = max(q, own[i, j])
            out[y, x] = q


@njit(**IN)
def _street(SD, NO, HI, H, LIT, G, ox, oy, oz, dx, dy, dz, top, w1, lw, col, hot, fog):
    """Through the streets: red, green, blue, how far (0: nothing), what (0 roof, 1 wall)."""
    n, m = SD.shape
    hs = math.sqrt(dx * dx + dz * dz) + 1e-6
    s = 0.
    if oy > top:
        if dy >= 0:
            return 0., 0., 0., 0., 0
        s = (top - oy) / dy
    end = -oy / dy if dy < -1e-6 else 2600.
    out = True
    for _ in range(150):
        if s >= end:
            break
        x, y, z = ox + dx * s, oy + dy * s, oz + dz * s
        if dy > 0 and y > top:
            break
        u, v = (x - G[0]) / G[2] - .5, (z - G[1]) / G[2] - .5
        if u < 1. or v < 1. or u > m - 3 or v > n - 3:
            break
        i, j = int(u), int(v)
        hi = HI[j >> 4, i >> 4]
        if y > hi + .2:                                      # above all the roofs near here
            e = 14. * G[2] / hs
            if dy < 0:
                e = min(e, (hi - oy) / dy - s + 1e-3)
            if e > .3 / hs:
                s += e
                out = True
                continue
        a, b = u - i, v - j
        d = (SD[j, i] * (1 - a) + SD[j, i + 1] * a) * (1 - b) + (SD[j + 1, i] * (1 - a) + SD[j + 1, i + 1] * a) * b
        k = NO[int(v + .5), int(u + .5)]
        if d < 0. or k < 0:
            s += max(abs(d) * .95, .30) / hs
            out = True
            continue
        h = H[k]
        if y <= h:
            q = LIT[k]
            r_ = min(1., max(0., q - 1.22) * hot)
            cr, cg, cb = col[0] * (1 - r_) + 1.1 * r_, col[1] * (1 - r_) + .78 * r_, col[2] * (1 - r_) + .22 * r_
            wall = True
            if dy < 0:                                       # did it come in through the roof?
                t_ = (h - oy) / dy
                x, z = ox + dx * t_, oz + dz * t_
                if t_ > 0. and NO[min(n - 1, max(0, int((z - G[1]) / G[2]))), min(m - 1, max(0, int((x - G[0]) / G[2])))] == k:
                    wall = False
                    s = t_
                    u, v = (x - G[0]) / G[2] - .5, (z - G[1]) / G[2] - .5
                    i, j = min(m - 2, max(0, int(u))), min(n - 2, max(0, int(v)))
                    a, b = u - i, v - j
                    d = max(0., (SD[j, i] * (1 - a) + SD[j, i + 1] * a) * (1 - b) + (SD[j + 1, i] * (1 - a) + SD[j + 1, i + 1] * a) * b)
                else:
                    s = max(s - d / hs, t_)
            else:
                s = max(s - d / hs, .01)
            k_ = math.exp(-s * fog)
            if wall:
                y = oy + dy * s
                e = max(0., h - y) / (s * w1)
                f = _sat(lw + .5 - e) + .45 * math.exp(-e / (lw * 3.)) + .10 * _ss(.75, 1., abs(2 * _fr(y / 3.4) - 1)) * _sat(3.4 / (s * w1) / 5. - .2) + .022
                f *= q * k_
                return cr * f, cg * f, cb * f, s, 1
            e = d / (s * w1) * max(.4, min(1., abs(dy) * 1.5))
            f = (_sat(lw + .5 - e) + .30 * math.exp(-e / (lw * 2.4)) + .06) * q * k_
            return cr * f, cg * f, cb * f, s, 0
        step = max(d * .95, .30) / hs
        if dy < 0:
            t_ = (h - oy) / dy
            if s + step >= t_:
                x, z = ox + dx * t_, oz + dz * t_
                if NO[min(n - 1, max(0, int((z - G[1]) / G[2]))), min(m - 1, max(0, int((x - G[0]) / G[2])))] == k:
                    s = t_ + 1e-3
                    out = False
                    continue
        s += step
        out = False
    return 0., 0., 0., 0., 0


@njit(**JIT_OPTS)
def k_town(C, M, SD, NO, HI, LAND, COAST, SLOPE, H, LIT, G, cam, rings, sky, col, look, t):
    """look: 0 width of the lines, 1 how the tops turn gold, 2 light of the ground's lines, 3 mirror in the harbour, 4 light of the shore."""
    h_, w_ = C.shape[0], C.shape[1]
    n, m = SD.shape
    top = 0.
    for i in range(len(H)):
        top = max(top, H[i])
    top += .01
    lw = look[0]
    for y in range(h_):
        for x in range(w_):
            dx, dy, dz = _ray(x, y, cam)
            ex, ey, ez = _ray(x + 1, y, cam)
            w1 = math.sqrt((ex - dx) ** 2 + (ey - dy) ** 2 + (ez - dz) ** 2)
            r, g, b, s, wall = _street(SD, NO, HI, H, LIT, G, cam[0], cam[1], cam[2], dx, dy, dz, top, w1, lw, col, look[1], look[5])
            m_ = WIRE
            if s <= 0.:
                if dy < -1e-4:
                    s = -cam[1] / dy
                    px, pz = cam[0] + dx * s, cam[2] + dz * s
                    u, v = (px - G[0]) / G[2] - .5, (pz - G[1]) / G[2] - .5
                    r, g, b = .002, .004, .010
                    m_ = ROCK
                    fog = math.exp(-s * .0016)
                    if u > 1. and v > 1. and u < m - 3 and v < n - 3:
                        i, j = int(u), int(v)
                        a, c = u - i, v - j
                        sh = (COAST[j, i] * (1 - a) + COAST[j, i + 1] * a) * (1 - c) + (COAST[j + 1, i] * (1 - a) + COAST[j + 1, i + 1] * a) * c
                        w = s * w1 / max(.25, min(1., -dy * 1.4))
                        if sh > 0.:
                            hh = (LAND[j, i] * (1 - a) + LAND[j, i + 1] * a) * (1 - c) + (LAND[j + 1, i] * (1 - a) + LAND[j + 1, i + 1] * a) * c
                            e = abs(_fr(hh / 6.) - .5) * 6. / (SLOPE[j, i] * w)
                            f = look[2] * _sat(1.4 - e) * fog
                            r, g, b = r + col[0] * f, g + col[1] * f, b + col[2] * f
                        else:
                            m_ = WATER
                            f = .24 * _ripple(-sh, 11., 60., 1. / w, t)
                            r, g, b = r + .006 + .20 * f, g + .008 + .42 * f, b + .042 + 1.0 * f
                            if look[3] > 0.:
                                wx, wz = .02 * math.sin(px * .33 + pz * .2 + t * 2.1) + .014 * math.sin(pz * .61 - t * 2.9), .02 * math.sin(pz * .41 - px * .13 - t * 1.7)
                                r2, g2, b2, s2, _ = _street(SD, NO, HI, H, LIT, G, px, .02, pz, dx + wx, max(1e-3, -dy), dz + wz, top, w1 * 1.3, lw, col, look[1], look[5])
                                r, g, b = r + r2 * look[3], g + g2 * look[3], b + b2 * look[3] + .006
                        e = abs(sh) / w
                        f = look[4] * (_sat(lw + .3 - e) + .25 * math.exp(-e / (lw * 3.))) * fog
                        r, g, b = r + 1.0 * f, g + .68 * f, b + .20 * f
                    for j in range(len(rings)):
                        if rings[j, 4] > .004:
                            q = abs(math.sqrt((px - rings[j, 0]) ** 2 + (pz - rings[j, 1]) ** 2) - rings[j, 2]) / max(rings[j, 3], s * w1 * 1.6)
                            if q < 3.:
                                q = rings[j, 4] * math.exp(-q * q) * fog
                                r, g, b = r + rings[j, 5] * q, g + rings[j, 6] * q, b + rings[j, 7] * q
                else:
                    u, v = (x - sky[4] * w_) / (w_ * sky[5]), (y - sky[3] * h_) / (w_ * sky[5])
                    k = sky[6] * math.exp(-(u * u + v * v))
                    l = sky[7] * math.exp(-max(0., dy) * 9.)
                    r, g, b = .004 + sky[0] * k + .01 * l, .003 + sky[1] * k + .10 * l, .012 + sky[2] * k + .15 * l
                    m_ = SKY
            C[y, x, 0], C[y, x, 1], C[y, x, 2] = r, g, b
            M[y, x] = m_


def streets(H, LIT, eye, rings=NO, sky=(.12, .045, .30, .40, .5, .62, .45, .30), col=(.08, .95, .62), look=(1.4, 1., .22, .5, .9, .002), t=0.):
    clear()
    o = town()
    H = arr(H)
    hi = np.zeros((o.no.shape[0] // 16 + 1, o.no.shape[1] // 16 + 1), np.float32)
    _roofs(o.no, H, hi)
    k_town(F.light(), F.material(), o.sd, o.no, hi, o.h, o.coast, o.slope, H, arr(LIT), o.grid, packed(eye), arr(rings).reshape(-1, 8), arr(sky), arr(col), arr(look), float(t))
    sound(F.light())
