"""New Year's Eve: fireworks, a city, mirrors, champagne, confetti, a clock."""
import math

import numpy as np
from numba import njit

from .ctl import *           # noqa: F401,F403
from .kernels import (BALL, BG, BULB, CROWDM, FLOOR, GIFT, JIT_OPTS, LAMPS, LEDM, SNOWM, SPARKM, TRAIL, TRUNK, _clamp, _fire, _h, _room, _screen, _seg, _ss, _view)

CITY = TRUNK                                              # houses are set in the upright characters


# ---------------------------------------------------------------- fireworks

PEONY, WILLOW, RING, PALM, CRACKLE, STARRY, FAN, HEART = range(8)


@njit(inline="always", fastmath=True)
def _aim(kind, i, n, seed):
    """Which way star i of a shell flies, and how far."""
    g = i * 2.39996323 + seed
    h1, h2 = _h(i, seed, 1.7), _h(i, seed, 4.1)
    if kind == RING:
        if i % 3 == 2:                                    # a small ball of another colour in the middle
            y = 1 - 2 * (i + .5) / n
            r = math.sqrt(max(0., 1 - y * y))
            return math.cos(g) * r * .42, y * .42, math.sin(g) * r * .42, 1.
        a = i / n * 6.28318 * 1.5
        c, s = math.cos(a), math.sin(a)
        t = .5 + .9 * _h(seed, 2., 3.)
        w = _h(seed, 5., 1.) * 6.28
        x, y, z = c, s * math.sin(t), s * math.cos(t)
        return x * math.cos(w) - y * math.sin(w), x * math.sin(w) + y * math.cos(w), z, 0.
    if kind == STARRY or kind == HEART:                    # a figure in the sky, facing us
        a = i / n * 6.28318
        if kind == STARRY:
            k = a / 6.28318 * 10
            j = math.floor(k)
            f = k - j
            r0, r1 = (1., .42) if int(j) % 2 == 0 else (.42, 1.)
            a0, a1 = 1.5708 + j * .628318, 1.5708 + (j + 1) * .628318
            x, y = r0 * math.cos(a0) * (1 - f) + r1 * math.cos(a1) * f, r0 * math.sin(a0) * (1 - f) + r1 * math.sin(a1) * f
        else:
            x = math.sin(a) ** 3
            y = (13 * math.cos(a) - 5 * math.cos(2 * a) - 2 * math.cos(3 * a) - math.cos(4 * a)) / 16
        return x * 1.05, y * 1.05, (h1 - .5) * .10, 0.
    if kind == FAN:                                        # up from the ground
        a = (h1 - .5) * 1.5
        b = (h2 - .5) * .8
        q = .55 + .6 * _h(i, seed, 8.)
        return math.sin(a) * q, math.cos(a) * math.cos(b) * q, math.sin(b) * q, 0.
    y = 1 - 2 * (i + .5) / n
    r = math.sqrt(max(0., 1 - y * y))
    q = .90 + .20 * h1 if kind != CRACKLE else .35 + .75 * h1
    if kind == PALM:
        y = .15 + .85 * abs(y)
        q = .8 + .35 * h1
    if kind == PEONY and i % 3 == 2:                       # a second shell inside the first
        return math.cos(g) * r * .55, y * .55, math.sin(g) * r * .55, 1.
    return (math.cos(g) * r + (h1 - .5) * .10) * q, (y + (h2 - .5) * .10) * q, math.sin(g) * r * q, 0.


@njit(inline="always", fastmath=True)
def _dot(ix, iy, d, r, g, b, w, zb, rgb, mat):
    if 0 <= ix < SW and 0 <= iy < SH and d < zb[iy, ix]:
        rgb[iy, ix, 0] += r * w
        rgb[iy, ix, 1] += g * w
        rgb[iy, ix, 2] += b * w
        m = mat[iy, ix]
        if w > .10 and (m == BG or m == FLOOR or m == CITY or m == TRAIL):
            mat[iy, ix] = SPARKM


@njit(inline="always", fastmath=True)
def _wet(ix, iy, r, g, b, w, wob, rgb, mat):
    """The same spark in the water: it does not stay where it is, and breaks up."""
    ix += int(2.4 * math.sin(iy * .9 + wob) + 1.5 * math.sin(iy * .37 - wob * 1.7))
    if 0 <= ix < SW and 0 <= iy < SH and mat[iy, ix] == FLOOR:
        rgb[iy, ix, 0] += r * w
        rgb[iy, ix, 1] += g * w
        rgb[iy, ix, 2] += b * w


@njit(**JIT_OPTS)
def fireworks(W, hues, fall_, flip, C, cam, zb, rgb, mat):
    """Shells: rows of x, y, z, age (negative: still climbing), kind, colour, second colour, size, seed, stars, power, launch x.
    flip: the level of the water, if there is any (above -50): then they are drawn upside down in it."""
    wet = flip > -50
    wob = C[BEAT] * 2.1
    own = cam.copy()
    own[13] = own[14] = own[15] = own[16] = 0.
    own[17] = 1.
    nh = len(hues)
    for j in range(len(W)):
        X, Y, Z, t, size, seed, power = W[j, 0], W[j, 1], W[j, 2], W[j, 3], W[j, 7], W[j, 8], W[j, 10]
        kind, n = int(W[j, 4]), int(W[j, 9])
        c0, c1 = int(W[j, 5]) % nh, int(W[j, 6]) % nh
        if wet:
            power *= .55
        if t < 0:                                          # a comet on its way up
            T = .85
            for i in range(46):
                u = 1 + (t - i * .011) / T
                if u < 0 or u > 1:
                    continue
                e = 1 - (1 - u) ** 2
                x = W[j, 11] + (X - W[j, 11]) * u + .05 * math.sin(u * 21 + seed)
                y = -2.4 + (Y + 2.4) * e
                a, b, d = _view(x, 2 * flip - y if wet else y, Z, own)
                if d < .3:
                    continue
                sx, sy, k = _screen(a, b, d, own)
                w = power * (1 - i / 46.) ** 1.6 * 1.5
                q = _h(i, seed, math.floor(C[FRAME] * .5))
                ox = (q - .5) * i * .09
                if wet:
                    _wet(int(sx + ox), int(sy), 1.2, .85, .45, w, wob, rgb, mat)
                    continue
                _dot(int(sx + ox), int(sy), d, 1.2, .85, .45, w, zb, rgb, mat)
                if i < 4:
                    _dot(int(sx) + 1, int(sy), d, 1.2, 1., .8, w, zb, rgb, mat)
                    _dot(int(sx), int(sy) + 1, d, 1.2, 1., .8, w, zb, rgb, mat)
            continue
        if kind == PALM:
            power *= 1.5
        life = 1.7 if kind == PEONY or kind == CRACKLE else 3.4 if kind == WILLOW else 1.9 if kind != PALM else 2.3
        if t > life * 1.15:
            continue
        drag = 2.7 if kind != WILLOW else 2.0
        fall = .55 if kind != WILLOW and kind != PALM else 1.05
        tail = .34 if kind in (PEONY, RING) else 1.35 if kind == WILLOW else .70 if kind == PALM else .10 if kind in (STARRY, HEART) else .16 if kind == CRACKLE else .40
        m = 18 if kind == WILLOW else 12 if kind == PALM or kind == FAN else 8
        a, b, d = _view(X, Y, Z, own)
        if d > .4 and t < .22 and not wet:                 # the flash in the middle, with rays
            sx, sy, k = _screen(a, b, d, own)
            R = min(size * k * (.40 + 1.5 * t), 170.)
            f = power * 1.1 * (1 - t / .22) ** 2
            for yy in range(max(0, int(sy - R)), min(SH, int(sy + R) + 1)):
                for xx in range(max(0, int(sx - R)), min(SW, int(sx + R) + 1)):
                    q = 1 - math.sqrt((xx + .5 - sx) ** 2 + (yy + .5 - sy) ** 2) / R
                    if q > 0 and d < zb[yy, xx]:
                        q = (.9 * q ** 5 + .9 * q * abs(math.cos(math.atan2(yy + .5 - sy, xx + .5 - sx) * 5 + seed)) ** 14) * f
                        rgb[yy, xx, 0] += (hues[c0, 0] * .6 + .45) * q
                        rgb[yy, xx, 1] += (hues[c0, 1] * .6 + .45) * q
                        rgb[yy, xx, 2] += (hues[c0, 2] * .6 + .45) * q
        for i in range(n):
            vx, vy, vz, other = _aim(kind, i, n, seed)
            own_life = life * (.72 + .40 * _h(i, seed, 6.6))
            if t > own_life + tail * .5:
                continue
            c = c1 if other > .5 else c0
            r0, g0, b0 = hues[c, 0], hues[c, 1], hues[c, 2]
            if kind == WILLOW or kind == PALM:
                r0, g0, b0 = .5 * r0 + fall_[0], .5 * g0 + fall_[1], .5 * b0 + fall_[2]
            fade = 1 - _ss(.45, 1., t / own_life)
            late = _ss(.45, .75, t / own_life)
            if late > 0 or kind == CRACKLE and t > .35:    # they glitter as they go out
                q = _h(i, math.floor(C[FRAME] * .5 + i), seed)
                fade *= 1 - .85 * max(late, .8 if kind == CRACKLE and t > .35 else 0.) * (1 if q < .62 else -.5)
            hot = math.exp(-t * 7.)
            px = py = -1e6
            pd = 0.
            for s in range(m + 1):
                u = t - tail * s / m * min(1., .25 + t * 1.6)
                if u < 0:
                    break
                e = (1 - math.exp(-drag * u)) * size
                x = X + vx * e
                y = Y + vy * e - fall * (u - (1 - math.exp(-drag * u)) / drag) * (.75 + .5 * _h(i, 3., seed)) * (.5 + .5 * size)
                z = Z + vz * e
                a, b, d = _view(x, 2 * flip - y if wet else y, z, own)
                if d < .25:
                    break
                sx, sy, k = _screen(a, b, d, own)
                w = 2.1 * power * fade * (1 - s / (m + 1.)) ** (1.3 if kind != WILLOW else 1.0) * (1.6 if s == 0 else 1.0)
                if kind == WILLOW and s > 3:
                    w *= .55 + .9 * _h(i, math.floor((t - u) * 40 - t * 40), seed)
                fog = 1 / (1 + .010 * max(0., d - 4) ** 2)
                w *= fog
                r, g, b_ = r0 + hot * .9, g0 + hot * .85, b0 + hot * .7
                if s == 0:                                 # the head
                    r, g, b_ = r + .22, g + .22, b_ + .22
                    q = 2 if k > 20 else 1
                    q = 3 if k * size > 150 or kind == PALM and k > 24 else q
                    if k > 150:
                        q = min(8, int(k * .021))
                    for yy in range(int(sy), int(sy) + q):
                        for xx in range(int(sx), int(sx) + q):
                            if wet:
                                _wet(xx, yy, r, g, b_, w, wob, rgb, mat)
                            else:
                                _dot(xx, yy, d, r, g, b_, w, zb, rgb, mat)
                elif px > -1e5:
                    L = max(abs(sx - px), abs(sy - py))
                    if L < 400:
                        o = int(L)
                        fat = 1 if k < 130 else 2 if k < 230 else 3
                        up = abs(sx - px) > abs(sy - py)
                        for q in range(1, o + 1):
                            v = q / (o + 1.)
                            if wet:
                                _wet(int(px + (sx - px) * v), int(py + (sy - py) * v), r, g, b_, w, wob, rgb, mat)
                            else:
                                for c in range(fat):
                                    _dot(int(px + (sx - px) * v) + (0 if up else c), int(py + (sy - py) * v) + (c if up else 0), d, r, g, b_, w, zb, rgb, mat)
                px, py, pd = sx, sy, d


