"""The effects of the clip "inside the machine": every one paints a single clear thing as light. Written for this clip alone."""
import math

import numpy as np
from numba import njit

from . import drone as D
from .kernels import JIT_OPTS

F = D.F
PI, TAU = math.pi, 2 * math.pi
GRASS, WATERM, WALL, ROOF, LAMPM, METAL, FXM, WIREM = 1, 4, 5, 6, 7, 8, 11, 12


@njit(inline="always", fastmath=True)
def _fr(x):
    return x - math.floor(x)


@njit(inline="always", fastmath=True)
def _sat(x):
    return 0. if x < 0. else 1. if x > 1. else x


@njit(inline="always", fastmath=True)
def _ss(a, b, x):
    t = _sat((x - a) / (b - a))
    return t * t * (3 - 2 * t)


@njit(inline="always", fastmath=True)
def _cov(x, half, px):
    """How much of a point as wide as px is covered by a line as wide as 2 half, x away."""
    return _sat((half - abs(x)) / px + .5) * min(1., 2 * half / px)


@njit(inline="always", fastmath=True)
def _h(a, b, c):
    v = math.sin(a * 12.9898 + b * 78.233 + c * 37.719) * 43758.5453
    return v - math.floor(v)


@njit(inline="always", fastmath=True)
def _ray(x, y, cam):
    """The direction a point of the picture looks into; cam: Eye.pack()."""
    foc, k = cam[12], cam[13]
    g = 1. / (foc * (1 + k))
    qx, qy = (x + .5 - cam[14]) * g, (cam[15] - y - .5) * g
    q2 = qx * qx + qy * qy
    ca, q = 1. / math.sqrt(1 + q2), math.sqrt(q2)
    s = q * k * ca
    c = math.sqrt(max(0., 1 - s * s))
    sn, co = q * ca * c + ca * s, ca * c - q * ca * s
    m = sn / q if q > 1e-7 else 1. + k
    a, b = qx * m, qy * m
    return a * cam[3] + b * cam[6] + co * cam[9], a * cam[4] + b * cam[7] + co * cam[10], a * cam[5] + b * cam[8] + co * cam[11]


@njit(inline="always", fastmath=True)
def _pal(pal, u, c):
    n = len(pal)
    u = (u - math.floor(u)) * n
    i = int(u) % n
    f = u - math.floor(u)
    f = f * f * (3 - 2 * f)
    return pal[i, c] * (1 - f) + pal[(i + 1) % n, c] * f


# ---------------------------------------------------------------- the wire, dyed
@njit(**JIT_OPTS)
def k_dye(a, m, z, cam, pal, scale, t, gain, sky, ring, ringw, ox, oz):
    """What is drawn in wire keeps its lines, and a plasma that flows over the town gives them their colours. ring: only as far as this from (ox, oz); below 0: everywhere."""
    H, W = m.shape
    for y in range(H):
        for x in range(W):
            l = max(a[y, x, 0], a[y, x, 1], a[y, x, 2])
            if l < .002:
                continue
            dx, dy, dz = _ray(x, y, cam)
            d = z[y, x]
            if d > 1e8:
                if sky <= 0:
                    continue
                u, v, k = math.atan2(dx, -dz) * 1.3, dy * 2., sky
                px, pz = 1e9, 1e9
            else:
                px, pz = cam[0] + dx * d, cam[2] + dz * d
                py = cam[1] + dy * d
                u, v, k = px * scale + py * scale * 1.5, pz * scale, 1.
            w = 1.
            if ring >= 0:
                if d > 1e8:
                    continue
                e = ring - math.sqrt((px - ox) ** 2 + (pz - oz) ** 2)
                w = _sat(e / ringw + .5)
                if w <= 0:
                    continue
            s = math.sin(u * 1.7 + t) + math.sin(v * 1.3 + t * .8) + math.sin((u + v) * .9 - t * .6) + math.sin(math.sqrt((u + 1.4 * math.sin(t * .31)) ** 2 + (v + 1.7 * math.cos(t * .23)) ** 2 + .5) * 2.1 - t * 1.3)
            s = s * .125 + .5
            for c in range(3):
                q = _pal(pal, s, c) * l * gain * k
                a[y, x, c] = a[y, x, c] * (1 - w) + q * w


