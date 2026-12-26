"""Comedy: a face for the tree, LED rave shades, photographers and the photographs they take."""
import math
from functools import lru_cache

import numpy as np
from numba import njit

from .ctl import *           # noqa: F401,F403
from .kernels import JIT_OPTS, SNOWM, SPARKM, _screen, _view


# ---------------------------------------------------------------- drawing

@njit(**JIT_OPTS)
def decal(tex, x0, y0, z0, turn, roll, w, h, curve, bias, ox, oz, C, cam, zb, rgb, mat, m):
    """A little picture hung in front of the tree, always turned to the camera. tex rows: r, g, b, opacity."""
    th, tw = tex.shape[0], tex.shape[1]
    a = C[YAW] + turn
    ca, sa = math.cos(a), math.sin(a)
    cr, sr = math.cos(roll), math.sin(roll)
    x, y, d = _view(ca * x0 - sa * z0 + ox, y0, sa * x0 + ca * z0 + oz, cam)
    if d < .22:
        return
    k = cam[5] / d * cam[17]
    nx, ny = min(1500, int(w * k * 1.8) + 2), min(1200, int(h * k * 1.8) + 2)
    for j in range(ny):
        v = (j + .5) / ny
        tj = min(th - 1, int(v * th))
        for i in range(nx):
            u = (i + .5) / nx
            ti = min(tw - 1, int(u * tw))
            if tex[tj, ti, 3] < .5:
                continue
            p, q = (u - .5) * w, (.5 - v) * h
            p, q = cr * p - sr * q, sr * p + cr * q
            px, pz = x0 + p, z0 - curve * p * p
            x, y, d = _view(ca * px - sa * pz + ox, y0 + q, sa * px + ca * pz + oz, cam)
            if d < .16:
                continue
            sx, sy, _ = _screen(x, y, d, cam)
            xx, yy = int(sx), int(sy)
            if 0 <= xx < SW and 0 <= yy < SH and d - bias < zb[yy, xx]:
                zb[yy, xx] = d - bias
                rgb[yy, xx, 0], rgb[yy, xx, 1], rgb[yy, xx, 2] = tex[tj, ti, 0], tex[tj, ti, 1], tex[tj, ti, 2]
                mat[yy, xx] = m


@njit(**JIT_OPTS)
def twinkle(x, y, L, e, r, g, b, d, zb, rgb, mat):
    """A flashgun going off somewhere: a hard little star. d: how far away, 0 for in front of everything."""
    R = int(L) + 1
    for yy in range(max(0, int(y) - R), min(SH, int(y) + R + 1)):
        for xx in range(max(0, int(x) - R), min(SW, int(x) + R + 1)):
            if d > 0 and zb[yy, xx] < d:
                continue
            dx, dy = xx + .5 - x, yy + .5 - y
            q = math.sqrt(dx * dx + dy * dy)
            if q >= L:
                continue
            f = 1 - q / L
            w = .016 * L + .55
            v = 1.8 * math.exp(-(q / (.10 * L + .9)) ** 2) + f * f * (math.exp(-abs(dy) / w) + math.exp(-abs(dx) / w))
            v = (v + .5 * f ** 3 * (math.exp(-abs(dx - dy) * .707 / w) + math.exp(-abs(dx + dy) * .707 / w))) * e
            if v > .03:
                rgb[yy, xx, 0] += r * v
                rgb[yy, xx, 1] += g * v
                rgb[yy, xx, 2] += b * v
                if mat[yy, xx] >= SNOWM and v > .08:
                    mat[yy, xx] = SPARKM


@njit(**JIT_OPTS)
def place(P, N, when, mid, L, oP, oN):
    """Move every letter on its own. L rows: across, up, roll, size."""
    for i in range(len(P)):
        k = int(when[i, 1])
        c, s = math.cos(L[k, 2]), math.sin(L[k, 2])
        x, y = (P[i, 0] - mid[k, 0]) * L[k, 3], (P[i, 1] - mid[k, 1]) * L[k, 3]
        oP[i, 0], oP[i, 1], oP[i, 2] = mid[k, 0] + c * x - s * y + L[k, 0], mid[k, 1] + s * x + c * y + L[k, 1], P[i, 2] * L[k, 3]
        oN[i, 0], oN[i, 1], oN[i, 2] = c * N[i, 0] - s * N[i, 1], s * N[i, 0] + c * N[i, 1], N[i, 2]


