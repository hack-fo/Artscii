"""One steady flight without a cut. From the lighthouse a light goes out over Tórshavn, which the machine draws in green, and where it has been everything is real. The lens only glides (fpv/way3.py lays its way);
what dances is the town: on every blow the light goes a step further, the houses rise with the bass, and in the second drop the town closes over us like a book."""
import math
from pathlib import Path

import numpy as np
from numba import njit, prange                                # noqa: F401

from . import clips_ctrip as Q, looks
from .clips_ctrip import CY, GO, PK, TAU, VI, WIRES, X, arr, beats, closer, dying, moment, packed, raining, show, since, taken
from .ctrip_fx import _ray, _ss
from .drone import Eye, F, basis, lin, smooth, unit
from .ears import ears
from .kernels import JIT_OPTS
from .score import lerp

LAMPM = Q.X.LAMPM
_W = np.load(Path(__file__).resolve().parents[2] / "common" / "xmas" / "heard" / "flight_steady.npz")
WAY = {k: _W[k] for k in _W.files}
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


def way(b, name):
    """The lens at bar b, off the line that was laid for it."""
    t, v = WAY["t"], WAY[name]
    x = (b - t[0]) * 256.
    i = min(max(int(x), 0), len(t) - 2)
    return v[i] + (v[i + 1] - v[i]) * (x - i)


def ease(u):
    u = min(1., max(0., u))
    return u * u * u * (u * (6 * u - 15) + 10)


def climbed(b, hits, values, soft=.05):
    """From one value to the next on every blow, and there it stays. values: one more than hits."""
    a, j = since(b, hits)
    return values[0] if j < 0 else lerp(values[j], values[min(j + 1, len(values) - 1)], 1 - math.exp(-a / soft))


SEA_ = np.array((387., 0., 76.))                               # the foot of the lighthouse
MIDDLE = np.array((-10., 0., -40.))
_far = lambda b: float(np.linalg.norm((way(b, "p") - SEA_)[[0, 2]]))
GOING = [15., 21., 24., 27., 62.] + [_far(b) + 120 for b in CHORDS[5:] + [60.]]
LEFT = [150., 134, 118, 102, 88, 76, 64, 54, 44]
CALLED = [44.] + [44 + 11 * (k + 1) for k in range(12)]
RIFF_ = [b + v / 16 for b in (72, 74, 76) for v in RIFF]


def reach(b, E):
    """Where the light comes from, how far it has gone (metres), and whether it brings the real town (1) or takes it away (-1)."""
    if b < 56:                                                 # every tick a little more
        T = [55 + v / 16 for v in (0, 2, 4, 6, 8)]
        n = sum(1 - math.exp(-max(0., b - t) / .02) for t in T)
        return SKANSIN + (0, 4.2, 0), 1.5 + 3.4 * n + 4. * dying(b, T, 14.) + 9. * E("voice", b) * (b > 55.6), 1
    if b < 60:                                                 # the light goes ahead of us, a step on every chord
        return SEA_, climbed(b, CHORDS, GOING), 1
    if b < 61:                                                 # and comes back to the church
        return CHURCH, climbed(b, TOMS, LEFT), 1
    if b < 63.5:                                               # she is called: with every call another ring of houses
        return CHURCH, climbed(b, CALLS, CALLED), 1
    if b < 64:
        return CHURCH, lerp(CALLED[-1], 14., ease(lin(b, 63.5, 63.75))) + 8. * E("voice", b), 1
    if b < 64.8:
        return CHURCH, 14. + 2700. * lin(b, 64, 64.8) ** 1.7, 1
    if b < 67.4:
        return CHURCH, FAR, 1
    if b < 68:                                                 # the siren: it draws the light back in
        return HARBOUR, lerp(500., 16., 1 - (1 - lin(b, 67.4, 67.85)) ** 2), 1
    if b < 68.6:
        return HARBOUR, 16. + 2600. * lin(b, 68, 68.6) ** 1.7, 1
    if b < 74:
        return MIDDLE, FAR, 1
    if b < 76:                                                 # the riff the second time: the machine sees it
        return MIDDLE, 2600. * lin(b, 74, 74.7) ** 1.7, -1
    if b < 76.7:
        return MIDDLE, 2600. * lin(b, 76, 76.7) ** 1.7, 1
    if b < 77.4:
        return MIDDLE, FAR, 1
    if b < 80:
        return MIDDLE, lerp(900., 0., ease(lin(b, 77.4, 78.25))), 1
    if b < 80.9:
        return MIDDLE, 2700. * lin(b, 80, 80.9) ** 1.7, 1
    if b < 87:
        return MIDDLE, FAR, 1
    k = climbed(b, beats(87, 88) + [88.], [1500., 900., 520., 280., 130., 0.], .06)
    return np.array((0., 0., -20.)), max(0., k), 1


