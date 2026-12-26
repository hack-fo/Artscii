"""Happy 2027!, third version: few things, long, one at a time, and each turns into the next. All of it drawn in the same golden lines of height.
A mountain breathes, flies apart, falls together and melts into the sea; a drop does the same; it falls and runs out into the eighteen islands."""
import math

import numpy as np

from . import strata as T
from .air import paint
from .clips_2027 import at, ears, steps
from .drone import Eye, lin, ramp, smooth
from .score import Span, lerp

PI, TAU = math.pi, 2 * math.pi
GOLD, ICE, VIOLET, TEAL = T.GOLD, T.ICE, T.VIOLET, T.TEAL
SKY_ = (.13, .045, .32, .36, .5, 1.10, .46, .30, 2.1)


def spr(t, fall=.085, w=25.):
    """0 to 1, thrown: it shoots past its goal and swings home."""
    return 1 - math.exp(-t / fall) * math.cos(t * w) if t > 0 else 0.


def out_and_in(b, a, z, back=.20):
    """Bursts at a, is all together again exactly at z."""
    return spr(b - a) * (1 - lin(b, z - back, z) ** 2.6) if a <= b < z else 0.


def keyed(keys):
    """keys: bar, then numbers. Smooth from one to the next."""
    k = np.array(keys, float)

    def f(b):
        i = int(np.clip(np.searchsorted(k[:, 0], b, "right") - 1, 0, len(k) - 2))
        u = smooth(np.clip((b - k[i, 0]) / (k[i + 1, 0] - k[i, 0]), 0, 1))
        return k[i, 1:] * (1 - u) + k[i + 1, 1:] * u
    return f


def round_(az, dist, y, ty, fov, roll=0., c=(0., 0.)):
    a = TAU * az
    return Eye((c[0] + dist * math.sin(a), y, c[1] + dist * math.cos(a)), to=(c[0], ty, c[1]), fov=fov, roll=roll)


def pulse(b, hits, fall, last=.6):
    return sum(math.exp(-(b - h) * fall) for h in hits if 0 <= b - h < last)


