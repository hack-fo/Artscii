"""One flight without a cut. A spark leaves the lamp of the lighthouse, and we are behind it: through Tórshavn, which the machine draws in green, and round the spark everything becomes real. The song says
how far its light reaches: a few metres in the quiet, a jump on every blow, and at the drop it runs through the whole town."""
import math
from pathlib import Path

import numpy as np
from numba import njit

from . import wire as Q
from .wire import CY, GO, PK, TAU, X, arr, beats, closer, dying, moment, packed, raining, show, since, taken
from .wire_fx import _ray
from .drone import Eye, Spline, basis, lin, smooth, surge, unit
from .ears import ears
from .kernels import JIT_OPTS
from .score import lerp

LAMPM = Q.X.LAMPM
_W = np.load(Path(__file__).with_name("flight_computer.npz"))
_T, _P = _W["t"].astype(float), _W["spark"].astype(float)
CHURCH, SKANSIN = np.array((-77.5, 30., -115.5)), np.array((387., 22., 76.))
RIFF, KICKS2 = (2, 6, 7, 10, 14), (0, 2, 4, 5, 7, 8, 10, 11, 12)
CHORDS = [b + v / 16 for b in range(56, 60) for v in (0, 3, 6, 9, 12, 14)]
TOMS = [60 + v / 16 for v in (0, 3, 6, 8, 10, 11, 12, 14)]
CALLS = [61, 61.25, 61.5, 61.75, 62, 62.25, 62.5, 62.75, 63, 63.16, 63.28, 63.41]
NOTES = [b + v / 16 for b in (72, 74, 76) for v in RIFF]
SECOND = [b + v / 16 for b in range(80, 87) for v in KICKS2]
STABS, LAST = beats(71, 72), beats(87, 88) + [88., 89.]
HITS = np.array(CHORDS + TOMS + CALLS + beats(64, 67.4) + beats(68, 78) + SECOND + LAST)
HITS.sort()
FAR = 5000.


def spark(b):
    """Where the light is at bar b."""
    return np.array([np.interp(b, _T, _P[:, c]) for c in range(3)])


def pace(b):
    return surge(b, .30) if b > 56 else b


def _smooth(x, a, b):
    return smooth(lin(x, a, b))


def ease(u):
    u = min(1., max(0., u))
    return u * u * u * (u * (6 * u - 15) + 10)


def jump(b, hits, high, low, fall):
    """On every blow up to `high`, and back towards `low`."""
    t, j = since(b, hits)
    return low + (high - low) * math.exp(-t * fall) * (1 - math.exp(-t * 90)) if j >= 0 else low


def reach(b, E):
    """How far the light reaches: metres."""
    if b < 56:                                                 # every tick a little more
        T = [55 + v / 16 for v in (0, 2, 4, 6, 8)]
        n = sum(1 - math.exp(-max(0., b - t) / .02) for t in T)
        return 1.5 + 3.4 * n + 4. * dying(b, T, 14.) + 9. * E("voice", b) * (b > 55.6)
    if b < 60:
        return jump(b, CHORDS, 74., 24., 7.) + 26. * E("voice", b)
    if b < 61:
        return jump(b, TOMS, 84., 30., 9.)
    if b < 63.5:
        return jump(b, CALLS, 78., 26., 8.)
    if b < 64:
        return lerp(26., 5., smooth(lin(b, 63.5, 63.62))) + 10. * E("voice", b)
    if b < 64.4:
        return 5. + 2600. * lin(b, 64, 64.4) ** 1.6
    if b < 67.4:
        return FAR
    if b < 68:
        return lerp(420., 34., smooth(lin(b, 67.4, 67.62)))
    if b < 71:
        u = lin(b, 68, 68.3)
        return 34. + 1500. * u ** 1.6 if u < 1 else FAR
    if b < 72:
        return jump(b, STABS, 420., 16., 9.)
    if b < 78:
        return jump(b, NOTES if int(b) % 2 == 0 else beats(int(b), int(b) + 1, .5), 520., 70., 3.2) + 200. * E("bass", b)
    if b < 80:
        return lerp(120., 9., smooth(lin(b, 78, 78.4))) + 20. * E("lead", b)
    if b < 80.3:
        return 9. + 2600. * lin(b, 80, 80.3) ** 1.6
    if b < 87:
        return FAR
    if b < 88:                                                 # it draws the light back in: with every blow less is left
        k = min(3, int((b - 87) * 4 + 1e-6))
        r = (1300., 900., 600., 390., 210.)
        return lerp(r[k], r[k + 1], 1 - math.exp(-((b - 87) * 4 - k) * 5.))
    if b < 89:
        u = lin(b, 88, 88.25)
        return 210. + 1100. * u ** 1.3 - 1060. * smooth(lin(b, 88.35, 89.))
    return 250. * math.exp(-(b - 89) * 9.) + 2.


