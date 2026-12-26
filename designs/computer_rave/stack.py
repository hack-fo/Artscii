"""Houses that are loudspeakers, the wet quay before them, the giant speaker the harbour turns into, and the people who dance on all of it.

Everything stands in the room of the set: u to the right along the wall, y up, w from the wall towards the people (metres). The picture is made by following every ray (270 x 480) to the first thing it
meets, and painted into the page the letters are set from, over the real town and only where nothing of the town stands in front."""
import math

import numpy as np
from numba import njit

from .kernels import JIT_OPTS

PI, TAU = math.pi, 2 * math.pi
IN = dict(inline="always", fastmath=True, error_model="numpy")
W, H = 270, 480
NH = 44                                                      # the numbers of a house, see row()
CAP, PAPER, RUB = .28, .80, .95                              # where cap, paper and rubber of a membrane end (0 middle, 1 rim)
ROCK, WATER, WALL, ROOF, LAMP, METAL, FOLK, FX, WIRE = 2, 4, 5, 6, 7, 8, 9, 11, 12


@njit(**IN)
def _sat(x):
    return 0. if x < 0. else 1. if x > 1. else x


@njit(**IN)
def _ss(a, b, x):
    t = (x - a) / (b - a)
    t = 0. if t < 0. else 1. if t > 1. else t
    return t * t * (3 - 2 * t)


@njit(**IN)
def _h(a, b, c):
    v = math.sin(a * 12.9898 + b * 78.233 + c * 37.719) * 43758.5453
    return v - math.floor(v)


@njit(**IN)
def _dir(x, y, cam):
    """Where a point of the page looks to (an ordinary lens)."""
    a, b = (x + .5 - cam[14]) / cam[12], (cam[15] - y - .5) / cam[12]
    i = 1. / math.sqrt(1 + a * a + b * b)
    return (a * cam[3] + b * cam[6] + cam[9]) * i, (a * cam[4] + b * cam[7] + cam[10]) * i, (a * cam[5] + b * cam[8] + cam[11]) * i


@njit(**IN)
def _prof(x, disp, amp, ph):
    """How deep a membrane lies at x (0 middle, 1 rim), in radii. disp: how far it is pushed out; amp, ph: waves on it."""
    if x >= RUB:
        return 0.
    if x >= PAPER:
        q = (x - PAPER) / (RUB - PAPER)
        return -disp * (1 - q) - .055 * math.sin(PI * q)
    w = amp * math.sin(x * 24. - ph) * min(1., (PAPER - x) * 8)
    if x >= CAP:
        return (PAPER - x) * .62 - disp + w
    q = x / CAP
    return .3224 - disp + w - .17 * math.sqrt(max(0., 1 - q * q))


@njit(**IN)
def _speaker(ox, oy, oz, dx, dy, dz, R, disp, amp, ph):
    """A ray against a membrane round the origin that looks along +z. -> way to it (or -1), how far out (0..1), X, Y in radii"""
    if dz > -1e-3:
        return -1., 0., 0., 0.
    prot = max(0., disp - .12) + .08 + abs(amp)
    deep = .36 + max(0., -disp) + abs(amp)
    ta, tb = max(.01, (prot * R - oz) / dz), (-deep * R - oz) / dz
    n = 20
    dt = (tb - ta) / n
    lo = ta
    for k in range(1, n + 1):
        t = ta + dt * k
        X, Y, Z = (ox + dx * t) / R, (oy + dy * t) / R, (oz + dz * t) / R
        r = math.sqrt(X * X + Y * Y)
        if r >= 1.:
            if Z < 0:
                return -1., 0., 0., 0.
            lo = t
            continue
        if -Z >= _prof(r, disp, amp, ph):
            hi = t
            for _ in range(5):
                t = .5 * (lo + hi)
                X, Y, Z = (ox + dx * t) / R, (oy + dy * t) / R, (oz + dz * t) / R
                r = math.sqrt(X * X + Y * Y)
                if r < 1. and -Z >= _prof(r, disp, amp, ph):
                    hi = t
                else:
                    lo = t
            X, Y = (ox + dx * hi) / R, (oy + dy * hi) / R
            return hi, min(1., math.sqrt(X * X + Y * Y)), X, Y
        lo = t
    return -1., 0., 0., 0.


@njit(**JIT_OPTS)
def _hit(ox, oy, oz, dx, dy, dz, tmax, HS):
    """The first house a ray meets. -> way, which, part (0 1 sides, 2 floor, 3 4 roof, 5 front, 6 back, 7 woofer, 8 tweeter), two places on it, how far out on the membrane"""
    best, wi, wp, wu, wv, wr = tmax, -1, 0, 0., 0., 0.
    for i in range(len(HS)):
        q = HS[i]
        if q[28] <= 0.:
            continue
        a, h, d, rh = q[12], q[13], q[14], q[15]
        px, py, pz = ox - q[0], oy - q[1], oz - q[2]
        # the ball round it
        m = .5 * (h + rh)
        cx, cy, cz = q[6] * m - px, q[7] * m - py, q[8] * m - pz
        s = cx * dx + cy * dy + cz * dz
        R2 = a * a + d * d + m * m + 9.
        if cx * cx + cy * cy + cz * cz - s * s > R2 * 1.1 or s < -math.sqrt(R2) * 1.1 or s - math.sqrt(R2) * 1.1 > best:
            continue
        x0, y0, z0 = px * q[3] + py * q[4] + pz * q[5], px * q[6] + py * q[7] + pz * q[8], px * q[9] + py * q[10] + pz * q[11]
        ex, ey, ez = dx * q[3] + dy * q[4] + dz * q[5], dx * q[6] + dy * q[7] + dz * q[8], dx * q[9] + dy * q[10] + dz * q[11]
        t0, t1, f = -1e9, 1e9, -1
        L = math.sqrt(rh * rh + a * a)
        for k in range(7):
            if k == 0:
                den, dist = ex, a - x0
            elif k == 1:
                den, dist = -ex, a + x0
            elif k == 2:
                den, dist = -ey, y0
            elif k == 3:
                den, dist = (rh * ex + a * ey) / L, (a * (h + rh) - rh * x0 - a * y0) / L
            elif k == 4:
                den, dist = (-rh * ex + a * ey) / L, (a * (h + rh) + rh * x0 - a * y0) / L
            elif k == 5:
                den, dist = ez, d - z0
            else:
                den, dist = -ez, d + z0
            if den < -1e-7:
                t = dist / den
                if t > t0:
                    t0, f = t, k
            elif den > 1e-7:
                t1 = min(t1, dist / den)
            elif dist < 0:
                t1 = -1e9
        inside = t0 < t1 and t1 > 0
        # the membranes: they may stand out of the wall
        if ez < 0:
            for k in range(2):
                R = q[19] if k == 0 else q[25]
                if R <= 0:
                    continue
                yc, dp = (q[20], q[21]) if k == 0 else (q[26], q[27])
                am, ph = (q[22], q[23]) if k == 0 else (0., 0.)
                t = (d - z0) / ez
                X, Y = x0 + ex * t, y0 + ey * t - yc
                if t > 0 and X * X + Y * Y < 3.2 * R * R:
                    t, r, X, Y = _speaker(x0, y0 - yc, z0 - d, ex, ey, ez, R, dp, am, ph)
                    if 0 < t < best:
                        best, wi, wp, wu, wv, wr = t, i, 7 + k, X, Y, r
                        inside = False
                    elif t > 0:
                        inside = False
        if inside and 0 < t0 < best:
            x, y, z = x0 + ex * t0, y0 + ey * t0, z0 + ez * t0
            best, wi, wp, wr = t0, i, f, 0.
            if f == 5 or f == 6:
                wu, wv = x, y
            elif f == 3 or f == 4:
                wu, wv = z, (1 - abs(x) / a) * L
            elif f == 2:
                wu, wv = x, z
            else:
                wu, wv = z, y
    return best, wi, wp, wu, wv, wr