def mountain(s, b0=31., b1=40.):
    """The cliffs of Kalsoy as a pile of golden slices in a dark sea. Five hits shove it up out of the water; the drop blows it apart, the next bar slams it together. Three times, each time another way: up, as a screw, as a stair.
    Then it goes soft: its lines run down into the sea and out over it, it sags, and the four snares throw it into the water, a quarter each."""
    E = ears(s)
    R = T.rocks("kallur")
    n, top, st = R.n, R.top, R.step
    j = np.arange(n)
    v = j / (n - 1.)
    rise = [31 + q / 16 for q in (0, 2, 4, 6, 7)]
    kicks = [x / 4 for x in s.kicks if 32 <= x / 4 < 39.6]
    claps = [x / 4 for x in s.snares if 32 <= x / 4 < 39.6]
    fall = [39.6875, 39.8125, 39.875, 39.9375]
    burst = [(32., 33.), (34., 35.), (36., 37.)]
    slams = [31.5, 33., 35., 37.]
    cam = keyed([(31., -.205, 1500, 240, 300, 25), (31.5, -.185, 1950, 190, 540, 25), (31.98, -.170, 1750, 150, 580, 25),
                 (32.12, -.160, 2650, 900, 1120, 27), (32.8, -.110, 2450, 980, 1090, 27), (33.02, -.095, 2050, 420, 520, 25), (33.9, -.040, 1800, 330, 530, 25),
                 (34.15, -.020, 2200, 2500, 880, 25), (34.8, .060, 1000, 3300, 760, 25), (35.02, .085, 1900, 700, 520, 25), (35.9, .150, 1600, 190, 560, 26),
                 (36.14, .170, 2900, 2500, 860, 28), (36.8, .240, 2750, 2500, 840, 28), (37.02, .260, 2050, 460, 480, 25), (38., .330, 1950, 520, 430, 25), (39., .400, 2000, 760, 300, 25), (39.7, .440, 1900, 800, 200, 25), (40.05, .455, 1850, 800, 120, 25)])
    Ri = lambda l: np.interp(l, j, R.R)

    def draw(b, i):
        q = R.pile()
        nth = steps(b, rise, .014)
        up = np.interp(nth, [0, 1, 2, 3, 4, 5], [.30, .52, .66, .78, .89, 1.])
        X = [out_and_in(b, *z) for z in burst]
        x = sum(X)
        hit = b - max([z for z in slams if z <= b + 1e-6] or [b - 9])                 # since it fell together
        bounce = .16 * abs(math.sin(hit * TAU * 3)) * math.exp(-hit * 7)
        squeeze = 1 - .16 * smooth(lin(b, 31.55, 31.98)) * (b < 32)
        M = smooth(lin(b, 37.2, 39.2))                                                # how soft it is
        drop = sum(1 - math.exp(-(b - f) / .020) for f in fall if b >= f) / 4
        # its lines run down it: l is where each of them is now, below 0 it has reached the sea
        run = 0. if b < 37.2 else 2.2 * (b - 37.2) ** 1.55 + 2.2 * drop
        l = (j - run + 4) % (n + 4) - 4 if run else j.astype(float)
        sea_ = np.clip(-l, 0, 4)
        lv = np.clip(l, 0, n - 1) / (n - 1.)
        gap = 1.15 * X[0] + 1.25 * X[1] + .80 * X[2] + bounce
        low = squeeze * (1 - .42 * M) * (1 - drop) ** 1.2
        y = np.interp(np.clip(l, 0, n - 1), j, R.y)
        q[:, 0] = np.clip(l, 0, n - 1.001)
        q[:, 1] = (y * (1 + gap) + 60 * x) * low + st * (1 - .5 * min(x, 1.) - .75 * M) * low + 3 - np.minimum(sea_, 1) * 2 + j * .01
        q[:, 1] -= (1 - up) * (top + 60) if b < 32 else 0
        q[:, 2] = np.maximum(st * (1 + bounce) * (1 - .52 * min(x, 1.) - .80 * M) * low, 1.5)
        # light and swelling that run up through it with every kick
        light, swell, turn = np.full(n, .80 + .30 * E("bass", b)), np.zeros(n), np.zeros(n)
        for k in kicks:
            t = b - k
            if 0 <= t < .6:
                g = np.exp(-((lv - t * 4.6 + .06) / .13) ** 2) * math.exp(-t * 3.2)
                light += 1.1 * g
                swell += (34 + 40 * M) * g
        for h in rise + slams[1:]:
            t = b - h
            if 0 <= t < .5:
                light += .8 * math.exp(-t * 13)
        for m, k in enumerate(claps):
            t = b - k
            if 0 <= t < .7:
                turn += (.16 if m % 2 else -.16) * (v - .3) * math.exp(-t * 6.5) * math.sin(t * 26) * (1 - M)
        swell += 16 * math.sin((b - 32) * TAU * 2 - PI / 2) * (b > 32) * (1 + M)
        # as a screw, as a stair
        turn += X[1] * v * (1.9 + 2.2 * (b - 34)) if 34 <= b < 35 else 0
        if X[2]:
            a = j * .52 + (b - 36) * 2.4
            r = 400 * X[2] * (.45 + .55 * np.minimum(1, j / 3.)) * (1 - .45 * v)
            q[:, 6], q[:, 7] = r * np.cos(a), r * np.sin(a)
            q[:, 3] = 1 + X[2] * (np.clip(430 / R.R, .75, 2.6) - 1)
        q[:, 4], q[:, 5] = np.cos(turn), np.sin(turn)
        q[:, 18] = swell + 330 * sea_ - np.clip(l - (n - 2), 0, 1) * 260 * (run > 0)
        q[:, 8] = 9 * smooth(lin(b, 35, 35.5)) * (1 - min(1, x)) + 44 * M
        q[:, 9] = .0085
        q[:, 10] = (b - 31) * 15. - l * .30
        q[:, 16] = .70 * M
        q[:, 17] = Ri(np.clip(l, 0, n - 1)) * (1 + .15 * M + .8 * drop) + 60 * M
        q[:, 11] = light * np.clip(1 - sea_ / 4, 0, 1)
        q[:, 19] = np.where(sea_ > 0, 0, 1.)
        rings = []
        for h, big in [(h, .8) for h in rise] + [(h, 1.3) for h in (32., 33., 34., 35., 36., 37.)] + [(h, 1.0) for h in fall]:
            t = b - h
            if 0 <= t < .7:
                rings.append((0, 0, 620 + 5200 * t, 26 + 130 * t, big * math.exp(-t * 6.5), *GOLD))
        wet = smooth(lin(b, 38.4, 39.9))
        c = cam(b)
        shake = sum(math.exp(-(b - h) * 16) * math.sin((b - h) * 210) for h in (32., 33., 35., 37.) if 0 <= b - h < .4)
        e = round_(c[0], c[1] * (1 - .05 * pulse(b, kicks, 18, .3)), c[2] + 14 * shake, c[3], c[4], roll=.010 * shake)
        T.slices(R, q, e, sea=(0., .50, .85 * wet, .7 + 1.6 * wet, 0, 0, 900 + 5200 * smooth(lin(b, 38.4, 40.)), .00005), rings=np.array(rings) if rings else T.NO, sky=SKY_, t=(b - 31) * 1.79)
    return paint(s, b0, b1, draw, expo=1.7)