# ---------------------------------------------------------------- a room of lines with a ball in it
@njit(**JIT_OPTS)
def k_room(a, m, cam, X, Yt, Zb, Zf, cell, lw, line, wall, ground, ball, r, shade, dots, turn, cols, fall, roll):
    """Inside a box: x -X..X, y 0..Yt, z -Zb..Zf, ruled in squares. ball: its place; r: how large (its shadow lies on the wall and the floor); dots: how strongly it throws its lights about."""
    H, W = m.shape
    foc = cam[12]
    bx, by, bz = ball[0], ball[1], ball[2]
    n = 13.
    for y in range(H):
        for x in range(W):
            dx, dy, dz = _ray(x, y, cam)
            t, p = 1e9, 0
            if dy < -1e-6:
                q = -cam[1] / dy
                if q < t:
                    t, p = q, 1
            if dy > 1e-6:
                q = (Yt - cam[1]) / dy
                if q < t:
                    t, p = q, 2
            if dx < -1e-6:
                q = (-X - cam[0]) / dx
                if q < t:
                    t, p = q, 3
            if dx > 1e-6:
                q = (X - cam[0]) / dx
                if q < t:
                    t, p = q, 4
            if dz < -1e-6:
                q = (-Zb - cam[2]) / dz
                if q < t:
                    t, p = q, 5
            if dz > 1e-6:
                q = (Zf - cam[2]) / dz
                if q < t:
                    t, p = q, 6
            Px, Py, Pz = cam[0] + dx * t, cam[1] + dy * t, cam[2] + dz * t
            if p <= 2:
                u, v, c = Px, Pz + roll, abs(dy)
            elif p <= 4:
                u, v, c = Pz + roll, Py, abs(dx)
            else:
                u, v, c = Px, Py, abs(dz)
            px = t / foc / max(c, .22)
            g = max(_cov((_fr(u / cell + .5) - .5) * cell, lw, px), _cov((_fr(v / cell + .5) - .5) * cell, lw, px))
            f = math.exp(-t * fall)
            sh = 1.
            if shade > 0:
                if p == 5 or p == 6:
                    q = math.sqrt((Px - bx - r * .55) ** 2 + (Py - by + r * .35) ** 2)
                    sh = 1 - shade * _ss(r * 1.03, r * .97, q)
                elif p == 1:
                    q = math.sqrt((Px - bx) ** 2 + (Pz - bz) ** 2)
                    e = 1 / (1 + max(0., by - r) / r * .7)
                    sh = 1 - shade * e * _ss(r * 1.05, r * (.96 - .5 * (1 - e)), q)
            s0 = s1 = s2 = 0.
            if dots > 0:
                lx, ly, lz = Px - bx, Py - by, Pz - bz
                e = math.sqrt(lx * lx + ly * ly + lz * lz) + 1e-6
                la = math.asin(max(-1., min(1., ly / e))) / math.pi * n
                j = math.floor(la)
                lat = (j + .5) * math.pi / n
                M = max(3., math.floor(2 * n * math.cos(lat) + .5))
                lo = (math.atan2(lx, lz) / 6.2831853 + turn) * M
                i = math.floor(lo)
                uu = (lo - i - .5) * 6.2831853 / M * math.cos(lat)
                i -= M * math.floor(i / M)
                vv = (la - j - .5) * math.pi / n
                w = math.pi / n
                sz = w * (.22 + .16 * _h(i, j, 1.))
                if _h(i, j, 2.) > .16:
                    k = _ss(sz * 1.12, sz * .72, math.sqrt(uu * uu + vv * vv)) * dots * (1 / (1 + (e / (r * 7)) ** 2))
                    h = int(_h(i, j, 3.) * len(cols)) % len(cols)
                    s0, s1, s2 = cols[h, 0] * k, cols[h, 1] * k, cols[h, 2] * k
            b = ground if p == 1 else wall
            for c_ in range(3):
                o = (b[c_] * (.45 + .55 * f) + line[c_] * g * f) * sh
                o += (s0 if c_ == 0 else s1 if c_ == 1 else s2) * (.35 + .65 * f) * (1 - .55 * g)
                a[y, x, c_] = o
            m[y, x] = WIREM if g > .4 else LAMPM if s0 + s1 + s2 > .35 else FXM


