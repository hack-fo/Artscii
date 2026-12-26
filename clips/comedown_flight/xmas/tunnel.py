"""The tunnel under the sea between Streymoy and Eysturoy, and the round hall in the middle of it: rays that march through a winding pipe. Everything only makes light; the letters come from the same press as always."""
import math

import numpy as np
from numba import njit

from .ctrip_fx import _fr, _h, _ray, _sat, _ss
from .kernels import JIT_OPTS

PI, TAU = math.pi, 2 * math.pi
ROCKM, ROADM, WALLM, LAMPM, METAL, FOLKM, FXM, WIREM = 2, 3, 5, 7, 8, 9, 11, 12
RAD, YC = 5.7, 1.7                                              # the pipe: a circle of that radius, its middle that high above the road
# the hall: a pipe bent into a ring round a pillar of rock. RING: how far its middle is from the middle of the pillar; THICK: its radius
RING, THICK, HALLY = 18.5, 9.8, 1.4
FOLK, NFOLK = 12.4, 46                                          # the ring of steel people, hand in hand: radius, how many


def noise(n=512, seed=5, rough=.62, octaves=7):
    """Rock: a tile without seams."""
    r = np.random.default_rng(seed)
    out, a = np.zeros((n, n), np.float32), 1.
    for o in range(octaves):
        m = 4 << o
        if m > n:
            break
        g = r.random((m, m), dtype=np.float32)
        x = np.arange(n) * m / n
        i, f = x.astype(int), (x % 1).astype(np.float32)
        f = f * f * (3 - 2 * f)
        j = (i + 1) % m
        h = g[:, i] * (1 - f) + g[:, j] * f
        h = h[i] * (1 - f)[:, None] + h[j] * f[:, None]
        out += a * np.abs(h * 2 - 1) if o < 4 else a * h
        a *= rough
    out -= out.min()
    return out / out.max()


def lay(yaw, pitch, twist, wide, start=(0., 0., 0.)):
    """The way of the tunnel, metre by metre. yaw, pitch, twist (radians), wide (1: as built): one number for every metre. Gives rows of place, forward, right, up, twist, wide."""
    n = len(yaw)
    f = np.stack([np.sin(yaw) * np.cos(pitch), np.sin(pitch), -np.cos(yaw) * np.cos(pitch)], 1)
    c = np.concatenate([[np.asarray(start, float)], np.asarray(start, float) + np.cumsum((f[:-1] + f[1:]) / 2, 0)])
    r = np.stack([np.cos(yaw), np.zeros(n), np.sin(yaw)], 1)
    u = np.cross(r, f)
    return np.concatenate([c, f, r, u, twist[:, None], wide[:, None]], 1).astype(np.float32)


@njit(inline="always", fastmath=True)
def _tex(tex, u, v):
    """The rock at u, v (one tile is 1 wide)."""
    n = tex.shape[0]
    x, y = _fr(u) * n, _fr(v) * n
    i, j = int(x) % n, int(y) % n
    a, b = x - math.floor(x), y - math.floor(y)
    p, q = (i + 1) % n, (j + 1) % n
    return (tex[j, i] * (1 - a) + tex[j, p] * a) * (1 - b) + (tex[q, i] * (1 - a) + tex[q, p] * a) * b


@njit(inline="always", fastmath=True)
def _cover(x, half, px):
    return _sat((half - abs(x)) / px + .5) * min(1., 2 * half / px)