@njit(**IN)
def _line(e, w, px):
    """A line w wide, e away from its middle, on a screen whose points are px wide."""
    w = max(w, .75 * px)
    return 1 - _ss(w * .55, w * .55 + px, abs(e))


@njit(**JIT_OPTS)
def _paint(q, part, u, v, r, dx, dy, dz, t, px, P):
    """What one sees there. P: 0 wire, 1 stage light 0..1, 2 moment (bars). -> red, green, blue, material"""
    a, h, d, rh, seed = q[12], q[13], q[14], q[15], q[34]
    wire, lit = P[0] > .5, P[1]
    done = q[28]
    ex, ey, ez = dx * q[3] + dy * q[4] + dz * q[5], dx * q[6] + dy * q[7] + dz * q[8], dx * q[9] + dy * q[10] + dz * q[11]
    if part >= 7:
        R = q[19] if part == 7 else q[25]
        dp, am, ph = (q[21], q[22], q[23]) if part == 7 else (q[27], 0., 0.)
        e = .012
        s = (_prof(min(1., r + e), dp, am, ph) - _prof(max(0., r - e), dp, am, ph)) / (2 * e)
        i = 1 / math.sqrt(1 + s * s)
        c = 1 / max(r, 1e-3)
        nx, ny, nz = s * u * c * i, s * v * c * i, i
        p = px / R
        ang = math.atan2(u, v)
        if wire:
            fine, mid = 1 - _ss(.011, .017, p), 1 - _ss(.020, .034, p)
            k = max(_line(r - .97, .016, p), mid * _line(r - .905, .010, p), (.35 + .55 * mid) * _line(r - PAPER, .010, p), _line(r - CAP, .012, p))
            k = max(k, fine * .62 * max(_line(r - .665, .006, p), _line(r - .535, .006, p), _line(r - .405, .006, p), _line(r - .14, .006, p)))
            if CAP < r < PAPER:
                z = ang / TAU * 16
                k = max(k, fine * .58 * _line((z - math.floor(z + .5)) * TAU / 16 * r, .006, p))
                k += .9 * max(0., math.sin(r * 24. - ph)) ** 4 * min(1., am * 16)
            g = q[35] * (.55 * math.exp(-((r - PAPER) / .10) ** 2) + .25 * (r < PAPER))
            k = k * (.75 + .5 * q[35]) + .55 * g
            if r < CAP:
                k = max(k, (.20 + .80 * q[35]) * (1 - .55 * (r / CAP) ** 2))
            if done < 1 and (ang / TAU) % 1. > done * 1.35 - .35 * r:
                k = 0.
            return .10 * k, 1.05 * k, .70 * k, WIRE
        # colour: light from in front and above; the membrane shines from its rim
        dif = max(0., .30 * nx + .55 * ny + .78 * nz)
        rx, ry, rz = ex - 2 * (ex * nx + ey * ny + ez * nz) * nx, ey - 2 * (ex * nx + ey * ny + ez * nz) * ny, ez - 2 * (ex * nx + ey * ny + ez * nz) * nz
        sp = max(0., .28 * rx + .62 * ry + .73 * rz)
        sp = sp * sp
        sp = sp * sp
        sp = sp * sp
        gl = q[35]
        if r > RUB:
            z = ang / TAU * 8
            k = .55 + .45 * dif + .9 * gl
            if abs(z - math.floor(z) - .5) < .06:
                k = .15
            return q[30] * k, q[31] * k, q[32] * k, LAMP
        if r > PAPER:
            k = .05 + .85 * sp + .18 * gl
            return .30 * k + q[36] * k * .5, .22 * k + q[37] * k * .5, .55 * k + q[38] * k * .5, METAL
        if r > CAP:
            z = (r - CAP) / .065
            rib = _line((z - math.floor(z + .5)) * .065, .010, p)
            ao = 1 - .55 * _sat((_prof(r, 0., 0., 0.)) / .33)
            rib *= 1 - _ss(.016, .030, p)
            k = (.14 + .55 * dif) * ao * (.55 + .45 * lit + .5 * gl) + .30 * rib * (.4 + gl) + .55 * gl * math.exp(-((r - PAPER) / .10) ** 2) + .5 * sp * ao
            z = max(0., math.sin(r * 24. - ph)) ** 4 * min(1., am * 16)
            return q[36] * k + q[30] * z, q[37] * k + q[31] * z, q[38] * k + q[32] * z, WALL
        k = .22 + .62 * dif + .35 * gl
        z = 1.1 * sp
        return q[39] * k + z, q[40] * k + z, q[41] * k + z, METAL
    # the wood: edges, boards, windows
    L = math.sqrt(rh * rh + a * a)
    if part == 5 or part == 6:
        roofed = (a * (h + rh) - rh * abs(u) - a * v) / L
        e = min(a - abs(u), roofed, v)
    elif part == 3 or part == 4:
        e = min(d - abs(u), v, L - v)
    elif part == 2:
        e = min(a - abs(u), d - abs(v))
    else:
        e = min(d - abs(u), v, h - v)
    edge = _line(e, .55, px)
    win, frame = 0., 0.
    if part == 5:                                             # two columns of windows: the level meters
        n = 7
        y = (v / h - .06) / .88 * n
        x = (abs(u) / a - .755) / .185
        if 0 <= x < 1 and 0 <= y < n:
            j = math.floor(y)
            fy = y - j
            if .10 < x < .90 and .16 < fy < .84:
                win = 1. if j < q[33] * n + .001 else -1.
            if wire:
                g = min(min(x - .10, .90 - x) * .185 * a, min(fy - .16, .84 - fy) * .88 * h / n)
                frame = _line(g, .20, px)
    elif part < 2 or part == 6:                               # the long walls: a whole wall of them
        w_ = d if part < 2 else a
        m, n = 6, 5
        x, y = (u / w_ * .5 + .5) * m, (v / h - .08) / .84 * n
        if 0 <= x < m and 0 <= y < n:
            j, k_ = math.floor(y), math.floor(x)
            fx, fy = x - k_, y - j
            if .22 < fx < .78 and .20 < fy < .80:
                lev = q[33] * (.45 + .75 * _h(k_, seed, math.floor(P[2] * 8)))
                win = 1. if j < lev * n else -1.
            if wire:
                g = min(min(fx - .22, .78 - fx) * 2 * w_ / m, min(fy - .20, .80 - fy) * .84 * h / n)
                frame = _line(g, .18, px)
    if wire:
        k = edge * (.95 + .5 * q[29])
        z = 1 - _ss(.09, .20, px)                             # windows are drawn one by one only where they are big enough
        if win > 0:
            k = max(k, .85 * z)
        if z < 1 and (part < 2 or part >= 5) and v < q[33] * h and (part != 5 or abs(u) > .75 * a):
            k = max(k, .22 * (1 - z))
        k = max(k, .55 * frame * z)
        if part == 5 or part < 2 or part == 6:
            z = u / 3.2
            k = max(k, .16 * _line((z - math.floor(z + .5)) * 3.2, .10, px))
        elif part == 3 or part == 4:
            z = v / 4.5
            k = max(k, .20 * _line((z - math.floor(z + .5)) * 4.5, .10, px))
        if done < 1 and (v / (h + rh)) > done * 1.5:
            k = 0.
        return .10 * k, 1.05 * k, .70 * k, WIRE
    if part == 5:
        f = .80
    elif part < 2:
        f = .42
    elif part == 6:
        f = .30
    else:
        f = .5
    f *= .45 + .75 * lit
    if part == 3 or part == 4:                                # turf, and the light along the ridge
        z = .55 + .75 * _h(math.floor(u * .8), math.floor(v * .8), seed)
        k = f * z
        g = q[29] * (math.exp(-(L - v) / 1.2) + .14 * math.exp(-(L - v) / 5.))
        k_ = .35 * edge * q[29]
        return .05 * k + q[30] * (g + k_), .30 * k + q[31] * (g + k_), .13 * k + q[32] * (g + k_), LAMP if g > .35 else ROOF
    z = u / 3.2
    j = math.floor(z)
    k = f * (.72 + .45 * _h(j, seed, part)) * (1 - .55 * _line((z - math.floor(z + .5)) * 3.2, .16, px))
    k *= .55 + .45 * _ss(0., .35 * h, v)
    R_, G_, B_ = q[16] * k, q[17] * k, q[18] * k
    mat = WALL
    if win > 0:
        g = .85 + .45 * lit
        R_, G_, B_, mat = 1.0 * g, .70 * g, .20 * g, LAMP
    elif win < 0:
        R_, G_, B_ = .030, .012, .055
    if part == 5 and rh > 0:                                  # bars of light along the gable
        g = q[29] * (edge + .16 * math.exp(-e / 1.1))
        R_, G_, B_ = R_ + q[30] * g, G_ + q[31] * g, B_ + q[32] * g
        if edge * q[29] > .5:
            mat = LAMP
    else:
        g = .45 * edge * q[29]
        R_, G_, B_ = R_ + q[30] * g, G_ + q[31] * g, B_ + q[32] * g
    return R_, G_, B_, mat


