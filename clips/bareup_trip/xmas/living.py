"""Bare Up, the trip: a handful of things that are alive. Every one of them stays for a while, and what the drums do happens to it."""
import math

import numpy as np

from . import midnight as M
from .air import paint
from .score import PI, TAU, Span
from .solid import *                                                                     # noqa: F401,F403
from .solid import _n                                                                    # noqa: F401

ICE, GOLD, PINK, VIOLET, MINT, FIRE = (np.array(c, float) for c in ((.16, .80, 1.25), (1.25, .80, .16), (1.30, .22, .72), (.50, .26, 1.35), (.10, 1.10, .62), (1.35, .40, .10)))


def drums(s, b0, b1):
    k, n = np.unique(np.asarray(s.kicks, float)) / 4, np.unique(np.asarray(s.snares, float)) / 4
    return [float(v) for v in k if b0 - .01 <= v < b1 - .01], [float(v) for v in n if b0 - .01 <= v < b1 - .01]


def bass(s, i):
    return float(s.Kslow[i])


# ================================================================ 27 cubes that are one cube
def away_(c, b, wide=1.):
    """The 27, each on its own way round the middle: radius, angle, height."""
    r = (2.1 + 1.9 * c.rnd[:, 0]) * wide
    return r, np.arange(27) * 2.39996 + (1.9 - .35 * r) * (b - 54) * 1.5, (c.rnd[:, 1] - .5) * 4.6 * wide


def loose(c, b, P, Q, g, wide=1.):
    """g 0: a cube; 1: a whirl of cubes, every one tumbling."""
    g = np.broadcast_to(np.asarray(g, float), (27,))
    if g.max() <= 1e-4:
        return P, Q
    P = spiral(polar(P), away_(c, b, wide), g)
    return P, np.einsum("nij,njk->nik", rot(c.ax, g * (c.rnd[:, 2] * TAU + (b - 54) * (1.5 + 3 * c.rnd[:, 3]))), Q)


def first_cube(s, b0, b1):
    """53.75: 27 cubes whirl in the dark, and every stroke pulls them closer; 56: they are one, and the drums turn it; 60: its layers spin, 63: it is wound up to nothing."""
    kicks, snares = drums(s, 56, 60)
    turns = sorted(set(kicks + snares) | {57.875, 59.375, 59.625, 59.875})
    c = Cubes(turns, seed=3, took=.115)
    d = Drums(s, b0, b1, swing=.70, push=.13, lean=.20, took=.17)
    pulls = [54., 54.75, 55., 55.5]
    build = [60 + j / 4 for j in range(12)]

    def draw(b, i):
        P, Q, on = c.at(b)
        glow = .55 * on
        if b < 56:
            g = 1 - .16 * went(b, pulls, .16) - .06 * (b - b0)
            n = c.rnd[:, 4]
            g = np.where(b > 55.62, g * (1 - smooth(lin(b, 55.62, 55.99))) ** 1.5, g) * np.ones(27)
            P, Q = loose(c, b, P, Q, g)
            glow = .25 * hit(b, pulls, 8.) + .2 * n * 0
        elif b < 60:
            e = .42 * hit(b, snares, 6.5) + .10 * hit(b, kicks, 9.)
            P = P * (1 + e)
            R = rot((.3, 1, .15), .35 * math.sin((b - 56) * PI / 2))[0]
            P, Q = P @ R.T, R[None] @ Q
        else:
            u = b - 60
            e = E_((b - 63) / .75, 2.) if b >= 63 else 0.
            lift, wide = .16 * went(b, build, .12) / 3 * (1 - e), 1 + (.045 * went(b, build, .12) + .26 * hit(b, build, 7.)) * (1 - e)
            y = np.rint(P[:, 1])
            w = np.array([1., -1., 1.])[(y + 1).astype(int)] * (.9 * u + .75 * u ** 2 + (9 * (b - 63) ** 2 if b > 63 else 0.)) * TAU * .16
            R = rot((0, 1, 0), w)
            P = np.einsum("nij,nj->ni", R, P * [wide, 1 + lift * 1.6, wide])
            Q = R @ Q
            if b >= 63:                                  # wound up
                P = P * (1 - .55 * e)
                Q = np.einsum("nij,njk->nik", rot(c.ax, e * 7. * (1 + c.rnd[:, 3])), Q)
            glow = .30 * hit(b, build, 8.) + .8 * e
        size = .5 * (1 - (.45 * E_((b - 63) / .75, 2.) if b >= 63 else 0.))
        r = lerp(9.6, 7.0, smooth(lin(b, 53.75, 56))) if b < 56 else 6.6 if b < 60 else lerp(6.6, 8.2, smooth(lin(b, 60, 62.5))) if b < 63 else lerp(8.2, 6.0, lin(b, 63, 63.75))
        cam = d(b, -.55 + .30 * (b - 53.75) * (.6 if b < 60 else 1.), .34 + .16 * math.sin((b - 54) * .7), r, to=(0, -.05, 0), roll=.06 * math.sin(b * 1.7))
        if b < 56:
            r2 = r
        show(cam, c.parts(P, Q, size=size, glow=glow, within=.85 * (1 - smooth(lin(b, 55.6, 56))) if b < 56 else .75 * smooth(lin(b, 60, 61))), reach=5.2, head=.30, near=r - 2.6, far=r + (3.6 if b < 56 or b > 60 else 2.8), floor=-2.55, roof=5.4, line=ICE * .8, shine=.55 + .9 * hit(b, sorted(kicks + snares + build), 8.) * (b >= 56), dark=.10, gloss=.7)
    paint(s, b0, b1, draw, expo=1.7)
    q = Span(s, 63.70, 64)
    q.mul(EXPO=0)