# ---------------------------------------------------------------- the sky

@njit(inline="always", fastmath=True)
def _soft(x, y, seed, n):
    """Smooth noise, 0 to 1; it comes round again after n in x."""
    i, j = math.floor(x), math.floor(y)
    u, v = x - i, y - j
    u, v = u * u * (3 - 2 * u), v * v * (3 - 2 * v)
    i, k = i - n * math.floor(i / n), i + 1 - n * math.floor((i + 1) / n)
    a, b, c, d = _h(i, j, seed), _h(k, j, seed), _h(i, j + 1, seed), _h(k, j + 1, seed)
    return (a + (b - a) * u) * (1 - v) + (c + (d - c) * u) * v


@njit(inline="always", fastmath=True)
def _haze(az, el, ph, rim, mist):
    """Clouds of coloured smoke that drift along up there. rim 1: at the edge of the picture, where they are thicker; between them it stays black."""
    q = .64 * _soft(az * 3.0239 + ph * .5, el * 3.3 - ph * .35, 5., 19.) + .36 * _soft(az * 6.5254 - ph * .8, el * 7.1 + ph * .4, 6., 41.)
    q = _ss(.54 - .17 * rim, .90 - .16 * rim, q) * (.10 + .90 * rim * rim)
    w = 2.2 * _soft(az * 1.7507 - ph * .3, el * 1.5 + ph * .2, 8., 11.) - .1
    if w < 1:
        w = _ss(.25, .75, w)
        return q * (mist[0, 0] + (mist[1, 0] - mist[0, 0]) * w), q * (mist[0, 1] + (mist[1, 1] - mist[0, 1]) * w), q * (mist[0, 2] + (mist[1, 2] - mist[0, 2]) * w)
    w = _ss(1.25, 1.75, w)
    return q * (mist[1, 0] + (mist[2, 0] - mist[1, 0]) * w), q * (mist[1, 1] + (mist[2, 1] - mist[1, 1]) * w), q * (mist[1, 2] + (mist[2, 2] - mist[1, 2]) * w)


@njit(**JIT_OPTS)
def heaven(glow, W, hues, C, cam, spots, cols, turn, mist, out):
    """The dark above a city: a glow on the horizon, a few stars, smoke lit by the shells, and the dots a mirror ball throws about."""
    e = C[BGI]
    cr, sr = cam[8], cam[9]
    pitch = math.asin(_clamp(cam[3], -1., 1.))
    own = cam.copy()
    own[13] = own[14] = own[15] = own[16] = 0.
    own[17] = 1.
    m = 0
    L = np.empty((32, 7), np.float32)                        # shells that light the smoke: place, reach, colour
    for j in range(len(W)):
        t = W[j, 3]
        if t < 0 or t > 1.5 or m >= 32:
            continue
        a, b, d = _view(W[j, 0], W[j, 1], W[j, 2], own)
        if d < .5:
            continue
        sx, sy, k = _screen(a, b, d, own)
        f = .16 * W[j, 10] * math.exp(-t * 2.6) * (1 - math.exp(-t * 40))
        c = int(W[j, 5]) % len(hues)
        L[m, 0], L[m, 1], L[m, 2], L[m, 3] = sx / SX, sy / SY, W[j, 7] * k * 1.9, 0.
        L[m, 4], L[m, 5], L[m, 6] = hues[c, 0] * f, hues[c, 1] * f, hues[c, 2] * f
        m += 1
    nc = len(cols)
    puff = C[HAZE] * (.85 + .30 * C[KICK] + .25 * C[SNARE])
    for gy in range(GY):
        for gx in range(GX):
            X, Y = (gx + .5) * SX - cam[6], cam[7] - (gy + .5) * SY
            X, Y = cr * X + sr * Y, -sr * X + cr * Y
            el = math.atan2(Y, math.sqrt(X * X + cam[5] * cam[5])) - pitch
            az = C[YAW] + math.atan2(X, cam[5])
            h = math.exp(-3.4 * abs(el + .06))
            top = _ss(.1, 1.2, el)
            q = (.92 + 2.0 * h) * (1 - .22 * top) * (1 + .20 * C[KICK]) * (1 + .13 * math.sin(az * 3 + 1.7 * math.sin(el * 2.3 + .4)))         # never black, not even straight up
            r, g, b = glow[0] * q, glow[1] * q, glow[2] * q
            if puff > .001:
                q, p, h = _haze(az, el, C[BEAT] * .07, _ss(.30, .92, max(abs(2 * (gy + .5) / GY - 1), .9 * abs(2 * (gx + .5) / GX - 1))), mist)
                r, g, b = r + q * puff, g + p * puff, b + h * puff
            if el > .02:                                    # stars
                u, v = math.floor(az * 26), math.floor(el * 26)
                q = _h(u, v, 9.)
                if q > .955:
                    q = (.07 + .13 * _h(u, v, 2.)) * (.7 + .3 * math.sin(C[BEAT] * .8 + u)) * _ss(.02, .25, el)
                    # one character each
                    du, dv = az * 26 - u - .5, el * 26 - v - .5
                    if abs(du) < 13. / cam[5] * SX and abs(dv) < 13. / cam[5] * SY:
                        r, g, b = r + q, g + q, b + q * 1.15
            for j in range(m):
                dx, dy = (gx + .5 - L[j, 0]) * SX, (gy + .5 - L[j, 1]) * SY
                q = 1 - (dx * dx + dy * dy) / (L[j, 2] * L[j, 2])
                if q > 0:
                    q = q * q * (.75 + .25 * math.sin(gx * .21 + 1.7 * math.sin(gy * .13 + j)))
                    r, g, b = r + L[j, 4] * q, g + L[j, 5] * q, b + L[j, 6] * q
            if spots > .01:
                a = az * 1.0 + turn
                row = math.floor(el / .17)
                a += (row % 2) * .1
                w = max(.25, math.cos(min(1.5, abs(row * .17))))
                u = a * w / .20
                k = math.floor(u)
                h1, h2 = _h(k, row, 3.3), _h(k, row, 7.7)
                du = (u - k - .5 - (h1 - .5) * .45) * .20
                dv = el - (row + .5 + (h2 - .5) * .45) * .17
                q = (du * du + dv * dv * 1.3) / (.030 + .022 * h1) ** 2
                if q < 1.4:
                    q = (1 - _ss(.5, 1.4, q)) * spots * (.35 + .65 * h2)
                    c = int(h1 * 97) % (nc + 1)
                    if c == nc:
                        r, g, b = r + .13 * q, g + .13 * q, b + .14 * q
                    else:
                        r, g, b = r + cols[c, 0] * .15 * q, g + cols[c, 1] * .15 * q, b + cols[c, 2] * .15 * q
            out[gy, gx, 0], out[gy, gx, 1], out[gy, gx, 2] = r * e, g * e, b * e


