""""If you come down" without words: the trip. The town falls asleep and dreams: it folds up, it is a planet, a doughnut, a tube, a record.

The file brings its own kernels: the map of the town wrapped round globes, doughnuts and records, skies that pour, colours that run through the streets, fireworks with long sparks.
They paint light into the drone's page (540 x 960); the letters come from the same press as everything else."""
import math

import numpy as np
from numba import njit

from . import clips_ctrip as Q, ctrip_fx as X, demo as E, drone as D, looks
from .air import CHURCH, MOOD, QUIET, orbit, paint, pin, tint
from .demo import box, clear, screen, spin
from .ears import ears
from .drone import Eye, F, Sky, View, fr, lin, night, ramp, smooth, surge, unit
from .flights import at, bang, closer, nudge
from .kernels import JIT_OPTS
from .score import Span, ease_out, lerp

PI, TAU = math.pi, 2 * math.pi
IN = dict(inline="always", fastmath=True, error_model="numpy")
M_SKY, M_GRASS, M_ROCK, M_ROAD, M_WATER, M_WALL, M_ROOF, M_LIGHT, M_METAL, M_FOLK, M_AURORA, M_FX, M_WIRE = range(13)

__all__ = ["comedown_trip"]

GOLD, PINK, CYAN, VIOLET, MINT, ORANGE = (1., .66, .16), (1., .10, .52), (.06, .74, 1.), (.50, .18, 1.), (.08, 1., .60), (1., .36, .06)
NONE = (0., 0., 0.)
BLUE = (.08, .22, 1.)
WIRES = (.08, 1., .66)
INLAND = (-160., -150.)


def dream():
    """Deep violet night, and only colours that stay colours in the dark."""
    look, pal, extra, *rest = looks.neon()
    f = lambda v: np.array(v, np.float32)
    look.hues = f((PINK, CYAN, VIOLET, PINK, CYAN, VIOLET))
    look.glow = (.022, .010, .062)
    look.lights = f(((.06, .74, 1.), (.40, .30, 1.), (.85, .16, 1.), (1., .10, .52), (1., .42, .10), (1., .70, .20), (.10, 1., .62)))
    look.laser = (PINK, CYAN, VIOLET)
    return look, pal, extra, *rest


looks.WORLDS[("comedown", "trip")] = dream


# ==================================================================== kernels
# ---------------------------------------------------------------- small things
@njit(**IN)
def _sat(x):
    return 0. if x < 0. else 1. if x > 1. else x


@njit(**IN)
def _ss(a, b, x):
    t = (x - a) / (b - a)
    t = 0. if t < 0. else 1. if t > 1. else t
    return t * t * (3 - 2 * t)


@njit(**IN)
def _fr(x):
    return x - math.floor(x)


@njit(**IN)
def _pick(pal, u):
    """A colour between two neighbours of the palette."""
    n = len(pal)
    u = _fr(u) * n
    i = int(u) % n
    j = (i + 1) % n
    f = u - math.floor(u)
    f = f * f * (3 - 2 * f)
    return pal[i, 0] + (pal[j, 0] - pal[i, 0]) * f, pal[i, 1] + (pal[j, 1] - pal[i, 1]) * f, pal[i, 2] + (pal[j, 2] - pal[i, 2]) * f


@njit(**IN)
def _ray(x, y, E):
    """Where a point of the page looks. E: drone.Eye.pack."""
    g = 1 / (E[12] * (1 + E[13]))
    qx, qy = (x + .5 - E[14]) * g, (E[15] - y - .5) * g
    q2 = qx * qx + qy * qy
    ca = 1 / math.sqrt(1 + q2)
    q = math.sqrt(q2)
    s = q * E[13] * ca
    c = math.sqrt(max(0., 1 - s * s))
    sn, co = q * ca * c + ca * s, ca * c - q * ca * s
    m = sn / q if q > 1e-7 else 1 + E[13]
    a, b = qx * m, qy * m
    return a * E[3] + b * E[6] + co * E[9], a * E[4] + b * E[7] + co * E[10], a * E[5] + b * E[8] + co * E[11]


@njit(**IN)
def _flat(px, py, pz, B):
    """The same place before the ground was bent. B: the fourteen numbers of a bend."""
    if B[0] < .5:
        return px, py, pz
    a, l = (px - B[1]) * B[3] + (pz - B[2]) * B[4], -(px - B[1]) * B[4] + (pz - B[2]) * B[3]
    u, v = a - B[5], B[6] - py
    if u <= 0 and v > 0:
        return px, py, pz
    q = math.atan2(u, v)
    if q < 0:
        q += TAU
    r = math.sqrt(u * u + v * v)
    a = B[5] + q * B[6]
    return B[1] + a * B[3] - l * B[4], B[6] - r, B[2] + a * B[4] + l * B[3]


# ---------------------------------------------------------------- the sky, and what runs through the town
@njit(**IN)
def _heaven(kind, dx, dy, dz, t, A, pal):
    """The colour of the sky in one direction. A: 0-2 where the moon is, 3 strength, 4 scale, 5 turn, 6 parts, 7 how soon it fades away from the moon or the ground."""
    if kind == 1:                                            # northern lights, poured
        az, el = math.atan2(dx, -dz) * A[4] + A[5], math.asin(max(-1., min(1., dy)))
        v = el * 2.2
        w = az + .42 * math.sin(v * 1.5 + t * .9 + az * .7) + .20 * math.sin(v * 3.3 - t * 1.3 + 2.)
        s = .5 + .5 * math.sin(w * 2.3 + 1.3 * math.sin(w * .8 + t * .35))
        s = s * s * (3 - 2 * s)
        run = .5 + .5 * math.sin(v * 3.4 + t * 2.6 + 2.2 * math.sin(w * 1.2 + 1.))
        ray = .72 + .28 * math.sin(w * 21 + 3 * math.sin(w * 4.3)) * math.sin(w * 9.7 + 1.)
        f = A[3] * (s * (.30 + .85 * run) + .10) * ray * math.exp(-el * A[7]) * _ss(-.03, .05, dy)
        r, g, b = _pick(pal, w * .11 + v * .16 + t * .10)
        return r * f, g * f, b * f
    if kind == 2 or kind == 3:                               # rings and rays round the moon
        mx, my, mz = A[0], A[1], A[2]
        c = max(-1., min(1., dx * mx + dy * my + dz * mz))
        r = math.acos(c)
        h = math.sqrt(mx * mx + mz * mz) + 1e-6
        ax, az_ = -mz / h, mx / h                            # to the right of the moon
        u = dx * ax + dz * az_
        ux, uy, uz = -my * mx / h, h, -my * mz / h           # above it
        v = dx * ux + dy * uy + dz * uz
        s = (math.atan2(v, u) / TAU + A[5]) * A[6]
        p = r * A[4] - t
        k = math.floor(s) + (math.floor(p) if kind == 2 else 0.)
        on = k - 2 * math.floor(k * .5) < .5
        e = min(_fr(s), 1 - _fr(s)) / A[6] * TAU * math.sin(min(r, 1.57)) * 9
        if kind == 2:
            e = min(e, min(_fr(p), 1 - _fr(p)) / A[4] * 40)
        f = A[3] * (1. if on else .13) * (.30 + .70 * _sat(e)) * math.exp(-r * A[7]) * _ss(-.03, .03, dy)
        n = len(pal)
        i = int(math.floor(p) % n) if kind == 2 else int(math.floor(s * .5) % n)
        return pal[i, 0] * f, pal[i, 1] * f, pal[i, 2] * f
    if kind == 4:                                            # copper bars that sink
        el = math.asin(max(-1., min(1., dy)))
        p = el * A[4] + t
        q = 2 * _fr(p) - 1
        s = math.sqrt(max(0., 1 - (q / .86) ** 2)) if abs(q) < .86 else 0.
        hi = max(0., 1 - abs(q + .25) * 2.6) ** 3
        i = int(math.floor(p) % len(pal))
        f = A[3] * math.exp(-el * A[7]) * _ss(-.03, .02, dy)
        return (pal[i, 0] * s + hi * .5) * f, (pal[i, 1] * s + hi * .5) * f, (pal[i, 2] * s + hi * .5) * f
    return 0., 0., 0.


@njit(**JIT_OPTS)
def heavens(C, Z, MAT, E, B, kind, A, pal, t, W, wpal, R, rpal, T):
    """Over a picture of the drone: a sky (kind, A), water that shows it (W), colours that run through the town (R).
    W: 0 how much of the sky, 1 rings of light on the water, 2 their length in metres, 3 their phase, 4-5 their middle, 6 how rough it is, 7 how soon they fade (metres), 8 plasma, 9 its size in metres.
    R: 0 how much, 1 length in metres, 2 phase, 3-4 middle, 5 gain, 6 a front (metres from the middle; nothing beyond it; 0: everywhere), 7 what the ground gets."""
    H_, W_ = Z.shape
    for y in range(H_):
        for x in range(W_):
            z = Z[y, x]
            dx, dy, dz = _ray(x, y, E)
            if z > 1e8:
                if kind > 0:
                    r, g, b = _heaven(kind, dx, dy, dz, t, A, pal)
                    C[y, x, 0] += r
                    C[y, x, 1] += g
                    C[y, x, 2] += b
                    if MAT[y, x] == M_SKY and max(r, g, b) > .10:
                        MAT[y, x] = M_AURORA
                continue
            m = MAT[y, x]
            px, py, pz = _flat(E[0] + dx * z, E[1] + dy * z, E[2] + dz * z, B)
            if m == M_WATER:
                if W[0] <= 0 and W[1] <= 0 and W[8] <= 0:
                    continue
                a = z / E[12]
                n1, n2 = math.exp(-(a * .9) ** 2 * .5), math.exp(-(a * .30) ** 2 * .5)
                nx = W[6] * (n1 * (.055 * math.sin(px * .93 + pz * .41 + T * 1.9) + .045 * math.sin(px * -.37 + pz * 1.21 - T * 2.3)) + n2 * (.05 * math.sin(px * .29 - pz * .17 + T * .9) + .04 * math.sin(px * .11 + pz * .33 - T * 1.1)))
                nz = W[6] * (n1 * (.055 * math.sin(px * .47 - pz * 1.03 + T * 2.1) + .045 * math.sin(px * 1.13 + pz * .29 + T * 1.7)) + n2 * (.05 * math.sin(px * .21 + pz * .27 - T * .8) + .04 * math.sin(px * -.31 + pz * .13 + T * 1.2)))
                r = g = b = 0.
                if W[0] > 0 and kind > 0:
                    d = dx * nx + dy + dz * nz
                    rx, ry, rz = dx - 2 * d * nx, dy - 2 * d, dz - 2 * d * nz
                    q = 1 / math.sqrt(rx * rx + ry * ry + rz * rz)
                    r, g, b = _heaven(kind, rx * q, max(.004, ry * q), rz * q, t, A, pal)
                    f = W[0] * (.16 + .84 * (1 - _sat(-dy)) ** 3)
                    lum = max(C[y, x, 0], C[y, x, 1], C[y, x, 2])
                    f *= 1 - .75 * _sat(lum * 2.2)
                    r, g, b = r * f, g * f, b * f
                if W[1] > 0:
                    D = math.sqrt((px - W[4]) ** 2 + (pz - W[5]) ** 2)
                    p = D / W[2] - W[3] + (nx + nz) * .8
                    q = 2 * _fr(p) - 1
                    s = max(0., 1 - (q / .62) ** 2)
                    i = int(math.floor(p) % len(wpal))
                    f = W[1] * s * math.exp(-D / W[7])
                    r, g, b = r + wpal[i, 0] * f, g + wpal[i, 1] * f, b + wpal[i, 2] * f
                if W[8] > 0:
                    u, v = px / W[9], pz / W[9]
                    s = math.sin(u * 1.7 + t) + math.sin(v * 1.3 + t * .8) + math.sin((u + v) * .9 - t * .6) + math.sin(math.sqrt(u * u + v * v + .5) * 2.1 - t * 1.3)
                    h, k, l = _pick(wpal, s * .125 + .5 + t * .06)
                    f = W[8] * (.55 + .45 * _sat(.5 + 4 * (nx + nz)))
                    r, g, b = r + h * f, g + k * f, b + l * f
                C[y, x, 0] += r
                C[y, x, 1] += g
                C[y, x, 2] += b
            elif R[0] > 0:
                D = math.sqrt((px - R[3]) ** 2 + (pz - R[4]) ** 2)
                w = R[0]
                up = 0.
                if R[6] > 0:
                    e = R[6] - D
                    w = w * _sat(e / 8.)
                    up = 1.8 * math.exp(-e / 45.) if e > 0 else 0.
                if w <= 0:
                    continue
                l = max(C[y, x, 0], C[y, x, 1], C[y, x, 2])
                r, g, b = _pick(rpal, D / R[1] - R[2])
                f = l * R[5] * (1 + up) + R[7] * (.4 + up)
                q = _ss(-.1, .5, (C[y, x, 0] - C[y, x, 2]) / max(l, 1e-4))
                f *= .10 + .90 * max(q, _ss(.03, .24, l))   # what no lamp reaches is blue, and stays dark: orange would be brown there
                C[y, x, 0] += (r * f - C[y, x, 0]) * w
                C[y, x, 1] += (g * f - C[y, x, 1]) * w
                C[y, x, 2] += (b * f - C[y, x, 2]) * w