@njit(**JIT_OPTS)
def k_reach(a, m, z, a2, m2, cam, P, R, rim, col, w0, sky):
    """a: the machine's town, a2: the real one. Within R metres of P one sees the real one, and at the edge there is a seam of light."""
    H, W = m.shape
    foc = cam[12]
    ox, oy, oz = cam[0] - P[0], cam[1] - P[1], cam[2] - P[2]
    for y in range(H):
        for x in range(W):
            d = z[y, x]
            if d > 20000.:
                for c in range(3):
                    a[y, x, c] = a[y, x, c] * (1 - sky) + a2[y, x, c] * sky
                continue
            dx, dy, dz = _ray(x, y, cam)
            qx, qy, qz = ox + dx * d, oy + dy * d, oz + dz * d
            r = math.sqrt(qx * qx + qy * qy + qz * qz)
            w = max(w0, 2.2 * d / foc)
            if r < R:
                a[y, x, 0], a[y, x, 1], a[y, x, 2] = a2[y, x, 0], a2[y, x, 1], a2[y, x, 2]
                m[y, x] = m2[y, x]
            e = (r - R) / w
            if d < 3000. and abs(e) < 4.:
                g = rim * math.exp(-e * e) + rim * .22 * math.exp(-abs(e))
                a[y, x, 0] += col[0] * g
                a[y, x, 1] += col[1] * g
                a[y, x, 2] += col[2] * g


# ---------------------------------------------------------------- the lens
_K = [(72., -176, 15, 16), (72.6, -146, 13, 62), (73.15, -88, 14, 104), (73.6, -36, 15, 126), (74.1, 14, 16, 148), (74.6, 62, 17, 168), (75.05, 118, 18, 180), (75.5, 172, 19, 146), (76., 188, 21, 92), (76.4, 168, 24, 50), (76.8, 134, 30, 36), (77.4, 86, 56, 56)]
SIDE = [Spline([k[0] for k in _K], [float(k[c]) for k in _K]) for c in (1, 2, 3)]
LOOKS = [(55., 56.02, .01, .25, None), (60.85, 63.45, .3, .2, CHURCH + (0, 6, 0)), (72.1, 77.1, .5, .45, "town"), (87.0, 90., .3, .1, np.array((4., 0., -20.)))]
BACK = Spline([54, 56.1, 56.6, 60.5, 61.1, 63.5, 64.05, 64.35, 64.7, 65.6, 66.3, 67.5, 68.2, 72, 78, 80., 80.3, 84., 86.6, 87.2, 90], [.10, .10, .17, .17, .15, .15, .07, .10, .15, .15, .15, .13, .12, .15, .15, .10, .10, .12, .15, .12, .12])
WIDE = Spline([54, 55, 56, 56.6, 60, 61, 63.4, 63.9, 64.3, 64.8, 65.6, 66.3, 67.4, 68.1, 69., 71., 72.4, 74., 75., 76.6, 77.4, 78.2, 80., 80.5, 82., 83.4, 84., 85.2, 85.8, 86.5, 87.3, 88., 90.], [11, 11, 16, 31, 31, 21, 19, 21, 36, 40, 38, 31, 31, 42, 32, 32, 24, 22, 23, 29, 42, 46, 46, 52, 50, 42, 32, 32, 40, 38, 38, 40, 34])
HIGH = Spline([54, 56.1, 56.8, 60.4, 61.1, 63.5, 64.1, 65., 66.3, 67.3, 67.7, 68.4, 71.8, 72.9, 76.6, 77.4, 78.4, 83.2, 84.2, 86.5, 87.1, 90], [.44, .44, .33, .32, .43, .44, .42, .40, .36, .36, .45, .38, .36, .56, .56, .50, .50, .48, .35, .37, .47, .47])
RISE_ = Spline([54, 56, 57, 60, 61, 64, 64.5, 65.6, 66.2, 68., 72., 75., 78., 80., 84., 86., 87., 90.], [3, 3, 2.6, 4., 6., 4., 3., 2.4, 5., 6., 6., 5., 6., 8., 7., 3., 6., 30.])


