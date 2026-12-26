"""The mothership, its beams, the crowd under it, and the way through it. Everything here paints into the page of the drone (540 x 960): light, what it is made of, how far away it is.
The ship is walked up to along every ray (270 x 480 rays). It is flat and round: below a loudspeaker as big as a harbour, round it plates, and at the rim lamps."""
import math

import numpy as np
from numba import njit

from .ctrip_fx import _ray, _ss
from .kernels import JIT_OPTS

PI, TAU = math.pi, 2 * math.pi
IN = dict(inline="always", fastmath=True, error_model="numpy")
W, H = 270, 480
WATER, WALL, LAMP, METAL, FOLK, FX, WIRE = 4, 5, 7, 8, 9, 11, 12
GX, GY, GZ = .06, 1., .52                                    # the machine's green


@njit(**IN)
def _hash(a, b):
    q = math.sin(a * 127.1 + b * 311.7) * 43758.5453
    return q - math.floor(q)


# ================================================================ the ship
# S: 0-2 middle, 3-11 right, up, ahead (rows), 12 radius, 13 turn, 14 pump, 15 gain, 16 wire, 17 iris, 18 lamps' step, 19 lamps, 20 heart, 21-25 the five rings, 26-28 colour A, 29-31 colour B, 32 plates, 33 haze (per metre), 34 plates' step
@njit(**IN)
def _below(r, pump):
    """How far down the underside reaches (radius 1)."""
    if r < .42:
        q = r / .42
        y = -.066 + (.108 - .052 * pump) * (1 - q * q)
        if r < .13:                                          # the cap in the middle of the membrane
            c = r / .13
            y -= .045 * math.sqrt(max(0., 1 - c * c))
        return y
    if r < .50:                                              # the bead round it
        q = (r - .46) / .04
        return -.066 - .018 * math.sqrt(max(0., 1 - q * q)) * (1 + .4 * pump)
    if r < .86:
        return -.066 + (r - .50) * .060
    return -.0444 + (r - .86) * .34


@njit(**IN)
def _above(r):
    y = .016 + .050 * (1 - r * r)
    if r < .30:
        q = r / .30
        y += .075 * math.sqrt(max(0., 1 - q * q))
    return y


@njit(**IN)
def _line(d, w, px):
    """A line of light: how much of it is here; d: how far away, w: half its width, px: a point of the picture."""
    w2 = max(w, px * .8)
    k = min(1., w / w2)
    d = abs(d)
    return ((1 - _ss(w2 * .6, w2 * 1.5, d)) + .30 * math.exp(-(d / (w2 * 3.2)) ** 2)) * (.45 + .55 * k)


@njit(**IN)
def _wave(r, S):
    """How bright the running rings are here, and how much of that is in the second colour."""
    w, c = 0., 0.
    for k in range(36, 40):
        if S[k] < .95:
            x = r - (.08 + 1.55 * S[k])
            q = math.exp(-(x / (.022 if x > 0 else .075)) ** 2) * math.exp(-S[k] * 2.0)
            w += q
            c += q * S[k + 5]
    return w * S[40], c / max(w, 1e-6)