# ================================================================ a knot, all the way round and all the way in
class Knot:
    def __init__(k, m=440, p=2, q=3, R=1.36, r=.64, h=1.0):
        u = np.arange(m) / m * TAU
        k.m, k.u = m, u
        k.K = np.stack([(R + r * np.cos(q * u)) * np.cos(p * u), (R + r * np.cos(q * u)) * np.sin(p * u), -r * h * np.sin(q * u)], 1)
        k.T, k.A, k.B = frames(k.K)

    def spot(k, x):
        """Place, way ahead and the two sides at x turns round the knot."""
        i = (x % 1) * k.m
        a, f = int(i) % k.m, i - int(i)
        z = (a + 1) % k.m
        mix = lambda v: v[a] * (1 - f) + v[z] * f
        return mix(k.K), unit(mix(k.T)), unit(mix(k.A)), unit(mix(k.B))


def knot_alive(s, b0, b1):
    """64: it is there with the drop, as thick as an arm and twisted like a rope that never stops turning; lumps run through it with every kick, and at the end it swallows us."""
    k = Knot()
    kicks, snares = drums(s, b0, b1)
    d = Drums(s, b0, b1, swing=.95, push=.15, lean=.28, took=.18)
    every = sorted(kicks + snares)
    phase = lambda b: TAU * (.42 * (b - 64) + .16 * went(b, snares, .16))

    def fat(b):
        x = k.u / TAU
        w = np.zeros(k.m)
        for t in kicks:
            if 0 <= b - t < 1.2:
                for way in (1, -1):
                    y = (x - (0. if way > 0 else .5) - way * .52 * (b - t) + .5) % 1 - .5
                    w += np.exp(-(y / .035) ** 2) * math.exp(-(b - t) * 1.6)
        return w

    def draw(b, i):
        w = fat(b)
        A, B = twisted(k.A, k.B, k.u * 3 + phase(b))
        col = lambda a, j: np.where((j % 2 == 0)[:, None], GOLD, VIOLET) * np.where((a // 5) % 2 == 0, 1., .62)[:, None]
        tube = bend(k.K, A, B, .437 * (1 + .10 * bass(s, i)) * (1 + .55 * np.minimum(w, 1.4)), col, lambda a, j: .75 * np.minimum(w[a], 1.), sides=4)
        go = lin(b, b1 - .22, b1)
        far_ = lerp(7.0, 1.9, go ** 2)
        cam = d(b, -.5 + .34 * (b - 64), .28 + .22 * math.sin((b - 64) * 1.1), far_, to=np.array([0, 1.25, 0]) * go, fov=24. + 14 * go, roll=.12 * math.sin((b - 64) * 2.1) + .8 * go ** 2)
        show(cam, [turned(tube, rot((0, 0, 1), .55 * (b - 64))[0], size=max(.02, over((b - 64) / .13, 1.6)))], reach=3.2, near=5.0, far=9.2, floor=-2.75, roof=5.2, line=VIOLET * .9, shine=.5 + .9 * hit(b, every, 8.), dark=.07, gloss=.8, nearest=.05, head=.18)
    return paint(s, b0, b1, draw, expo=1.7)


def tunnel_alive(s, b0, b1):
    """68: inside it. The walls turn, every snare turns them the other way, a ring of light runs ahead of us with every drum, and the 27 cubes fly in front of us in a whirl."""
    c = Cubes([])
    kicks, snares = drums(s, b0, b1)
    d = Drums(s, b0, b1, swing=1., took=.20)
    every = sorted(kicks + snares)
    line_ = lambda z: np.stack([1.5 * np.sin(z * .21) + .5 * np.sin(z * .47), .9 * np.sin(z * .17 + 1.) + .4 * np.cos(z * .39), z], 1)
    one = lambda z: line_(np.array([float(z)]))[0]
    m, dz = 130, .15

    def draw(b, i):
        z0 = 7.5 * (b - b0) + 1.7 * went(b, kicks, .16)
        j0 = math.floor((z0 - 1.2) / dz)
        z = (j0 + np.arange(m)) * dz
        K = line_(z)
        T, A, B = frames(K, up=(0., 1., 0.), closed=False)
        side = d.side(b)
        a = (z - z0) * .20 * side + .9 * (b - b0) + .5 * went(b, snares, .2)
        A, B = twisted(A, B, a)
        n = np.floor(z / .75 + 1e-6).astype(int)
        rib = ((j0 + np.arange(m)) % 5) == 0
        ahead = z - z0
        lit = np.zeros(m)
        for t in every:
            if 0 <= b - t < .9:
                lit += np.exp(-((ahead - 2.4 - 15 * (b - t)) / .34) ** 2) * math.exp(-(b - t) * 1.3)

        def col(q, j):
            v = np.where((j % 2 == 0)[:, None], GOLD * .74, VIOLET * .62) * np.where(n[q] % 2 == 0, 1., .50)[:, None]
            return np.where(rib[q][:, None], .02, v)
        tube = bend(K, A, B, 1.55 * (1 + .07 * bass(s, i)), col, lambda q, j: 1.25 * np.minimum(lit[q], 1.2), sides=4, inside=True, closed=False)
        r = .34 + .62 * c.rnd[:, 0]
        f = np.arange(27) * 2.39996 + (b - b0) * 4.2 + 1.1 * went(b, snares, .2)
        away = 2.0 + 2.9 * c.rnd[:, 1] + .35 * np.sin(b * 2 + c.rnd[:, 2] * TAU) - .55 * hit(b, kicks, 8.)
        C0 = line_(z0 + away)
        P = C0 + np.stack([r * np.cos(f), r * np.sin(f), 0 * f], 1)
        Q = rot(c.ax, (b - b0) * (3 + 4 * c.rnd[:, 3]) + c.rnd[:, 4] * TAU)
        p, t = one(z0), one(z0 + 2.6)
        e = seat(p, t - p, (math.sin(.35 * math.sin(b * 1.9)), math.cos(.35 * math.sin(b * 1.9)), 0), 45. * (1 - .11 * hit(b, kicks, 10.)))
        show(e, [tube] + c.parts(P, Q, size=.215, glow=.22 + .35 * hit(b, every, 8.), within=.9), power=0., amb=.09, head=1.35, near=1.2, far=17., dark=.0, halo=2.2, cull=False, gloss=0., rim=(0, 0, 0), sky=(0, 0, 0), foot=(0, 0, 0), nearest=.03)
    paint(s, b0, b1, draw, expo=1.7)
    q = Span(s, b1 - .06, b1)
    q.mul(EXPO=0)


# ================================================================ a tower that is wrung
def tower_alive(s, b0, b1, split=76., fall=78.5):
    """72: a tower of slabs, each as wide as its part of the sound; every snare wrings it the other way. 76: it is three, and they plait; 78.5: we go over the top and fall down between them, faster and faster."""
    n = 48
    y1 = (np.arange(n) - (n - 1) / 2) * .165
    y2 = 4. - np.arange(150) * .165
    kicks, snares = drums(s, b0, b1)
    d = Drums(s, b0, b1, swing=.60, push=.13, lean=.16, took=.18)
    every = sorted(kicks + snares)

    def draw(b, i):
        deep = b >= fall - .3
        y = y2 if deep else y1
        n = len(y)
        q = d.side(b)
        sp = np.interp(np.abs(np.abs(y / 3.9) % 2 - (np.abs(y / 3.9) % 2 > 1) * 2 * (np.abs(y / 3.9) % 2 - 1)) * 22, np.arange(32), s.spec[i])
        sp = np.convolve(np.pad(sp, 2, mode="edge"), np.ones(5) / 5, "valid")
        z = max(0., b - 78)
        spin_ = 1.1 * (b - 72) + 1.7 * z ** 2
        wring = q * (.62 + .10 * bass(s, i)) * (1 - smooth(lin(b, 77.6, 78.2))) + .62 * smooth(lin(b, 77.6, 78.2))
        a = spin_ + y * wring + .35 * np.sin(y * 1.1 - (b - 72) * TAU * .5)
        g = over((b - split) / .30, 1.2) if b >= split else 0.
        open_ = smooth(lin(b, fall - .4, fall + .3))
        out = []
        for k in range(3 if g > 0 else 1):
            w = (.50 + .95 * np.minimum(sp, 1.1)) * (1 - .40 * min(g, 1.))
            f = a * .9 + k * TAU / 3 + y * .55 * (1 if g else 0)
            r = (1.02 + .62 * open_) * g * (1 + .22 * hit(b, kicks, 8.))
            P = np.stack([r * np.sin(f), y, r * np.cos(f)], 1)
            R = rot((0, 1, 0), a)
            c = np.stack([ICE, VIOLET * .9, ICE * .8, ICE * .4, VIOLET, ICE * .9])[[0, 0, 2, 3, 1, 1] if k != 1 else [4, 4, 1, 1, 0, 0]]
            run = np.abs(y) - 9 * since(b, every)[1] if not deep else (4 - y) - 1.2 - 16 * since(b, every)[1]
            out.append(boxes(P, np.stack([w, np.full(n, .066), w], 1), np.broadcast_to(c[None], (n, 6, 3)), R, .9 * np.maximum(sp - .55, 0) + (.25 + .5 * open_) * hit(b, every, 7.) * np.exp(-(run / .5) ** 2)))
        up = smooth(lin(b, 74, 75.6)) * (1 - smooth(lin(b, 76, 77)))
        pitch = -.18 + .85 * up + .25 * math.sin((b - 72) * 1.3) * (1 - up)
        r = 5.4 - .3 * up
        cam = d(b, .3 + .28 * (b - 72), pitch, r, to=(0, .6 * up, 0), fov=26, roll=.10 * math.sin(b * 2))
        if deep:
            u = max(0., b - fall)
            h = lerp(6.4, 3.6, lin(b, fall - .3, fall)) - 2.2 * u - 3.6 * u ** 2
            e = seat((0, h, 0), (.04 * math.sin(b * 5), -1, .04 * math.cos(b * 4)), (math.sin(b * .8), 0, math.cos(b * .8)), 44. * (1 - .10 * hit(b, kicks, 10.)))
            cam = between(cam, e, smooth(lin(b, fall - .3, fall + .12)))
            show(cam, out, power=lerp(1.05, .0, lin(b, fall - .3, fall)), reach=9., mid=(0, h - 5, 0), near=.8, far=lerp(9., 11., lin(b, fall - .3, fall)), dark=.02, gloss=.3, head=lerp(.42, 1.15, lin(b, fall - .3, fall)), halo=2.5, nearest=.05, cull=False)
        else:
            show(cam, out, reach=4.6, near=r - 2.0, far=r + 2.6, dark=.07, gloss=.6, floor=-3.95, roof=4.3, line=ICE * .7, shine=.45 + .8 * hit(b, every, 8.), head=.42)
    paint(s, b0, b1, draw, expo=1.7)
    q = Span(s, 79.90, 80)
    q.mul(EXPO=0)


# ================================================================ a whirlpool of columns, and what rises from it
def whirl_alive(s, b0, b1, rise=84.):
    """80: the ground is a whirlpool of columns; every kick sends a ring through it. 84: their tops leave them, wind up into the air and are a flower that opens and shuts. 87.5: gone with the wind."""
    r, f = [], []
    for j in range(15):
        k = 8 + 6 * j
        r.append(np.full(k, .95 + .60 * j)); f.append((np.arange(k) + .5 * (j % 2)) / k * TAU)
    r, f = np.concatenate(r), np.concatenate(f)
    n = len(r)
    kicks, snares = drums(s, b0, b1)
    d = Drums(s, b0, b1, swing=.75, push=.12, lean=.22, took=.18)
    every = sorted(kicks + snares)
    order = np.argsort(r + .001 * f)
    m = 420                                              # so many tops fly
    lead = order[:m]
    j = np.arange(m)
    v = 1 - 2 * (j + .5) / m
    q = j * PI * (3 - math.sqrt(5))
    low, high = np.array([.07, .10, .55]), PINK

    def level(b, i):
        a = f - TAU * .22 * (b - 80) - .10 * TAU * went(b, snares, .18)
        h = .55 + .55 * np.sin(3 * a + 1.15 * r)
        h = np.maximum(h, 0) ** 1.6 * (1.15 + .7 * bass(s, i))
        for t in kicks:
            u = b - t
            if 0 <= u < 1.0:
                h = h + 1.5 * np.exp(-((r - 13 * u) / .75) ** 2) * math.exp(-u * 2.2)
        return h * smooth(lin(b, 80, 80.12)) * np.clip((10.2 - r) / 2, 0, 1) + .04

    def draw(b, i):
        base = -2.0
        h = level(b, i)
        c = low + (high - low) * np.clip(h / 2.1, 0, 1)[:, None]
        W_ = np.full(n, .235)
        R = rot((0, 1, 0), f)
        P = np.stack([r * np.sin(f), base + h / 2, r * np.cos(f)], 1)
        cc = np.stack([c * .55, c * .55, c * 1.15, c * .2, c * .55, c * .55], 1)
        parts = [boxes(P, np.stack([np.minimum(.235, r * .29), h / 2, W_], 1), cc, R, .35 * np.clip(h - 1.2, 0, 1))]
        g0 = 0.
        if b >= rise:
            u = np.clip((b - rise - .55 * j / m) / .55, 0, 1)
            g = u * u * (3 - 2 * u)
            g0 = smooth(lin(b, rise, rise + 1.))
            shut = .5 + .5 * math.sin((b - 85) * TAU * .5)
            pop = 1 + .34 * np.sin(TAU * (j % 13) / 13 * 1. + 2.2 * v - (b - 84) * TAU * .75) + .24 * hit(b, kicks, 7.)
            rr = 1.75 * pop
            th = np.arccos(v)
            q_ = q * (1 + .012 * math.sin((b - 84) * 1.7)) + 1.3 * (b - 84)
            home = (r[lead], f[lead], base + h[lead] + .1)
            goal = (rr * np.sin(th), f[lead] + ((q_ - f[lead]) % TAU) + TAU, .35 + rr * np.cos(th))
            P2 = np.stack([(home[0] + (goal[0] - home[0]) * g) * np.sin(home[1] + (goal[1] - home[1]) * g), home[2] + (goal[2] - home[2]) * g + 1.3 * np.sin(PI * g), (home[0] + (goal[0] - home[0]) * g) * np.cos(home[1] + (goal[1] - home[1]) * g)], 1)
            up = P2 - np.array([0, .35, 0])
            up /= np.linalg.norm(up, axis=1, keepdims=True) + 1e-9
            up = up * g[:, None] + np.array([0, 1., 0]) * (1 - g)[:, None]
            up /= np.linalg.norm(up, axis=1, keepdims=True) + 1e-9
            sx = np.cross(up, np.array([0, 1., .001])); sx /= np.linalg.norm(sx, axis=1, keepdims=True) + 1e-9
            R2 = np.stack([sx, up, np.cross(sx, up)], 2)
            size = np.stack([np.full(m, .125), .10 + .55 * g * np.clip(pop - .7, 0, 1), np.full(m, .125)], 1) * np.clip((b - rise) / .05, 0, 1)
            col = PINK + (GOLD - PINK) * np.clip((pop - .85) * 2., 0, 1)[:, None]
            parts.append(boxes(P2, size, col, R2, .18 + .4 * hit(b, kicks, 8.)))
        flat = 1 - .72 * g0
        yaw = .2 + .36 * (b - 80)
        away = lerp(9.6, 8.2, smooth(lin(b, 80, 83.5))) if b < rise else lerp(8.2, 6.6, g0)
        pitch = lerp(1.02, .74, smooth(lin(b, 80, 83))) if b < rise else lerp(.74, .26, g0) + .16 * math.sin((b - 84) * 1.5)
        cam = d(b, yaw, pitch, away, to=(0, lerp(-1.5, .1, g0), 0), fov=27.)
        show(cam, parts, light=(-.6, .62, .35), mid=(0, -1, 0), reach=7.5, near=away - 4.2, far=away + 6.5, dark=.05, gloss=.5, halo=4.5, amb=.12 * flat + .02, floor=base - .3, roof=7.5, mirror=0., line=PINK * .8, shine=.45 + .8 * hit(b, sorted(kicks + snares), 8.), see=26.)
    return paint(s, b0, b1, draw, expo=1.75)


# ================================================================ and whole again
def last_cube(s, b0, b1):
    """92: the 27 come back in a whirl, mixed up, and every drum sets one layer right; 96: whole. 96.75 it opens once more, 97 it shuts for good."""
    kicks, snares = drums(s, 93, 95.8)
    turns = sorted(set(kicks + snares) | {94.375, 94.875, 95.125, 95.375, 95.625, 95.75})
    c = Cubes(turns, seed=5, took=.105, solve=True)
    d = Drums(s, b0, b1, swing=.70, push=.14, lean=.20, took=.17)
    pulls = [92.25, 92.5]
    every = sorted(kicks + snares)

    def draw(b, i):
        P, Q, on = c.at(b)
        glow = .55 * on
        g = 0.
        if b < 93.05:
            g = (1 - .22 * went(b, pulls, .16)) * (1 - smooth(lin(b, 92.6, 93.0)))
            P, Q = loose(c, b - 34, P, Q, g, 1.1)
        e = .30 * hit(b, snares, 6.5) + .08 * hit(b, kicks, 9.) if b < 96 else 0.
        if b >= 96:
            glow = np.full(27, .55 * hit(b, [96., 97.], 3.) + .12)
            if 96.70 < b < 97.0:
                e = 1.35 * math.sin(PI * lin(b, 96.70, 97.0)) ** .8
        P = P * (1 + e)
        R = rot((.35, 1, .1), .9 * (b - 93) * (1 if b > 93 else 0) + (2.6 * (b - 95.9) if b > 95.9 else 0.))[0]
        P, Q = P @ R.T, R[None] @ Q
        r = lerp(8.6, 6.5, smooth(lin(b, 92, 93)))
        if b >= 96:
            r = 6.1 - 1.3 * hit(b, [96., 97.], 4.) + .35 * (b - 96)
        cam = d(b, .5 - .25 * (b - 92), .36 + .12 * math.sin(b), r, to=(0, -.05, 0), roll=.05 * math.sin(b * 1.3))
        show(cam, c.parts(P, Q, glow=glow, within=.85 * (1 - smooth(lin(b, 92.6, 93))) if b < 93.1 else (.8 if b > 96 else .1)), reach=5.0, head=.30, near=r - 2.6, far=r + 3.2, floor=-2.55, roof=5.4, line=GOLD * .8, shine=.5 + .9 * hit(b, every + [96., 97.], 7.), dark=.10, gloss=.75)
    return paint(s, b0, b1, draw, expo=1.7)


def trip(s, old):
    """old: what stood between 88 and 92."""
    M.full(s)
    a = s.b0 - .01
    first_cube(s, a, 64)
    knot_alive(s, 64, 68)
    tunnel_alive(s, 68, 72)
    tower_alive(s, 72, 80)
    whirl_alive(s, 80, 88)
    old(s)
    last_cube(s, 92, s.b1)
