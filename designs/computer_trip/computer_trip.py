""""Fuck My Computer" without words: inside the machine (trip). Every sound has something in the picture that does it: the ball is the drums and the bass, the houses are the notes, the windows are the voice."""
import math

import numpy as np

from . import wire_fx as X
from . import drone as D
from .air import CHURCH, orbit, path
from .demo import bars, coppers, vivid
from .drone import Eye, Sky, fr, lin, smooth, surge
from .ears import ears
from .flights import at, bang, closer, pumped
from .score import lerp
from .wire import BL, COOL, CY, FLAT, GO, GREEN, KICKS2, LI, OR, PK, SPOT, VI, WIRES, arr, bars_of, beats, burst, canvas, dying, fly, moment, notch, orb, packed, raining, ring, s_gates, s_world, show, since, streets, stretched, taken, wires

PI, TAU = math.pi, 2 * math.pi
F, L = D.F, D.lib
# how hard the drums hit the camera (see engine/xmas/punch.py)
PUNCH = dict(computer_trip=dict(power=.85, angles=.28, space=.0, seed=4, spans=[(54, 56, .35, 0., 0.), (60, 63.6, .8, .15, 0.), (63.6, 64, 0., 0., 0.), (70.75, 72, .8, .1, 0.), (78, 80, .4, 0., 0.), (86, 90, .7, .12, 0.)]))


def hammer(hits, high, grip=.40, grow=.8, wait=.25):
    """The ball as a hammer: at the bottom on every one of these hits (bars); then it is torn up, hangs, and comes down with all its weight. high: metres when there is a beat between two hits."""
    h = np.asarray(hits, float)

    def f(b):
        j = int(np.searchsorted(h, b + 1e-6)) - 1
        if j < 0:
            T, u, up = wait, max(0., 1 - (h[0] - b) / wait), 1.
        else:
            T = h[j + 1] - h[j] if j + 1 < len(h) else .25
            u = min(1., (b - h[j]) / T)
            up = 1 - (1 - min(1., u / (1 - grip))) ** 2.4
            if j + 1 >= len(h):
                return high * up
        down = 1 - max(0., (u - (1 - grip)) / grip) ** 2.6
        return high * min(1.3, T / .25) ** grow * up * down
    return f


def leap(b, hits, spot, high=15., speed=300., width=24., fall=3., on=None):
    """Every house the ring reaches jumps. For bend=; on: the fourteen numbers of a bend that is there already."""
    a, _ = since(b, hits)
    o = list(on or (0., spot[0], spot[2], 0., -1., 0., 1e9, 4.2, 0., 0., 40., 0., .02, 0.))
    o[8], o[9], o[10] = (high * math.exp(-a * fall) if a < 2 else 0.), 6 + speed * a, width
    return tuple(o)


def dyed(s, eye, pal=(CY, BL, VI, PK, VI, BL), scale=.022, speed=5., gain=1.5, sky=.6):
    """For wover=: the lines of the wire take their colours from a plasma that flows over the town."""
    q = arr(pal)

    def over(b, i):
        X.k_dye(F.light(), F.material(), F.depth(), packed(eye(b)), q, scale, surge(b, .9) * speed, gain, sky, -1., 1., 0., 0.)
    return over


R0 = 6.5


def hung(b, t):
    """Where the ball hangs before it falls, and falls: it is down at bar t."""
    u = lin(b, t - .085, t) ** 2.
    top, foot = SPOT + (0, 24., -2.), SPOT + (0, R0, 0)
    return top + (foot - top) * u + np.array([0, .3 * math.sin(b * 9.), 0]) * (1 - u)


def shore(b0, b1, a=(.0, -.12), r=(24., 27.), y=(7., 10.), aim=(40., 9., 70.), fov=(46., 48.)):
    """Low over the water, the ball in front, and behind it the old houses."""
    return orbit(b0, b1, aim, r, y, *a, fov=fov, k=.7)


def watched(b, t):
    """The lens goes down with it, and opens."""
    e = shore(t, t + 1.86)(t)
    u = lin(b, t - .085, t) ** 1.2
    return Eye(e.p, to=hung(b, t) * (1 - u) + np.array([40., 9., 70.]) * u, fov=lerp(25., 46., u ** 2), k=.7)


def s_ticks(s, b0, b1):
    E = ears(s)
    tick = at(55, 0, 2, 4, 6, 8, 10)
    says = [55.625, 55.735, 55.85]
    order = [(1, 2), (0, 0), (0, 4), (1, 1), (1, 3), (0, 2), (0, 6), (1, 0), (1, 4), (0, 1), (0, 5), (0, 3), (0, 7)]        # parallels (1) and meridians (0), one after the other
    drawn = [1, 3, 5, 7, 9, 13]

    def draw(b, i):
        canvas((0., .010, .007), (0., .004, .003))
        e = watched(b, 56.)
        v = E("voice", b) if b > 55.6 else 0.
        a, j = since(b, tick)
        r = R0 * (1 + .14 * v + .14 * dying(b, says, 14.) + .05 * math.exp(-a * 20))
        n = drawn[min(j, 5)] if j >= 0 else 0
        new = drawn[min(j - 1, 5)] if j > 0 else 0
        whole = orb(hung(b, 56.), r, .05 * (b - 55) + .02 * notch(b, tick), glow=1.)
        m = 56                                               # pieces to a line
        for k, (kind, no) in enumerate(order[:n]):
            c = (8 + no if kind else no) * m
            hot = 2.6 * math.exp(-a * 22) if k >= new else 0.
            q = whole[c:c + m].copy()
            if k >= new and j < 6:                           # it runs round while it is drawn
                q = q[:max(2, int(m * min(1., a / .055)))]
            wires(q, e, 3., 1. + hot + 1.1 * v)
    show(s, b0, b1, draw, expo=1.5)