@njit(**IN)
def _rings(x, z, RG):
    """Rings that run over the ground. -> light of three colours and how much the ground tilts outwards there"""
    r_, g_, b_, tu, tw = 0., 0., 0., 0., 0.
    for k in range(len(RG)):
        g = RG[k]
        if g[4] <= 0.:
            continue
        ax, az = x - g[0], z - g[1]
        d = math.sqrt(ax * ax + az * az)
        e = (d - g[2]) / g[3]
        if abs(e) < 3.2:
            q = math.exp(-e * e) * g[4]
            r_, g_, b_ = r_ + g[5] * q, g_ + g[6] * q, b_ + g[7] * q
            i = -2 * e * q * g[8] / max(d, 1.)
            tu, tw = tu + ax * i, tw + az * i
    return r_, g_, b_, tu, tw


@njit(**JIT_OPTS)
def scene(C, M, Z, cam, HS, RG, P):
    """The wall of houses on its quay. RG: rings (u, w, radius, breadth, gain, r, g, b, how high). P: 0 wire, 1 stage light, 2 bars, 3 is there a quay, 4 5 6 its middle and radius, 7 mirror, 8 mist per
    metre, 9 10 11 its colour, 12 how bright the houses, 13 grid of the quay, 14 how much of the town stays behind"""
    foc = cam[12] * .5
    ox, oy, oz = cam[0], cam[1], cam[2]
    wire = P[0] > .5
    for yy in range(H):
        for xx in range(W):
            dx, dy, dz = _dir(2 * xx + .5, 2 * yy + .5, cam)
            far = Z[2 * yy, 2 * xx]
            t, i, part, u, v, r = _hit(ox, oy, oz, dx, dy, dz, far, HS)
            gr, tf = 0., 1e9
            if P[3] > 0 and dy < -1e-4:
                tf = -oy / dy
                if 0 < tf < min(t, far + 3.):
                    gx, gz = ox + dx * tf, oz + dz * tf
                    d = math.sqrt((gx - P[4]) ** 2 + (gz - P[5]) ** 2)
                    gr = P[3] * (1 - _ss(P[6] * .72, P[6], d))
            if i < 0 and gr <= 0:
                if P[14] < 1:
                    for a in range(2):
                        for b in range(2):
                            for c in range(3):
                                C[2 * yy + a, 2 * xx + b, c] *= P[14]
                continue
            if gr > 0:                                       # the wet quay
                l0, l1, l2, tu, tw = _rings(gx, gz, RG)
                t2 = 0.
                R_, G_, B_ = 0., 0., 0.
                if P[7] > 0:
                    w0 = .010 * math.sin(gx * .9 + P[2] * 9) + .012 * math.sin(gz * 1.3 - P[2] * 11 + gx * .4)
                    ax, ay, az = dx + tu + w0, -dy, dz + tw + w0
                    k = 1 / math.sqrt(ax * ax + ay * ay + az * az)
                    ax, ay, az = ax * k, ay * k, az * k
                    t2, j, p2, u2, v2, r2 = _hit(gx, .02, gz, ax, ay, az, 900., HS)
                    if j >= 0:
                        R_, G_, B_, _ = _paint(HS[j], p2, u2, v2, r2, ax, ay, az, t2 + tf, (t2 + tf) / foc, P)
                        k = P[7] * P[12] * (.45 + .55 * (1 + dy) ** 2) * math.exp(-(t2 + tf) * P[8])
                        R_, G_, B_ = R_ * k, G_ * k, B_ * k
                if wire:
                    px = tf / foc
                    a, b = gx / 9., gz / 9.
                    k = max(_line((a - math.floor(a + .5)) * 9., .10, px), _line((b - math.floor(b + .5)) * 9., .10, px)) * P[13] * math.exp(-tf * .012)
                    R_, G_, B_ = R_ + .1 * k, G_ + 1.0 * k, B_ + .66 * k
                else:
                    k = P[1] * math.exp(-math.sqrt(gx * gx + (gz - 8.) ** 2) / 60.)
                    R_, G_, B_ = R_ + .014 + .05 * k, G_ + .012 + .03 * k, B_ + .080 + .26 * k
                R_, G_, B_ = R_ + l0, G_ + l1, B_ + l2
                k = math.exp(-tf * P[8] * .7)
                R_, G_, B_ = R_ * k + P[9] * (1 - k), G_ * k + P[10] * (1 - k), B_ * k + P[11] * (1 - k)
                for a in range(2):
                    for b in range(2):
                        q = C[2 * yy + a, 2 * xx + b]
                        q[0], q[1], q[2] = q[0] * (1 - gr) + R_ * gr, q[1] * (1 - gr) + G_ * gr, q[2] * (1 - gr) + B_ * gr
                        if gr > .5:
                            M[2 * yy + a, 2 * xx + b] = WIRE if wire else FX if l0 + l1 + l2 > .35 else WATER
                            Z[2 * yy + a, 2 * xx + b] = tf
                continue
            R_, G_, B_, mat = _paint(HS[i], part, u, v, r, dx, dy, dz, t, t / foc, P)
            k = math.exp(-t * P[8])
            g = P[12]
            R_, G_, B_ = R_ * k * g + P[9] * (1 - k), G_ * k * g + P[10] * (1 - k), B_ * k * g + P[11] * (1 - k)
            for a in range(2):
                for b in range(2):
                    q = C[2 * yy + a, 2 * xx + b]
                    q[0], q[1], q[2] = R_, G_, B_
                    M[2 * yy + a, 2 * xx + b] = mat
                    Z[2 * yy + a, 2 * xx + b] = t


