"""Solid things for a page of letters. Everything here is made of real faces: the nearer one hides the one behind it, light falls from one side and throws shadows,
what is near is bright and what is far sinks into the dark, and round every edge there is a rim of black. That is what gives a picture made of letters a front and a back."""
import math

import numpy as np
from numba import njit

from . import drone as D
from .air import paint
from .kernels import JIT_OPTS
from .score import PI, TAU

F = D.F
W, H = D.PAGE.w, D.PAGE.h                                   # 540 x 960 dots, 6 x 10 to a letter
SM = 360                                                     # the shadow is thrown on a map of so many dots
SOLIDM, FLOORM = 5, 3


# ================================================================ the press
@njit(**JIT_OPTS)
def _raster(V, N, C, E, cam, near, cull, zb, nb, cb, eb):
    """Faces of four corners each; zb keeps 1 / distance."""
    px, py, pz = cam[0], cam[1], cam[2]
    rx, ry, rz, ux, uy, uz, fx, fy, fz = cam[3], cam[4], cam[5], cam[6], cam[7], cam[8], cam[9], cam[10], cam[11]
    foc, cx, cy = cam[12], cam[13], cam[14]
    h, w = zb.shape
    X, Y, I = np.empty(4), np.empty(4), np.empty(4)
    for q in range(V.shape[0]):
        ok = True
        for j in range(4):
            dx, dy, dz = V[q, j, 0] - px, V[q, j, 1] - py, V[q, j, 2] - pz
            z = dx * fx + dy * fy + dz * fz
            if z < near:
                ok = False
                break
            i = 1. / z
            X[j], Y[j], I[j] = cx + foc * (dx * rx + dy * ry + dz * rz) * i, cy - foc * (dx * ux + dy * uy + dz * uz) * i, i
        if not ok:
            continue
        if cull:
            nx, ny, nz = N[q, 0, 0] + N[q, 2, 0], N[q, 0, 1] + N[q, 2, 1], N[q, 0, 2] + N[q, 2, 2]
            mx, my, mz = (V[q, 0, 0] + V[q, 2, 0]) * .5 - px, (V[q, 0, 1] + V[q, 2, 1]) * .5 - py, (V[q, 0, 2] + V[q, 2, 2]) * .5 - pz
            if nx * mx + ny * my + nz * mz > .02 * math.sqrt(mx * mx + my * my + mz * mz):
                continue
        for t in range(2):
            a, b, c = 0, 1 + t, 2 + t
            x0, y0, x1, y1, x2, y2 = X[a], Y[a], X[b], Y[b], X[c], Y[c]
            area = (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0)
            if abs(area) < 1e-4:
                continue
            xa, xb = max(0, int(math.floor(min(x0, x1, x2)))), min(w - 1, int(math.ceil(max(x0, x1, x2))))
            ya, yb = max(0, int(math.floor(min(y0, y1, y2)))), min(h - 1, int(math.ceil(max(y0, y1, y2))))
            if xa > xb or ya > yb:
                continue
            v = 1. / area
            a1, b1, a2, b2 = (y2 - y0) * v, -(x2 - x0) * v, -(y1 - y0) * v, (x1 - x0) * v
            for y in range(ya, yb + 1):
                e = y + .5 - y0
                for x in range(xa, xb + 1):
                    d = x + .5 - x0
                    p, r = d * a1 + e * b1, d * a2 + e * b2
                    o = 1. - p - r
                    if p < -1e-4 or r < -1e-4 or o < -1e-4:
                        continue
                    i = o * I[a] + p * I[b] + r * I[c]
                    if i > zb[y, x]:
                        zb[y, x] = i
                        for k in range(3):
                            nb[y, x, k] = o * N[q, a, k] + p * N[q, b, k] + r * N[q, c, k]
                            cb[y, x, k] = C[q, k]
                        eb[y, x] = E[q]