@njit(**JIT_OPTS)
def _hull(ox, oy, oz, dx, dy, dz, S, px0, out):
    """Along one ray, in metres. -> distance or -1; out: colour."""
    R = S[12]
    px, py, pz = (ox - S[0]) / R, (oy - S[1]) / R, (oz - S[2]) / R
    x, y, z = px * S[3] + py * S[4] + pz * S[5], px * S[6] + py * S[7] + pz * S[8], px * S[9] + py * S[10] + pz * S[11]
    u, v, w = dx * S[3] + dy * S[4] + dz * S[5], dx * S[6] + dy * S[7] + dz * S[8], dx * S[9] + dy * S[10] + dz * S[11]
    # the slab it lies in
    if abs(v) < 1e-5:
        v = 1e-5
    t0, t1 = (-.14 - y) / v, (.16 - y) / v
    if t0 > t1:
        t0, t1 = t1, t0
    A, B, C = u * u + w * w, x * u + z * w, x * x + z * z - 1.02
    q = B * B - A * C
    if q <= 0:
        return -1.
    q = math.sqrt(q)
    if A < 1e-7:
        A = 1e-7
    t0, t1 = max(t0, (-B - q) / A, 0.), min(t1, (-B + q) / A)
    if t0 >= t1:
        return -1.
    pump, t, hit = S[14], t0 + 1e-4, False
    for k in range(64):
        X, Y, Z = x + u * t, y + v * t, z + w * t
        r = math.sqrt(X * X + Z * Z)
        d = max(Y - _above(r), _below(r, pump) - Y, r - 1.)
        if d < .0007 + .0004 * t:
            hit = True
            break
        t += max(d * .72, .0006)
        if t > t1:
            break
    if not hit:
        return -1.
    X, Y, Z = x + u * t, y + v * t, z + w * t
    r = math.sqrt(X * X + Z * Z)
    a = math.atan2(X, Z) - S[13]
    a = a / TAU
    a = (a - math.floor(a)) * TAU
    px = px0 * t                                             # a point of the picture here, in radii
    low = Y < .5 * (_above(r) + _below(r, pump)) and r < .995
    e = .004
    if low:
        s = (_below(r + e, pump) - _below(max(r - e, 0.), pump)) / (2 * e)
        i = 1 / math.sqrt(1 + s * s)
        nr, ny = s * i, -i
    else:
        s = (_above(min(r + e, 1.)) - _above(max(r - e, 0.))) / (2 * e)
        i = 1 / math.sqrt(1 + s * s)
        nr, ny = -s * i, i
        if r >= .995:
            nr, ny = 1., 0.
    q = 1 / max(r, 1e-4)
    face = max(0., -(u * X * q * nr + v * ny + w * Z * q * nr))
    ar, ag, ab, br, bg, bb = S[26], S[27], S[28], S[29], S[30], S[31]
    R_, G_, B_ = 0., 0., 0.
    L = 0.                                                   # what there is of lines, for the wire
    wv, wc = _wave(r, S)
    vr, vg, vb = ar + (br - ar) * wc, ag + (bg - ag) * wc, ab + (bb - ab) * wc
    if low:
        if r < .42:                                          # the membrane: dark, ribs, and the waves in it
            q = r / .42
            f = r * 34.
            rib = f - math.floor(f)
            rib = _ss(0., .35, rib) * (1 - _ss(.5, 1., rib))
            heart = S[20]
            glow = math.exp(-((r - .13) / (.030 + .075 * heart)) ** 2) * heart
            k = ((.035 + .20 * rib) * (.45 + .55 * q) * (.55 + .45 * heart) + .55 * glow * (.35 + .65 * rib)) * S[22]
            kw = 1.15 * wv * (.25 + .75 * rib)
            R_, G_, B_ = ar * k + vr * kw + .010, ag * k + vg * kw + .002, ab * k + vb * kw + .020
            k = max(0., k + kw - .75) * .55
            R_, G_, B_ = R_ + k, G_ + k * .8, B_ + k
            l = _line(r - .13, .0050, px)
            L += l + .55 * rib
            k = l * (.5 + 1.3 * heart) * S[21]
            R_, G_, B_ = R_ + ar * k + .25 * k, G_ + ag * k + .2 * k, B_ + ab * k + .25 * k
            if r < .13:                                      # the iris: nine blades
                c = r / .13
                iris = S[17]
                p = a * 9 / TAU + c * .85
                p = p - math.floor(p)
                l = _line(min(p, 1 - p) * TAU / 9 * max(c, .12), .022, px / .13) * _ss(.10, .22, c)
                k = (.10 + .30 * p + .75 * heart * math.exp(-(c / .42) ** 2)) * S[21]
                k2 = l * (.35 + .8 * heart) * S[21]
                R_, G_, B_ = ar * k + .55 * k2 + .30 * k * heart, ag * k + .45 * k2 + .22 * k * heart, ab * k + .60 * k2 + .30 * k * heart
                L = l + .4 * p + 1.2 * math.exp(-(c / .3) ** 2)
                if iris > 0:                                 # it opens
                    q = a * 9 / TAU
                    q = abs(q - math.floor(q) - .5)
                    edge = iris * 1.06 * (1 - .08 * math.cos(q * PI))
                    if c < edge:
                        g = c / max(edge, 1e-3)
                        f = math.log(max(g, 1e-3)) * 4. - S[18] * .5
                        f = f - math.floor(f)
                        k = 1.4 * (1 - _ss(.10, .34, abs(f - .5))) * (.25 + .75 * g)
                        R_, G_, B_ = br * k + .04, bg * k + .05, bb * k + .10
                    l = _line(c - edge, .03, px / .13)
                    R_, G_, B_ = R_ + 1.6 * l, G_ + 1.6 * l, B_ + 1.6 * l
        elif r < .50:
            q = 1 - abs(r - .46) / .04
            k = (.06 + .24 * q) * (.4 + .6 * S[20]) * S[22]
            kw = .85 * wv * q * S[22]
            R_, G_, B_ = ar * k + vr * kw, ag * k + vg * kw, ab * k + vb * kw
            l = _line(r - .425, .0045, px) + _line(r - .497, .0045, px)
            k = l * 1.1 * S[22]
            L += l
            R_, G_, B_ = R_ + ar * k + .12 * k, G_ + ag * k + .10 * k, B_ + ab * k + .12 * k
        elif r < .86:                                        # plates
            j = math.floor(a / TAU * 24)
            i_ = math.floor((r - .50) / .12)
            f = a / TAU * 24 - j
            g = (r - .50) / .12 - i_
            h = _hash(j + 3. * i_, i_ * 7. + math.floor(S[34] + _hash(j, i_) * 4) * 1.)
            lit = 1. if h > .80 else 0.
            k = (.055 + .10 * _hash(j * 1.7, i_ + 2.)) * (.45 + .55 * face) * S[32] + .30 * lit * S[32] * _ss(0., .15, f) * (1 - _ss(.85, 1., f)) * _ss(0., .15, g) * (1 - _ss(.85, 1., g))
            k += wv * (.30 + .55 * h) * _ss(0., .10, f) * (1 - _ss(.90, 1., f)) * _ss(0., .10, g) * (1 - _ss(.90, 1., g))
            m = .5 + .5 * math.sin(j * 1.3 + i_ * 2.1)
            R_, G_, B_ = (ar * m + br * (1 - m)) * k + .010, (ag * m + bg * (1 - m)) * k + .004, (ab * m + bb * (1 - m)) * k + .030
            l = _line(min(f, 1 - f) * TAU / 24 * r, .0022, px) + _line(min(g, 1 - g) * .12, .0022, px)
            L += .8 * l
            k = (.16 + .9 * wv) * l * S[23]
            R_, G_, B_ = R_ + br * k, G_ + bg * k, B_ + bb * k
            l = _line(r - .855, .0045, px)
            L += l
            k = 1.0 * l * S[24]
            R_, G_, B_ = R_ + br * k + .1 * k, G_ + bg * k + .1 * k, B_ + bb * k + .1 * k
            f = a / TAU * 8                                  # where the beams come out
            f = f - math.floor(f) - .5
            dd = math.sqrt((f * TAU / 8 * r) ** 2 + (r - .68) ** 2)
            if dd < .062:                                    # a lamp with rings in its glass
                j = math.floor(a / TAU * 8)
                c0, c1, c2 = (ar, ag, ab) if j % 2 == 0 else (br, bg, bb)
                q = dd * 90.
                q = abs(q - math.floor(q) - .5) * 2
                l = _line(dd - .050, .005, px)
                k = S[19] * (1 - _ss(.026, .046, dd)) * (.55 + .45 * q)
                k2 = S[19] * 1.3 * (1 - _ss(.006, .026, dd))
                o = 1 - _ss(.046, .050, dd)
                L += l + k
                R_, G_, B_ = R_ * (1 - o) + c0 * k + k2 + .9 * l * S[19] * (.4 + .6 * c0), G_ * (1 - o) + c1 * k + k2 + .9 * l * S[19] * (.4 + .6 * c1), B_ * (1 - o) + c2 * k + k2 + .9 * l * S[19] * (.4 + .6 * c2)
        else:                                                # the rim, and its lamps
            k = .05 + .10 * face
            R_, G_, B_ = br * k * .6 + .01, bg * k * .6 + .005, bb * k * .6 + .03
            n = 56.
            f = a / TAU * n
            j = math.floor(f)
            f = f - j - .5
            dd = math.sqrt((f * TAU / n * r) ** 2 + ((r - .932) * 1.0) ** 2)
            p = (j + math.floor(S[18])) * .25
            on = 1. if p - math.floor(p) < .2 else .13
            k = (1 - _ss(.012, .030, dd)) * 2.1 * min(1.2, on + .8 * wv) * S[19] * S[25]
            L += (1 - _ss(.012, .030, dd)) * on * 1.6
            R_, G_, B_ = R_ + (.35 + .65 * br) * k, G_ + (.35 + .65 * bg) * k, B_ + (.35 + .65 * bb) * k
            l = _line(r - .992, .0050, px)
            L += l
            k = 1.2 * l * S[25]
            R_, G_, B_ = R_ + br * k + .1 * k, G_ + bg * k + .1 * k, B_ + bb * k + .1 * k
    else:                                                    # from above: rings that breathe, and the dome
        if r < .30:
            q = r / .30
            f = a / TAU * 16
            f = f - math.floor(f)
            l = _line(min(f, 1 - f) * TAU / 16 * r, .0022, px) + _line(r - .295, .005, px)
            g = q * 3.
            g = g - math.floor(g)
            l += .7 * _line(min(g, 1 - g) * .10, .0022, px)
            k = (.10 + .22 * (1 - q)) * (.4 + .9 * S[20])
            L += l
            R_, G_, B_ = ar * (k + l * .9) + .10 * l, ag * (k + l * .9) + .10 * l, ab * (k + l * .9) + .10 * l
        else:
            f = (r - .30) * 10. - S[18] * .125
            j = math.floor(f)
            f = f - j
            l = _line((f - .5) * .1, .006, px)
            m = .5 + .5 * math.sin(j * PI)
            k = .040 + .07 * face
            p = a / TAU * 24
            p = p - math.floor(p)
            l2 = _line(min(p, 1 - p) * TAU / 24 * r, .0020, px)
            L += l + .5 * l2
            k2 = (.22 + .55 * S[20] + 1.7 * wv) * l + .12 * l2
            k += .22 * wv
            R_, G_, B_ = br * k + (br * (1 - m) + ar * m) * k2 + .012, bg * k + (bg * (1 - m) + ag * m) * k2 + .004, bb * k + (bb * (1 - m) + ab * m) * k2 + .035
            if r > .93:
                n = 56.
                f = a / TAU * n
                j = math.floor(f)
                f = f - j - .5
                dd = math.sqrt((f * TAU / n * r) ** 2 + (r - .965) ** 2)
                p = (j + math.floor(S[18])) * .25
                on = 1. if p - math.floor(p) < .2 else .15
                k = (1 - _ss(.012, .030, dd)) * 2.1 * on * S[19]
                L += (1 - _ss(.012, .030, dd)) * on
                R_, G_, B_ = R_ + (.35 + .65 * br) * k, G_ + (.35 + .65 * bg) * k, B_ + (.35 + .65 * bb) * k
    k = S[15] * math.exp(-t * R * S[33])
    if S[16] > 0:
        q = S[16]
        g = (.03 + .95 * min(L, 1.8)) * (S[21] if r < .13 else S[22] if r < .5 else S[23] if r < .80 else S[24] if r < .9 else S[25])
        if not low:
            g = .02 + .8 * min(L, 1.8)
        R_, G_, B_ = R_ * (1 - q) + GX * g * q, G_ * (1 - q) + GY * g * q, B_ * (1 - q) + GZ * g * q
    out[0], out[1], out[2] = R_ * k, G_ * k, B_ * k
    return t * R


