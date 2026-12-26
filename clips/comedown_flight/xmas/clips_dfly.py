""""If you come down" without words, one flight without a cut: down the tunnel under the sea, round its hall where steel people dance hand in hand, straight up through the water on the second drop, and out over the wild islands."""
import math

import numpy as np

from . import clips_ctrip as Q, drone as D, looks, shelf as H, tunnel as T, wild as W
from .clips_ctrip import BL, CY, GO, LI, PK, TAU, VI, WIRES, arr, canvas, dying, flat, moment, packed, show, since, taken
from .drone import Eye, F, Spline, basis, lin, smooth, surge, unit
from .ears import ears
from .flights import at, bang
from .score import lerp

PI = math.pi
BARS = 240 / 134
X = Q.X


def grid(kicks, claps, bars):
    return [b + k / 16 for b in bars for k in kicks], [b + k / 16 for b in bars for k in claps]


_G = [grid((0, 2, 4, 6, 7), (), [31]), grid((0, 4, 8, 12), (4, 12), range(32, 39)), grid((0, 4, 8), (4, 11, 13, 14, 15), [39]), grid((0, 4, 8, 12), (4, 12), range(40, 47)), grid((0, 12, 13, 14.5, 15.5), (4,), [47]),
      grid((0, 4, 8, 11, 14), (4, 12), range(48, 55)), grid((0, 4, 8), (4, 12), [55]), grid((0, 4, 8, 11, 14), (4, 12), range(56, 63)), grid((0, 4, 8), (4, 12), [63]), grid((0,), (), [64])]
KICKS, CLAPS = sorted(sum((g[0] for g in _G), [])), sorted(sum((g[1] for g in _G), []))
_K, _C = np.array(KICKS), np.array(CLAPS)
DRUMS = np.array(sorted(set(KICKS + CLAPS)))


def ease(u):
    u = min(1., max(0., u))
    return u * u * u * (u * (6 * u - 15) + 10)


class Track:
    """Through every key with a steady hand: no overshoot between two of them, no stop at any (monotone cubic). (bar, value) ..."""

    def __init__(self, *k):
        self.t = t = np.array([q[0] for q in k], float)
        self.v = v = np.array([q[1] for q in k], float)
        h, d = np.diff(t), np.diff(v) / np.diff(t)
        m = np.zeros(len(t))
        for i in range(1, len(t) - 1):
            if d[i - 1] * d[i] > 0:
                a, c = 2 * h[i] + h[i - 1], h[i] + 2 * h[i - 1]
                m[i] = (a + c) / (a / d[i - 1] + c / d[i])
        m[0], m[-1] = d[0], 0.
        self.m = m

    def __call__(self, b):
        t, v, m = self.t, self.v, self.m
        if b <= t[0]:
            return float(v[0])
        if b >= t[-1]:
            return float(v[-1])
        i = int(np.searchsorted(t, b, side="right")) - 1
        h = t[i + 1] - t[i]
        u = (b - t[i]) / h
        return float((2 * u ** 3 - 3 * u * u + 1) * v[i] + (u ** 3 - 2 * u * u + u) * h * m[i] + (-2 * u ** 3 + 3 * u * u) * v[i + 1] + (u ** 3 - u * u) * h * m[i + 1])


# ================================================================ how fast, and which way
FINE = 480
_B = np.arange(30 * FINE, 41 * FINE + 1) / FINE
_v = np.interp(_B, [30, 31, 31.4, 32.1, 32.4, 36, 38, 39, 39.4, 40.0, 41], [4, 10, 15, 96, 104, 108, 112, 126, 126, 84, 60])          # metres to a bar
_S = np.concatenate([[0.], np.cumsum((_v[1:] + _v[:-1]) / 2) / FINE])
_S += 24 - np.interp(31., _B, _S)


def gone(b):
    """Metres along the tunnel, without the push of the beat."""
    return float(np.interp(b, _B, _S))


def far_along(b):
    """The lens goes at its own steady pace; the gates stand where it will be on the kicks."""
    return gone(b)


END = gone(39.98) + 2.                                         # there the pipe opens into the hall
_n = int(END) + 40
_s = np.arange(_n, dtype=float)
_b = np.interp(_s, _S, _B)                                     # which bar we are at each metre
# to the right is above 0: how sharply it bends (1 / metres), by the bar
_bend = np.interp(_b, [31, 32.1, 32.6, 33.1, 33.7, 34.4, 35.1, 35.6, 36.1, 37.9, 38.3, 38.7, 39.1, 39.4, 39.7, 41],
                  [0, 0, .012, .012, -.013, -.013, .013, .012, .004, -.004, 0, .006, 0, -.006, 0, 0])
_dip = np.interp(_b, [31, 32, 32.4, 33, 34, 35, 36, 37.6, 37.95, 38.1, 38.5, 38.9, 39.2, 39.5, 41], [-.02, -.04, -.12, -.08, .02, -.06, -.06, -.02, .14, .10, -.50, -.48, -.10, 0, 0])
_soft = lambda v, n: np.convolve(np.pad(v, n, "edge"), np.hanning(2 * n + 1) / np.hanning(2 * n + 1).sum(), "valid")
_tw = 2 * TAU * np.array([.5 * ease(lin(b, 35.9, 38.1)) + .5 * lin(b, 35.9, 38.1) ** 2 * (3 - 2 * lin(b, 35.9, 38.1)) for b in _b])          # the pipe is a corkscrew there
WAY = T.lay(np.cumsum(_soft(_bend, 16)), _soft(_dip, 18), _tw, np.ones(_n) * (1 + .22 * np.exp(-((_b - 38.05) / .2) ** 2)))
WAY[:, 12] = np.where(_b > 37.97, 0., WAY[:, 12])