# ---------------------------------------------------------------- the city

@njit(inline="always", fastmath=True, error_model='numpy')
def _wave(x, z, plan):
    """How much the shock lifts whatever stands here (in blocks). plan[8:]: how far it has got, how strong it is, where it started."""
    if plan[9] < .002:
        return 0.
    x, z = x * 1.35 - plan[10], z * 1.35 - plan[11]
    d = (math.sqrt(x * x + z * z) - plan[8]) / 1.5
    return plan[9] * math.exp(-d * d)


@njit(inline="always", fastmath=True)
def _tall(ix, iz, spec, plan):
    """Height of the house on block ix, iz. plan: how tall, how far from the middle they start, how much they dance, how clustered."""
    x, z = ix + .5, iz + .5
    r = math.sqrt(x * x + z * z) * 1.35
    if r < plan[1]:
        return 0.
    endless = plan[1] < 0
    q = _h(ix, iz, 1.)
    h = .35 + 1.0 * q + 3.4 * q ** 7                         # a few towers over many houses
    h *= plan[0]
    if not endless:
        h *= (.55 + .45 * _ss(plan[1], plan[1] + 3.5, r)) * (1 - .55 * _ss(9., 20., r))
    b = int(_h(ix, iz, 5.) * 22)
    return h * (1 + plan[2] * (spec[b] ** 1.4 - .25) + _wave(x, z, plan))


A, IN = 1.35, .13                                        # block to block, half a street


@njit(fastmath=True, cache=True, nogil=True, error_model='numpy')
def _trace(ox, y0, oz, dx, dy, dz, t0, far, ceiling, ground, spec, plan):
    """First wall or roof along a ray: which face (0 none, 1 and 2 walls, 3 roof), how far, which block, how high the house is."""
    x, z = ox + dx * t0, oz + dz * t0
    ix, iz = math.floor(x / A), math.floor(z / A)
    stx, stz = (1 if dx > 0 else -1), (1 if dz > 0 else -1)
    tx = ((ix + (stx > 0)) * A - ox) / dx if abs(dx) > 1e-6 else 1e9
    tz = ((iz + (stz > 0)) * A - oz) / dz if abs(dz) > 1e-6 else 1e9
    ddx, ddz = A / max(abs(dx), 1e-6), A / max(abs(dz), 1e-6)
    for _ in range(46):
        h = _tall(ix, iz, spec, plan)
        if h > 0:
            top = ground + h
            a0, a1 = ix * A + IN, (ix + 1) * A - IN             # the house stands a little inside its block
            b0, b1 = iz * A + IN, (iz + 1) * A - IN
            u0, u1 = (a0 - ox) / dx, (a1 - ox) / dx
            if u0 > u1:
                u0, u1 = u1, u0
            v0, v1 = (b0 - oz) / dz, (b1 - oz) / dz
            if v0 > v1:
                v0, v1 = v1, v0
            a, b = max(u0, v0), min(u1, v1)
            if a < b and b > .05:
                if a > .05 and y0 + dy * a < top:
                    return (1 if u0 > v0 else 2) if a < far else 0, a, ix, iz, top
                if dy < 0:                                    # down onto the roof
                    w = (top - y0) / dy
                    if max(a, .05) <= w < b:
                        return 3 if w < far else 0, w, ix, iz, top
        if tx < tz:
            t = tx
            tx += ddx
            ix += stx
        else:
            t = tz
            tz += ddz
            iz += stz
        if t > far or (dy > 0 and y0 + dy * t > ceiling):
            break
    return 0, far, ix, iz, 0.


@njit(fastmath=True, cache=True, nogil=True, error_model='numpy')
def _house(face, x, y, z, ix, iz, top, t, k, ground, pal, neon, plan, lit, beat, kick, snare):
    """The colour of a wall or a roof. k: samples per unit out there."""
    who = _h(ix, iz, 2.)
    nb = int(_h(ix, iz, 8.) * 97) % len(neon)
    rel = (y - ground) / max(top - ground, .1)
    base = (.60 + .9 * (1 - rel)) * (1. if face == 1 else .66 if face == 2 else .55)
    R, G, B = pal[0, 0] * base, pal[0, 1] * base, pal[0, 2] * base
    w = .10 * math.exp(-(y - ground) * 3.0)                      # light from the street climbs the walls
    R, G, B = R + pal[3, 0] * w, G + pal[3, 1] * w, B + pal[3, 2] * w
    up = _wave(ix + .5, iz + .5, plan)                           # a house that is jumping has all its lights on
    kick, snare = kick + 1.2 * up, snare + 1.2 * up
    q = (.13 if face == 3 else .07 if face == 1 else .035) * (.35 + rel)   # shells light the roofs, and hardly the streets
    R, G, B = R + lit[0] * q, G + lit[1] * q, B + lit[2] * q
    edge = top - y
    if face < 3:
        along = z if face == 1 else x
        wu, wv = .105 + .05 * who, .125 + .05 * _h(ix, iz, 6.)
        u, v = along / wu, edge / wv
        ju, jv = math.floor(u), math.floor(v)
        fu, fv = u - ju, v - jv
        r = _h(ju + ix * 31, jv + iz * 17, face * 3.)
        on = plan[4] * (.6 + .9 * who) + .5 * up
        fine = _clamp((k * wu - 1.3) / 1.6, 0., 1.)
        inside = 1. if .20 < fu < .84 and .22 < fv < .80 else 0.
        lamp = 1. if r < on else 0.
        r2 = _h(ju * 3 + ix, jv * 5 + iz, 4.)
        q = .55 + .75 * r2
        if r2 > .80:                                             # some rooms have a party
            q *= .35 + 1.7 * (kick if r2 > .90 else snare)
        q = lamp * inside * fine * q + on * .30 * (1 - fine)     # too far away to tell them apart: a calm glow
        if edge > .03:
            m = 2 if r2 * 7 % 1 > .74 else 1
            R, G, B = R + pal[m, 0] * q, G + pal[m, 1] * q, B + pal[m, 2] * q
        if who > .52 and edge < max(.045, 1.3 / k):              # a line of light along the roof
            q = (.65 + .9 * (kick if who > .76 else snare)) * _clamp(1.4 - t * .05, .3, 1.)
            R, G, B = R + neon[nb, 0] * q, G + neon[nb, 1] * q, B + neon[nb, 2] * q
    else:
        a, b = x / A - math.floor(x / A), z / A - math.floor(z / A)
        e = min(min(a, 1 - a), min(b, 1 - b)) * A - IN
        if who > .52 and e < max(.03, 1.1 / k):
            q = .45 + .7 * (kick if who > .76 else snare)
            R, G, B = R + neon[nb, 0] * q, G + neon[nb, 1] * q, B + neon[nb, 2] * q
        q = (a - .5) ** 2 + (b - .5) ** 2
        if FIRST:
            if q < .0022 and top - ground > 1.6 * plan[0]:
                q = 1.4 * (.15 + (math.floor(beat) % 2) * .85)
                R, G = R + q, G + .06 * q
        elif q < .0030 and top - ground > 1.6 * plan[0]:           # where the helicopters land: a red lamp in a ring of light
            if q < .00030:
                q = 1.4 * (.15 + (math.floor(beat) % 2) * .85)
                R, G = R + q, G + .06 * q
            elif q > .0022:
                R, G, B = R + pal[1, 0] * .55, G + pal[1, 1] * .55, B + pal[1, 2] * .55
    return R, G, B