@njit(**JIT_OPTS)
def hull(C, M, Z, cam, S, t, mirror):
    """Paint the ship, and what the water shows of it. t: seconds, mirror: how bright it is in the water."""
    out = np.zeros(3)
    foc = cam[12]
    px0 = 2. / foc
    mat = WIRE if S[16] > .5 else METAL
    for y in range(H):
        for x in range(W):
            dx, dy, dz = _ray(2 * x + .5, 2 * y + .5, cam)
            far = Z[2 * y, 2 * x]
            d = _hull(cam[0], cam[1], cam[2], dx, dy, dz, S, px0, out)
            if 0 < d < far:
                m = LAMP if out[0] + out[1] + out[2] > 2.2 and mat == METAL else mat
                for j in range(2):
                    for i in range(2):
                        C[2 * y + j, 2 * x + i, 0], C[2 * y + j, 2 * x + i, 1], C[2 * y + j, 2 * x + i, 2] = out[0], out[1], out[2]
                        M[2 * y + j, 2 * x + i] = m
                        Z[2 * y + j, 2 * x + i] = d
            elif d < 0 and far > 20000. and S[35] > 0:
                n = dx * S[6] + dy * S[7] + dz * S[8]
                q = ((S[0] - cam[0]) * S[6] + (S[1] - cam[1]) * S[7] + (S[2] - cam[2]) * S[8]) / (n if abs(n) > 1e-4 else 1e-4)
                if q > 0:
                    gx, gy, gz = cam[0] + dx * q - S[0], cam[1] + dy * q - S[1], cam[2] + dz * q - S[2]
                    r = math.sqrt(gx * gx + gy * gy + gz * gz) / S[12] - 1
                    k = S[35] * (.55 * math.exp(-max(r, 0.) * 9.) + .35 * math.exp(-max(r, 0.) * 2.2))
                    g = S[16]
                    for j in range(2):
                        for i in range(2):
                            C[2 * y + j, 2 * x + i, 0] += k * (S[29] * (1 - g) + GX * g * .5)
                            C[2 * y + j, 2 * x + i, 1] += k * (S[30] * (1 - g) + GY * g * .5)
                            C[2 * y + j, 2 * x + i, 2] += k * (S[31] * (1 - g) + GZ * g * .5)
            elif mirror > 0 and dy < -.004 and far < 6000. and (M[2 * y, 2 * x] == WATER or M[2 * y, 2 * x] == WIRE):
                qx, qy, qz = cam[0] + dx * far, cam[1] + dy * far, cam[2] + dz * far
                if qy > .8:
                    continue
                k = 1 / (1 + far * .004)
                nx = (.040 * math.sin(qx * .31 + qz * .17 + t * 1.7) + .030 * math.sin(qx * .83 - qz * .52 - t * 2.3)) * k
                nz = (.050 * math.sin(qz * .41 - qx * .11 + t * 1.4) + .035 * math.sin(qz * 1.07 + qx * .33 + t * 2.9)) * k
                i = 1 / math.sqrt(1 + nx * nx + nz * nz)
                nx, ny, nz = nx * i, i, nz * i
                q = 2 * (dx * nx + dy * ny + dz * nz)
                ax, ay, az = dx - q * nx, dy - q * ny, dz - q * nz
                if ay < .01:
                    continue
                d = _hull(qx, .1, qz, ax, ay, az, S, px0, out)
                if d > 0:
                    f = 1 - abs(dy)
                    f = mirror * (.30 + .70 * f * f * f)
                    for j in range(2):
                        for i_ in range(2):
                            C[2 * y + j, 2 * x + i_, 0] += out[0] * f
                            C[2 * y + j, 2 * x + i_, 1] += out[1] * f
                            C[2 * y + j, 2 * x + i_, 2] += out[2] * f