@njit(**JIT_OPTS)
def _shadow(V, L, R, out):
    """How far towards the light the first thing stands. L: direction to it, two sides, the middle of the scene; R: how far the map reaches."""
    n = out.shape[0]
    out[:] = -1e9
    f = n / (2 * R)
    X, Y, Z = np.empty(4), np.empty(4), np.empty(4)
    for q in range(V.shape[0]):
        for j in range(4):
            a, b, c = V[q, j, 0] - L[9], V[q, j, 1] - L[10], V[q, j, 2] - L[11]
            X[j], Y[j], Z[j] = (a * L[3] + b * L[4] + c * L[5] + R) * f, (a * L[6] + b * L[7] + c * L[8] + R) * f, a * L[0] + b * L[1] + c * L[2]
        for t in range(2):
            b, c = 1 + t, 2 + t
            x0, y0, x1, y1, x2, y2 = X[0], Y[0], X[b], Y[b], X[c], Y[c]
            area = (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0)
            if abs(area) < 1e-5:
                continue
            xa, xb = max(0, int(math.floor(min(x0, x1, x2)))), min(n - 1, int(math.ceil(max(x0, x1, x2))))
            ya, yb = max(0, int(math.floor(min(y0, y1, y2)))), min(n - 1, int(math.ceil(max(y0, y1, y2))))
            v = 1. / area
            for y in range(ya, yb + 1):
                e = y + .5 - y0
                for x in range(xa, xb + 1):
                    d = x + .5 - x0
                    p, r = (d * (y2 - y0) - e * (x2 - x0)) * v, (e * (x1 - x0) - d * (y1 - y0)) * v
                    if p < -.02 or r < -.02 or p + r > 1.02:
                        continue
                    z = Z[0] + p * (Z[b] - Z[0]) + r * (Z[c] - Z[0])
                    if z > out[y, x]:
                        out[y, x] = z


@njit(**JIT_OPTS)
def _soften(a, r, t, out):
    """A box as wide as 2 r + 1, both ways, twice."""
    h, w = a.shape
    k = 1. / (2 * r + 1)
    for turn in range(2):
        s = a if turn == 0 else out
        for y in range(h):
            v = s[y, 0] * (r + 1)
            for x in range(r):
                v += s[y, min(x, w - 1)]
            for x in range(w):
                v += s[y, min(x + r, w - 1)]
                t[y, x] = v * k
                v -= s[y, max(x - r, 0)]
        for x in range(w):
            v = t[0, x] * (r + 1)
            for y in range(r):
                v += t[min(y, h - 1), x]
            for y in range(h):
                v += t[min(y + r, h - 1), x]
                out[y, x] = v * k
                v -= t[max(y - r, 0), x]


@njit(inline="always", fastmath=True)
def _lit(sm, L, R, x, y, z, bias):
    """1 in the light, 0 in the shadow, and something between at its edge."""
    n = sm.shape[0]
    f = n / (2 * R)
    a, b, c = x - L[9], y - L[10], z - L[11]
    u, v, d = (a * L[3] + b * L[4] + c * L[5] + R) * f - .5, (a * L[6] + b * L[7] + c * L[8] + R) * f - .5, a * L[0] + b * L[1] + c * L[2] + bias
    i, j = int(math.floor(u)), int(math.floor(v))
    if i < 0 or j < 0 or i >= n - 1 or j >= n - 1:
        return 1.
    p, q = u - i, v - j
    return ((sm[j, i] < d) * (1 - p) + (sm[j, i + 1] < d) * p) * (1 - q) + ((sm[j + 1, i] < d) * (1 - p) + (sm[j + 1, i + 1] < d) * p) * q