def spot(s, u=0., v=0.):
    """World place, s along the tunnel, u to the right and v over the road; and the pipe's own directions there."""
    i = int(min(max(s, 0), _n - 2))
    f = min(max(s, 0), _n - 1.001) - i
    w = WAY[i] * (1 - f) + WAY[i + 1] * f
    c, fw, r, up = w[0:3].astype(float), unit(w[3:6]), unit(w[6:9]), unit(w[9:12])
    return c + r * u + up * v, fw, r, up


_c, _f, _r, _u = spot(END)
OUT = _f.copy()
OUT[1] = 0
OUT = unit(OUT)                                                # into the hall
HALL = _c + OUT * (T.RING + T.THICK - 1.2)
IN = math.atan2(-OUT[2], -OUT[0])                              # the angle at which we come in, seen from its middle
_w = [IN + TAU / 3, IN - TAU / 3]
DOORS = [c for a in _w for c in (math.cos(a), math.sin(a))]
TEX, CRACKS = T.noise(512, 5), T.noise(512, 9, .5)


class Steady:
    """The way of a lens with a steady hand: laid out finely once, smoothed (soft: bars), and read off. raw: bar -> place, way it looks, what is up, half angle across, height of the horizon."""

    def __init__(self, raw, b0, b1, soft, slow=(), fine=240):
        self.raw, self.b0, self.b1, self.soft, self.slow, self.fine, self.v = raw, b0, b1, soft, slow, fine, None

    def lay(self):
        B = np.arange(int(self.b0 * self.fine), int(self.b1 * self.fine) + 1) / self.fine
        rows = np.array([np.concatenate([p, d, u, [w, c]]) for p, d, u, w, c in (self.raw(b) for b in B)])
        self.v = self.softly(rows, self.soft)
        for a, c, soft in self.slow:                           # where it looks round: that takes its time
            w = np.array([smooth(lin(b, a - .3, a)) * (1 - smooth(lin(b, c, c + .3))) for b in B])[:, None]
            self.v[:, 3:9] = self.v[:, 3:9] * (1 - w) + self.softly(rows[:, 3:9], soft) * w

    def softly(self, rows, soft):
        n = int(4 * soft * self.fine)
        k = np.exp(-.5 * (np.arange(-n, n + 1) / (soft * self.fine)) ** 2)
        k /= k.sum()
        q = np.concatenate([2 * rows[:1] - rows[n:0:-1], rows, 2 * rows[-1:] - rows[-2:-n - 2:-1]])
        return np.stack([np.convolve(q[:, j], k, "valid") for j in range(rows.shape[1])], 1)

    def __call__(self, b):
        if self.v is None:
            self.lay()
        x = min(max((b - self.b0) * self.fine, 0.), len(self.v) - 1.001)
        i = int(x)
        q = self.v[i] + (self.v[i + 1] - self.v[i]) * (x - i)
        d = unit(q[3:6])
        r = unit(np.cross(d, q[6:9]))
        e = Eye(q[:3], R=np.stack([r, np.cross(r, d), d]), fov=float(q[9]), k=.35 if self.b0 < 48 else .25)
        e.cy = float(q[10])
        return e


# ================================================================ the lens in the tunnel
SPIN = lambda b: TAU * (.5 * smooth(lin(b, 33.2, 36.3)) + .5 * ease(lin(b, 33.2, 36.3)))                # once round the pipe, along its wall and over its roof, slowly; in the corkscrew the road itself turns, and we stay on it
OFF = Track((31, .7), (32, .4), (33.3, .8), (34.2, 2.0), (35.2, 2.0), (36.1, .8), (38, .8), (41, .6))
WIDE = Track((31, 34), (31.6, 34), (32.5, 52), (34, 52), (36, 53), (38, 55), (38.6, 57), (39.5, 53), (41, 51))


def seat(b):
    s = far_along(b)
    a, o = SPIN(b), OFF(b)
    u, v = -o * math.sin(a), 2.65 - o * math.cos(a) * .8
    if b < 32.4:                                               # from the side of the road into its middle
        w = ease(lin(b, 31.3, 32.4))
        u, v = lerp(1.1, u, w), lerp(1.5, v, w)
    p, f, r, up = spot(s, u, v)
    return p, f, r, up, a


def _tunnel(b):
    p, f, r, up, a = seat(b)
    ahead = 15.
    q, *_ = spot(far_along(b) + ahead, 0., 2.3)
    d = unit(q - p)
    side = (spot(far_along(b) + 42)[1] - spot(far_along(b) - 12)[1]) @ r
    roll = .38 * math.tanh(side * 1.6) * smooth(lin(b, 31.9, 32.6))
    roll, wide = roll + a, WIDE(b)
    w = ease(lin(b, 39.84, 40.16))
    if w > 0:
        P, D, Ro, Wi = round_(b)
        p, d, roll, wide = lerp(p, P, w), unit(lerp(d, D, w)), lerp(roll % TAU if roll % TAU < PI else roll % TAU - TAU, Ro, w), lerp(wide, Wi, w)
        up = unit(lerp(up, np.array((0., 1., 0.)), w))
    return p, d, basis(d, roll, up)[1], wide, .47


_inside = Steady(_tunnel, 31., 47.93, .10, [(45.9, 46.9, .20)])