def seat(b):
    """The place of the lens."""
    q = pace(b)
    p = spark(q - float(BACK(b)[0])) + (0, float(RISE_(b)[0]), 0)
    if b < 57.2:                                               # we come in from the sea; the light is not born yet
        u = lin(b, 54.9, 56.)
        far = np.array((lerp(498., 424., u), lerp(7., 13., u), lerp(236., 128., u)))
        p = lerp(far, p, ease((b - 56.02) / 1.0))
    w = ease((b - 60.7) / .5) * (1 - ease((b - 63.42) / .5))
    if w > 0:                                                  # round the church
        a = 2.2 + (b - 61.) * 1.15
        n = sum(1 - math.exp(-max(0, b - c) / .05) for c in CALLS) / len(CALLS)
        o = np.array((CHURCH[0] + 62 * math.cos(a), 24 + 22 * n, CHURCH[2] + 62 * math.sin(a)))
        p = lerp(p, o, w)
    w = ease((b - 72.05) / .6) * (1 - ease((b - 76.75) / .55))
    if w > 0:                                                  # out over the water beside it, so that the town stands behind the spark
        c = np.array([float(SIDE[k](b)[0]) for k in range(3)])
        p = lerp(p, c, w)
    w = ease((b - 63.45) / .45) * (1 - ease((b - 64.) / .34))
    if w > 0:                                                  # over the top of the tower, looking down
        p = lerp(p, CHURCH + (-14., 44., 10.), w)
    w = ease((b - 67.40) / .22) * (1 - ease((b - 68.02) / .3))
    if w > 0:
        h = lin(b, 67.4, 68.0)
        p = lerp(p, spark(q) + (-13. + 5 * h, 17. + 13. * h, 15. - 26. * h), w)
    w = ease((b - 86.62) / .34)
    if 0 < w and b <= 87.6:
        p = lerp(p, spark(q) + (-10., 34., 12.), w)
    if b > 87:
        u = b - 87
        k = min(3, int(u * 4 + 1e-6)) if u < 1 else 4
        n = (k + 1 - math.exp(-(u * 4 - k) * 5.)) / 4 if u < 1 else 1 + .28 * (u - 1)
        p = lerp(p, np.array((4., 90. + 330. * n, 40. - 30. * min(1., n))), ease(u / .5))
    return p


def lens(b):
    e = .06
    p, a, c = seat(b), seat(b - e), seat(b + e)
    q = pace(b)
    f = unit(spark(q) - p) if b >= 87 or 78 <= b < 82.6 else unit(.62 * unit(spark(q) - p) + .38 * unit(spark(q + .10) - p))
    for t0, t1, on, off, to in LOOKS:
        w = ease((b - t0) / on) * (ease((t1 + off - b) / off) if b > t1 else 1.) if t0 <= b < t1 + off else 0.
        if w > 0:
            if to is None:
                to = SKANSIN
            elif isinstance(to, str):                          # the spark, and behind it the town as it rises
                to = .62 * spark(q) + .38 * np.array((10., lerp(14., 150., lin(b, 74., 77.)), -80.))
            f = unit(f * (1 - w) + unit(to - p) * w)
    push = (c - 2 * p + a) / (e * 1.751825) ** 2
    up = np.clip(push * .14, -3.6, 3.6) * np.array((1., .25, 1.)) * (.35 if 72 <= b < 77.2 else 1.) + np.array([0, 9.8, 0])
    up -= f * (up @ f)
    if np.linalg.norm(up) < 2.5:
        up = up + np.array([0, 0, -4.]) - f * (np.array([0, 0, -4.]) @ f)
    roll = TAU * ease((b - 67.55) / .5) * (-1 if b < 68.1 else 0) + TAU * ease((b - 80.05) / 1.9) * (b < 82)
    if 71 <= b < 72:
        k = int((b - 71) * 4 + 1e-6)
        roll += (.55 if k % 2 == 0 else -.55) * math.exp(-((b - 71) * 4 - k) * 1.3)
    if b >= 87:
        roll += .9 * (b - 87)
    return p, f, up, roll


