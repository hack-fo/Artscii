""""If you come down": something as big as the harbour comes down over Tórshavn, and under it they dance.

One place, one night, one thing. Outside its light the town is what the machine sees, green lines; what the light touches is real. The belly is a loudspeaker and hears the bass, the beams are the drums."""
import math

import numpy as np

from . import clips_ctrip as Q, looks, saucer as U
from .clips_ctrip import TAU, X, arr, beats, dying, moment, notch, packed, show, since, taken
from .drone import Eye, F, Spline, basis, lin, smooth, unit
from .ears import ears
from .score import lerp

__all__ = ["comedown_rave"]

PINK, CYAN, GOLD, VIOLET, GREEN = (1., .07, .50), (.05, .66, 1.), (1., .66, .16), (.30, .10, .95), (.06, 1., .52)
HATS = arr([PINK, CYAN, GOLD, CYAN, PINK])
KICKS = [31.] + [b + v / 16 for b in range(32, 47) for v in (0, 4, 8, 12)] + [47.] + [b + v / 16 for b in range(48, 63) for v in (0, 4, 8, 11, 14) if b != 55 or v < 8] + [63., 63.25, 63.5, 64.]
CLAPS = [b + v / 16 for b in list(range(32, 47)) + list(range(48, 63)) for v in (4, 12) if b != 55 or v < 8] + [47.25]
FILL = [39 + v / 16 for v in (4, 11, 13, 14, 15)]
FIRST = [31 + v / 16 for v in (0, 2, 4, 6, 7)]
OPEN = [47 + v / 16 for v in (12, 13, 14.5, 15.5)]
DOWN = [k for k in KICKS if 32 <= k]
NOTES = [52.09, 52.46, 52.66, 53.23, 53.47, 53.72, 53.97, 54.34, 54.60, 54.98, 55.16, 55.41]             # the melody


def night_():
    look, pal, extra, *rest = looks.neon()
    look.hues = np.array((PINK, CYAN, (.42, .12, 1.), PINK, CYAN, (.42, .12, 1.)), np.float32)
    look.glow = (.022, .010, .062)
    return look, pal, extra, *rest


looks.WORLDS[("comedown", "rave")] = night_

# ---------------------------------------------------------------- the raft in the harbour
RX, RZ, RY = 165., 190., 1.2
AHEAD, SIDE = np.array((-.625, 0., -.781)), np.array((.781, 0., -.625))
HALF, DEEP = 46., 21.


def raft(u, v, y):
    """Metres to the right, metres towards the town, metres over the sea."""
    return np.array((RX, 0., RZ)) + SIDE * u + AHEAD * v + np.array((0., y, 0.))


# ---------------------------------------------------------------- the ship
def tracks(*k):
    q = Spline([a[0] for a in k], [a[1] for a in k])
    return lambda b: np.array(q(b), float)


R0 = 130.
_A = tracks((30.5, (44, 192, 40)), (31, (46, 174, 42)), (31.5, (50, 154, 47)), (31.95, (60, 118, 62)), (32.12, (64, 109, 70)), (33, (76, 108, 88)), (35, (82, 110, 98)), (37, (84, 106, 100)), (39, (90, 98, 106)), (40, (96, 84, 112)), (42, (104, 74, 122)), (44, (120, 66, 142)), (46, (146, 62, 170)), (47, (165, 62, 190)), (48, (165, 62, 190)))
_B = tracks((49, (58, 122, 92)), (52, (58, 122, 92)), (55.35, (61, 122, 96)), (55.52, (66, 117, 100)), (55.8, (116, 62, 138)), (55.98, (134, 33.5, 151)), (56.2, (135, 35, 152)), (57, (134, 34, 151)), (58.3, (120, 37, 133)), (59.2, (108, 44, 118)), (60.6, (110, 46, 121)), (61.4, (130, 40, 148)), (61.9, (143, 37, 167)), (62.3, (150, 44, 177)), (63, (152, 86, 178)), (63.5, (118, 128, 128)), (64, (84, 168, 84)), (64.5, (84, 215, 84)))


def _run(b, b0, b1):
    """Bars gone by between those two, starting and ending gently."""
    x = min(max(b, b0), b1) - b0
    return x - .25 * (1 - math.exp(-4. * x))


def ship(b):
    """Where it is, how it leans, how far it has turned."""
    p = _A(b) if b < 48.5 else _B(b)
    if b >= 64:                                               # and it is gone
        p = p + np.array((0., 26000. * (b - 64) ** 1.3, 0.))
    p[1] += 1.4 * math.sin(b * 2.1)
    side = 0.
    if 39 <= b < 40.8:
        t, k = since(b, FILL)
        side = .13 * (-1) ** k * math.exp(-t * 7.) if k >= 0 else 0.
    tilt = np.array((.030 * math.sin(b * 1.9) + side, 1., .026 * math.cos(b * 1.4) - .8 * side))
    if 35.8 < b < 39.3:
        w = smooth(lin(b, 35.8, 37)) * (1 - smooth(lin(b, 38.6, 39.2)))
        tilt += np.array((.07, 0., .09)) * w
    up = unit(tilt)
    ahead = unit(np.array((0., 0., 1.)) - up * up[2])
    right = np.cross(up, ahead)
    turn = TAU * (.05 * (b - 31) + .15 * _run(b, 40, 47) + .11 * _run(b, 56, 63) + notch(b, CLAPS, .030) / 48)
    return p, right, up, ahead, turn