# ---------------------------------------------------------------- the town rolled up into a ball
@njit(**JIT_OPTS)
def k_globe(a, m, tex, cx, cy, R, M, metres, gain, amb, rim, halo, sea, mat, pr, pw, pa):
    """A map (from straight above) drawn on a ball. R: its radius in widths of the picture; the larger, the flatter. metres: how many points of the map go into one width of the picture where the ball is nearest. pr, pw, pa: a wave of light that runs over it: how far (points of the map), how wide, how strong."""
    H, W = m.shape
    th, tw = tex.shape[0], tex.shape[1]
    for y in range(H):
        for x in range(W):
            u, v = (x + .5 - cx * W) / (R * W), -(y + .5 - cy * H) / (R * W)
            r2 = u * u + v * v
            if r2 >= 1:
                if halo > 0:
                    e = (math.sqrt(r2) - 1) * R
                    k = halo * math.exp(-e * 9.)
                    if k > .004:
                        for c in range(3):
                            a[y, x, c] += rim[c] * k
                continue
            z = math.sqrt(1 - r2)
            qx, qy, qz = M[0, 0] * u + M[1, 0] * v + M[2, 0] * z, M[0, 1] * u + M[1, 1] * v + M[2, 1] * z, M[0, 2] * u + M[1, 2] * v + M[2, 2] * z
            s = math.sqrt(qx * qx + qy * qy)
            an = math.atan2(s, qz)
            d = an * R * metres / max(s, 1e-7)
            X, Y = tw * .5 + qx * d, th * .5 - qy * d
            iu, iv = math.floor(X / tw), math.floor(Y / th)
            X, Y = X - iu * tw, Y - iv * th
            if int(iu) & 1:
                X = tw - 1 - X
            if int(iv) & 1:
                Y = th - 1 - Y
            X, Y = max(0., min(tw - 1.001, X)), max(0., min(th - 1.001, Y))
            i, j = int(X), int(Y)
            fx, fy = X - i, Y - j
            l = (amb + (1 - amb) * z) * gain
            w = 0.
            if pa > 0:
                w = pa * math.exp(-((an * R * metres - pr) / pw) ** 2)
            f = (1 - z) ** 3
            for c in range(3):
                q = (tex[j, i, c] * (1 - fx) + tex[j, i + 1, c] * fx) * (1 - fy) + (tex[j + 1, i, c] * (1 - fx) + tex[j + 1, i + 1, c] * fx) * fy
                a[y, x, c] = q * l * (1 + 2.5 * w) + sea[c] * (.35 + .65 * z) + rim[c] * (f + w * .55)
            m[y, x] = mat


# ---------------------------------------------------------------- inside a doughnut of wire
@njit(**JIT_OPTS)
def k_torus(a, m, cam, R, r, na, nb, lw, pal, shift, t0, gain, fill, fall, pulse, pw):
    """From the inside of a tube that runs in a ring (R: the ring, r: the tube): na rings round it, nb lines along it. pulse: where (turns of the ring) a wave of light is; pw: its width."""
    H, W = m.shape
    foc = cam[12]
    ox, oy, oz = cam[0], cam[1], cam[2]
    for y in range(0, H, 2):
        for x in range(0, W, 2):
            dx, dy, dz = _ray(x + .5, y + .5, cam)
            t = 0.
            for _ in range(70):
                X, Y, Z = ox + dx * t, oy + dy * t, oz + dz * t
                e = math.sqrt(X * X + Z * Z) - R
                q = r - math.sqrt(e * e + Y * Y)
                if q < .0015 * (1 + t):
                    break
                t += q * .97
            X, Y, Z = ox + dx * t, oy + dy * t, oz + dz * t
            e = math.sqrt(X * X + Z * Z)
            A = math.atan2(Z, X) / 6.2831853
            B = math.atan2(Y, e - R) / 6.2831853
            nx, ny, nz = X / e * (e - R) / r, Y / r, Z / e * (e - R) / r
            c = max(.10, abs(dx * nx + dy * ny + dz * nz))
            p1 = 2 * t / foc
            pa, pb = p1 / c, p1 * 1.4
            ua, ub = A * na, B * nb
            la, lb = 6.2831853 * e / na, 6.2831853 * r / nb
            g = max(_cov((_fr(ua + .5) - .5) * la, lw, pa), _cov((_fr(ub + .5) - .5) * lb, lw, pb))
            ring = math.floor(ua + .5)
            f = math.exp(-t * fall)
            k = 1.
            if pulse > -9:
                w = A - pulse
                w -= math.floor(w + .5)
                k += 3.2 * math.exp(-(w / pw) ** 2)
            chk = (int(math.floor(ua)) + int(math.floor(ub))) & 1
            for c_ in range(3):
                h = _pal(pal, ring / na * 3 + shift, c_)
                o = h * (g + fill * (chk * .9 + .1)) * f * gain * k
                a[y, x, c_] = a[y + 1, x, c_] = a[y, x + 1, c_] = a[y + 1, x + 1, c_] = o
            q = WIREM if g > .35 else METAL
            m[y, x] = m[y + 1, x] = m[y, x + 1] = m[y + 1, x + 1] = q