def tail(b, E, eye, wide=1.):
    """The spark: a head of light and three ribbons that wind round its way."""
    if b < 55.98:
        return np.zeros((0, 14), np.float32)
    q, n, out = pace(b), 26, []
    long = .30 if b < 78 or b > 80 else .5
    loud = .6 + 1.0 * E("bass", b) + .9 * dying(b, HITS, 8.)
    P = np.array([spark(max(56., q - long * j / n)) for j in range(n + 1)])
    W = np.gradient(P, axis=0)
    W = np.array([unit(-w) if np.linalg.norm(w) > 1e-3 else np.array((0., 0., 1.)) for w in W])
    A = np.array([unit(np.cross(w, (0, 1, 0)) + (1e-4, 0, 0)) for w in W])
    B = np.cross(A, W)
    for k, c in enumerate((PK, CY, GO)):
        ph = TAU * k / 3 + b * TAU * 2
        rad = np.array([.35 + (1.5 + 1.6 * loud) * math.sin(min(1., j / 9) * math.pi / 2) * (1 - .5 * j / n) for j in range(n + 1)]) * wide
        ang = ph + np.arange(n + 1) * .42
        L = P + A * (rad * np.cos(ang))[:, None] + B * (rad * np.sin(ang))[:, None]
        for j in range(n):
            v = np.linalg.norm(L[j] - eye) / wide
            h = smooth(lin(v, 7., 17.))
            if h < .03:
                continue
            g0, g1 = (1 - j / n) ** 1.3, (1 - (j + 1) / n) ** 1.3
            out.append([*L[j], *L[j + 1], *(np.asarray(c, float) * g0), *(np.asarray(c, float) * g1), .20 * wide, 1.5 * h * (.7 + .5 * loud)])
    p = P[0]
    for k in range(5):                                         # the head
        a = TAU * k / 5 + b * 9
        d = (A[0] * math.cos(a) + B[0] * math.sin(a)) * (.7 + .6 * loud) * wide
        out.append([*(p - d), *(p + d), 1., .95, .85, 1., .95, .85, .42 * wide, 2.])
    return np.array(out, np.float32)


def steps(b, hits, values, soft=.030):
    j, t = 0, 0.
    for h in hits:
        if b >= h - 1e-6:
            j, t = j + 1, b - h
    if j == 0:
        return values[0]
    w = 1 - math.exp(-t / soft) * math.cos(t * 40)
    return values[j - 1] * (1 - w) + values[j] * w


CURL = [1 / 9000.] + [1 / r for r in (4200, 2800, 2200, 1800, 1500, 1250, 1050, 900, 780, 690, 610, 540, 480, 430, 380)]
OPEN = [b + v / 16 for b in (82, 83) for v in KICKS2]


def curl(b):
    """How tightly the town is rolled (1 / metres), how far round it may go, and from where on."""
    if b < 78:
        return steps(b, NOTES, CURL), 4.2, 20.
    u = ease((b - 78) / 2.)
    if b < 80:
        return lerp(CURL[-1], 1 / 190., u), lerp(4.2, 6.2, u), lerp(20., 60., u)
    n = Q.notch(b, OPEN, .04) / len(OPEN) if b >= 82 else 0.
    return 1 / 190. * (190. / 9000.) ** n, 6.2, 60.


def bend(b, E):
    if 72 <= b < 84.05:
        c, most, start = curl(b)
        return (1., 20., start, 0., -1., 0., 1 / c * (1 - .05 * E("bass", b)), most, 0., 0., 40., 0., .02, 0.)
    t, j = since(b, HITS)
    if j < 0 or t > .6 or 61 <= b < 66.2 or b >= 85.4:
        return None
    p = spark(pace(HITS[j]))                                   # from where the light is a wave runs through the ground
    return (1., p[0], p[2], 0., -1., 1e9, 1e9, 4.2, 7.5 * math.exp(-t * 5.), 48 + 420 * t, 30., 0., .02, 0.)


