""""If you come down" without words: the lens is the needle. One ride, without a stop, through the groove of a record as big as a country.

The walls are the song itself (see groove.py). Every picture depends on nothing but the bar, so any stretch can be used on its own: ride(s, b0, b1)."""
import math

import numpy as np

from . import clips_ctrip as Q, drone as D, groove as V, looks
from .drone import Eye, F, Spline, unit
from .ears import ears
from .flights import at
from .kernels import JIT_OPTS                                # noqa: F401
from .score import Span

PI, TAU = math.pi, 2 * math.pi
BAR_ = 240 / 134                                              # seconds
R0, PITCH, R1, TOP = V.R0, V.PITCH, V.R1, V.TOP

__all__ = ["comedown_trip", "needle_ride"]

CYAN, PINK, VIOLET, GOLD, WHITE, GREEN = (.04, .72, 1.), (1., .07, .50), (.42, .12, 1.), (1., .62, .12), (1., .95, .85), (.06, 1., .50)


def night_():
    look, pal, extra, *rest = looks.neon()
    look.hues = np.array((PINK, CYAN, VIOLET, PINK, CYAN, VIOLET), np.float32)
    look.glow = (.022, .010, .062)
    return look, pal, extra, *rest


looks.WORLDS[("comedown", "trip")] = night_


# ================================================================ the drums
def grid(kicks, claps, bars):
    return [b + k / 16 for b in bars for k in kicks], [b + k / 16 for b in bars for k in claps]


_G = [grid((0, 2, 6), (4, 7), [31]), grid((0, 4, 8, 12), (4, 12), range(32, 39)), grid((0, 4, 8), (4, 11, 13, 14, 15), [39]), grid((0, 4, 8, 12), (4, 12), range(40, 47)), grid((0, 12, 14), (4, 13, 15), [47]),
      grid((0, 4, 8, 11, 14), (4, 12), range(48, 55)), grid((0, 4, 8), (4, 12), [55]), grid((0, 4, 8, 11, 14), (4, 12), range(56, 63)), grid((0, 4, 8), (4, 12), [63]), grid((0,), (), [64])]
KICKS, CLAPS = sorted(sum((g[0] for g in _G), [])), sorted(sum((g[1] for g in _G), []))
_K, _C = np.array(KICKS), np.array(CLAPS)


def since(b, hits):
    j = int(np.searchsorted(hits, b + 1e-6)) - 1
    return b - hits[j] if j >= 0 else 9.


def beat(b, hits=_K, fall=9., rise=.004):
    """1 on the hit, then dying away."""
    d = since(b, hits)
    return math.exp(-d * fall) * min(1., d / rise + .4)


def lin(b, a, c):
    return min(1., max(0., (b - a) / (c - a)))


def ss(b, a, c):
    x = lin(b, a, c)
    return x * x * (3 - 2 * x)


def out(b, a, c, p=3.):
    return 1 - (1 - lin(b, a, c)) ** p


def keys(*k):
    """Smooth through all of them: (bar, value) ..."""
    f = Spline([q[0] for q in k], [q[1:] for q in k])
    return lambda b: f(min(max(b, k[0][0]), k[-1][0]))


# ================================================================ how fast the record runs
START = 4.3                                                  # the turn on which the ride begins: four grooves lie outside of it
FINE = 960
_B = np.arange(8 * FINE, 96 * FINE + 1) / FINE
_K8, _C8 = [b + k / 16 for b in (*range(8, 31), *range(65, 96)) for k in (0, 4, 8, 12)], [b + k / 16 for b in (*range(8, 31), *range(65, 96)) for k in (4, 12)]
_KX, _CX = np.array(sorted(KICKS + _K8)), np.array(sorted(CLAPS + _C8))


def _speed(b):
    """Turns to a bar: a push on every kick, but never a jerk."""
    v = np.interp(b, [30, 31.4, 31.97, 32.03, 35.9, 36.1, 39.9, 40.1, 46.98, 47.05, 47.5, 47.94, 48.02, 55.42, 55.56, 55.95, 56.05, 62.9, 63.2, 64, 66],
                  [.006, .006, .025, 1 / 24, 1 / 24, 1 / 20, 1 / 20, 1 / 14, 1 / 14, 1 / 28, .002, .006, 1 / 11, 1 / 11, 1 / 60, 1 / 60, 1 / 9, 1 / 9, 1 / 30, 1 / 60, 1 / 60])
    j = np.clip(np.searchsorted(_KX, b + 1e-9) - 1, 0, len(_KX) - 1)
    p = np.clip(b - _KX[j], 0, .25) * 4                      # 0..1 through the beat
    return v * (1 + .88 * np.sin(np.clip(p * 1.12, 0, 1) * PI) * (1 - p) - .28)


_TH = np.cumsum(np.concatenate([[0.], _speed(_B[:-1] + .5 / FINE)])) / FINE
_TH += START - np.interp(32., _B, _TH)


def base(b):
    return float(np.interp(b, _B, _TH))


def scratch(b):
    """Bar 47: a hand on the record. It stops, is drawn back, and goes back and forth on the four hits."""
    if not 47.4 < b < 48.02:
        return 0.
    x = (b - 47) * 16
    v = 0.
    for x0, x1, a, c in ((7.6, 11.7, 0., -46.), (11.95, 12.9, -46., -14.), (12.95, 14.2, -14., -52.), (14.4, 15.4, -52., -10.), (15.45, 15.8, -10., -30.), (15.8, 16.05, -30., 0.)):
        if x >= x0:
            u = min(1., (x - x0) / (x1 - x0))
            v = a + (c - a) * u * u * (3 - 2 * u)
    return v / (TAU * 590)