# ---------------------------------------------------------------- the houses of the town, in a row
@njit(inline="always", fastmath=True)
def _house(u, v, k, no, cols, lamps, beat, px):
    """One house front. u: -1..1 across, v: 0 at the foot; both in half widths of the house. Returns r, g, b, what it is made of; below 0: nothing."""
    c = no % len(cols)
    tall = 1.05 + .45 * _h(no, 3., 1.)
    ridge = tall + .92
    au = abs(u)
    if v < 0:
        return 0., 0., 0., -1
    eave = tall + (1 - au) * .92                             # the roof line above this column
    if v > eave + .17 or au > 1.10:
        cx = .42 if _h(no, 5., 2.) > .5 else -.42            # a chimney
        if abs(u - cx) < .10 and v > tall and v < ridge + .16:
            return .55, .10, .05, WALL
        return 0., 0., 0., -1
    if v > eave - .02 or (au > .93 and v > tall - .10):        # turf on the roof
        g = .75 + .5 * _h(math.floor(u * 16), math.floor(v * 16), 9.)
        return .10 * g, .85 * g, .16 * g, GRASS
    if au > .93:
        return 0., 0., 0., -1
    r, g, b = cols[c, 0], cols[c, 1], cols[c, 2]
    q = .80 + .20 * _cov(_fr(v * 7.) - .5, .36, px * 7.)
    r, g, b = r * q, g * q, b * q
    two = tall > 1.25
    best, lit = 0, 0
    for j in range(3 if two else 2):
        wy = .42 + j * (.66 if two else .72)
        if j == (2 if two else 1):
            wy = tall + .22
        for i in range(2):
            wx = (-.46 if i == 0 else .46) if j < (2 if two else 1) else 0.
            if j == 0 and i == 1 and _h(no, 7., 1.) > .35:      # a door
                if abs(u - wx) < .19 and v < .74:
                    return .95, .72, .20, WALL
                continue
            hw, hh = .24, .22
            if abs(u - wx) < hw + .07 and abs(v - wy) < hh + .07:
                if abs(u - wx) < hw and abs(v - wy) < hh:
                    if min(abs(u - wx), abs(v - wy)) < .028:
                        return 1., .92, .80, WALL
                    h = int(_h(no * 3. + i, j, 11. + math.floor(beat)) * len(lamps)) % len(lamps)
                    return lamps[h, 0] * k, lamps[h, 1] * k, lamps[h, 2] * k, LAMPM
                return 1., .92, .80, WALL
    return r, g, b, WALL


@njit(**JIT_OPTS)
def k_houses(a, m, scroll, wide, y0, amp, wave, phase, amp2, wave2, phase2, hop, cols, lamps, glow, beat, lit, mirror, water):
    """The houses of the town ride a wave from the right to the left, as letters once did: every column of the picture has its own height. mirror: they stand over water that starts at this height (1: none)."""
    H, W = m.shape
    ym = mirror * H
    for x in range(W):
        off = y0 * H + amp * H * math.sin(x / W * wave + phase) + amp2 * H * math.sin(x / W * wave2 + phase2)
        s = (x + .5 - W * .5) / wide + scroll
        n = math.floor(s)
        u = (s - n - .5) * 2.18
        h = hop * abs(math.sin(math.pi * beat)) * H * (.4 + .6 * _h(n, 2., 6.)) if hop > 0 else 0.
        px = 2.18 / wide
        for y in range(H):
            yy = float(y) + .5
            dim = 1.
            if yy > ym:                                      # what lies below the water line is what stands above it, trembling
                e = yy - ym
                yy = ym - e * 1.0 + 3.2 * math.sin(e * .16 - phase * 3.) * min(1., e / 60.)
                dim = water * (1 - .55 * e / max(1., H - ym))
                if (int(y) >> 2) % 3 == 0:
                    dim *= .35
            v = (off - h - yy) / wide * 2.18
            r, g, b, q = _house(u, v, lit, n, cols, lamps, beat, px)
            if q < 0:
                continue
            a[y, x, 0], a[y, x, 1], a[y, x, 2] = r * glow * dim, g * glow * dim, b * glow * dim
            m[y, x] = q if dim >= 1 else WATERM


@njit(**JIT_OPTS)
def k_wheel(a, m, cx, cy, R, n, turn, tall, cols, lamps, glow, beat, lit, hop, earth, line):
    """The town as a little round world of its own: n houses all round it, and every one of them jumps in its turn."""
    H, W = m.shape
    X, Y, Rr = cx * W, cy * H, R * W
    wide = 6.2831853 * Rr / n
    px = 2.18 / wide
    for y in range(H):
        for x in range(W):
            u, v = x + .5 - X, Y - y - .5
            r = math.sqrt(u * u + v * v)
            if r > Rr + wide * 1.9:
                continue
            s = (math.atan2(u, v) / 6.2831853 + turn) * n
            k = math.floor(s)
            no = k - n * math.floor(k / n)
            h = hop[int(no)] * wide
            if r < Rr + h * .0:
                e = (Rr - r) / Rr
                g = _cov((_fr(e * 7.) - .5) / 7. * Rr, 1.1, 1.) + _cov((_fr(s * .5) - .5) * 2. * 6.2831853 * r / n, 1.1, 1.)
                f = math.exp(-e * 3.2)
                for c in range(3):
                    a[y, x, c] = earth[c] * (.25 + .75 * f) + line[c] * min(1., g) * f
                m[y, x] = WIREM if g > .4 else FXM
                continue
            R_, G_, B_, q = _house((s - k - .5) * 2.18 * (r / Rr), (r - Rr - h) / wide * 2.18 / tall, lit, no, cols, lamps, beat, px)
            if q < 0:
                continue
            a[y, x, 0], a[y, x, 1], a[y, x, 2] = R_ * glow, G_ * glow, B_ * glow
            m[y, x] = q