def lens(b, E=None):
    return _inside(b)


# ================================================================ the lens in the hall
ROUND = Track((40.0, 0), (40.4, .085), (41, .235), (42.5, .63), (44, 1.02), (44.9, 1.265), (45.4, 1.425), (46.2, 1.665), (46.6, 1.745), (47.0, 1.80), (47.2, 1.83), (47.75, 1.90), (48, 1.93))      # turns round the pillar
AWAY = Track((39.8, 27), (40.05, 22.5), (40.35, 19.6), (41.2, 19.2), (42.2, 17.4), (42.8, 15.9), (43.8, 15.6), (44.3, 19.), (44.8, 21.), (45.15, 17.), (45.4, 12.6), (45.65, 10.75), (46.2, 10.6), (46.6, 12.4), (47.0, 16.2), (47.75, 15.2), (48, 13.6))
TALL = Track((40, 2.3), (40.4, 1.5), (41.2, 1.2), (42.8, 1.1), (43.7, 1.3), (44.3, 5.6), (44.8, 8.4), (45.15, 6.4), (45.4, 3.6), (45.65, 1.7), (46.2, 1.25), (46.6, .95), (47.0, 1.3), (47.7, 1.3), (48, 2.2))
TO_R = Track((40, 9.), (40.5, 13.), (41.1, 8.), (41.7, 3.), (42.6, 3.), (43.1, 6.), (43.8, 6.), (44.4, 6.), (44.9, 5.), (45.3, 8.), (45.6, 10.3), (45.8, 10.), (46.85, 2.), (47.0, 0.), (48, 0.))      # what we look at: how far from the middle,
TO_A = Track((40, .06), (40.5, .13), (41.1, .10), (41.7, .05), (42.6, .05), (43.1, .10), (43.8, .10), (44.4, .06), (44.9, .05), (45.3, .08), (45.6, .115), (45.8, .11), (46.85, .01), (47.0, .0), (48, 0.))      # turns ahead of us,
TO_Y = Track((40, 3.), (41, 3.2), (42, 3.0), (42.8, 2.0), (43.8, 2.1), (44.4, 1.6), (44.9, 1.2), (45.3, 1.3), (45.6, 2.2), (45.8, 2.5), (46.85, 5.2), (47.0, 5.4), (47.3, 3.8), (47.75, 3.8), (48, 7.))
HROLL = Track((39.9, 0), (40.7, .30), (41.6, .16), (42.7, .06), (43.7, .10), (44.7, .40), (45.4, .12), (46.0, -.12), (46.6, 0), (47.3, .06), (48, .2))
HWIDE = Track((40, 54), (40.6, 52), (41.6, 47), (42.6, 44), (43.8, 44), (44.7, 52), (45.6, 58), (46.2, 59), (46.8, 53), (47.4, 46), (48, 60))


def turned(b):
    """How far the ring of people has turned."""
    return -.10 * surge(max(41., min(b, 47.05)), .3)


_o46 = (IN / TAU + ROUND(46.6) + turned(46.6)) * T.NFOLK
SHIFT = (round(_o46) - _o46) / T.NFOLK                         # so that there is a gap between two of them where we go out under their arms


def round_(b):
    a = IN + TAU * ROUND(b)
    p = HALL + np.array((AWAY(b) * math.cos(a), TALL(b), AWAY(b) * math.sin(a)))
    c = a + TAU * TO_A(b)
    to = HALL + np.array((TO_R(b) * math.cos(c), TO_Y(b), TO_R(b) * math.sin(c)))
    return p, unit(to - p), HROLL(b), HWIDE(b)


# ================================================================ light
GREEN, ICE, WHITE, ROCK = (.05, 1., .52), (.55, 1., .95), (1., .92, .78), (.02, .30, .22)
PALS = arr([GREEN, ICE, (.10, .75, 1.), WHITE, ROCK, (.02, .20, 1.), (.02, 1., .42), (1., .06, .50), (.45, 1., .95)])


def gate(b, E):
    """The lines on the rock of Drangarnir climb with the beat."""
    return W.gate_lines(surge(b, .9) * 2, 9., (.05, 1., .56), 1.1 + 1.6 * dying(b, _K, 6.) + .6 * E("bass", b)).astype(np.float32)


def level(E, b, n=64):
    """How loud it is, laid along the tunnel: what one hears now is beside the lens and runs ahead."""
    s = far_along(b)
    out = np.zeros(n, np.float32)
    return out, s


def rings(b, E):
    """Gates of light: on every kick we go through one. Beside them a wave that runs ahead."""
    out = []
    for j, h in enumerate(KICKS):
        if not 32 <= h < 40.2 or not b - .35 < h < b + 1.4:
            continue
        s = far_along(h) + 1.5
        c = (PK, CY, VI, CY)[j % 4] if h < 36 else (PK, CY)[j % 2]
        near, d = math.exp(-abs(h - b) * 3.), s - far_along(b)
        g = .16 + .84 * smooth(lin(d, 3., 16.)) if d > 0 else .16   # bright in the distance; where it goes past us on all sides it is only a thread
        out.append([s, .24, *c, .75, (.30 + .12 * near) * g, (2.6 + .7 * near) * g])
    t, j = since(b, _K)
    if b >= 32 and t < .25:
        s = far_along(_K[j]) + 26 + 420 * t
        out.append([s, .7, *(CY if j % 2 else PK), 2.4, .30 * math.exp(-t * 6), .85 * math.exp(-t * 6)])
    if b < 32.05:                                              # five knocks: every one lights the next ring, deeper and deeper; then something comes from far below
        for k, h in enumerate((31, 31 + 2 / 16, 31.25, 31 + 6 / 16, 31 + 7 / 16)):
            if b >= h - 1e-6:
                g = .35 + 2.2 * math.exp(-(b - h) * 11.)
                out.append([(34, 44, 58, 78, 104)[k], .25, *GREEN, 3.5, g * .8, g * 1.4])
        if b >= 31.5:
            w = lin(b, 31.5, 32.)
            out.append([lerp(170., far_along(32.) + 6, w ** 2.2), .5, *CY, 3.5, .5 * w + .3, 1.6 + 2. * w])
    return arr(out) if out else np.zeros((0, 8), np.float32)