HARBOUR, OLD = np.array((78., 0., 74.)), np.array((58., 0., 30.))


@njit(**JIT_OPTS)
def k_wave(a, m, z, a2, m2, cam, P, R, side, tall, rim, col, w0, sky, bd, lev, ls):
    """a: the machine's town, a2: the real one. Whatever lies within R metres of P, measured along the ground however it may be folded, is real (side -1: whatever does not), and at the edge there is a seam of light."""
    H, W = m.shape
    foc, fold, th, Q0 = cam[12], bd[0] > 1.5, bd[7], bd[6]
    s0, cs, sn = bd[5], math.cos(bd[7]), math.sin(bd[7])
    for y in range(H):
        for x in range(W):
            d = z[y, x]
            if d > 20000.:
                for c in range(3):
                    a[y, x, c] = a[y, x, c] * (1 - sky) + a2[y, x, c] * sky
                continue
            dx, dy, dz = _ray(x, y, cam)
            px, py, pz = cam[0] + dx * d, cam[1] + dy * d, cam[2] + dz * d
            if fold:                                           # back on the flat map (the land folds towards the north)
                u, v = (bd[2] - pz) - s0, Q0 - py
                hy, o = (py, u) if u <= 0 else (1e9, u)
                X_, Y_ = u - Q0 * sn, py - Q0 + Q0 * cs
                s, h = X_ * cs + Y_ * sn, -X_ * sn + Y_ * cs
                if s >= 0 and abs(h) < abs(hy):
                    hy, o = h, th * Q0 + s
                q = math.atan2(u, v)
                if q < 0:
                    q += 6.2831853
                if q <= th:
                    h = Q0 - math.sqrt(u * u + v * v)
                    if abs(h) < abs(hy):
                        hy, o = h, q * Q0
                pz, py = bd[2] - s0 - o, hy
            qx, qy, qz = px - P[0], (py - P[1]) * tall, pz - P[2]
            r = math.sqrt(qx * qx + qy * qy + qz * qz)
            w = max(w0, 2.2 * d / foc)
            if (r < R) == (side > 0):
                a[y, x, 0], a[y, x, 1], a[y, x, 2] = a2[y, x, 0], a2[y, x, 1], a2[y, x, 2]
                m[y, x] = m2[y, x]
            e = (r - R) / w
            if d < 3000. and abs(e) < 4.:
                g = rim * math.exp(-e * e) + rim * .22 * math.exp(-abs(e))
                a[y, x, 0] += col[0] * g
                a[y, x, 1] += col[1] * g
                a[y, x, 2] += col[2] * g


# ---------------------------------------------------------------- the book
SHUT, BIG = (80., 83.5), 130.                                  # from when to when it closes; how wide its back is (metres)
NOFOLD = np.zeros(14, np.float32)
F.lib.set_level.argtypes = [F.F, F.FP, F.I, F.F]


def folded(b):
    """How far the book is closed, 0 to 1."""
    u = lin(b, *SHUT)
    return u * u * (3 - 2 * u) * .35 + ease(u) * .65