def turn(b):
    return base(b) + scratch(b)


_T = {}
# the record is cut anew where nobody sees it: from bar, turn at which the count begins, and how the angles run on where the lens does not go at the speed of the song
PARTS = ((0., START - .12), (40., base(40.) - .2), (48., base(48.) - .1), (55.3, base(55.3) - .06))
ROOF = (((48., 50.02), (52., 55.5)), ((48., 50.02), (54., 55.5)))       # the barrel, burst open; the wave (only the left wall); the barrel again


def part(b):
    return max(j for j, q in enumerate(PARTS) if b >= q[0] - 1e-6)


def table(s, b=32.):
    """The groove for that bar."""
    if "G" not in _T:
        _T["G"] = V.lay()
        _T["ears"], _T["bands"] = ears(s), bands_()
        _T["song"] = next(p for p in (V.HERE.parents[2] / "engine" / "songs").iterdir() if p.stem == "comedown")
    j = part(b)
    if j not in _T:
        e = _T["ears"]
        loud = lambda b: min(1., .15 + .55 * e("drums", b) + .55 * e("bass", b) + .35 * e("lead", b))
        th, step = _TH.copy(), 4
        if j == 0:
            th = np.where(_B < 32, START - (32 - _B) / 24, th)
        if j == 1:                                           # the hand on the record stops the lens, not what is cut there
            th = np.where(_B > 47, base(47.) + (_B - 47) / 14, th)
        if j == 3:
            th = np.where(_B > 62.9, base(62.9) + (_B - 62.9) / 9, th)
        _T[j] = V.cut(_T["song"], th[::step], _B[::step], PARTS[j][1], _KX, _CX, loud, ROOF)
    return _T[j], _T["G"]


def crest(b, a, hop):
    """How high the ridge on the inner side of that groove stands, without its small teeth."""
    T, G = _T[part(b)], _T["G"]
    i = int((a + math.floor(hop) - V.T0) * V.NT)
    return float(T[i - 22:i + 23:4, V.CREST].mean())


# ================================================================ places on the record
def wander(a):
    """The groove's own way to the side and up at that turn (metres at 600 m from the middle)."""
    G = _T["G"]
    g = (a - math.floor(a)) * V.NG
    i = int(g)
    f = g - i
    return G[i] * (1 - f) + G[i + 1] * f


def spot(a, X, Y, hop=0., wave=1.):
    """World place: at turn a, X to the side (+ outwards) and Y over the axis of the groove, hop turns farther in."""
    r = R0 - PITCH * (a + hop) + X
    for _ in range(2):
        side, up = wander(a) * wave * r / 600.
        r = R0 + side - PITCH * (a + hop) + X
    return np.array([r * math.cos(TAU * a), Y + up, -r * math.sin(TAU * a)])


def ahead(a, metres, r=600.):
    return a + metres / (TAU * r)


# ================================================================ the camera
class Track:
    """Through every key with a steady hand: no overshoot between two of them, no stop at any (monotone cubic). (bar, value[, "hold"]) ..."""

    def __init__(self, *k):
        self.t = t = np.array([q[0] for q in k], float)
        self.v = v = np.array([q[1] for q in k], float)
        h, d = np.diff(t), np.diff(v) / np.diff(t)
        m = np.zeros(len(t))
        for i in range(1, len(t) - 1):
            if d[i - 1] * d[i] > 0:
                a, c = 2 * h[i] + h[i - 1], h[i] + 2 * h[i - 1]
                m[i] = (a + c) / (a / d[i - 1] + c / d[i])
        m[0], m[-1] = d[0] if len(d) else 0., 0.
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


def kicked(b, table, fall=.06):
    """A value that jumps on hits: [(bar, value)]; every jump overshoots and settles."""
    v = table[0][1]
    for (h, w) in table[1:]:
        d = b - h
        if d < 0:
            break
        v = w + (v - w) * math.exp(-d / (fall * .22)) * math.cos(min(d / fall, 3.) * PI * .55)
    return v


def swing(b, a=1.):
    """From wall to wall, a lean on every beat."""
    return a * (math.sin(b * TAU * 1 + .4) * .75 + .35 * math.sin(b * TAU * 2 + 1.))