def around(b, deg, r, h):
    """A place beside the ship: degrees (0 south, 90 east), metres from its middle, metres above it."""
    p = _A(b) if b < 48.5 else _B(b)
    a = math.radians(deg)
    return p + np.array((r * math.sin(a), h, r * math.cos(a)))


def heart(b, E):
    if 55.5 <= b < 56:                                        # the long deep note
        return .6 + .6 * lin(b, 55.5, 56)
    return min(1.3, .20 + .70 * E("bass", b) + .45 * dying(b, KICKS, 9.))


def machine_(b):
    """1: the ship and the crowd are only lines."""
    return 1. if b < 32 else smooth(lin(b, 64.02, 64.12)) if b > 64 else 0.


def ages(b):
    """How long ago the last kicks were: rings of light running out over the ship. After that, their colours: since we were inside every other one is blue."""
    if b < 32 or 47.2 <= b < 48:
        return [9.] * 4, [0.] * 4
    row = [55.5 + v / 16 for v in range(8)] if 55.5 <= b < 56 else KICKS
    v = [(b - k, float(j % 2) if b >= 56 else 0.) for j, k in enumerate(row) if k <= b + 1e-6][-4:]
    v += [(9., 0.)] * (4 - len(v))
    return [q[0] for q in v], [q[1] for q in v]


def hull_of(b, E):
    p, r, u, a, turn = ship(b)
    h = heart(b, E)
    rings = np.ones(5)
    step, lamps, plates, iris, halo, gain = b * 16, 1.10 + .5 * dying(b, CLAPS, 8.), 1.15, 0., .10 + .08 * h, 1.
    if b < 32:                                                # one ring more on every hit
        rings = np.array([(1 - math.exp(-(b - t) / .010)) * (.42 + 1.3 * math.exp(-(b - t) * 8.)) if b >= t else 0. for t in FIRST])
        if b >= 31.5:
            rings = np.full(5, .40 + .9 * lin(b, 31.5, 32) ** 2 + .9 * math.exp(-(b - 31.5) * 7.))
        lamps, plates, halo = max(.3, rings[4]), .3, .18 * lin(b, 31.6, 32) ** 2
        step = b * 16 if b < 31.5 else 31.5 * 16 + (b - 31.5) * 32
    if 47 <= b < 48:
        iris = .30 * smooth(lin(b, 47.25, 47.6)) + .70 * notch(b, OPEN, .03) / 4
        rings = np.array([1.4, .5, .30, .45, .6])
        lamps, h = .5, .30 + 1.0 * lin(b, 47.4, 48.)
        step = 47 * 16 + 8 * (b - 47)
    if b >= 63.9:
        gain = 1 + 2. * dying(b, [64.], 20.)
    S = np.zeros(45)
    S[0:3], S[3:6], S[6:9], S[9:12] = p, r, u, a
    pump = 1.15 * E("bass", b) + .55 * dying(b, KICKS, 10.) - .5
    if 55.5 <= b < 56:
        pump = .7 + .5 * math.sin(b * TAU * 16)
    S[12], S[13], S[14], S[15], S[16], S[17], S[18], S[19], S[20] = R0, turn, pump, gain, machine_(b), iris, step, lamps, h
    S[21:26] = rings
    S[26:29], S[29:32] = PINK, CYAN
    S[32], S[33], S[34], S[35] = plates, .0008, b * 4, halo
    (S[36:40], S[41:45]), S[40] = ages(b), .50 if 55.5 <= b < 56 else 1.
    return S.astype(np.float32)


