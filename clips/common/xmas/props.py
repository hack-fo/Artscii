"""What New Year's Eve is made of, as clouds of points in the same matching order as everything else."""
import math

import numpy as np

from .kernels import MIRROR, OY, STAR, TINSEL, TRUNK
from .shapes import revolve, speckle, tube, unit

TAU = 2 * np.pi
GOLD, SILVER, IVORY = np.array([1., .74, .26]), np.array([.95, .97, 1.05]), np.array([1., .94, .80])
MID = OY                                                     # the height everything is centred on


class Orb:
    """The mirror ball: 21 rows of flat mirrors in seven belts, with a fire inside that shows when the belts part."""
    R, ROWS, MID = .92, 21, MID

    @classmethod
    def body(cls, rng, pal, gap=.0093):
        R, rows = cls.R, cls.ROWS
        glass, core = np.array(pal.get("mirror", (1., 1., 1.04))), pal["core"]
        P, N, C, T, piece = [], [], [], [], []
        k = 0
        for row in range(rows):
            th = np.pi * (row + .5) / rows
            h = np.pi * R / rows
            cols = max(4, int(round(2 * rows * np.sin(th))))
            for j in range(cols):
                f = (j + .5 * (row % 2)) / cols * TAU
                n = np.array([np.sin(th) * np.cos(f), -np.cos(th), np.sin(th) * np.sin(f)])
                u = np.array([-np.sin(f), 0, np.cos(f)])
                v = np.cross(n, u)
                w0, w1 = (TAU * R * np.sin(np.pi * (row + a) / rows) / cols for a in (0, 1))      # narrower towards the poles
                nx, ny = max(2, int(max(w0, w1) / gap)), max(2, int(h / gap))
                a, b = np.meshgrid((np.arange(nx) + .5) / nx - .5, (np.arange(ny) + .5) / ny - .5)
                a, b = a.ravel(), b.ravel()
                up = b if v[1] > 0 else -b
                w = w0 + (w1 - w0) * (up + .5)
                p = n * R + u * (a * w)[:, None] + v * (b * h)[:, None]
                edge = np.minimum((.5 - np.abs(a)) * w, (.5 - np.abs(b)) * h)
                tilt = unit(n + rng.normal(0, .045, 3))                                              # no two hang quite the same
                c = glass * rng.uniform(.80, 1.12) * np.where(edge < .0105, .10, 1.)[:, None]
                P.append(p); N.append(unit(tilt + u * (a * .07)[:, None] + v * (b * .07)[:, None])); C.append(c)
                T.append(np.full(len(p), row // 3)); piece.append(np.full(len(p), k))
                k += 1
        P, N, C, T, piece = (np.concatenate(v) for v in (P, N, C, T, piece))
        K, S = np.full(len(P), MIRROR), np.full(len(P), .0125)
        m = 6500                                                    # the fire
        d = unit(rng.normal(0, 1, (m, 3)))
        q = np.clip(.5 + .5 * np.sin(d[:, 0] * 6 + 3 * np.sin(d[:, 1] * 5)) * np.sin(d[:, 2] * 7 + 2), 0, 1)[:, None]
        parts = [(P, N, C, K, T, S, piece), (d * R * .50, d, np.array(core[0]) * (1 - q) + np.array(core[1]) * q, np.full(m, STAR), np.full(m, 3), np.full(m, .0155),
                                             rng.integers(0, k, m))]                           # it scatters with the mirrors
        for b in range(1, 7):                                       # a band of light in every joint
            m = 1500
            th, a = np.pi * b * 3 / rows, rng.random(m) * TAU
            r = R * np.sin(th) + .010
            e = np.stack([np.cos(a), np.zeros(m), np.sin(a)], 1)
            p = e * (r + rng.normal(0, .006, m))[:, None] + np.stack([0 * a, -R * np.cos(th) + rng.normal(0, .007, m), 0 * a], 1)
            parts.append((p, e, np.array(pal["tinsel"]) * rng.uniform(.6, 1.4, (m, 1)), np.full(m, TINSEL), np.full(m, b), np.full(m, .0125), k + (a / TAU * 8).astype(int)))
            k += 8
        m = 2200                                                    # the cap and the cable
        a, t = rng.random(m) * TAU, rng.random(m)
        rope = t > .45
        r, y = np.where(rope, .014, .105), np.where(rope, R + .08 + (t - .45) / .55 * 2.6, R - .03 + t / .45 * .13)
        e = np.stack([np.cos(a), np.zeros(m), np.sin(a)], 1)
        parts.append((e * r[:, None] + np.stack([0 * a, y, 0 * a], 1), e, GOLD * rng.uniform(.6, 1.1, (m, 1)) * np.where(rope, .5, 1.)[:, None], np.full(m, TRUNK), np.full(m, 6), np.full(m, .012), k + rope))
        P, N, C, K, T, S, piece = (np.concatenate(v) for v in zip(*parts))
        return P + np.array([0, MID, 0]), N, C, K, T, S, piece

    @classmethod
    def lamps(cls, rng, count):
        """Little lights set between the mirrors, evenly all over."""
        i = np.arange(count) + .5
        y = 1 - 2 * i / count
        a, r = i * 2.39996323, np.sqrt(1 - y * y)
        return np.stack([np.cos(a) * r, y, np.sin(a) * r], 1) * cls.R * 1.008 + np.array([0, MID, 0])

    @classmethod
    def moons(cls, rng, count):
        i = np.arange(count) + .5
        y = .92 * (1 - 2 * i / count)
        a, r = i * 2.39996323, np.sqrt(1 - y * y)
        return np.stack([np.cos(a) * r, y, np.sin(a) * r], 1) * cls.R + np.array([0, MID, 0]), rng.uniform(.055, .13, count)

    @classmethod
    def level(cls, p):
        th = np.arccos(np.clip(-(p[:, 1] - MID) / np.maximum(np.linalg.norm(p - np.array([0, MID, 0]), axis=1), 1e-6), -1, 1))
        return np.minimum((th / np.pi * 7).astype(int), 6)


def _turn(p, a, axis=2):
    c, s = np.cos(a), np.sin(a)
    q = p.copy()
    i, j = [(1, 2), (0, 2), (0, 1)][axis]
    q[..., i], q[..., j] = c * p[..., i] - s * p[..., j], s * p[..., i] + c * p[..., j]
    return q


BOTTLE = np.array([(.0, .05), (.20, .06), (.33, .0), (.375, .02), (.385, .10), (.385, 1.12), (.375, 1.26), (.335, 1.44), (.262, 1.64), (.195, 1.82), (.158, 1.98),
                   (.142, 2.14), (.140, 2.30), (.158, 2.31), (.158, 2.37), (.140, 2.38), (.134, 2.44), (.10, 2.45)])
MOUTH = 2.45 + MID - 1.24                                            # where the foam comes out


def bottle(rng, m, glass=(.03, .24, .10), foil=GOLD, label=IVORY, mark=(.62, .06, .12)):
    p, n, c, th, h = revolve(rng, m, BOTTLE, glass)
    foil, label, mark = np.array(foil), np.array(label), np.array(mark)
    c = c * speckle(rng, m, .85, 1.15)
    wrap = h > 1.74 + .045 * np.sin(th * 5)                          # gold foil, crumpled
    c[wrap] = foil * (.55 + .55 * (.5 + .5 * np.sin(th * 9 + h * 31) * np.sin(h * 47 + th * 3)))[wrap, None]
    c[(np.abs(h - 2.02) < .035)] = mark
    front = np.abs(np.arctan2(np.sin(th - np.pi / 2), np.cos(th - np.pi / 2)))
    lab = (h > .30) & (h < .98) & ((front < 1.25) | (front > np.pi - 1.25))
    c[lab] = label * rng.uniform(.9, 1.05, (lab.sum(), 1))
    c[lab & ((np.abs(h - .345) < .016) | (np.abs(h - .935) < .016))] = foil
    side = np.minimum(front, np.pi - front) * .385                   # a star on the label, no words
    x, y = np.sin(th - np.pi / 2) * .385, h - .64
    a, r = np.arctan2(y, x) - np.pi / 2, np.hypot(x, y)
    a = np.abs((a + np.pi / 5) % (TAU / 5) - np.pi / 5)
    edge = .235 * np.cos(np.pi / 5) * .52 / np.maximum(np.cos(a - 1.02), .05)
    c[lab & (r < np.minimum(edge, .235)) & (side < .30)] = mark
    collar = (np.abs(h - 1.52) < .10) & (front < .75)
    c[collar] = foil * .95
    p[:, 1] += MID - 1.24
    return p, n, c, n * .06 + np.stack([p[:, 0], 0 * h, p[:, 2]], 1) * .12


def dial(rng, m, face=(.012, .016, .055), mark=IVORY, rim=GOLD, R=.99):
    """A great clock: light on a dark face, bars for the hours, no numbers. The hands are drawn on top."""
    m1 = int(m * .30)                                                # the rim: two rounds of gold with a dark groove
    a, b = rng.random(m1) * TAU, rng.random(m1) * TAU
    r = .088
    n1 = np.stack([np.cos(a) * np.cos(b), np.sin(a) * np.cos(b), np.sin(b)], 1)
    p1 = np.stack([np.cos(a) * (R + r * np.cos(b)), np.sin(a) * (R + r * np.cos(b)), r * 1.25 * np.sin(b)], 1)
    c1 = np.array(rim) * speckle(rng, m1) * np.where(np.abs(np.cos(b) + .25) < .10, .25, 1.)[:, None]
    stud = np.abs((a / TAU * 60 + .5) % 1 - .5) < .16
    c1[stud & (np.cos(b) < -.45)] = np.array(mark) * 1.25
    m2 = m - m1
    a, q = rng.random(m2) * TAU, np.sqrt(rng.random(m2)) * R
    side = np.where(rng.random(m2) < .56, 1., -1.)
    p2 = np.stack([np.cos(a) * q * side, np.sin(a) * q, side * .045], 1)
    c2 = np.array(face) * (1 + 1.4 * (q / R)[:, None] ** 3) * speckle(rng, m2)
    x, y = np.cos(a) * q, np.sin(a) * q
    f = np.arctan2(x, y) % TAU                                       # clockwise from the top
    hour, small = np.round(f / TAU * 12), np.round(f / TAU * 60)
    off, off2 = np.abs(np.sin(f - hour * TAU / 12)) * q, np.abs(np.sin(f - small * TAU / 60)) * q
    main = hour.astype(int) % 3 == 0
    c2[(off2 < .0095) & (q > .845) & (q < .905)] = np.array(mark) * .75
    c2[(off < np.where(main, .052, .030)) & (q > np.where(main, .62, .70)) & (q < .905)] = np.array(mark) * 1.2
    top = (hour.astype(int) % 12 == 0) & (q > .62) & (q < .905)      # two bars at midnight
    c2[top & (off < .098)] = np.array(mark) * 1.35
    c2[top & (off < .022)] = np.array(face)
    c2[(np.abs(q - .565) < .007) | (np.abs(q - .930) < .006)] = np.array(rim) * .8
    rays = (q < .55) & (np.abs((f / TAU * 24) % 1 - .5) < .10) & (q > .16)
    c2[rays] = np.array(rim) * .16
    n2 = np.stack([0 * a, 0 * a, side], 1)
    p, n, c = np.concatenate([p1, p2]), np.concatenate([n1, n2]), np.concatenate([c1, c2])
    d = p * np.array([.12, .12, .5])
    return p + np.array([0, MID, 0]), n, c, d


FLUTE = np.array([(.0, .0), (.30, .0), (.30, .02), (.05, .055), (.026, .12), (.022, .62), (.035, .70), (.12, .86), (.215, 1.08), (.262, 1.36), (.268, 1.66), (.240, 1.98), (.228, 2.06)])


def flutes(rng, m, wine=(1., .66, .16), glass=(.42, .52, .66), lean=.20):
    """Two glasses meeting."""
    out = []
    for s, k in ((-1, m // 2), (1, m - m // 2)):
        k1 = int(k * .92)
        p, n, c, th, h = revolve(rng, k1, FLUTE, glass)
        c = c * speckle(rng, k1)
        full = (h > .80) & (h < 1.80)
        t = np.clip((h - .8) / 1.0, 0, 1)[:, None]
        c[full] = (np.array(wine) * (.62 + .55 * t) + np.array([.18, .12, .02]))[full]
        foam = (h >= 1.80) & (h < 1.90)
        c[foam] = np.array([1.25, 1.15, .92])
        fizz = full & (rng.random(k1) < .05)
        c[fizz] = np.array([1.5, 1.35, .95])
        c[h > 2.03] = np.array([1.2, 1.22, 1.3])
        foot = h < .06                                               # clear glass: only its edge catches the light
        c[foot] = (c * np.clip((np.hypot(p[:, 0], p[:, 2]) / max(1e-6, np.hypot(p[foot][:, 0], p[foot][:, 2]).max())) ** 5 * 1.1 + .16, 0, 1.3)[:, None])[foot]
        k2 = k - k1                                                  # the top of the wine
        a, r = rng.random(k2) * TAU, np.sqrt(rng.random(k2)) * .25
        p = np.concatenate([p, np.stack([np.cos(a) * r, np.full(k2, 1.86), np.sin(a) * r], 1)])
        n = np.concatenate([n, np.tile([0., 1., 0.], (k2, 1))])
        c = np.concatenate([c, np.array([1.2, 1.05, .72]) * speckle(rng, k2)])
        p[:, 1] -= 2.0
        p, n = _turn(p, s * lean), _turn(n, s * lean)                # tops together
        p += np.array([s * .262, 2.0 + MID - 1.10, s * .05])
        out.append((p, n, c, np.stack([0 * p[:, 0] + s * .16, 0 * p[:, 0], 0 * p[:, 0]], 1)))
    return tuple(np.concatenate(v) for v in zip(*out))


def rocket(rng, m, body=(.90, .06, .16), band=GOLD, tip=(.10, .55, 1.)):
    """The kind you stand in a bottle."""
    m1, m2 = int(m * .80), int(m * .13)
    m3 = m - m1 - m2
    p, n, c, th, h = revolve(rng, m1, [(.0, .0), (.17, .0), (.27, .0), (.27, 1.25), (.34, 1.25), (.33, 1.30), (.0, 1.95)], body)
    turn = np.sin(th * 2 + h * 9) > .25
    c[turn & (h < 1.25)] = np.array(band)
    c[h >= 1.25] = np.array(tip)
    c[(np.abs(h - 1.12) < .05) | (np.abs(h - .10) < .05)] = IVORY
    c = c * speckle(rng, m1)
    a, t = rng.random(m2) * TAU, rng.random(m2)                      # the stick
    q = np.stack([np.cos(a) * .035 + .30, -1.05 + 2.0 * t, np.sin(a) * .035], 1)
    qn = np.stack([np.cos(a), 0 * a, np.sin(a)], 1)
    k = rng.integers(0, 3, m3)                                       # three fins
    u, v = rng.random(m3), rng.random(m3)
    r = .27 + .30 * u
    y = -.18 + .55 * v * (1 - u * .55) + .10 * (1 - u)
    b = k * TAU / 3 + .5
    f = np.stack([np.cos(b) * r, y, np.sin(b) * r], 1)
    fn = np.stack([-np.sin(b), 0 * b, np.cos(b)], 1)
    P = np.concatenate([p, q, f]) * .98 + np.array([0, MID - .62, 0])
    return P, np.concatenate([n, qn, fn]), np.concatenate([c, np.array([.62, .42, .22]) * speckle(rng, m2), np.array(tip) * speckle(rng, m3)]), np.concatenate([n * .06, qn * .02, fn * .04])


def party_hat(rng, m, c1=(.98, .10, .50), c2=(.10, .80, 1.), dot=GOLD):
    m1, m2 = int(m * .80), int(m * .13)
    m3 = m - m1 - m2
    k = np.sqrt(rng.random(m1))
    a = rng.random(m1) * TAU
    r, h = .80 * k, 1.95 * (1 - k)
    p = np.stack([np.cos(a) * r, h, np.sin(a) * r], 1)
    n = unit(np.stack([np.cos(a), np.full(m1, .41), np.sin(a)], 1))
    c = np.where((np.sin(a * 3 + h * 5.2) > 0)[:, None], np.array(c1), np.array(c2)) * speckle(rng, m1)
    u, v = (a / TAU * 9 + np.floor(h / .22) * .5) % 1 - .5, (h / .22) % 1 - .5
    c[(np.hypot(u * r * .7 / .11, v) < .30) & (h < 1.7)] = np.array(dot) * 1.15
    c[h < .07] = np.array(dot)
    d = unit(rng.normal(0, 1, (m2, 3)))                              # the pompom
    fl = rng.uniform(.55, 1.12, m2)[:, None]
    q = d * .23 * fl + np.array([0, 1.98, 0])
    b, w = rng.random(m3) * TAU, rng.normal(0, 1, m3)                # a frill
    f = np.stack([np.cos(b) * (.82 + .07 * np.sin(b * 22)), .02 + w * .018, np.sin(b) * (.82 + .07 * np.sin(b * 22))], 1)
    P = np.concatenate([p, q, f]) + np.array([0, MID - .98, 0])
    return P, np.concatenate([n, d, unit(f * np.array([1, .2, 1]))]), np.concatenate([c, np.array(dot) * rng.uniform(.6, 1.35, (m2, 1)), np.array(dot) * rng.uniform(.45, 1.45, (m3, 1))]), np.concatenate([n * .10, d * .12, unit(f) * .05])


COUPE = np.array([(.0, .0), (.150, .0), (.155, .012), (.03, .035), (.017, .07), (.016, .235), (.03, .265), (.12, .295), (.200, .345), (.232, .415), (.236, .455)])


class Tower:
    """A tower of champagne glasses, five storeys, on a golden tray. Every glass has its own light in the wine."""
    MID, FLOORS, S, STEP, RISE, BELTS = MID, 5, .985, .445, .428, (0, 1, 3, 5, 6)

    @classmethod
    def glasses(cls):
        """Where the outer glasses stand: x, y of the foot, z, storey."""
        out = []
        for f in range(cls.FLOORS):
            n = cls.FLOORS - f
            for i in range(n):
                for j in range(n):
                    if i in (0, n - 1) or j in (0, n - 1):
                        out.append(((i - (n - 1) / 2) * cls.STEP, cls.MID - 1.10 + f * cls.RISE, (j - (n - 1) / 2) * cls.STEP, f))
        return np.array(out)

    @classmethod
    def body(cls, rng, pal, each=2500):
        glass, wine, foam = (np.array(pal.get(k, v)) for k, v in (("glass", (.34, .37, .44)), ("wine", (.92, .50, .08)), ("foam", (1.2, .98, .58))))
        P, N, C, K, T, S, piece = [], [], [], [], [], [], []
        k = 0
        for x, y, z, f in cls.glasses():
            m1, m2, m3 = int(each * .60), int(each * .25), int(each * .15)
            p, n, c, th, h = revolve(rng, m1, COUPE, glass)
            c = c * speckle(rng, m1, .85, 1.15)
            kind = np.full(m1, MIRROR)
            full = (h > .275) & (h < .425)
            c[full] = wine * (.16 + .80 * ((h[full] - .275) / .15)[:, None] ** 1.6)
            line = np.abs(np.cos(th * 2 + .6)) ** 14                 # a highlight down the side of the bowl
            c[full] += (np.array([.55, .50, .40]) * line[:, None])[full]
            kind[full] = 4
            edge = h > .440
            c[edge], kind[edge] = np.array([1.3, 1.25, 1.1]), TINSEL
            part = np.where(h > .25, (th / TAU * 4).astype(int) % 4, 4 + (h < .05))
            a, r = rng.random(m2) * TAU, np.sqrt(rng.random(m2)) * .222         # the wine, seen from above
            q = np.stack([np.cos(a) * r, np.full(m2, .425), np.sin(a) * r], 1)
            fizz = rng.random(m2) < .05 + .55 * (r > .200)
            c2 = np.where(fizz[:, None], foam * .9, wine * (.95 - .55 * (r / .222) ** 2)[:, None]) * rng.uniform(.8, 1.15, (m2, 1))
            a3, w = rng.random(m3) * TAU, rng.normal(0, 1, (m3, 2))              # the rim, a thin line of light
            e = np.stack([np.cos(a3), 0 * a3, np.sin(a3)], 1)
            p = np.concatenate([p, q, e * (.236 + w[:, :1] * .003) + np.array([0, .455, 0])]) * cls.S + np.array([x, y, z])
            P.append(p); N.append(np.concatenate([n, np.tile([0., 1., 0.], (m2, 1)), unit(e + np.array([0, .5, 0]))]))
            C.append(np.concatenate([c, c2, np.array([1.15, 1.08, .92]) * rng.uniform(.5, 1.4, (m3, 1))]))
            K.append(np.concatenate([kind, np.full(m2, 4), np.full(m3, TINSEL)])); T.append(np.full(len(p), cls.BELTS[int(f)])); S.append(np.full(len(p), .0135))
            piece.append(k + np.concatenate([part, (a / TAU * 4).astype(int) % 4, (a3 / TAU * 4).astype(int) % 4]))
            k += 6
        m = 15000                                                   # the tray, and the fluted bowl under it
        u, a = rng.random(m), rng.random(m) * TAU
        top = u < .42
        R = cls.STEP * 2 + .235
        q = np.where(top, np.sqrt(rng.random(m)), 1 - ((u - .42) / .58) ** 1.6)
        sq = R * (1 / np.maximum(np.abs(np.cos(a)) ** 6 + np.abs(np.sin(a)) ** 6, 1e-6) ** (1 / 6.)) * 1.06                  # a square with round corners
        r = q * sq
        y = np.where(top, 0., -.03 - .42 * np.sqrt(np.maximum(1 - q ** 2, 0)))
        c = GOLD * np.where(top, .20, .46 + .50 * np.cos(a * 32))[:, None] * rng.uniform(.8, 1.15, (m, 1))
        edge = top & (q > .965)
        c[edge] = GOLD * 1.25
        P.append(np.stack([np.cos(a) * r, y + cls.MID - 1.115, np.sin(a) * r], 1)); N.append(unit(np.where(top[:, None], np.array([0., 1., 0.]), np.stack([np.cos(a) * q, -np.sqrt(np.maximum(1 - q ** 2, 0)) - .15, np.sin(a) * q], 1))))
        C.append(c); K.append(np.full(m, MIRROR)); T.append(np.zeros(m, int)); S.append(np.full(m, .0145)); piece.append(k + (a / TAU * 24).astype(int) % 24)
        return tuple(np.concatenate(v) for v in (P, N, C, K, T, S, piece))

    @classmethod
    def lamps(cls, rng, count):
        """In the wine: four lights a glass, and what is left over along the edge of the tray."""
        g = cls.glasses()
        out = [(x + math.cos(a) * .10, y + .40 * cls.S, z + math.sin(a) * .10) for x, y, z, f in g for a in np.arange(4) * TAU / 4 + .4]
        n = count - len(out)
        R = (cls.STEP * 2 + .235) * 1.06
        out += [(R * math.cos(a) / max(abs(math.cos(a)), abs(math.sin(a))) * .97, cls.MID - 1.115, R * math.sin(a) / max(abs(math.cos(a)), abs(math.sin(a))) * .97) for a in np.arange(n) * TAU / max(n, 1)]
        return np.array(out)[:count]

    @classmethod
    def moons(cls, rng, count):
        """Bubbles."""
        g = cls.glasses()
        g = g[rng.integers(0, len(g), count)]
        return g[:, :3] + np.stack([rng.uniform(-.1, .1, count), rng.uniform(.35, .6, count), rng.uniform(-.1, .1, count)], 1), rng.uniform(.03, .08, count)

    @classmethod
    def level(cls, p):
        return np.array(cls.BELTS)[np.clip(((p[:, 1] - cls.MID + 1.10) / cls.RISE).astype(int), 0, cls.FLOORS - 1)]


class Crystal(Orb):
    """A ball of 320 lit crystal triangles in a dark frame, the kind that comes down a mast at midnight."""
    R, MID = .95, MID

    @classmethod
    def faces(cls, f=4):
        g = (1 + 5 ** .5) / 2
        V = unit(np.array([(-1, g, 0), (1, g, 0), (-1, -g, 0), (1, -g, 0), (0, -1, g), (0, 1, g), (0, -1, -g), (0, 1, -g), (g, 0, -1), (g, 0, 1), (-g, 0, -1), (-g, 0, 1)], float))
        F = [(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6), (7, 1, 8), (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1)]
        out = []
        for a, b, c in F:
            at = lambda i, j: unit((V[a] * (f - i - j) + V[b] * i + V[c] * j)[None])[0]
            for i in range(f):
                for j in range(f - i):
                    out.append((at(i, j), at(i + 1, j), at(i, j + 1)))
                    if i + j < f - 1:
                        out.append((at(i + 1, j), at(i + 1, j + 1), at(i, j + 1)))
        return np.array(out)

    @classmethod
    def body(cls, rng, pal, each=330):
        R = cls.R
        glass, frame, core = np.array(pal.get("crystal", (.58, .60, .72))), np.array(pal.get("frame", (.10, .10, .16))), pal["core"]
        P, N, C, K, T, S, piece = [], [], [], [], [], [], []
        F = cls.faces()
        for k, tri in enumerate(F):
            u, v = rng.random(each), rng.random(each)
            flip = u + v > 1
            u, v = np.where(flip, 1 - u, u), np.where(flip, 1 - v, v)
            w = np.stack([1 - u - v, u, v], 1)
            mid = unit(tri.mean(0)[None])[0]
            q = w.min(1) * 3                                         # 0 along the frame .. 1 in the middle
            p = (w @ tri) * R + mid * (.050 * np.minimum(q * 2.2, 1.))[:, None]        # cut like a gem: a flat face with bevels
            side = tri[(w.argmin(1) + 1) % 3] + tri[(w.argmin(1) + 2) % 3] - 2 * tri[w.argmin(1)]
            n = unit(np.where((q > .45)[:, None], mid, mid + unit(side) * .55))
            c = np.where((q < .10)[:, None], frame, glass * rng.uniform(.85, 1.1) * (.85 + .3 * q)[:, None])
            P.append(p); N.append(n); C.append(c); K.append(np.where(q < .10, TINSEL, MIRROR)); S.append(np.full(each, .0150)); piece.append(np.full(each, k))
            T.append(np.full(each, cls.level((mid * R + np.array([0, cls.MID, 0]))[None])[0]))
        k = len(F)
        m = 6500                                                    # the fire inside
        d = unit(rng.normal(0, 1, (m, 3)))
        q = np.clip(.5 + .5 * np.sin(d[:, 0] * 6 + 3 * np.sin(d[:, 1] * 5)) * np.sin(d[:, 2] * 7 + 2), 0, 1)[:, None]
        P.append(d * R * .50); N.append(d); C.append(np.array(core[0]) * (1 - q) + np.array(core[1]) * q); K.append(np.full(m, STAR)); T.append(np.full(m, 3)); S.append(np.full(m, .0155)); piece.append(rng.integers(0, k, m))
        m = 2200                                                    # the cap and the mast
        a, t = rng.random(m) * TAU, rng.random(m)
        rope = t > .45
        r, y = np.where(rope, .022, .120), np.where(rope, R + .08 + (t - .45) / .55 * 2.6, R - .03 + t / .45 * .13)
        e = np.stack([np.cos(a), np.zeros(m), np.sin(a)], 1)
        P.append(e * r[:, None] + np.stack([0 * a, y, 0 * a], 1)); N.append(e); C.append(SILVER * rng.uniform(.6, 1.1, (m, 1)) * np.where(rope, .5, 1.)[:, None]); K.append(np.full(m, TRUNK)); T.append(np.full(m, 6)); S.append(np.full(m, .012)); piece.append(k + rope)
        P, N, C, K, T, S, piece = (np.concatenate(v) for v in (P, N, C, K, T, S, piece))
        return P + np.array([0, cls.MID, 0]), N, C, K, T, S, piece

    @classmethod
    def lamps(cls, rng, count):
        """One behind every pane; the rest sit in the joints."""
        F = cls.faces()
        a = unit(F.mean(1)) * (cls.R + .052)
        b = unit(F.reshape(-1, 3)[rng.permutation(len(F) * 3)[:max(count - len(a), 0)]]) * (cls.R + .01)
        return np.concatenate([a, b])[:count] + np.array([0, cls.MID, 0])


def star(rng, m, R=1.12, col=GOLD, back=(.95, .28, .55)):
    """A five-pointed star of folded foil."""
    k = rng.integers(0, 10, m)
    a0 = np.pi / 2 + k * np.pi / 5
    a1 = a0 + np.pi / 5
    ra, rb = np.where(k % 2 == 0, R, R * .43), np.where(k % 2 == 0, R * .43, R)
    A = np.stack([np.cos(a0) * ra, np.sin(a0) * ra, 0 * a0], 1)
    B = np.stack([np.cos(a1) * rb, np.sin(a1) * rb, 0 * a0], 1)
    side = np.where(rng.random(m) < .5, 1., -1.)
    O = np.stack([0 * a0, 0 * a0, side * R * .30], 1)
    u, v = rng.random(m), rng.random(m)
    f = u + v > 1
    u[f], v[f] = 1 - u[f], 1 - v[f]
    p = O + (A - O) * u[:, None] + (B - O) * v[:, None]
    n = unit(np.cross(A - O, B - O))
    n = np.where((n[:, 2] * side)[:, None] < 0, -n, n)
    c = np.array(col) * speckle(rng, m)
    ridge = np.minimum(np.minimum(u, v), 1 - u - v) < .014
    c[ridge] = np.array([1.3, 1.2, .9])
    x = (u + v) * 5
    c[(np.abs(x % 1 - .5) < .07) & ~ridge] *= .55
    return p + np.array([0, MID - .05, 0]), n, c, p * .14


GLOSS = dict(tree=1., bottle=.42, dial=.10, flutes=.40, rocket=.25, hat=.12, star=.50, words=.30)