# ================================================================ two worlds: where its light falls everything is real
# B rows: 0-2 where it comes from, 3-5 where it lands, 6 half width above, 7 below, 8-10 colour, 11 gain, 12 a pulse on its way down (0..1), 13 how strong, 14 what it touches becomes real
@njit(**JIT_OPTS)
def mix(a, m, z, a2, m2, cam, B, P, real, sky):
    """a: the machine's town, a2: the real one. P rows: rings of light that run over land and water: x, z, radius, half width, colour, gain. real: x, z, radius: in there everything is real. sky: how much of the real sky."""
    Hh, Ww = m.shape
    foc = cam[12]
    for y in range(Hh):
        for x in range(Ww):
            d = z[y, x]
            if d > 20000.:
                if sky > 0:
                    for c in range(3):
                        a[y, x, c] = a[y, x, c] * (1 - sky) + a2[y, x, c] * sky
                continue
            dx, dy, dz = _ray(x, y, cam)
            qx, qy, qz = cam[0] + dx * d, cam[1] + dy * d, cam[2] + dz * d
            px = d / foc
            e = math.sqrt((qx - real[0]) ** 2 + (qz - real[1]) ** 2) - real[2]
            inside = e < 0
            rr = math.exp(-(e / max(.45, 2.4 * px)) ** 2) if real[2] > 1. else 0.
            sr, sg, sb = .9 * rr, .9 * rr, 1. * rr
            for j in range(len(B)):
                if B[j, 14] < .5 or B[j, 11] <= .02:
                    continue
                ex, ey, ez = B[j, 3] - B[j, 0], B[j, 4] - B[j, 1], B[j, 5] - B[j, 2]
                n = ex * ex + ey * ey + ez * ez
                u = ((qx - B[j, 0]) * ex + (qy - B[j, 1]) * ey + (qz - B[j, 2]) * ez) / n
                if u < 0 or u > 1.4:
                    continue
                gx, gy, gz = qx - B[j, 0] - ex * u, qy - B[j, 1] - ey * u, qz - B[j, 2] - ez * u
                r = math.sqrt(gx * gx + gy * gy + gz * gz)
                w = B[j, 6] + (B[j, 7] - B[j, 6]) * u
                if r < w:
                    inside = True
                k = min(1., B[j, 11]) * (.55 * math.exp(-((r - w) / max(.35, 2.2 * px)) ** 2) + .10 * (1 - _ss(w * .2, w, r)))
                sr, sg, sb = sr + B[j, 8] * k, sg + B[j, 9] * k, sb + B[j, 10] * k
            if inside:
                a[y, x, 0], a[y, x, 1], a[y, x, 2] = a2[y, x, 0], a2[y, x, 1], a2[y, x, 2]
                m[y, x] = m2[y, x]
            for j in range(len(P)):
                r = math.sqrt((qx - P[j, 0]) ** 2 + (qz - P[j, 1]) ** 2)
                w = max(P[j, 3], 2. * px)
                k = P[j, 7] * math.exp(-((r - P[j, 2]) / w) ** 2)
                sr, sg, sb = sr + P[j, 4] * k, sg + P[j, 5] * k, sb + P[j, 6] * k
            a[y, x, 0], a[y, x, 1], a[y, x, 2] = a[y, x, 0] + sr, a[y, x, 1] + sg, a[y, x, 2] + sb


@njit(**JIT_OPTS)
def _shaft(ox, oy, oz, dx, dy, dz, far, B, t, near, out):
    r_, g_, b_ = 0., 0., 0.
    for j in range(len(B)):
        if B[j, 11] <= .005:
            continue
        ex, ey, ez = B[j, 3] - B[j, 0], B[j, 4] - B[j, 1], B[j, 5] - B[j, 2]
        n = math.sqrt(ex * ex + ey * ey + ez * ez)
        ex, ey, ez = ex / n, ey / n, ez / n
        wx, wy, wz = ox - B[j, 0], oy - B[j, 1], oz - B[j, 2]
        bd, dd, ee = dx * ex + dy * ey + dz * ez, dx * wx + dy * wy + dz * wz, ex * wx + ey * wy + ez * wz
        den = max(1 - bd * bd, 1e-3)
        s = (ee - bd * dd) / den
        s = min(max(s, 0.), n)
        q = max(0., s * bd - dd)
        s = min(max(ee + q * bd, 0.), n)
        gx, gy, gz = wx + dx * q - ex * s, wy + dy * q - ey * s, wz + dz * q - ez * s
        w = B[j, 6] + (B[j, 7] - B[j, 6]) * s / n
        e = (gx * gx + gy * gy + gz * gz) / (w * w)
        if e > 5.:
            continue
        if B[j, 14] > 1.5:                                   # a cone with an edge
            k = (1 - _ss(.90, 1.02, math.sqrt(e))) * (.30 + .45 * math.sqrt(max(0., 1 - e)) + .35 * _ss(.72, .95, math.sqrt(e)))
        else:
            k = math.exp(-e * 1.9)
        k *= _ss(-.55, .45, (far - q) / w)
        k *= B[j, 11] * (B[j, 6] / w) ** .35 * min(2.2, 1 / math.sqrt(den + .06))
        if near > 0:
            k *= _ss(0., w * 1.2, q + w * .25)
        u = s / n
        p = (u - B[j, 12]) / .075
        k *= .50 + B[j, 13] * math.exp(-p * p) + .16 * math.sin(u * 60. - t * 22.)
        hot = (.55 if B[j, 14] < 1.5 else .10) * math.exp(-e * 9.)
        r_, g_, b_ = r_ + (B[j, 8] + hot) * k, g_ + (B[j, 9] + hot) * k, b_ + (B[j, 10] + hot) * k
    out[0], out[1], out[2] = r_, g_, b_