def city(s, b0=40., b1=48.):
    """The middle of Torshavn grows out of the dark water, every house in green lines, and dances: a ring of roofs jumps out from the old town on every kick, the bass goes round through it, what is high turns to gold. In one go we rise over it, and it closes under us into a little planet with a crown that plays the melody.
    When the drums stop the last four hits press it together, step by step, to a drop of gold."""
    E = ears(s)
    O = T.town()
    kicks = [x / 4 for x in s.kicks if b0 <= x / 4 < b1]
    claps = [x / 4 for x in s.snares if b0 <= x / 4 < b1]
    hats = [b0 + 4 + j / 16 for j in range(48)]
    gone = at(47, 12, 13, 14.5, 15.5)
    c = np.array((8., -6.))
    r = np.hypot(O.x - c[0], O.z - c[1])
    w = np.arctan2(O.x - c[0], O.z - c[1])
    near = np.exp(-(r / 420.) ** 2)
    base = O.tall + 5.
    orb = keyed([(b0, .10, 120, 84, 4, 35), (b0 + .6, .14, 98, 62, 8, 35), (b0 + 2, .27, 86, 56, 8, 36), (b0 + 3.1, .40, 88, 62, 6, 37), (b0 + 4, .50, 80, 90, 0, 46)])
    turn = lambda b: .6 + .045 * steps(b, hats, .010) + .035 * steps(b, [k for k in kicks if k >= b0 + 4], .02) + 1.1 * steps(b, gone, .05)

    def eye(b):
        g = orb(min(b, b0 + 4))
        a = TAU * g[0]
        hit = pulse(b, kicks, 16, .3)
        p = np.array([c[0] + g[1] * math.sin(a), g[2], c[1] + g[1] * math.cos(a)])
        u = smooth(lin(b, b0 + 3.05, b0 + 4.10))                # it closes under us
        if u <= 0:
            return Eye(p + (0, -1.5 * hit, 0), to=(c[0], g[3], c[1]), fov=g[4] * (1 + .02 * hit), k=0.)
        f = np.array([c[0], g[3], c[1]]) - p
        yaw, pitch = math.atan2(f[0], -f[2]), math.atan2(f[1], math.hypot(f[0], f[2]))
        q = np.array([c[0], 66. - 5 * hit, c[1]])
        size = 1 / math.tan(math.radians(lerp(106., 97., smooth(lin(b, b0 + 4, b0 + 7))) * (1 + .03 * hit)) / 2) * math.exp(-.80 * steps(b, gone, .022))
        wide = math.degrees(2 * math.atan(1 / size))
        go = turn(b)
        go = yaw + ((go - yaw + PI) % TAU - PI) if b < b0 + 4.2 else go
        return Eye(p * (1 - u) + q * u, yaw=lerp(yaw, go, u) if b < b0 + 4.10 else go, pitch=lerp(pitch, -PI / 2 + .015, u), fov=lerp(g[4], wide, u), k=u)

    def draw(b, i):
        t = b - b0
        u = smooth(lin(b, b0 + 3.05, b0 + 4.10))                # 0: a town, 1: a planet
        end = steps(b, gone, .03) / 4
        up = np.array([spr(v, .13, 15.) for v in t - r / 1500.]) if t < 1.2 else 1.
        hop = np.zeros(len(r))
        for k in kicks:
            v = b - k
            if 0 <= v < .8:
                hop += np.exp(-((r - 18 - v * 460) / (20 + 40 * v)) ** 2) * math.exp(-v * 2.4)
        tall = lerp(15. + .07 * r, 16. + .22 * r, u)
        bass = E("bass", b) * (.5 + .5 * np.cos(w * 3 - t * TAU * .5)) ** 2
        lead = min(1.3, E("lead", b) * 1.5) * (.5 + .5 * np.cos(w * 5 + t * TAU * .25 + 1.)) ** 3
        rest = 1 - .75 * lin(b, 47.25, 47.7) if b > 47 else 1.
        e = 1.15 * hop + .75 * bass + 1.25 * lead * lerp(.5, 1., u)
        H = (base * lerp(1., 1.25, u) + tall * e * rest) * up * (1 - .7 * end)
        clap = pulse(b, claps, 9)
        L = (1.0 + .15 * clap + .80 * np.minimum(e, 1.3) * rest) * lerp(1., .92, u) + .9 * end + .25 * pulse(b, gone, 14)
        L = np.maximum(L, end * 1.5)
        rings = [(c[0], c[1], 10 + 460 * (b - k), 2 + 9 * (b - k), .8 * lerp(.35, 1., u) * math.exp(-(b - k) * 4.6), *GOLD) for k in kicks if 0 <= b - k < .9]
        T.streets(np.maximum(H, .02), L, eye(b), rings=np.array(rings) if rings else T.NO, sky=SKY_[:3] + (lerp(.36, .5, u), .5, lerp(1.1, 1.35, u), lerp(.46, .42, u), lerp(.30, .10, u)), look=(1.7, 1.7, .16, .55, 1.0, lerp(.0060, .0012, u)), t=t * 1.79)
    return paint(s, b0, b1, draw, expo=1.7)