JOLTS = at(39, 11, 13, 14, 15)
Q4 = PI / 2
# Every bar has its own view, and it is one take. Metres over the axis of the groove (the ridges are 30 to 55 high)
UP = Track((31, 66), (31.5, 60), (31.74, 62), (31.95, 8), (32.1, 3), (32.5, 1), (32.8, 7),
           (33, 13), (33.4, 15), (33.62, 7), (33.85, 15), (34, 9),                                  # 33: the left wall is the floor, then the right one
           (34.24, 58), (34.47, 6), (34.56, 5), (34.75, 60), (34.98, 6),                            # 34: over the ridge on both claps
           (35.2, 2), (35.5, 7), (35.75, 2), (35.95, 8),                                            # 35: rolls through the groove
           (36.2, 52), (36.95, 52),                                                                 # 36: along the ridge
           (37.06, 70), (37.28, 178), (37.42, 168), (37.72, 26), (37.86, 3), (38, 3),               # 37: up, and head first down
           (38.4, 11), (38.8, 8), (39, 9), (39.25, 13), (39.6, 12), (39.69, 50), (39.8, 62), (40, 60),   # 38: the needle is after us; 39: along the wall, then the fill
           (40.15, 72), (40.4, 60), (40.62, 34), (40.8, 10), (40.95, 7), (41.12, 30), (41.28, 60), (42.35, 60),        # 40: a dip into the gold; 41: across the ridges, wave after wave
           (42.5, 80), (42.75, 150), (42.95, 110), (43.1, 62), (44.12, 62), (44.32, 20), (44.45, 14), (44.85, 14), (45, 10), (45.5, 15), (46.2, 13), (46.7, 9), (47, 6), (47.38, 5), (47.6, 40), (47.76, 62), (47.86, 58), (47.93, 34),    # 43: a loop; 45: the chase
           (48, 1), (49.9, 0), (50.02, 6), (50.3, 74), (50.5, 60), (50.72, 12), (51, 13), (51.3, 6), (51.55, 50), (51.9, 50), (52.05, 12), (52.3, 4), (52.75, 9), (53.25, 2), (53.75, 8), (54, 1),    # 48: the barrel; 50: it bursts; 52: the wave
           (55.44, 0), (55.5, 10), (55.6, 120), (55.76, 330), (56, 440), (56.3, 250), (56.62, 80), (57.25, 66), (57.6, 100), (57.95, 80), (58.2, 74), (59.2, 74),    # 55.5: thrown out; 56: back down on the drop, out to the rim and in again
           (59.6, 58), (60, 45), (60.6, 40), (61.2, 52), (61.8, 66), (62.2, 88), (62.6, 140), (62.96, 210), (66, 210))                                                             # 60: round the pin, and up
RAIL = Track((36.05, 0), (36.22, 1), (36.95, 1), (37.08, 0), (41.18, 0), (41.3, 1), (42.35, 1), (42.5, 0), (51.42, 0), (51.55, 1), (51.88, 1), (52, 0), (66, 0))   # how much the lens rides on the ridges themselves
SIDE = Track((31, 34), (31.5, 20), (31.72, 14), (31.94, 0), (32.55, 0), (32.8, -2.6), (33, -5.6), (33.42, -5.9), (33.64, 0), (33.84, 5.8), (33.95, 4.5), (34.1, 0), (39, 0), (39.18, 5.6), (39.6, 5.9), (39.7, 0), (44.18, 0), (44.42, -5.6), (44.84, -5.9), (44.98, 0),
             (50.55, 0), (50.75, 5.6), (51.05, 5.9), (51.25, 0), (52, 0), (52.3, -1.8), (52.75, 1.6), (53.25, -1.2), (53.7, 1.2), (54, 0), (66, 0))
KEEP = Track((31, .25), (32.6, .25), (32.95, 1), (33.95, 1), (34.1, .25), (38.95, .25), (39.15, 1), (39.6, 1), (39.7, .25), (44.2, .25), (44.4, 1), (44.85, 1), (45, .25), (50.6, .25), (50.75, 1), (51.05, 1), (51.25, .25), (52, .25), (52.3, .7), (53.8, .7), (54, .25), (66, .25))
SWING = Track((31.9, 0), (32.15, 1.4), (32.6, 1), (32.8, 0), (34.1, 0), (35, 0), (35.2, 1), (35.9, 0), (38, 0), (38.3, 1), (38.9, 0), (40.7, 0), (40.85, .8), (41, 0), (45, 0), (45.2, 1), (46.4, 1), (47, 1), (48, .8), (50, .8), (50.1, 0), (54, 0), (54.2, .8), (55.4, .8), (55.5, 0))
ROLL = Track((31, .16), (31.5, -.10), (31.75, -.8), (31.96, 0), (32.12, .12), (32.38, -.42), (32.62, .45), (32.8, -.3), (33.0, -1.35), (33.42, -1.42), (33.62, 0), (33.82, 1.40), (33.94, 1.0), (34.12, -.45), (34.32, .55),
             (34.55, -.2), (34.68, -.6), (34.88, .5), (35.08, 0), (35.25, .25), (35.5, -PI), (35.75, -TAU), (36.05, -TAU + .2), (36.22, -TAU - .45), (36.46, -TAU + .5), (36.7, -TAU - .5), (36.94, -TAU + .45),
             (37.2, -TAU - .2), (37.6, -TAU + .5), (37.86, -TAU), (38.2, -TAU + .12), (38.5, -TAU - .30), (38.8, -TAU + .2), (39, -TAU), (39.18, -TAU + 1.3), (39.62, -TAU + 1.42), (39.685, -TAU + 1.45))
SNAP = [(39, -TAU + 1.45), (JOLTS[0], -TAU + 1.45 + 1.21), (JOLTS[1], -TAU + 1.45 + 2.42), (JOLTS[2], -TAU + 1.45 + 3.62), (JOLTS[3], -TAU + TAU)]       # the fill: a screw in four snaps
ROLL2 = Track((40, 0), (40.35, .5), (40.7, -.55), (41, .5), (41.25, -.2), (41.6, .22), (41.9, -.22), (42.2, .25), (42.5, -.5), (42.9, .3), (43.1, 0), (44.12, 0), (44.25, -.5), (44.42, -1.38), (44.82, -1.42), (44.96, -.3), (45.05, 0), (45.4, -.2), (45.9, .25), (46.4, -.1), (46.55, .3), (46.8, 0), (47.05, 0), (47.3, .35), (47.6, -.5), (47.735, -.55), (47.79, .5), (47.85, -.5), (47.93, .35), (47.99, 0),
              (48, 0), (49, PI), (50, TAU), (50.25, TAU + .5), (50.5, TAU - .4), (50.75, TAU + 1.35), (51.05, TAU + 1.42), (51.3, TAU), (51.55, TAU - .4), (51.75, TAU + .4), (52, TAU), (52.3, TAU + .5), (52.75, TAU - .45), (53.25, TAU + .55), (53.75, TAU - .35), (54, TAU), (54.75, TAU + PI), (55.4, 2 * TAU + PI), (55.62, 3 * TAU),
              (56, 3 * TAU + .15), (56.3, 3 * TAU - .5), (56.6, 3 * TAU + .42), (56.95, 3 * TAU + .30), (57.25, 3 * TAU + .1), (57.6, 3 * TAU - PI), (57.95, 2 * TAU), (58.3, 2 * TAU + .22), (58.7, 2 * TAU - .24), (59.1, 2 * TAU + .22), (59.6, 2 * TAU - .2), (60.1, 2 * TAU - .5), (60.6, 2 * TAU - .3), (61.1, 2 * TAU - .62), (61.6, 2 * TAU - .35), (62, 2 * TAU - .55), (62.4, 2 * TAU - .2), (62.9, 2 * TAU))