@njit(**JIT_OPTS)
def town(C, cam, pal, neon, spec, plan, lit, below, mist, zb, rgb, mat):
    """Streets and houses down to the horizon, one ray per sample.

    pal rows: walls, warm windows, cold windows, street light, haze. plan: height, clearing, dance, ground level, windows lit, traffic, brightness,
    water in the clearing. below: what hangs over the water, already upside down."""
    S = C[TOWNS]                                             # everything below is measured in houses
    ground, gain = plan[3] / S, plan[6]
    wet = plan[7] > .5
    c, s, cp, sp = cam[0], cam[1], cam[2], cam[3]
    # The camera in the world.
    y0 = (cam[11] + sp * cam[4]) / S
    z1 = cp * cam[4] / S
    ox, oz = -s * z1 + C[TOWNX], c * z1 + C[TOWNZ]
    ceiling = ground + 4.8 * plan[0] * (1 + max(0., plan[2]) + plan[9])
    beat, kick, snare = C[BEAT], C[KICK], C[SNARE]
    f = 1 / cam[5]
    for yy in range(SH):
        for xx in range(SW):
            p, q = xx + .5 - cam[6], cam[7] - yy - .5
            X, Y = (cam[8] * p + cam[9] * q) * f, (-cam[9] * p + cam[8] * q) * f
            dy = cp * Y - sp
            dz = -sp * Y - cp
            dx = c * X - s * dz
            dz = s * X + c * dz
            if dy > -1e-4 and y0 > ceiling:
                continue
            t0 = (ceiling - y0) / dy if y0 > ceiling else 0.
            far = 34.
            if dy < -1e-5:
                far = min(far, (ground - y0) / dy)
            if t0 > far:
                continue
            face, t, ix, iz, top = _trace(ox, y0, oz, dx, dy, dz, t0, far, ceiling, ground, spec, plan)
            if face == 0:
                if far >= 34.:
                    continue
                t = far
            if t * S >= zb[yy, xx]:
                continue
            x, y, z = ox + dx * t, y0 + dy * t, oz + dz * t
            k = cam[5] / t
            haze = 1 - math.exp(-.055 * t)
            R = G = B = 0.
            m = CITY
            r = math.sqrt(x * x + z * z) if wet else 1e9
            shore = plan[1] - .35
            if face == 0 and r < shore:                      # black water, and in it everything there is, broken by the ripples
                w = beat * .34
                a = .030 * math.sin(x * 9.1 + w * 5) + .024 * math.sin(z * 14.3 - w * 7 + x * 3) + .018 * math.sin((x + z) * 23. + w * 9)
                b = .034 * math.sin(z * 8.3 - w * 4) + .026 * math.sin(x * 15.7 + w * 6 - z * 4)
                q = 2 * (dx * a + dy + dz * b)
                ex, ey, ez = dx - q * a, dy - q, dz - q * b
                ey = max(ey, .012)
                h, u, jx, jz, top = _trace(x, ground + .001, z, ex, ey, ez, 0., 30., ceiling, ground, spec, plan)
                if h > 0:
                    R, G, B = _house(h, x + ex * u, ground + ey * u, z + ez * u, jx, jz, top, u, cam[5] / (t + u), ground, pal, neon, plan, lit, beat, kick, snare)
                    q = math.exp(-.055 * u)
                    R, G, B = R * q + pal[4, 0] * (1 - q), G * q + pal[4, 1] * (1 - q), B * q + pal[4, 2] * (1 - q)
                else:
                    q = math.exp(-3. * ey) * 1.1
                    R, G, B = pal[4, 0] * q, pal[4, 1] * q, pal[4, 2] * q
                q = .62 * (.55 + .45 * _ss(0., .5, 1 - abs(dy)))
                R, G, B = R * q + lit[0] * .05, G * q + lit[1] * .05, B * q + lit[2] * .05
                if C[HAZE] > .001:                          # the smoke up there, too
                    q = C[HAZE] * (.80 + .25 * kick + .20 * snare)
                    a, b, h = _haze(math.atan2(ex, -ez), math.asin(_clamp(ey, 0., 1.)), beat * .07, _ss(.30, .92, abs(2 * (yy + .5) / SH - 1)), mist)
                    R, G, B = R + a * q, G + b * q, B + h * q
                # What hangs over it comes back in slices that slide to and fro, level with the horizon however the camera leans.
                a = (.036 * math.sin(z * 13. - w * 7 + x * .8) + .020 * math.sin(z * 29. + w * 11)) * k * 1.15
                b = .020 * math.sin(z * 8.3 - w * 4 + x * 2) * k * .8
                u = max(0, min(SW - 1, xx + int(cam[8] * a - cam[9] * b)))
                v = max(0, min(SH - 1, yy - int(cam[9] * a + cam[8] * b)))
                R, G, B = R + below[v, u, 0] * .70, G + below[v, u, 1] * .70, B + below[v, u, 2] * .70
                m = FLOOR
            elif face == 0:                                  # the street
                a, b = x / A - math.floor(x / A), z / A - math.floor(z / A)
                ax, bz = min(a, 1 - a) * A, min(b, 1 - b) * A
                w = .055 + .05 * _h(math.floor(x * 9), math.floor(z * 9), 1.)
                R, G, B = pal[3, 0] * w, pal[3, 1] * w, pal[3, 2] * w
                if r < shore + .16:                          # lamps along the quay
                    a = math.atan2(z, x) * shore / .30
                    q = 1.6 if abs(a - math.floor(a) - .5) < .16 else .28
                    R, G, B = pal[1, 0] * q, pal[1, 1] * q, pal[1, 2] * q
                elif not wet or r > plan[1] + .2:
                    for way in range(2):
                        side, along, line = (ax, z, math.floor(x / A + .5)) if way == 0 else (bz, x, math.floor(z / A + .5))
                        if side < IN * .9:
                            lane = 1. if ((x / A + .5) % 1. if way == 0 else (z / A + .5) % 1.) > .5 else -1.
                            v = along * 1.9 - lane * beat * plan[5] * (.8 + .5 * _h(line, way, 3.)) + line * 3.7
                            j = math.floor(v)
                            v -= j
                            if _h(j, line, way + 2.) > .35:
                                w = math.exp(-((v - .5) / .16) ** 2) * math.exp(-((side - IN * .45) / .035) ** 2) * 1.9
                                if lane > 0:
                                    R, G, B = R + w, G + .13 * w, B + .06 * w
                                else:
                                    R, G, B = R + w, G + .90 * w, B + .62 * w
            else:
                R, G, B = _house(face, x, y, z, ix, iz, top, t, k, ground, pal, neon, plan, lit, beat, kick, snare)
            R, G, B = R * gain, G * gain, B * gain
            q = haze * gain
            R, G, B = R * (1 - haze) + pal[4, 0] * q, G * (1 - haze) + pal[4, 1] * q, B * (1 - haze) + pal[4, 2] * q
            zb[yy, xx] = min(t * S, 800.)
            rgb[yy, xx, 0], rgb[yy, xx, 1], rgb[yy, xx, 2] = R, G, B
            mat[yy, xx] = m


# ---------------------------------------------------------------- paper in the air

@njit(inline="always", fastmath=True)
def _paper(sx, sy, d, k, size, a, tint, w, cols, zb, rgb, mat):
    """One scrap of foil, tumbling: broad when it faces us, a line when it does not, a glint now and then."""
    f = math.cos(a)
    q0, q1 = size * k, max(.6, size * k * 1.35 * abs(f))
    c = int(tint * 97) % len(cols)
    e = w * (.35 + .75 * abs(f))
    glint = max(0., math.cos(a * 1.0 + 1.1)) ** 24 * 1.3 * w
    r, g, b = cols[c, 0] * e + glint, cols[c, 1] * e + glint, cols[c, 2] * e + glint
    ca, sa = math.cos(tint * 40 + a * .13), math.sin(tint * 40 + a * .13)
    h = int(max(q0, q1) * .75) + 1
    h = min(h, 24)
    for yy in range(int(sy) - h, int(sy) + h + 1):
        for xx in range(int(sx) - h, int(sx) + h + 1):
            if not (0 <= xx < SW and 0 <= yy < SH) or d >= zb[yy, xx]:
                continue
            x, y = xx + .5 - sx, yy + .5 - sy
            u, v = ca * x + sa * y, -sa * x + ca * y
            if abs(u) <= max(.5, q0 * .5) and abs(v) <= max(.5, q1 * .5):
                rgb[yy, xx, 0], rgb[yy, xx, 1], rgb[yy, xx, 2] = r, g, b
                if q0 > 1.2:
                    zb[yy, xx] = d
                mat[yy, xx] = LEDM


@njit(**JIT_OPTS)
def confetti(sn, sr, cols, guns, C, cam, zb, rgb, mat):
    """Foil drifting down through the whole room, and what the cannons throw. guns: x, y, z, dx, dy, dz, age, seed, count, power."""
    amount, ph, wx = C[SNOW], C[SNOWPH], C[SNOWX]
    m = int(len(sn) * min(1., amount))
    for i in range(m):
        r0, r1 = sr[i, 0], sr[i, 1]
        y = sn[i, 1] - ph * (.55 + .7 * r0)
        y = y - 5.2 * math.floor(y / 5.2) - .8
        x = sn[i, 0] + wx * (.6 + .8 * r1) + .16 * math.sin(ph * 2.6 + r1 * 40)
        x = x + 4 - 8 * math.floor((x + 4) / 8) - 4
        z = sn[i, 2] + .10 * math.sin(ph * 2.1 + r0 * 30)
        a, b, d = _view(x, y, z, cam)
        if d < .45:
            continue
        sx, sy, k = _screen(a, b, d, cam)
        if sx < -8 or sy < -8 or sx >= SW + 8 or sy >= SH + 8:
            continue
        _paper(sx, sy, d, k, .030 + .022 * r0, ph * (5 + 7 * r1) + r0 * 60, r1, _clamp(2.4 / d, .25, 1.05), cols, zb, rgb, mat)
    for j in range(len(guns)):
        t, seed = guns[j, 6], guns[j, 7]
        if t < 0 or t > 5.5:
            continue
        for i in range(int(guns[j, 8])):
            h0, h1, h2, h3 = _h(i, seed, 1.), _h(i, seed, 2.), _h(i, seed, 3.), _h(i, seed, 4.)
            v = guns[j, 9] * (.45 + .85 * h0)
            e = (1 - math.exp(-2.6 * t)) / 2.6 * v
            q = t - (1 - math.exp(-2.6 * t)) / 2.6
            x = guns[j, 0] + (guns[j, 3] + (h1 - .5) * .75) * e + .12 * math.sin(t * 3 + h3 * 9)
            y = guns[j, 1] + (guns[j, 4] + (h2 - .5) * .55) * e - (.45 + .45 * h3) * q
            z = guns[j, 2] + (guns[j, 5] + (h3 - .5) * .85) * e
            a, b, d = _view(x, y, z, cam)
            if d < .4:
                continue
            sx, sy, k = _screen(a, b, d, cam)
            if sx < -8 or sy < -8 or sx >= SW + 8 or sy >= SH + 8:
                continue
            _paper(sx, sy, d, k, .030 + .026 * h2, t * (7 + 9 * h1) + h0 * 60, h3, _clamp(2.4 / d, .25, 1.05) * min(1., (5.5 - t)), cols, zb, rgb, mat)