# ---------------------------------------------------------------- the beams
def beams_of(b, E):
    """Eight of them, and the wide one in the middle."""
    p, r, u, a, turn = ship(b)
    rows = []
    t, k = since(b, DOWN)
    tc, c = since(b, CLAPS)
    if 32 <= b < 47 or 50 <= b < 55.6 or 56 <= b < 64:
        for j in range(8):
            al = (j + .5) / 8 * TAU + turn
            d = r * math.sin(al) + a * math.cos(al)
            top = p + d * (.68 * R0) - u * (.056 * R0)
            on = .32 + 1.15 * math.exp(-t * 7.)
            if b < 40:                                         # four of them, and on the claps the other four
                on = on if j % 2 == 0 else 1.35 * math.exp(-tc * 6.) if c >= 0 else 0.
            if 50 <= b < 55.6:
                on = (.40 + .35 * math.exp(-tc * 5.) + .75 * E("voice", b)) * smooth(lin(b, 50., 50.6)) * (1 - smooth(lin(b, 55.45, 55.6)))
            if b >= 62.5:
                on *= 1 - .7 * lin(b, 62.5, 64)
            if b < 40:
                rho = .52 + .30 * math.sin(b * TAU * .25 + j * TAU / 8 * 2)
                tw = .35 * math.sin(b * TAU * .125)
            elif b < 47:
                rho = .60 + .34 * math.sin(b * TAU * .5 + j * TAU / 4)
                tw = .55 * math.sin(b * TAU * .25)
            elif b < 56:
                rho, tw = .50 + .12 * math.sin(b * TAU * .25 + j), .2
            else:
                rho = .58 + .30 * math.sin(b * TAU * .5 + j * TAU / 8 * 3)
                tw = .30 * math.sin(b * TAU * .25)
            e = np.array((math.sin(al + tw), 0., math.cos(al + tw)))
            foot = np.array((p[0], 0., p[2])) + e * (rho * R0)
            foot = top + (foot - top) * 1.02
            if 33 <= b < 34.9 and j in (2, 4, 6):              # they find Tinganes
                w = smooth(lin(b, 33.05, 33.35)) * (1 - smooth(lin(b, 34.55, 34.9)))
                aim = np.array({2: (76., 0., 62.), 4: (52., 0., 34.), 6: (92., 0., 88.)}[j]) + np.array((9. * math.sin(b * TAU * .5 + j), 0., 8. * math.cos(b * TAU * .5 + j)))
                foot = foot * (1 - w) + aim * w
                on = max(on, .75 * w)
            col = PINK if j % 2 == 0 else CYAN
            wide = 9. if 40 <= b < 47 else 14. if b < 55.6 else 8.
            rows.append([*top, *foot, 3.0, wide, *col, on * (.60 if b < 40 or 47 < b < 55.6 else .50 if b < 47 else .70), min(1.4, t * 4.4), 1.1 * math.exp(-t * 5.), 1.])
    if 47 <= b < 48:                                          # it lifts them
        on = smooth(lin(b, 47., 47.10))
        rows.append([p[0], p[1] - .11 * R0, p[2], p[0], 0., p[2], .115 * R0, 17., .30, .75, 1., .40 * on * (1 - .72 * smooth(lin(b, 47.55, 47.78))), 1 - (b - 47) * 3. % 1., .5, 2.])
    if b >= 64:                                               # one streak
        q = (b - 64) / .45
        rows.append([p[0], 5000., p[2], p[0], 0., p[2], 30. * (1 - q) ** 2 + .5, 26. * (1 - q) ** 2 + .5, .55, .9, 1., 2.6 * (1 - q) ** 1.5 + .05, 1.4, 0., 1.])
    if not rows:
        return np.zeros((0, 15), np.float32)
    return np.array(rows, np.float32)


def airy(B, e):
    """A beam that passes over the lens itself must not fog the picture."""
    B = B.copy()
    for w in B:
        if w[14] > 1.5 or w[4] < -1 or w[1] > 3000:
            continue
        a, d = w[0:3].astype(float), (w[3:6] - w[0:3]).astype(float)
        u = min(1., max(0., float((e.p - a) @ d / (d @ d))))
        far = np.linalg.norm(e.p - a - d * u) - (w[6] + (w[7] - w[6]) * u)
        w[11] *= .08 + .92 * smooth(lin(far, 8., 62.))
    return B


GROW = [k for k in KICKS if 35.5 <= k < 40]
MORE = [k for k in KICKS if 40 <= k < 44.1]
LESS = [k for k in KICKS if 62 <= k < 64]


def real_of(b):
    """x, z and radius of what its light has made real."""
    p = ship(b)[0]
    if b < 35.45 or b >= 64:
        return p[0], p[2], 0.
    if b < 40:
        return p[0], p[2], 30 + 12 * notch(b, GROW, .06)
    if b < 44:
        return p[0], p[2], 246 * 1.17 ** notch(b, MORE, .06)
    if 47 <= b < 48:
        return RX, RZ, 17.
    if b >= 62:
        return p[0], p[2], 1100 * .60 ** notch(b, LESS, .06)
    return p[0], p[2], 6000.


# ---------------------------------------------------------------- the lens
def pose(p, aim):
    """Yaw and pitch from here to there."""
    if isinstance(aim, tuple) and aim[0] == "yp":
        return aim[1], aim[2]
    d = np.asarray(aim, float) - p
    return math.atan2(d[0], -d[2]), math.atan2(d[1], math.hypot(d[0], d[2]))