LOOP = Track((43.12, 0), (43.36, 1.0), (43.54, 3.1), (43.74, 4.5), (44.12, TAU))
WHIP = Track((31, -2.44), (31.52, -2.34), (31.74, -1.0), (31.94, 0), (38.0, 0), (38.09, 1.5), (38.2, PI), (38.80, PI), (38.9, PI + 1.6), (39.0, TAU), (41.15, TAU), (41.36, TAU + 1.2), (42.2, TAU + 1.2), (42.5, TAU + .2), (42.7, TAU - .3), (43, TAU), (44.9, TAU), (45.0, TAU + 1.6), (45.1, TAU + PI), (46.40, TAU + PI), (46.52, TAU + PI + 1.6), (46.66, 2 * TAU),
             (52, 2 * TAU), (52.3, 2 * TAU + .22), (52.75, 2 * TAU - .1), (53.25, 2 * TAU + .25), (53.75, 2 * TAU), (55.5, 2 * TAU), (55.8, 2 * TAU - .55), (56.2, 2 * TAU - .6), (56.5, 2 * TAU + .3), (57.1, 2 * TAU + .28), (57.4, 2 * TAU), (57.65, 2 * TAU - .4), (57.95, 2 * TAU - .9), (58.15, 2 * TAU - 1.2), (59.2, 2 * TAU - 1.25), (60, 2 * TAU - 1.4), (66, 2 * TAU - 1.4))
TILT = Track((31, -.16), (31.5, -.30), (31.75, -.75), (31.95, 0), (34.05, .22), (34.22, -.30), (34.42, -.12), (34.55, .25), (34.73, -.32), (34.95, -.05), (35.1, 0), (36.1, .10), (36.25, -.30), (36.9, -.30),
             (37.05, .30), (37.20, -.35), (37.36, -1.22), (37.62, -1.12), (37.84, -.05), (38, 0), (39.6, 0), (39.72, -.30), (40, -.30), (40.3, -.38), (40.62, -.5), (40.85, 0), (41.1, .22), (41.3, -.24), (42.3, -.24), (42.5, 0), (42.75, -.65), (43, -.35), (43.12, 0), (44.12, 0), (44.25, -.35), (44.42, 0), (47, 0), (47.12, -.14), (47.4, .10), (47.56, .28), (47.72, -.62), (47.88, -.62), (47.97, -.15), (48, 0),
             (50, 0), (50.1, .35), (50.3, -.45), (50.6, -.4), (50.75, 0), (51.4, 0), (51.55, -.30), (51.88, -.30), (52.05, 0), (55.48, 0), (55.56, .35), (55.72, -.75), (56, -.95), (56.3, -1.0), (56.6, -.42), (57.2, -.34), (57.9, -.38), (59.2, -.30), (59.8, -.18), (66, -.1))
FOV = Track((31, 30), (31.45, 36), (31.6, 44), (31.95, 62), (32.06, 52), (33, 54), (34, 52), (34.25, 58), (34.5, 52), (34.75, 58), (35, 52), (36.05, 52), (36.25, 58), (37, 56), (37.3, 50), (37.6, 62), (37.9, 54), (38.2, 46), (38.8, 46), (39, 54), (39.6, 58), (40, 56),
            (41.3, 50), (42.3, 50), (42.7, 58), (43.6, 62), (44.2, 54), (45, 50), (47, 50), (47.35, 44), (47.7, 60), (47.92, 56), (48.02, 64), (48.4, 55), (49.8, 60), (50.1, 54), (52.2, 58), (54, 56), (55.4, 66), (55.7, 52), (56, 46), (56.5, 60), (57.3, 58), (58, 52), (59.3, 52), (60.3, 56), (62, 56), (62.94, 37), (63.05, 36), (66, 36))
AWAY = Track((31, 40), (33.9, 36), (34.2, 60), (34.9, 60), (35.1, 34), (36, 40), (36.25, 110), (37.3, 110), (37.7, 60), (38, 34), (39.5, 34), (39.75, 90), (40.5, 90), (40.8, 40), (41.1, 90), (44.1, 90), (44.4, 40), (47.4, 40), (47.6, 90), (47.88, 90), (47.97, 40), (50, 34), (50.2, 90), (50.7, 44), (51.4, 44), (51.6, 110), (51.9, 110), (52.1, 40), (55.5, 36), (55.7, 160), (66, 160))
# from groove to groove, always inwards; never farther than one can see
HOP = Track((34.0, 0), (34.4, 1), (34.52, 1), (34.92, 2), (36.05, 2), (36.22, 2.5), (37.1, 2.5), (37.7, 3), (66, 3))
LEAP = [(39, 3.)] + [(h, 3 + 1.5 * (j + 1)) for j, h in enumerate(JOLTS)]