# ==================================================================== 56-57.86: it hits, and there is a town. Chords, struck six times a bar: the ball strikes them, and the houses jump
def s_struck(s, b0, b1):
    E = ears(s)
    H = bars_of(b0, b1, 0, 3, 6, 9, 12, 14)
    up = hammer(H, 17., grip=.45)
    clap = beats(b0 + .25, b1)
    return fly(s, b0, b1, pumped(shore(56, 57.86, r=(25., 21.)), closer(s, H, .05, .09)), wire=True, ball=dict(at=lambda b: SPOT + (0, R0 + up(b), 0), r=R0, flat=lambda b: .30 * dying(b, H, 45.), glow=lambda b: 1.5 + 1.6 * dying(b, H, 14.)),
               spec=lambda b, i: stretched(b, H, 2.6, 7.),
               wbangs=[(56.0, (37, 24, 30), "chrys", 46, (0, 1), dict(n=200, power=2.0, rise=False)), (56.0, (4, 30, 6), "peony", 34, (1, 2), dict(n=120, power=1.6, rise=False)), (56.03, (78, 34, 10), "peony", 34, (2, 0), dict(n=120, power=1.6, rise=False))],
               wlook=lambda b, i: dict(EQ=1., WX=SPOT[0], WZ=SPOT[2], WTH=2.2, WFAR=.34, WIN=8. * E("voice", b) + 1.5 * dying(b, clap, 14.), WBAND=2 + 560 * max(0., b - 56) ** 1.15, RISE=max(.002, 1.25 * lin(b, 56.03, 56.3))) | ring(b, H, SPOT, (.05, .75, .48), .8, 260., 4., 3.))


# ==================================================================== 60-63.63: toms; then the voice, on every beat and higher every time: the houses grow, floor by floor, and the ball climbs them
CALLS = beats(61, 63.1) + [63.16, 63.28, 63.41]
LANE = [(20.5, 7.9), (20.1, .9), (20.3, -5.9), (20.4, -12.7), (19.4, -20.1), (17.5, -26.8), (14.7, -33.4), (11.6, -39.7), (8.4, -46.), (6.5, -53.), (7.6, -59.6), (13.2, -66.6), (19.8, -72.8)]       # the middle of the old street, from the south to the north


def lane():
    """The middle of the old street: metres from its south end -> place."""
    P = np.array(LANE)
    d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    x, z = D.Spline(d, P[:, 0]), D.Spline(d, P[:, 1])
    return lambda q: np.array([float(x(q)[0]), 0., float(z(q)[0])])


HOUSES5 = 5
ONES = np.ones(16, np.float32)


def s_stairs(s, b0, b1):
    E = ears(s)
    n, W_, H_ = HOUSES5, D.PAGE.w, D.PAGE.h
    toms = at(60, 0, 3, 6, 8, 10, 11, 12, 14)
    T = np.array(toms + CALLS)
    who = [2, 0, 3, 1, 4, 3, 1, 0] + [1, 2, 3, 4, 3, 2, 1, 0, 1, 2, 3, 4]
    fl, low = .082 * H_, 4.0
    roof, half = W_ / n * .44 * .95, .5 * W_ / n
    eighth = beats(60, b1, .125)

    def levels(b, last=99):
        """How many floors every house has at bar b (last: only as many of the landings count)."""
        o = np.full(n, low)
        for k, t in enumerate(T[:last]):
            a = b - t
            if a < 0:
                break
            j, c = who[k], k - len(toms) + 1
            if c <= 0:                                       # a tom: it dips under the ball, leaps up and comes back
                o[j] += 1.9 * (1 - math.exp(-a * 45)) * math.exp(-a * 7) - .5 * math.exp(-a * 60)
            else:                                            # a call: it stays up, higher than all before
                goal = 4.6 + 1.05 * c
                e = 1 - math.exp(-a * 26) * math.cos(a * 34)
                o = np.where(np.arange(n) == j, o + (goal - o) * e, np.maximum(o, o + (np.maximum(o, goal - 3.4) - o) * min(1., a * 6)))
        return o

    def top_(b):                                             # the roof ridge the lens follows
        c = notch(b, CALLS, .10)
        return 1.05 * c - .3 if c > 0 else 0.
    look_ = lambda b: float(np.mean([top_(b + v) for v in (-.10, -.05, 0., .05)]))
    size = lambda b: lerp(1., .60, smooth(lin(b, 61., 63.5)))

    def ball(b):
        k = int(np.searchsorted(T, b + 1e-6)) - 1
        t0, t1 = T[k], T[k + 1] if k + 1 < len(T) else 63.75
        u = (b - t0) / (t1 - t0)
        j0, j1 = who[k], who[(k + 1) % len(who)] if k + 1 < len(T) else who[k]
        y0, y1 = levels(b)[j0], levels(t1 - 1e-4, k + 1)[j1] if k + 1 < len(T) else levels(b)[j0]
        jump = 2.5 * min(1., (t1 - t0) / .25) ** 1.2 if k + 1 < len(T) else 2.
        return (j0 + (j1 - j0) * u - (n - 1) / 2) * W_ / n, y0 * (1 - u) + y1 * u + jump * 4 * u * (1 - u if k + 1 < len(T) else 1 - .5 * u)

    def draw(b, i):
        a, m = canvas((0., .012, .008), (0., .006, .004))
        z, up = size(b), look_(b)
        shake = 6. * lin(b, 63., 63.6) * math.sin(b * 16 * TAU)
        foot = .43 * H_ + (4.6 * fl + roof) * z + up * fl * z
        wide = W_ / n * z
        for q in range(-9, 10):                              # the sky is ruled, so that one sees it go by
            X.k_lines(a, m, arr([[W_ * (.5 + q / 9 * .62), 0, W_ * (.5 + q / 9 * .62), H_, 1.6, 0, .17, .11]]), 12)
        for q in range(-2, 14):
            y = (q * H_ / 9 + up * fl * z * .5) % (H_ * 16 / 9) - H_ / 9
            X.k_lines(a, m, arr([[0, y, W_, y, 1.6, 0, .17, .11]]), 12)
        l = levels(b)
        hot = dying(b, eighth, 12.) * (.5 if b < 61 else 1.)
        X.k_meter(a, m, wide, foot / H_, arr(l), fl * z, arr(WIRES), 3.2, arr([(0, 0, 0)]), arr([(.05, .85, .52)] * 2), 1.25, .55 + .75 * hot + 1.5 * E("voice", b), b * 4, foot / H_ + .012, .55, b * 30, 0., shake, ONES)
        x, y = ball(b)
        r = .105 * W_
        px, py = W_ * .5 + x * z + shake, foot - (max(1.35, y) * fl + roof) * z - r
        flatter = .30 * dying(b, T, 50.)
        e = FLAT(b)
        p = np.array([(px / W_ - .5) * 20, (.5 - py / H_) * 20 * H_ / W_, 0])
        X.k_dots(a, m, arr([[px, py, r * .97, 0., .04, .028]]), 0., 11)
        wires(orb(p, r / W_ * 20, .5 * b, glow=1.6 + 1.5 * dying(b, T, 14.), flat=flatter), e, 2.6)
    return show(s, b0, b1, draw, expo=1.2)