# ---------------------------------------------------------------- champagne

@njit(**JIT_OPTS)
def spray(S, cols, heat, hues, flip, C, cam, zb, rgb, mat):
    """Foam out of a bottle. rows: x, y, z, dx, dy, dz, seconds since the cork, power, seed, drops, how long it lasts, spread (below 0: fire, not foam;
    10 more than it is: a mortar, whose stars leave it white-hot; 20 and up: a mortar of the first colour, and so on)."""
    own = cam.copy()
    own[13] = own[14] = own[15] = own[16] = 0.              # the bottle leans, falling drops do not
    own[17] = 1.
    for j in range(len(S)):
        T, power, seed, n, last, wide = S[j, 6], S[j, 7], S[j, 8], int(S[j, 9]), S[j, 10], S[j, 11]
        if T < 0:
            continue
        ax, ay, az = S[j, 3], S[j, 4], S[j, 5]
        fire = wide < 0
        hot = wide > 9
        hue = int(wide / 10) - 2 if hot else -1
        wide = abs(wide) - 10. * int(abs(wide) / 10)
        for i in range(n):
            h0, h1, h2, h3 = _h(i, seed, 1.), _h(i, seed, 2.), _h(i, seed, 3.), _h(i, seed, 4.)
            life = .55 + .75 * h3
            born = h0 * life + math.floor((T - h0 * life) / life) * life      # every drop comes out again and again
            t = T - born
            if born < 0 or born > last or t < 0:
                continue
            gush = power * (.55 + .45 * math.exp(-born * 1.4)) * (.74 + .26 * math.sin(born * 27.)) * (1 - .55 * _ss(last * .5, last, born))
            v = gush * (.55 + .60 * h1)
            a, r = h2 * 6.28318, wide * math.sqrt(h1) * (.35 + t * 1.1)
            e = (1 - math.exp(-1.1 * t)) / 1.1 * v
            x = S[j, 0] + ax * e + math.cos(a) * r * e * .5
            y = S[j, 1] + ay * e + math.sin(a) * r * e * .20 - (0. if fire else 1.9) * t * t
            z = S[j, 2] + az * e + math.sin(a) * r * e * .5
            if flip > -90:                                   # the water shows it again
                if y < flip:
                    continue
                y = 2 * flip - y
            p, q, d = _view(x, y, z, own)
            if d < .25:
                continue
            sx, sy, k = _screen(p, q, d, own)
            if sx < -4 or sy < -4 or sx >= SW + 4 or sy >= SH + 4:
                continue
            o = int((.030 + .030 * h3) * k * (1 - .5 * t / life) + .7)
            o = 1 if o < 1 else 7 if o > 7 else o
            w = (1 - t / life) * (.30 + 1.25 * h1 * h1 + .25 * h3) * _clamp(2.6 / d, .3, 1.)
            gold = .25 + .75 * h2
            r_ = cols[0, 0] * gold + cols[1, 0] * (1 - gold)
            g_ = cols[0, 1] * gold + cols[1, 1] * (1 - gold)
            b_ = cols[0, 2] * gold + cols[1, 2] * (1 - gold)
            if fire:
                r_, g_, b_ = _fire(_clamp(1.15 - 1.25 * t / life - .25 * h2, .12, 1.), heat)
            elif hot:
                q = math.exp(-t * 5.)
                if hue >= 0:
                    q *= .6
                    r_, g_, b_ = hues[hue, 0] * 1.15, hues[hue, 1] * 1.15, hues[hue, 2] * 1.15
                r_, g_, b_ = r_ + (heat[2, 0] - r_) * q, g_ + (heat[2, 1] - g_) * q, b_ + (heat[2, 2] - b_) * q
                w = (.55 + 1.9 * q) * (1 - (t / life) ** 2) * (.35 + .9 * h1) * (.45 + .9 * _h(i, math.floor(T * 22), seed)) * _clamp(5. / d, .5, 1.2)
                o = min(o + (h3 > .6), 4)
            if flip > -90:
                _wet(int(sx), int(sy), r_, g_, b_, w * .8, 2.2 * math.sin(sy * .55 + C[BEAT] * 3), rgb, mat)
                continue
            for yy in range(int(sy) - o // 2, int(sy) - o // 2 + o):
                for xx in range(int(sx) - o // 2, int(sx) - o // 2 + o):
                    if 0 <= xx < SW and 0 <= yy < SH and d < zb[yy, xx] + .05:
                        u = min(1., .55 + w * .5)
                        rgb[yy, xx, 0] = rgb[yy, xx, 0] * (1 - u) + r_ * w * 1.35
                        rgb[yy, xx, 1] = rgb[yy, xx, 1] * (1 - u) + g_ * w * 1.35
                        rgb[yy, xx, 2] = rgb[yy, xx, 2] * (1 - u) + b_ * w * 1.35
                        if mat[yy, xx] != CROWDM:
                            mat[yy, xx] = BULB if w > .7 else SPARKM


@njit(inline="always", fastmath=True)
def _bubble(sx, sy, R, d, e, lo, hi, zb, rgb, mat):
    """One bubble: a bright rim, a window of light at the top, and one can see through the middle."""
    if sx < -R or sy < -R or sx > SW + R or sy > SH + R:
        return
    if R < 1.3:
        xx, yy = int(sx), int(sy)
        if 0 <= xx < SW and 0 <= yy < SH and d < zb[yy, xx]:
            for c in range(3):
                rgb[yy, xx, c] += hi[c] * e * .75 * R
        return
    for yy in range(max(0, int(sy - R)), min(SH, int(sy + R) + 2)):
        for xx in range(max(0, int(sx - R)), min(SW, int(sx + R) + 2)):
            nx, ny = (xx + .5 - sx) / R, (yy + .5 - sy) / R
            q = nx * nx + ny * ny
            if q > 1 or d > zb[yy, xx]:
                continue
            rim = q * q * q
            g = 1.7 * math.exp(-((nx + .36) ** 2 + (ny + .40) ** 2) * 14) + .50 * math.exp(-((nx - .34) ** 2 + (ny - .46) ** 2) * 8)
            a = .22 + .70 * rim
            for c in range(3):
                rgb[yy, xx, c] = rgb[yy, xx, c] * (1 - a) + (lo[c] * (.05 + .95 * rim) + hi[c] * (g + .55 * rim * rim)) * e
            if rim > .30 or g > .45:
                mat[yy, xx] = GIFT


@njit(**JIT_OPTS)
def fizz(Q, cols, C, cam, zb, rgb, mat):
    """In the glass: gold everywhere, light from above, and bubbles. Q: how far they have risen, how many (0 to 1), how high the surface is, seed, light."""
    rise, amount, top, seed, power = Q[0], Q[1], Q[2], Q[3], Q[4]
    own = cam.copy()
    own[13] = own[14] = own[15] = own[16] = 0.
    own[17] = 1.
    lo, hi = cols[0], cols[1]
    f, cp, sp = own[5], own[2], own[3]
    eye = own[11] + sp * own[4]                              # how high the lens is
    for yy in range(SH):
        v = (yy + .5) / SH
        for xx in range(SW):
            u = (xx + .5) / SW
            dx, dy = xx + .5 - own[6], own[7] - yy - .5
            X, Y = (own[8] * dx + own[9] * dy) / f, (own[8] * dy - own[9] * dx) / f
            d = zb[yy, xx]
            slope = cp * Y - sp
            up = _clamp(.5 + .75 * slope, 0., 1.)            # looking up is brighter
            w = math.sin(u * 7 + 1.7 * math.sin(v * 5 + rise * .9) + rise * .6) + math.sin(v * 9 - rise * 1.4 + 1.3 * math.sin(u * 6 - rise * .5))
            shaft = max(0., math.sin((u - .5) * 13 * (1.3 - .5 * v) + v * 3 + .6 * math.sin(rise * .31))) ** 5
            wine = (.085 + .36 * up * up + .035 * w * w * (.4 + up) + .34 * shaft * up * up) * power
            m = _clamp(1.25 * up + .5 * shaft * up - .10, 0., 1.)          # amber at the bottom, gold at the top
            r, g, b = lo[0] * wine * (.96 + .04 * m), lo[1] * wine * (.58 + .34 * m), lo[2] * wine * (.28 + .52 * m)
            if slope > .02 and top > eye:                    # the surface, from below
                D = (top - eye) / slope
                if D < d and D < 40:
                    x1, y2, z2 = X * D, Y * D, own[4] - D
                    z1 = cp * z2 - sp * y2
                    x, z = own[0] * x1 - own[1] * z1, own[1] * x1 + own[0] * z1
                    q = math.sin(x * 2.3 + 1.6 * math.sin(z * 1.9 + rise * 1.7) + rise) + math.sin(z * 2.7 - rise * 1.3 + 1.5 * math.sin(x * 2.1 - rise * .8))
                    q = max(0., 1 - abs(q) * 1.15)
                    near = math.exp(-.16 * D)
                    e = (.16 + 1.5 * q * q) * near * power
                    r, g, b, d = r + hi[0] * e, g + hi[1] * e, b + hi[2] * e, D
            if zb[yy, xx] < 500 and d >= zb[yy, xx]:         # what floats in it takes on its colour
                k = math.exp(-.085 * d)
                rgb[yy, xx, 0] = rgb[yy, xx, 0] * k * 1.02 + r * (1 - k)
                rgb[yy, xx, 1] = rgb[yy, xx, 1] * k * .90 + g * (1 - k)
                rgb[yy, xx, 2] = rgb[yy, xx, 2] * k * .66 + b * (1 - k)
            else:
                rgb[yy, xx, 0], rgb[yy, xx, 1], rgb[yy, xx, 2] = r, g, b
    span = 6.6
    for i in range(int(640 * amount)):                       # loose ones, the large ones faster than the small ones
        h0, h1, h2, h3 = _h(i, seed, 1.), _h(i, seed, 2.), _h(i, seed, 3.), _h(i, seed, 4.)
        R = .014 + .070 * h0 * h0 * h0
        if i % 19 == 0:
            R = .080 + .13 * h1 * h1
        y = h2 * span + rise * (.55 + 2.4 * math.sqrt(R))
        y = y - span * math.floor(y / span) - 2.6
        if y + R > top:
            continue
        x, z = -2.9 + 5.8 * h3 + (.05 + R * .8) * math.sin(y * 4.2 + h1 * 40), -3.4 + 7.4 * h1
        p, q, d = _view(x, y, z, own)
        if d < .55:
            continue
        sx, sy, k = _screen(p, q, d, own)
        _bubble(sx, sy, R * k, d, _clamp(3.4 / d, .35, 1.15) * power, lo, hi, zb, rgb, mat)
    for j in range(int(30 * amount)):                        # and strings of pearls
        h0, h1, h2 = _h(j, seed, 6.), _h(j, seed, 7.), _h(j, seed, 8.)
        X, Z = -2.4 + 4.8 * h0, -2.8 + 5.2 * h1
        for m in range(34):
            y = (m + h2) / 34 * span + rise * 1.35
            y = y - span * math.floor(y / span) - 2.6
            R = .012 + .034 * (y + 2.6) / span
            if y + R > top:
                continue
            p, q, d = _view(X + .045 * math.sin(y * 5 + j), y, Z + .045 * math.cos(y * 4.3 + j), own)
            if d < .55:
                continue
            sx, sy, k = _screen(p, q, d, own)
            _bubble(sx, sy, R * k, d, _clamp(3. / d, .30, 1.1) * power, lo, hi, zb, rgb, mat)


@njit(**JIT_OPTS)
def stoppers(Q, C, cam, zb, rgb, mat):
    """Corks in flight. rows: x, y, z, how far they have tumbled, size."""
    own = cam.copy()
    own[13] = own[14] = own[15] = own[16] = 0.
    own[17] = 1.
    for j in range(len(Q)):
        x, y, d = _view(Q[j, 0], Q[j, 1], Q[j, 2], own)
        if d < .22:
            continue
        sx, sy, k = _screen(x, y, d, own)
        k *= Q[j, 4]
        c, s = math.cos(Q[j, 3]), math.sin(Q[j, 3])
        R = k * .75
        for yy in range(max(0, int(sy - R)), min(SH, int(sy + R) + 2)):
            for xx in range(max(0, int(sx - R)), min(SW, int(sx + R) + 2)):
                X, Y = (xx + .5 - sx) / k, (sy - yy - .5) / k
                u, v = c * X + s * Y, -s * X + c * Y
                w = .27 + .05 * max(0., -v) if v < .12 else .37 * math.sqrt(max(0., 1 - ((v - .17) / .27) ** 2)) if v > .17 else .37
                if v < -.52 or v > .44 or abs(u) > w or d >= zb[yy, xx]:
                    continue
                q = u / max(w, .01)
                f = .30 + .85 * math.sqrt(max(0., 1 - q * q)) * (1 - .35 * q)
                r, g, b = .95 * f, .66 * f, .36 * f
                if _h(math.floor(u * 11), math.floor(v * 11), j + 2.) > .80:
                    r, g, b = r * .5, g * .45, b * .4
                if .11 < v < .17:
                    r, g, b = 1.1 * f, .85 * f, .35 * f
                zb[yy, xx] = d
                rgb[yy, xx, 0], rgb[yy, xx, 1], rgb[yy, xx, 2] = r, g, b
                mat[yy, xx] = GIFT


# ---------------------------------------------------------------- mirrors, hands, tubes, people

@njit(**JIT_OPTS)
def hang(skyc, veil, zb, rgb, mat):
    """The sky behind whatever has been drawn. veil below 1: what stands there is only a shadow, and the shadow is fading."""
    for gy in range(GY):
        for gx in range(GX):
            r, g, b = skyc[gy, gx, 0], skyc[gy, gx, 1], skyc[gy, gx, 2]
            for yy in range(gy * SY, gy * SY + SY):
                for xx in range(gx * SX, gx * SX + SX):
                    if zb[yy, xx] >= 999:
                        rgb[yy, xx, 0] += r
                        rgb[yy, xx, 1] += g
                        rgb[yy, xx, 2] += b
                    elif veil < 1 and zb[yy, xx] < 850:
                        f = 1 - veil
                        rgb[yy, xx, 0], rgb[yy, xx, 1], rgb[yy, xx, 2] = r * f, g * f, b * f
                        zb[yy, xx] = 1000.
                        mat[yy, xx] = BG


@njit(**JIT_OPTS)
def discos(P, R, vis, C, cam, ox, oz, tint, lamps, cols, glow, heat, zb, rgb, mat):
    """Small mirror balls, true spheres, each turning on its own."""
    ht = C[HEAT]
    for j in range(len(P)):
        if vis[j] == 0:
            continue
        x, y, d = _view(P[j, 0] + ox, P[j, 1], P[j, 2] + oz, cam)
        rr = R[j] * C[OSC] * cam[17]
        if d - rr < .22:
            continue
        sx, sy, k = _screen(x, y, d, cam)
        q = rr * k
        if q < .6 or sx < -q or sy < -q or sx > SW + q or sy > SH + q:
            continue
        rows = 5. if q < 9 else 7. if q < 20 else 11. if q < 60 else 15.
        spin = C[BEAT] * .35 * (1 if j % 2 else -1) + j
        fog = 1 / (1 + C[FOG] * max(0., d - 3.2) ** 2)
        iq = 1 / q
        for yy in range(max(0, int(sy - q)), min(SH - 1, int(sy + q) + 1) + 1):
            v = -(yy + .5 - sy) * iq
            for xx in range(max(0, int(sx - q)), min(SW - 1, int(sx + q) + 1) + 1):
                u = (xx + .5 - sx) * iq
                e = u * u + v * v
                if e > 1:
                    continue
                w = math.sqrt(1 - e)
                z = d - w * rr
                if z >= zb[yy, xx]:
                    continue
                th = math.acos(_clamp(v, -1., 1.)) / math.pi * rows
                a = math.floor(th)
                mid = (a + .5) / rows * math.pi
                n = max(4., math.floor(2 * rows * math.sin(mid) + .5))
                f = (math.atan2(u, w) + spin) / 6.28318 * n + .5 * (a % 2)
                b = math.floor(f)
                g = (b + .5 - .5 * (a % 2)) / n * 6.28318 - spin
                t1, t2 = _h(a, b % n, j + 1.) - .5, _h(a, b % n, j + 5.) - .5
                nx, ny, nz = math.sin(mid) * math.sin(g) + t1 * .14, math.cos(mid) + t2 * .14, math.sin(mid) * math.cos(g)
                q2 = 2 * nz
                r1, g1, b1 = _room(q2 * nx, q2 * ny, q2 * nz - 1, lamps, cols, glow, C[KICK], C[SNARE], C[HAT])
                m = 1.
                if q > 12 and min(min(th - a, a + 1 - th) * math.pi / rows, min(f - b, b + 1 - f) * 6.28318 / n * math.sin(mid)) < .035:
                    m = .15
                m *= fog * (.75 + .45 * w)
                r1, g1, b1 = r1 * tint[0] * m, g1 * tint[1] * m, b1 * tint[2] * m
                if ht > 0:
                    r1, g1, b1 = r1 + heat[1, 0] * ht * .5, g1 + heat[1, 1] * ht * .5, b1 + heat[1, 2] * ht * .5
                zb[yy, xx] = z
                rgb[yy, xx, 0], rgb[yy, xx, 1], rgb[yy, xx, 2] = r1, g1, b1
                mat[yy, xx] = GIFT if q > 5 else BALL


# hands of the clock: length, tail, half width, where it is widest
POINTERS = np.array([(.56, .13, .050, .62), (.80, .17, .036, .66), (.86, .24, .011, .9)], np.float32)


@njit(**JIT_OPTS)
def hands(turns, cols, mid, C, cam, zb, rgb, mat):
    """Three hands on both sides of the dial. turns: how far each has gone round, clockwise from the top."""
    csp, ssp = math.cos(C[SPIN]), math.sin(C[SPIN])
    grow = 1 + C[BREATH]
    for side in (1., -1.):
        for j in range(3):
            L, T, W, wide = POINTERS[j, 0] * grow, POINTERS[j, 1] * grow, POINTERS[j, 2] * grow, POINTERS[j, 3]
            z = side * (.075 + .022 * j)
            a = turns[j] * 6.2831853
            # along the hand and across it, on the dial, then in the room
            ax, ay = math.sin(a) * side, math.cos(a)
            bx, by = math.cos(a) * side, -math.sin(a)
            cx, cz = ssp * z, csp * z
            x0, y0, d0 = _view(cx, mid, cz, cam)
            x1, y1, d1 = _view(cx + csp * ax, mid + ay, cz - ssp * ax, cam)
            x2, y2, d2 = _view(cx + csp * bx, mid + by, cz - ssp * bx, cam)
            if d0 < .3:
                continue
            ux, uy, uz = x1 - x0, y1 - y0, -(d1 - d0)
            vx, vy, vz = x2 - x0, y2 - y0, -(d2 - d0)
            nx, ny, nz = uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx
            lu, lv = ux * ux + uy * uy + uz * uz, vx * vx + vy * vy + vz * vz
            lo_x = lo_y = 1e9
            hi_x = hi_y = -1e9
            for p in (-T, L):
                for q in (-W * 1.5, W * 1.5):
                    d = d0 - (uz * p + vz * q)
                    sx, sy, _ = _screen(x0 + ux * p + vx * q, y0 + uy * p + vy * q, max(d, .3), cam)
                    lo_x, hi_x, lo_y, hi_y = min(lo_x, sx), max(hi_x, sx), min(lo_y, sy), max(hi_y, sy)
            pn = x0 * nx + y0 * ny - d0 * nz
            for yy in range(max(0, int(lo_y) - 1), min(SH, int(hi_y) + 2)):
                for xx in range(max(0, int(lo_x) - 1), min(SW, int(hi_x) + 2)):
                    p, q = xx + .5 - cam[6], cam[7] - yy - .5
                    X, Y = (cam[8] * p + cam[9] * q) / cam[5], (-cam[9] * p + cam[8] * q) / cam[5]
                    den = X * nx + Y * ny - nz
                    if abs(den) < 1e-5:
                        continue
                    d = pn / den
                    if d < .3 or d >= zb[yy, xx] + .02:
                        continue
                    ex, ey, ez = X * d - x0, Y * d - y0, d0 - d
                    p, q = (ex * ux + ey * uy + ez * uz) / lu, (ex * vx + ey * vy + ez * vz) / lv
                    if p < -T or p > L:
                        continue
                    w = W * (.42 + .58 * p / (wide * L)) if 0 <= p < wide * L else W * (L - p) / ((1 - wide) * L) if p >= 0 else W * .55
                    w = max(w, .7 / max(cam[5] / d, 1.))
                    boss = p * p + q * q < (.075 - .015 * j) ** 2
                    if abs(q) > w and not boss:
                        continue
                    f = 1.05 if q > 0 else .72
                    if boss:
                        f = .9
                    zb[yy, xx] = d
                    rgb[yy, xx, 0], rgb[yy, xx, 1], rgb[yy, xx, 2] = cols[j, 0] * f, cols[j, 1] * f, cols[j, 2] * f
                    mat[yy, xx] = LEDM


@njit(**JIT_OPTS)
def vault(style, C, cam, metal, band, lights, flare, heat, lamps, glow, bend, zb, rgb, mat):
    """Endless tubes to fly through. 0: lined with mirrors; 1: the works of a clock, dial after wheel; 2: rings of light."""
    F, trav, amp, R = cam[5], C[TUNPH], C[TUNB], C[TUNR]
    sp, rot, beat = C[TUNW], C[TUNSP], C[BEAT]
    sn, kk, ht = C[SNARE], C[KICK], C[HEAT]
    nl = len(lights)
    for yy in range(SH):
        for xx in range(SW):
            p, q = xx + .5 - cam[6], cam[7] - yy - .5
            X, Y = cam[8] * p + cam[9] * q, -cam[9] * p + cam[8] * q
            d = F * R / (math.sqrt(X * X + Y * Y) + 1.)
            x, y = X, Y
            for _ in range(3 if amp > .01 else 1):
                d = min(d, 26.)
                i = int(d * 25)
                x, y = X - F * bend[i, 0] / d, Y - F * bend[i, 1] / d
                d = .4 * d + .6 * F * R / (math.sqrt(x * x + y * y) + 1.)
            d = min(d, 40.)
            fog = math.exp(-.15 * d)
            a = math.atan2(y, x)
            r = g = b = 0.
            m = GIFT
            if style == 0:
                T = .30
                v = (d + trav) / T
                j = math.floor(v)
                n = 26.
                w = (a + rot * .35) / 6.28318 * n + .5 * (j % 2)
                k = math.floor(w)
                e = min(min(v - j, j + 1 - v), min(w - k, k + 1 - w))
                h1, h2, h3 = _h(j, k % n, 1.), _h(j, k % n, 2.), _h(j, k % n, 3.)
                q = (k + .5 - .5 * (j % 2)) / n * 6.28318 - rot * .35
                nx, ny, nz = -math.cos(q) + (h1 - .5) * .30, -math.sin(q) + (h2 - .5) * .30, (h3 - .5) * .45
                L = 1 / math.sqrt(X * X + Y * Y + F * F)
                dx, dy, dz = X * L, Y * L, -F * L
                q = 2 * (dx * nx + dy * ny + dz * nz)
                rx, ry, rz = dx - q * nx, dy - q * ny, dz - q * nz
                q = j * .21 + beat * .25                       # the lamps wind down the tube
                c, s = math.cos(q), math.sin(q)
                r, g, b = _room(c * rx - s * ry, s * rx + c * ry, -rz * .9, lamps, lights, glow, kk, sn, C[HAT])
                q = _h(j, k % n, 9. + math.floor(beat * 2))
                if q > .955:
                    q = (.6 + 1.3 * max(kk, sn))
                    i = int(h1 * 97) % nl
                    r, g, b = r + lights[i, 0] * q + .2 * q, g + lights[i, 1] * q + .2 * q, b + lights[i, 2] * q + .2 * q
                f = (.14 if e < .055 else 1.) * fog * 1.55
                r, g, b = r * f, g * f, b * f
            else:
                v = (d + trav) / sp
                n = math.floor(v)
                f = (v - n - .5) * 2
                sgn = 1. if int(n) % 2 == 0 else -1.
                tick = rot + .12 * math.floor(beat * 2 + n * .5)      # everything moves in steps
                u = (a + sgn * tick) / 6.28318 + n * .137
                u -= math.floor(u)
                c = int(n * 3) % nl
                c = c + nl if c < 0 else c
                if style == 1 and int(n) % 2 == 0:             # a wheel with teeth
                    t = u * 22
                    t -= math.floor(t)
                    lump = .66 if t < .52 else .36
                    e = abs(f) / lump
                    if e < 1:
                        q = math.sqrt(1 - e * e)
                        k = (.14 + .95 * q) * (.70 + .45 * math.sin(a * 2 + n)) * (1.15 if e < .35 else .8)
                        r, g, b = metal[0] * k, metal[1] * k, metal[2] * k
                        if abs(e - .55) < .06:
                            r, g, b = r * .25, g * .25, b * .25
                        t = u * 11
                        t = abs(t - math.floor(t) - .5)
                        if e < .22 and t < .10:                 # jewels
                            q = 1.1 + .9 * kk
                            r, g, b = lights[c, 0] * q, lights[c, 1] * q, lights[c, 2] * q
                            m = BULB
                elif style == 1:                              # a dial: hours, minutes
                    if abs(f) < .72:
                        k = .05 + .05 * (1 - abs(f))
                        r, g, b = band[0] * k * .3, band[1] * k * .3, band[2] * k * .6
                        if abs(abs(f) - .66) < .06:
                            r, g, b = metal[0] * .8, metal[1] * .8, metal[2] * .8
                        t = u * 12
                        t = abs(t - math.floor(t) - .5)
                        w = u * 60
                        w = abs(w - math.floor(w) - .5)
                        if t < .055 and abs(f) < .48:
                            q = .95 + .8 * sn
                            r, g, b = band[0] * q, band[1] * q, band[2] * q
                            m = LEDM
                        elif w < .10 and .18 < f < .48:
                            r, g, b = band[0] * .5, band[1] * .5, band[2] * .5
                else:                                         # a ring of light
                    q = math.exp(-(f / .30) ** 2)
                    t = u * 24 + beat
                    on = .30 + 1.5 * math.exp(-2.6 * ((n * .25 + beat * .5) % 1.)) + .7 * sn
                    k = q * on * (1. if t - math.floor(t) < .7 else .35)
                    r, g, b = lights[c, 0] * k, lights[c, 1] * k, lights[c, 2] * k
                    m = BULB
                r, g, b = r * 1.7 * fog, g * 1.7 * fog, b * 1.7 * fog
            t = _ss(10., 30., d) * (.35 + .8 * kk + .5 * sn)
            r, g, b = r + flare[0] * t, g + flare[1] * t, b + flare[2] * t
            if ht > 0:
                t = ht * fog
                r, g, b = r + heat[1, 0] * t, g + heat[1, 1] * t, b + heat[1, 2] * t
            rgb[yy, xx, 0], rgb[yy, xx, 1], rgb[yy, xx, 2] = r, g, b
            mat[yy, xx] = m
            zb[yy, xx] = d


@njit(**JIT_OPTS)
def revellers(people, C, haze, stick, snap, comp, omat):
    """New Year's Eve along the bottom of the frame: party hats, sparklers, hands in the air, black against lit haze.

    people rows: x, head radius, seed, seed2, row. snap rows: how brightly their camera is flashing (-1: no camera);
    filled in: where the flash is."""
    up = C[CROWD]
    if up <= .01:
        return
    beat, arms, jump = C[BEAT], C[ARMS], C[JUMP]
    lit = (.16 + .75 * C[SNARE] + .22 * C[KICK]) * up
    top = SH - 200. * UNIT
    for yy in range(int(top), SH):
        v = (yy + .5 - top) / (200. * UNIT)
        w = _ss(0., .55, v) * (1 - .55 * _ss(.55, 1., v)) * lit
        for xx in range(SW):
            q = w * (.72 + .28 * math.sin(xx * .021 + beat * .8) * math.sin(xx * .047 - beat * .5 + v * 2))
            if omat[yy, xx] >= SNOWM or q > .5:
                comp[yy, xx, 0] = max(comp[yy, xx, 0] * .6, haze[0] * q)
                comp[yy, xx, 1] = max(comp[yy, xx, 1] * .6, haze[1] * q)
                comp[yy, xx, 2] = max(comp[yy, xx, 2] * .6, haze[2] * q)
                if q > .03:
                    omat[yy, xx] = TRAIL
    for i in range(len(people)):
        x, r, s0, s1, row = people[i, 0], people[i, 1], people[i, 2], people[i, 3], people[i, 4]
        hop = abs(math.sin(math.pi * (beat + (s0 - .5) * .22))) ** .8 * jump
        x = x + .30 * r * math.sin(math.pi * .5 * beat + s1 * 6.28)
        if BIG:                                                     # right down to the edge
            hy = SH - ((58 if row == 0 else 21) + (1 - s0) * 11 - (1 - up) * 175) * SW / 270. - hop * r * .75
        else:
            hy = SH - (92 if row == 0 else 48) - (1 - s0) * 14 - hop * r * .75 + (1 - up) * 230
        # Hands in the air: some wave, some throw gun fingers.
        shoots = snap[i, 0] >= 0
        raised = s1 < arms or shoots
        gun = s0 > .45 and not shoots
        sg = 1. if s0 * 7.3 - math.floor(s0 * 7.3) > .5 else -1.
        sway = math.sin(math.pi * beat + s0 * 6.28)
        stab = math.exp(-3.2 * (beat % 1)) if gun else 0.
        hat = s1 * 7.77 - math.floor(s1 * 7.77) < .55
        glow = (not gun) and row == 0 and not shoots
        sy = hy + r * 1.75
        x0, x1 = max(0, int(x - r * 3.6)), min(SW, int(x + r * 3.6) + 1)
        y0 = max(0, int(hy - r * 6.2))
        c = i % len(stick)
        f = .16 * lit if row == 0 else .02 * lit                    # the back row sits in the haze
        if BIG:
            f = (.070 if row == 0 else .050) * up + .15 * lit
        fR, fG, fB = haze[0] * f, haze[1] * f, haze[2] * f
        ex, ey = x + r * (2.05 + .25 * sway) * sg, hy - r * .35
        hx, hh = x + r * (1.75 + .45 * sway) * sg, hy - r * (2.5 + .6 * hop + .5 * stab)
        sx = x + r * 1.55 * sg
        if shoots:                                                  # both hands on a camera held up over the heads
            hx, hh = x + r * .30 * sg, hy - r * (2.7 + .35 * hop)
            ex, ey = x + r * 1.95 * sg, hy - r * .9
            snap[i, 1], snap[i, 2] = hx, hh - r * 1.90
        for yy in range(y0, SH):
            for xx in range(x0, x1):
                px, py = xx + .5, yy + .5
                u, v = (px - x) / r, (py - hy) / (r * 1.16)
                u2, v2 = (px - x) / (r * 2.10), (py - (sy + r * 1.75)) / (r * 2.2)
                body = u * u + v * v < 1 or u2 * u2 + v2 * v2 < 1 or (abs(u2) < 1 and v2 > 0)
                R, G, B = fR, fG, fB
                if BIG and body:                            # stage light along the edge of hair and shoulders, sequins
                    q = max(1 - u * u - v * v, 1 - abs(u2) if v2 > 0 else 1 - u2 * u2 - v2 * v2)
                    q = 1 + 2.6 * (1 - _ss(0., .42, q))
                    if v > 1.1 and _h(xx // 2, yy // 2, i + math.floor(beat * 2)) > .93:      # sequins
                        q += 5.
                    R, G, B = fR * q, fG * q, fB * q
                if raised and not body:
                    d, t = _seg(px, py, sx, sy, ex, ey)
                    d /= r * .50
                    d2, t = _seg(px, py, ex, ey, hx, hh)
                    d = min(d, d2 / (r * (.44 - .08 * t)))
                    d = min(d, math.sqrt((px - hx) ** 2 + (py - hh + r * .30) ** 2) / (r * .58))    # fist
                    if gun:                                 # two fingers up
                        d2, t = _seg(px, py, hx + r * .05, hh - r * .4, hx + r * .22 * sg, hh - r * 1.95)
                        d = min(d, d2 / (r * .27))
                    body = d < 1
                    if glow:                                # a sparkler
                        tx, ty = hx + r * .35 * sg, hh - r * 2.5
                        d2, t = _seg(px, py, hx, hh - r * .4, tx, ty)
                        if d2 < r * .13:
                            body = True
                            R, G, B = .75, .55, .35
                        ax, ay = px - tx, py - ty
                        d2 = math.sqrt(ax * ax + ay * ay) / (r * 1.9)
                        if d2 < 1:
                            q = _h(math.floor(math.atan2(ay, ax) * 4.5), i, math.floor(C[FRAME] * .25))
                            if d2 < .20 or q > .45 and d2 < .35 + .65 * _h(q, i, 3.):
                                body = True
                                q = 1.9 * (1 - d2 * .75)
                                R, G, B = 1.10 * q, .82 * q, .42 * q
                if hat:                                     # a paper cone with stripes
                    w = .78 + .90 * lit
                    lean = .30 if s0 > .5 else -.30
                    v3 = (hy - r * .55 - py) / (r * 2.45)              # 0 brim .. 1 tip
                    if -.05 < v3 < 1:
                        e = (px - x - r * v3 * lean) / (r * .84 * (1 - v3) + .25)
                        if abs(e) < 1:
                            body = True
                            q = v3 * 1.9 + e * .62 + s1 * 5                 # broad stripes winding round it
                            j = c if q - math.floor(q) < .5 else (c + 1) % len(stick)
                            q = w * (1.15 - .45 * abs(e))
                            R, G, B = stick[j, 0] * q, stick[j, 1] * q, stick[j, 2] * q
                            if v3 < .05:
                                R, G, B = 1.1 * w, .95 * w, .60 * w
                    dx, dy = px - (x + r * lean), py - (hy - r * 3.05)
                    if dx * dx + dy * dy < r * r * .15:
                        body = True
                        R, G, B = 1.25 * w, 1.10 * w, .75 * w
                if shoots:
                    ax, ay = px - hx, py - (hh - r * .60)
                    if abs(ax) < r * 1.55 and abs(ay) < r * 1.0:
                        body = True
                        if abs(ax) < r * 1.10 and abs(ay) < r * .64:       # its little screen shows the fireworks
                            q = math.sqrt(ax * ax + ay * ay) / (r * .62)
                            if q < 1 and math.sin(math.atan2(ay, ax) * 9) > -.1 or q < .25:
                                R, G, B = 1.0, .75, .30
                            else:
                                R, G, B = .10, .12, .34
                        else:
                            R, G, B = .055, .055, .075
                    elif abs(ax) < r * .62 and ay < 0 and ay > -r * 1.65:
                        body = True
                        q = .30 + 3. * snap[i, 0]
                        R, G, B = q, q, q * 1.08
                if body:
                    comp[yy, xx, 0], comp[yy, xx, 1], comp[yy, xx, 2] = R, G, B
                    omat[yy, xx] = CROWDM
    # Packed shoulder to shoulder: nothing shines through between the front row.
    for xx in range(SW):
        a = math.sin(xx * .115 + 1.1) + .5 * math.sin(xx * .061)
        y1 = int(SH - (46 + 6 * a + 5 * abs(math.sin(math.pi * beat + xx * .02)) * jump - (1 - up) * 230) * SW / 270. * .8)
        for yy in range(max(0, y1), SH):
            if omat[yy, xx] != CROWDM:
                f = .045 * up if BIG else 0.
                comp[yy, xx, 0], comp[yy, xx, 1], comp[yy, xx, 2] = haze[0] * f, haze[1] * f, haze[2] * f
                omat[yy, xx] = CROWDM