BACK = Track((40.2, 9), (41.2, 9), (41.4, 7.8), (42.2, 1.2), (42.45, 0), (47, 0))               # 41: across them all, one ridge on every eighth
RAIL51 = Track((51.35, 0), (51.55, .5), (51.88, .5), (52, 0))
MIDST = Track((56.3, 553), (56.5, 560), (57.0, 650), (57.3, 690), (57.6, 672), (57.95, 612), (58.15, 575), (59.3, 285), (59.65, 180), (60.05, 96), (60.5, 62), (61.1, 47), (61.7, 42), (62.3, 48), (63, 30), (63.5, 18), (64, 12), (66, 12))       # metres from the middle: along the rim, in over the ridges, round the pin
OUT = [(62, 210), (63, 390), (63.25, 565), (63.5, 730), (64, 850)]
ROUND = Track((59.5, 0), (60, .14), (60.5, .46), (61.4, 1.22), (62.4, 1.98), (63, 2.36), (63.5, 2.68), (64, 3.06), (64.5, 3.46))          # turns round the pin; at the end the record turns as fast as a real one


def hop(b):
    if b < 39.6:
        return HOP(b)
    if b < 40.2:
        return kicked(b, LEAP, .05)
    if b < 47:
        return BACK(b)
    if b < 56.3:
        return RAIL51(b)
    return ((R0 - MIDST(b)) / PITCH - turn(b) - ROUND(b) * (b > 59.5)) * ss(b, 56.3, 56.5)


def rolled(b):
    if b < 39.66:
        return ROLL(b)
    return kicked(b, SNAP, .05) if b < 40.1 else ROLL2(b)


def rider(b):
    """Where the lens is: turn, metres to the side, metres over the axis, turns farther in."""
    a, X, Y, h = turn(b), SIDE(b) + 2.4 * swing(b) * SWING(b), UP(b), hop(b)
    if b > 59.5:
        a += ROUND(b)
    if b > 62.9:                                             # out, in one jump on every kick, and between them it goes on drifting
        Y = kicked(b, OUT, .09) + 60 * (b - 63) + 60 * max(b - 64, 0.)
    k = RAIL(b)
    if k > 0:
        i = math.floor(h - .5)
        g = h - .5 - i
        g = g * g * (3 - 2 * g)
        Y = Y * (1 - k) + k * (crest(b, a, i) * (1 - g) + crest(b, a, i + 1) * g + 5.5 + 1.5 * math.sin(b * TAU * 2) + (3. if 41 < b < 43 else 0.))
    p = LOOP(b)
    if 0 < p < TAU:
        r = 44.
        a += r * math.sin(p) / (TAU * 600)
        Y += r * (1 - math.cos(p))
    return a, X, Y, h


def eye(b):
    a, X, Y, h = rider(b)
    p = spot(a, X, Y, h)
    if Y < 60 or 56.4 < b < 60:
        V.clear(p, *_T_(b), force(b), lifts(b), 3.6 if 48 < b < 50 or 52 < b < 55.4 else 2.2)
    e = .012
    q0, q1 = spot(*rider(b - e)), spot(*rider(b + e))
    push = (q1 - 2 * spot(a, X, Y, h) + q0) / e ** 2         # metres / bar^2
    n = np.linalg.norm(push)
    push *= min(1., 22000 / max(n, 1.))
    A, low = AWAY(b), ss(Y, 50, 20)
    then = min(b + A / 220., 66.)
    f = unit(spot(ahead(a, A), X * KEEP(b), Y * (1 - .4 * low) + 3.5 * low, hop(then) if b < 39.6 else h) - p)
    up = np.array([0., 1., 0.])
    r = unit(np.cross(f, up))
    y, t = WHIP(b), TILT(b) + LOOP(b) * (0 < LOOP(b) < TAU)
    # turn about the upright, then nod, then lean
    fy = f * math.cos(y) + r * math.sin(y)
    ry = r * math.cos(y) - f * math.sin(y)
    uy = np.cross(ry, fy)
    f2 = fy * math.cos(t) + uy * math.sin(t)
    u2 = uy * math.cos(t) - fy * math.sin(t)
    w = 1 - ss(b, 31.5, 31.64) if b < 32 else ss(b, 38.1, 38.2) * (1 - ss(b, 38.76, 38.86)) if b < 40 else ss(b, 45.0, 45.12) * (1 - ss(b, 46.38, 46.5))
    if w > 0:                                                # eyes on the needle
        n = tip(b)
        z = 1 / np.linalg.norm(n[9:])
        o = (n[6:9] * 31. - n[9:] * 31.) * z * z if b < 32 else np.array([0., 17., 0.]) - n[9:] * 8.
        g = unit(n[:3] + o - p)
        f2 = unit(f2 * (1 - w) + g * w)
        u2 = unit(np.array([0., 1., 0.]) - f2 * f2[1])
    w = ss(b, 59.15, 59.9)
    if w > 0:                                                # eyes on the pin in the middle, and from above on the middle itself
        g = unit(np.array([0., 96. * (1 - ss(b, 61.8, 62.7)), 0.]) - p)
        z = Track((59.2, 0), (60, .16), (61, .30), (61.8, .24), (62.5, 0))(b)          # it stands a little to the side, so that one sees where one goes
        g = g * math.cos(z) + unit(np.cross(g, up)) * math.sin(z)
        f2 = unit(f2 * (1 - w) + g * w)
        u2 = unit(up - f2 * f2[1])
    if t < .8 and b < 59.2 and abs(math.sin(rolled(b))) < .9:             # leaning into the bend
        u2 = u2 + (push - f2 * (push @ f2)) * 1.6e-5 * (1 - abs(math.sin(rolled(b))))
        u2 = unit(u2 - f2 * (u2 @ f2))
    r2 = np.cross(f2, u2)
    c, s = math.cos(rolled(b)), math.sin(rolled(b))
    R = np.stack([r2 * c + u2 * s, u2 * c - r2 * s, f2])
    return Eye(p, R=R, fov=FOV(b) + 4.5 * beat(b, _K, 7.) * (b < 47 or b > 48), k=0.)


