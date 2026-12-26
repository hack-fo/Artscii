"""The night behind everything: fairy lights far out of focus over a soft glow. One colour per character."""
import math

import numpy as np
from numba import njit

from .ctl import *           # noqa: F401,F403
from .kernels import BG, FLOOR, JIT_OPTS, _clamp, _screen, _ss, _view


def far_lights(count=620, seed=21):
    """Evenly spread over a wide shell round the scene. Rows: x, y, z, radius, colour, phase, brightness, which drum it follows."""
    rng = np.random.default_rng(seed)
    i = np.arange(count) + .5
    y = np.clip(1 - 2 * i / count + rng.normal(0, .010, count), -.995, .995)
    a = i * 2.39996323 + rng.normal(0, .05, count)
    r, far = np.sqrt(1 - y * y), rng.uniform(9, 15, count)
    size = far * (.045 + .085 * rng.random(count) ** 1.3)
    return np.stack([np.cos(a) * r * far, y * far + 1.3, np.sin(a) * r * far, size, rng.integers(0, 60, count), rng.random(count),
                     rng.uniform(.35, 1., count), rng.integers(0, 4, count)], 1).astype(np.float32)


@njit(**JIT_OPTS)
def bokeh(F, cols, glow, C, cam, out):
    """The glow first, a little brighter towards the horizon, then every light as a soft disc with a brighter rim."""
    e, beat = C[BGI], C[BEAT]
    own = cam.copy()
    own[13] = own[14] = own[15] = own[16] = 0.                    # the tree may rock and jump, the night does not
    own[17] = 1.
    lift = 1 + .22 * C[KICK]
    for gy in range(GY):
        for gx in range(GX):
            X, Y = (gx + .5) * SX - cam[6], cam[7] - (gy + .5) * SY
            X, Y = cam[8] * X + cam[9] * Y, -cam[9] * X + cam[8] * Y
            el = math.atan2(Y, cam[5]) - math.asin(_clamp(cam[3], -1., 1.))
            az = C[YAW] + math.atan2(X, cam[5])
            q = .62 + .38 * math.exp(-1.6 * abs(el)) + .16 * math.sin(az * 3 + 1.7 * math.sin(el * 2.3 + .4))
            q *= e * lift
            for c in range(3):
                out[gy, gx, c] = glow[c] * q
    n = len(cols)
    for j in range(len(F)):
        x, y, d = _view(F[j, 0], F[j, 1], F[j, 2], own)
        if d < 2:
            continue
        sx, sy, k = _screen(x, y, d, own)
        q = F[j, 3] * k
        if sx < -q or sy < -q or sx > SW + q or sy > SH + q:
            continue
        rx, ry = max(q / SX, .9), max(q / SY, .9)
        cx, cy = sx / SX, sy / SY
        who = int(F[j, 7])
        f = .74 + .26 * math.sin(beat * .39 + F[j, 5] * 6.28)
        f *= 1 + (.85 * C[KICK] if who == 0 else .85 * C[SNARE] if who == 1 else .35 * C[HAT] if who == 2 else 0.)
        f *= F[j, 6] * e
        k = int(F[j, 4]) % n
        for gy in range(max(0, int(cy - ry * 1.1)), min(GY, int(cy + ry * 1.1) + 2)):
            for gx in range(max(0, int(cx - rx * 1.1)), min(GX, int(cx + rx * 1.1) + 2)):
                q = ((gx + .5 - cx) / rx) ** 2 + ((gy + .5 - cy) / ry) ** 2
                if q > 1.18:
                    continue
                w = f * (1 - _ss(.86, 1.18, q)) * (.62 + .55 * q * q)
                for c in range(3):
                    out[gy, gx, c] += cols[k, c] * w


@njit(**JIT_OPTS)
def behind(skyc, tmp, hide, veil, zb, rgb, mat):
    """Hang the night behind what has been drawn. It keeps clear of the tree, so that the dark between the boughs stays dark.

    veil below 1: what stands there is only a shadow, and the shadow is fading."""
    for gy in range(GY):
        for gx in range(GX):
            n = 0
            for yy in range(gy * SY, gy * SY + SY):
                for xx in range(gx * SX, gx * SX + SX):
                    if zb[yy, xx] < 850:
                        n += 1
            hide[gy, gx] = n / 15.
    for turn in range(2):
        for gy in range(GY):
            for gx in range(GX):
                s = w = 0.
                for k in range(-3, 4):
                    if 0 <= gx + k < GX:
                        f = 4 - abs(k)
                        s, w = s + hide[gy, gx + k] * f, w + f
                tmp[gy, gx] = s / w
        for gy in range(GY):
            for gx in range(GX):
                s = w = 0.
                for k in range(-2, 3):
                    if 0 <= gy + k < GY:
                        f = 3 - abs(k)
                        s, w = s + tmp[gy + k, gx] * f, w + f
                hide[gy, gx] = s / w
    for gy in range(GY):
        for gx in range(GX):
            keep = 1 - .94 * veil * _ss(.10, .62, hide[gy, gx])
            r, g, b = skyc[gy, gx, 0] * keep, skyc[gy, gx, 1] * keep, skyc[gy, gx, 2] * keep
            for yy in range(gy * SY, gy * SY + SY):
                for xx in range(gx * SX, gx * SX + SX):
                    if veil < 1 and zb[yy, xx] < 850:
                        rgb[yy, xx, 0], rgb[yy, xx, 1], rgb[yy, xx, 2] = r, g, b
                        zb[yy, xx] = 1000.
                        mat[yy, xx] = BG
                    elif zb[yy, xx] >= 999:
                        rgb[yy, xx, 0] += r
                        rgb[yy, xx, 1] += g
                        rgb[yy, xx, 2] += b
                    elif zb[yy, xx] >= 899:
                        rgb[yy, xx, 0] *= keep
                        rgb[yy, xx, 1] *= keep
                        rgb[yy, xx, 2] *= keep