class Flight:
    """One take. Rows: bar, place, where it looks (a place, or ("yp", yaw, pitch)), fov, roll."""

    def __init__(self, *rows, soft=.24):
        t, v, y0 = [], [], None
        for b, p, aim, fov, roll in rows:
            p = np.asarray(p, float)
            y, q = pose(p, aim)
            if y0 is not None:
                y = y0 + (y - y0 + math.pi) % TAU - math.pi
            y0 = y
            t.append(b)
            v.append([*p, y, q, fov, roll])
        self.t0, self.t1, self.q, self.soft = t[0], t[-1], Spline(t, v), soft

    def at(self, b):
        """Place, yaw, pitch, fov, roll."""
        w = min(self.soft, b - self.t0, self.t1 - b)                              # evened out over a moment, so it never whips
        u = np.linspace(-1, 1, 9)
        k = np.cos(u * math.pi / 2.2) ** 2
        return sum(q * self.q(b + max(w, 0.) * d) for q, d in zip(k, u)) / k.sum()

    def __call__(self, b, other=None, much=0.):
        v = self.at(b)
        if other is not None:                                 # over into the next take without a seam
            o = other.at(b)
            o[3] += TAU * round((v[3] - o[3]) / TAU)
            v = v * (1 - much) + o * much
        x, y, z, yaw, pitch, fov, roll = v
        f = np.array((math.cos(pitch) * math.sin(yaw), math.sin(pitch), -math.cos(pitch) * math.cos(yaw)))
        up = np.array((-math.sin(pitch) * math.sin(yaw), math.cos(pitch), math.sin(pitch) * math.cos(yaw)))
        return Eye(np.array((x, y, z)), R=basis(f, roll, up), fov=fov, k=0.)


def by(b, deg, r, h, aim, fov, roll):
    return b, around(b, deg, r, h), aim, fov, roll


def mid(b, dy=0.):
    return around(b, 0., 0., dy)


NW = -.675
ONE = Flight(
    (30.9, raft(6.4, -25, 4.5), (46, 86, 42), 30, .04), (31., raft(6., -24.6, 4.5), (46, 86, 42), 30, .035), (31.5, raft(4.6, -22.6, 4.45), (50, 82, 48), 30.5, -.03), (32., raft(2.6, -20., 4.5), (62, 76, 68), 32, .0),
    (32.35, raft(-.5, -14.5, 5.5), (64, 60, 70), 33, .0), (32.85, raft(-5, 0, 5.9), (62, 46, 60), 32, -.01), (33.3, raft(-3, 20, 5.7), (62, 36, 50), 31, -.02), (33.8, raft(4, 62, 6.), (58, 26, 34), 30, -.03),
    (34.25, (101, 15, 99), (54, 25, 30), 31.5, -.04), (34.65, (80, 27, 74), ("yp", -1.05, .72), 36, -.06), (35.05, (78, 46, 88), ("yp", -1.80, 1.18), 41, -.10), by(35.45, -72, 58, -54, ("yp", -2.95, .80), 40, -.16),
    by(35.85, -68, 122, -38, around(36, -14, 118, 2), 38, -.20), by(36.15, -53, 144, -20, around(36.2, 18, 84, -62), 37.5, .02), by(36.38, -42, 149, 20, mid(36.4, -84), 37, .10), by(36.66, -29, 156, 74, mid(36.6, -84), 36, .16), by(37.02, -14, 164, 118, mid(37, -60), 36, .16),
    by(37.5, 2, 160, 160, mid(37.5, -28), 36, .10), by(38.1, 18, 178, 184, mid(38, -28), 35, -.05), by(38.6, 32, 200, 118, (128, 40, 148), 34, -.16), by(39., 41, 196, 22, (164, 0, 188), 35, -.20), by(39.42, 45, 180, -50, (94, 48, 110), 34, -.10),
    (39.78, raft(-8, -30, 8.8), (95, 45, 111), 33.5, .0),
    (40.02, raft(-12, -25, 5.0), (96, 44, 112), 33, .04), (40.3, raft(-15.5, -20.6, 4.55), (94, 43, 109), 33, .06), (40.65, raft(-20, -15.6, 4.45), (92, 42, 106), 32.5, .08), (41.3, raft(-27, -7.5, 4.6), (90, 38, 100), 32, .10), (42., raft(-29, 4, 5.0), (86, 34, 84), 32, -.04),
    (42.7, raft(-16, 15, 5.4), (78, 28, 66), 31, -.12), (43.3, raft(2, 27, 5.8), (70, 22, 52), 29.5, -.06), (43.9, raft(17, 7, 7.6), (84, 26, 84), 31.5, .08), (44.6, raft(23, -16, 8.6), (92, 27, 96), 33, .12),
    (45.4, raft(5, -27, 10.4), (99, 26, 105), 33.5, .0), (46.2, raft(-11, -25.5, 7.4), (116, 25, 128), 34, -.08), (46.75, raft(-4, -23.4, 5.0), (152, 21, 174), 34.5, -.03), (47.1, raft(1.2, -22.2, 4.3), (163, 18, 188), 36, .0))