def _T_(b):
    return _T[part(b)], _T["G"]


def lifts(b):
    """How much higher every ridge stands just now (see groove._field): in the last flight every ridge is one band of the song, the deep ones outside, the high ones round the label."""
    E = np.zeros(64)
    k = ss(b, 55.95, 56.15) * (1 - ss(b, 62.4, 63.0))
    if k > 0:
        t, v = _T["bands"]
        j = min(max(int(np.searchsorted(t, b)) - 1, 0), len(t) - 2)
        g = min(1., max(0., (b - t[j]) / (t[j + 1] - t[j])))
        v = v[j] * (1 - g) + v[j + 1] * g
        n = np.arange(64) - 3.                               # the ridge outside of groove n
        E = k * (-.36 + .95 * np.interp(np.clip((n + .5) / 17.5, 0, 1) * 31, np.arange(32), v))
    if b > 62.9:
        E -= .55 * ss(b, 63.0, 63.8)
    return E


def bands_():
    """The 32 bands of the song at every moment of the last flight: up at once, down slowly."""
    from .show import track
    q = track("comedown")
    r = len(q.spectrum) / q.duration
    i0, i1 = int(55 * BAR_ * r), int(65 * BAR_ * r)
    v = np.array(q.spectrum[i0:i1], float)
    lo, hi = np.percentile(v, 25, axis=0), np.percentile(v, 97, axis=0)
    v = np.clip((v - lo) / (hi - lo + 1e-6), 0, 1.1)
    for i in range(1, len(v)):
        v[i] = np.maximum(v[i], v[i - 1] * .10 ** (4 / r))
    return (np.arange(i0, i1) + .5) / r / BAR_, .5 * v + .25 * np.roll(v, 1, 1) + .25 * np.roll(v, -1, 1)


# ================================================================ the needle
HITS = at(31, 0, 2, 4, 6, 7)


def sparks(b):
    """The diamond cuts: a spray of light from where it touches the walls."""
    rows = []
    for j in range(int((b - .22) * 96), int(b * 96) + 1):
        b0 = j / 96
        d = (b - b0) * BAR_
        N = tip(b0) if 38.05 < b0 < 38.95 or 44.95 < b0 < 46.6 else None
        if N is None or d <= 0:
            continue
        for m in range(1 + 2 * (since(b0, _C) < .06)):
            h = np.sin(np.array([12.9898, 78.233, 37.719, 4.581]) * (j * 3 + m + 1)) * 43758.5453
            h -= np.floor(h)
            s_ = 1 if h[0] > .5 else -1
            v = N[3:6] * s_ * (8 + 34 * h[1]) + N[6:9] * (26 + 60 * h[2]) + N[9:] * (70 + 130 * h[3])
            p = N[:3] + N[3:6] * s_ * 5.5 + N[6:9] * 5
            q = lambda t: p + v * t - np.array([0., 90., 0.]) * t * t
            e = math.exp(-d * 5)
            rows.append([*q(d), *q(max(0., d - .035)), *(np.array(WHITE) * e + np.array(GOLD) * (1 - e)), *GOLD, .30, 1.7 * math.exp(-d * 3.2)])
    return rows