def bend(b):
    u = folded(b)
    if b < SHUT[0]:
        t, j = since(b, WAVES)                                 # on the ones a wave runs through the ground
        if j < 0 or t > .6:
            return None
        p = {64: CHURCH, 68: HARBOUR}.get(int(WAVES[j]), MIDDLE)
        return (0., p[0], p[2], 0., -1., 1e9, 1e9, 4.2, 6. * math.exp(-t * 5.), 12 + 420 * t, 30., 0., .02, 0.)
    F.lib.set_level(min(1., u * 1.6), F.fp(WAY["level"]), len(WAY["level"]), 50.)
    return (2., 0., 0., 0., -1., -float(WAY["fold"][0]), BIG, math.pi * u, 0., 0., 40., 0., .02, 0.)


WAVES = [64., 65., 66., 67., 68., 69., 70., 80.]


VIO, ROSE, BLUE = (.62, .45, 1.), (1., .30, .62), (.25, .55, 1.)
PLACES = [((74., 22., 66.), ROSE, 1.0, 60.), ((34., 24., 4.), VIO, 1.0, 60.), ((112., 16., -28.), BLUE, .9, 60.), ((-52., 16., -34.), VIO, .9, 60.), ((-77., 58., -96.), VIO, 1.1, 60.), ((-186., 16., -40.), ROSE, .9, 70.), ((-150., 14., 40.), BLUE, .9, 60.)]