LIFT = Flight(
    (46.9, raft(-1.8, -24.2, 4.7), (161, 19, 186), 35, -.02), (47., raft(0, -23., 4.4), (163, 18, 188), 35.5, .0), (47.3, raft(3, -22.8, 4.5), (164, 20, 189), 36, .04), (47.52, raft(5.5, -22, 6.2), (165, 25, 190), 36.5, .07),
    (47.66, raft(6, -18, 11), (165, 37, 190), 37, .10), (47.77, raft(4.5, -11, 18), ("yp", -.80, 1.20), 39, .14), (47.87, raft(2.2, -4.5, 28), ("yp", NW, 1.42), 42, .20), (47.95, raft(.6, -1., 39), ("yp", NW, 1.53), 46, .26), (48.02, raft(0, 0, 50), ("yp", NW, 1.56), 50, .32))
HOUSE = np.array((74., 10., 62.))


def house(deg, r, h):
    a = math.radians(deg)
    return HOUSE + np.array((r * math.sin(a), h, r * math.cos(a)))


TWO = Flight(
    (49.9, (58, 158, 92), ("yp", -3.65, -1.56), 52, .0), (50., (58, 168, 92), ("yp", -3.6, -1.56), 52, .0), (50.5, (61, 238, 92), ("yp", -3.2, -1.56), 47, .0), (51., (72, 326, 90), ("yp", -2.75, -1.50), 42, .0),
    by(51.5, 122, 108, 208, ("yp", -2.3, -1.12), 37, .06), by(52., 108, 214, 142, mid(52, -52), 34, .12), by(52.6, 92, 246, 108, mid(52, -82), 32.5, .08), by(53.3, 74, 240, 96, mid(52, -88), 32.5, .02),
    by(54., 58, 208, 66, mid(52, -92), 33.5, -.08), by(54.5, 50, 190, 14, (124, 4, 150), 34, -.10), by(55., 45, 192, -54, mid(52, -44), 34, .02), (55.5, raft(10, -31, 9.6), (86, 62, 98), 33, .06), (55.75, raft(11, -22, 5.5), (108, 40, 120), 33, .03),
    (56., raft(10.4, -17.5, 4.45), (134, 21, 151), 33, .0), (56.3, raft(9, -15, 4.4), (128, 21, 145), 33, .0), (57., raft(1, -6, 4.6), (114, 19, 128), 33, .06), (57.7, raft(-12, 6, 5.0), (94, 17, 96), 32, .08), (58.4, raft(-11, 28, 5.8), (72, 16, 58), 30, -.06),
    (59.05, (116, 8, 116), (68, 16, 52), 29, -.08), (59.42, (96, 11, 88), ("yp", math.radians(-60), .11), 31.5, .0), (59.75, (89, 18.5, 54), ("yp", math.radians(-103), -.03), 34, .06), (60.05, (71, 23.5, 35), ("yp", math.radians(-149), -.11), 35, .10), (60.35, (56, 24.5, 41), ("yp", math.radians(-191), -.08), 34, .08),
    (60.72, (62, 24, 56), (146, 18, 166), 32, .02), (61.1, (88, 21, 90), (160, 12, 184), 32, -.06), (61.5, (127, 11.5, 142), (168, 9, 194), 32, .0), (61.82, raft(1, 22, 6.3), (172, 13, 199), 33, .04),
    (62.4, raft(0, 9, 5.7), ("yp", 1.95, .76), 36, .03), (62.8, raft(0, -4, 5.4), ("yp", 1.05, 1.26), 38, .0), (63.2, raft(-3.5, -15, 5.0), ("yp", .15, 1.10), 36, .0), (63.6, raft(-6, -20, 4.5), ("yp", -.48, .66), 33, .0),
    (64., raft(-7, -21.5, 4.3), ("yp", NW, .42), 32, .0), (64.6, raft(-8, -23.5, 4.2), ("yp", NW, .36), 32, .0))


def lens(b):
    if 46.9 < b < 47.1:
        return ONE(b, LIFT, smooth(lin(b, 46.9, 47.1)))
    return LIFT(b) if 47 <= b < 48 else ONE(b) if b < 48 else TWO(b)


def eye(b):
    """It glides. The ship, its light, the rings and the crowd answer the music, never the lens."""
    return lens(b)


# ---------------------------------------------------------------- the crowd
def _people():
    g = np.random.default_rng(12)
    u, v = np.meshgrid(np.arange(-HALF + 1, HALF, 1.36), np.arange(-DEEP + 1, DEEP, 1.52))
    u, v = u.ravel() + g.uniform(-.40, .40, u.size), v.ravel() + g.uniform(-.46, .46, v.size)
    keep = g.random(u.size) > .08
    path = np.array([lens(b).p for b in np.concatenate([np.arange(31, 48, .02), np.arange(55.5, 64.4, .02)])])
    path = path[path[:, 1] < 8.]
    pu, pv, py = (path - (RX, 0, RZ)) @ SIDE, (path - (RX, 0, RZ)) @ AHEAD, path[:, 1]
    need = 1.45 - np.clip((py - 5.1) * 1.5, 0, 1.45)          # over the tips of their hats there is room enough
    for i in range(len(u)):                                   # they make room for the lens
        keep[i] &= np.min((pu - u[i]) ** 2 + (pv - v[i]) ** 2 - need ** 2) > 0
    u, v = u[keep], v[keep]
    n = len(u)
    return np.stack([u, v, g.uniform(1.48, 1.78, n), g.random(n), g.random(n), g.random(n), g.random(n)], 1)