def tip(b):
    """Where the needle stands: tip, right, up, way (12 numbers; the shorter these three, the bigger it is), or None."""
    z, lean = 1., 0.
    if b < 32.02:                                            # a notch on every hit, and with the chord it lands
        h, z = kicked(b, [(30, 120), (HITS[0], 96), (HITS[1], 76), (HITS[2], 56), (HITS[3], 38), (HITS[4], 20), (31.5, 0.)], .05), 2.4
        lean = kicked(b, [(30, .95), (HITS[0], .80), (HITS[1], .66), (HITS[2], .53), (HITS[3], .41), (HITS[4], .31), (31.5, .16)], .06)          # its arm hangs down out of the sky and comes to lie
        a, d = turn(b), -kicked(b, [(30, 190), (HITS[0], 150), (HITS[1], 128), (HITS[2], 108), (HITS[3], 90), (HITS[4], 76), (31.5, 64.)], .05)          # and nearer, and bigger
    elif 38 < b < 39:
        h = 1.5 * math.sin(b * TAU * 4)
        a, d = turn(b), -Track((38, 64), (38.25, 46), (38.5, 40), (38.72, 27), (38.9, 24), (39, 60))(b)
    elif 43.05 < b < 44.25:                                  # in the loop: there it hangs over us, as long as a street
        p = spot(ahead(a := turn(b), 105.), 0., Track((43.05, 460), (43.4, 262), (43.8, 250), (44.25, 560))(b), hop(b))
        f = unit((spot(ahead(a, 111.), 0., 0., hop(b)) - spot(ahead(a, 105.), 0., 0., hop(b))) * np.array([1., 0., 1.]))
        r = unit(np.cross(f, [0., 1., 0.]))
        return np.concatenate([p, r / 2.6, np.cross(r, f) / 2.6, f / 2.6])
    elif 44.88 < b < 46.7:
        h = 1.5 * math.sin(b * TAU * 4)
        a, d = turn(b), -Track((44.88, 110), (45.1, 66), (45.4, 54), (45.75, 60), (46.12, 38), (46.38, 25), (46.55, 27), (47, 60))(b)
    elif b > 62.9:
        z = 2.2                                              # its size
        up_, off = kicked(b, [(62, 0.), (64, 120.)], .22) if b >= 64 else 0., 190 * ss(b, 64.08, 64.6)
        A = (turn(b) + ROUND(b) + 82 / 360 + .05 * ss(b, 64.06, 64.5)) * TAU
        o, f = np.array([math.cos(A), 0., -math.sin(A)]), np.array([math.sin(A), 0., math.cos(A)])
        return np.concatenate([o * (352 + off) + np.array([0., 14 + up_, 0.]), np.cross(f, [0., 1., 0.]) / z, np.array([0., 1., 0.]) / z, f / z])
    else:
        return None
    p = spot(ahead(a, d), 0., h - 3., hop(b) if b > 32 else 0.)
    q = spot(ahead(a, d + 6.), 0., h - 3., hop(b) if b > 32 else 0.)
    f = unit((q - p) * np.array([1., .3, 1.]))
    r = unit(np.cross(f, [0., 1., 0.]))
    if lean:
        f = f * math.cos(lean) - np.cross(r, f) * math.sin(lean)
    return np.concatenate([p, r / z, np.cross(r, f) / z, f / z])


# ================================================================ the light
def mix(a, b, t):
    return tuple(np.asarray(a, float) * (1 - t) + np.asarray(b, float) * t)