def computer_flight(s):
    E = ears(s)
    cool, glow = arr(Q.COOL), np.asarray(s.look.glow, float)
    beat_ = lambda b, fall: dying(b, HITS, fall)

    def eye(b):
        p, f = way(b, "p"), unit(way(b, "f"))
        e = Eye(p, R=basis(f, -float(way(b, "roll")), np.array((0., 1., 0.)) - f * f[1]), fov=float(way(b, "fov")), k=.25)
        e.cy = float(way(b, "cy"))
        return e

    def rings(b):
        """What runs over the land: on the riff from the water up through the town, in the book from here to there and back overhead."""
        if 68.6 <= b < 71.9:                                   # over the water, from the old town to us
            return Q.ring(b, beats(68.5, 72, .5), OLD, CY if int(b * 2) % 2 else PK, .9, 560., 5., 3.0)
        if 72 <= b < 78:
            return Q.ring(b, RIFF_, MIDDLE, PK, .9, 300., 7., 4.2)
        if 80.9 <= b < 87:
            return Q.ring(b, beats(81, 87, 1.), (0., 0., 420.), CY if int(b) % 2 else PK, 1.0, 1150., 10., 1.0)
        return {}

    def look(b):
        o = dict(LAMP=1.8 + .8 * beat_(b, 9.), WIN=6.5 + 5. * beat_(b, 9.), FLOOD=.9, EQ=1.)
        if b >= 56:                                            # from up here the houses keep their colours, and the lamps do not drown the ground
            w = smooth(lin(b, 56, 57))
            o |= dict(LAMP=lerp(1.8, 1.2, w) + .8 * beat_(b, 9.), CALM=lerp(1., .35, w), MC=tuple(np.array((.20, .24, .46)) * (1 + .9 * w)), A=tuple(np.array((.065, .085, .20)) * (1 + .5 * w)))
        if b >= 80:
            o |= dict(LAMP=lerp(1.2, 3., folded(b)) + 1.2 * beat_(b, 9.), CALM=lerp(.35, .85, folded(b)))
        return o | rings(b)

    def wlook(b):
        p = way(b, "p")
        o = dict(WTH=2.3 if not 74 <= b < 76.7 else 1.5, WFAR=.62 if not 74 <= b < 76.7 else .42, WIN=3. + 5. * beat_(b, 8.), WX=p[0], WZ=p[2], WBAND=-1., NOGRID=1., EQ=1.)
        if b < 56.3:                                           # the machine wakes: on every tick it sees further
            T = [55 + v / 16 for v in (0, 2, 4, 6, 8, 10)]
            o |= dict(WX=SKANSIN[0], WZ=SKANSIN[2], WBAND=16 + 60 * Q.notch(b, T, .03) + 700 * smooth(lin(b, 55.7, 56.05)) + 9000 * lin(b, 56.05, 56.3) ** 2)
        if b >= 56:                                            # over both towns the same night
            w = smooth(lin(b, 56, 57)) * (1 - smooth(lin(b, 88., 88.6)))
            o |= dict(Z=tuple(1.2 * glow * w), H=tuple(2. * glow * w + (0, .006 * (1 - w), .006 * (1 - w))))
        if b >= 88:                                            # and in the end it closes its eyes
            o |= dict(WX=0., WZ=-20., WBAND=1. + 950. * (1 - lin(b, 88.12, 89.05)))
        return o | rings(b)

    def dance(b):
        """How the houses rise."""
        if 72 <= b < 77.4:
            return Q.stretched(b, RIFF_, 1.1, 6., rest=.3)
        if 64 <= b < 72 or 80 <= b < 87:
            return Q.stretched(b, HITS, .5, 9., rest=.3)
        return Q.grown(np.ones(26))
    rainy = raining(s, gain=lambda b: .8 * smooth(lin(b, 78., 78.4)) * (1 - smooth(lin(b, 79.5, 80.))), dens=.5, speed=14.)

    def lamps(b):
        """A light that goes before us, and the drums play on it."""
        if b < 57:
            loud = .5 + .8 * E("bass", b) + beat_(b, 8.)
            out = [[*(SKANSIN + (0, 4.2, 0)), *(np.asarray((.62, .45, 1.)) * (.35 + .8 * loud) * (.35 + .65 * min(1., reach(b, E)[1] / 60.)) * (1 - smooth(lin(b, 56.6, 57.)))), 26. + 60. * loud, 0]]
            if b < 56:
                return out
        else:
            out = []
        on = .75 + .7 * E("bass", b) + .9 * beat_(b, 8.)
        out += [[*q, *(np.asarray(c) * on * g), r, 0] for q, c, g, r in PLACES]      # lamps that stand in the town
        w = float(np.interp(b, (56.3, 57., 65.4, 66.2, 71.3, 72.2, 75., 76.), (0, 1, 1, 0, 0, .35, .5, 0)))     # and one that goes before us; not over the water: there one would see it hang
        if w > 0:
            p, f = way(b, "p"), way(b, "f")
            q = p + f * 70.
            out.append([q[0], max(14., q[1] - 14.), q[2], *(np.asarray((.62, .45, 1.)) * on * w), 110., 0])
        return out

    def draw(b, i):
        e, (P, R, side) = eye(b), reach(b, E)
        bd = bend(b)
        o = dict(bend=bd, reflect=bd is None or bd[0] < .5, spec=dance(b))
        a2 = None
        real, wire = (R > 0, R < 2500.) if side > 0 else (R < 2500., R > 0)
        if real:
            k = dict(prev=eye(b - .012)) if not wire else {}
            a, m, z = taken(moment(s, b, i, e, "disco", look=look(b), lights=lamps(b), **o, **k))
            X.k_vivid(a, 1.45, cool, 1.1)
            if not wire:
                a *= 1.8 / 2.0
                return
            a2, m2 = a * (1.8 / 2.0), m.copy()
        a, m, z = taken(moment(s, b, i, e, "wire", look=wlook(b), **o))
        if 78 <= b < 80:
            rainy(b, i)
        if b > 88.5:
            a *= 1 - .97 * smooth(lin(b, 88.6, 89.08)) ** 2
        if a2 is not None:
            up = smooth(lin(R, 500., 2400.))
            k_wave(a, m, z, a2, m2, packed(e), arr(P), R, side, 1. if b < 56 else 0., .55 + .5 * beat_(b, 9.), arr(CY if 72 <= b < 80 else PK), .35, up if side > 0 else 1 - up, NOFOLD if bd is None else arr(bd), arr(WAY["level"]), 50.)
    show(s, s.b0 - .01, s.b1, draw, expo=2.0)
    Q.bang(s, 64., 1.)
    Q.bang(s, 80., 1.)
    Q.bang(s, 88., .6)


looks.WORLDS[("computer", "flight")] = Q.machine