PEOPLE = _people()
FEET = np.array([raft(u, v, RY) for u, v in PEOPLE[:, :2]])
# those the light picks up: where they stand, and when
RISE = ((.7, .9, 47.03, 49.5, 2.), (-3.2, -16.6, 47.06), (7.8, -16.4, 47.16), (-5.5, -12.5, 47.12), (3.4, -12.2, 47.08), (8.6, -9, 47.03), (-1, -9.5, 47.20), (-9.5, -5, 47.10), (5.5, -3, 47.24), (11.5, -3, 47.14), (-4.5, -2, 47.30),
        (-11, 4, 47.12), (-2, 5.5, 47.08), (5, 7, 47.20), (10, 7, 47.28))
WHEN, LIFTS = np.full(len(PEOPLE), 99.), np.tile((33., 1.35), (len(PEOPLE), 1))
for _u, _v, _t, *_more in RISE:
    _i = np.argmin((PEOPLE[:, 0] - _u) ** 2 + (PEOPLE[:, 1] - _v) ** 2 + 1e4 * (WHEN < 90))
    WHEN[_i], LIFTS[_i] = _t, _more or (33., 1.35)


def arms_up(b):
    if b < 31.5:
        return .30
    if b < 32:
        return lerp(.30, .9, lin(b, 31.6, 32.))
    if b < 47:
        return .78 + .20 * dying(b, CLAPS, 4.)
    if b < 48:
        return .9
    if 55.5 <= b < 56:
        return .15
    if b < 63.5:
        return .80 + .20 * dying(b, CLAPS, 4.)
    return 1.


def crowd_of(b, e, E, B):
    beat = b * 4
    s0, s1, s2, s3 = PEOPLE[:, 3], PEOPLE[:, 4], PEOPLE[:, 5], PEOPLE[:, 6]
    jump = .12 if b < 31.9 else .46 if b < 47 else .05 if b < 48 else .0 if 55.5 <= b < 56 else .55 if b < 64 else .15
    hop = np.abs(np.sin(np.pi * (beat + (s0 - .5) * .24))) ** .8 * jump
    P = FEET.copy()
    P[:, 1] += hop
    if 55.5 <= b < 56.3:                                      # heads down
        P[:, 1] -= .75 * smooth(lin(b, 55.6, 55.95)) * math.exp(-max(0., b - 56.) * 26.)
    free = np.zeros(len(P))
    if 47 <= b < 48:                                          # up they go
        g = np.clip(b - WHEN, 0, 1)
        P[:, 1] += LIFTS[:, 0] * g ** LIFTS[:, 1]
        P[:, 0] += (RX - P[:, 0]) * np.minimum(.3, g * .45)
        P[:, 2] += (RZ - P[:, 2]) * np.minimum(.3, g * .45)
        free = np.clip(g * 9, 0, 1)
        w = P + np.array((0., 1.5, 0.)) - e.p
        n = np.linalg.norm(w, axis=1)
        P += w / n[:, None] * (np.maximum(0., 5.5 - n) * free)[:, None]
    least = 1.5 + 1.9 * smooth(lin(b, 46.6, 47.3)) if b < 48 else 1.5
    d = np.linalg.norm(P - e.p, axis=1)
    P[:, 1] -= 3.4 * (1 - np.clip((d - least) / 2.4, 0, 1)) ** 1.6 * (1 - free)      # who is right under the lens ducks out of its way
    d = np.linalg.norm(P - e.p, axis=1)
    q = (P - e.p) @ e.R.T
    ok = (q[:, 2] > .8) & (d > 1.2) & (np.abs(q[:, 0]) < q[:, 2] * math.tan(math.radians(e.fov)) * 1.25 + 2.5)
    k = np.nonzero(ok)[0]
    if not len(k):
        return np.zeros((0, 16), np.float32)
    k = k[np.argsort(-d[k])]
    P, sc = P[k], PEOPLE[k, 2]
    chest, tip = P.copy(), P.copy()
    chest[:, 1] += 1.45 * sc
    tip[:, 1] += 2.05 * sc
    x0, y0, d0, f0 = Q.flat(chest, e)
    x1, y1, d1, f1 = Q.flat(tip, e)
    ux, uy = (x1 - x0) * .5 / .60, (y1 - y0) * .5 / .60
    if free.any():                                            # tumbling slowly
        turn = free[k] * (s1[k] - .5) * 2.6 * (.3 + 1.4 * (b - 47))
        c, s = np.cos(turn), np.sin(turn)
        w = np.maximum(np.hypot(ux, uy), .9 * f0 * .5 * sc * free[k]) / np.maximum(np.hypot(ux, uy), 1e-3)
        ux, uy = (ux * c - uy * s) * w, (ux * s + uy * c) * w
    fx, fy = x0 * .5 - ux * 1.45, y0 * .5 - uy * 1.45
    ok = (d0 > 0) & (d1 > 0) & (((chest - e.p) @ e.R.T)[:, 2] > .7)
    # the light on every one of them
    amb = .42 + .25 * dying(b, KICKS, 8.) if b < 32 or b >= 64 else .20 + .34 * heart(b, E)
    if 47 <= b < 48:
        amb = .16
    lit = np.tile(np.asarray(PINK, float) * amb + np.asarray(CYAN, float) * amb * .30, (len(k), 1))
    for w in B:
        g = np.hypot(P[:, 0] - w[3], P[:, 2] - w[5]) / max(w[7], 1.)
        lit += ((1.1 if b < 47 or b >= 48 else 1.5) * w[11] * np.exp(-g * g * .8))[:, None] * (np.asarray(w[8:11], float) + .10)
    lit = np.minimum(lit, 1.8) * (1 - .30 * free[k])[:, None]
    a = np.where(free[k] > 0, 2., np.where(s1[k] < arms_up(b) * .50, 2., np.where(s1[k] < arms_up(b), 1., 0.)))
    hat = (s2[k] < .66).astype(float)
    hl = np.clip(.45 + .55 * lit.max(1), 0, 1.30) if 32 <= b < 64 else np.full(len(k), .62)
    fire = np.where((s3[k] > .94) & (a > .5) & (free[k] <= 0) & (d0 > 5.), np.clip((d0 - 5.) / 2.5, 0, 1) * (1. if b < 47 or b >= 48 else .5), 0.)
    rows = np.stack([fx, fy, ux, uy, f0 * .5 * sc, d0, s0[k], s1[k], a, hat, lit[:, 0], lit[:, 1], lit[:, 2], free[k], hl, fire], 1)
    return rows[ok].astype(np.float32)