# ================================================================ the harbour as one speaker, lying on its back
@njit(**IN)
def _dish(x, disp, amp, ph):
    """How high it lies at x (0 middle, 1 rim), in radii."""
    if x >= .96:
        return .012
    if x >= .84:
        q = (x - .84) / .12
        return disp * (1 - q) + .030 * math.sin(PI * q)
    w = amp * math.sin(x * 26. - ph) * min(1., (.84 - x) * 8)
    if x >= CAP:
        return -(.84 - x) * .20 + disp + w
    q = x / CAP
    return -.112 + disp + w + .115 * math.sqrt(max(0., 1 - q * q))


def dish(x, disp=0., amp=0., ph=0.):
    """The same for many places at once (for those who stand on it)."""
    x = np.asarray(x, float)
    w = amp * np.sin(x * 26. - ph) * np.minimum(1., np.maximum(0., (.84 - x) * 8))
    q = np.clip((x - .84) / .12, 0, 1)
    cone = -(.84 - x) * .20 + disp + w
    cap = -.112 + disp + w + .115 * np.sqrt(np.maximum(0., 1 - (x / CAP) ** 2))
    return np.where(x >= .96, .012, np.where(x >= .84, disp * (1 - q) + .030 * np.sin(PI * q), np.where(x >= CAP, cone, cap)))