@njit(**JIT_OPTS)
def _shade(cam, zb, nb, cb, eb, bl, sm, L, R, o, key, rim, fogc, sky, foot, fl, line, zr, nr, cr, er, out, mat):
    """o: how much the light does, how much there is without it, the gloss, how sharp it is, near, far, how dark it gets out there, how black the rim round an edge is, headlight, bias.
    fl: height of the floor (below -90: none), width of its fields, thickness of the lines, how much they shine, how much the floor mirrors, how far one sees."""
    px, py, pz = cam[0], cam[1], cam[2]
    foc, cx, cy = cam[12], cam[13], cam[14]
    kk, amb, gloss, sharp, near, far, dark, halo, head, bias = o[0], o[1], o[2], o[3], o[4], o[5], o[6], o[7], o[8], o[9]
    h, w = zb.shape
    for y in range(h):
        g = y / h
        for x in range(w):
            u, v = (x + .5 - cx) / foc, (cy - y - .5) / foc
            dx, dy, dz = cam[3] * u + cam[6] * v + cam[9], cam[4] * u + cam[7] * v + cam[10], cam[5] * u + cam[8] * v + cam[11]
            i = zb[y, x]
            s = math.sqrt(dx * dx + dy * dy + dz * dz)
            if i > 0:
                z = 1. / i
                X, Y, Z = px + dx * z, py + dy * z, pz + dz * z
                nx, ny, nz = nb[y, x, 0], nb[y, x, 1], nb[y, x, 2]
                m = 1. / math.sqrt(nx * nx + ny * ny + nz * nz + 1e-12)
                vx, vy, vz = -dx / s, -dy / s, -dz / s
                nv = (nx * vx + ny * vy + nz * vz) * m
                if nv < 0:
                    m, nv = -m, -nv
                nx, ny, nz = nx * m, ny * m, nz * m
                nl = nx * L[0] + ny * L[1] + nz * L[2]
                sh = 0.
                if nl > 0 and kk > 0:
                    sh = _lit(sm, L, R, X, Y, Z, bias)
                hx, hy, hz = L[0] + vx, L[1] + vy, L[2] + vz
                q = 1. / math.sqrt(hx * hx + hy * hy + hz * hz + 1e-9)
                nh = max(0., (nx * hx + ny * hy + nz * hz) * q)
                sp = gloss * sh * nh ** sharp
                fr = (1 - nv) ** 3
                d = min(1., max(0., (z - near) / (far - near)))
                f = (1 - d) ** 1.5 * (1 - dark) + dark
                a = amb * (.70 + .30 * ny) + kk * max(nl, 0.) * sh + head * nv ** 1.5
                e = max(0., (bl[y, x] - i) * z)                    # something in front of it is near: a rim of dark round that
                a_ = max(0., 1 - halo * e)
                for k in range(3):
                    c = cb[y, x, k]
                    r = (c * a * key[k] + sp * (.55 * c + .45) * key[k] + fr * rim[k] * (.35 + .65 * (1 - d))) * f * a_ + c * eb[y, x] * (.35 + .65 * f)
                    out[y, x, k] = r + fogc[k] * d
                mat[y, x] = SOLIDM
                continue
            rr = [sky[0] + (foot[0] - sky[0]) * g, sky[1] + (foot[1] - sky[1]) * g, sky[2] + (foot[2] - sky[2]) * g]
            m = 0
            zx = zq = zw = 1e9                                         # how far it is to the walls
            if fl[8] > 0:
                zx = ((fl[8] if dx > 0 else -fl[8]) - px) / dx if abs(dx) > 1e-6 else 1e9
                zq = ((fl[8] if dz > 0 else -fl[8]) - pz) / dz if abs(dz) > 1e-6 else 1e9
                zw = min(zx, zq)
            if fl[0] > -90 and dy < -1e-4 and (fl[0] - py) / dy <= zw:
                z = (fl[0] - py) / dy
                X, Z = px + dx * z, pz + dz * z
                d = min(1., z / fl[5])
                b = (1 - d) ** 2
                sh = _lit(sm, L, R, X, fl[0], Z, bias)
                pix = z / foc
                gx, gz = X / fl[1], Z / fl[1]
                ex, ez = abs(gx - math.floor(gx + .5)) * fl[1], abs(gz - math.floor(gz + .5)) * fl[1]
                t = fl[2]
                wx, wz = pix * 1.3 * s, pix * 1.3 * s / max(abs(dy), .05)
                lx, lz = min(1., max(0., (t - ex) / wx + .5)) * min(1., 2 * t / wx), min(1., max(0., (t - ez) / wz + .5)) * min(1., 2 * t / wz)
                q = max(lx, lz) * fl[3] * b * (.25 + .75 * sh)
                e = max(0., bl[y, x] * z) if zb.shape[0] > 0 else 0.
                a_ = max(0., 1 - halo * .8 * e)
                for k in range(3):
                    rr[k] += line[k] * (q + .05 * b * sh)
                j = zr[y, x]
                if fl[4] > 0 and j > 0:
                    zz = 1. / j
                    depth = 2 * fl[0] - (py + dy * zz) - fl[0]
                    nx, ny, nz = nr[y, x, 0], nr[y, x, 1], nr[y, x, 2]
                    mm = 1. / math.sqrt(nx * nx + ny * ny + nz * nz + 1e-12)
                    nl = max(0., (nx * L[0] - ny * L[1] + nz * L[2]) * mm)
                    f = fl[4] * math.exp(-max(0., depth) * .55) * b
                    for k in range(3):
                        rr[k] += cr[y, x, k] * ((amb * .8 + kk * .55 * nl) * key[k] + er[y, x]) * f
                for k in range(3):
                    rr[k] *= a_
                m = FLOORM
            elif fl[6] < 90 and fl[6] > py and zw > 0:                 # the ceiling and the walls: the same lines, so that the picture goes up to its edge
                zz = (fl[6] - py) / dy if dy > 1e-4 else 1e9
                if zz < zw:
                    z, p1, p2, far_, one, th = zz, px + dx * zz, pz + dz * zz, fl[5] * 1.7, fl[1], fl[2]
                elif zx < zq:
                    z, p1, p2, far_, one, th = zx, pz + dz * zx, py + dy * zx - fl[0], fl[5] * 2.4, fl[1] * 2, fl[2] * 2.4
                else:
                    z, p1, p2, far_, one, th = zq, px + dx * zq, py + dy * zq - fl[0], fl[5] * 2.4, fl[1] * 2, fl[2] * 2.4
                b = (1 - min(1., z / far_)) ** 1.5
                e1, e2 = abs(p1 / one - math.floor(p1 / one + .5)) * one, abs(p2 / one - math.floor(p2 / one + .5)) * one
                w1 = z / foc * 1.3 * s
                w2 = w1 / max(abs(dy), .05) if zz < zw else w1
                l1, l2 = min(1., max(0., (th - e1) / w1 + .5)) * min(1., 2 * th / w1), min(1., max(0., (th - e2) / w2 + .5)) * min(1., 2 * th / w2)
                q = max(l1, l2) * fl[7] * b
                a_ = max(0., 1 - halo * .8 * max(0., bl[y, x] * z))
                for k in range(3):
                    rr[k] = (rr[k] + line[k] * (q + .035 * b)) * a_
                m = FLOORM
            out[y, x, 0], out[y, x, 1], out[y, x, 2] = rr[0], rr[1], rr[2]
            mat[y, x] = m