@njit(inline="always", fastmath=True)
def _seg(px, py, ax, ay, bx, by):
    dx, dy = bx - ax, by - ay
    t = _sat(((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy))
    return math.sqrt((px - ax - dx * t) ** 2 + (py - ay - dy * t) ** 2)


@njit(inline="always", fastmath=True)
def _taper(ax, y, y0, w0, y1, w1):
    """A trapezoid: half as wide as w0 at the height y0, w1 at y1 (y0 above y1)."""
    u = _sat((y0 - y) / (y0 - y1))
    return max(ax - (w0 + (w1 - w0) * u), max(y - y0, y1 - y))


@njit(inline="always", fastmath=True)
def _figure(x, y, sway, arms, hop, spread, half, kind, tall):
    """How far a point is from a person of steel who holds the hands of both neighbours (below 0: inside). Metres; x from the middle of the figure. kind: 1 in a skirt, 2 with a cap, 3 with a tail of hair."""
    y -= hop
    x -= sway * _sat(y / 1.7)
    ax = abs(x)
    s = tall
    hx, hy = x - sway * .22, y - 1.70 * s
    d = math.sqrt(hx * hx * 1.35 + hy * hy) - .165
    d = min(d, _seg(ax, y, 0., 1.52 * s, 0., 1.38 * s) - .06)
    d = min(d, _taper(ax, y, 1.43 * s, .225, .96, .135) - .03)
    d = min(d, _seg(ax, y, .05, .96, .08, .88) - .115)
    kx, ky = .10 + spread * .75, .47 - hop * .30
    d = min(d, _seg(ax, y, .085, .88, kx, ky) - .088)
    d = min(d, _seg(ax, y, kx, ky, .085 + spread, .06 - hop) - .066)
    d = min(d, _seg(ax, y, .085 + spread, .05 - hop, .19 + spread, .035 - hop) - .045)
    ex, ey = half * .56, lerp_(1.22 * s, arms, .38)
    d = min(d, _seg(ax, y, .20, 1.36 * s, ex, ey) - .062)
    d = min(d, _seg(ax, y, ex, ey, half, arms) - .052)
    if kind == 1:
        d = min(d, _taper(ax, y, .98, .14, .50, .33 + spread * .5) - .02)
    elif kind == 2:
        d = min(d, _seg(hx, hy, -.13, .10, .27, .085) - .035)
    elif kind == 3:
        d = min(d, _seg(hx, hy, -.12, .06, -.26, -.24) - .055)
    return d


@njit(inline="always", fastmath=True)
def lerp_(a, b, t):
    return a + (b - a) * t


@njit(inline="always", fastmath=True)
def _march(way, hall, ox, oy, oz, dx, dy, dz, s, t, far, most, bulge, nb):
    """One ray. s: how far along the tunnel it starts. Gives how far it went, where along the tunnel it is, what it struck (0 nothing, 1 the tunnel's wall, 2 its road, 3 the hall, 4 the hall's road, 5 6 the side tunnels, 7 their roads) and where there."""
    n = len(way) - 2
    kind, u, v = 0, 0., 0.
    near = hall[3] > .5
    hx, hy, hz = hall[0], hall[1], hall[2]
    for k in range(most):
        x, y, z = ox + dx * t, oy + dy * t, oz + dz * t
        D, kind, u, v = -1e9, 0, 0., 0.
        if s < hall[4]:
            i = int(s)
            i = 0 if i < 0 else n if i > n else i
            f = s - i
            qx, qy, qz = x - way[i, 0], y - way[i, 1], z - way[i, 2]
            s2 = i + qx * way[i, 3] + qy * way[i, 4] + qz * way[i, 5]
            s = s2 if abs(s2 - s) < 12. else s + (12. if s2 > s else -12.)
            i = int(s)
            i = 0 if i < 0 else n if i > n else i
            f = s - i
            g = 1 - f
            j = i + 1
            qx, qy, qz = x - way[i, 0] * g - way[j, 0] * f, y - way[i, 1] * g - way[j, 1] * f, z - way[i, 2] * g - way[j, 2] * f
            a = qx * (way[i, 6] * g + way[j, 6] * f) + qy * (way[i, 7] * g + way[j, 7] * f) + qz * (way[i, 8] * g + way[j, 8] * f)
            b = qx * (way[i, 9] * g + way[j, 9] * f) + qy * (way[i, 10] * g + way[j, 10] * f) + qz * (way[i, 11] * g + way[j, 11] * f)
            tw = way[i, 12] * g + way[j, 12] * f
            if tw != 0.:                                        # the pipe turns round its own middle
                c, e = math.cos(tw), math.sin(tw)
                b -= 2.6
                a, b = a * c + b * e, b * c - a * e + 2.6
            R = RAD * (way[i, 13] * g + way[j, 13] * f)
            for q in range(nb):
                e = (s - bulge[q, 0]) / bulge[q, 1]
                if abs(e) < 3:
                    R += bulge[q, 2] * math.exp(-e * e)
            r = math.sqrt(a * a + (b - YC) ** 2)
            D = R - r
            kind = 1
            if b < D:
                D, kind = b, 2
            u, v = a, b
            if s > hall[4] - 1.:
                D = -1e9
        if near:
            X, Y, Z = x - hx, y - hy, z - hz
            r = math.sqrt(X * X + Z * Z)
            e = THICK - math.sqrt((r - RING) ** 2 + (Y - HALLY) ** 2)
            q = 3
            if Y < e:
                e, q = Y, 4
            if e > D:
                D, kind, u, v = e, q, r, Y
            for w in range(2):                                  # the two other ways out
                ex, ez = hall[6 + 2 * w], hall[7 + 2 * w]
                al = X * ex + Z * ez
                if al > RING:
                    ac = -X * ez + Z * ex
                    e = RAD - math.sqrt(ac * ac + (Y - YC) ** 2)
                    q = 5 + w
                    if Y < e:
                        e, q = Y, 7 + w
                    if e > D:
                        D, kind, u, v = e, q, al, ac
        if D < .004 + .0009 * t:
            return t, s, kind, u, v
        t += max(D * .92, .02)
        if t > far:
            return far, s, 0, 0., 0.
    return t, s, kind, u, v


@njit(inline="always", fastmath=True)
def _paint(way, hall, o, puls, np_, lev, tex, rtex, pals, x, y, z, dx, dy, dz, t, s, kind, u, v, px, first):
    """The light that comes from a place that was struck. Gives r, g, b and what it is made of."""
    R = G = B = 0.
    m = FXM
    wire, rock, lamps, time = o[0], o[1], o[2], o[3]
    if kind == 0:
        return 0., 0., 0., 0
    if kind <= 2:
        fog = math.exp(-t * o[4])
        i = int(s)
        i = 0 if i < 0 else len(way) - 2 if i > len(way) - 2 else i
        R0 = RAD * way[i, 13]
        if kind == 1:
            r = math.sqrt(u * u + (v - YC) ** 2) + 1e-6
            nu, nv = -u / r, -(v - YC) / r
            a = math.atan2(u, v - YC)
        else:
            nu, nv, a = 0., 1., 0.
        tw = way[i, 12]
        c, e = math.cos(tw), math.sin(tw)
        wu, wv = nu * c - nv * e, nv * c + nu * e               # back into the upright frame
        nd = abs((wu * way[i, 6] + wv * way[i, 9]) * dx + (wu * way[i, 7] + wv * way[i, 10]) * dy + (wu * way[i, 8] + wv * way[i, 11]) * dz)
        fd = abs(dx * way[i, 3] + dy * way[i, 4] + dz * way[i, 5])
        ps = px * (fd / max(nd, .03) + 1.) + o[5]               # how much of the way one point of the picture covers, and how far we get while the picture is taken
        rows = (_fr(s / 8. + .5) - .5) * 8.
        g = _cover(rows, .055, ps)
        if kind == 1:
            arc = a * R0
            n = 2 * PI * 5.7 / 17.
            q = (_fr(a * 5.7 / n + .5) - .5) * n * R0 / 5.7
            g = max(g, _cover(q, .045, px * 1.2))
            k = _tex(tex, s * .031, arc * .040)
            e = _tex(tex, s * .031 + .006, arc * .040 + .009)
            body = rock * (.35 + 2.2 * max(0., k - e + .12)) * (.35 + .65 * k)
            m = WIREM if g > .35 else ROCKM
            la = abs(abs(a) - .46) * R0                         # two rows of lamps under the roof
            l = _cover(la, .16, px * 1.1) * _cover((_fr(s / 8.) - .5) * 8., .95, ps)
            if l > .01:
                w = lamps * l * (.25 + 1.1 * lev[int(s / 8.) % len(lev)])
                R, G, B = R + w * pals[1, 0], G + w * pals[1, 1], B + w * pals[1, 2]
                if l > .4:
                    m = LAMPM
            low = _ss(1.25, 1.0, abs(v - .62) / .45) * _cover((_fr(s / 4.) - .5) * 4., .10, ps)      # marks along the foot of the wall: they show how loud it is
            w = low * 1.8 * lev[int(s / 4.) % len(lev)]
            R, G, B = R + w * pals[2, 0], G + w * pals[2, 1], B + w * pals[2, 2]
        else:
            body = .10 * rock
            e = _cover(u, .10, px * 1.3) * _cover((_fr(s / 12.) - .5) * 12., 2.2, ps)
            q = _cover(abs(u) - 4.1, .09, px * 1.3)
            w = 1.0 * max(e, q)
            R, G, B = R + w * pals[3, 0], G + w * pals[3, 1], B + w * pals[3, 2]
            m = LAMPM if w > .5 else ROADM
            g *= .35
        w = wire * g
        R, G, B = R + w * pals[0, 0] + body * pals[4, 0], G + w * pals[0, 1] + body * pals[4, 1], B + w * pals[0, 2] + body * pals[4, 2]
        for k in range(np_):                                    # rings of light: place, how wide, colour, how far their light falls on the walls
            e = s - puls[k, 0]
            if abs(e) > puls[k, 5] * 4 + ps * 2:
                continue
            c = _cover(e, puls[k, 1], ps)
            q = math.exp(-abs(e) / puls[k, 5]) * puls[k, 6] * (.25 + 1.5 * g + 2.2 * body)
            w = c * puls[k, 7] + q
            R, G, B = R + w * puls[k, 2], G + w * puls[k, 3], B + w * puls[k, 4]
            if c > .35:
                m = FXM if kind == 2 else LAMPM
        return R * fog, G * fog, B * fog, m
    # the hall
    X, Y, Z = x - hall[0], y - hall[1], z - hall[2]
    r = math.sqrt(X * X + Z * Z)
    an = math.atan2(Z, X)
    fog = math.exp(-t * .006)
    base = _ss(o[8] + .9, o[8] - .5, 0.)                        # unused: keeps the numbers warm
    if kind == 3:
        th = math.atan2(Y - HALLY, RING - r)                    # 0: the waist of the pillar, a quarter turn: right under the roof, a half: the outer wall
        k = _tex(tex, an * 7. / TAU, th * .30 + .13)
        e = _tex(tex, an * 7. / TAU + .004, th * .30 + .13 - .016)
        relief = max(.0, .42 + 4.6 * (k - e))
        up = max(0., th + .15)
        reach = o[7]                                            # how far up (and over the roof) the light of the lamps at its foot comes
        fall = math.exp(-up / max(.05, reach)) + .30 * _ss(reach + .25, reach, up)
        rib = .5 + .5 * math.cos(an * 24. + 1.2 * math.sin(th * 2.))
        rib = .30 + .70 * rib * rib
        out = _ss(1.7, 2.9, up)
        w = o[6] * fall * rib * relief * (1 - .55 * out)
        q = _ss(.0, 1.25, up)                                   # blue at the foot, green under the roof
        f = _fr(an / TAU * 2. + o[9])
        p = _ss(.0, .18, f) * _ss(.62, .40, f) * o[10]          # a stretch of another colour that goes round
        for c in range(3):
            g = pals[5, c] * (1 - q) + pals[6, c] * q
            g = g * (1 - p) + pals[7, c] * p
            if c == 0:
                R += g * w
            elif c == 1:
                G += g * w
            else:
                B += g * w
        lam = _cover((_fr(an * 24. / TAU) - .5) * TAU * r / 24., .34, px * 1.4) * _ss(.75, .55, Y) * (r < RING)
        w = lam * 2.6 * o[6]
        R, G, B = R + w * .75, G + w * 1., B + w * 1.
        m = LAMPM if lam > .4 else ROCKM if R + G + B > .22 else WALLM
        crack = o[11]                                           # the rock breaks: seams full of light
        if crack > 0 and r < RING + 2.:
            k = _tex(rtex, an * 6. / TAU + .37, th * .55 + .41) - .5       # twenty-four seams between the ribs, all the way round, each a little crooked; they climb from the foot
            e = abs(_fr(an * 24. / TAU + .5 + .34 * k) - .5) * TAU * r / 24.
            w = _cover(e, .025 + .15 * crack * crack, px * 1.4) * _ss(2.6 * crack + .25, 2.6 * crack - .25, up) * min(1., crack * 3) * 2.2
            R, G, B = R + w * .45, G + w * .95, B + w * 1.
            if w > .5:
                m = LAMPM
        g = _cover((_fr(up / .24 + o[12]) - .5) * .24 * THICK, .06, px * 1.6) * wire * .30
        R, G, B = R + g * pals[0, 0], G + g * pals[0, 1], B + g * pals[0, 2]
        return R * fog, G * fog, B * fog, m
    if kind == 4:
        w = 0.
        w = max(w, _cover(r - 13.7, .10, px * 1.6))
        w = max(w, _cover(r - 25.2, .10, px * 1.6))
        w = max(w, _cover(r - 19.4, .08, px * 1.6) * _cover((_fr(an * 30. / TAU) - .5) * TAU * r / 30., 1.2, px * 2))
        w *= 1.2 * o[13]
        e = _cover((_fr(r / 2.4) - .5) * 2.4, .03, px * 2) * .16 * wire
        q = .06 * o[6] * math.exp(-max(0., r - 9.) * .16)
        R, G, B = w * pals[3, 0] + e * pals[0, 0] + q * pals[5, 0], w * pals[3, 1] + e * pals[0, 1] + q * pals[5, 1], w * pals[3, 2] + e * pals[0, 2] + q * pals[5, 2]
        return R * fog, G * fog, B * fog, LAMPM if w > .5 else ROADM
    # the other ways out: pipes like ours, straight. u: how far from the middle of the hall; v: across
    fog = math.exp(-max(0., u - RING) * .018 - t * .004)
    g = _cover((_fr(u / 8. + .5) - .5) * 8., .06, px * 6 + .1)
    if kind <= 6:
        a = math.atan2(v, Y - YC)
        n = 2 * PI * 5.7 / 17.
        g = max(g, _cover((_fr(a * 5.7 / n + .5) - .5) * n, .05, px * 1.5))
        l = _cover(abs(abs(a) - .46) * RAD, .16, px * 1.5) * _cover((_fr(u / 8.) - .5) * 8., .95, px * 6 + .1) * lamps * .8
    else:
        g *= .3
        l = .8 * max(_cover(v, .10, px * 2) * _cover((_fr(u / 12.) - .5) * 12., 2.2, px * 6), _cover(abs(v) - 4.1, .09, px * 2))
    w = wire * g * .8 * o[13]
    l *= o[13]
    return (w * pals[0, 0] + l * pals[1, 0]) * fog, (w * pals[0, 1] + l * pals[1, 1]) * fog, (w * pals[0, 2] + l * pals[1, 2]) * fog, LAMPM if l > .4 else WIREM


@njit(**JIT_OPTS)
def k_tunnel(a, m, z, way, hall, s0, cam, o, puls, bulge, lev, tex, rtex, pals, folk):
    """The whole picture. hall: middle (3), whether it can be seen, where our tunnel ends, 0, the directions of the two other ways out. folk: sway, arms, hop, spread, how far the ring has turned, light on their edges, shown, 0."""
    H, W = m.shape
    foc = cam[12]
    n_, nb = len(puls), len(bulge)
    far = o[14]
    for y in range(H):
        for x in range(W):
            dx, dy, dz = _ray(x, y, cam)
            t, s, kind, u, v = _march(way, hall, cam[0], cam[1], cam[2], dx, dy, dz, s0, .05, far, 110, bulge, nb)
            px = t / foc
            X, Y, Z = cam[0] + dx * t, cam[1] + dy * t, cam[2] + dz * t
            R, G, B, q = _paint(way, hall, o, puls, n_, lev, tex, rtex, pals, X, Y, Z, dx, dy, dz, t, s, kind, u, v, px, True)
            if kind == 2 or kind == 4:                          # the road is wet
                if kind == 2:
                    i = min(len(way) - 1, max(0, int(s)))
                    c, e = math.cos(way[i, 12]), math.sin(way[i, 12])
                    nx, ny, nz = way[i, 9] * c - way[i, 6] * e, way[i, 10] * c - way[i, 7] * e, way[i, 11] * c - way[i, 8] * e
                else:
                    nx, ny, nz = 0., 1., 0.
                k = _tex(tex, X * .11, Z * .11) - .5
                nx, nz = nx + .05 * k, nz + .05 * (_tex(tex, X * .13 + .4, Z * .09) - .5)
                d = dx * nx + dy * ny + dz * nz
                ex, ey, ez = dx - 2 * d * nx, dy - 2 * d * ny, dz - 2 * d * nz
                e = 1 / math.sqrt(ex * ex + ey * ey + ez * ez)
                ex, ey, ez = ex * e, ey * e, ez * e
                t2, s2, k2, u2, v2 = _march(way, hall, X + nx * .05, Y + ny * .05, Z + nz * .05, ex, ey, ez, s, .06, 90., 40, bulge, nb)
                if k2 == 1 or k2 == 3 or k2 == 5 or k2 == 6:
                    r2, g2, b2, _ = _paint(way, hall, o, puls, n_, lev, tex, rtex, pals, X + ex * t2, Y + ey * t2, Z + ez * t2, ex, ey, ez, t + t2, s2, k2, u2, v2, (t + t2) / foc, False)
                    f = (.20 + .60 * (1 - min(1., abs(d))) ** 2) * o[15]
                    R, G, B = R + r2 * f, G + g2 * f, B + b2 * f
            if hall[3] > .5 and folk[6] > 0:                    # the steel people stand between the road and the pillar
                ox, oz = cam[0] - hall[0], cam[2] - hall[2]
                A = dx * dx + dz * dz
                b = ox * dx + oz * dz
                C = ox * ox + oz * oz - FOLK * FOLK
                D = b * b - A * C
                if D > 0 and A > 1e-9:
                    D = math.sqrt(D)
                    for k in range(2):
                        tt = (-b + (D if k else -D)) / A
                        if tt < .1 or tt > t:
                            continue
                        yy = cam[1] + dy * tt - hall[1]
                        if yy < -.05 or yy > 2.7:
                            continue
                        an = math.atan2(oz + dz * tt, ox + dx * tt) / TAU + folk[4]
                        i = math.floor(an * NFOLK)
                        half = PI * FOLK / NFOLK
                        xx = (an * NFOLK - i - .5) * 2 * half
                        odd = 1. if int(i) % 2 == 0 else -1.
                        who = float(int(i) % NFOLK)
                        h_ = _h(who, 3., 1.)
                        d = _figure(xx, yy, folk[0], folk[1], max(0., folk[2] * (1. if odd > 0 else folk[7])), folk[3], half, 1 if h_ < .30 else 2 if h_ < .52 else 3 if h_ < .70 else 0, .93 + .15 * _h(who, 7., 2.))
                        pw = tt / foc
                        c = _sat(-d / pw + .5)
                        if c > 0:
                            e = math.exp(-(d / (.030 + pw)) ** 2) * folk[5]
                            R, G, B = R * (1 - c) + c * e * pals[8, 0], G * (1 - c) + c * e * pals[8, 1], B * (1 - c) + c * e * pals[8, 2]
                            if c > .5:
                                q, t = METAL, tt
                            break
            a[y, x, 0], a[y, x, 1], a[y, x, 2] = R, G, B
            m[y, x] = q
            z[y, x] = t


@njit(**JIT_OPTS)
def k_strokes(a, m, z, q, mat):
    """Lines of light that hide behind things: x0, y0, d0, x1, y1, d1 (points of the picture, metres), width, r, g, b."""
    H, W = m.shape
    for k in range(len(q)):
        x0, y0, d0, x1, y1, d1, w = q[k, 0], q[k, 1], q[k, 2], q[k, 3], q[k, 4], q[k, 5], q[k, 6]
        r = w * .5 + 1.
        X0, X1, Y0, Y1 = max(0, int(min(x0, x1) - r)), min(W - 1, int(max(x0, x1) + r)), max(0, int(min(y0, y1) - r)), min(H - 1, int(max(y0, y1) + r))
        dx, dy = x1 - x0, y1 - y0
        l2 = dx * dx + dy * dy
        i2 = 1 / l2 if l2 > 1e-6 else 0.
        for y in range(Y0, Y1 + 1):
            for x in range(X0, X1 + 1):
                u, v = x + .5 - x0, y + .5 - y0
                t = _sat((u * dx + v * dy) * i2)
                e = _sat(w * .5 + .5 - math.sqrt((u - dx * t) ** 2 + (v - dy * t) ** 2))
                if e <= 0 or d0 + (d1 - d0) * t > z[y, x] + .15:
                    continue
                for c in range(3):
                    p = q[k, 7 + c] * e
                    if p > a[y, x, c]:
                        a[y, x, c] = p
                if e > .4:
                    m[y, x] = mat


@njit(**JIT_OPTS)
def k_glows(a, m, z, q):
    """Round lights with a shine: x, y, distance, radius, r, g, b."""
    H, W = m.shape
    for k in range(len(q)):
        x0, y0, d, r = q[k, 0], q[k, 1], q[k, 2], q[k, 3]
        R = r * 5.
        if x0 < -R or y0 < -R or x0 > W + R or y0 > H + R:
            continue
        i, j = min(W - 1, max(0, int(x0))), min(H - 1, max(0, int(y0)))
        if z[j, i] < d - .6:
            continue
        for y in range(max(0, int(y0 - R)), min(H - 1, int(y0 + R)) + 1):
            for x in range(max(0, int(x0 - R)), min(W - 1, int(x0 + R)) + 1):
                e = math.sqrt((x + .5 - x0) ** 2 + (y + .5 - y0) ** 2) / r
                g = _sat(1.5 - e) * 1.0 + .22 * math.exp(-e * .9)
                for c in range(3):
                    a[y, x, c] += q[k, 4 + c] * g
                if e < 1.2:
                    m[y, x] = LAMPM


@njit(**JIT_OPTS)
def k_rush(a, m, z, cx, cy, t, power, col, white, core, seed):
    """Straight up through the water: everything streams away from the light above."""
    H, W = m.shape
    for y in range(H):
        for x in range(W):
            dx, dy = (x + .5 - cx) / W, (y + .5 - cy) / W
            r = math.sqrt(dx * dx + dy * dy) + 1e-4
            an = math.atan2(dy, dx) / TAU
            g = 0.
            for k in range(3):
                n = 90 + 50 * k
                i = math.floor(an * n)
                u = abs(_fr(an * n) - .5) * 2
                h, h2 = _h(i, k + seed, 3.), _h(i, k + seed, 7.)
                f = _fr(math.log(r) * .55 - t * (1.4 + 1.2 * h) + h2)
                if h2 > .35:
                    g += _ss(.9, .2, u) * _ss(.0, .25, f) * _ss(.75, .3, f) * _sat(r * 3.2)
            c0 = math.exp(-r * r * core)
            for c in range(3):
                a[y, x, c] = power * (col[c] * (g * 1.1 + .16 + .4 * math.exp(-r * 3.)) + c0 * white[c] * 1.6)
            m[y, x] = FXM if g > .3 or c0 > .3 else 4
            z[y, x] = 1e9


@njit(**JIT_OPTS)
def k_solid(a, m, z, q):
    """Four corners each (x, y of the picture, metres): a black face that hides what is behind it."""
    H, W = m.shape
    for k in range(len(q)):
        x0, x1, y0, y1, d = 1e9, -1e9, 1e9, -1e9, 0.
        for i in range(4):
            x0, x1, y0, y1, d = min(x0, q[k, 3 * i]), max(x1, q[k, 3 * i]), min(y0, q[k, 3 * i + 1]), max(y1, q[k, 3 * i + 1]), d + q[k, 3 * i + 2] * .25
        for y in range(max(0, int(y0)), min(H - 1, int(y1)) + 1):
            for x in range(max(0, int(x0)), min(W - 1, int(x1)) + 1):
                pos = neg = 0
                for i in range(4):
                    j = (i + 1) % 4
                    e = (q[k, 3 * j] - q[k, 3 * i]) * (y + .5 - q[k, 3 * i + 1]) - (q[k, 3 * j + 1] - q[k, 3 * i + 1]) * (x + .5 - q[k, 3 * i])
                    if e > 0:
                        pos += 1
                    elif e < 0:
                        neg += 1
                if (pos == 0 or neg == 0) and z[y, x] > d:
                    a[y, x, 0], a[y, x, 1], a[y, x, 2] = a[y, x, 0] * .04, a[y, x, 1] * .04, a[y, x, 2] * .04 + .006
                    m[y, x] = METAL