def _hash(a, b):
    v = math.sin(a * 12.9898 + b * 78.233) * 43758.5453
    return v - math.floor(v)


# ==================================================================== 63.63-64: nothing but the voice, and the ball hangs in the dark as it did at the beginning
def s_breath(s, b0, b1):
    E = ears(s)
    says = [63.625, 63.745, 63.86]

    def draw(b, i):
        canvas((0., .010, .007), (0., .004, .003))
        v = E("voice", b)
        wires(orb(hung(b, 64.), R0 * (1 + .14 * v + .14 * dying(b, says, 14.)), .1 * (b - 63), glow=1.), watched(b, 64.), 3., 1. + 1.4 * v)
    return show(s, b0, b1, draw, expo=1.5)


# ==================================================================== 64-66: the drop. The same place, and the colours come out of the ring
def chops(b, b0=64, b1=71):
    """Two short words of the voice, twice a bar."""
    return dying(b, bars_of(b0, b1, 2, 5, 10, 13), 13.)


def s_drop(s, b0, b1):
    E = ears(s)
    K = beats(b0, b1)
    up = hammer(K, 24., grip=.42)
    hue = (np.array(CY), np.array(PK)) * 3
    clap = [65.25, 65.75]
    out = [(64 + v, p, k, z, c, dict(n=240, power=3., rise=False, seed=4 + int(v * 8))) for v, p, k, z, c in ((.25, (-8, 62, 10), "peony", 46, (1, 1)), (.75, (76, 66, 0), "chrys", 50, (0, 0)), (1.25, (30, 72, -6), "ring", 50, (1, 1)), (1.75, (100, 60, 20), "peony", 50, (0, 0)))]
    r = lambda b: R0 * (1 + .45 * E("bass", b))
    low, high_ = shore(64, 66, (0., -.10), (23., 23.), (6.5, 6.5)), shore(64, 66, (0., -.16), (23., 40.), (6.5, 34.), aim=(40., 7., 64.), fov=(46., 46.))

    def eye(b):                                              # one bar down at the water, then up and round
        a, c, u = low(b), high_(b), smooth(lin(b, 64.9, 65.9))
        e = Eye(a.p * (1 - u) + c.p * u, to=np.array([40., 9., 70.]) * (1 - u) + np.array([40., 7., 64.]) * u, fov=46., k=.7)
        return e
    fly(s, b0, b1, pumped(eye, closer(s, K, .07, .10)), wire=lambda b: any(c <= b < c + .125 for c in clap), mood="disco", ball=dict(at=lambda b: SPOT + (0, r(b) + up(b), 0), r=r), dots=lambda b, i: .6 + 2.4 * E("bass", b), bangs=out,
        spec=lambda b, i: stretched(b, K, 3.0, 5.5),
        look=lambda b, i: dict(EQ=1., LAMP=3.4, WIN=5. + 9. * chops(b)) | ring(b, K, SPOT, hue[int(b * 4) % 6] * .8, .95, 260., 5., 3.6) | (dict(WIRE=1., WI=WIRES, WTH=2.2, WFAR=.34, WBAND=-1., WX=SPOT[0], WZ=SPOT[2], WRAD=2 + 800 * max(0., b - 64) ** 1.3) if b < 64.6 else {}),
        wlook=lambda b, i: dict(EQ=1., WX=SPOT[0], WZ=SPOT[2], WTH=2.2, WBAND=3000., WIN=4.) | ring(b, K, SPOT, (.05, .9, .6), 1.2, 260., 5., 3.))
    bang(s, b0)