class Press:
    def __init__(p):
        f = np.float32
        p.zb, p.eb, p.bl, p.t, p.zr, p.er = (np.zeros((H, W), f) for _ in range(6))
        p.nb, p.cb, p.nr, p.cr = (np.zeros((H, W, 3), f) for _ in range(4))
        p.sm = np.zeros((SM, SM), f)


PRESS = [None]


def unit(v):
    v = np.asarray(v, float)
    return v / np.linalg.norm(v)


class Cam:
    """fov: half the angle across the picture, in degrees."""

    def __init__(c, p, to=(0., 0., 0.), roll=0., fov=24., at=(.5, .5), up=(0., 1., 0.)):
        c.p, f = np.asarray(p, float), unit(np.asarray(to, float) - np.asarray(p, float))
        r = np.cross(f, up)
        r = unit(r if np.linalg.norm(r) > 1e-4 else np.cross(f, (0, 0, -1.)))
        u = np.cross(r, f)
        k, q = math.cos(roll), math.sin(roll)
        c.r, c.u, c.f = r * k + u * q, u * k - r * q, f
        c.foc = W / 2 / math.tan(math.radians(fov))
        c.pack = np.array([*c.p, *c.r, *c.u, *c.f, c.foc, W * at[0], H * at[1]], np.float64)