CARS = [(32.25, -1), (32.5, 1), (32.75, -1), (33.0, 1), (33.375, 1), (33.75, -1), (34.25, 1), (34.625, -1), (35.0, 1), (35.375, -1), (35.75, 1), (38.375, 1), (38.75, -1), (39.0, 1), (39.3, 1), (39.6, -1)]
_N, _L = .93, 2.15                                             # half as wide, half as long
LOWER = np.array([(x, y, z) for y in (.28, .86) for x, z in ((-_N, -_L), (_N, -_L), (_N, _L), (-_N, _L))])
UPPER = np.array([(-_N * .96, .86, -_L * .92), (_N * .96, .86, -_L * .92), (_N * .96, .86, _L * .42), (-_N * .96, .86, _L * .42), (-_N * .74, 1.45, -_L * .62), (_N * .74, 1.45, -_L * .62), (_N * .74, 1.45, _L * .10), (-_N * .74, 1.45, _L * .10)])
SIDES = [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7)]


def cars(b, e):
    """In the tunnel we overtake some and others come towards us; on every clap we are past one more."""
    strokes, solid, lamps = [], [], []
    a, m, z = F.light(), F.material(), F.depth()
    for h, way in sorted(CARS, key=lambda c: -abs(c[0] - b)):   # 1: it goes where we go; -1: it comes towards us
        if not h - (1.3 if way > 0 else .7) < b < h + .15:
            continue
        s = far_along(h) + 1.5 + (b - h) * (-52. if way < 0 else 74.)
        if s > END - 12 or s < 3:
            continue
        c, fw, r, up = spot(s)
        o, w = 2.25 * way, way
        q = lambda P: c + r * (o + P[:, 0:1] * w) + up * P[:, 1:2] + fw * (P[:, 2:3] * w)
        far = float(np.linalg.norm(c - e.p))
        if far > 150:
            continue
        fog = math.exp(-far * .010)
        col = np.asarray(PK if way > 0 else CY, float)
        for box in (LOWER, UPPER):
            x, y, d, f = flat(q(box), e)
            if (d < .25).any():
                continue
            faces, seen = [], set()
            for k in SIDES:
                area = sum(x[k[i]] * y[k[(i + 1) % 4]] - x[k[(i + 1) % 4]] * y[k[i]] for i in range(4))
                if area * w < 0:
                    faces.append([v for i in k for v in (x[i], y[i], d[i])])
                    seen |= {tuple(sorted((k[i], k[(i + 1) % 4]))) for i in range(4)}
            if faces:
                T.k_solid(a, m, z, arr(faces))
            for i, j in seen:
                strokes.append([x[i], y[i], d[i] - .6, x[j], y[j], d[j] - .6, min(4.5, max(1.4, .05 * f[i])), *(col * 1.25 * fog)])
            if strokes:
                T.k_strokes(a, m, z, arr(strokes), 12)
                strokes = []
        back = -_L - .03                                       # what we see of it first: its rear lights, or its headlights
        bar = np.array([(-.80, .70, back), (.80, .70, back), (-.72, .64, _L + .03), (.72, .64, _L + .03)])
        x, y, d, f = flat(q(bar), e)
        if way > 0:
            if (d[:2] > .3).all():
                T.k_strokes(a, m, z, arr([[x[0], y[0], d[0] - .8, x[1], y[1], d[1] - .8, min(9., max(2.2, .13 * f[0])), *(np.array((2.2, .06, .16)) * fog)]]), LAMP_)
                lamps += [[x[i], y[i], d[i] - .8, min(16., max(2.0, .15 * f[i])), *(np.array((2.4, .05, .22)) * fog)] for i in (0, 1)]
        else:
            lamps += [[x[i], y[i], d[i] - .8, min(30., max(2.6, .24 * f[i])), *(np.array((2.6, 2.7, 2.5)) * fog)] for i in (2, 3) if d[i] > .3]
    if lamps:
        T.k_glows(a, m, z, arr(lamps))


LAMP_ = 7