@njit(**JIT_OPTS)
def bowl(C, M, Z, cam, HS, B, P):
    """B: 0 1 middle, 2 radius, 3 pushed out, 4 waves, 5 their phase, 6 light of the rim, 7 8 9 colour of the paper, 10 11 12 colour of the rim, 13 14 15 of the cap, 16.. rings of light: place (0..1), gain
    (six of them)"""
    foc = cam[12] * .5
    ox, oy, oz = cam[0], cam[1], cam[2]
    wire, R = P[0] > .5, B[2]
    top, low = R * (.05 + max(0., B[3]) + abs(B[4])), -R * (.16 + max(0., -B[3]) + abs(B[4]))
    for yy in range(H):
        for xx in range(W):
            dx, dy, dz = _dir(2 * xx + .5, 2 * yy + .5, cam)
            far = Z[2 * yy, 2 * xx]
            a, b = ox + dx * far - B[0], oz + dz * far - B[1]
            if oy + dy * far < 1.5 and a * a + b * b < R * R * 1.02:
                far = 1e6
            t, i, part, u, v, r = _hit(ox, oy, oz, dx, dy, dz, far, HS)
            # the way through the slab the dish lies in
            ta, tb = .05, min(t, far + 6.)
            if abs(dy) > 1e-5:
                a, b = (top - oy) / dy, (low - oy) / dy
                if a > b:
                    a, b = b, a
                ta, tb = max(ta, a), min(tb, b)
            elif oy > top or oy < low:
                tb = -1.
            # and the cylinder round it
            qx, qz = ox - B[0], oz - B[1]
            aa, bb, cc = dx * dx + dz * dz, qx * dx + qz * dz, qx * qx + qz * qz - R * R
            de = bb * bb - aa * cc
            if de <= 0 and cc > 0:
                tb = -1.
            elif de > 0:
                de = math.sqrt(de)
                ta, tb = max(ta, (-bb - de) / aa), min(tb, (-bb + de) / aa)
            hit = -1.
            if tb > ta:
                n = 40
                lo = ta
                for k in range(1, n + 1):
                    s = ta + (tb - ta) * (k / n) ** 1.5
                    x, z = (qx + dx * s) / R, (qz + dz * s) / R
                    x = math.sqrt(x * x + z * z)
                    if (oy + dy * s) / R <= _dish(x, B[3], B[4], B[5]):
                        hi = s
                        for _ in range(6):
                            s = .5 * (lo + hi)
                            x, z = (qx + dx * s) / R, (qz + dz * s) / R
                            x = math.sqrt(x * x + z * z)
                            if (oy + dy * s) / R <= _dish(x, B[3], B[4], B[5]):
                                hi = s
                            else:
                                lo = s
                        hit = hi
                        break
                    lo = s
            if hit > 0:
                x, z = (qx + dx * hit) / R, (qz + dz * hit) / R
                r = math.sqrt(x * x + z * z)
                p = hit / foc / R
                ang = math.atan2(x, z)
                e = .006
                s = (_dish(min(1., r + e), B[3], B[4], B[5]) - _dish(max(0., r - e), B[3], B[4], B[5])) / (2 * e)
                k_ = 1 / math.sqrt(1 + s * s)
                c = 1 / max(r, 1e-3)
                nx, ny, nz = -s * x * c * k_, k_, -s * z * c * k_
                gl = 0.
                for k in range(6):
                    q = (r - B[16 + 2 * k]) / .035
                    if abs(q) < 3 and B[17 + 2 * k] > 0:
                        gl += math.exp(-q * q) * B[17 + 2 * k]
                foot = max(p / max(-dy, .12), p)
                if r < CAP:
                    gl *= .25
                if wire:
                    k = max(_line(r - .99, .004, foot), _line(r - .955, .003, foot), _line(r - .84, .003, foot), _line(r - CAP, .004, foot))
                    a = (r - CAP) / .112
                    if CAP < r < .84:
                        k = max(k, .85 * _line((a - math.floor(a + .5)) * .112, .0060, foot))
                    a = ang / TAU * (24 if r > CAP else 12)
                    k = max(k, .60 * _line((a - math.floor(a + .5)) * TAU / (24 if r > CAP else 12) * r, .0045, p))
                    if r < CAP:
                        k = max(k, .7 * _line(r - CAP * .55, .005, foot))
                    k = k * (.75 + gl) + .5 * gl
                    R_, G_, B_, mat = .10 * k, 1.05 * k, .70 * k, WIRE
                else:
                    dif = max(0., .25 * nx + .90 * ny + .35 * nz)
                    q = dx * nx + dy * ny + dz * nz
                    ax, ay, az = dx - 2 * q * nx, dy - 2 * q * ny, dz - 2 * q * nz
                    sp = max(0., .15 * ax + .80 * ay - .58 * az)
                    sp = sp * sp
                    sp = sp * sp
                    if r > .96:
                        a = ang / TAU * 48
                        k = (.55 + .8 * B[6]) * (1. if (a - math.floor(a)) < .8 else .25)
                        R_, G_, B_, mat = B[10] * k, B[11] * k, B[12] * k, LAMP
                    elif r > .84:
                        k = .06 + .7 * sp
                        R_, G_, B_, mat = .35 * k + B[7] * .5 * k, .25 * k + B[8] * .5 * k, .6 * k + B[9] * .5 * k, METAL
                    elif r > CAP:
                        a = (r - CAP) / .035
                        rib = _line((a - math.floor(a + .5)) * .035, .0045, foot)
                        k = .10 + .34 * dif * (.6 + .5 * P[1]) + .22 * rib + .25 * sp
                        R_, G_, B_, mat = B[7] * k, B[8] * k, B[9] * k, WALL
                    else:
                        a = r / CAP * 5
                        k = .12 + .42 * dif + .22 * B[6] + .25 * _line((a - math.floor(a + .5)) / 5 * CAP, .004, foot)
                        R_, G_, B_, mat = B[13] * k + .35 * sp, B[14] * k + .35 * sp, B[15] * k + .35 * sp, METAL
                    R_, G_, B_ = R_ + B[10] * gl, G_ + B[11] * gl, B_ + B[12] * gl
                    if gl > .4:
                        mat = LAMP
                t = hit
            elif i >= 0:
                R_, G_, B_, mat = _paint(HS[i], part, u, v, r, dx, dy, dz, t, t / foc, P)
                R_, G_, B_ = R_ * P[12], G_ * P[12], B_ * P[12]
            else:
                if P[14] < 1:
                    for a in range(2):
                        for b in range(2):
                            for c in range(3):
                                C[2 * yy + a, 2 * xx + b, c] *= P[14]
                continue
            k = math.exp(-t * P[8])
            R_, G_, B_ = R_ * k + P[9] * (1 - k), G_ * k + P[10] * (1 - k), B_ * k + P[11] * (1 - k)
            for a in range(2):
                for b in range(2):
                    q = C[2 * yy + a, 2 * xx + b]
                    q[0], q[1], q[2] = R_, G_, B_
                    M[2 * yy + a, 2 * xx + b] = mat
                    Z[2 * yy + a, 2 * xx + b] = t