def show(cam, parts, light=(-.55, .80, .50), mid=(0., 0., 0.), reach=3.4, key=(1., 1., 1.), power=1.05, amb=.13, gloss=.55, sharp=26., near=2., far=9., dark=.10, halo=5.0, head=0., bias=.03, rim=(.10, .14, .34), fog=(0., 0., 0.),
         sky=(.012, .008, .050), foot=(.012, .007, .044), floor=None, field=1., thick=.018, line=(.16, .34, .95), shine=.8, mirror=.5, see=16., cull=True, nearest=.12, roof=None, above=1., room=11.):
    """One picture, painted into the light. parts: rows of (corners, normals, colours, own light)."""
    if PRESS[0] is None:
        PRESS[0] = Press()
    p = PRESS[0]
    V, N, C, E = (np.ascontiguousarray(np.concatenate([q[j] for q in parts]), np.float32) for j in range(4))
    for a in (p.zb, p.zr):
        a[:] = 0
    _raster(V, N, C, E, cam.pack, nearest, cull, p.zb, p.nb, p.cb, p.eb)
    L = unit(light)
    a = unit(np.cross(L, (0., 0., 1.) if abs(L[2]) < .9 else (0., 1., 0.)))
    LB = np.array([*L, *a, *np.cross(L, a), *mid], np.float64)
    if power > 0:
        _shadow(V, LB, float(reach), p.sm)
    fl = np.array([-99., field, thick, shine, mirror, see, 99. if roof is None else roof, shine * above, 0. if roof is None else room], np.float64)
    if floor is not None:
        fl[0] = floor
        if mirror > 0:
            V2, N2 = V.copy(), N.copy()
            V2[:, :, 1] = 2 * floor - V2[:, :, 1]
            N2[:, :, 1] *= -1
            _raster(V2, N2, C, E, cam.pack, nearest, cull, p.zr, p.nr, p.cr, p.er)
    _soften(p.zb, 9, p.t, p.bl)
    t = D.PAGE.use()
    D.lib.canvas(t.w, t.h)
    F.KEEP_NOW.clear()
    out, mat = F.light(), F.material()
    v = lambda c: np.asarray(c, np.float64)
    _shade(cam.pack, p.zb, p.nb, p.cb, p.eb, p.bl, p.sm, LB, float(reach), np.array([power, amb, gloss, sharp, near, far, dark, halo, head, bias], np.float64), v(key), v(rim), v(fog), v(sky), v(foot), fl, v(line), p.zr, p.nr, p.cr, p.er, out, mat)


# ================================================================ things
_n = np.array([(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)], float)
_v = []
for q in _n:
    a = np.roll(np.abs(q), 1)
    b = np.cross(q, a)
    _v.append([q + a + b, q - a + b, q - a - b, q + a - b])
BOXV, BOXN = np.array(_v), _n


def boxes(P, S, col, R=None, emi=0.):
    """P: middles, S: half sizes, R: how they are turned, col: one colour for each, or one for each of their six sides (right left top foot front back)."""
    P = np.atleast_2d(np.asarray(P, float))
    n = len(P)
    S = np.broadcast_to(np.asarray(S, float) if np.ndim(S) != 1 or np.shape(S) == (3,) else np.asarray(S, float)[:, None], (n, 3))
    v = BOXV[None] * S[:, None, None, :]
    m = np.broadcast_to(BOXN[None], (n, 6, 3))
    if R is not None:
        v, m = np.einsum("nij,nfvj->nfvi", R, v), np.einsum("nij,nfj->nfi", R, m)
    c = np.asarray(col, float)
    c = np.broadcast_to(c if c.ndim == 3 else c[:, None] if c.ndim == 2 else c, (n, 6, 3))
    e = np.asarray(emi, float)
    e = np.broadcast_to(e if e.ndim == 2 else e[:, None] if e.ndim == 1 else e, (n, 6))
    return (v + P[:, None, None]).reshape(-1, 4, 3), np.repeat(m.reshape(-1, 1, 3), 4, 1), c.reshape(-1, 3), e.reshape(-1)