# ================================================================ out over the islands
G, GW = W.GATE, W.WAY
#      bar    where the lens is                    what it looks at                    how wide  roll   height of the horizon
AIR = [(48.00, (-33822, 2, -7084), (-33950, 150, -7009), 58, .34, .50),
       (48.08, (-33833, 17, -7077), (-33975, 104, -6994), 58, .20, .48),
       (48.25, (-33852, 27, -7066), (-33990, 62, -6985), 52, -.08, .44),
       (48.62, (-33908, 19, -7033), (-34005, 44, -6976), 48, -.18, .42),
       (48.98, (-33986, 26, -6987), (-34215, 70, -6790), 56, .10, .43),
       (49.25, (-34085, 34, -6890), (-34325, 110, -6605), 50, .34, .42),
       (49.55, (-34190, 44, -6690), (-34395, 116, -6592), 48, .50, .42),
       (49.80, (-34268, 56, -6562), (-34500, 112, -6592), 48, .34, .42),
       (50.00, (-34345, 64, -6530), (-34610, 108, -6598), 48, .10, .42),
       (50.25, (-34445, 68, -6522), (-34715, 104, -6602), 47, -.08, .42),
       (50.50, (-34550, 72, -6520), (-34800, 100, -6606), 47, .10, .42),
       (50.75, (-34660, 82, -6521), (-34880, 100, -6615), 48, -.05, .42),
       (51.00, (-34762, 108, -6528), (-34915, 104, -6650), 52, .20, .44),
       (51.20, (-34832, 160, -6562), (-34930, 96, -6760), 56, .10, .46),
       (51.45, (-34900, 142, -6700), (-35060, 34, -7080), 56, .0, .46),
       (51.75, (-34978, 62, -6930), (-35180, 30, -7800), 52, .0, .42),
       (52.00, (-35040, 15, -7190), (-35250, 45, -8500), 50, .16, .40),
       (52.50, (-35165, 12, -8060), (-35330, 70, -9700), 48, -.20, .40),
       (53.00, (-35285, 12, -8960), (-35385, 84, -10150), 44, .20, .40),
       (53.50, (-35368, 12, -9650), (-35400, 84, -10150), 38, -.10, .42),
       (54.00, (-35404, 13, -9950), (-35402, 74, -10148), 36, -.06, .44),
       (54.50, (-35432, 17, -10042), (-35402, 66, -10148), 40, -.10, .46),
       (55.00, (-35368, 58, -10056), (-35402, 74, -10148), 42, .12, .48),
       (55.45, (-35392, 134, -10092), (-35402, 96, -10143), 46, .10, .48),
       (55.75, (-35400, 163, -10106), (-35402, 40, -10134), 50, .40, .48),
       (55.98, (-35403, 172, -10108), (-35403, 6, -10128), 54, .80, .48),
       (56.22, (-35408, 70, -10066), (-35416, 34, -10160), 62, .15, .46),
       (56.50, (-35442, 24, -10062), (-35545, 58, -10215), 54, -.35, .43),
       (57.00, (-35556, 34, -10226), (-35578, 52, -10470), 52, -.10, .43),
       (57.30, (-35590, 56, -10330), (-35655, 64, -10560), 52, -.10, .43),
       (57.60, (-35648, 70, -10440), (-35770, 78, -10620), 53, -.30, .43),
       (57.85, (-35716, 72, -10530), (-35870, 100, -10720), 53, -.10, .43),
       (58.25, (-35812, 74, -10606), (-35990, 150, -10850), 50, .10, .43),
       (58.75, (-35990, 130, -10760), (-36120, 300, -11050), 50, .15, .44),
       (59.25, (-36180, 300, -10980), (-36080, 480, -11330), 52, .35, .46),
       (59.70, (-36190, 610, -11200), (-35800, 520, -11500), 54, .20, .46),
       (60.00, (-35960, 900, -11300), (-33800, 300, -10200), 52, .0, .42),
       (60.50, (-34200, 3000, -9700), (-26000, 0, -5000), 48, -.10, .40),
       (61.00, (-29500, 9500, -5600), (-19000, 0, -4500), 44, -.30, .44),
       (62.00, (-17500, 34000, 4500), (-13500, 0, 1500), 36, -.34, .50),
       (63.00, (-12800, 58000, 12500), (-12800, 0, 11500), 29, -.16, .50),
       (64.60, (-12800, 72000, 13500), (-12800, 0, 12500), 27.5, .16, .50)]
_a = [Track(*[(k[0], k[1][c]) for k in AIR]) for c in range(3)]
_t = [Track(*[(k[0], k[2][c]) for k in AIR]) for c in range(3)]
_o = [Track(*[(k[0], k[c]) for k in AIR]) for c in (3, 4, 5)]
_high = Track(*[(k[0], math.log(k[1][1])) for k in AIR if k[0] >= 60.])
SCREW = lambda b: TAU * smooth(lin(b, 50.40, 52.0))          # one slow screw over the ridge


AHEAD = tuple(float(v) for v in unit(np.array((-35400. + 35040., -10150. + 7190.))))      # the way we skip over the water
SKIPS = [h for h in KICKS if 51.8 < h < 54.1]                  # on these the wake under the lens leaps up


def _islands(b):
    p, to = np.array([f(b) for f in _a]), np.array([f(b) for f in _t])
    if b >= 60:
        p[1] = math.exp(_high(b))
    if b < 60:
        p[1] = max(p[1], D.ground(p[0], p[2]) + 5.)
    d = unit(to - p)
    w = smooth(lin(-d[1], .55, .95))
    up = unit(lerp(np.array((0., 1., 0.)), np.array((0., 0., -1.)), w))
    return p, d, basis(d, .5 * _o[1](b) + SCREW(b), up)[1], _o[0](b), _o[2](b)


_outside = Steady(_islands, 48., 64.6, .15, [(48.5, 50.2, .20), (52.5, 55.4, .22), (59.1, 60.6, .32)])


def island_lens(b, blur=False):
    return _outside(b)


_q = np.arange(47 * 240, 66 * 240) / 240                       # how fast the water falls: it hangs in the air on the long deep note, even climbs, and then all of it comes down
_w = np.interp(_q, [47, 55.45, 55.6, 55.95, 56.0, 56.1, 66], [1, 1, -.10, -.35, 3.2, 1.7, 1.7])
_W = np.cumsum(_w) / 240 * BARS