def siren(b, t=67.4):
    """Up, down, up."""
    x = np.array([0., .10, .25, .41, .60]) + t
    return float(np.interp(b, x, [0., .10, 1., .05, 1.15]))


def s_race(s, b0, b1):
    keys = [(-.3, (6.5, 7.6, -58)), (0, (7.8, 7.4, -47)), (.25, (13., 7.2, -36.5)), (.5, (17.6, 7.2, -26)), (.75, (20., 7.2, -15.5)), (1., (20.3, 7.4, -5)), (1.25, (20.2, 9., 6)), (1.42, (20.3, 17., 16)), (1.55, (22., 32., 27)), (1.66, (25, 42., 38)), (1.80, (29, 20., 60)), (2., (34, 44., 92)), (2.25, (36, 58., 124)), (2.6, (38, 62., 170))]
    P = path(s, b0, keys, bank=0.)
    return s_gates(s, b0, b1, P, r=lambda b: 3.6 + 4.4 * smooth(lin(b, b0 + 1.2, b0 + 1.6)), look=lambda b, i: dict(WIN=3.6 + 7. * chops(b), LAMP=1.1), wlook=lambda b, i: dict(WTH=2., WIN=2. + 6. * chops(b)))


# ==================================================================== 68-71: the ball in the middle swells with the bass, and on every kick the whole town jumps round it
COTTAGES = [(.85, .05, .04), (.95, .50, .04), (.06, .16, .62), (.95, .10, .42), (.05, .55, .60), (.42, .10, .80)]
WINDOWS = [(1., .74, .22), (1., .74, .22), (1., .30, .65), (.25, .95, 1.), (1., .55, .12)]


def s_wheel(s, b0, b1):
    E = ears(s)
    cols, lamps, hue = arr(COTTAGES), arr(WINDOWS), vivid(s)
    K = beats(b0, b1)
    n, n2 = 9, 15
    drop = lambda b: 1.15 * lin(b, 70.75, 71.) ** 1.7
    ball = lambda b: .150 + .085 * E("bass", b)

    def draw(b, i):
        a, m = canvas()
        y = .5 + drop(b)
        bass = E("bass", b)
        X.k_rays(a, m, .5, y, .5 / 14 * notch(b, K, .04) + .01 * b, 14, arr([np.asarray((VI, BL, VI)[min(2, max(0, int(b - 68)))]) * (.10 + .42 * bass) * g for g in (1., .35)]), .10, b * 2)
        at_, j = since(b, K)
        push = (1 - math.exp(-at_ * 80)) * math.exp(-at_ * 9.)
        two = smooth(lin(b, 68.97, 69.06))
        lit = 1.5 + 2.6 * chops(b)
        if two > 0:
            hop2 = arr([.9 * push * (1. if (q + j) % 2 else .3) for q in range(n2)])
            X.k_wheel(a, m, .5, y, lerp(.95, .53, two), n2, -notch(b, K, .04) / n2, 1.15 + .3 * push, cols, lamps, .62, b * 4, lit * .8, hop2, arr((.0, .0, .02)), arr((0, 0, 0)))
            X.k_disc(a, m, .5, y, lerp(.95, .53, two) - .004, arr((.004, .0, .02)), arr([np.asarray((VI, BL, VI)[min(2, max(0, int(b - 68)))]) * (.08 + .30 * bass) * g for g in (1., .35)]), 18, .5 / 18 * notch(b, K, .04))
        hop = arr([1.0 * push * (1. if (q + j) % 2 else .25) for q in range(n)])
        X.k_wheel(a, m, .5, y, .245, n, notch(b, K, .04) / n, 1.05 + .55 * push, cols, lamps, 1.15, b * 4, lit, hop, arr((.0, .0, .02)), arr((0, 0, 0)))
        if snap(b):
            X.k_mono(a, m, arr(WIRES), 1.15)
            wires(orb((0., -drop(b) * 35.5, 0.), ball(b) * 20, .3 * b, glow=1.7), FLAT(b), 2.6)
    clap = [69.75, 70.25]
    snap = lambda b: any(c <= b < c + .125 for c in clap)
    return show(s, b0, b1, draw, FLAT, lambda b: np.array([0., -drop(b) * 35.5, 0.]), lambda b: ball(b) * 20, hide=snap, cut=snap, expo=1.)