# ================================================================ a speaker in a speaker in a speaker
@njit(**IN)
def _nest(r, n, hole, disp, amp, ph):
    """Radius r before the membrane whose caps are open n times (the next one so far as hole, 0..1). -> depth, how far out on its own membrane (0..1), its size, its number"""
    z, s, k = 0., 1., 0
    while k < n and r < CAP * s:
        z += s * (.3224 + .10)
        s *= CAP
        k += 1
    if k == n and hole > 0 and r < CAP * s * hole:
        z += s * (.3224 + .10)
        s *= CAP
        k += 1
        return z + s * _prof(min(1., r / s), disp, amp, ph), min(1., r / s), s, k
    x = r / s
    if x < CAP and k < n:
        x = CAP
    return z + s * _prof(x, disp if k == n else .3 * disp, amp, ph), x, s, k


@njit(**JIT_OPTS)
def throat(C, M, Z, cam, V, P):
    """Right in front of a membrane, or in it. The room: the membrane lies in w = 0 round the origin and looks along +w, its radius is 1. V: 0 how many caps are open, 1 the next one (0..1), 2 pushed out,
    3 waves, 4 their phase, 5 light, 6 7 8 paper, 9 10 11 rim, 12 13 14 cap, 15 turn, 16 light of the newest ring, 17 mist, 18 19 20 the wood round it, 21 22 23 the waves, 24.. paper, rim and cap of every second membrane"""
    foc = cam[12] * .5
    ox, oy, oz = cam[0], cam[1], cam[2]
    wire, n = P[0] > .5, int(V[0])
    size = max(CAP ** n, (cam[2] + .5867) / 3.99)            # the lens may hang several membranes before the last one
    U = V.copy()
    for a in range(9):
        U[6 + a] = V[24 + a]
    for yy in range(H):
        for xx in range(W):
            dx, dy, dz = _dir(2 * xx + .5, 2 * yy + .5, cam)
            t = size * .004
            lo, hit = 0., -1.
            for _ in range(130):
                x, y, z = ox + dx * t, oy + dy * t, oz + dz * t
                r = math.sqrt(x * x + y * y)
                if r < 9. and z < .4:
                    d, a, b, k = _nest(min(r, .9999), n, V[1], V[2], V[3], V[4])
                    if -z >= d:
                        hit = t
                        break
                elif t > 30.:
                    break
                lo = t
                t *= 1.07
            if hit < 0:
                continue
            hi = hit
            for _ in range(7):
                t = .5 * (lo + hi)
                x, y, z = ox + dx * t, oy + dy * t, oz + dz * t
                r = math.sqrt(x * x + y * y)
                d, a, b, k = _nest(min(r, .9999), n, V[1], V[2], V[3], V[4])
                if -z >= d:
                    hi = t
                else:
                    lo = t
            t = hi
            x, y = ox + dx * t, oy + dy * t
            r = math.sqrt(x * x + y * y)
            d, q, s, lev = _nest(min(r, .9999), n, V[1], V[2], V[3], V[4])
            p = t / foc / s
            ang = math.atan2(x, y) + V[15] * (1. if lev & 1 else -1.)
            new = V[16] if lev >= n else 0.
            c_ = U if lev & 1 else V
            fade = math.exp(-t / size * V[17])
            deep = -(oz + dz * t) - d
            if r <= 1. and lev < n + 1 and deep > .015 * s and q < CAP * 1.05:  # the tube that leads to the next one
                h = deep / (s * .40)
                a = ang / TAU * 16
                b = h * 3
                k = max(_line((a - math.floor(a + .5)) * TAU / 16 * CAP, .010, p), .8 * _line((b - math.floor(b + .5)) / 3 * .4, .008, p))
                g = math.exp(-((h - .15 - V[17] * 0) / .12) ** 2) * V[5]
                if wire:
                    k = k * (.70 + .5 * V[5]) + .10 * g
                    R_, G_, B_, mat = .10 * k, 1.05 * k, .70 * k, WIRE
                else:
                    k = .06 + .30 * k + .55 * g
                    R_, G_, B_, mat = c_[9] * k, c_[10] * k, c_[11] * k, METAL
            elif r > 1.:                                     # the wood round it
                a = x * 4.
                k = .34 * (1 - .75 * _line((a - math.floor(a + .5)) / 4., .012, t / foc)) + 1.2 * V[5] * math.exp(-(r - 1) / .10)
                if wire:
                    R_, G_, B_, mat = .1 * k, k, .66 * k, WIRE
                else:
                    R_, G_, B_, mat = V[18] * k, V[19] * k, V[20] * k, WALL
            elif wire:
                k = max(_line(q - .985, .012, p), _line(q - .94, .010, p), _line(q - PAPER, .010, p), _line(q - CAP, .014, p))
                for a in (.67, .54, .41, .14):
                    k = max(k, .65 * _line(q - a, .007, p))
                if q < PAPER:
                    a = ang / TAU * (16 if q > CAP else 8)
                    k = max(k, .60 * _line((a - math.floor(a + .5)) * TAU / (16 if q > CAP else 8) * q, .007, p))
                k = k * (.80 + .45 * V[5] + .6 * new) + (.30 * V[5] + .35 * new) * math.exp(-((q - PAPER) / .05) ** 2)
                R_, G_, B_, mat = .10 * k, 1.05 * k, .70 * k, WIRE
            else:
                e = .008
                a = (_prof(min(1., q + e), V[2], V[3], V[4]) - _prof(max(0., q - e), V[2], V[3], V[4])) / (2 * e)
                c = 1 / math.sqrt(1 + a * a)
                b = 1 / max(r, 1e-6)
                nx, ny, nz = a * x * b * c, a * y * b * c, c
                dif = max(0., .35 * nx + .55 * ny + .76 * nz)
                g = dx * nx + dy * ny + dz * nz
                sp = max(0., .30 * (dx - 2 * g * nx) + .55 * (dy - 2 * g * ny) + .78 * (dz - 2 * g * nz))
                sp = sp * sp
                sp = sp * sp * sp
                gl = V[5]
                if q > RUB:
                    k = .45 + .5 * dif + .9 * gl
                    a = ang / TAU * 12
                    if abs(a - math.floor(a) - .5) < .05:
                        k = .1
                    R_, G_, B_, mat = c_[9] * k, c_[10] * k, c_[11] * k, LAMP
                elif q > PAPER:
                    k = .05 + .9 * sp + .25 * gl
                    R_, G_, B_, mat = c_[9] * k, c_[10] * k, c_[11] * k, METAL
                elif q > CAP:
                    a = (q - CAP) / .052
                    rib = _line((a - math.floor(a + .5)) * .052, .007, p)
                    a = ang / TAU * 24
                    rib = max(rib, .45 * _line((a - math.floor(a + .5)) * TAU / 24 * q, .005, p))
                    k = (.10 + .75 * dif * dif) * (.7 + .5 * gl) + .28 * rib + .6 * sp + .6 * gl * math.exp(-((q - PAPER) / .09) ** 2)
                    a = max(0., math.sin(q * 24. - V[4])) ** 3 * min(1., V[3] * 14)
                    R_, G_, B_, mat = c_[6] * k * (1 - .8 * a) + V[21] * a, c_[7] * k * (1 - .8 * a) + V[22] * a, c_[8] * k * (1 - .8 * a) + V[23] * a, LAMP if a > .4 else WALL
                else:
                    k = .16 + .70 * dif + .4 * gl
                    a = q / CAP * 4
                    k += .25 * _line((a - math.floor(a + .5)) / 4 * CAP, .006, p)
                    R_, G_, B_, mat = c_[12] * k + .5 * sp, c_[13] * k + .42 * sp, c_[14] * k + .3 * sp, METAL
            for a in range(2):
                for b in range(2):
                    o = C[2 * yy + a, 2 * xx + b]
                    o[0], o[1], o[2] = R_ * fade, G_ * fade, B_ * fade
                    M[2 * yy + a, 2 * xx + b] = mat
                    Z[2 * yy + a, 2 * xx + b] = t