def water(b):
    return float(np.interp(b, _q, _W))


_r = np.random.default_rng(4)
DROPS = np.concatenate([_r.normal(size=(1100, 3)), _r.random((1100, 4))], 1)


def spray(b):
    """What the lens tears out of the sea with it on the drop: a crown of water all round it."""
    t = (b - 48) * BARS
    if not 0 <= t < 1.1:
        return np.zeros((0, 14), np.float32)
    e = island_lens(48.02)
    v0 = np.array([(f(48.3) - f(48.05)) / (.25 * BARS) for f in _a])
    r, u, f = e.R
    f = unit(np.array((f[0], 0., f[2])))
    ang, far, ahead = DROPS[:, 3] * TAU, 3. + 17. * DROPS[:, 4] ** .7, 7. + 46. * DROPS[:, 5]
    out = r[None] * np.cos(ang)[:, None] + np.array((0., 1., 0.))[None] * np.sin(ang)[:, None]
    base = np.array([_a[0](48.05), 7., _a[2](48.05)]) + f * ahead[:, None] + out * far[:, None]
    v = v0 * (.55 + .5 * DROPS[:, 6:7]) + out * (9 + 26 * DROPS[:, 6:7]) + np.array((0., 13., 0.)) + DROPS[:, :3] * 2.5
    at_ = lambda s: base + v * s + np.array((0, -9.8 * 1.5, 0)) * s * s
    a, c = at_(t), at_(t - .045)
    g = math.exp(-t * 2.6) * (.4 + 1.3 * DROPS[:, 6:7])
    pale = (DROPS[:, 3:4] * 7) % 1 > .55
    col = np.where(pale, np.array((.85, 1., 1.)), np.asarray(CY, float))
    ok = (a[:, 1] > .2) & (c[:, 1] > .2)
    return np.concatenate([a, c, col * g * 2.2, col * g * .5, .16 + .5 * DROPS[:, 4:5] ** 3, np.full((len(a), 1), 2.4)], 1)[ok].astype(np.float32)


def skip(b):
    """The wake: on every kick the water beside our way opens a little higher, left and right, and falls back behind us."""
    out = []
    for n, h in enumerate(SKIPS):
        t = (b - h) * BARS
        if not 0 <= t < .62:
            continue
        e = island_lens(b)
        f = unit(np.array((e.R[2][0], 0., e.R[2][2])))
        r = np.array((-f[2], 0., f[0]))
        q = np.roll(DROPS, 137 * n, 0)[:640]
        sg = np.where(q[:, 3] > .5, 1., -1.)
        along = 14. * q[:, 4] ** 1.4                           # low where it opens, higher towards us
        high = (4.5 + 7. * q[:, 5]) * (.55 + .45 * np.sin(along * 1.1 + q[:, 6] + n))

        def at_(u):
            u = u + .02
            x, y, w = sg * (6.5 + 1.5 * q[:, 6] + along * .25 + (5 + 8 * q[:, 5]) * u), high * u * 1.6 - 17. * u * u, 25. - along - 30. * u
            return np.array((e.p[0], 0., e.p[2])) + r * x[:, None] + f * w[:, None] + np.stack([0 * y, y, 0 * y], 1)
        a, c = at_(t + .012), at_(max(-.012, t - .030))
        g = math.exp(-t * 3.2) * (1 - math.exp(-t * 26.)) * (.35 + 1.0 * q[:, 5:6])
        col = np.where(q[:, 6:7] > .5, np.array((.70, 1., 1.)), np.asarray(CY, float))
        ok = a[:, 1] > .05
        out.append(np.concatenate([a, np.maximum(c, (-1e9, .05, -1e9)), col * g * 1.5, col * g * .4, .04 + .10 * q[:, 4:5] ** 2, np.full((len(a), 1), 2.0)], 1)[ok])
    return np.concatenate(out).astype(np.float32) if out else np.zeros((0, 14), np.float32)


def curtains(b, e, level):
    """Northern lights seen from above: a crown round the whole country. Its rays dance to the music, low notes in the south, high ones in the north, and flare on every kick."""
    show_ = smooth(lin(b, 60.9, 62.2)) * (1 - smooth(lin(b, 64.05, 64.42)))
    if show_ <= 0:
        return
    t, rows, k = b * BARS, [], dying(b, _K, 5.)
    n = 1500
    th = np.linspace(0, TAU, n + 1)
    for j, (rx, rz, low, gain) in enumerate(((33000., 50000., 5000., 1.), (39500., 58000., 9000., .55))):
        wob = lambda q, u: np.sin(q * th + u)
        r = 1 + .085 * wob(3, t * .42 + j) + .05 * wob(5, -t * .6 + 2 * j) + .022 * wob(11, t * .9) + .012 * wob(23, -t * 1.6)
        x, z = -12800 + rx * r * np.cos(th), 11500 + rz * r * np.sin(th)
        south = .5 + .5 * np.sin(th)                           # 1 in the south
        v = np.interp(1 - south, np.linspace(0, 1, len(level)), level)
        stripe = .62 + .38 * np.sin(th * 73 + t * 2.3 + 2 * np.sin(th * 9 - t)) * np.sin(th * 31 - t * 1.7)
        fine = .72 + .28 * np.sin(th * 211 + t * 3.)
        v = (.30 + .85 * v + .40 * k) * stripe * fine
        tall = (9000 + 20000 * np.clip(v, 0, 1.3)) * (.75 + .25 * k)
        P = [np.stack([x * (1 + .0 * q), low + tall * q, z], 1) for q in (0, .06, .22, .50, 1.)]
        Q = [flat(p, e) for p in P]
        for i, (c, g) in enumerate((((.55, 1., .80), .80), ((.05, 1., .52), .72), ((.03, .70, .52), .34), ((.22, .12, .85), .15))):
            (x0, y0, d0, f0), (x1, y1, d1, f1) = Q[i], Q[i + 1]
            w = np.maximum(np.hypot(np.gradient(x0), np.gradient(y0)), np.hypot(np.gradient(x1), np.gradient(y1))) + 1.
            ok = (d0 > 0) & (d1 > 0) & (np.abs(x0 - 270) < 900) & (np.abs(y0 - 480) < 1300)
            q = (v * g * gain * show_)[:, None] * np.asarray(c, float)
            rows.append(np.concatenate([np.stack([x0, y0, d0, np.clip(x1, -900, 1440), np.clip(y1, -900, 1860), d1, np.minimum(w, 30.)], 1), q], 1)[ok])
    q = np.concatenate(rows)
    if len(q):
        T.k_strokes(F.light(), F.material(), F.depth(), arr(q), 12)