# ---------------------------------------------------------------- dots, lines
@njit(**JIT_OPTS)
def k_dots(a, m, q, add, mat):
    """Soft round lamps: x, y, radius (points of the picture), r, g, b. add: 1 light on light, 0 the later ones cover the earlier ones."""
    H, W = m.shape
    for k in range(len(q)):
        x0, y0, r = q[k, 0], q[k, 1], q[k, 2]
        if r <= 0 or x0 < -r * 2 or y0 < -r * 2 or x0 > W + r * 2 or y0 > H + r * 2:
            continue
        R = r + 1.
        for y in range(max(0, int(y0 - R)), min(H - 1, int(y0 + R)) + 1):
            for x in range(max(0, int(x0 - R)), min(W - 1, int(x0 + R)) + 1):
                d = math.sqrt((x + .5 - x0) ** 2 + (y + .5 - y0) ** 2)
                e = _sat(r - d + .5)
                if e <= 0:
                    continue
                g = .55 + .65 * _sat(1 - d / r)
                for c in range(3):
                    if add > 0:
                        a[y, x, c] += q[k, 3 + c] * e * g
                    else:
                        a[y, x, c] += (q[k, 3 + c] * g - a[y, x, c]) * e
                if e > .5:
                    m[y, x] = mat


@njit(**JIT_OPTS)
def k_lines(a, m, q, mat):
    """Lines of light: x0, y0, x1, y1, width, r, g, b (points of the picture). The brighter one wins where two cross."""
    H, W = m.shape
    for k in range(len(q)):
        x0, y0, x1, y1, w = q[k, 0], q[k, 1], q[k, 2], q[k, 3], q[k, 4]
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
                if e <= 0:
                    continue
                for c in range(3):
                    p = q[k, 5 + c] * e
                    if p > a[y, x, c]:
                        a[y, x, c] = p
                if e > .4:
                    m[y, x] = mat


@njit(**JIT_OPTS)
def k_rays(a, m, cx, cy, turn, n, cols, dark, pulse):
    """Broad rays that turn round a point, black between them, with light running outwards along them."""
    H, W = m.shape
    nc = len(cols)
    for y in range(H):
        for x in range(W):
            u, v = (x + .5 - cx * W) / W, (y + .5 - cy * H) / W
            r = math.sqrt(u * u + v * v) + 1e-5
            s = (math.atan2(u, -v) / 6.2831853 + turn) * n
            k = math.floor(s)
            e = _cov(_fr(s) - .5, .25, n / (6.2831853 * r * W))
            j = int(k) % nc
            g = e * (.30 + .70 * _ss(0., .75, r)) * (1 - .55 * _fr(r * 1.6 - pulse))
            for c in range(3):
                a[y, x, c] = cols[j, c] * g + dark * cols[(j + 1) % nc, c]
            m[y, x] = FXM


@njit(**JIT_OPTS)
def k_hoops(a, m, cx, cy, n, step_, t, turn, inward, cols, lamps, glow, beat, lit, far, hop):
    """A tunnel whose walls are the town: ring behind ring of houses, every ring `step_` times as large as the one behind it. t: how many rings have gone by. inward: the houses stand on the wall with their roofs to the middle."""
    H, W = m.shape
    ls = math.log(step_)
    X, Y = cx * W, cy * H
    for y in range(H):
        for x in range(W):
            u, v = x + .5 - X, Y - y - .5
            r = math.sqrt(u * u + v * v) / W + 1e-6
            q = math.log(r / .5) / ls - t
            k = math.floor(q)
            f = q - k                                        # 0 at the inner rim of the ring, 1 at the outer
            r0 = .5 * math.exp((k + t) * ls)
            side = 1. if int(k) & 1 else -1.
            s = (math.atan2(u, v) / 6.2831853 + turn * side + .13 * k) * n
            i = math.floor(s)
            no = i - n * math.floor(i / n) + 5 * k
            if inward > 0:
                foot = r0 * step_
                wide = 6.2831853 * foot / n
                h = (foot - r) / wide
                uu = (s - i - .5) * 2.18 * (r / foot)
            else:
                foot = r0
                wide = 6.2831853 * foot / n
                h = (r - foot) / wide
                uu = (s - i - .5) * 2.18 * (r / foot)
            jump = hop * abs(math.sin(math.pi * (beat + .5 * (int(i) & 1))))
            R_, G_, B_, w = _house(uu, (h - jump) * 2.18, lit, no, cols, lamps, beat, 2.18 / (wide * W))
            if w < 0:
                continue
            d = _sat((r0 - far) / .22)
            e = glow * (d * d * .92 + .08 * d)
            a[y, x, 0], a[y, x, 1], a[y, x, 2] = R_ * e, G_ * e, B_ * e
            m[y, x] = w