# ---------------------------------------------------------------- the map of the town, on things
@njit(**IN)
def _tex(T, l, x, z, L):
    """Streets and distance to the shore at a place (metres); beyond L it comes back mirrored."""
    a = T[l]
    n = a.shape[0]
    u, v = x / (2 * L) + .5, z / (2 * L) + .5
    u, v = _fr(u * .5) * 2, _fr(v * .5) * 2
    u, v = 2 - u if u > 1 else u, 2 - v if v > 1 else v
    k = L / 900. * n
    u, v = (u - .5) * k + n * .5 - .5, (v - .5) * k + n * .5 - .5
    u, v = max(0., min(n - 1.001, u)), max(0., min(n - 1.001, v))
    i, j = int(u), int(v)
    u, v = u - i, v - j
    s = (a[j, i, 0] * (1 - u) + a[j, i + 1, 0] * u) * (1 - v) + (a[j + 1, i, 0] * (1 - u) + a[j + 1, i + 1, 0] * u) * v
    d = (a[j, i, 1] * (1 - u) + a[j, i + 1, 1] * u) * (1 - v) + (a[j + 1, i, 1] * (1 - u) + a[j + 1, i + 1, 1] * u) * v
    return s, d


@njit(**IN)
def _land(T, x, z, px, P, pal):
    """The town from above at one place; px: metres to a point of the page.
    P: 0-2 street colour, 3 their gain, 4 how much the colours run, 5 length (m), 6 phase, 7 sea: plasma, 8 its size (m), 9 its time, 10-12 the sea, 13-15 the shore, 16 its gain, 17-19 the land, 20 half a tile (m)."""
    l = 0
    q = px / 1.3
    while q > 1.5 and l < 5:
        q *= .5
        l += 1
    s, d = _tex(T, l, x, z, P[20])
    X, Zz = _fr(x / (4 * P[20]) + .25) * 4 - 1, _fr(z / (4 * P[20]) + .25) * 4 - 1       # where on the tile it is, mirrored
    X, Zz = (2 - X if X > 1 else X) * P[20], (2 - Zz if Zz > 1 else Zz) * P[20]
    D = math.sqrt((X - 20) ** 2 + (Zz - 40) ** 2)
    sh = math.exp(-(d / (3.5 + 1.2 * px)) ** 2) * P[16]
    if d > 0:
        r, g, b = P[17], P[18], P[19]
        f = s * P[3]
        if P[4] > 0:
            h, k, e = _pick(pal, D / P[5] - P[6])
            h, k, e = P[0] + (h - P[0]) * P[4], P[1] + (k - P[1]) * P[4], P[2] + (e - P[2]) * P[4]
        else:
            h, k, e = P[0], P[1], P[2]
        r, g, b = r + h * f, g + k * f, b + e * f
        m = M_LIGHT if f > .30 else M_ROAD if f > .10 else M_SKY
    else:
        r, g, b = P[10], P[11], P[12]
        m = M_WATER
        if P[7] > 0:
            u, v, t = X / P[8], Zz / P[8], P[9]
            q = math.sin(u * 1.7 + t) + math.sin(v * 1.3 + t * .8) + math.sin((u + v) * .9 - t * .6) + math.sin(math.sqrt(u * u + v * v + .5) * 2.1 - t * 1.3)
            h, k, e = _pick(pal, q * .125 + .5 + t * .05)
            f = P[7]
            r, g, b = r + h * f, g + k * f, b + e * f
            m = M_FX
    r, g, b = r + P[13] * sh, g + P[14] * sh, b + P[15] * sh
    if sh > .4:
        m = M_LIGHT
    return r, g, b, m


@njit(**IN)
def _put(C, MAT, y, x, r, g, b, m, a):
    if a >= .999:
        C[y, x, 0], C[y, x, 1], C[y, x, 2] = r, g, b
    else:
        C[y, x, 0] += (r - C[y, x, 0]) * a
        C[y, x, 1] += (g - C[y, x, 1]) * a
        C[y, x, 2] += (b - C[y, x, 2]) * a
    if a > .5:
        MAT[y, x] = m


@njit(**JIT_OPTS)
def globe_map(C, MAT, T, R, cx, cy, size, reach, P, pal, rim, glow, light, bulge):
    """The town as a planet. reach: metres of map from its pole to its waist. rim: colour of the air round it; glow: how far that reaches. light: how much the round of it shows."""
    H_, W_ = MAT.shape
    D, S = 3.4, size * W_
    k = 1 / math.sqrt(D * D - 1)
    for y in range(H_):
        for x in range(W_):
            u, v = (x + .5 - cx * W_) / S, -(y + .5 - cy * H_) / S
            q = math.sqrt(u * u + v * v)
            e = q - 1.
            if e > 0:                                        # the air
                f = math.exp(-e * glow) * .85 if glow > 0 else 0.
                if f > .01:
                    C[y, x, 0] += rim[0] * f
                    C[y, x, 1] += rim[1] * f
                    C[y, x, 2] += rim[2] * f
                    if f > .12:
                        MAT[y, x] = M_FX
                if e * S > 1.:
                    continue
            L = 1 / math.sqrt((u * u + v * v) * k * k + 1)           # from (0, 0, D); the ball just touches the circle of radius 1
            dx, dy, dz = u * k * L, v * k * L, -L
            b = D * dz
            h = max(0., b * b - (D * D - 1))
            t = -b - math.sqrt(h)
            nx, ny, nz = dx * t, dy * t, D + dz * t
            face = max(.05, -(nx * dx + ny * dy + nz * dz))
            X, Y, Zz = R[0, 0] * nx + R[1, 0] * ny + R[2, 0] * nz, R[0, 1] * nx + R[1, 1] * ny + R[2, 1] * nz, R[0, 2] * nx + R[1, 2] * ny + R[2, 2] * nz
            th = math.acos(max(-1., min(1., Y)))
            m = reach * th / (.5 * PI) / max(1e-6, math.sqrt(X * X + Zz * Zz))
            r, g, bb, mt = _land(T, X * m + P[21], Zz * m + P[22], reach / S / face * .8, P, pal)
            l = max(0., -.45 * nx + .60 * ny + .66 * nz)
            f = (1 - light) + light * (.16 + 1.0 * l)
            w = (1 - face) ** 3 * 1.5
            r, g, bb = r * f + rim[0] * w, g * f + rim[1] * w, bb * f + rim[2] * w
            _put(C, MAT, y, x, r, g, bb, M_LIGHT if w > .6 else mt, _sat(-e * S + .5))


@njit(cache=True)
def _rich(r, g, b, k):
    """Takes the white out of a colour (k: how much of it) and keeps it as bright as it was."""
    hi, lo = max(r, g, b), min(r, g, b)
    if hi <= 1e-6:
        return r, g, b
    m = lo * k
    f = hi / (hi - m + 1e-6 + .15 * hi * (lo / hi))
    return (r - m) * f, (g - m) * f, (b - m) * f


@njit(**JIT_OPTS)
def dough_map(C, MAT, T, R, cx, cy, size, fat, tiles, tube, roll, P, pal, rim, light, deep, crust):
    """The town baked into a doughnut. tiles: how many mirrored tiles go round it (even), tube: how many round its tube (even); roll: metres it has been turned inside out. deep: how near the lens is (4.2 far, 1.5: about to go through). crust: the colour below the icing."""
    H_, W_ = MAT.shape
    D, S = deep, size * W_
    for y in range(H_):
        for x in range(W_):
            u, v = (x + .5 - cx * W_) / S, -(y + .5 - cy * H_) / S
            L = 1 / math.sqrt(u * u + v * v + D * D)
            dx, dy, dz = u * L, v * L, -D * L
            ox, oy, oz = R[2, 0] * D, R[2, 1] * D, R[2, 2] * D
            dx, dy, dz = R[0, 0] * dx + R[1, 0] * dy + R[2, 0] * dz, R[0, 1] * dx + R[1, 1] * dy + R[2, 1] * dz, R[0, 2] * dx + R[1, 2] * dy + R[2, 2] * dz
            far = 1 + fat + .02
            b = ox * dx + oy * dy + oz * dz
            h = b * b - (ox * ox + oy * oy + oz * oz - far * far)
            if h <= 0:
                continue
            s, end = max(0., -b - math.sqrt(h)), -b + math.sqrt(h)
            hit, e, near = False, 1., 9.
            for _ in range(56):
                px, py, pz = ox + dx * s, oy + dy * s, oz + dz * s
                q = math.sqrt(px * px + pz * pz) - 1
                e = math.sqrt(q * q + py * py) - fat
                near = min(near, e)
                if e < .003:
                    hit = True
                    break
                s += e * .95
                if s > end:
                    break
            if not hit:
                if near * S / D * D < 1.2 and near < .02:
                    pass
                continue
            r0 = math.sqrt(px * px + pz * pz) + 1e-6
            c0, c1 = px / r0, pz / r0
            nx, ny, nz = (px - c0) / fat, py / fat, (pz - c1) / fat
            face = max(.05, -(nx * dx + ny * dy + nz * dz))
            a, bb = math.atan2(pz, px) / TAU, math.atan2(ny, nx * c0 + nz * c1) / TAU
            X, Zz = a * tiles * 2 * P[20], bb * tube * 2 * P[20] + roll
            r, g, bl, mt = _land(T, X, Zz, (tiles * 2 * P[20] / (TAU * r0)) * s / S / face * .8 * D / D, P, pal)
            q = _ss(-.05, .06, ny + .30 + .13 * math.sin(a * TAU * 9) + .07 * math.sin(a * TAU * 5 + 1.))      # the icing runs down a little, here more, there less
            r, g, bl = crust[0] + (r - crust[0]) * q, crust[1] + (g - crust[1]) * q, crust[2] + (bl - crust[2]) * q
            wx, wy, wz = R[0, 0] * nx + R[0, 1] * ny + R[0, 2] * nz, R[1, 0] * nx + R[1, 1] * ny + R[1, 2] * nz, R[2, 0] * nx + R[2, 1] * ny + R[2, 2] * nz
            l = max(0., -.45 * wx + .62 * wy + .64 * wz)
            f = (1 - light) + light * (.10 + 1.15 * l)
            w = (1 - face) ** 3 * 1.3 * q
            hi = max(0., -.24 * wx + .33 * wy + .91 * wz) ** 40 * .5 * light
            r, g, bl = r * f + rim[0] * w + rim[0] * hi, g * f + rim[1] * w + rim[1] * hi, bl * f + rim[2] * w + rim[2] * hi
            r, g, bl = _rich(r, g, bl, .85)
            _put(C, MAT, y, x, r, g, bl, M_LIGHT if w > .6 else mt, 1.)