SEA_ = (.006, .034, .075)


def island_look(b, e, E):
    k, c, bass = dying(b, _K, 6.), dying(b, _C, 8.), E("bass", b)
    t, j = since(b, _K)
    if b < 60.:
        apart = 12. if b < 51.75 or 54. <= b < 58.25 else 50. if b < 53.25 else 25.
    else:
        apart = 1500. / 2 ** max(0, min(6, math.floor(math.log2(52000. / max(e.p[1], 1.)) * .92 + .001)))
    still = smooth(lin(b, 55.45, 55.6)) * (b < 56)
    pours = smooth(lin(b, 55.98, 56.06)) * (1 - smooth(lin(b, 58.3, 58.9)))
    o = dict(CONT=(1.0 + .9 * bass + 1.3 * k) * (1 - .55 * still) * (1 - .62 * pours), CONTD=apart, CONTPH=-surge(b, .9) * 2 if b < 60 else 0., CO=(.05, 1., .56), AUR=(.50 + .75 * E("lead", b) + .75 * c + 1.2 * dying(b, [48.], 4.)) * (1 - .6 * still) * (1 if b < 60 else .25), AUY=.24, MOON=0., STARS=.5,
             SEA=SEA_, GLINT=.30, Z=(.006, .004, .034), H=(.012, .018, .085), A=(.05, .10, .16), MC=(.10, .26, .42), G=(.02, .04, .05), LAMP=4., FOG=.006)
    if t < .5 and j >= 0:                                      # every kick runs over land and sea as a ring of light
        if b < 60:
            p, v = island_lens(_K[j]).p, 900. if b > 56 else 2100. if 51.8 < b < 53.8 else 700.
            o |= dict(SX=p[0], SZ=p[2], SHR=36 + v * t, SHW=2.2 + 26 * t, SHA=1.15 * math.exp(-t * 4.5), SH=tuple(np.asarray(CY if j % 2 else PK) * 1.))
        else:
            wide = e.p[1] * math.tan(math.radians(e.fov))
            o |= dict(SX=0., SZ=0., SHR=wide * (.03 + 3.0 * t), SHW=wide * .05, SHA=1.6 * math.exp(-t * 3.), SH=tuple(np.asarray(CY if j % 2 else PK) * 1.))
    if b >= 60:
        z = smooth(lin(b, 64.02, 64.42))
        o |= dict(CONT=(1.1 + 1.0 * bass + 1.6 * k) * (1 - .8 * z), Z=(.004, .004, .016), H=(.004, .006, .020), SEA=(.012, .046, .13), LAMP=5.5 + 4. * k, CALM=1.25, FOG=.004, GLINT=.3, FLOOD=.5, A=(.05, .07, .16), MC=(.16, .20, .40), G=(.03, .03, .05))
    return o