def look_(b):
    """L of groove.ride, and the sky."""
    L = np.zeros((11, 4))
    L[10, :3] = GOLD
    green = b < 32 or 47 <= b < 48
    if green:
        A = B = C = H = P = GREEN
    elif b < 40:
        A, B, C, H, P = CYAN, PINK, VIOLET, GOLD, WHITE
    elif b < 47:
        A, B, C, H, P = VIOLET, GOLD, (.30, .02, .60), CYAN, CYAN
    elif b < 55.5:
        A, B, C, H, P = CYAN, PINK, VIOLET, GOLD, WHITE
    else:
        A, B, C, H, P = CYAN, PINK, VIOLET, GOLD, WHITE
    L[0, :3], L[1, :3], L[2, :3], L[3, :3], L[4, :3] = A, B, C, H, P
    L[3, 3] = 1.7 if UP(b) < 40 else 1.15
    L[0, 3] = 9. if 48 <= b < 50.1 or 51.9 < b < 55.5 else 0.
    L[2, 3] = 22. if b < 48 else 36.                         # nearer than this a hoop of light fades, or it would flash
    L[5] = .86, .17, .45, float(green)
    L[6] = .0095, .8, .34, .55
    if 40 <= b < 47:
        L[5, :2] = 1.06, .25
    elif 48 <= b < 55.5:                                     # the second drop
        L[5, :2] = 1.20, .28
    L[7] = 4.6, .30, float(48 <= b < 55.75), 1.0
    high = ss(UP(b), 46, 90) if b > 32 else 0.
    L[6, 0] = .0095 - .0062 * high - .0014 * ss(UP(b), 90, 150)
    L[5, 0] += .30 * ss(UP(b), 70, 150)                      # from high up the lines carry the picture: brighter
    L[5, 1] += .13 * ss(UP(b), 70, 150)
    if b > 55.5:
        L[4, 3] = 6. * b                                     # rings that climb the pin
        out_ = ss(rider(b)[2], 230, 480) if b > 62.4 else 0.
        k = 1 - ss(b, 62.9, 63.4)                            # the whole land is lit in the last flight
        L[5, :2] = L[5, 0] + .38 * k, L[5, 1] + .12 * k
        L[6, 0] *= 1 - .55 * ss(UP(b), 120, 330)
        L[8] = .75 * out_, (turn(b) + ROUND(b) * (b > 59.5)) * TAU + (3.84 if b > 59.5 else .9), .55 + .6 * beat(b, _K, 6.), -1.2 * (min(b, 63.) - 56)
    if b > 62.4:
        L[6, 0] *= min(1., 230 / rider(b)[2])
        L[6, 2:] *= 1 - .8 * ss(b, 63., 63.7)                # and the beats in it fade: rings remain
    if b >= 63.25:
        L[9, 3], L[1, 3] = 1., (b - 63) * 7.                 # the record as one knows it, and rings of sound that leave it
        L[5, :2] = 1.5, .42
    if b >= 64:
        d = b - 64
        L[9] = 40 + 2600 * d, 60 + 120 * d, 1.5 * math.exp(-d * 5.), 1.
    n = 2                                                    # a dark night; two thin ribbons answer the hits and are gone again
    w = ss(b, 59.2, 59.8) * (1 - ss(b, 62.5, 62.9)) if b > 50 else 1.25 * ss(b, 43.02, 43.22) * (1 - ss(b, 43.92, 44.12))          # round the tower, and at the top of the loop
    S = np.zeros((n + 3 + 5 * (w > 0), 6))
    S[0] = .014, .004, .054, 1., .45, 0
    S[1] = .8, .30, 1.0, .030, .005, .080                    # the glow at the end, the haze over the horizon
    e = max(beat(b, _C, 7.), .55 * beat(b, _K, 9.))
    for i in range(n):
        S[2 + i, 0] = .42 + .20 * i + .07 * math.sin(b * TAU * .25 + i * 2.)
        S[2 + i, 1] = .030
        S[2 + i, 2:5] = (B, A)[i]
        S[2 + i, 5] = .75 * e
    if w > 0:                                                # rings of light climb into the sky, one step on every beat
        x = b * 4
        x = math.floor(x) + out(x - math.floor(x), 0., .7)
        for i in range(5):
            y = ((i + x * .5) % 5) / 5
            S[4 + i, 0], S[4 + i, 1] = .10 + .88 * y, .012 + .040 * y
            S[4 + i, 2:5] = (A, B)[int(i + x * .5 - y * 5 + .5) // 5 % 2 ^ i % 2]
            S[4 + i, 5] = w * (.30 + .75 * beat(b, _K, 6.) + .25 * (b < 50)) * math.sin(PI * min(1., .08 + y * .92)) ** .5
    if green:
        S[0, :3] = .0, .006, .0035
        S[1] = .06, 1., .50, .0, .008, .005
        S[2:2 + n, 5] = .10 * e
        L[6, 0] = .0075
        L[4, 3] = ss(UP(b), 22, 55) * (1. if b < 32 else .45)          # from above the ridges are the lines
    return L, S


def pulses(b):
    """Light that runs ahead on the kicks: metres ahead, breadth, gain."""
    P = np.zeros((3, 3))
    h = [v for v in KICKS if b - .5 < v <= b + 1e-6][-3:]
    for i, v in enumerate(h):
        d = b - v
        P[i] = 30 + d * 900., 7 + 60 * d, .85 * math.exp(-d * 5)
    if 31.5 <= b < 32:                                       # the needle has landed: light runs both ways along the grooves
        d = b - 31.5
        P[0] = -60 + d * 1100., 9 + 40 * d, 2.2 * math.exp(-d * 4)
        P[1] = -60 - d * 1100., 9 + 40 * d, 2.2 * math.exp(-d * 4)
        P[2] = 0.
    return P


_TWIST = np.interp(_B, [30, 48, 50, 54, 55.5, 60], [42., 42., 42., 42., 70., 70.])
_SCREW = np.cumsum(_TWIST * np.gradient(_TH)) * TAU


def force(b):
    """How strong the song is in the walls: see groove._field."""
    q = np.array([1., 3.6, 2.0, 1.7, .7, .6, 1.6, 42., 1., 0., 0., 0., 0., 0., 0., 0., 0., 92.])
    q[17] = 92. + 420. * ss(b, 56.2, 57.2) * (1 - ss(b, 62.55, 63.0))         # a tower: one sees from afar where the ride goes
    q[7], q[11], q[12] = np.interp(b, _B, _TWIST), turn(b), np.interp(b, _B, _SCREW)
    q[10] = ss(b, 47.0, 47.5) * (1 - ss(b, 55.75, 55.8))
    if b > 63:
        q[0] = 1 - ss(b, 63.05, 63.85)
        q[8] = 1 - ss(b, 63.0, 63.6)
        q[1:6] *= 1 - ss(b, 63.0, 63.6)
    q[15], q[16] = 4.2 * ss(b, 59.2, 59.6) * (1 - ss(b, 62.7, 63.2)) * (.45 + .55 * beat(b, _K, 5.)), b * TAU * 6
    q[13], q[14] = 2.1 * ss(b, 51.9, 52.3) * (1 - ss(b, 53.7, 54.)), -b * TAU * 1.5
    return q


def paint(s, b, i):
    T, G = table(s, b)
    C, M = Q.canvas()
    e = eye(b)
    L, S = look_(b)
    f = V.W / 2 / math.tan(math.radians(e.fov))
    S[-1, :3] = unit(spot(ahead(rider(b)[0], 260.), 0., 34., hop(b)) - e.p)          # it glows where the groove goes
    S[-1, 3] = (.30 + .42 * beat(b, _K, 8.)) * (1 - .75 * L[5, 3]) * (1 - .85 * ss(UP(b), 45, 130)) * (1 - .85 * ss(b, 43.1, 43.22) * (1 - ss(b, 44.05, 44.2)))
    cam = np.array([*e.p, *e.R.ravel(), f, V.W * e.cx, V.H * e.cy], float)
    Z = F.depth()
    high = max(e.p[1] - 80., 0.)
    V.ride(C, M, Z, cam, T, G, force(b), lifts(b), S, L, pulses(b), 420. + 4 * high, 120)
    N = tip(b)
    if N is not None:
        V.needle(C, M, Z, cam, N, L, S, np.array([1. + 1.1 * (43 < b < 44.3), L[5, 3], 1.1 + .8 * beat(b, _K, 8.), 1.0, .95, 1.05, .9, float(b < 32), b * 9.]), 3000. if b < 32 else 900. + 4 * high)
    if 38 < b < 39.1 or 45 < b < 46.8:
        Q.wires(sparks(b), e, 1.6, 1., 6.)
    C[~np.isfinite(C)] = 0.


def needle_ride(s, b0, b1):
    """Any stretch of the journey, on its own."""
    Q.show(s, b0, b1, lambda b, i: paint(s, b, i), expo=1.)


def comedown_trip(s):
    needle_ride(s, s.b0 - .01, s.b1)