# boats and a house in the cone: right, ahead, first height, when, what, size, turning
FLOAT = ((-7., -6., 1., 47.05, 1, .95, .45), (8., -7.5, 1., 47.12, 0, .85, -.7), (-3., 5., 1., 47.26, 0, .9, .9), (7., 9., 1., 47.20, 1, 1.0, -.6))


def things_of(b, e, B):
    if not 47 <= b < 48 or not len(B):
        return np.zeros((0, 10), np.float32)
    rows = []
    on = .75
    for i, (u, v, y, t, what, size, spin) in enumerate(FLOAT):
        g = b - t
        if g <= 0:
            continue
        p = raft(u * (1 - .4 * g), v * (1 - .4 * g), 3. + 36. * g ** 1.7 + 6. * g)
        x, y_, d, f = Q.flat(p[None], e)
        if d[0] < 6.:
            continue
        x1, y1, d1, f1 = Q.flat(p[None] + np.array((0., 1., 0.)), e)
        up = math.atan2(-(x1[0] - x[0]), -(y1[0] - y_[0])) if abs(x1[0] - x[0]) + abs(y1[0] - y_[0]) > 1e-3 else 0.
        k = smooth(min(1., g / .05))
        rows.append([x[0] * .5, y_[0] * .5, f[0] * .5 * size * k, d[0], up + spin * g * 1.5 + .15 * math.sin(i * 2.), what, .30 * on, .75 * on, 1. * on, .72 + .28 * math.cos(g * 5. + i)])
    rows.sort(key=lambda r: -r[3])
    return np.array(rows, np.float32).reshape(-1, 10)


# ---------------------------------------------------------------- the film
def clouds_of(b, e, S, E):
    """The ceiling it comes through."""
    CEIL = 126. + 130. * smooth(lin(b, 32.6, 34.6)) * (1 - smooth(lin(b, 39.2, 40.6)))
    near = smooth(lin(CEIL - float(e.p[1]), 3., 40.))
    if near <= 0 or 47.8 < b < 55.2:
        return None
    p = S[:3]
    rings = np.array(S[21:26], float)
    if b < 32:
        k = lin(b, 31.52, 32.)
        return arr((CEIL, .86 * near, 240. * k ** 1.5, p[0], p[2], R0, .95, *GREEN, .02, .55, .40, 330. * k, .8 * k, .045)), rings.astype(np.float32)
    kick = dying(b, KICKS, 6.)
    t, j = since(b, DOWN)
    hole = 150. + 150. * lin(b, 32., 34.)
    gain = .16 + .26 * kick
    base, run, much = .10, 60 + 900 * t, .55 * math.exp(-t * 5.)
    if b >= 62:
        hole = R0 * lerp(1.7, .92, smooth(lin(b, 62.4, 63.3)))
        gain = .35 + .5 * kick
    if b >= 64:
        q = b - 64
        hole, gain, base, run, much = R0 * (.92 + .5 * q), .0, .05, 100 + 1500 * q, 1.9 * math.exp(-q * 5.5)
    g = machine_(b)
    c0, c1 = np.array(PINK) * (1 - g) + np.array(GREEN) * g, np.array(VIOLET) * (1 - g) + np.array((.02, .55, .40)) * g
    return arr((CEIL, .9 * near, hole, p[0], p[2], R0, gain * near, *c0, *c1, run, much * near, base * near)), rings.astype(np.float32)