# ==================================================================== 71-72: four stabs, four places; between the second and the third there is no sound at all
def s_stabs(s, b0):
    way = lane()
    c = CHURCH
    eyes = [(shore(b0, b0 + .25, (-.20, -.15), (22., 19.), (3., 4.), aim=(44., 14., 66.), fov=(48., 48.)), dict(at=(40., 15., 70.), r=7.), dict(EQ=1.)),
            (orbit(b0 + .25, b0 + .5, c, (31., 27.), (17., 19.), .02, .06, fov=(46., 46.), aim=9., k=.8), dict(at=(c[0] + 6, 58., c[2] - 6), r=11.), dict(FLOOD=.32, LAMP=1.8)),
            (lambda b: Eye(way(8) + (0, 5.2, 0), to=way(22) + (0, 7.6 - 6 * (b - b0 - .5), 0), fov=52., k=.7), dict(at=way(19.5) + (0, 8.6, 0), r=4.4), dict(LAMP=.7)),
            (lambda b: Eye((26, 84 - 30 * notch(b, [b0 + .75, b0 + .875], .02), 66), to=(26, 0, 52), fov=50.), dict(at=(26., 10., 52.), r=10.), {})]
    for j, (e, q, l) in enumerate(eyes):
        a = b0 + j / 4
        z = a + .25 if j != 1 else a + .14
        fly(s, a, z, pumped(e, closer(s, [a, a + .125], .10, .08)), wire=lambda b, a=a: b >= a + .125 and a != b0 + .25, mood="disco", ball=q, dots=2.6, spec=lambda b, i, a=a: stretched(b, [a], 2.6, 7.),
            look=lambda b, i, l=l: dict(WIN=7., LAMP=3.6) | l, wlook=lambda b, i, l=l: dict(WTH=2.2, WBAND=3000., WIN=4., EQ=l.get("EQ", 0.)))
        bang(s, a, .6)
    show(s, b0 + .39, b0 + .5, lambda b, i: canvas())


# ==================================================================== 72, 74, 76: the bass plays five notes, and there are five houses
FLOORS = (2.6, 4.7, 5.9, 3.7, 6.7, 3.3)                          # from where the first note slides up; then how high each of the five is


def s_riff(s, b0, way=1, second=False, back=True):
    E = ears(s)
    b1 = b0 + 1
    n, W_, H_ = HOUSES5, D.PAGE.w, D.PAGE.h
    N = np.array(at(b0, 2, 6, 7, 10, 14))
    K = at(b0, 0, 2, 4, 8, 12)
    hue = vivid(s)
    cols, lamps = arr(COTTAGES), arr(WINDOWS)
    fl, foot, low = .080 * H_, .86 * H_, 2.6
    roof = W_ / n * .44 * .95
    who = list(range(5)) if way > 0 else list(range(4, -1, -1))
    x_ = lambda j: (j - (n - 1) / 2) * W_ / n

    def one(k, b):
        """The k-th note's house: how high it stands."""
        a = b - N[k]
        if a < 0:
            return low
        goal = FLOORS[k + 1]
        if k == 0:
            goal = lerp(FLOORS[0] + .4, goal, smooth(a / .19))
        e = 1 - math.exp(-a * 60) * math.cos(a * 60)
        off = N[k + 1] + .02 if k < 4 else b1
        o = low + (goal - low) * e
        return o if b < off else low + (o - low) * math.exp(-(b - off) * 9)

    def levels(b):
        o = np.zeros(n)
        for k, j in enumerate(who):
            o[j] = one(k, b)
        return o + .35 * dying(b, K, 14.)

    def ball(b):
        k = int(np.searchsorted(N, b + 1e-6)) - 1
        r = .105 * W_
        top = lambda y: foot - max(1.35, y) * fl - roof - r
        if k < 0:                                            # it falls in from above, on to the first house
            u = (b - b0) / (N[0] - b0)
            return x_(who[0]), top(low) - (1 - u ** 2) * .55 * H_
        t1 = N[k + 1] if k < 4 else b1
        u = (b - N[k]) / (t1 - N[k])
        y0 = top(levels(b)[who[k]])
        if k == 4:
            return x_(who[4]) * (1 - .5 * u), y0 - u ** 1.2 * .8 * H_
        wait = .30 if k in (0, 2) else .12                   # it rides up on the house, and then it is thrown to the next
        v = max(0., (u - wait) / (1 - wait))
        y1 = top(low + .35)
        return x_(who[k]) + (x_(who[k + 1]) - x_(who[k])) * v, y0 + (y1 - y0) * v - .17 * H_ * min(1., (t1 - N[k]) / .19) * 4 * v * (1 - v)

    def draw(b, i):
        a, m = canvas()
        push = dying(b, K, 9.)
        if back:
            coppers(bars(b * TAU * .5 + .35 * notch(b, K, .04), [tuple(np.asarray(c) * (.24 + .46 * push)) for c in (VI, PK, BL, VI, PK, BL)], y=.42, amp=.38, half=.040, gap=.52, shine=.10))
        l = levels(b)
        hot = np.full(16, .80)
        for k, j in enumerate(who):
            on = N[k] <= b < (N[k + 1] if k < 4 else b1)
            hot[j] = .80 + (1.0 + .6 * math.exp(-(b - N[k]) * 16) if on else 0.)
        X.k_meter(a, m, W_ / n, foot / H_, arr(l), fl, arr((1., .80, .45)), 3.2, cols, lamps, 1.0, 1.35, b * 4, foot / H_ + .012, .60, b * 30, 1., 0., arr(hot))

    def spot(b):
        x, y = ball(b)
        x = min(.375 * W_, max(-.375 * W_, x))
        return np.array([x / W_ * 20, (.5 - y / H_) * 20 * H_ / W_, 0.])
    return show(s, b0, b1, draw, FLAT, spot, .105 * 20, expo=.95)