@njit(**JIT_OPTS)
def card(pic, x, y, a, s, white, out):
    """Lay a photograph on the picture, with a soft shadow. white: how far it still is from developed."""
    h, w = pic.shape[1], pic.shape[2]
    ca, sa = math.cos(a) / s, math.sin(a) / s
    R = .5 * math.hypot(w, h) * s + 44
    n = 1 if s > 1.2 else 2
    for py in range(max(0, int(y - R)), min(H, int(y + R) + 1)):
        for px in range(max(0, int(x - R)), min(W, int(x + R) + 1)):
            dx, dy = px + .5 - x, py + .5 - y
            u, v = ca * dx + sa * dy + w * .5, -sa * dx + ca * dy + h * .5
            ex, ey = max(-u, u - w, 0.), max(-v, v - h, 0.)
            if ex > 0 or ey > 0:
                e = math.hypot(ex, ey) * s
                if e < 40:
                    k = 1 - .75 * (1 - e / 40) ** 2
                    for p in range(3):
                        out[p, py, px] = np.uint8(out[p, py, px] * k)
                continue
            t0 = t1 = t2 = 0.
            for j in range(n):
                for i in range(n):
                    dx, dy = px + (i + .5) / n - x, py + (j + .5) / n - y
                    uu = min(max(ca * dx + sa * dy + w * .5 - .5, 0.), w - 1.001)
                    vv = min(max(-sa * dx + ca * dy + h * .5 - .5, 0.), h - 1.001)
                    iu, iv = int(uu), int(vv)
                    fu, fv = uu - iu, vv - iv
                    w00, w01, w10, w11 = (1 - fu) * (1 - fv), fu * (1 - fv), (1 - fu) * fv, fu * fv
                    t0 += pic[0, iv, iu] * w00 + pic[0, iv, iu + 1] * w01 + pic[0, iv + 1, iu] * w10 + pic[0, iv + 1, iu + 1] * w11
                    t1 += pic[1, iv, iu] * w00 + pic[1, iv, iu + 1] * w01 + pic[1, iv + 1, iu] * w10 + pic[1, iv + 1, iu + 1] * w11
                    t2 += pic[2, iv, iu] * w00 + pic[2, iv, iu + 1] * w01 + pic[2, iv + 1, iu] * w10 + pic[2, iv + 1, iu + 1] * w11
            q = 1. / (n * n)
            out[0, py, px] = np.uint8(min(255., t0 * q + (244 - t0 * q) * white))
            out[1, py, px] = np.uint8(min(255., t1 * q + (238 - t1 * q) * white))
            out[2, py, px] = np.uint8(min(255., t2 * q + (252 - t2 * q) * white))


# ---------------------------------------------------------------- a face

@lru_cache(None)
def _grid(h, w):
    y, x = np.mgrid[:h, :w]
    return (x + .5) / w * 2 - 1, (y + .5) / h * 2 - 1


def eye(gx=0., gy=0., pupil=.44, lid=0., low=0., skin=1.):
    """One googly eye. gx, gy: where it looks, -1..1, right and down. lid, low: how far the lids are closed."""
    x, y = _grid(44, 44)
    r = np.hypot(x, y)
    t = np.zeros((44, 44, 4), np.float32)
    t[r < 1] = (.015, .015, .02, 1)
    white = r < .90
    t[white] = (1.30, 1.30, 1.36, 1)
    m = math.hypot(gx, gy)
    k = (.86 - pupil) / max(1., m)
    px, py = gx * k, gy * k
    t[white & (np.hypot(x - px, y - py) < pupil)] = (.008, .008, .012, 1)
    t[white & (np.hypot(x - px + .17, y - py + .19) < .13)] = (1.4, 1.4, 1.45, 1)
    if lid > .02 or low > .02:
        cover = (y < -1 + 2 * lid) | (y > 1 - 2 * low)
        t[(r < .96) & cover] = (.10 * skin, .52 * skin, .16 * skin, 1)
        edge = (np.abs(y - (-1 + 2 * lid)) < .07) if lid > .02 else (np.abs(y - (1 - 2 * low)) < .07)
        t[(r < .96) & edge] = (.01, .03, .01, 1)
    return t