def drop(s, b0=48., b1=52.):
    """What is left of the planet is a drop of gold over the water. The second drop of the song bursts it open: it breathes, bristles on every kick, flies apart into small ones and runs together again, on the bar; then it falls."""
    E = ears(s)
    kicks = [x / 4 for x in s.kicks if b0 <= x / 4 < b1]
    claps = [x / 4 for x in s.snares if b0 <= x / 4 < b1]
    P, Q = T.sphere(20), T.sphere(11)
    cam = keyed([(b0, .00, 5.3, 1.75, 1.45, 21), (b0 + 1, .05, 5.1, 1.60, 1.42, 21), (b0 + 1.12, .06, 6.0, 1.75, 1.45, 22), (b0 + 1.8, .10, 5.8, 1.8, 1.45, 22), (b0 + 2.02, .12, 5.2, 1.3, 1.42, 21), (b0 + 2.98, .20, 4.9, 1.1, 1.42, 21), (b0 + 3.12, .22, 6.1, 2.2, 1.40, 22), (b0 + 3.8, .29, 5.9, 2.4, 1.2, 22), (b1, .31, 5.4, 2.6, .8, 22)])

    def draw(b, i):
        t = b - b0
        X, Y = out_and_in(b, b0 + 1, b0 + 2), out_and_in(b, b0 + 3, b1 - .18, .25)
        big = lerp(.10, 1., spr(t, .10, 19.))
        quiet = 1 - min(1., X + Y)
        breath = 1 + .06 * math.sin(t * TAU * 2 - PI / 2) + .05 * E("bass", b)
        fall_ = lin(b, b1 - .20, b1) ** 2
        c = np.array([0., 1.5 - 2.6 * fall_ + .04 * math.sin(t * TAU), 0.])
        r = big * breath * (1 - .50 * X - .42 * Y)
        a = t * 1.5
        ca, sa = math.cos(a), math.sin(a)
        rot = np.array([[ca, 0, sa], [0, 1, 0], [-sa, 0, ca]])
        B = [[*c, r]]
        if X > .001:                                            # small ones all round it
            for m, d in enumerate(Q @ rot.T):
                B.append([*(c + d * (.55 + .95 * X) * (1 + .10 * math.sin(m * 2.4 + t * 9))), .30 * min(1., X * 1.5)])
        if Y > .001:                                            # a ring of them, spinning
            for m in range(11):
                w = TAU * m / 11 + t * 5.
                h = .30 * math.sin(2 * w - t * 6)
                B.append([c[0] + (.5 + 1.05 * Y) * math.cos(w), c[1] + h * Y, c[2] + (.5 + 1.05 * Y) * math.sin(w), .29 * min(1., Y * 1.5)])
        spikes = (.34 * pulse(b, [k for k in kicks if k != b0], 7.5) + .42 * math.exp(-t * 6.) * smooth(lin(t, .02, .12))) * (quiet ** 2) * (1 - fall_) * min(1., big)
        squash = 1 - .20 * sum(math.exp(-(b - k) * 9) * math.cos((b - k) * 40) for k in claps if 0 <= b - k < .5) * quiet + .5 * fall_
        W = [(.045 + .05 * E("bass", b)) * min(1., big) * (.5 + .5 * quiet), 2.7, t * 11., spikes, squash, .42]
        flash = pulse(b, kicks, 12)
        L = [6., t * 1.6, .85 + .55 * flash, 1.05, .55 + .35 * flash, 1.]
        rings = [(0, 0, .5 + 11. * (b - h), .07 + .3 * (b - h), 1.1 * z * math.exp(-(b - h) * 5.), *GOLD) for h, z in [(b0, 1.3), (b0 + 1, 1.), (b0 + 2, 1.2), (b0 + 3, 1.)] + [(k, .4) for k in kicks] if 0 <= b - h < .9]
        g = cam(b)
        T.liquid(P @ rot.T, B, W, L, round_(g[0], g[1] * (1 - .035 * pulse(b, kicks, 16, .3)), g[2], g[3], g[4]), sea=(0., .55, 0., 1.0, 0., 0., 9e9), rings=np.array(rings) if rings else T.NO, sky=SKY_[:8], t=t * 1.79)
    return paint(s, b0, b1, draw, expo=1.7)