# ==================================================================== 73, 75, 77: one long chord, and the kicks push it down: inside a doughnut of light
def s_long(s, b0, cols=(PK, VI, CY, BL), start=0., turn=1., lift=None, b1=None):
    b1 = b1 or b0 + 1
    K = at(b0, 0, 2, 4, 7, 8, 12)
    pal = arr(cols)
    R, r0, na, nb = 1., .36, 40, 12
    go = lambda b: start + turn * (.030 * notch(b, K, .045) + .10 * (b - b0))
    rise = lift
    lift = (lambda b: rise(b) if b >= 77.4 else 0.) if rise else (lambda b: 0.)

    def place(b):
        A = TAU * go(b)
        q = .22 * r0
        w = b * 2.2
        o = np.array([math.cos(w) * q, math.sin(w * .8) * q + .16 * lift(b)])
        return A, np.array([(R + o[0]) * math.cos(A), o[1], (R + o[0]) * math.sin(A)])

    def eye(b):
        A, p = place(b)
        t = A + turn * .55
        return Eye(p, to=((R + .02) * math.cos(t), -.10 * lift(b), (R + .02) * math.sin(t)), roll=.45 * math.sin(b * PI) + 1.1 * lift(b), fov=52. * (1 + .10 * dying(b, K, 12.)), k=1.)

    def ball(b):
        A, _ = place(b)
        u = A + turn * (.52 + .34 * dying(b, K, 9.))
        return np.array([R * math.cos(u), -.10 + .10 * lift(b), R * math.sin(u)])

    def draw(b, i):
        a, m = canvas()
        g, _ = since(b, K)
        down = 1 - .62 * math.exp(-g * 13.)                  # the kick pushes the chord down, and it comes up again
        A = go(b)
        X.k_torus(a, m, packed(eye(b)), R, r0 * (1 - .16 * math.exp(-g * 16.)), na, nb, .012, pal, .25 * notch(b, K, .03), 0., 1.7 * down, .34, .55, (A + turn * (.02 + .9 * g)) % 1., .014)
    return show(s, b0, b1, draw, eye, ball, .150, expo=1.15)


# ==================================================================== 78-80: one hit, and the machine is dark again. On every little slide the ball is pulled up a bit
def s_break(s, b0, b1):
    E = ears(s)
    pull = bars_of(b0, b1, 2, 4, 8, 10, 14)
    high = lambda b: R0 + 7.5 * notch(b, pull, .05) + 1.2 * math.sin(b * 5)

    def at_(b):
        u = lin(b, 79.915, 80.) ** 2
        return SPOT + (0, lerp(high(b), R0, u), 0)

    def eye(b):
        h = float(np.mean([high(b + v) for v in np.linspace(-.12, .04, 7)]))
        u = smooth(lin(b, 78., 79.6))
        return Eye(SPOT + (-3, h + lerp(3., 13., u), lerp(24., 30., u)), to=SPOT + (0, h - lerp(1., 9., u), -lerp(6., 10., u)), fov=46., k=.75)
    drops = raining(s, gain=lambda b: .75 * (1 - lin(b, 78.6, 79.75)), dens=.55, speed=15., stop=lambda b: lin(b, 78.8, 79.8) ** 1.5)
    return fly(s, b0, b1, eye, wire=True, ball=dict(at=at_, r=R0, glow=lambda b: 1.5 + 1.3 * dying(b, pull, 10.)), wover=drops,
               wlook=lambda b, i: dict(WX=SPOT[0], WZ=SPOT[2], WTH=2.2, WIN=0., WBAND=max(1., 900. * (1 - lin(b, 78.2, 79.7)) ** 2.2)) | ring(b, [78.], SPOT, (.05, .9, .6), 1.3, 200., 6., 2.),
               wlines=lambda b, i: np.array([[*(at_(b) + (0, R0, 0)), *(at_(b) + (0, R0 + 90, 0)), *WIRES, *WIRES, .22, 1.5]]) if b < 79.915 else np.zeros((0, 14)))


def beeps(b):
    """The machine speaks: steps 1 and 2 of every bar."""
    return 1 / 16 - 1e-6 <= b - math.floor(b + 1e-9) < 3 / 16 - 1e-6


def screamed(s):
    """How far apart the ball is: the voice, from step 4 on."""
    E = ears(s)
    q = lambda b: float(np.mean([E("voice", b + v) for v in (-.012, 0., .012)]))
    return lambda b: 1.25 * smooth((q(b) - .22) / .6) if fr(b + 1e-9) > .22 else 0.


def drill(s, b0, b1, eye, at_, r, bend, mood="map", look=None, dots=2.2, K=None, wlook=None, cols=(CY, PK), size=.085, free=False, **k):
    """What the three scenes of the second drop have in common."""
    E = ears(s)
    K = K or bars_of(b0, b1, *KICKS2)
    apart = screamed(s)
    rad = lambda b: r * (1 + .30 * E("bass", b))
    fly(s, b0, b1, pumped(eye, closer(s, K, .05, .07)), wire=beeps, mood=mood, ball=dict(at=at_, r=rad, hide=lambda b: apart(b) > .03 and not beeps(b), spin=.4, free=free), dots=lambda b, i: dots * (.45 + .8 * E("bass", b)), bend=bend,
        lamps=lambda b, i: burst(at_(b), rad(b), apart(b), TAU * .4 * b, cols=cols, size=size, glow=1.3 + .8 * dying(b, K, 14.)) if apart(b) > .03 and not beeps(b) else None,
        look=look, wlook=wlook or (lambda b, i: dict(WTH=2.4, WFAR=.5, WBAND=-1.)), wover=dyed(s, eye, pal=(LI, CY, LI, CY), gain=1.6), **k)