@njit(**JIT_OPTS)
def flat_map(C, MAT, T, x0, z0, ang, metres, P, pal, gain, again, kx, kz, kr, big, ring, bend, bt, square):
    """The map lying flat, turned and zoomed. metres: how much of it goes across the page. again: how many times it holds itself: in a disc of kr metres round (kx, kz) lies all of it once more, `big` times smaller, turned a little."""
    H_, W_ = MAT.shape
    c, s = math.cos(ang), math.sin(ang)
    k = metres / W_
    for y in range(H_):
        for x in range(W_):
            u, v = x + .5 - W_ * .5, y + .5 - H_ * .5
            if bend > 0:
                u, v = u + bend * math.sin(v * .013 + bt), v + bend * math.sin(u * .015 + bt * 1.3)
            X, Zz = x0 + (u * c - v * s) * k, z0 + (u * s + v * c) * k
            px, lit = k, 0.
            for _ in range(again):
                dx, dz = X - kx, Zz - kz
                d = max(abs(dx), abs(dz)) if square else math.sqrt(dx * dx + dz * dz)
                e = (d - kr) / px
                lit = max(lit, math.exp(-(e / 2.6) ** 2)) if abs(e) < 9 else lit
                if d >= kr:
                    break
                X, Zz = kx + dx * big, kz + dz * big
                px *= big
            r, g, b, mt = _land(T, X, Zz, px, P, pal)
            r, g, b = r * gain + ring[0] * lit, g * gain + ring[1] * lit, b * gain + ring[2] * lit
            _put(C, MAT, y, x, r, g, b, M_LIGHT if lit > .4 else mt, 1.)


@njit(**JIT_OPTS)
def record_map(C, MAT, T, spin, tilt, lean, cx, cy, size, reach, P, pal, shine, label, hole, arm, metal):
    """The town pressed as a record. spin: turns; tilt: how much we look at it from the side (0: from straight above); lean: roll of the whole thing. arm: angle of the tone arm (turns), below -9 without."""
    H_, W_ = MAT.shape
    D, S = 3.6, size * W_
    ct, st, cl, sl = math.cos(tilt), math.sin(tilt), math.cos(lean), math.sin(lean)
    for y in range(H_):
        for x in range(W_):
            u, v = (x + .5 - cx * W_) / S, -(y + .5 - cy * H_) / S
            u, v = cl * u + sl * v, -sl * u + cl * v
            # the ray from (0, 0, D) through (u, v, 0) meets a plate that is tipped back by tilt
            s = D * ct / max(1e-3, D * ct - v * st)
            X, Y = u * s, v * s * ct - (D - D * s) * st
            r0 = math.sqrt(X * X + Y * Y)
            if r0 > 1.03:
                continue
            a = _sat((1 - r0) * S * .8 + .5)
            an = math.atan2(Y, X)
            b = an + TAU * spin
            m = reach * r0
            gl = abs(math.cos(an - 1.05)) ** 26 + .6 * abs(math.cos(an + .55)) ** 40           # light lies on the grooves in two wedges
            gr = .62 + .38 * math.sin(r0 * 150.)
            if r0 < .30:
                if r0 < .035:
                    r, g, bb, mt = 0., 0., 0., M_SKY
                else:
                    k = int(math.floor(_fr(b / TAU) * 2))
                    e = _ss(.275, .30, r0)
                    e = .55 + .45 * (1 - e)
                    r, g, bb = label[k, 0] * e, label[k, 1] * e, label[k, 2] * e
                    mt = M_WALL
            else:
                r, g, bb, mt = _land(T, math.cos(b) * m, -math.sin(b) * m, reach / S * .8, P, pal)
                f = gr * (1 - .5 * _ss(.94, 1., r0))
                r, g, bb = r * f + shine[0] * gl * gr * .8, g * f + shine[1] * gl * gr * .8, bb * f + shine[2] * gl * gr * .8
                if r0 > .985:
                    r, g, bb = r + shine[0], g + shine[1], bb + shine[2]
            _put(C, MAT, y, x, r, g, bb, mt, a)


# ---------------------------------------------------------------- windows for ever
@njit(**JIT_OPTS)
def panes(C, MAT, t, turn, cx, cy, wall, light, frame, q, pulse, last, stop):
    """One window behind the other. t: windows passed. wall: colours of the boards; light: colours of what shines through; q: how much smaller each is than the one before. stop: the number of the last window; what is on the page already is seen through it."""
    H_, W_ = MAT.shape
    lq = math.log(q)
    n = len(wall)
    asp = 1.42
    for y in range(H_):
        for x in range(W_):
            u0, v0 = (x + .5 - cx * W_) / W_, (y + .5 - cy * H_) / W_
            done = False
            base = math.floor(t)
            for k in range(-1, 9):                            # from the nearest to the farthest
                j = base + k
                if j > stop:
                    done = True
                    break
                z = math.exp(lq * (j - t))                    # how large it is: 1 as it passes the lens
                a = turn * math.sin(j * 1.7 + .6) * (1 - z * .4) + .10 * turn * (j - t)
                c, s = math.cos(a), math.sin(a)
                u, v = (c * u0 + s * v0) / z, (-s * u0 + c * v0) / z
                w, h = .50, .50 * asp
                px = 1 / (W_ * z)
                i = int(j % n)
                if abs(u) < w and abs(v) < h:                 # through the opening: bars of the window, wide open sashes
                    fw = .035
                    bar = max(abs(u) - (w - fw), abs(v) - (h - fw))
                    if bar > 0:
                        e = .75 + .25 * _ss(0, fw, bar)
                        _put(C, MAT, y, x, frame[0] * e, frame[1] * e, frame[2] * e, M_LIGHT, 1.)
                        done = True
                        break
                    continue
                # the wall round it: boards, and another window left and right in shutters
                d = max((abs(u) - w), (abs(v) - h) / 1.)
                f = math.exp(-d * 1.6) * (.78 + .42 * pulse)
                sh = abs(u) - w
                if sh < .46 and abs(v) < h + .05:             # shutters
                    p = _fr((v / asp + 5) * 9)
                    e = (.45 + .55 * p) * (1 if .05 < sh < .41 and abs(v) < h - .03 else .55)
                    l = light[i]
                    _put(C, MAT, y, x, l[0] * e * f, l[1] * e * f, l[2] * e * f, M_WALL, 1.)
                else:
                    e = .45 + .55 * _ss(.0, .16, min(_fr(u * 5.), 1 - _fr(u * 5.)))
                    l = wall[i]
                    _put(C, MAT, y, x, l[0] * e * f, l[1] * e * f, l[2] * e * f, M_ROOF, 1.)
                done = True
                break
            if not done and last > 0:
                C[y, x, 0], C[y, x, 1], C[y, x, 2] = light[0, 0] * last, light[0, 1] * last, light[0, 2] * last
                MAT[y, x] = M_LIGHT


# ---------------------------------------------------------------- bars that hang from one another
# ---------------------------------------------------------------- behind round things
@njit(**JIT_OPTS)
def aura(C, MAT, kind, cx, cy, t, turn, parts, dense, pal, power, r0, soft):
    """Rings and rays that come out of one point of the page, larger and larger. kind: 1 chequered, 2 rays, 3 rings of copper, 4 arms of a whirl. r0: how much stays dark round the middle (widths of the page)."""
    H_, W_ = MAT.shape
    n = len(pal)
    for y in range(H_):
        for x in range(W_):
            u, v = (x + .5) / W_ - cx, (y + .5 - cy * H_) / W_
            r = math.sqrt(u * u + v * v) + 1e-5
            f = power * _ss(r0, r0 + soft, r)
            if f < .004:
                continue
            a = math.atan2(v, u) / TAU + turn
            p = math.log(r * 2 + .02) * dense - t
            if kind == 1:
                q = a * parts
                k = math.floor(p) + math.floor(q)
                on = k - 2 * math.floor(k * .5) < .5
                e = min(min(_fr(p), 1 - _fr(p)) * r / dense * 22, min(_fr(q), 1 - _fr(q)) * r * TAU / parts * 22)
                f *= (1. if on else .10) * (.25 + .75 * _sat(e))
                i = int(math.floor(p) % n)
            elif kind == 2:
                q = a * parts + .25 * math.sin(p * .8)
                k = math.floor(q)
                on = k - 2 * math.floor(k * .5) < .5
                w = _fr(q)
                f *= math.sin(PI * w) ** .7 if on else .05
                i = int(math.floor(k * .5) % n)
            elif kind == 3:
                q = 2 * _fr(p) - 1
                f *= math.sqrt(max(0., 1 - (q / .78) ** 2)) if abs(q) < .78 else .0
                i = int(math.floor(p) % n)
            else:
                q = a * parts + p * .5
                w = 2 * _fr(q) - 1
                f *= math.sqrt(max(0., 1 - (w / .78) ** 2)) if abs(w) < .78 else .0
                i = int(math.floor(q) % n)
            if f < .004:
                continue
            C[y, x, 0] += pal[i, 0] * f
            C[y, x, 1] += pal[i, 1] * f
            C[y, x, 2] += pal[i, 2] * f
            if f > .10:
                MAT[y, x] = M_FX


# ---------------------------------------------------------------- fireworks with long, drawn out sparks
@njit(**IN)
def _stroke(C, MAT, Z, x0, y0, x1, y1, w0, w1, r, g, b, f0, f1, sky):
    """A line that gets brighter and thicker from (x0, y0) to (x1, y1). sky: only where nothing stands in front."""
    H_, W_ = MAT.shape
    dx, dy = x1 - x0, y1 - y0
    q = dx * dx + dy * dy + 1e-6
    m = max(w0, w1) + 1.5
    for y in range(max(0, int(min(y0, y1) - m)), min(H_ - 1, int(max(y0, y1) + m)) + 1):
        for x in range(max(0, int(min(x0, x1) - m)), min(W_ - 1, int(max(x0, x1) + m)) + 1):
            if sky and Z[y, x] < 1e8:
                continue
            px, py = x + .5 - x0, y + .5 - y0
            u = _sat((px * dx + py * dy) / q)
            d = math.sqrt((px - u * dx) ** 2 + (py - u * dy) ** 2)
            e = _sat(w0 + (w1 - w0) * u - d + .5)
            if e <= 0:
                continue
            f = (f0 + (f1 - f0) * u) * e
            C[y, x, 0] = max(C[y, x, 0], r * f)
            C[y, x, 1] = max(C[y, x, 1], g * f)
            C[y, x, 2] = max(C[y, x, 2], b * f)
            if f > .10:
                MAT[y, x] = M_FX


@njit(**JIT_OPTS)
def bursts(C, MAT, Z, P, sky):
    """P: one row for each shell: x, y (parts of the page), seconds since it burst, size (widths of the page), colour of its sparks r g b, colour they turn into r g b, how many, seed, thickness, trail in seconds, how fast it goes out."""
    H_, W_ = MAT.shape
    for k in range(len(P)):
        x0, y0, t, size = P[k, 0] * W_, P[k, 1] * H_, P[k, 2], P[k, 3] * W_
        if t <= 0:
            continue
        n, seed, w, trail, out = int(P[k, 10]), P[k, 11], P[k, 12] * W_, P[k, 13], P[k, 14]
        for i in range(n):
            u = _fr(math.sin(i * 12.9898 + seed * 78.233) * 43758.5453)
            v = _fr(math.sin(i * 39.3468 + seed * 11.135) * 24634.6345)
            a = TAU * (i + .8 * u) / n
            c = math.sqrt(1 - (.92 * v) ** 2)                # sparks that fly towards us look short
            fall = .42 * W_ * .06
            r1 = size * c * (1 - math.exp(-t * 2.8))
            old = max(0., t - trail)
            r0 = size * c * (1 - math.exp(-old * 2.8))
            f = math.exp(-t * out) * (.65 + .6 * u)
            m = _ss(.15, 1.1, t)
            r, g, b = P[k, 4] + (P[k, 7] - P[k, 4]) * m, P[k, 5] + (P[k, 8] - P[k, 5]) * m, P[k, 6] + (P[k, 9] - P[k, 6]) * m
            ca, sa = math.cos(a), math.sin(a)
            q = min(w, max(.45, r1 * TAU / n * .30))         # near the middle they are thin, or the young shell would be a disc
            _stroke(C, MAT, Z, x0 + ca * r0, y0 + sa * r0 + fall * old * old, x0 + ca * r1, y0 + sa * r1 + fall * t * t, q * .35, q, r, g, b, f * .10, f, sky)