def country(s, b0=52., b1=58.):
    """The drop hits the sea and bursts into eighteen, and every one of them runs out into its island: the whole country from high above, in the same golden lines. The beat runs out from Torshavn through all of them. Twice they fly apart, spinning, and snap back together on the bar; on the long deep note they go soft, and in the end they run together into one drop again."""
    E = ears(s)
    R = T.rocks("isles")
    n = R.n
    no, inner = R.kind[:, 0], R.kind[:, 1]
    kicks = [x / 4 for x in s.kicks if b0 <= x / 4 < b1]
    mid = np.array((-9000., 6500.))                             # of the picture
    far = np.linalg.norm(R.mid, axis=1)                         # from Torshavn
    way = R.mid - mid
    cam = keyed([(b0, -.03, 60000, 26), (b0 + .7, -.02, 74000, 27.5), (b0 + 2, .0, 71000, 27.5), (b0 + 2.14, .0, 80000, 29), (b0 + 2.85, .015, 78000, 29), (b0 + 3.02, .02, 71000, 27.5), (b0 + 4, .03, 69000, 27.5), (b0 + 4.14, .035, 82000, 30), (b0 + 4.85, .055, 80000, 30), (b0 + 5.02, .06, 71000, 27.5), (b1, .09, 56000, 25)])

    def draw(b, i):
        t = b - b0
        q = R.pile()
        X, Y = out_and_in(b, b0 + 2, b0 + 3), out_and_in(b, b0 + 4, b0 + 5)
        fly = spr(t - .02, .16, 10.) if t < 1.4 else 1.         # from the middle to where they belong
        M = 1 - smooth(lin(t, .26, .72))                        # still drops
        S_ = smooth(lin(t, 3.5, 3.72)) * (1 - smooth(lin(t, 3.88, 4.0)))   # the long deep note
        N = smooth(lin(t, 5.04, 5.42))                          # drops again
        home = 1 - smooth(lin(t, 5.32, 5.86))                   # and all into one
        go = fly * home * (1 + .26 * X + .30 * Y)
        q[:, 3] = 1 + .22 * X + .26 * Y
        q[:, 6:8] = mid + way * go
        q[:, 1] += (X * (3000 + 9000 * ((no * .618) % 1)) + Y * (3000 + 14000 * ((no * .618 + .4) % 1)))
        turn = np.where(no % 2, 1, -1) * (X * (.5 + 1.1 * (b - b0 - 2)) + Y * (.8 + 2.0 * (b - b0 - 4))) + .05 * math.sin(t * TAU)
        q[:, 4], q[:, 5] = np.cos(turn), np.sin(turn)
        light, swell = np.full(n, 1.2), np.zeros(n)
        for k in kicks:
            u = b - k
            if 0 <= u < .9:
                g = np.exp(-((far - u * 110000.) / 11000.) ** 2) * math.exp(-u * 2.)
                light += 1.0 * g
                swell += 420 * g
        beat_ = pulse(b, kicks, 7.)
        q[:, 18] = swell + 170 * math.sin(t * TAU * 2 - PI / 2) + 500 * S_
        wob = 1 - (1 - M) * (1 - N)
        q[:, 8] = 60 + (340 + .07 * R.R) * np.maximum(wob, S_)
        q[:, 9] = .00055
        q[:, 10] = t * 13. + no * 1.7
        q[:, 16] = np.clip(np.maximum(M, N) + .55 * S_, 0, 1)
        one = 1 - home                                          # they pile up to one big drop
        q[:, 17] = R.R * np.where(inner, .5, 1.05) * (1 + (.5 * (1 - fly) if t < .5 else 0)) * (1 - one) + one * (12500 - 640 * no) * np.where(inner, .5, 1.)
        q[:, 1] += one * (18 - no) * 260
        q[:, 11] = light * np.where(inner, .45, 1.)
        rings = [(0, 0, 1500 + 90000 * (b - h), 500 + 2600 * (b - h), z * math.exp(-(b - h) * 4.), *c) for h, z, c in [(b0 + v, 1.0, GOLD) for v in (2, 3, 4, 5)] + [(k, .42, TEAL) for k in kicks] if 0 <= b - h < 1.1]
        if t < .8:
            rings.append((*mid, 2000 + 110000 * t, 900 + 3000 * t, 1.5 * math.exp(-t * 6), *GOLD))
        if not rings:
            rings = T.NO
        g = cam(b)
        a = TAU * g[0]
        tilt = 15000 + 6000 * (X + Y)
        e = Eye((mid[0] + tilt * math.sin(a), g[1] * (1 - .02 * pulse(b, kicks, 16, .3)), mid[1] + tilt * math.cos(a)), to=(mid[0], 0, mid[1]), fov=g[2])
        T.slices(R, q, e, sea=(0., .0, .0, 1., 0, 0, 9e9, 0., .32, 3300., 34000., -1., 2.1), rings=np.array(rings), sky=SKY_[:8] + (1.6,), t=t * 1.79)
    return paint(s, b0, b1, draw, expo=1.7)