LIP, INSIDE, TONGUE, TEETH = (1.45, .12, .42, 1), (.16, .0, .03, 1), (1.30, .30, .48, 1), (1.30, 1.28, 1.22, 1)


def mouth(kind, a=1., t=0.):
    """kind: grin, flat, oh, wobble, sing, tongue, smirk. a: how open; t: time."""
    x, y = _grid(34, 60)
    out = np.zeros((34, 60, 4), np.float32)
    if kind in ("grin", "tongue"):
        f = np.maximum(-(y + .62 + .10 * x * x), (x / .98) ** 2 + ((y + .62) / (.35 + 1.15 * a)) ** 2 - 1)
        out[f < .14] = LIP
        out[f < 0] = INSIDE
        out[(f < 0) & (y < -.18) & (np.abs((x * 4.2) % 1 - .5) < .46)] = TEETH
        out[(f < 0) & ((x / .5) ** 2 + ((y - .62 * a) / .42) ** 2 < 1)] = TONGUE
        if kind == "tongue":
            q = (np.abs(x - .18) < .24) & (y > -.05) & (y < .72 + .1 * math.sin(t)) | (np.hypot((x - .18) / .24, (y - .70 - .1 * math.sin(t)) / .28) < 1)
            out[q] = TONGUE
            out[q & (np.abs(x - .18) < .035)] = (.9, .12, .28, 1)
    elif kind in ("oh", "sing"):
        h = .30 + .62 * a if kind == "sing" else .92
        w = .52 - .10 * a if kind == "sing" else .40
        f = np.hypot(x / w, y / h)
        out[f < 1] = LIP
        out[f < .70] = INSIDE
        out[(f < .70) & (y > .30 * h)] = TONGUE
    elif kind == "wobble":
        out[(np.abs(y - .42 * np.sin(x * 10 + t)) < .24) & (np.abs(x) < .92)] = LIP
    elif kind == "smirk":
        out[(np.abs(y + .55 * x * np.abs(x) - .1) < .20) & (np.abs(x) < .85)] = LIP
    else:
        out[(np.abs(y) < .19) & (np.abs(x) < .72)] = LIP
    return out