# ================================================================ the people
@njit(**IN)
def _seg(px, py, ax, ay, bx, by):
    dx, dy = bx - ax, by - ay
    t = ((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy + 1e-6)
    t = 0. if t < 0. else 1. if t > 1. else t
    a, b = px - ax - dx * t, py - ay - dy * t
    return math.sqrt(a * a + b * b)


@njit(**JIT_OPTS)
def folk(C, M, Z, F, paper, rim, o):
    """Those who dance, from the farthest to the nearest, cut out black against the light. F: x, y of the head and its radius (points of the page), distance, two seeds, how high they jump 0..1, lean of the
    picture (sin, cos), hat off (points up). paper: colours of the hats; rim: light along their edges; o: 0 wire, 1 arms 0..1, 2 light 0..1, 3 bars * 4, 4 legs"""
    HH, WW = M.shape
    wire, arms, lit, beat = o[0] > .5, o[1], o[2], o[3]
    for i in range(len(F)):
        x, y, r, dist, s0, s1, hop, sn, cs, off, sing = F[i, 0], F[i, 1], F[i, 2], F[i, 3], F[i, 4], F[i, 5], F[i, 6], F[i, 7], F[i, 8], F[i, 9], F[i, 10]
        c = int(s0 * 977) % len(paper)
        c2 = 1 if c != 1 else 2 * (int(s1 * 31) % 2)           # cyan and gold side by side would look green from afar
        hat = s1 * 7.77 - math.floor(s1 * 7.77) < .72
        raised = s1 < arms
        gun = s0 > .45
        sg = 1. if s0 * 7.3 - math.floor(s0 * 7.3) > .5 else -1.
        both = s0 * 5.1 - math.floor(s0 * 5.1) > .55
        sway = math.sin(PI * beat + s0 * 6.28)
        stab = math.exp(-3.2 * (beat % 1)) if gun else 0.
        lean = .30 if s0 > .5 else -.30
        w = (.66 + .70 * lit) * (1 + .55 * hop) + 1.1 * sing
        glow = 1 + 1.2 * hop
        reach = max(3.7 * r, 2.)
        up, dn = 6.4 * r + off, (13.2 if o[4] > 0 else 9.) * r
        m = max(reach, up, dn) if abs(sn) > .02 else 0.
        x0, x1 = max(0, int(x - max(reach, m))), min(WW, int(x + max(reach, m)) + 1)
        y0, y1 = max(0, int(y - max(up, m))), min(HH, int(y + max(dn, m)) + 1)
        ir = 1 / r
        ex, ey = (2.05 + .25 * sway) * sg, .35
        hx, hy = (1.75 + .45 * sway) * sg, 2.5 + .6 * hop + .5 * stab
        kick = .5 + 1.1 * hop
        thin = _ss(4.5, 12., r) if wire else _ss(2.2, 6.5, r)
        for yy in range(y0, y1):
            for xx in range(x0, x1):
                if Z[yy, xx] < dist:
                    continue
                a, b = (xx + .5 - x) * ir, (y - yy - .5) * ir
                u, v = a * cs + b * sn, b * cs - a * sn                  # upright: v up
                R_ = G_ = B_ = 0.
                body = False
                if v > -13.2 and abs(u) < 3.7:
                    # how deep inside: 1 middle, 0 edge
                    q = 1 - u * u - (v / 1.16) ** 2
                    a, b = u / 2.10, (v + 3.5) / 2.2
                    k = 1 - a * a - b * b
                    if v < -3.5 and v > -6.4:
                        k = max(k, 1 - abs(u) / (2.1 + .22 * (v + 3.5)))
                    if o[4] > 0 and v <= -5.8:
                        a, b = 1.05 + .55 * hop, -9.1 + .9 * hop
                        c_, e_ = 1.30 + (.10 if sway > 0 else -.10), -12.2 + 1.5 * hop
                        d = min(_seg(u, v, .80, -5.8, a, b), _seg(u, v, a, b, c_, e_), _seg(u, v, -.80, -5.8, -a, b - .5 * hop), _seg(u, v, -a, b - .5 * hop, -c_, e_ - .6 * hop))
                        k = max(k, 1 - d / .74)
                    elif v <= -5.8 and v > -9.:
                        k = max(k, 1 - abs(u) / 1.7)
                    q = max(q, k)
                    if raised:
                        for side in range(2):
                            if side == 1 and not both:
                                break
                            z = sg if side == 0 else -sg
                            e1, h1 = ex * sg * z, hx * sg * z
                            d = _seg(u, v, 1.50 * z, -1.75, e1, ey) / .46
                            d = min(d, _seg(u, v, e1, ey, h1, hy) / .36, math.sqrt((u - h1) ** 2 + (v - hy - .30) ** 2) / .54)
                            if gun and side == 0:
                                d = min(d, _seg(u, v, h1 + .05, hy + .4, h1 + .22 * z, hy + 1.95) / .27)
                            elif r > 14 and v > hy:
                                for fi in range(4):
                                    a = (fi - 1.35) * .30 * z
                                    d = min(d, _seg(u, v, h1 + .55 * math.sin(a), hy + .30 + .5 * math.cos(a), h1 + 1.42 * math.sin(a), hy + .30 + (1.30 - .10 * abs(fi - 1.5)) * math.cos(a)) / .17)
                                d = min(d, _seg(u, v, h1, hy + .15, h1 - .85 * z, hy + .75) / .17)
                            q = max(q, 1 - d)
                    if q > 0:
                        body = True
                        k = 1 - _ss(0., .42 if r > 3 else .8, q)
                        if wire:
                            k = .015 + .62 * k * thin * glow
                            R_, G_, B_ = .10 * k, 1.05 * k, .70 * k
                        else:
                            k = .030 + (.20 + .45 * lit) * k * (.25 + .75 * thin) * glow
                            R_, G_, B_ = rim[0] * k, rim[1] * k, rim[2] * k
                if hat:
                    v3 = (v - .55 - off * ir) / 2.45
                    if -.05 < v3 < 1:
                        e = (u - v3 * lean) / (.84 * (1 - v3) + .25 * ir)
                        if abs(e) < 1:
                            body = True
                            q = v3 * 1.9 + e * .62 + s1 * 5
                            j = c if q - math.floor(q) < .5 else c2
                            if wire:
                                k = (.35 + .75 * _ss(.55, 1., abs(e)) + (.35 if j == c else 0.)) * (.40 + .60 * _ss(2.5, 9., r)) * (.75 + .9 * sing)
                                R_, G_, B_ = .10 * k, 1.05 * k, .70 * k
                            else:
                                q = w * (1.15 - .45 * abs(e))
                                R_, G_, B_ = paper[j, 0] * q, paper[j, 1] * q, paper[j, 2] * q
                if body:
                    C[yy, xx, 0], C[yy, xx, 1], C[yy, xx, 2] = R_, G_, B_
                    M[yy, xx] = WIRE if wire else FOLK
                    Z[yy, xx] = dist


# ================================================================ lines of light that know what stands before them
@njit(**JIT_OPTS)
def beams(C, M, Z, L):
    """L: x0 y0 d0 x1 y1 d1 (points of the page, distances), half width, r g b, end gain"""
    HH, WW = M.shape
    for i in range(len(L)):
        ax, ay, da, bx, by, db, w, r, g, b, e = L[i]
        s = w * 3.2
        x0, x1 = max(0, int(min(ax, bx) - s)), min(WW, int(max(ax, bx) + s) + 1)
        y0, y1 = max(0, int(min(ay, by) - s)), min(HH, int(max(ay, by) + s) + 1)
        dx, dy = bx - ax, by - ay
        n = dx * dx + dy * dy + 1e-6
        for yy in range(y0, y1):
            # only the part of this line of the page the beam can touch
            xa, xb = x0, x1
            if abs(dy) > 1e-3:
                t0, t1 = (yy - s - ay) / dy, (yy + s + 1 - ay) / dy
                if t0 > t1:
                    t0, t1 = t1, t0
                t0, t1 = max(0., t0), min(1., t1)
                if t0 > t1:
                    continue
                p, q = ax + dx * t0, ax + dx * t1
                if p > q:
                    p, q = q, p
                xa, xb = max(x0, int(p - s) - 1), min(x1, int(q + s) + 2)
            for xx in range(xa, xb):
                t = ((xx + .5 - ax) * dx + (yy + .5 - ay) * dy) / n
                t = 0. if t < 0. else 1. if t > 1. else t
                u, v = xx + .5 - ax - dx * t, yy + .5 - ay - dy * t
                d = math.sqrt(u * u + v * v)
                if d > s or da + (db - da) * t > Z[yy, xx]:
                    continue
                k = (_sat((w - d) + .5) + .30 * math.exp(-(d / w) ** 2 * .6)) * (1 + (e - 1) * t)
                C[yy, xx, 0] += r * k
                C[yy, xx, 1] += g * k
                C[yy, xx, 2] += b * k
                if k > .5 and M[yy, xx] != FOLK:
                    M[yy, xx] = FX


# ================================================================ one world runs over the other
@njit(**JIT_OPTS)
def reach(C, M, Z, C2, M2, Z2, cam, O, R, rim, col, w0):
    """C is what is outside of the ball with radius R round O, C2 what is inside; at its edge there is a seam of light."""
    HH, WW = M.shape
    foc = cam[12]
    ox, oy, oz = cam[0] - O[0], cam[1] - O[1], cam[2] - O[2]
    for y in range(HH):
        for x in range(WW):
            dx, dy, dz = _dir(x, y, cam)
            d = Z[y, x]
            if d > 20000.:
                continue
            a, b, c = ox + dx * d, oy + dy * d, oz + dz * d
            r = math.sqrt(a * a + b * b + c * c)
            if r < R:
                C[y, x, 0], C[y, x, 1], C[y, x, 2] = C2[y, x, 0], C2[y, x, 1], C2[y, x, 2]
                M[y, x] = M2[y, x]
            w = max(w0, 2.4 * d / foc)
            e = (r - R) / w
            if abs(e) < 4.:
                g = rim * (math.exp(-e * e) + .2 * math.exp(-abs(e)))
                C[y, x, 0] += col[0] * g
                C[y, x, 1] += col[1] * g
                C[y, x, 2] += col[2] * g
                if g > .5:
                    M[y, x] = FX