def bend(K, A, B, rad, col, emi=0., sides=4, round_=False, closed=True, inside=False):
    """A tube along the points K (m, 3); A, B: two directions across it at every point, already turned as far as it is twisted; rad: how thick (m) or (m, sides); col: function (number along, side) -> colours."""
    m = len(K)
    j = np.arange(sides)
    w = TAU * (j + (0. if round_ else .5)) / sides
    rad = np.asarray(rad, float)
    rad = rad if rad.ndim == 2 else np.repeat(np.broadcast_to(rad, (m,))[:, None], sides, 1)
    D_ = A[:, None] * np.cos(w)[None, :, None] + B[:, None] * np.sin(w)[None, :, None]
    P = K[:, None] + D_ * rad[..., None]
    a, k = np.arange(m if closed else m - 1), (np.arange(m if closed else m - 1) + 1) % m
    j1 = (j + 1) % sides
    V = np.stack([P[a][:, j], P[k][:, j], P[k][:, j1], P[a][:, j1]], 2).reshape(-1, 4, 3)
    if round_:
        N = np.stack([D_[a][:, j], D_[k][:, j], D_[k][:, j1], D_[a][:, j1]], 2).reshape(-1, 4, 3)
    else:
        M = D_ + D_[:, j1]
        N = np.stack([M[a], M[k], M[k], M[a]], 2).reshape(-1, 4, 3)
    if inside:
        N = -N
    aa, jj = np.repeat(a, sides), np.tile(j, len(a))
    C = np.asarray(col(aa, jj), float)
    E = np.asarray(emi(aa, jj), float) if callable(emi) else np.full(len(C), float(emi))
    return V, N, C, E


def frames(K, up=(0., 0., 1.), closed=True):
    """Two directions across a curve, for every one of its points."""
    T = np.roll(K, -1, 0) - np.roll(K, 1, 0) if closed else np.gradient(K, axis=0)
    T /= np.linalg.norm(T, axis=1, keepdims=True) + 1e-12
    A = np.cross(T, np.asarray(up, float)[None])
    A /= np.linalg.norm(A, axis=1, keepdims=True) + 1e-9
    return T, A, np.cross(T, A)


def twisted(A, B, a):
    c, s = np.cos(a)[:, None], np.sin(a)[:, None]
    return A * c + B * s, B * c - A * s


def rot(axis, a):
    """Turned by a about an axis; a: a number or one for each of n axes."""
    axis = np.atleast_2d(np.asarray(axis, float))
    axis = axis / np.linalg.norm(axis, axis=1, keepdims=True)
    a = np.broadcast_to(np.asarray(a, float), (max(len(axis), np.size(a)),))
    axis = np.broadcast_to(axis, (len(a), 3))
    x, y, z = axis.T
    K = np.zeros((len(a), 3, 3))
    K[:, 0, 1], K[:, 0, 2], K[:, 1, 0], K[:, 1, 2], K[:, 2, 0], K[:, 2, 1] = -z, y, z, -x, -y, x
    return np.eye(3)[None] + np.sin(a)[:, None, None] * K + (1 - np.cos(a))[:, None, None] * (K @ K)


def turned(part, R, at=(0., 0., 0.), size=1.):
    V, N, C, E = part
    return V @ R.T * size + np.asarray(at, float), N @ R.T, C, E


# ================================================================ time
def E_(x, p=3.):
    """Fast away, softly there."""
    return 1 - (1 - min(1., max(0., x))) ** p


def over(x, k=1.9):
    """There, a little too far, and back."""
    x = min(1., max(0., x)) - 1
    return 1 + (k + 1) * x ** 3 + k * x * x