def blush():
    x, y = _grid(14, 26)
    t = np.zeros((14, 26, 4), np.float32)
    t[(np.hypot(x, y) < 1) & ((np.indices((14, 26)).sum(0) // 2) % 2 == 0)] = (1.5, .25, .45, 1)
    return t


ICONS = dict(
    heart=((1.5, .12, .55), ["..XX...XX..", ".XXXX.XXXX.", "XXXXXXXXXXX", "XXXXXXXXXXX", ".XXXXXXXXX.", "..XXXXXXX..", "...XXXXX...", "....XXX....", ".....X....."]),
    dead=((1.5, .16, .10), ["XX.......XX", ".XXX...XXX.", "...XXXXX...", "....XXX....", "...XXXXX...", ".XXX...XXX.", "XX.......XX"]),
    happy=((.35, 1.5, 1.4), ["...........", "....XXX....", "..XXXXXXX..", ".XXX...XXX.", "XXX.....XXX", "XX.......XX"]),
    star=((1.6, 1.25, .2), [".....X.....", ".....X.....", "....XXX....", "XXXXXXXXXXX", "..XXXXXXX..", "...XXXXX...", "..XXX.XXX..", ".XX.....XX."]),
    tree=((.2, 1.5, .3), [".....X.....", "....XXX....", "...XXXXX...", "....XXX....", "..XXXXXXX..", "...XXXXX...", ".XXXXXXXXX.", ".....X....."]),
    flake=((.7, 1.3, 1.6), [".....X.....", ".X...X...X.", "..XX.X.XX..", "...XXXXX...", "XXXXXXXXXXX", "...XXXXX...", "..XX.X.XX..", ".X...X...X.", ".....X....."]),
    angry=((1.6, .30, .05), ["XX.........", "XXXX.......", "XXXXXX.....", ".XXXXXXX...", ".XXX.XXXX..", "..XXXXXX...", "...XXX....."]),
    squint=((.35, 1.5, 1.4), ["XX.........", "..XXX......", ".....XXX...", "........XXX", ".....XXX...", "..XXX......", "XX........."]),
    flat=((.35, 1.5, 1.4), ["XXXXXXXXXXX", "XXXXXXXXXXX"]),
    wink=((.35, 1.5, 1.4), ["XX.......XX", ".XXX...XXX.", "...XXXXX..."]),
)


@lru_cache(None)
def _specs():
    lens = np.zeros((13, 44), bool)
    for x0 in (1, 23):
        lens[1:13, x0:x0 + 20] = True
        for j, cut in ((12, 4), (11, 2), (10, 1)):
            lens[j, x0:x0 + cut] = lens[j, x0 + 20 - cut:x0 + 20] = False
    q = np.pad(lens, 1)
    inner = q[1:-1, 1:-1] & q[:-2, 1:-1] & q[2:, 1:-1] & q[1:-1, :-2] & q[1:-1, 2:]
    frame = lens & ~inner
    frame[0:2] = True
    frame[2:4, 20:24] = True
    return inner, frame


def shades(face="eyes", t=0., gx=0., gy=0., spec=None, rim=(1.35, 1.30, 1.45)):
    """LED rave glasses. face: eyes, wide, eq, swirl, flash, off, or one of the ICONS; t: beats."""
    inner, frame = _specs()
    out = np.zeros((13, 44, 4), np.float32)
    out[inner] = (.020, .018, .050, 1)
    out[frame] = (*rim, 1)
    for side, x0 in ((0, 2), (1, 24)):
        X, Y = np.arange(18), np.arange(10)
        on = np.zeros((10, 18, 3), np.float32)
        if face in ("eyes", "wide"):
            blink = (t % 7.) < .22 and face == "eyes"
            cx, cy = 8.5 + 4.6 * gx, 4.6 + 1.9 * gy
            w, h = (3.1, .8 if blink else 3.6) if face == "eyes" else (6.6, 4.6)
            m = (np.abs(X[None] - cx) < w) & (np.abs(Y[:, None] - cy) < h) & (np.abs(X[None] - cx) + np.abs(Y[:, None] - cy) < (w + h) * .86)
            on[m] = (.30, 1.55, 1.45)
            if face == "wide":
                on[(np.abs(X[None] - 8.5 - 2.6 * gx) < 1.6) & (np.abs(Y[:, None] - 4.6 - 1.4 * gy) < 1.6)] = (0, 0, .02)
        elif face == "eq" and spec is not None:
            v = np.interp(np.arange(18) + side * 18, np.linspace(0, 35, len(spec)), spec)
            top = 9.5 * np.clip(v * 1.05, .08, 1)
            for i in range(18):
                for j in range(10):
                    if 9.5 - j <= top[i]:
                        u = (9 - j) / 9
                        on[j, i] = (1.7 * min(1, 2 * u), 1.5 * min(1, 2.2 * (1 - u)), .10 + .5 * u)
        elif face == "swirl":
            a = np.arctan2(Y[:, None] - 4.5, X[None] - 8.5)
            r = np.hypot((X[None] - 8.5) * .85, Y[:, None] - 4.5)
            m = np.sin(a * (1 if side else -1) + r * 1.45 - t * 6.0) > .15
            on[m & (r < 7)] = (1.5, .20, 1.3)
        elif face == "flash":
            on[:] = (1.7, 1.7, 1.8)
        elif face in ICONS or face == "winking":
            name = face if face != "winking" else ("flat" if side else "happy")
            col, rows = ICONS[name]
            m = np.array([[c == "X" for c in r] for r in rows])
            if name in ("squint", "angry") and side:
                m = m[:, ::-1]
            j0, i0 = (10 - len(m)) // 2, 4
            on[j0:j0 + len(m), i0 - 1:i0 - 1 + m.shape[1]][m] = col
        box = out[2:12, x0:x0 + 18]
        lit = (on.max(-1) > .05) & inner[2:12, x0:x0 + 18]
        box[lit, :3] = on[lit]
    return out