@njit(inline="always", fastmath=True)
def _hi(a, b, c):
    """A number from three whole numbers, always the same one."""
    h = (int(a) * 374761393 + int(b) * 668265263 + int(c) * 2147483647) & 0xffffffff
    h = ((h ^ (h >> 13)) * 1274126177) & 0xffffffff
    return ((h ^ (h >> 16)) & 0xffff) / 65536.


@njit(**JIT_OPTS)
def k_rain(a, m, t, col, head, gain, speed, cw, ch, dens, tail, over, stop):
    """Rain of signs. over: 0 only where nothing is, 1 also in front of things (they get darker behind it). stop: 0..1, how many columns have run dry."""
    H, W = m.shape
    nx, ny = W // cw, H // ch
    sx, sy = max(1, cw // 3), max(1, ch // 5)
    for i in range(nx):
        for k in range(3):
            if _hi(i, k, 1) > dens:
                continue
            if stop > 0 and _hi(i, k, 21) < stop:
                continue
            v = speed * (.55 + .9 * _hi(i, k, 2))
            ln = tail * (.5 + 1.1 * _hi(i, k, 3))
            per = ny + ln + 6
            p = (t * v + _hi(i, k, 4) * 400) % per
            hd = int(p)
            for j in range(max(0, int(hd - ln)), min(ny - 1, hd) + 1):
                e = (1 - (hd - j) / ln) ** 1.6 * gain
                sg = int(_hi(i, j, 9) * 997) + (int(t * 7) if _hi(i, j, 10) < .25 else 0)
                for y in range(ch):
                    by = y // sy
                    if by > 4:
                        continue
                    for x in range(cw):
                        bx = x // sx
                        if bx > 2:
                            continue
                        if _hi(sg, by * 3 + bx, 5) > (.45 if by == 0 or by == 4 else .62):
                            continue
                        Y, X = j * ch + y, i * cw + x
                        l = max(a[Y, X, 0], a[Y, X, 1], a[Y, X, 2])
                        w = 1. if over > 0 else 1 - _sat(l * 9. - .1)
                        if w <= 0:
                            continue
                        for c in range(3):
                            q = (head[c] * 1.4 * gain if j == hd else col[c] * e) * w
                            a[Y, X, c] = max(a[Y, X, c], q)
                        if w > .5:
                            m[Y, X] = FXM


@njit(**JIT_OPTS)
def k_gates(a, m, z, a2, m2, cam, G, C, base, t0, lw, glow):
    """Two worlds in one picture. G: gates of light, each x y z (middle), nx ny nz (the way through), radius. Whoever looks through a gate sees the other world: every gate the ray goes through before it meets something turns the one into the other. C: their colours."""
    H, W = m.shape
    foc, n = cam[12], len(G)
    ox, oy, oz = cam[0], cam[1], cam[2]
    for y in range(H):
        for x in range(W):
            dx, dy, dz = _ray(x, y, cam)
            d = z[y, x]
            k = base
            best, br, bi, ang = 1e9, 0., -1, 0.
            for j in range(n):
                c = dx * G[j, 3] + dy * G[j, 4] + dz * G[j, 5]
                if abs(c) < 1e-5:
                    continue
                t = ((G[j, 0] - ox) * G[j, 3] + (G[j, 1] - oy) * G[j, 4] + (G[j, 2] - oz) * G[j, 5]) / c
                if t <= 0.01 or t > d:
                    continue
                qx, qy, qz = ox + dx * t - G[j, 0], oy + dy * t - G[j, 1], oz + dz * t - G[j, 2]
                e = math.sqrt(qx * qx + qy * qy + qz * qz)
                r = G[j, 6]
                if e < r:
                    k += 1
                px = t / foc / max(abs(c), .3)
                w = max(lw * r, px * 1.6)
                if abs(e - r) < w * 5 and t < best:
                    g = _cov(e - r, w, px) + .30 * math.exp(-((e - r) / (w * 2.2)) ** 2)
                    if g > .02:
                        best, br, bi = t, g, j
                        ang = math.atan2(qy, qx * G[j, 5] - qz * G[j, 3])
            if k & 1:
                a[y, x, 0], a[y, x, 1], a[y, x, 2] = a2[y, x, 0], a2[y, x, 1], a2[y, x, 2]
                m[y, x] = m2[y, x]
            if bi >= 0:
                q = br * glow * (.55 + .75 * _ss(-.2, .5, math.sin(ang * 14. - t0 * (1. if bi & 1 else -1.))))
                u = 1 - min(1., br)
                for c_ in range(3):
                    a[y, x, c_] = a[y, x, c_] * u + C[bi % len(C), c_] * q
                if br > .4:
                    m[y, x] = LAMPM


@njit(**JIT_OPTS)
def k_meter(a, m, wide, foot, lev, tall, line, lw, cols, lamps, glow, fill, beat, mirror, water, phase, skin, slide, bright):
    """A row of houses as an equaliser: lev: how many of its floors every house has lit (it stretches with them). skin: 0 only its lines, 1 painted. foot, mirror: heights in the picture (0..1); wide: points of the picture for one house."""
    H, W = m.shape
    yf, ym, n = foot * H, mirror * H, len(lev)
    hw = wide * .44
    for x in range(W):
        s = (x + .5 - W * .5 + slide) / wide + n * .5
        i = int(math.floor(s))
        no = i % n
        u = (s - i - .5) * wide                              # points from the middle of the house
        au = abs(u)
        L_ = lev[no]
        ht = bright[no]                                       # how brightly this house shines
        fl = tall                                            # one floor, points
        N = max(1., math.floor(L_))
        body = max(1.35, L_) * fl
        for y in range(H):
            yy, dim = y + .5, 1.
            if yy > ym:
                e = yy - ym
                yy = ym - e * 1.05 + 3. * math.sin(e * .15 - phase) * min(1., e / 50.)
                dim = water * (1 - .75 * e / max(1., H - ym))
                if (int(y) >> 2) % 3 == 0:
                    dim *= .3
            v = yf - yy
            if v < -1:
                continue
            roof = hw * .95
            eave = body + (1 - au / (hw + 6)) * roof
            if v > eave + lw or au > hw + 8:
                continue
            g = 0.
            r_, g_, b_ = 0., 0., 0.
            mat = 0
            # the lines: walls, floor, eaves, roof
            nx = roof / math.sqrt(roof * roof + (hw + 6) ** 2)
            g = max(g, _cov((v - eave) * (hw + 6) / math.sqrt(roof * roof + (hw + 6) ** 2), lw * .6, 1.) if v > body - lw else 0.)
            if au <= hw + lw and v <= body + lw:
                g = max(g, _cov(au - hw, lw * .5, 1.))
                g = max(g, _cov(v, lw * .5, 1.) if v < fl else 0.)
            if au <= hw + 6:
                g = max(g, _cov(v - body, lw * .5, 1.))
            c = no % len(cols)
            if v < eave and (v >= body or au < hw):
                if skin > 0:
                    if v >= body:
                        r_, g_, b_, mat = .04 * skin, .62 * skin, .10 * skin, GRASS
                    else:
                        r_, g_, b_, mat = cols[c, 0] * skin * .62, cols[c, 1] * skin * .62, cols[c, 2] * skin * .62, WALL
                # windows, floor by floor
                if v < body:
                    k = math.floor(v / fl)
                    f = v - k * fl
                    top = body - k * fl
                    wh = fl * .27
                    q = abs(abs(u) - hw * .46)
                    if top > fl * .82:
                        e1, e2 = q - hw * .25, abs(f - fl * .54) - wh
                        ed = max(e1, e2)
                        on = 1. if k < L_ - .35 else .0
                        h = int(_hi(no * 7 + (1 if u > 0 else 0), k, 3) * len(lamps)) % len(lamps)
                        if ed < 0 and min(q, abs(f - fl * .54)) > lw * .35:
                            hot = fill * (.35 + .65 * on) * (1.6 if k == N - 1 else 1.)
                            r_, g_, b_, mat = lamps[h, 0] * hot, lamps[h, 1] * hot, lamps[h, 2] * hot, LAMPM
                        g = max(g, _cov(ed, lw * .4, 1.) * .8)
                else:
                    q = math.sqrt(u * u + (v - body - roof * .36) ** 2)
                    g = max(g, _cov(q - hw * .20, lw * .4, 1.) * .8)
                    if q < hw * .20:
                        r_, g_, b_, mat = lamps[0, 0] * fill, lamps[0, 1] * fill, lamps[0, 2] * fill, LAMPM
            for c_ in range(3):
                o = (r_ if c_ == 0 else g_ if c_ == 1 else b_) * ht
                o = o * (1 - min(1., g)) + line[c_] * g * glow * (.45 + .55 * ht)
                if o > 0:
                    a[y, x, c_] = a[y, x, c_] * (1 - min(1., g + (1. if mat else 0.))) + o * dim
            if g > .4:
                m[y, x] = WIREM if skin < .5 else WALL
            elif mat:
                m[y, x] = mat if dim >= 1 else WATERM


@njit(**JIT_OPTS)
def k_vivid(a, sat, cool, top):
    """No grey: colours get stronger, what has none gets `cool`, and what is too bright keeps its colour. top: how bright a point may be."""
    H, W = a.shape[0], a.shape[1]
    for y in range(H):
        for x in range(W):
            r, g, b = a[y, x, 0], a[y, x, 1], a[y, x, 2]
            mx, mn = max(r, g, b), min(r, g, b)
            if mx < 1e-4:
                continue
            l = .30 * r + .55 * g + .15 * b
            w = 1 - _ss(.18, .52, (mx - mn) / mx)
            r, g, b = max(0., l + (r - l) * sat), max(0., l + (g - l) * sat), max(0., l + (b - l) * sat)
            if w > 0:
                k = min(mx, 1.2)
                r, g, b = r * (1 - w) + cool[0] * k * w, g * (1 - w) + cool[1] * k * w, b * (1 - w) + cool[2] * k * w
            q = max(r, g, b)
            if q > top:
                e = (top + .35 * (1 - math.exp(-(q - top)))) / q
                r, g, b = r * e, g * e, b * e
            a[y, x, 0], a[y, x, 1], a[y, x, 2] = r, g, b


@njit(**JIT_OPTS)
def k_scan(a, m, a2, m2, y0, slope, col, w, glow, flip):
    """A sheet of light goes through the picture; above it one sees one world, below it the other. y0: where it is in the middle (points), slope: how much it is tilted. flip: 1 the other way round."""
    H, W = m.shape
    for x in range(W):
        yl = y0 + (x + .5 - W * .5) * slope
        for y in range(H):
            d = y + .5 - yl
            if (d < 0) == (flip < .5):
                a[y, x, 0], a[y, x, 1], a[y, x, 2] = a2[y, x, 0], a2[y, x, 1], a2[y, x, 2]
                m[y, x] = m2[y, x]
            e = abs(d) / w
            if e < 9:
                g = _sat((1 - e) * w + .5) + .45 * math.exp(-e * .55)
                u = 1 - min(1., g)
                for c in range(3):
                    a[y, x, c] = a[y, x, c] * u + col[c] * g * glow
                if g > .5:
                    m[y, x] = LAMPM


@njit(**JIT_OPTS)
def k_disc(a, m, cx, cy, R, ground, cols, n, turn):
    """A round plate with rays on it, over what is there."""
    H, W = m.shape
    X, Y, Rr = cx * W, cy * H, R * W
    for y in range(max(0, int(Y - Rr)), min(H - 1, int(Y + Rr)) + 1):
        for x in range(max(0, int(X - Rr)), min(W - 1, int(X + Rr)) + 1):
            u, v = x + .5 - X, y + .5 - Y
            r = math.sqrt(u * u + v * v)
            e = _sat(Rr - r + .5)
            if e <= 0:
                continue
            s = (math.atan2(u, -v) / 6.2831853 + turn) * n
            g = _cov(_fr(s) - .5, .25, n / (6.2831853 * max(1., r)))
            j = int(math.floor(s)) % len(cols)
            f = .35 + .65 * r / Rr
            for c in range(3):
                a[y, x, c] += (ground[c] + cols[j, c] * g * f - a[y, x, c]) * e
            if e > .5:
                m[y, x] = FXM


@njit(**JIT_OPTS)
def k_mono(a, m, col, gain):
    """The same picture as the machine sees it: only its edges, in one colour."""
    H, W = m.shape
    l = np.zeros((H, W), np.float32)
    for y in range(H):
        for x in range(W):
            l[y, x] = min(1.4, max(a[y, x, 0], a[y, x, 1], a[y, x, 2]))
    for y in range(H):
        y0, y1 = max(0, y - 2), min(H - 1, y + 2)
        for x in range(W):
            x0, x1 = max(0, x - 2), min(W - 1, x + 2)
            e = abs(l[y, x1] - l[y, x0]) + abs(l[y1, x] - l[y0, x])
            v = gain * _ss(.18, .75, e) + .05 * l[y, x]
            a[y, x, 0], a[y, x, 1], a[y, x, 2] = col[0] * v, col[1] * v, col[2] * v
            if v > .2:
                m[y, x] = WIREM