@njit(**JIT_OPTS)
def shafts(C, M, Z, cam, B, t, mirror):
    """The beams themselves, as light in the air, and in the water (mirror: how bright there)."""
    out = np.zeros(3)
    for y in range(H):
        for x in range(W):
            dx, dy, dz = _ray(2 * x + .5, 2 * y + .5, cam)
            far = Z[2 * y, 2 * x]
            _shaft(cam[0], cam[1], cam[2], dx, dy, dz, far, B, t, 1., out)
            r_, g_, b_ = out[0], out[1], out[2]
            if mirror > 0 and dy < -.004 and far < 3000. and (M[2 * y, 2 * x] == WATER or M[2 * y, 2 * x] == WIRE) and cam[1] + dy * far < .8:
                qx, qz = cam[0] + dx * far, cam[2] + dz * far
                k = 1 / (1 + far * .004)
                nx = (.040 * math.sin(qx * .31 + qz * .17 + t * 1.7) + .030 * math.sin(qx * .83 - qz * .52 - t * 2.3)) * k
                nz = (.050 * math.sin(qz * .41 - qx * .11 + t * 1.4) + .035 * math.sin(qz * 1.07 + qx * .33 + t * 2.9)) * k
                i = 1 / math.sqrt(1 + nx * nx + nz * nz)
                nx, ny, nz = nx * i, i, nz * i
                q = 2 * (dx * nx + dy * ny + dz * nz)
                ax, ay, az = dx - q * nx, dy - q * ny, dz - q * nz
                if ay > .01:
                    _shaft(qx, .1, qz, ax, ay, az, 1e5, B, t, 0., out)
                    f = 1 - abs(dy)
                    f = mirror * (.25 + .75 * f * f * f)
                    r_, g_, b_ = r_ + out[0] * f, g_ + out[1] * f, b_ + out[2] * f
            if r_ + g_ + b_ > .01:
                mat = r_ + g_ + b_ > .55
                for j in range(2):
                    for i in range(2):
                        C[2 * y + j, 2 * x + i, 0] += r_
                        C[2 * y + j, 2 * x + i, 1] += g_
                        C[2 * y + j, 2 * x + i, 2] += b_
                        if mat and M[2 * y + j, 2 * x + i] == 0:
                            M[2 * y + j, 2 * x + i] = FX


# ================================================================ the floor they dance on, and they themselves
@njit(**JIT_OPTS)
def floor(C, M, Z, cam, F, B, green, lamp, step):
    """F: 0 x, 1 z, 2-3 ahead (x, z), 4 half as wide, 5 half as deep, 6 height. A raft with tiles of light."""
    foc = cam[12]
    for y in range(H):
        for x in range(W):
            dx, dy, dz = _ray(2 * x + .5, 2 * y + .5, cam)
            if dy > -1e-4 and cam[1] > F[6] or dy < 1e-4 and cam[1] < F[6]:
                continue
            t = (F[6] - cam[1]) / dy
            if t <= 0 or t > Z[2 * y, 2 * x]:
                continue
            qx, qz = cam[0] + dx * t - F[0], cam[2] + dz * t - F[1]
            v, u = qx * F[2] + qz * F[3], -qx * F[3] + qz * F[2]
            if abs(u) > F[4] or abs(v) > F[5]:
                continue
            px = 2 * t / foc
            e = min(F[4] - abs(u), F[5] - abs(v))
            r_, g_, b_ = .010, .006, .030
            f, g = u / 4., v / 4.
            i, j = math.floor(f), math.floor(g)
            f, g = f - i, g - j
            l = _line(min(f, 1 - f, g, 1 - g) * 4., .05, px / max(abs(dy), .15))
            h = _hash(i * 1.3 + math.floor(step), j * 2.1)
            on = lamp * (.26 if h > .74 else .04) * (1 - green)
            edge = _line(e - .3, .16, px / max(abs(dy), .1))
            for q in range(len(B)):
                w = math.sqrt((B[q, 3] - F[0] - qx) ** 2 + (B[q, 5] - F[1] - qz) ** 2) / B[q, 7]
                k = .55 * B[q, 11] * math.exp(-w * w * 1.4)
                r_, g_, b_ = r_ + B[q, 8] * k, g_ + B[q, 9] * k, b_ + B[q, 10] * k
            m = _hash(i * 3.1, j * 1.7)
            c0, c1, c2 = (1., .07, .50) if m > .4 else (.05, .60, 1.)
            r_, g_, b_ = r_ + c0 * on, g_ + c1 * on, b_ + c2 * on
            k = .22 * l + 1.1 * edge
            r_, g_, b_ = r_ + k * (GX * green + .9 * (1 - green)), g_ + k * (GY * green + .16 * (1 - green)), b_ + k * (GZ * green + .7 * (1 - green))
            for jj in range(2):
                for ii in range(2):
                    C[2 * y + jj, 2 * x + ii, 0], C[2 * y + jj, 2 * x + ii, 1], C[2 * y + jj, 2 * x + ii, 2] = r_, g_, b_
                    M[2 * y + jj, 2 * x + ii] = WIRE if green > .5 else METAL
                    Z[2 * y + jj, 2 * x + ii] = t