# ==================================================================== the map
MAP = {}
MID = (10., 0.)                                              # the middle of the map: just off the old town


def town_map(n=2048, half=900.):
    """Seen from straight above: how bright the streets are, and how far it is to the shore (the sea: below 0). Smaller and smaller copies of it."""
    if "map" not in MAP:
        t = F.Type(12, 20)
        t.w = t.h = n
        t.use()
        D.go("town")
        look = night(looks.neon()[0], **{**MOOD["map"], "LAMP": 6., "CALM": 1.2, "WIN": 0., "GLINT": 0., "FLOOD": 0., "SEA": NONE, "MC": NONE, "A": NONE, "G": NONE, "MOON": 0., "REFL": 0.})
        h = half / math.tan(math.radians(8))
        D.lib.set_globes(F.fp(np.zeros(8, np.float32)), 0, 0., 14)
        a = F.shot(Eye((MID[0], h, MID[1]), pitch=-PI / 2 + 1e-4, yaw=0., fov=8., k=0.), look, typ=t, raw=True, detail=2., reflect=False, far_=90000.)
        s = np.minimum(np.maximum(a[..., 0] - .02, 0), 3.).copy()
        q, w = F.L_("town_sdf"), F.TOWN
        c = (np.arange(n) + .5) / n * 2 * half - half
        j, i = ((c + MID[k] - w[("x0", "z0")[k]]) / w["cell"] - .5 for k in (1, 0))
        j0, i0 = j.astype(int), i.astype(int)
        v, u = (j - j0)[:, None], (i - i0)[None]
        g = lambda a, b: q[np.ix_(j0 + a, i0 + b)]
        d = (g(0, 0) * (1 - u) + g(0, 1) * u) * (1 - v) + (g(1, 0) * (1 - u) + g(1, 1) * u) * v
        s = np.where(d > -3, s, 0)
        lv = [np.stack([s, d], -1).astype(np.float32)]
        while len(lv) < 6:
            p = lv[-1]
            lv.append(p.reshape(len(p) // 2, 2, len(p) // 2, 2, 2).mean((1, 3)).astype(np.float32))
        MAP["map"] = tuple(np.ascontiguousarray(v) for v in lv)
        F.Type.now = None
        D.PAGE.use()
    return MAP["map"]


def paper(gold=GOLD, gain=1.1, run=0., long=260., phase=0., sea=0., size=150., t=0., water=(.004, .030, .10), shore=CYAN, coast=.5, land=(.012, .006, .030), half=900., pole=(0., 0.)):
    """How the map is coloured. run: how much the colours of the song run along its streets, a wave every `long` metres; sea: how much the sea is plasma."""
    return np.array([*gold, gain, run, long, phase, sea, size, t, *water, *shore, coast, *land, half, *pole], np.float64)


def arr(c):
    return np.asarray(c, np.float64)


def rgb(c, k=1.):
    return tuple(float(v) * k for v in c)


def sheet(s=None, k=1.):
    """The map and the drone's page (light, what it is made of); with s: an empty page in the colours of the night."""
    T = town_map()                                           # first: it borrows the page
    t = D.PAGE.use()
    E.L.canvas(t.w, t.h)
    if s is not None:
        clear(np.asarray(s.look.glow) * 1.3 * k, np.asarray(s.look.glow) * 2.6 * k)
    return F.light(), F.material(), T


def tilted(a, b, c=0.):
    return spin(a, b, c).astype(np.float64)


def globe_(s, turn, tip=.75, lean=.1, x=.5, y=.47, size=.40, reach=600., P=None, rim=VIOLET, glow=9., light=.5, cols=None, back=1., page=None):
    """The town as a planet. Its pole lies inland: with the harbour there, the coast looked like the head of an animal."""
    C, M, T = page or sheet(s, back)
    P = np.array(paper() if P is None else P)
    P[21:23] = INLAND
    globe_map(C, M, T, tilted(turn * TAU, tip, lean), x, y, size, reach, P, arr(s.look.hues if cols is None else cols), arr(rim), glow, light, 0.)


def dough_(s, a, b, c=0., x=.5, y=.47, size=.27, fat=.46, tiles=4, tube=2, roll=0., P=None, rim=PINK, light=.5, deep=4.2, crust=(.62, .22, .03), cols=None, back=1., page=None):
    """The town baked into a doughnut."""
    C, M, T = page or sheet(s, back)
    dough_map(C, M, T, tilted(a, b, c), x, y, size, fat, tiles, tube, roll, paper(half=700.) if P is None else P, arr(s.look.hues if cols is None else cols), arr(rim), light, deep, arr(crust))


def flat_(s, x=0., z=0., ang=0., metres=900., P=None, gain=1.3, again=0, k=(20., 170., 100.), big=7., ring=PINK, bend=0., bt=0., square=False, cols=None):
    C, M, T = sheet(s)
    flat_map(C, M, T, x, z, ang, metres, paper() if P is None else P, arr(s.look.hues if cols is None else cols), gain, again, k[0], k[1], k[2], big, arr(ring), bend, bt, square)


def record_(s, turn, tilt=.9, lean=0., x=.5, y=.5, size=.46, reach=700., P=None, shine=(.5, .5, .7), label=(PINK, GOLD), cols=None, page=None):
    C, M, T = page or sheet(s)
    record_map(C, M, T, turn, tilt, lean, x, y, size, reach, paper() if P is None else P, arr(s.look.hues if cols is None else cols), arr(shine), arr(label), .03, -99., arr(CYAN))



# ==================================================================== the real town, dreaming
PLAIN = (0, 0, 0, 0, -1, 0, 1e9, 4.2, 0, 0, 40, 0, .02, 0)


def real(s, b0, b1, eye, mood="town", place="town", look=None, bangs=(), ball=None, dots=0., lines=None, bend=None, detail=1., reflect=True, sea=0., far=90000., blur=.5, expo=1.8, over=None, kick=.045, shine=1., sign=None,
         sky=None, lamps=None, lively=0., bounce=0., per=4, glare=1., wire=False, wlook=None, wlines=None, wover=None, wspec=None, wexpo=2.2, orbs=True, **ctl):
    """air(), for a town that dreams. sky: bar, frame -> dict(kind, A, pal, t, W, wpal, R, rpal) for heavens(): what the sky does, what the water shows of it, which colours run through the streets.
    lamps: bar, frame -> more lights (x y z r g b reach 0)."""
    q, W, no = Q.worlds(s, b0, b1, wire)                    # wire: bar -> True where one sees what the machine sees
    spb = 4 * s.spb
    here = lambda i: min(max(i - q.i0, 0), len(W) - 1)
    q.set(**{**QUIET, **ctl}, AERIAL=no)
    base, night_sky = night(s.look, **MOOD[mood]), Sky(bangs, spb, s.look.hues)
    if ball is not None:
        ball = dict(r=20., spin=.25) | ball
        ball["at"] = ball["at"] if callable(ball["at"]) else (lambda b, p=ball["at"]: p)
        ball["big"] = ball["r"] if callable(ball["r"]) else (lambda b, r=ball["r"]: r)
    bar = lambda i: float(s.beat[min(max(i, 0), s.n - 1)]) / 4
    turned = lambda b: TAU * ball["spin"] * surge(b, .6)

    def cam(i):
        e = eye(bar(i))
        e.fov = e.fov * (1 + kick * float(s.Kslow[min(max(i, 0), s.n - 1)]))
        return e

    def green(i):
        b, k, sn = bar(i), float(s.K[i]), float(s.S[i])
        g = night(s.look, **MOOD["wire"])
        o = dict(TIME=float(s.t[i]), BEAT=b * 4, PULSE=k, WTH=2.2, WFAR=.34, WBAND=3000., WIN=4. * (.6 + .8 * k), LAMP=g["LAMP"], EQ=(look(b, i).get("EQ", 0.) if look else 0.))
        if wlook is not None:
            o.update(wlook(b, i))
        B = None if bend is None else bend(b)
        rows = [f(b, i) for f in (wlines or lines,) if f]
        wired = None
        if ball is not None and orbs:                        # a small one has fewer lines, or it is only a green disc
            at_ = np.asarray(ball["at"](b), float)
            few = ball["big"](b) * float(Q.flat(at_[None], cam(i))[3][0]) < 90
            wired = Q.orb(at_, ball["big"](b), turned(b) / TAU, glow=1.15 + .9 * k, ways=5 if few else 8, rings=3 if few else 5)

        def finish():
            mend()
            if wired is not None:
                e, at_ = cam(i), np.asarray(ball["at"](b), float)
                x, y, d, f = Q.flat(at_[None], e)
                if d[0] > 0:
                    X.k_dots(F.light(), F.material(), arr([[x[0], y[0], ball["big"](b) * f[0] * .98, .0, .05, .035]]), 0., 11)
                    Q.wires(wired, e, 1.9 if few else 2.4)
            if wover:
                wover(b, i)
        return View(place, cam(i), g.but(**o), None, (), (), np.concatenate(rows) if rows else (), B, 0., reflect, detail, far, None, finish, wexpo, blur, dance(s, b, i, lively, bounce, per) if wspec is None else wspec(b, i))

    def make(i):
        if W[here(i)]:
            return green(i)
        b = bar(i)
        k, sn = float(s.K[i]), float(s.S[i])
        o = dict(TIME=float(s.t[i]), BEAT=b * 4, PULSE=k, WIN=base["WIN"] * (.75 + .55 * k), LAMP=base["LAMP"] * (.88 + .30 * sn), AUPH=float(s.t[i]) * .5)
        shells, lights = night_sky(b, shine)
        lights = [[*l[:3], *(float(v) * glare for v in l[3:6]), *l[6:]] for l in lights]
        if lamps is not None:
            lights = list(lamps(b, i)) + lights
        if ball is not None:
            p, w, r = ball["at"](b), shine * (.8 + 1.0 * k), ball["big"](b)
            c = tint(s, int(b * 4))
            lights = [[*p, *(c * .55 * w), r * 2.2, 0]] + lights
            o.update(DOTX=p[0], DOTY=p[1], DOTZ=p[2], DOTPH=turned(b) / TAU, DOTN=15., DOTR=max(140., r * 7), DOTS=(dots(b) if callable(dots) else dots) * (.55 + .75 * max(k, sn)))
        if look is not None:
            o.update(look(b, i))
        D.lib.dot_colours(F.fp(np.asarray(s.look.hues, np.float32)[:6]), min(6, len(s.look.hues)))
        e = cam(i)
        B = None if bend is None else bend(b)
        def paint_():
                mend()
                if sky is not None:
                    heaven_(e, B, float(s.t[i]), **sky(b, i))
                if over is not None:
                    over(b, i, e)
        v = View(place, e, base.but(**o), cam(i - 2), shells, lights[:14], () if lines is None else lines(b, i), B, sea, reflect, detail, far, None, paint_, expo, blur, dance(s, b, i, lively, bounce, per), None if sign is None else sign(b, i))
        if ball is not None:
            v.nearer = float(np.linalg.norm(np.asarray(ball["at"](b)) - v.eye.p))
        return v

    def fn(i, C):
        j = min(i | 1, s.n - 1)
        o = dict(world=((int(no[here(j)]), i >> 1), lambda: make(j)))
        if ball is not None:
            b = bar(i)
            if ball["big"](b) <= 0 or not pin(C, cam(i), ball["at"](b), ball["big"](b) * (1 + .05 * float(s.Kslow[i])), turned(b)):
                o["copies"] = []
            if W[here(j)]:                                   # the mirror line and the whirl still go by where it hangs
                o["copies"] = []
        else:
            o["copies"] = []
        return o
    return q.extra(fn)


def dance(s, b, i, lively, bounce, per):
    """What the houses hear: the song, and on every beat (or part of it) a push for a different third of them."""
    v = np.maximum(s.spec[i], lively)
    if bounce:
        n, f = int(b * per + 1e-6), fr(b * per)
        j = np.arange(len(v))
        v = np.maximum(v, lively + bounce * (1 - math.exp(-f * 26)) * math.exp(-f * 2.2) * np.where((j * 7 + n * 5) % 3 == 0, 1., .22))
    return v.astype(np.float32)


def mend():
    """Now and then a point of the page has no colour at all (not a number); the glow would make a white square of it."""
    C = F.light()
    bad = ~np.isfinite(C).all(-1)
    if bad.any():
        C[bad] = 0.


def heaven_(e, B, T, kind=0, A=(0, .3, -1, 1, 1, 0, 8, 1), pal=(GOLD, PINK), t=0., W_=(0, 0, 60, 0, 0, 0, 1, 400, 0, 100), wpal=(CYAN, PINK), R=(0, 300, 0, 20, 40, 1, 0, 0), rpal=(GOLD, PINK)):
    t_ = D.PAGE
    heavens(F.light(), F.depth(), F.material(), e.pack(t_.w, t_.h).astype(np.float64), arr(PLAIN if B is None else B), kind, arr(A), arr(pal), t, arr(W_), arr(wpal), arr(R), arr(rpal), T)


def pour(s, b, power=.5, scale=1.2, turn=0., fade=.5, speed=2., cols=(MINT, CYAN, VIOLET, PINK), water=.9, rough=1.):
    """Northern lights that pour down."""
    return dict(kind=1, A=(0, 0, 0, power, scale, turn, 0, fade), pal=cols, t=b * speed, W_=(water, 0, 60, 0, 0, 0, rough, 400, 0, 100))


def halo(at_, eye_, b, power=.5, rings=5., turn=0., parts=16, fade=.4, speed=2., cols=(PINK, VIOLET, CYAN, VIOLET), water=.8, rough=1., only_rays=False):
    """Rings and rays round something that hangs in the sky."""
    m = unit(np.asarray(at_, float) - np.asarray(eye_, float))
    return dict(kind=3 if only_rays else 2, A=(*m, power, rings, turn, parts, fade), pal=cols, t=b * speed, W_=(water, 0, 60, 0, 0, 0, rough, 400, 0, 100))


def copper(b, power=.5, dense=9., fade=.3, speed=2., cols=(VIOLET, NONE, PINK, NONE, BLUE, NONE, CYAN, NONE), water=.8, rough=1.):
    """A sky of copper bars that sink behind the hills."""
    return dict(kind=4, A=(0, 0, 0, power, dense, 0, 0, fade), pal=cols, t=b * speed, W_=(water, 0, 60, 0, 0, 0, rough, 400, 0, 100))



# ==================================================================== shots
DARK = dict(MC=(.10, .10, .30), A=(.03, .03, .12), G=(.02, .015, .05), GLINT=.35, SEA=(.006, .018, .070), FLOOD=.35)      # what is not lit stays black
OLD = (20., 40.)                                             # the old town: where every wave begins


def key(b, *ways):
    """A number that goes from one value to the next: ways are (bar, value)."""
    x, v = zip(*ways)
    for j in range(len(x) - 1):
        if b < x[j + 1]:
            return lerp(v[j], v[j + 1], smooth((b - x[j]) / (x[j + 1] - x[j])))
    return v[-1]


def steps(b, first, *ways):
    """A number that jumps: ways are (bar, value)."""
    v = first
    for x, y in ways:
        if b >= x - 1e-6:
            v = y
    return v


def drums(s, b0, b1, which="k"):
    q = sorted(set([*(s.kicks if "k" in which else ()), *(s.snares if "s" in which else ())]))
    return [v / 4 for v in q if b0 - 1e-6 <= v / 4 < b1 - 1e-6]


def backdrop(s, b, kind=1, x=.5, y=.47, power=.34, parts=16, dense=3., speed=3., turn=.08, r0=.30, soft=.25, cols=(VIOLET, PINK, CYAN), k=1.):
    """The page, with rings or rays that come out of one point of it."""
    C, M, T = sheet(s, k)
    aura(C, M, kind, x, y, b * speed, b * turn, parts, dense, arr(cols), power, r0, soft)
    return C, M, T


LINES = [(1, 2), (0, 0), (0, 4), (1, 1), (1, 3), (0, 2), (0, 6), (1, 0), (1, 4), (0, 1), (0, 5), (0, 3), (0, 7)]      # parallels (1) and meridians (0) of the ball, one after the other


def on_water(t, y0, much=.6):
    """What stands over the line y0 of the page is seen in the water below it, broken by small waves."""
    C, M = F.light(), F.material()
    h, w = C.shape[:2]
    y0 = int(min(max(y0, 8), h - 8))
    y = np.arange(y0, h)
    d = (y - y0).astype(float)
    src = np.clip(y0 - 1 - (d * (.92 + .06 * np.sin(d * .11 - t * 3.))).astype(int), 0, y0 - 1)
    off = ((1.5 + d * .035) * np.sin(d * .42 + t * 7.) + (1. + d * .02) * np.sin(d * .17 - t * 4.)).astype(int)
    x = np.clip(np.arange(w)[None] + off[:, None], 0, w - 1)
    q = C[src[:, None], x] * (much * (1 - .35 * d / max(1, h - y0)) * (.72 + .28 * np.sin(d * .9 + t * 9.)))[:, None, None]
    new = q.max(-1) > C[y0:].max(-1) + .02
    C[y0:] = np.maximum(C[y0:], q)
    M[y0:][new] = M[src[:, None], x][new]


def moonrise(s, b0, b1):
    """31: the machine draws a moon behind the town, some lines on every hit, and on every hit the houses jump. On the dark chord the town goes out; the moon alone swells until the drop."""
    H, chord = at(b0, 0, 2, 4, 6, 7), b0 + .5
    drawn = (3, 5, 8, 10, 13)
    c = lambda b: np.array((46., 30. + 175. * ease_out(np.float64(lin(b, b0 - .02, chord)), 2) + 20. * lin(b, chord, b1), -500.))
    R = lambda b: 150. * (1 + .06 * Q.dying(b, H, 16.) + .62 * lin(b, chord, b1) ** 2.4)

    def moon(b, i):
        a, j = Q.since(b, H)
        n, new = drawn[max(j, 0)], drawn[j - 1] if j > 0 else 0
        whole, m = Q.orb(c(b), R(b), .10 * (b - b0) + .03 * Q.notch(b, H), fat=5.2, glow=1.), 56
        out = []
        for k, (kind, no) in enumerate(LINES[:n]):
            q = whole[(8 + no if kind else no) * m:][:m].copy()
            if k >= new:
                q = q[:max(2, int(m * min(1., a / .055)))]
                q[:, 13] *= 1 + 2.4 * math.exp(-a * 22)
            q[:, 13] *= 1.25 + .9 * lin(b, chord, b1) + .5 * Q.dying(b, [chord], 9.)
            out.append(q)
        return np.concatenate(out)
    eye = lambda b: Eye((-20 + 8 * (b - b0), 8, 230 - 10 * (b - b0)), to=(22, 46 + 22 * smooth(lin(b, chord, b1)), 0), fov=26 + 4. * smooth(lin(b, chord, b1)), k=0., roll=0.)
    real(s, b0, b1, eye, wire=True, wlines=moon, wspec=lambda b, i: Q.stretched(b, H, 2.0, 8.),
         wover=lambda b, i: on_water(float(s.t[i]), Q.flat(np.array([[20., 0., 66.]]), eye(b))[1][0], .55 + .35 * lin(b, chord, b1)),
         wlook=lambda b, i: dict(EQ=1., WX=20., WZ=40., WIN=3.5 * Q.dying(b, H, 7.), RISE=1. if b < chord else max(.002, (1 - lin(b, chord, chord + .16)) ** 1.5)))
    nudge(s, [*H, chord], chroma=2.5)


def fold(s, b0, b1, R=(1000., 165.), north=30., run=0., long=420., boom=(), side=1., snap=.28, r_=(42., 32.), quick=2.3, hoop=2.5, wave=(-1700., 1300., 1950., 4300.), **k):
    """32, the drop: the town stands up behind the harbour and comes over. On every kick a wave of light runs across it, up the hills and over our heads.
    wave: its middle and how far it goes; not from the ball, or the two of them look like an eye."""
    H = drums(s, b0, b1)

    def r(b):
        u = min(1., (surge(min(b, b1 - .01), .9) - b0) / (b1 - b0))
        return R[0] * (R[1] / R[0]) ** (1 - (1 - u) ** quick)

    def ring(b):
        h = [v for v in H if v <= b + 1e-6]
        a = (b - h[-1]) / .30 if h and hoop else 1.
        return dict(SX=wave[0], SZ=wave[1], SHR=lerp(wave[2], wave[3], a), SHW=30. + 60 * a, SHA=hoop * min(1., .25 + a * 5) * (1 - a) ** .7, SH=tuple(tint(s, len(h)))) if a < 1 else {}
    wide = lambda b: key(b, (b0, 25.), (b0 + snap, 50.), (b1, 54.))
    if run:
        k["sky"] = lambda b, i: dict(R=(run, long, surge(b, .9) * 3, *OLD, 1.25, 0, 0.), rpal=s.look.hues)
    if len(boom):
        def over(b, i, e):
            q = [crown(b, h, s.spb, [(x, y, z, tint(s, c), tint(s, c + 2), 0.)]) for h, x, y, z, c in boom]
            q = np.concatenate(q)
            if len(q):
                bursts(F.light(), F.material(), F.depth(), q, False)
        k["over"] = over
    real(s, b0, b1, lambda b: Eye((-30 * side + 10 * side * (b - b0), 40, 215 - 22 * (b - b0)), to=(20, 74 + 10 * (b - b0), -40 + 25 * (b - b0)), fov=wide(b)), reflect=False,
         look=lambda b, i: DARK | dict(LAMP=8. * (.9 + .4 * float(s.S[i])), SEA=(.022, .046, .20)) | ring(b),
         bend=lambda b: (1., 20., north, 0., -1., 0., r(b), 4.2, 0., 0., 40., 0., .02, 0.), ball=dict(at=lambda b: (18, 42 + r_[0] + 6 * (b - b0), 20), r=lambda b: lerp(*r_, lin(b, b0, b1))), dots=7., **k)
    bang(s, b0)


def tube(s, b0, b1, R=200., x=(-430., 90.), roll=(0., 1.7), run=0., ball=26., dots=7., gap=90., into=0., bangs=(), push=.8, fov=60., hoop=1.2, lamp=8., **k):
    """Down the middle of the town, once it has closed; the ball flies ahead. run: how much the colours run along its streets; into: the last bars in which we catch up with the ball."""
    u = lambda b: (surge(b, push) - b0) / (b1 - b0)
    X = lambda b: lerp(*x, u(b))
    far = lambda b: gap if not into else gap * (1 - ramp(b, b1 - into, b1)) + ball * 1.40 * ramp(b, b1 - into, b1)
    H = drums(s, b0, b1)

    def light(b, i):
        """On every kick a ring of light starts far ahead and races past us."""
        dark = DARK | dict(LAMP=lamp * (.9 + .4 * float(s.S[i])))
        h = [v for v in H if v <= b + 1e-6]
        if not h or not hoop:
            return dark
        a = (b - h[-1]) / .25
        x_ = X(b) + 620. * max(0., 1 - a) ** 1.4 - 60.
        return dark | dict(SX=-30000., SZ=0., SHR=30000. + x_, SHW=16., SHA=hoop * min(1., a * 6) * (1 if a < 1 else 0), SH=tuple(tint(s, len(h))))
    o = dict(reflect=False, bend=lambda b: (1., 20., 100., 0., -1., 0., R, 6.28, 0., 0., 40., 0., .02, 0.), look=light, bangs=bangs)
    if ball:
        o.update(ball=dict(at=lambda b: (X(b) + far(b), R, 100), r=ball), dots=dots)
    if run:
        o["sky"] = lambda b, i: dict(R=(run, 200., surge(b, .9) * 4, *OLD, 1.35, 0, 0.), rpal=s.look.hues)
    real(s, b0, b1, lambda b: Eye((X(b), R, 100), to=(X(b) + 300, R, 100), fov=fov, roll=lerp(*roll, u(b))), **{**o, **k})


def world(s, b0, b1, size=(.80, .36), spins=.60, kind=1, tip=(.55, .62), lean=.12, reach=600., expo=1.05, soon=.5, power=.52, P=None, rim=VIOLET, cols=(VIOLET, PINK, CYAN), y=.47, start=.15, **k):
    """The town is a planet, and turns like a record."""
    def draw(b, i):
        w = surge(b, 1.1)
        S = lerp(*size, 1 - (1 - lin(b, b0, b0 + soon)) ** 3) * (1 + .05 * float(s.Kslow[i]))
        page = backdrop(s, w, kind, y=y, power=power * (1 + .6 * float(s.K[i])), r0=S * .92, cols=cols)
        globe_(s, start + (w - b0) / (b1 - b0) * spins, lerp(*tip, lin(b, b0, b1)), lean, .5, y, S, reach, P=paper(gain=2.0 + 1.1 * float(s.K[i]), water=(.006, .040, .16)) if P is None else P(b, i), rim=rim, page=page)
    return paint(s, b0, b1, draw, expo=expo, **k)


def dough_hole(s, b0, b1, expo=1.15, spins=.3, into=.5, half=430., tiles=6, P=None, cols=(VIOLET, BLUE, PINK), behind=None, flat=False, rolling=(1230., 300., 1150.), icing=(.46, .015, .22), **k):
    """It has a hole. We look at it from all sides and dive through. Close to the hole there is no sea any more and nothing behind it yet: it would look like an eye."""
    def draw(b, i):
        w = surge(b, 1.)
        z = lin(b, b1 - into, b1) if into else 0.
        near = math.exp(3.0 * z ** 1.8)
        page = backdrop(s, w, 3, power=.42 * (1 + .5 * float(s.K[i])), r0=.36, cols=cols, dense=2.6)
        a = .74 if flat else lerp(.86 + .34 * math.sin((w - b0) * 4.2 + .6) * (1 - smooth(min(1., z * 3))), PI / 2, smooth(lin(z, .45, .95)))
        if behind is not None and z > .62:
            behind(b, i, page, lerp(.10, 1., ((z - .62) / .38) ** 1.5))
        dry = smooth(lin(b, b1 - into - .12, b1 - into + .04)) if into else 0.
        land, water = np.array(icing), np.array((.01, .06, .26))
        paper_ = paper(half=half, gain=2.0 + 1.0 * float(s.K[i]), water=lerp(water, land, dry), land=land, coast=.5 * (1 - dry)) if P is None else P(b, i)
        dough_(s, .5 + (w - b0) * TAU * spins, a, .48 * math.sin((w - b0) * 3.1 + .5) * (1 - z), .5, .47, .27 * near * (1 + .05 * float(s.Kslow[i])), roll=rolling[0] + rolling[1] * (w - b0) + rolling[2] * ramp(b, b1 - into - .08, b1 - into + .14) * (1 if into else 0), tiles=tiles, P=paper_, page=page)
    return paint(s, b0, b1, draw, expo=expo, **k)


def vinyl(s, b0, b1, spin=None, size=.47, tilt=(.62, .40), expo=1.1, cols=(PINK, VIOLET, ORANGE), kind=2, P=None, lean=.12, power=.62, **k):
    """The town, pressed as a record."""
    spin = spin or (lambda b: -surge(b, .7) * .75)

    def draw(b, i):
        page = backdrop(s, b, kind, power=power, r0=.30, cols=cols, turn=.12)
        record_(s, spin(b), lerp(*tilt, lin(b, b0, b1)), lean, .5, .48, (lerp(*size, lin(b, b0, b1)) if isinstance(size, tuple) else size) * (1 + .06 * float(s.Kslow[i])), reach=520., P=paper(gain=3.2 + 1.4 * float(s.K[i]), water=(.006, .03, .14)) if P is None else P(b, i), shine=(.75, .14, 1.25), label=(PINK, GOLD), page=page)
    return paint(s, b0, b1, draw, expo=expo, **k)


def houses_dance(s, b0, b1, a=((142, 5, 98), (126, 5, 70)), to=((74, 24, 55), (74, 27, 55)), fov=25., tall=2.2, sky=None, push=(), into=None, **k):
    """The old houses stretch to the music. into: a window (place, the way it looks, when): the lens flies through it at the end."""
    f = closer(s, push, .06)
    L3 = lambda q, u: lerp(np.asarray(q[0], float), np.asarray(q[1], float), u)

    def e(b):
        u = lin(b, b0, b1)
        p, q, w = L3(a, u), L3(to, u), fov * f(b)
        if into and b > into[2]:
            z = lin(b, into[2], b1)
            m, n = np.asarray(into[0], float), np.asarray(into[1], float)
            p = lerp(p, m + n * 1.5, 1 - (1 - z ** 1.5) ** 1.6)
            q = lerp(q, m, smooth(min(1., z * 1.8)))
            w = lerp(fov, 34., z)
        return Eye(tuple(p), to=tuple(q), fov=w, k=0.)
    calm = lambda b: 1. if not into else 1 - ramp(b, into[2] - .06, into[2] + .03)
    real(s, b0, b1, e, look=lambda b, i: DARK | dict(EQ=tall * calm(b)), sky=sky or (lambda b, i: copper(surge(b, .8), dense=11.)), **{**dict(lively=.13, bounce=.55), **k})


def windows(s, b0, b1, per=4., start=0., q=.56, expo=1.15, turn=.25, stop=1e9, behind=None, **k):
    """One window behind the other, as many as there are beats. behind: what the last of them looks out on."""
    wall, light = arr(((.50, .08, 1.), (1., .06, .50), (.05, .20, 1.), (.50, .08, 1.), (.04, .55, 1.), (1., .06, .50))), arr((GOLD, CYAN, PINK, GOLD, PINK, CYAN))

    def draw(b, i):
        C, M, _ = sheet(s)
        if behind:
            behind(b, i)
        panes(C, M, start + surge(b, .9) * per - b0 * per, turn, .5, .5, wall, light, arr((1., .80, .42)), q, float(s.K[i]), 1., stop)
    return paint(s, b0, b1, draw, expo=expo, **k)


def map_dive(s, b0, b1, times=1.5, start=.0, turns=.25, off=.04, P=None, big=5., k=(60., 330., 175.)):
    """In the harbour lies the town, and in its harbour the town. Gives what paint() wants. turns, off: so that the pier never lies like the letter it would be (at .32 of a turn)."""
    def draw(b, i):
        w = surge(b, .8)
        v = start + (w - b0) / (b1 - b0) * times
        flat_(s, k[0], k[1], (w * turns + off) * TAU, k[2] * big / 1.02 * big ** -(v % 1.), P=paper(gain=1.7 + .9 * float(s.K[i]), water=(.006, .046, .17)) if P is None else P(b, i), again=5, k=k, big=big)
    return draw


def deeper(s, b0, b1, expo=1.15, **k):
    return paint(s, b0, b1, map_dive(s, b0, b1, **k), expo=expo)


def mandala(s, b0, b1, kal=6, zoom=(1., .7), turn=.15, **k):
    """The tube through a kaleidoscope."""
    tube(s, b0, b1, **{**dict(run=1., ball=0, dots=0., roll=(0., .5), R=200., x=(-430, -150)), **k})
    q = Span(s, b0, b1)
    return q.set(KAL=kal, KZOOM=[lerp(*zoom, smooth(lin(v, b0, b1))) for v in q.beat / 4], KROT=[turn * TAU * (surge(v, .8) - b0) for v in q.beat / 4])


def mirrored(s, b0, b1, turn=0., roll=(-.10, .12), r=26., fov=50., dots=8., eye=None, aim=(20., 74., -40.), gap=75., run=0., bangs=(), push=(), fold_=-.02, **k):
    """48: there is a second town over the first one, upside down, and the ball between them."""
    c = np.asarray(aim, float)
    seat = eye or (lambda b: np.array((-10 + 8 * (b - b0), 74., 156 - 34 * (b - b0))))
    f = closer(s, push, .10)
    way = lambda b: unit(c - seat(b))
    o = dict(look=lambda b, i: DARK, ball=dict(at=lambda b: tuple(seat(b) + gap * way(b)), r=r), dots=dots, bangs=bangs)
    if run:
        o["sky"] = lambda b, i: pour(s, b) | dict(R=(run, 130., surge(b, .9) * 4, *OLD, 1.3, 0, 0.), rpal=s.look.hues)
    real(s, b0, b1, lambda b: Eye(tuple(seat(b)), to=tuple(seat(b) + way(b) * 100 - (0, 34, 0)), fov=fov * f(b), roll=lerp(*roll, (surge(b, .8) - b0) / (b1 - b0))), **{**o, **k})
    return Span(s, b0, b1).set(FOLDV=fold_, FOLDR=turn)


# ---------------------------------------------------------------- the lamps of the town
SWARM = {}


def lamp_shapes(n=1100):
    """Places for n lamps: in the streets, on a globe, a doughnut, a cube and a screw. Unit size but for the streets. Every lamp keeps its number from top to bottom, so that nothing crosses."""
    if n not in SWARM:
        D.go("town")
        a = F.L_("town_lamps")[:, :3].astype(float)
        a = a[np.argsort(np.linalg.norm(a[:, (0, 2)] - (20, 20), axis=1))[:n]]
        i = (np.arange(n) + .5) / n
        g = np.arange(n) * 2.399963
        y = 1 - 2 * i
        ball = np.stack([np.cos(g) * np.sqrt(1 - y * y), y, np.sin(g) * np.sqrt(1 - y * y)], 1)
        m = 13
        t, p = (np.arange(n) // m) / math.ceil(n / m) * TAU, (np.arange(n) % m) / m * TAU
        ring = np.stack([(1 + .42 * np.cos(p)) * np.cos(t), (1 + .42 * np.cos(p)) * np.sin(t), .42 * np.sin(p)], 1) / 1.25
        k = max(2, int(math.sqrt(n / 6)))
        u, v = np.meshgrid((np.arange(k) + .5) / k * 2 - 1, (np.arange(k) + .5) / k * 2 - 1)
        side = [np.stack(q, -1).reshape(-1, 3) for q in ((u, v, u * 0 + 1), (u, v, u * 0 - 1), (u * 0 + 1, u, v), (u * 0 - 1, u, v), (u, u * 0 + 1, v), (u, u * 0 - 1, v))]
        cube_ = np.concatenate(side) * .74
        cube_ = cube_[np.arange(n) % len(cube_)]
        h = i * 5 * TAU + (np.arange(n) % 2) * PI
        r = .62 + .06 * np.sin(np.arange(n) * 1.7)
        screw = np.stack([r * np.cos(h), 1.25 - 2.5 * i, r * np.sin(h)], 1)
        srt = lambda q: q[np.lexsort((np.arctan2(q[:, 2], q[:, 0]), -np.round(q[:, 1], 1)))]
        a = a[np.argsort(np.arctan2(a[:, 2] - 20, a[:, 0] - 20))]
        a = a[np.argsort(np.argsort(np.tile(np.arange(n), 1) * 7919 % n))]
        ring, cube_ = srt(ring), srt(cube_)
        faces = np.argmax(np.abs(cube_), 1) + 3 * (cube_[np.arange(n), np.argmax(np.abs(cube_), 1)] > 0)
        paint_ = dict(streets=np.zeros(n, int), globe=np.floor(i * 9).astype(int), ring=np.floor((np.arctan2(ring[:, 1], ring[:, 0]) / TAU % 1) * 12).astype(int), cube=faces, screw=np.arange(n) % 2 * 3 + np.floor(i * 6).astype(int))
        SWARM[n] = dict(streets=a, globe=ball, ring=ring, cube=cube_, screw=screw), paint_
    return SWARM[n]


def swarm(s, b0, b1, ways, at_=(20., 74., 20.), r=46., n=1100, spin_=.5, eye=None, power=2.2, sky=None, tall=.6, seed=3, glow=.55, far=.36, **k):
    """The lamps come out of the streets and dance. ways: (bar, shape); between two shapes they fly."""
    Q, paint_ = lamp_shapes(n)
    c = np.asarray(at_, float)
    late = np.random.default_rng(seed).uniform(0, 1, n)[:, None]
    H = np.array(s.look.hues, float)
    hue = lambda name, b: np.tile(np.array(GOLD), (n, 1)) if name == "streets" else H[(paint_[name] + int(b * 4 + 1e-6)) % len(H)]

    def place(name, b):
        q = Q[name]
        if name == "streets":
            return q
        w = surge(b, .8)
        return q @ spin(w * TAU * spin_, .42 + .2 * math.sin(w * 1.3), .12 * math.sin(w)).astype(float).T * r * (1 + .10 * math.exp(-fr(b * 4) * 4)) + c

    def sign(b, i):
        j = max(k_ for k_, (x, _) in enumerate(ways) if x <= b + 1e-6)
        x, name = ways[j]
        p = place(name, b)
        col = hue(name, b)
        if j:
            u = np.clip((b - x) / far * 1.6 - late * .6, 0, 1)
            u = 1 - (1 - u) ** 3
            was = ways[j - 1][1]
            o = place(was, b)
            p = o + (p - o) * u + np.array([0, 1., 0]) * (np.sin(u * PI) * (20 if was == "streets" else 0))
            col = hue(was, b) * (1 - u) + col * u
        return np.concatenate([p, np.full((n, 1), .9), col * power * (1 + .5 * float(s.K[i])), np.full((n, 1), glow)], 1)
    e = eye or (lambda b: Eye((-20 + 10 * (b - b0), 10, 190), to=(20, 58, 0), fov=22, k=0.))
    real(s, b0, b1, e, look=lambda b, i: DARK | dict(EQ=tall), sky=sky or (lambda b, i: pour(s, b, .34)), sign=sign, **k)


def wrung(s, b0, b1, twist, eye=None, run=0., **k):
    """The town wrings itself into a whirl round the ball. twist: bar -> how far."""
    k = dict(ball=dict(at=(56, 90, 20), r=17), dots=8.) | k
    real(s, b0, b1, eye or (lambda b: Eye((40, 110, 130), to=(40, 6, 26), fov=50)), look=lambda b, i: DARK | dict(SEA=(.020, .036, .15), LAMP=5.), sky=lambda b, i: pour(s, b) | (dict(R=(run, 150., b * 3, *OLD, 1.3, 0, 0.), rpal=s.look.hues) if run else {}), **k)
    q = Span(s, b0, b1)
    return q.set(SWIRLP=[twist(v) for v in q.beat / 4])


def church(s, b0, b1, ways=((0, 1.), (.25, 26.), (.5, 70.), (.75, 400.)), col=(1.1, .10, .75), r=5.5, home=(.77, .17, .155), meet=None, leave=.70, wash=(.42, .34, .50), **k):
    """55: the church, drawn in glowing wire, becomes the real one, a piece on every hit. home: where the ball hangs on the page (x, y, size); meet: where it stands in the picture after this one; at the end it comes there."""
    e = orbit(b0, b1, CHURCH, (62., 52.), (13., 15.), 3.40 / TAU, 3.60 / TAU, fov=(15.5, 16.5), aim=-1., k=0.)
    wide = lambda b: key(b, (b0, 1.), *[q for x, v in ways[1:] for q in ((b0 + x, steps(b0 + x - .01, 1., *[(b0 + y, w) for y, w in ways])), (b0 + x + .12, v))])

    def ball_at(b):
        u = 0. if meet is None else lin(b, b0 + leave, b1) ** 1.7
        x, y, z = lerp(np.array(home), np.array(meet or home), u)
        return tuple(off_page(e(b), x, y - .05 * math.sin(PI * u), z, r))
    P = e(b0 + .5).p
    f = unit(np.asarray(CHURCH) * (1, 0, 1) - P * (1, 0, 1))
    n = np.array((-f[2], 0, f[0]))
    near = lambda d, side, h, c, w, reach: [*(P * (1, 0, 1) + f * d + n * side + np.array((0, h, 0))), *(np.asarray(c) * w), reach, 0]
    now = lambda b: steps(b, 0, (b0 + .25, 1), (b0 + .5, 2), (b0 + .75, 3))
    lamp = lambda b, i: [near(*[(22, -7, 7), (17, 5, 6), (30, -2, 8)][now(b) - 1], (PINK, GOLD, VIOLET)[now(b) - 1], wash[now(b) - 1] * (1 + .8 * math.exp(-(b - b0 - .25 * now(b)) * 14)), 30.)] if now(b) else []
    real(s, b0, b1, e, look=lambda b, i: DARK | dict(WIRE=1., WX=CHURCH[0], WZ=CHURCH[2], WI=col, WRAD=wide(b), WBAND=3000., FLOOD=.42, MC=(.12, .06, .34)), sky=lambda b, i: pour(s, b, .62, speed=1.2),
         over=lambda b, i, e: coloured(F.light(), steps(b, PINK, (b0 + .25, (1., .30, .55)), (b0 + .5, (1., .62, .20)), (b0 + .75, (.62, .36, 1.))), .42), **{**dict(ball=dict(at=ball_at, r=r), dots=6., lamps=lamp), **k})


def moon_party(s, b0, b1, r=175., tall=1.5, eye=None, moon=(60., 245., -500.), rings=13., **k):
    """The ball stands over the harbour like a moon, chequered rings come out of it, and the houses dance."""
    e = eye or (lambda b: Eye((-20 + 10 * (b - b0), 8, 230 - 12 * (b - b0)), to=(20, 50, 0), fov=26, k=0.))
    real(s, b0, b1, e, look=lambda b, i: DARK | dict(EQ=tall), ball=dict(at=moon, r=r), sky=lambda b, i: halo(moon, e(b).p, surge(b, .8), power=.55 + .25 * float(s.K[i]), rings=rings, turn=b * .08, speed=3.), **{**dict(lively=.12, bounce=.35), **k})


def cubes(s, b0, b1, size=(.27, .33), turns=1., expo=1., **k):
    """The dream goes on, on every side of a cube."""
    r = lambda b: 520. * (150 / 520.) ** ((surge(b, .8) - b0) / (b1 - b0))
    g = lambda b: Eye((-30, 40, 215), to=(20, 80, -20), fov=56)

    def draw(b, i):
        look = night(s.look, **MOOD["town"]).but(**DARK, TIME=float(s.t[i]), BEAT=b * 4, PULSE=float(s.K[i]), LAMP=5.5)
        B = (1., 20., 30., 0., -1., 0., r(b), 4.2, 0., 0., 40., 0., .02, 0.)
        tex = np.nan_to_num(screen(View("town", g(b), look, bend=B, reflect=False), 2.6), nan=0., posinf=0., neginf=0.)
        w = surge(b, .8)
        backdrop(s, w, 1, power=.34 * (1 + .6 * float(s.K[i])), r0=.34, cols=(CYAN, VIOLET, PINK), parts=12)
        box(tex, spin(w * TAU * .25 * turns, .45 + .35 * math.sin(w * 1.9), .18 * math.sin(w * 1.3)), .5, .47, lerp(*size, smooth(lin(b, b0, b1))) * (1 + .09 * float(s.Kslow[i])), 1.15, tuple(np.asarray(tint(s, int(b * 4))) * 1.3), .06)
    return paint(s, b0, b1, draw, expo=expo, **k)


def coloured(C, tint_, most=.30):
    """What is white or grey gets a colour."""
    hi, lo = C.max(-1), C.min(-1)
    m = (hi - lo) < most * hi
    C[m] = hi[m, None] * np.asarray(tint_, np.float32)


def wrung_tower(s, b0, b1, half=.215, kind=3, cols=(VIOLET, CYAN, PINK), expo=.80, **k):
    """The houses of the town stand on top of one another, and somebody wrings them."""
    def draw(b, i):
        w = surge(b, .9)
        page = sheet(s)
        E.L.demo_tower(w * 2.6, .5, half * (1 + .08 * float(s.Kslow[i])), 1.3 + 1.1 * math.sin(w * PI * .5), 2.2 * math.sin(w * PI * .25 + .4), -w * 2.5, .07, 1.1 + 1.3 * float(s.K[i]), 3.)
        C, M, T = page
        coloured(C, (.62, .20, 1.))
        free = M == 0
        keep, kept = C[~free].copy(), M[~free].copy()
        aura(C, M, kind, .5, .47, w * 3., b * .08, 14, 3., arr(cols), .42 * (1 + .6 * float(s.K[i])), .05, .2)
        C[~free], M[~free] = keep, kept
    return paint(s, b0, b1, draw, expo=expo, **k)


def on_page(e, p, r):
    """Where a ball of r metres stands in the drone's picture: x, y and size as parts of the page."""
    v = e.R @ (np.asarray(p, float) - e.p)
    d, t = float(np.linalg.norm(v)), math.radians(e.fov)
    f = .5 * (e.k + math.cos(t)) / math.sin(t) / max(v[2] + e.k * d, 1e-6)
    return e.cx + v[0] * f, e.cy - v[1] * f * 9 / 16, r * f * d / math.sqrt(max(d * d - r * r, r * r * .02))


def off_page(e, x, y, size, r):
    """The other way round: where a ball of r metres has to be to stand at x, y in that size."""
    t = 2 * math.tan(math.radians(e.fov))
    lo, hi = r * 1.02, 1e5
    for _ in range(60):
        m = math.sqrt(lo * hi)
        p = e.p + np.array(((x - e.cx) * t * m, (e.cy - y) * 16 / 9 * t * m, m)) @ e.R
        lo, hi = (m, hi) if on_page(e, p, r)[2] > size else (lo, m)
    return p


def town_rise(s, b0, b1, moon=((70., 20., -500.), (44., 300., -500.)), r=(205., 225.), eye=None, spins=.50, run=0., rim=VIOLET, tall=.5, start=.20, **k):
    """The town rises over the town: a planet behind its own roofs."""
    town_map()
    e_ = eye or (lambda b: Eye((-30 + 14 * (b - b0), 8, 230 - 10 * (b - b0)), to=(20, 46, 0), fov=25.5, k=0.))
    M_ = lambda b: lerp(np.asarray(moon[0]), np.asarray(moon[1]), ease_out(np.float64(lin(b, b0, b1)), 2))

    def over(b, i, e):
        C, M, Z = F.light(), F.material(), F.depth()
        near = Z < 1e8
        keep, kept = C[near].copy(), M[near].copy()
        x, y, z = on_page(e, M_(b), lerp(*r, lin(b, b0, b1)))
        globe_(s, start + (surge(b, 1.) - b0) / (b1 - b0) * spins, .75, .12, x, y, z * (1 + .04 * float(s.Kslow[i])), 600., P=paper(gain=2.0 + 1.2 * float(s.K[i]), water=(.006, .040, .16), run=run, phase=surge(b, .9) * 3, long=240.), rim=rim, page=(C, M, MAP["map"]))
        C[near], M[near] = keep, kept
    real(s, b0, b1, e_, look=lambda b, i: DARK | dict(EQ=tall), sky=lambda b, i: halo(tuple(M_(b)), e_(b).p, surge(b, .8), power=.42 + .25 * float(s.K[i]), rings=12., turn=b * .06, parts=16, speed=3., cols=(CYAN, VIOLET, PINK)),
         lamps=lambda b, i: [[*M_(b), *(np.array(VIOLET) * .8), 380., 0]], over=over, lively=.12, **k)


def crown(b, hit, spb, places, glow=1.):
    """Shells round the ball. places: x, y (parts of the page), size, two colours, beats after the hit."""
    out = []
    for j, (x, y, size, c1, c2, late) in enumerate(places):
        t = ((b - hit) * 4 - late) * spb
        if t > 0:
            t += .07
            out.append([x, y, t, size, *rgb(c1, 1.7 * glow), *rgb(c2, 1.5 * glow), 64 if size > .5 else 46, j + 3, .0052, .22 + .35 * min(1., t), .25])
    return np.array(out, float).reshape(-1, 15)


def awake(s, b0, b1, hits, last):
    """63: the last kicks. On each of them the lights come back, from the harbour up to the hills; on the last hit everything is there and stands."""
    moon = np.array((60., 190., -500.))
    on = lambda b: steps(b, 1., *[(h, v) for h, v in zip(hits, (75., 190., 420.))], (last, 1e4))
    dim = lambda b: steps(b, 0., *[(h, v) for h, v in zip(hits, (.12, .24, .36))], (last, 1.))
    places = [(.46, .42, .98, GOLD, GOLD, 0.), (.15, .22, .36, CYAN, CYAN, .10), (.86, .24, .36, PINK, PINK, .18), (.50, .12, .34, VIOLET, CYAN, .30), (.12, .44, .24, PINK, GOLD, .46), (.91, .45, .24, VIOLET, PINK, .56), (.30, .08, .22, PINK, VIOLET, .75), (.74, .09, .22, GOLD, PINK, .90)]

    def over(b, i, e):
        q = crown(b, last, s.spb, places)
        if len(q):
            bursts(F.light(), F.material(), F.depth(), q, True)
    real(s, b0, b1, lambda b: Eye((-14 + 4 * (b - b0), 8, 222), to=(20, 50, 0), fov=(26.5 - .9 * (b - b0)) * (1 - .05 * math.exp(-(b - max([h for h in (b0 - 1, *hits, last) if h <= b + 1e-6])) * 14)), k=0.),
         look=lambda b, i: DARK | dict(EQ=.9 * dim(b), LITX=20., LITZ=20., LITR=on(b)) | (dict(PULSE=.9, WIN=5., LAMP=4., SEA=(.012, .034, .12)) if b >= last - 1e-6 else {}), ball=dict(at=tuple(moon), r=165), sky=lambda b, i: copper(b, power=.52 * dim(b) - .33 * ramp(b, last, last + .12), dense=10.), over=over, lively=.12)
    bang(s, last)
    q = Span(s, last, s.b1)
    q.top(KICK=.6, SNARE=.4, HAT=.4)                         # and stays bright, although the music has gone
    q.set(SAT=1.6)
    q.mul(EXPO=1 + .5 * np.clip((q.beat / 4 - last - .06) / .16, 0, 1))


def back(b0, f=1.):
    """Time that runs backwards from b0."""
    return lambda b: b0 - (b - b0) * f


def rewind(s, hits, end):
    """61: the dream runs backwards, a picture on every hit."""
    H = list(hits) + [end]
    J = lambda b, i: paper(run=1., phase=-surge(b, .9) * 3, long=240., gain=3.4)
    shots = [lambda a, z: cubes(s, a, z, size=(.36, .30), turns=-1.),
             lambda a, z: mandala(s, a, z, x=(-130, -180), zoom=(.8, .9)),
             lambda a, z: mirrored(s, a, z, dots=9., roll=(.06, .02)),
             lambda a, z: swarm(s, a, z, [(a - 1, "globe")], r=52.),
             lambda a, z: windows(s, a, z, per=-6.),
             lambda a, z: vinyl(s, a, z, spin=lambda b: surge(b, .7) * 1.5, P=J),
             lambda a, z: dough_hole(s, a, z, into=0, spins=-.3, flat=True),
             lambda a, z: world(s, a, z, size=(.44, .38), P=J, rim=PINK, kind=2, cols=(CYAN, VIOLET, PINK), start=.62, spins=-.2),
             lambda a, z: tube(s, a, z, run=1., x=(-120, -200), roll=(.6, .3), dots=5.),
             lambda a, z: wrung(s, a, z, lambda b: lerp(5., 1.5, lin(b, a, z)))]
    for j, f in enumerate(shots[:len(H) - 1]):
        f(H[j], H[j + 1])
    nudge(s, H[:-1], chroma=3.)


def clap(b):
    """An eighth after every clap."""
    return .25 - 1e-6 <= fr(b * 2) / 2 < .25 + .125 - 1e-6


def race(s, b0, b1):
    """Low down the old street, from the harbour up; it ends in the sky."""
    E_ = ears(s)
    keys = [(-.3, (20.3, 10., 15.)), (0, (20.2, 7.5, 6.)), (.25, (20.3, 7.2, -5.5)), (.5, (20., 7.2, -16.)), (.75, (17.6, 7.2, -26.5)), (1., (13., 7.2, -36.5)), (1.25, (7.8, 8., -47.)), (1.42, (6.8, 15., -55.)), (1.6, (8.5, 28., -62.)), (1.8, (12., 42., -72.)), (2.1, (16., 52., -90.)), (2.4, (18., 60., -105.))]
    P = Q.path(s, b0, keys, bank=0.)
    return Q.s_gates(s, b0, b1, P, r=lambda b: 3.6 + 4.6 * smooth(lin(b, b0 + 1.1, b0 + 1.5)), cols=(PINK, CYAN, VIOLET), look=lambda b, i: dict(WIN=3.4 + 6. * E_("lead", b) + 3. * float(s.S[i]), LAMP=1.1), wlook=lambda b, i: dict(WTH=2., WIN=2. + 5. * E_("lead", b)))


def comedown_trip(s):
    """The town falls asleep and dreams of itself: it folds up, and is a tube, a planet, a doughnut, a record; the houses dance, the lamps leave the streets. Then the last hits wake it."""
    town_map()
    # 31: one light after the other goes out; the ball stays
    moonrise(s, s.b0 - .01, 32)
    # 32: the drop. The town stands up, comes over and closes
    fold(s, 32, 34)
    tube(s, 34, 36, into=.45)
    # 36: from outside it is a planet; then it has a hole, and behind the hole a record turns
    world(s, 36, 37.5)
    disc = lambda b, i, page, z: record_(s, -surge(b, .7) * .75, .62, .12, .5, .48, .47 * z, reach=520., P=paper(gain=3.2, water=(.006, .03, .14)), shine=(.75, .14, 1.25), label=(PINK, GOLD), page=page)
    dough_hole(s, 37.5, 39, behind=disc)
    # 39: the fill: always the same circle, always something else
    vinyl(s, 39, 39.25)
    world(s, 39.25, 39.5, size=(.44, .44), kind=2, start=.3, spins=.2, cols=(CYAN, PINK, VIOLET))
    dough_hole(s, 39.5, 39.6875, into=0, cols=(PINK, VIOLET, CYAN), flat=True)
    snap = lambda b: b < 39.8125 - 1e-6 or 39.875 - 1e-6 <= b < 39.9375 - 1e-6
    size = lambda b: steps(b, 3.6, (39.8125, 4.6), (39.875, 5.8), (39.9375, 7.2)) * (1 + .05 * math.exp(-fr(b * 16) * 4))

    def four(b, i):
        if snap(b):
            Q.canvas((0., .010, .007), (0., .004, .003))
            Q.wires(Q.orb((0., 0., 0.), size(b), .35 * b, glow=1.9), Q.FLAT(b), 3.2)
        else:
            backdrop(s, b, 1, power=.60, r0=.2, dense=3.6, parts=12, cols=(PINK, CYAN, VIOLET), speed=5.)
    Q.show(s, 39.6875, 40, four, Q.FLAT, lambda b: np.zeros(3), size, hide=snap, cut=snap, expo=1.05)
    nudge(s, at(39, 0, 4, 8, 11, 13, 14, 15), chroma=3.)
    # 40: the houses dance; through one of their windows into the next
    houses_dance(s, 40, 41.5, push=drums(s, 40, 41.5), into=((91.8, 4.9, 73.2), (.72, 0., -.69), 41.19), ball=dict(at=(120, 46, 90), r=8.), dots=5.)
    windows(s, 41.5, 43, stop=5, behind=map_dive(s, 43, 44.5))
    # 43: in the harbour of the town lies the town
    deeper(s, 43, 44.5)
    # 44.5: the lamps leave the streets
    swarm(s, 44.5, 47, [(44, "streets"), (44.5, "globe"), (45.25, "ring"), (45.75, "cube"), (46.25, "screw"), (46.625, "globe")])
    # 47: wrung out, held, and let go on four hits
    wrung(s, 47, 48, wire=True, ball=dict(at=lambda b: (41, 47 + 4 * math.sin(b * 9), 70), r=lambda b: 19. + 4. * Q.dying(b, at(47, 0, 4, 12, 13, 14, 15), 14.)), wover=Q.raining(s, gain=lambda b: .62 * (1 - lin(b, 47.7, 47.95)), dens=.5, speed=16.), wlook=lambda b, i: dict(EQ=.9, WIN=5. * float(s.S[i]), WFAR=.6), twist=lambda b: key(b, (47, 0.), (47.25, 5.), (47.74, 6.), (47.78, 4.5), (47.81, 4.5), (47.84, 3.), (47.87, 3.), (47.90, 1.5), (47.935, 1.5), (47.97, 0.)))
    nudge(s, at(47, 0, 12, 13, 14, 15), chroma=4.)
    # 48: the second groove: a second town, upside down over the first
    mirrored(s, 48, 50, push=drums(s, 48, 50), wire=clap); bang(s, 48)
    race(s, 50, 51.5)
    mandala(s, 51.5, 53)
    cubes(s, 53, 54, size=(.26, .34))
    moon_party(s, 54, 55)
    # 55: a breath. The church, first as a drawing
    church(s, 55, 56, meet=(.476, .389, .36))
    # 56: everything at once
    P = [(.22, .22), (.5, .10), (.86, .36), (.32, .12), (.2, .2), (.80, .18), (.16, .36), (.72, .26)]
    fold(s, 56, 57.5, R=(700., 190.), quick=1.9, hoop=0., side=-1., snap=.12, r_=(60., 56.), boom=[(h, *P[j % 8], .60, 2 * j) for j, h in enumerate(drums(s, 56, 57.5)[::2])])
    town_rise(s, 57.5, 59)
    wrung_tower(s, 59, 60)
    houses_dance(s, 60, 61, a=((112, 5, 165), (98, 5, 168)), to=((70, 17, 66), (70, 17, 66)), fov=21., tall=2.6,
                 sky=lambda b, i: halo((74, 24, 66), (112 - 14 * (b - 60), 5, 165 + 3 * (b - 60)), surge(b, .8), power=.42 + .2 * float(s.K[i]), parts=14, turn=b * .12, only_rays=True, cols=(CYAN, VIOLET, PINK)))
    # 61: the dream runs backwards
    rewind(s, drums(s, 61, 63), 63)
    # 63: the last kicks, and the town wakes up
    awake(s, 63, s.b1, at(63, 0, 4, 8), 64.)
    q = Span(s, s.b0, 64.)
    q.mul(SAT=1.3)