def comedown_rave(s):
    E = ears(s)
    cool = arr(Q.COOL)

    def outside(b, i):
        e, S, B = eye(b), hull_of(b, E), beams_of(b, E)
        x, z, R = real_of(b)
        t, j = since(b, DOWN)
        rings = []
        for k in range(max(0, j - 1), j + 1):
            if not 47.0 < DOWN[k] < 48 and DOWN[k] > b - 1:
                u = b - DOWN[k]
                c = ship(min(DOWN[k], 63.99))[0]
                col = PINK if k % 2 == 0 else CYAN
                rings.append([c[0], c[2], 12 + 620 * u, 2.2 + 9 * u, *col, .85 * math.exp(-u * 6.)])
        if 52 <= b < 55.6:                                     # every note of the melody goes out over the water
            for k in [v for v in NOTES if 0 <= b - v < .8]:
                u = b - k
                rings.append([x, z, 20 + 330 * u, 5 + 14 * u, .75, .92, 1., .9 * math.exp(-u * 3.2)])
        P = np.array(rings, np.float32) if rings else np.zeros((0, 8), np.float32)
        spec = Q.stretched(b, [v for v in KICKS if v <= b + 1e-6][-6:], .9, 8., rest=.0) if b >= 32 else None
        all_real = R > 2500.
        some = all_real or len(B) > 0 or R > 1.
        look = dict(LAMP=2.4, WIN=5. + 4. * dying(b, KICKS, 9.), FLOOD=.9)
        o = dict(spec=spec)
        if some:
            lights = [[w[3], 16., w[5], *(np.asarray(w[8:11], float) * 1.1 * w[11] + .10 * w[11]), 34., 0] for w in B[:8]]
            a, m, zz = taken(moment(s, b, i, e, "town", look=look, lights=lights, **o))
            X.k_vivid(a, 1.45, cool, 1.1)
            a2, m2 = a * (1.8 / 2.0), m.copy()
        if not all_real:
            w = dict(WTH=2.2, WFAR=.55, WIN=3. + 4. * dying(b, KICKS, 8.), WX=float(S[0]), WZ=float(S[2]), WBAND=-1., NOGRID=1.)
            if b < 32:
                w |= dict(WX=60., WZ=40., WBAND=20 + 60 * notch(b, FIRST, .02) + 700 * smooth(lin(b, 31.45, 31.7)))
            a, m, zz = taken(moment(s, b, i, e, "wire", look=w, **o))
            if some:
                U.mix(a, m, zz, a2, m2, packed(e), B, P, arr((x, z, R)), 0.)
        else:
            a[:] = a2
            U.mix(a, m, zz, a2, m2, packed(e), B, P, arr((x, z, 0.)), 1.)
        cam = packed(e)
        tt, g = float(s.t[i]), machine_(b)
        U.hull(a, m, zz, cam, S, tt, .85 if b >= 32 else .5)
        c = clouds_of(b, e, S, E)
        if c is not None:
            U.clouds(a, m, zz, cam, *c, tt)
        U.floor(a, m, zz, cam, arr((RX, RZ, AHEAD[0], AHEAD[2], HALF, DEEP, RY)), B, g, .25 + .9 * dying(b, KICKS, 7.), b * 4)
        U.things(a, m, zz, things_of(b, e, B))
        U.folk(a, m, zz, crowd_of(b, e, E, B), HATS, b * 4, g, float(i // 4))
        if len(B):
            U.shafts(a, m, zz, cam, airy(B, e), tt, .75)
        a[~np.isfinite(a)] = 0.

    def inside(b, i):
        a, m = Q.canvas()
        far = 5.2 * (b - 48)                                  # under three rings a second go by: more would flicker
        out = smooth(lin(b, 49.5, 50.))
        q = arr((far, .25, heart(b, E), b * 16, .85 * smooth(lin(b, 48., 48.6)) * (1 - out), .25 * (b - 48), *PINK, *CYAN, 1.5 * out, 1.0, smooth(lin(b, 48., 48.12)) * (1 - smooth(lin(b, 49.3, 49.95))), .16, TAU / 12 * 2.2 * (b - 48), since(b, KICKS)[0]))
        e = Eye((.12 * math.sin(b * 5.), .10 * math.cos(b * 4.), 0.), R=np.eye(3), fov=46 + 14 * out, k=0.)
        al = .5 * math.sin(b * 2.) + 1.4 * (b - 48)
        c, n = math.cos(al), math.sin(al)
        e.R = np.array([[c, n, 0.], [-n, c, 0.], [0., 0., 1.]])
        U.throat(a, m, F.depth(), packed(e), q)

    show(s, s.b0 - .01, 48, outside, expo=2.0)
    show(s, 48, 50, inside, expo=1.5)
    show(s, 50, s.b1, outside, expo=2.0)
    for v in (32., 48., 56.):
        Q.bang(s, v, 1.)