@njit(**IN)
def _seg(px, py, ax, ay, bx, by):
    dx, dy = bx - ax, by - ay
    t = min(1., max(0., ((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy + 1e-9)))
    return math.sqrt((px - ax - dx * t) ** 2 + (py - ay - dy * t) ** 2)


@njit(**IN)
def _figure(X, Y, arms, sg, sway, hx1, hy1, hx2, hy2, f1x, f1y, f2x, f2y, thick):
    """How deep inside somebody this is, in metres (negative: outside)."""
    u, v = X / .135, (Y - 1.63) / .160
    d = (1 - math.sqrt(u * u + v * v)) * .135
    if 1.36 < Y < 1.56:
        d = max(d, .060 - abs(X))
    if .72 < Y < 1.50:
        if Y > 1.28:
            q = (Y - 1.28) / .20
            w = .250 * math.sqrt(max(0., 1 - q * q))
        elif Y > .98:
            w = .175 + .075 * (Y - .98) / .30
        else:
            w = .175 + .025 * (.98 - Y) / .26
        d = max(d, min(w - abs(X), Y - .72))
    if Y < .86:
        d = max(d, .092 - _seg(X, Y, .095, .78, f1x, f1y), .092 - _seg(X, Y, -.095, .78, f2x, f2y))
    if arms > .5:
        d = max(d, thick - _seg(X, Y, sg * .205, 1.36, sg * .42, 1.60 + .03 * sway), thick * .92 - _seg(X, Y, sg * .42, 1.60 + .03 * sway, hx1, hy1), thick * 1.18 - math.sqrt((X - hx1) ** 2 + (Y - hy1 - .05) ** 2))
    if arms > 1.5:
        d = max(d, thick - _seg(X, Y, -sg * .205, 1.36, -sg * .43, 1.58 - .03 * sway), thick * .92 - _seg(X, Y, -sg * .43, 1.58 - .03 * sway, hx2, hy2), thick * 1.18 - math.sqrt((X - hx2) ** 2 + (Y - hy2 - .05) ** 2))
    return d


@njit(**JIT_OPTS)
def folk(C, M, Z, Q, col, beat, green, tick):
    """The crowd. Q rows, the farthest first: 0-1 where the feet are in the picture (points of 270 x 480), 2-3 one metre up from there (points), 4 a metre across (points), 5 how far away, 6 7 two numbers of their own,
    8 arms (0 none, 1 one, 2 both), 9 hat, 10-12 the light on them, 13 weightless (0..1), 14 the light of the hat, 15 a sparkler in the hand. col: colours of the hats."""
    for i in range(len(Q)):
        fx, fy, ux, uy, s, far, s0, s1, arms, hat, lr, lg, lb, free, hl, spark = Q[i]
        n = math.sqrt(ux * ux + uy * uy)
        if n < 1e-3 or s < .8:
            continue
        ax, ay = ux / n, uy / n                              # up in the picture
        rx, ry = -ay, ax
        top = 2.75 if spark < .05 else 3.1
        side = 1. if spark < .05 else 1.25
        xs0, xs1 = min(fx, fx + ux * top) - side * s, max(fx, fx + ux * top) + side * s
        ys0, ys1 = min(fy, fy + uy * top) - .6 * s, max(fy, fy + uy * top) + .4 * s
        if xs1 < 0 or ys1 < 0 or xs0 > W or ys0 > H:
            continue
        sg = 1. if s0 > .5 else -1.
        sway = math.sin(PI * beat + s0 * TAU)
        kick = .5 + .5 * math.sin(PI * beat * .5 + s1 * TAU)
        stab = math.exp(-3.2 * (beat - math.floor(beat)))
        lean = (.17 * sway) * (1 - free)
        st, wide = sway * (1 - free), .13 + .09 * s1
        legs = .16 * math.sin(beat * 1.7 + s0 * 9.) * free
        f1x, f1y = wide + .08 * max(0., st) + legs + .10 * free, .05 + .20 * max(0., st) + .14 * free
        f2x, f2y = -wide - .08 * max(0., -st) + .5 * legs - .08 * free, .05 + .20 * max(0., -st)
        hx1, hy1 = sg * (.46 + .12 * sway), 2.06 + .18 * stab + .05 * sway
        hx2, hy2 = -sg * (.48 - .10 * sway), 2.00 + .16 * stab - .05 * sway
        if free > 0:
            hx1, hy1 = sg * (.46 + .20 * free + .10 * sway), 2.10 - .35 * free + .25 * kick * free
            hx2, hy2 = -sg * (.48 + .18 * free + .08 * sway), 2.04 - .45 * free + .25 * (1 - kick) * free
        aa = .5 / s
        thick = max(.070, 1.0 / s)
        rim = max(.045, 1.5 / s)
        c = int(s1 * 97) % len(col)
        for yy in range(max(0, int(ys0)), min(H, int(ys1) + 1)):
            for xx in range(max(0, int(xs0)), min(W, int(xs1) + 1)):
                if far > Z[2 * yy, 2 * xx]:
                    continue
                qx, qy = xx + .5 - fx, yy + .5 - fy
                X, Y = (qx * rx + qy * ry) / s, (qx * ax + qy * ay) / n
                X -= lean * max(0., Y - .6) * .6
                if abs(X) > side or Y < -.1 or Y > top:
                    continue
                d = _figure(X, Y, arms, sg, sway, hx1, hy1, hx2, hy2, f1x, f1y, f2x, f2y, thick)
                body, hatted, fire = d > -aa, False, 0.
                r_, g_, b_ = 0., 0., 0.
                if body:                                     # black, and the light from above along the edge
                    up = min(1., max(-.3, (d - _figure(X, Y + .035, arms, sg, sway, hx1, hy1, hx2, hy2, f1x, f1y, f2x, f2y, thick)) / .035))
                    k = (1 - _ss(0., rim, d)) * (.34 + .95 * max(0., up)) + .30 * max(0., up) * math.exp(-max(d, 0.) / .07) + .05 * max(0., 1 - max(d, 0.) / .10)
                    r_, g_, b_ = lr * k + .010, lg * k + .004, lb * k + .022
                if hat > .5:                                 # a paper cone with stripes
                    v = (Y - 1.70) / .52
                    if -.04 < v < 1.02:
                        w = .170 * (1 - v) + .012
                        e = (X - sg * .05 * v) / w
                        if abs(e) < 1 + aa * .4 / w * .2:
                            hatted = True
                            f = v * 1.7 + e * .45 + s1 * 5
                            j = c if f - math.floor(f) < .5 else (c + 1) % len(col)
                            k = hl * (1.10 - .45 * e * e)
                            r_, g_, b_ = col[j, 0] * k, col[j, 1] * k, col[j, 2] * k
                    e = math.sqrt((X - sg * .05) ** 2 + (Y - 2.24) ** 2)
                    if e < .070:
                        hatted = True
                        r_, g_, b_ = 1.2 * hl, 1.0 * hl, .85 * hl
                if spark > .05:                              # a sparkler
                    ex, ey = X - hx1 - sg * .06, Y - hy1 - .42
                    e = math.sqrt(ex * ex + ey * ey)
                    if _seg(X, Y, hx1, hy1 + .05, hx1 + sg * .06, hy1 + .42) < max(.012, .6 / s) and not body:
                        r_, g_, b_, body = .5, .36, .2, True
                    if e < .34:
                        f = (math.atan2(ey, ex) / TAU + .5) * 11.
                        g = math.floor(f)
                        w = .15 + .19 * _hash(g + 3.1 * i, tick)
                        if e < max(.07, .8 / s) or e < w and abs(f - g - .5) * TAU / 11 * e < max(.028, .6 / s) and _hash(g * 1.7 + i, tick + 5.) > .15:
                            fire = spark * (1.35 - 2.2 * e)
                if body or hatted or fire > 0:
                    if fire > 0:
                        r_, g_, b_ = 1.15 * fire, .80 * fire, .36 * fire
                    if green > 0:
                        k = (.95 * r_ + .8 * g_ + .7 * b_) if hatted or fire > 0 else (r_ + g_ + b_) * .6
                        r_, g_, b_ = r_ * (1 - green) + GX * k * green, g_ * (1 - green) + GY * k * green, b_ * (1 - green) + GZ * k * green
                    for jj in range(2):
                        for ii in range(2):
                            C[2 * yy + jj, 2 * xx + ii, 0], C[2 * yy + jj, 2 * xx + ii, 1], C[2 * yy + jj, 2 * xx + ii, 2] = r_, g_, b_
                            M[2 * yy + jj, 2 * xx + ii] = LAMP if (hatted or fire > 0) and hl > .7 and green < .5 else FOLK
                            Z[2 * yy + jj, 2 * xx + ii] = far


@njit(**JIT_OPTS)
def things(C, M, Z, Q):
    """What else floats up. Q rows: 0-1 middle in the picture (points of 270 x 480), 2 a metre (points), 3 how far away, 4 how it is turned, 5 what (0 boat, 1 house), 6-8 the light on it, 9 as wide as (narrowing: it turns about itself)."""
    for i in range(len(Q)):
        cx, cy, s, far, al, what, lr, lg, lb, nar = Q[i]
        if s < .5:
            continue
        ca, sa = math.cos(al), math.sin(al)
        big = 5.6 * s
        for yy in range(max(0, int(cy - big)), min(H, int(cy + big) + 1)):
            for xx in range(max(0, int(cx - big)), min(W, int(cx + big) + 1)):
                if far > Z[2 * yy, 2 * xx]:
                    continue
                qx, qy = (xx + .5 - cx) / s, -(yy + .5 - cy) / s
                X, Y = (qx * ca + qy * sa) / nar, -qx * sa + qy * ca
                r_, g_, b_, on = 0., 0., 0., False
                px = 1. / s
                if what < .5:                                # a Faroese rowing boat, sharp at both ends
                    q = X / 4.3
                    if abs(q) < 1:
                        q2 = q * q
                        hi, lo = .55 + 1.05 * q2 * q2 + .25 * q2, -.75 + 1.95 * q2 * q2 * abs(q) + .35 * q2
                        if lo < Y < hi:
                            on = True
                            f = (Y - lo) / max(hi - lo, .05)
                            k = .25 + .75 * f
                            wood = _line((f * 4 - math.floor(f * 4) - .5) * .22, .03, px)
                            r_, g_, b_ = .95 * k, .52 * k, .13 * k
                            r_, g_, b_ = r_ * (1 - .6 * wood), g_ * (1 - .6 * wood), b_ * (1 - .6 * wood)
                            if f > .80:
                                r_, g_, b_ = .10, .75, 1.05
                            q = 1 - _ss(0., max(.10, px * 1.2), hi - Y)
                            r_, g_, b_ = r_ + lr * q, g_ + lg * q, b_ + lb * q
                else:                                        # a red house with grass on its roof
                    roof = 5.0 - 1.02 * abs(X)
                    if abs(X) < 3.4 and -2.6 < Y < roof - 2.6 + .75:
                        on = True
                        e = roof - 2.6 + .75 - Y
                        if e < .95:                          # grass
                            k = .55 + .45 * _hash(math.floor(X * 6.), math.floor(e * 4.))
                            r_, g_, b_ = .16 * k + lr * .35, .85 * k + lg * .30, .22 * k + lb * .35
                        elif abs(X) < 3.05:
                            f = X * 1.6
                            f = f - math.floor(f)
                            k = .80 - .35 * _line((f - .5) * .6, .05, px)
                            r_, g_, b_ = 1.15 * k, .05 * k, .04 * k
                            for w in range(3):
                                wx, wy = (-1.45, -1.0) if w == 0 else (1.45, -1.0) if w == 1 else (0., .85)
                                ex, ey = abs(X - wx), abs(Y - wy)
                                if ex < .85 and ey < .80:
                                    r_, g_, b_ = 1., .95, .95
                                    if ex < .62 and ey < .58:
                                        r_, g_, b_ = 1.2, .74, .16
                        else:
                            r_, g_, b_ = .9, .85, .9
                    elif abs(X) < 3.05 and -3.3 < Y <= -2.6:  # and the stones it stood on
                        on = True
                        k = .10 + .22 * _hash(math.floor(X * 1.6 + math.floor(Y * 2.6) * .5), math.floor(Y * 2.6))
                        r_, g_, b_ = k * .8, k * .75, k * 1.2
                if on:
                    k = .40 + .60 * min(1.2, (lr + lg + lb) * .6)
                    for jj in range(2):
                        for ii in range(2):
                            C[2 * yy + jj, 2 * xx + ii, 0], C[2 * yy + jj, 2 * xx + ii, 1], C[2 * yy + jj, 2 * xx + ii, 2] = r_ * k, g_ * k, b_ * k
                            M[2 * yy + jj, 2 * xx + ii] = WALL
                            Z[2 * yy + jj, 2 * xx + ii] = far


# ================================================================ the clouds it comes out of
@njit(**IN)
def _noise(x, y):
    i, j = math.floor(x), math.floor(y)
    f, g = x - i, y - j
    f, g = f * f * (3 - 2 * f), g * g * (3 - 2 * g)
    return (_hash(i, j) * (1 - f) + _hash(i + 1, j) * f) * (1 - g) + (_hash(i, j + 1) * (1 - f) + _hash(i + 1, j + 1) * f) * g


@njit(**JIT_OPTS)
def clouds(C, M, Z, cam, q, rings, t):
    """A ceiling of cloud. q: 0 how high, 1 how thick (0..1), 2 the hole in it (m), 3 4 where the ship is (x, z), 5 its radius, 6 light, 7-9 colour near, 10-12 colour far off, 13 a ring of light running out in it (m), 14 how strong, 15 what is there without light.
    rings: how bright each of the ship's rings is."""
    if cam[1] > q[0] - 2.:
        return
    for y in range(H):
        for x in range(W):
            dx, dy, dz = _ray(2 * x + .5, 2 * y + .5, cam)
            if dy < .02:
                continue
            d = (q[0] - cam[1]) / dy
            if d > Z[2 * y, 2 * x]:
                continue
            X, Y = cam[0] + dx * d, cam[2] + dz * d
            r = math.sqrt((X - q[3]) ** 2 + (Y - q[4]) ** 2)
            u, v = X * .0125 + t * .10, Y * .0125 - t * .06
            n = .52 * _noise(u, v) + .27 * _noise(u * 2.1 + 5., v * 2.1) + .14 * _noise(u * 4.3, v * 4.3 + 9.) + .07 * _noise(u * 8.7 + 2., v * 8.7)
            n2 = .52 * _noise(u + .22, v + .22) + .27 * _noise(u * 2.1 + 5.35, v * 2.1 + .35) + .14 * _noise(u * 4.3 + .4, v * 4.3 + 9.4)
            dens = _ss(.30, .62, n) * _ss(q[2], q[2] * 1.18 + 30., r + 40. * (n - .5))
            if dens < .01:
                continue
            f = 0.
            for k in range(5):
                rho = (.0, .30, .64, .84, .95)[k] * q[5]
                e = (r - rho) / (.15 * q[5] + .10 * abs(r - rho))
                f += rings[k] * math.exp(-e * e)
            f *= q[6]
            e = (r - q[13]) / (16. + .10 * q[13])
            f += q[14] * math.exp(-e * e)
            bump = .55 + 3.2 * (n - n2 * 1.05)
            bump = min(1.6, max(.12, bump))
            k = (f * bump + q[15] * bump * math.exp(-r / 520.)) * dens * _ss(1500., 500., d)
            m = min(1., r / (3.2 * q[5]))
            r_, g_, b_ = (q[7] * (1 - m) + q[10] * m) * k, (q[8] * (1 - m) + q[11] * m) * k, (q[9] * (1 - m) + q[12] * m) * k
            o = 1 - dens * q[1]
            for jj in range(2):
                for ii in range(2):
                    C[2 * y + jj, 2 * x + ii, 0] = C[2 * y + jj, 2 * x + ii, 0] * o + r_
                    C[2 * y + jj, 2 * x + ii, 1] = C[2 * y + jj, 2 * x + ii, 1] * o + g_
                    C[2 * y + jj, 2 * x + ii, 2] = C[2 * y + jj, 2 * x + ii, 2] * o + b_
                    if k > .04 and M[2 * y + jj, 2 * x + ii] == 0:
                        M[2 * y + jj, 2 * x + ii] = 10


# ================================================================ inside
@njit(**JIT_OPTS)
def throat(C, M, Z, cam, q):
    """The way up through it. q: 0 how far we are (rings), 1 how wide it pumps, 2 heart, 3 lamps' step, 4 bend, 5 turn, 6-8 colour A, 9-11 colour B, 12 the light at the end (0 none), 13 ribs, 14 how much it has six corners, 15 how they wind, 16 how they are turned, 17 how long ago the kick was."""
    for y in range(H):
        for x in range(W):
            dx, dy, dz = _ray(2 * x + .5, 2 * y + .5, cam)
            t, hit, X, Y, z = .02, False, 0., 0., 0.
            for k in range(72):
                X, Y, z = cam[0] + dx * t, cam[1] + dy * t, cam[2] + dz * t
                s = z + q[0]
                X, Y = X - q[4] * (math.sin(s * .42) - math.sin(q[0] * .42)), Y - q[4] * .8 * (math.sin(s * .31 + 1.) - math.sin(q[0] * .31 + 1.))
                r = math.sqrt(X * X + Y * Y)
                f = s * q[13]
                f = f - math.floor(f)
                wall = 1. + q[1] * .16 * math.exp(-z * .30) - .10 * (_ss(.02, .10, f) * (1 - _ss(.36, .44, f)))
                if q[14] > 0:
                    p = (math.atan2(X, Y) + q[15] * s + q[16]) * 6 / TAU
                    p = (p - math.floor(p) - .5) * TAU / 6
                    wall *= 1 - q[14] + q[14] * .90 / math.cos(p)
                d = wall - r
                if d < .004 + .002 * t:
                    hit = True
                    break
                t += max(d * .62, .004)
                if t > 34.:
                    break
            fade = math.exp(-t * .085)
            r_, g_, b_ = 0., 0., 0.
            if hit:
                s = z + q[0]
                f = s * q[13]
                j = math.floor(f)
                f = f - j
                a = math.atan2(X, Y) / TAU + q[5] * (1. if j % 2 == 0 else -1.) * .5
                a = a - math.floor(a)
                c0, c1, c2 = (q[6], q[7], q[8]) if j % 2 == 0 else (q[9], q[10], q[11])
                rim = _line((f - .06), .022, .012 * t) + _line((f - .40), .022, .012 * t)
                h = a * 24
                i = math.floor(h)
                h = h - i
                w = (i + j * 3 + math.floor(q[3])) * .25
                on = 1. if w - math.floor(w) < .2 else .10
                plate = _ss(.04, .12, h) * (1 - _ss(.88, .96, h))
                deep = 0. if .06 < f < .40 else 1.
                k = deep * plate * _ss(.44, .52, f) * (1 - _ss(.94, 1., f)) * (.10 + 1.0 * on * q[2])
                run = math.exp(-((z - 26. * q[17]) / 1.1) ** 2) * math.exp(-q[17] * 2.5)      # the kick, as light, down the way
                k = k * (1 + 1.6 * run)
                k2 = 1.25 * rim * (.40 + .55 * q[2] + 1.5 * run)
                dark = .07 + .09 * q[2]
                r_, g_, b_ = c0 * (k + k2) + .22 * rim + .50 * dark, c1 * (k + k2) + .20 * rim + .12 * dark, c2 * (k + k2) + .24 * rim + .90 * dark
                fade *= .22 + .78 * _ss(.7, 2.6, t)          # what goes by right beside the lens goes dark before it does
                r_, g_, b_ = r_ * fade, g_ * fade, b_ * fade
            else:
                k = q[12]
                r_, g_, b_ = .9 * k, .8 * k, 1.1 * k
            for jj in range(2):
                for ii in range(2):
                    C[2 * y + jj, 2 * x + ii, 0], C[2 * y + jj, 2 * x + ii, 1], C[2 * y + jj, 2 * x + ii, 2] = r_, g_, b_
                    M[2 * y + jj, 2 * x + ii] = LAMP if r_ + g_ + b_ > 1.8 else METAL
                    Z[2 * y + jj, 2 * x + ii] = t