def s_fold(s, b0, b1):
    K = bars_of(b0, b1, *KICKS2)
    up = hammer(K, 95., grip=.45)
    e = path(s, b0, [(0, (2, 26, 148), dict(to=(14, 36, 40), fov=56)), (.18, (-8, 30, 168), dict(to=(14, 50, 0), fov=54)), (.9, (-14, 38, 200), dict(to=(14, 88, -60))), (2, (6, 46, 170), dict(to=(14, 112, -60)))], fov=52, bank=0.)
    many = len(K)

    def bend(b):
        n = notch(b, K, .03) / many
        return (1., 20., 20., 0., -1., 0., 1 / lerp(1 / 900., 1 / 195., n ** .8), 4.2, 0., 0., 40., 0., .02, 0.)
    drill(s, b0, b1, e, lambda b: np.array([14., 33. + up(b), 70.]), 30., bend, mood="town", look=lambda b, i: dict(GLINT=.35) | ring(b, [b0], (14., 0., 70.), (1., .3, .9), 2., 900., 14., 5.))
    bang(s, b0, 1.2)


SHUT = (1., 0., 60., 0., -1., 0., 190., 6.2, 0., 0., 40., 0., .02, 0.)


def inside(s, b0, x0=-560., speed=430.):
    """Along the inside of the ring: on every kick a push."""
    K = bars_of(b0, b0 + 2, *KICKS2)
    x = lambda b: x0 + speed * (b - b0) * .55 + speed * .45 / len(KICKS2) * notch(b, K, .05)
    return lambda b: np.array([x(b), 178., 34.])


def s_ring(s, b0, b1):
    K = bars_of(b0, b1, *KICKS2)
    a = inside(s, b0)
    up = hammer(K, 60., grip=.45)
    drill(s, b0, b1, lambda b: Eye(a(b), to=a(b) + (300, 16, -14), fov=52., roll=.30 * math.sin((b - b0) * 2.4)), lambda b: a(b) + (105, -8. + up(b), -4), 30., lambda b: SHUT, free=True, look=lambda b, i: dict(CALM=1.6, LAMP=3.2))


def s_ringgates(s, b0, b1):
    """The same way on, and now the gates stand in it."""
    K = bars_of(b0, b1, *KICKS2)
    speed = 460.
    P = path(s, b0, [(v, (-560 + speed * v, 178 + 34 * math.sin(v * 2.6), 34 + 40 * math.sin(v * 1.9 + .4))) for v in np.arange(-.5, 4.1, .25)], bank=0.)
    s_gates(s, b0, b1, P, r=44., first=1, seen=4, mood="map", look=lambda b, i: dict(CALM=1.6, LAMP=2.8 + 3. * dying(b, K, 14.)), wlook=lambda b, i: dict(WTH=2.4, WFAR=.5, WBAND=-1.), over=lambda b, i, e: X.k_dye(F.light(), F.material(), F.depth(), packed(e), arr((LI, CY, BL, CY)), .022, b * 5, 1.6, .6, -1., 1., 0., 0.),
            bend=lambda b: SHUT, lead=.12, fov=52., lw=.030, roll=lambda b: .35 * math.sin((b - b0) * 2.2))


# ==================================================================== 86-88: out of it: the streets close to a ball, further on every kick, as they did at "the world", but now in gold
def globed(s, b, R, turn, tip, green=False, gain=1.6, wave=None, halo=.3, y=.49):
    """The ball of streets on an empty picture."""
    tex = streets(s, green)
    a, m = canvas((.012, .003, .05) if not green else (0., .012, .008), (.004, .001, .02) if not green else (0., .006, .004))
    c, sn, cq, sq = math.cos(turn), math.sin(turn), math.cos(tip), math.sin(tip)
    M = arr(np.array([[c, -sn, 0], [sn, c, 0], [0, 0, 1]]) @ np.array([[1, 0, 0], [0, cq, -sq], [0, sq, cq]]))
    w = wave or (0., 40., 0.)
    X.k_globe(a, m, tex, .5, y, R, M, lerp(340., 250., smooth((R - .5) / 2.)), gain, .40, arr(GREEN if green else VI) * .8, halo, arr((0, .030, .020)) if green else arr((.006, .008, .045)), 12 if green else 7, *w)
    return a, m


BALLED = .44


def rolled(b):
    """How far the ball of streets has turned, and how it is tipped."""
    K = beats(86, 90)
    return TAU * (.070 * notch(b, K, .04) + .10 * (b - 86)), .75 * smooth(lin(b, 86.4, 87.2))


def s_out(s, b0, b1):
    K = beats(b0, b1)
    size = [3.0, 1.75, 1.05, .66, BALLED]
    E = ears(s)

    def draw(b, i):
        n = notch(b, K, .035)
        k = min(int(n), 3)
        R = size[k] * (size[k + 1] / size[k]) ** (n - k)
        g, _ = since(b, K)
        globed(s, b, R * (1 + .06 * E("bass", b)), *rolled(b), beeps(b), 1.7 + 1.3 * dying(b, K, 11.), (1500. * g, 40., 1.4 * math.exp(-g * 7.)))
    return show(s, b0, b1, draw, expo=1.15, cut=beeps)