def since(b, hits):
    """Which was the last hit (-1: none yet), how long ago, and how long until the next. In bars."""
    j = int(np.searchsorted(hits, b + 1e-6)) - 1
    return j, (b - hits[j]) if j >= 0 else 9., (hits[j + 1] - b) if j + 1 < len(hits) else 9.


def went(b, hits, took=.10, f=E_):
    """How many hits there have been, every one of them taking its time."""
    j, t, _ = since(b, hits)
    return j + f(t / took) if j >= 0 else 0.


def hit(b, hits, fall=9.):
    return math.exp(-since(b, hits)[1] * fall)


def smooth(x):
    x = min(1., max(0., x))
    return x * x * (3 - 2 * x)


def lin(b, a, c):
    return min(1., max(0., (b - a) / (c - a)))


def lerp(a, b, u):
    return a + (b - a) * u


class Drums:
    """The camera that rides on the drums: every kick pushes it in, every snare swings it over to the other side - one movement, never a cut."""

    def __init__(d, s, b0, b1, swing=.42, push=.12, lean=.16, took=.16):
        k, n = np.unique(np.asarray(s.kicks, float)) / 4, np.unique(np.asarray(s.snares, float)) / 4
        d.k, d.n = [float(v) for v in k if b0 - 1 <= v <= b1], [float(v) for v in n if b0 - .01 <= v <= b1]
        d.swing, d.push, d.lean, d.took = swing, push, lean, took
        d.all = sorted(set(d.k) | set(d.n))

    def side(d, b):
        """Runs between -1 and 1."""
        j, t, _ = since(b, d.n)
        if j < 0:
            return -1.
        a = 1. if j % 2 == 0 else -1.
        return -a + 2 * a * over(t / d.took, 1.3)

    def __call__(d, b, yaw, pitch, dist, to=(0., 0., 0.), fov=24., roll=0., at=(.5, .5)):
        q = d.side(b)
        yaw, pitch = yaw + q * d.swing / 2, pitch + .06 * q
        r = dist * (1 - d.push * hit(b, d.k, 11.)) * (1 - .05 * hit(b, d.n, 14.))
        p = np.asarray(to, float) + r * np.array([math.sin(yaw) * math.cos(pitch), math.sin(pitch), math.cos(yaw) * math.cos(pitch)])
        return Cam(p, to, roll + q * d.lean / 2, fov, at)


# ================================================================ 27 cubes
FACES = np.array([(1.25, .20, .66), (1.15, .30, .06), (.98, .98, 1.10), (1.20, .86, .10), (.10, .62, 1.30), (.10, 1.02, .42)])         # right left top foot front back: pink orange white yellow blue green