def computer_flight(s):
    E = ears(s)
    near = closer(s, list(HITS), .06, .08)
    cool = arr(Q.COOL)

    def eye(b):
        p, f, up, roll = lens(b)
        e = Eye(p, R=basis(f, roll, up), fov=float(WIDE(b)[0]), k=.25)
        e.cy = float(HIGH(b)[0])
        g = near(b)
        e.fov = e.fov * (1 - g if abs(g) < .5 else 1.)
        return e

    def look(b):
        o = dict(LAMP=1.8, WIN=6.5 + 5. * dying(b, HITS, 9.), FLOOD=.9)
        if 72.5 <= b < 83.7:                                   # the rolled town: streets of light
            o = dict(LAMP=5.2 + 2. * dying(b, HITS, 9.), WIN=4., FLOOD=.45, CALM=1.4)
        if b >= 86.8:
            o = dict(LAMP=5. + 4. * dying(b, HITS, 6.), WIN=3., FLOOD=.45)
        return o

    def wlook(b):
        p = spark(pace(b))
        o = dict(WTH=2.3, WFAR=.62, WIN=3. + 5. * dying(b, HITS, 8.), WX=p[0], WZ=p[2], WBAND=-1., NOGRID=1.)
        if b < 56:                                             # the machine wakes: on every tick it sees further
            T = [55 + v / 16 for v in (0, 2, 4, 6, 8, 10)]
            o |= dict(WX=SKANSIN[0], WZ=SKANSIN[2], WBAND=16 + 60 * Q.notch(b, T, .03) + 700 * smooth(lin(b, 55.7, 56.05)))
        if b >= 87:
            o |= dict(WTH=3.4, WFAR=1.)
        return o
    rainy = raining(s, gain=lambda b: .8 * smooth(lin(b, 78., 78.3)) * (1 - smooth(lin(b, 79.6, 80.))), dens=.5, speed=14.)

    def draw(b, i):
        e, R = eye(b), reach(b, E)
        p = spark(pace(b)) if b >= 56 else np.array((387., 26.2, 76.))
        bd = bend(b, E)
        big = R > 2500.
        t = tail(b, E, e.p, min(5., max(1., np.linalg.norm(p - e.p) / 24.)) if b < 86.9 else 1 + 9 * smooth(lin(b, 86.9, 88)))
        far = min(1., R / 60.)
        loud = .5 + .8 * E("bass", b) + dying(b, HITS, 8.)
        lamp = [[*p, *(np.asarray((.62, .45, 1.)) * (.35 + .8 * loud) * (.35 + .65 * far)), 26. + 60. * loud, 0]] if b < 87 else []
        o = dict(bend=bd, reflect=bd is None or bd[0] < .5, lines=t)
        if (66.2 <= b < 72 or 84. <= b < 86.8):
            o["spec"] = Q.stretched(b, [v for v in HITS if v <= b + 1e-6][-6:], 1.3, 8., rest=.0)
        a2 = None
        if R > 0:
            k = dict(prev=eye(b - .012)) if big else {}
            a, m, z = taken(moment(s, b, i, e, "disco", look=look(b), lights=lamp, **o, **k))
            X.k_vivid(a, 1.45, cool, 1.1)
            if big:
                a *= 1.8 / 2.0
                return
            a2, m2 = a * (1.8 / 2.0), m.copy()
        a, m, z = taken(moment(s, b, i, e, "wire", look=wlook(b), **o))
        rainy(b, i)
        k_reach(a, m, z, a2, m2, packed(e), arr(p), R, .55 + .5 * dying(b, HITS, 9.), arr(PK if b < 72 or b >= 87 else CY), .35, _smooth(R, 500., 2400.))
    show(s, s.b0 - .01, s.b1, draw, expo=2.0)
    Q.bang(s, 64., 1.)
    Q.bang(s, 80., 1.)
    Q.bang(s, 88., .6)