# ==================================================================== 87-88: three times a laser falls through the picture, and what it has passed is the other world; the fourth rises
def s_lasers(s, b0, b1):
    K = beats(b0, b1)
    cols = arr([PK, CY, GO, PK])

    def draw(b, i):
        j = min(3, int((b - b0) * 4 + 1e-6))
        u = min(1., ((b - b0) * 4 - j) / .80)
        g, _ = since(b, K)
        o = (BALLED * (1 + .10 * math.exp(-g * 12.)), *rolled(b))
        a, m = globed(s, b, *o, False, 1.7 + 1.0 * dying(b, K, 11.))
        a2, m2 = a.copy(), m.copy()
        a, m = globed(s, b, *o, True, 2.2 + 1.0 * dying(b, K, 11.))
        H_ = D.PAGE.h
        y = (1 - (1 - u) ** 2.2) if j < 3 else 1 - u ** 1.5
        X.k_scan(a, m, a2, m2, (-.12 + 1.24 * y) * H_, (.22, -.22, .14, 0.)[j], cols[j], 8., 2.4, 0. if j == 1 else 1.)
    show(s, b0, b1, draw, expo=1.15)


# ==================================================================== 88: the town is the ball, and round it the new year goes off, on every beat, and once more on the last hit
def s_end(s, b0, b1):
    K = beats(b0, b1)
    E = ears(s)
    up = np.array([0., 4000., 0.])
    eye = Eye(up, yaw=0., pitch=.75, fov=22., k=0.)
    wide = 520.                                              # metres across the picture where the shells burst
    at_ = lambda x, y, far=643.: tuple(up + eye.R.T @ np.array([x * wide, y * wide, far]))
    shell = lambda t, x, y, kind, size, c, n=230, power=3.4: (t, at_(x, y), kind, size, c, dict(n=n, power=power, rise=False, seed=int(t * 100) + int(x * 50) + int(y * 70)))
    g = [shell(88., -.30, .56, "peony", 120, (0, 0)), shell(88.01, .33, -.55, "chrys", 120, (1, 1)), shell(88.02, .34, .52, "ring", 100, (0, 0)), shell(88.03, -.36, -.50, "peony", 110, (1, 1)), shell(88.02, .0, .74, "chrys", 120, (0, 0)), shell(88.03, .02, -.74, "peony", 110, (1, 1)),
         shell(88.25, -.10, .62, "chrys", 130, (0, 0)), shell(88.26, .14, -.62, "peony", 120, (1, 1)), shell(88.5, .36, .44, "peony", 120, (0, 0)), shell(88.51, -.34, -.60, "chrys", 130, (1, 1)), shell(88.75, -.38, .46, "ring", 120, (0, 0)), shell(88.76, .30, -.46, "peony", 120, (1, 1)), shell(88.77, .12, .72, "peony", 110, (0, 0)),
         shell(89., -.28, .58, "chrys", 150, (1, 1)), shell(89.004, .32, -.56, "chrys", 150, (0, 0)), shell(89.008, .34, .50, "peony", 140, (1, 1)), shell(89.008, -.34, -.52, "peony", 140, (0, 0)), shell(89.012, .02, .76, "peony", 130, (1, 1)), shell(89.012, .0, -.76, "peony", 130, (0, 0))]
    sky = Sky(g, 4 * s.spb, s.look.hues)

    def draw(b, i):
        tex = streets(s)
        sh, _ = sky(b)
        a, m, _ = taken(moment(s, b, i, eye, "map", look=dict(FOG=0., Z=(.010, .003, .045), H=(.02, .005, .07), STARS=0.), shells=sh, reflect=False))
        X.k_vivid(a, 1.35, arr(COOL), 1.6)
        a *= .85
        t, q = rolled(b)
        c, sn, cq, sq = math.cos(t), math.sin(t), math.cos(q), math.sin(q)
        M = arr(np.array([[c, -sn, 0], [sn, c, 0], [0, 0, 1]]) @ np.array([[1, 0, 0], [0, cq, -sq], [0, sq, cq]]))
        g_, _ = since(b, K)
        r = lerp(BALLED, .37, smooth(lin(b, 88., 88.5))) * (1 + .09 * math.exp(-g_ * 11.) + .04 * E("bass", b))
        X.k_globe(a, m, tex, .5, .49, r, M, 340., 2.1 + 1.6 * math.exp(-g_ * 9.), .45, arr((1., .42, .10)) * (.9 + .8 * math.exp(-g_ * 9.)), .40, arr((.010, .008, .050)), 7, 1500. * g_, 45., 1.6 * math.exp(-g_ * 7.))
    show(s, b0, b1, draw, expo=1.15)
    bang(s, b0, .8)


def computer_trip(s):
    a = s.b0 - .01
    s_ticks(s, a, 56)
    s_struck(s, 56, 57.86)
    s_world(s, 57.86, 60)
    s_stairs(s, 60, 63.63)
    s_breath(s, 63.63, 64)
    s_drop(s, 64, 66)
    s_race(s, 66, 68)
    s_wheel(s, 68, 71)
    s_stabs(s, 71)
    s_riff(s, 72)
    s_long(s, 73)
    s_riff(s, 74, -1)
    s_long(s, 75, (GO, OR, PK, OR), .3, -1.)
    s_riff(s, 76)
    s_long(s, 77, (CY, LI, BL, VI), .6, lift=ears(s).glide("lead", 77.4, 78))
    s_break(s, 78, 80)
    s_fold(s, 80, 82)
    s_ring(s, 82, 84)
    s_ringgates(s, 84, 86)
    s_out(s, 86, 87)
    s_lasers(s, 87, 88)
    s_end(s, 88, s.b1)