class Cubes:
    """The cube everybody knows, as 27 solid cubes. hits: bars on which one of its layers turns; solve: it ends whole instead of beginning whole."""

    def __init__(c, hits, seed=0, took=.10, solve=False, turns=1, home=None):
        c.hits, c.took = list(hits), took
        I = np.array([(x, y, z) for x in (-1, 0, 1) for y in (-1, 0, 1) for z in (-1, 0, 1)], int)
        c.I = I
        r = np.random.default_rng(seed)
        P, Q = I.copy(), np.repeat(np.eye(3)[None], 27, 0)
        moves, last = [], None
        for _ in c.hits:
            while True:
                mv = int(r.integers(3)), int(r.integers(3)) - 1, int(r.choice([-1, 1]))
                if last is None or mv[0] != last[0]:
                    break
            last = mv
            moves.append(mv)
        axis = np.eye(3)

        def turn(P, Q, mv, a=1.):
            on = P[:, mv[0]] == mv[1]
            R = rot(axis[mv[0]], a * mv[2] * PI / 2)[0]
            P2, Q2 = P.astype(float).copy(), Q.copy()
            P2[on], Q2[on] = P2[on] @ R.T, R[None] @ Q2[on]
            return P2, Q2
        c.turn = turn
        if home is not None:
            P, Q = home
        if solve:
            for mv in moves[::-1]:
                P2, Q = turn(P, Q, (mv[0], mv[1], -mv[2]))
                P = np.rint(P2).astype(int)
        c.steps, c.moves = [(P, Q)], moves
        for mv in moves:
            P2, Q = turn(P, Q, mv)
            P = np.rint(P2).astype(int)
            c.steps.append((P, Q))
        c.end = c.steps[-1]
        c.ax = r.normal(size=(27, 3))
        c.rnd = r.random((27, 6))

    def at(c, b):
        """Where every cube is, how it is turned, and which of them are on the move."""
        j, t, _ = since(b, c.hits)
        if j < 0:
            return c.steps[0][0].astype(float), c.steps[0][1], np.zeros(27)
        P, Q = c.steps[j]
        mv = c.moves[j]
        on = (P[:, mv[0]] == mv[1]).astype(float)
        P, Q = c.turn(P, Q, mv, over(t / c.took, 1.4))
        return P, Q, on * math.exp(-t * 9)

    def parts(c, P, Q, size=.5, glow=0., gap=.04, dim=1., within=.06):
        """The cubes as faces: a black body, and on each side a coloured plate."""
        glow = np.broadcast_to(np.asarray(glow, float), (27,))
        body = boxes(P, np.full((27, 3), size * (1 - gap)), np.full((27, 3), .035), Q)
        k = size * (1 - gap)
        v = BOXV * np.where(np.abs(BOXN)[:, None] > .5, k * 1.03, k * .83)[None]
        v = np.einsum("nij,nfvj->nfvi", Q, np.broadcast_to(v[0], (27, 6, 4, 3))) + P[:, None, None]
        n = np.repeat(np.einsum("nij,fj->nfi", Q, BOXN).reshape(-1, 1, 3), 4, 1)
        outer = np.stack([c.I[:, 0] == 1, c.I[:, 0] == -1, c.I[:, 1] == 1, c.I[:, 1] == -1, c.I[:, 2] == 1, c.I[:, 2] == -1], 1)
        col = np.where(outer[..., None], FACES[None] * dim, FACES[None] * within)      # within: how much colour there is on the sides that are hidden while the cube is whole
        return [body, (v.reshape(-1, 4, 3), n, col.reshape(-1, 3), np.repeat(glow, 6))]


def spiral(home, away, g):
    """From home (g 0) to a place away from it (g 1), on a way that winds: both as (radius, angle, height)."""
    r, a, y = (home[j] + (away[j] - home[j]) * g for j in range(3))
    return np.stack([r * np.sin(a), y, r * np.cos(a)], 1)


def polar(P):
    return np.hypot(P[:, 0], P[:, 2]), np.arctan2(P[:, 0], P[:, 2]), P[:, 1].astype(float)


def between(a, b, g, turn=0.):
    """From one camera to another."""
    g = min(1., max(0., g))
    if g <= 0:
        return a
    if g >= 1:
        return b
    c = Cam.__new__(Cam)
    c.p = lerp(a.p, b.p, g)
    f, u = unit(lerp(a.f, b.f, g)), lerp(a.u, b.u, g)
    r = unit(np.cross(f, u))
    u = np.cross(r, f)
    k, q = math.cos(turn), math.sin(turn)
    c.f, c.r, c.u = f, r * k + u * q, u * k - r * q
    c.foc = math.exp(lerp(math.log(a.foc), math.log(b.foc), g))
    c.pack = np.array([*c.p, *c.r, *c.u, *c.f, c.foc, lerp(a.pack[13], b.pack[13], g), lerp(a.pack[14], b.pack[14], g)], np.float64)
    return c


def seat(p, f, u, fov):
    """A camera at p that looks along f, with u above it."""
    f = unit(f)
    r = unit(np.cross(f, u))
    c = Cam.__new__(Cam)
    c.p, c.f, c.r, c.u = np.asarray(p, float), f, r, np.cross(r, f)
    c.foc = W / 2 / math.tan(math.radians(fov))
    c.pack = np.array([*c.p, *c.r, *c.u, *c.f, c.foc, W * .5, H * .5], np.float64)
    return c