def comedown_flight(s):
    E = ears(s)

    def dance(b):
        """What the ring of steel people does: sway, how high the hands are, how high they jump, how far the feet are apart, how far the ring has turned, how bright their edges are."""
        f = (b * 4) % 1.
        go = smooth(lin(b, 40.9, 41.1)) * (1 - smooth(lin(b, 46.98, 47.1)))
        up = 1 - math.exp(-f * 7.) if f < .5 else math.exp(-(f - .5) * 6.)
        side = math.sin(b * TAU * 2)
        return arr([.22 * side * go, .98 + go * .85 * up, go * .30 * 4 * f * (1 - f), .10 + .16 * go * up, turned(b) + SHIFT, .9 + .9 * dying(b, _K, 7.) * go, 1. if b > 38.9 else 0., .45])

    def shine(b, o, k, c):
        """How the pillar is lit."""
        bass = E("bass", b)
        if b < 47:
            o[6] = (.62 + .75 * bass + .55 * k) * 1.1
            o[7] = .30 + 1.1 * bass + 1.0 * k + (.9 * c if b >= 44 else .35 * c) + 1.4 * math.exp(-max(0., b - 40) * 3.)
            o[9], o[10] = -b * 1.0, .85 * smooth(lin(b, 42, 42.3))
            o[12], o[13] = -b * 4., 1.
        else:
            t = b - 47
            n = sum(1 - math.exp(-max(0., b - h) / .012) for h in at(47, 12, 13, 14.5, 15.5)) / 4
            o[6] = 1.3 * math.exp(-t * 16.) + .13 + .50 * dying(b, [47.25], 9.) + .22 * E("lead", b) + .5 * n
            o[7] = .30 + .4 * math.exp(-t * 16.) + .5 * dying(b, [47.25], 9.) + 1.2 * n
            o[9], o[10] = 0., 0.
            o[11], o[12], o[13] = n, -47 * 4., math.exp(-t * 16.)      # the kerb goes right out: warm white turned low is brown

    def outside(b, i):
        e = island_lens(b)
        lead, bass, k = E("lead", b), E("bass", b), dying(b, _K, 6.)
        far = dict(far=300000.) if b >= 59.9 else {}
        a, m, z = taken(moment(s, b, i, e, "isles", place="isles_" if b < 61. else "town", look=island_look(b, e, E), lines=np.concatenate([gate(b, E), spray(b)]) if b < 51 else skip(b) if b < 55 else (), detail=2. if b < 60 else 1.5,
                               prev=island_lens(b - .010), **far))
        if b < 60.4:
            H.k_far(a, z, 500., 3200., .30)
        if 52. <= b < 60.2:
            h, wall = H.heights()
            top, t = H.lip(), water(b)
            c = packed(e)
            flood = smooth(lin(b, 55.98, 56.06)) * (1 - smooth(lin(b, 59.4, 60.1)))
            if flood > 0:
                H.k_pour(a, m, z, c, wall, H.X0, H.Z0, H.CELL, t, flood * (.9 + 1.1 * bass + .9 * k), arr((1.0, 1.9, 1.9)), arr((.02, .75, 1.)), 3.4, 64., 66., 1100.)
            if b < 57.4:
                grow = smooth(lin(b, 52.2, 53.6))
                H.k_falls(a, m, z, c, T.TEX if hasattr(T, "TEX") else TEX, H.LIPX, H.LIPZ + 33., top + 1., 0., 6.5 + 7 * flood, 11. + 12 * flood, t, grow * (.75 + 1.1 * lead + .6 * k * (b >= 56)), arr((.10, .80, 1.)), arr((1., 1., .95)), grow * (.35 + .6 * lead), 0.)
        c = packed(e)
        if b < 60.2:
            still = smooth(lin(b, 55.4, 55.6)) * (b < 56)
            H.k_mirror(a, m, z, a.copy(), c, b * BARS, .62, .085 * (1 - .75 * still))
            run = smooth(lin(b, 51.55, 51.9)) * (1 - smooth(lin(b, 53.75, 54.1)))
            H.k_sea(a, m, z, c, b * BARS, (.85 + .7 * bass + .7 * k) * (1 + .7 * smooth(lin(b, 48.2, 48.5)) * (1 - smooth(lin(b, 49.4, 49.9)))) * (1 - .7 * still), arr((.03, .55, 1.)), 620., run, *AHEAD, arr((.04, 1., .60)))
        if b < 48.45:
            t = (b - 48) * BARS
            H.k_break(a, m, 270., 430., .13 + 1.55 * (1 - math.exp(-t * 5.2)), t, 1., arr((.02, .34, .95)), arr((.75, 1.25, 1.3)), 1.5 * math.exp(-t * 4.5), 3.)
        if b > 60.6:
            curtains(b, e, np.clip(s.spec[i], 0, 1.2) if np.ndim(s.spec[i]) == 1 else np.full(8, .5))

    def draw(b, i):
        if b >= 48.:
            return outside(b, i)
        a, m = canvas()
        if b >= 47.915:                                        # through the broken rock and straight up
            u = lin(b, 47.915, 48.)
            T.k_rush(a, m, F.depth(), 270., 430., u * .9, .55 + .5 * u, arr((.02, .34, .95)), arr((.35, .95, 1.)), 30. - 24. * u, 3.)
            return
        z = F.depth()
        e = lens(b, E)
        here = far_along(b)
        k, c = dying(b, _K, 7.), dying(b, _C, 7.)
        lev = np.array([.25 + .9 * E("bass", b - max(0, ((j * 8. - here) % 512)) / 900.) for j in range(64)], np.float32)
        wake = 1. if b >= 32 else .16 + .5 * smooth(lin(b, 31.5, 32)) + .5 * dying(b, _K, 8.)
        o = np.zeros(16, np.float32)
        o[:16] = [1.0 * wake * (.85 + .35 * k), .55 * wake * (.6 + .8 * E("bass", b)), 1.9 * smooth(lin(b, 32., 32.1)) * (.75 + .5 * c), b * BARS, .013, .5 if b >= 32 else .02,
                  0., 1., 1., 0., 0., 0., 0., 1., 210., .8 * wake]
        shine(b, o, k, c)
        if b >= 47:
            o[0] *= math.exp(-(b - 47) * 16.) + .24
        hall = arr([*HALL, 1. if b > 38.6 else 0., END, 0., *DOORS])
        folk = dance(b)
        bulge = arr([[here + 3 + 260 * (b - h), 5., 1.0 * math.exp(-(b - h) * 5)] for h in KICKS if h >= 36 and 0 <= b - h < .5]).reshape(-1, 3)
        T.k_tunnel(a, m, z, WAY, hall, here, packed(e), o, rings(b, E), bulge, lev, TEX, CRACKS, PALS, folk)
        cars(b, e)
    show(s, s.b0 - .01, s.b1, draw, expo=2.0)


looks.WORLDS[("comedown", "flight")] = Q.machine
