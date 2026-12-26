"""The inner loops: move the points, light them, bend the picture, pick the characters."""
import math

import numpy as np
from numba import njit

from .ctl import *           # noqa: F401,F403  (names become compile-time indices)
from .ctl import CH as CELLH, CW as CELLW

NEEDLE, TRUNK, TINSEL, STAR, GIFT, BULB, BALL, SNOWM, FLOOR, SPARKM, BG, TRAIL, CROWDM, LEDM, RAYM = range(15)
MIRROR = 16                          # a point that reflects; on the page it is set like GIFT
OY = 1.10 * (1 + .6 * (TALL - 1))   # the point everything explodes from and implodes to
JIT_OPTS = dict(fastmath=True, cache=True, nogil=True, error_model='numpy')


@njit(inline="always", fastmath=True)
def _h(a, b, c):
    """Cheap repeatable noise in 0..1."""
    v = math.sin(a * 12.9898 + b * 78.233 + c * 37.719) * 43758.5453
    return v - math.floor(v)


@njit(inline="always", fastmath=True)
def _clamp(x, a, b):
    return a if x < a else b if x > b else x


@njit(inline="always", fastmath=True)
def _ss(a, b, x):
    t = _clamp((x - a) / (b - a), 0.0, 1.0)
    return t * t * (3 - 2 * t)


@njit(**JIT_OPTS)
def transform(n, nmain, nb, PA, NA, KA, DA, PB, NB, KB, DB, CCA, CCB, treeA, treeB, tier, chunk, kind, rnd, hgt,
              chrand, when, C, TR, TDX, TDY, TROT, oP, oN, oC, vis):
    w0, st = C[MIX], C[MSTAG]
    nch = len(CCA)
    cha, chs = C[CHUNK], C[CHSPIN]
    seed = int(C[CHSEED]) % 4
    cR = np.empty((nch, 9), np.float32)
    cT = np.empty((nch, 6), np.float32)
    explode = cha > 1e-4 or chs > 1e-4
    thin = C[THIN] * _clamp(cha * 1.8, 0., 1.)               # how many of the pieces go out as they fly apart
    if explode:
        for c in range(nch):
            q = chrand[seed, c]
            q2 = chrand[(seed + 1) % 4, c]
            x = CCA[c, 0] * (1 - w0) + CCB[c, 0] * w0
            y = CCA[c, 1] * (1 - w0) + CCB[c, 1] * w0
            z = CCA[c, 2] * (1 - w0) + CCB[c, 2] * w0
            dx, dy, dz = x + q[0] * .28, (y - OY) * 1.05 + .10 + q[1] * .30, z + q[2] * .28
            L = 1 / math.sqrt(dx * dx + dy * dy + dz * dz + 1e-6)
            sp = cha * (.64 + .14 * q2[3] if q[3] < .72 else .25 + 1.5 * q2[3] * q2[3])     # most of it in one shell
            cT[c, 0], cT[c, 1], cT[c, 2] = x, y, z
            cT[c, 3], cT[c, 4], cT[c, 5] = dx * L * sp, dy * L * sp, dz * L * sp
            a = chs * (.4 + 1.6 * q2[3]) * (1 if q[3] > .5 else -1)
            s, k = math.sin(a), math.cos(a)
            u, v, w = q2[0], q2[1], q2[2]
            t = 1 - k
            cR[c, 0], cR[c, 1], cR[c, 2] = k + u * u * t, u * v * t - w * s, u * w * t + v * s
            cR[c, 3], cR[c, 4], cR[c, 5] = u * v * t + w * s, k + v * v * t, v * w * t - u * s
            cR[c, 6], cR[c, 7], cR[c, 8] = u * w * t - v * s, v * w * t + u * s, k + w * w * t
    pump, brea, wave, wph, wk, stre = C[PUMP], C[BREATH], C[WAVE], C[WAVEPH], C[WAVEK], C[STRETCH]
    twist, spin = C[TWIST], C[SPIN]
    unsp, unph, orb, orbph = C[UNSP], C[UNPH], C[ORB], C[ORBPH]
    rad, ring, fall, imp, impsw = C[RAD], C[RING], C[FALL], C[IMP], C[IMPSW]
    jit, jph, vox, melt, split, grow = C[JIT], C[JITPH], C[VOX], C[MELT], C[SPLIT], C[GROW]
    cy, sy = math.cos(C[YAW]), math.sin(C[YAW])
    csp, ssp = math.cos(spin), math.sin(spin)
    slw, sln, slp = C[SLW], C[SLN], C[SLPH]
    zrot, zpiv = C[ZROT], C[ZPIV]
    ct, st_ = math.cos(C[TILT]), math.sin(C[TILT])            # leaning towards the lens or away from it
    cyt, syt = math.cos(C[YAW] + C[TILTD]), math.sin(C[YAW] + C[TILTD])
    write, lhop, lph, gleam, gph = C[WRITE], C[HOP], C[HOPPH], C[GLEAM], C[GLEAMPH]
    for i in range(n):
        r0, r1, r2, r3 = rnd[i, 0], rnd[i, 1], rnd[i, 2], rnd[i, 3]
        h = hgt[i]
        w = w0
        if w0 > 0 and w0 < 1:
            s = .55 * r0 + .45 * h
            w = _clamp(w0 * (1 + st) - s * st, 0., 1.)
            w = w * w * (3 - 2 * w)
        extra = 0.0
        if w <= 0:
            px, py, pz = PA[i, 0], PA[i, 1], PA[i, 2]
            nx, ny, nz = NA[i, 0], NA[i, 1], NA[i, 2]
            oC[i, 0], oC[i, 1], oC[i, 2] = KA[i, 0], KA[i, 1], KA[i, 2]
            tw = treeA
        elif w >= 1:
            px, py, pz = PB[i, 0], PB[i, 1], PB[i, 2]
            nx, ny, nz = NB[i, 0], NB[i, 1], NB[i, 2]
            oC[i, 0], oC[i, 1], oC[i, 2] = KB[i, 0], KB[i, 1], KB[i, 2]
            tw = treeB
        else:
            v = 1 - w
            px, py, pz = PA[i, 0] * v + PB[i, 0] * w, PA[i, 1] * v + PB[i, 1] * w, PA[i, 2] * v + PB[i, 2] * w
            nx, ny, nz = NA[i, 0] * v + NB[i, 0] * w, NA[i, 1] * v + NB[i, 1] * w, NA[i, 2] * v + NB[i, 2] * w
            for k in range(3):
                oC[i, k] = KA[i, k] * v + KB[i, k] * w
            tw = treeA * v + treeB * w
            a = math.sin(math.pi * w)
            f = 1 + C[MBULGE] * a * (.4 + 1.2 * r1)
            px, pz = px * f, pz * f
            py += C[MBULGE] * a * (r2 - .5) * .8
            extra = C[MSWIRL] * a * (.5 + r3)
        if pump != 0:
            f = pump * (1 - tw)
            px += f * (DA[i, 0] * (1 - w) + DB[i, 0] * w)
            py += f * (DA[i, 1] * (1 - w) + DB[i, 1] * w)
            pz += f * (DA[i, 2] * (1 - w) + DB[i, 2] * w)
        if zrot != 0 and tw < 1:
            a = zrot * (1 - tw)
            ca, sa = math.cos(a), math.sin(a)
            qy = py - zpiv
            px, py = ca * px - sa * qy, sa * px + ca * qy + zpiv
            nx, ny = ca * nx - sa * ny, sa * nx + ca * ny
        fresh = 1.
        if tw < 1 and write < 90:
            fresh = _clamp((write - when[i, 0]) / .07, 0., 1.)
            if fresh > 0 and fresh < 1:                       # new ink: a little loose and glowing
                f = (1 - fresh) * .10
                px, py, pz = px + (r1 - .5) * f, py + (r2 - .3) * f, pz + (r3 - .5) * f
                f = 1 + 1.6 * (1 - fresh)
                oC[i, 0], oC[i, 1], oC[i, 2] = oC[i, 0] * f, oC[i, 1] * f, oC[i, 2] * f
            f = (lph - px - .35 * math.floor(when[i, 0])) / .42
            if lhop != 0 and f * f < 9:
                py += lhop * math.exp(-f * f)
            if gleam > 0:
                f = (px * .95 + py * .35 - gph) / .15
                f = 1 + gleam * math.exp(-f * f)
                oC[i, 0], oC[i, 1], oC[i, 2] = oC[i, 0] * f, oC[i, 1] * f, oC[i, 2] * f
        ang, slide = extra, 0.0
        if tw > 0:
            k = tier[i]
            f = 1 + (TR[k] - 1) * tw
            px, pz = px * f, pz * f
            py += TDY[k] * tw
            ang += TROT[k] * tw
            slide = TDX[k] * tw
        if brea != 0 or wave != 0:
            f = 1 + brea + wave * math.sin(py * wk - wph)
            px, pz = px * f, pz * f
        py *= 1 + stre
        ang += twist * (py - 1.0)
        kd = kind[i]
        if unsp > 0 and (kd == TINSEL or kd == BULB):
            f = 1 + unsp * (.7 + .9 * h)
            px, pz = px * f, pz * f
            ang += unph + .8 * math.sin(unph * .37) * (1.4 - h)
        if orb > 0 and kd == BALL:
            f = 1 + orb * (.5 + r1)
            px, pz = px * f, pz * f
            py += orb * .5 * (r3 - .5)
            ang += orbph * (.4 + r2)
        if ang != 0:
            ca, sa = math.cos(ang), math.sin(ang)
            px, pz = ca * px + sa * pz, -sa * px + ca * pz
            nx, nz = ca * nx + sa * nz, -sa * nx + ca * nz
        if split != 0:
            t = py * 2.6
            zig = .13 * (abs(t - 2 * math.floor(t * .5) - 1) * 2 - 1)
            sd = 1.0 if px > zig else -1.0
            a = -sd * split * .55
            ca, sa = math.cos(a), math.sin(a)
            qx, qy = px, py - .30
            px, py = ca * qx - sa * qy + sd * split * .75, sa * qx + ca * qy + .30
            nx, ny = ca * nx - sa * ny, sa * nx + ca * ny
        if explode:
            c = chunk[i]
            R, T = cR[c], cT[c]
            grit = 1 - .34 * min(cha, 1.)
            qx, qy, qz = (px - T[0]) * grit, (py - T[1]) * grit, (pz - T[2]) * grit
            px = R[0] * qx + R[1] * qy + R[2] * qz + T[0] + T[3]
            py = R[3] * qx + R[4] * qy + R[5] * qz + T[1] + T[4]
            pz = R[6] * qx + R[7] * qy + R[8] * qz + T[2] + T[5]
            nx, ny, nz = (R[0] * nx + R[1] * ny + R[2] * nz, R[3] * nx + R[4] * ny + R[5] * nz,
                          R[6] * nx + R[7] * ny + R[8] * nz)
            if r0 > .965:                                 # a little loose dust between the pieces
                f = cha * (.15 + 1.3 * r3 * r3)
                px, py, pz = px + (r1 - .5) * f * 2, py + (r2 - .45) * f * 2, pz + (_h(r1, r2, 3.1) - .5) * f * 2
        if rad != 0:
            dx, dy, dz = px + (r1 - .5) * .3, py - OY + (r2 - .5) * .3, pz + (r3 - .5) * .3
            f = rad * (.25 + 1.5 * r0 * r0) / math.sqrt(dx * dx + dy * dy + dz * dz + .02)
            px, py, pz = px + dx * f, py + dy * f, pz + dz * f
        if ring != 0:
            f = 1 + ring * (.3 + 1.5 * r1) / (math.sqrt(px * px + pz * pz) + .12)
            px, pz = px * f, pz * f
            py = OY + (py - OY) / (1 + ring * 2.2)
        if imp > 0:
            t = _clamp(imp * 1.45 - .45 * r0, 0., 1.)
            f = (1 - t) * (1 - t) + .035 * (.4 + r1)
            qx, qy, qz = px, py - OY, pz
            L = math.sqrt(qx * qx + qz * qz)
            a = impsw * t * (.7 + .6 * r2) / (.35 + L * f)
            ca, sa = math.cos(a), math.sin(a)
            # Flatten into a disc on the way in.
            flat = 1 - .75 * math.sin(math.pi * _clamp(t, 0., 1.))
            stretch = 1 + .55 * math.sin(math.pi * t)
            px, pz = (ca * qx + sa * qz) * f * stretch, (-sa * qx + ca * qz) * f * stretch
            py = OY + qy * f * flat
        if fall > 0:
            py -= fall * (.45 + 1.1 * r2)
            if py < .015:
                py = .015 + .05 * r3 * r0
                px, pz = px * (1 + .25 * r1), pz * (1 + .25 * r1)
        if melt > 0:
            t = _clamp(melt * 1.6 - .6 * (1 - h) - .15 * r0, 0., 1.)
            t = t * t
            f = 1 + t * (.35 + .9 * r1) * 1.5
            px, pz = px * f, pz * f
            py = py * (1 - t) + t * .06 * r3
        if jit > 0:
            a, b = r0 * 40 + jph, r1 * 40 - jph * .83
            px += jit * (math.sin(a + py * 3.1) + .5 * math.sin(b * 1.7))
            py += jit * (math.sin(b + pz * 2.7) + .5 * math.sin(a * 1.3))
            pz += jit * (math.sin(a * .9 + px * 2.9) + .5 * math.sin(b * 1.9))
        if vox > 0 and kd != STAR:
            px = (math.floor(px / vox) + .5) * vox + (r1 - .5) * vox * .94
            py = (math.floor(py / vox) + .5) * vox + (r2 - .5) * vox * .94
            pz = (math.floor(pz / vox) + .5) * vox + (r3 - .5) * vox * .94
            # Push each point onto the nearest-facing side of its block.
            ax, ay, az = abs(nx), abs(ny), abs(nz)
            if ax > ay and ax > az:
                nx, ny, nz = math.copysign(1., nx), 0., 0.
                px = (math.floor(px / vox) + .5 + nx * .5) * vox
            elif ay > az:
                nx, ny, nz = 0., math.copysign(1., ny), 0.
                py = (math.floor(py / vox) + .5 + ny * .5) * vox
            else:
                nx, ny, nz = 0., 0., math.copysign(1., nz)
                pz = (math.floor(pz / vox) + .5 + nz * .5) * vox
        px, pz = csp * px + ssp * pz, -ssp * px + csp * pz
        nx, nz = csp * nx + ssp * nz, -ssp * nx + csp * nz
        if slide != 0:
            px += slide * cy
            pz += slide * sy
        if st_ != 0:
            f, qy = -syt * px + cyt * pz, py - OY              # towards the lens, up
            t = st_ * qy + ct * f - f
            px, pz, py = px - syt * t, pz + cyt * t, OY + ct * qy - st_ * f
            f = -syt * nx + cyt * nz
            t = st_ * ny + ct * f - f
            nx, nz, ny = nx - syt * t, nz + cyt * t, ct * ny - st_ * f
        oP[i, 0], oP[i, 1], oP[i, 2] = px, py, pz
        oN[i, 0], oN[i, 1], oN[i, 2] = nx, ny, nz
        vis[i] = 1 if h <= grow + .02 * (r2 - .5) and fresh > 0 else 0
        if thin > 0 and _h(chunk[i], 5.3, 1.7) < thin:
            vis[i] = 0
        if slw < .999 and i < nmain + nb:
            t = h * sln - slp
            if t - math.floor(t) > slw:
                vis[i] = 0


# cam: cosY sinY cosP sinP dist focal cx cy cosR sinR tx ty tz rock bend lift movex scale
@njit(inline="always", fastmath=True)
def _view(x, y, z, cam):
    """World to camera: x right, y up, depth along the view."""
    s = cam[17]
    x, y, z = x * s, y * s + cam[15], z * s
    x1 = cam[0] * x + cam[1] * z
    z1 = -cam[1] * x + cam[0] * z
    if cam[13] != 0 or cam[14] != 0:
        a = cam[13] + cam[14] * y
        c, q = math.cos(a), math.sin(a)
        x1, y = c * x1 - q * y, q * x1 + c * y
    x1 += cam[16]
    x1, y, z1 = x1 - cam[10], y - cam[11], z1 - cam[12]
    y2 = cam[2] * y - cam[3] * z1
    z2 = cam[3] * y + cam[2] * z1
    return x1, y2, cam[4] - z2


@njit(inline="always", fastmath=True)
def _screen(x, y, d, cam):
    k = cam[5] / d
    X, Y = x * k, y * k
    return cam[6] + cam[8] * X - cam[9] * Y, cam[7] - (cam[9] * X + cam[8] * Y), k


@njit(inline="always", fastmath=True)
def _fire(h, heat):
    """Blend of the show's three heat colours, h in 0..1."""
    if h < .5:
        t = h * 2
        return heat[0, 0] * t, heat[0, 1] * t, heat[0, 2] * t
    t = (h - .5) * 2
    if t < .5:
        t *= 2
        return (heat[0, 0] * (1 - t) + heat[1, 0] * t, heat[0, 1] * (1 - t) + heat[1, 1] * t,
                heat[0, 2] * (1 - t) + heat[1, 2] * t)
    t = t * 2 - 1
    return (heat[1, 0] * (1 - t) + heat[2, 0] * t, heat[1, 1] * (1 - t) + heat[2, 1] * t,
            heat[1, 2] * (1 - t) + heat[2, 2] * t)


# Lamps the mirrors catch: direction (right, up, towards the lens), tightness, strength, which colour (-1 white), which drum.
LAMPS = np.array([
    (-.52, .66, .54, 26., 2.3, -1, 0), (.74, .34, .58, 60., 1.7, 0, 1), (-.86, -.10, .50, 60., 1.6, 1, 2), (.10, -.72, .69, 60., 1.4, 2, 1),
    (.40, .86, .30, 60., 1.7, 1, 2), (-.18, .30, .94, 90., 1.5, 2, 1), (.93, -.30, .20, 40., 1.5, 2, 2), (-.62, -.62, .48, 60., 1.4, 0, 1),
    (-.95, .30, .05, 30., 1.4, 0, 1), (.50, -.50, .70, 90., 1.2, 3, 2), (.0, .99, -.1, 20., 1.0, -1, 0), (.62, .05, -.78, 16., 1.2, 1, 0),
    (-.62, .1, -.78, 16., 1.2, 2, 0)], np.float32)
LAMPS[:, :3] /= np.linalg.norm(LAMPS[:, :3], axis=1, keepdims=True)


@njit(inline="always", fastmath=True)
def _room(rx, ry, rz, lamps, cols, glow, kick, snare, hat):
    """What a mirror pointing that way sees: the dark hall, the glow along the horizon, the lamps."""
    n = len(cols)
    up = _ss(-.25, .9, ry)
    hor = math.exp(-(ry * 3.2 + .35) ** 2)
    r = .050 + .10 * up + glow[0] * hor * 5.
    g = .052 + .11 * up + glow[1] * hor * 5.
    b = .075 + .16 * up + glow[2] * hor * 5.
    for j in range(len(lamps)):
        q = rx * lamps[j, 0] + ry * lamps[j, 1] + rz * lamps[j, 2]
        if q < .5:
            continue
        q = math.exp((q - 1) * lamps[j, 3]) * lamps[j, 4]
        if q < .01:
            continue
        w = int(lamps[j, 6])
        q *= 1 + (.9 * kick if w == 0 else 1.3 * snare if w == 1 else .7 * hat)
        c = int(lamps[j, 5])
        if c < 0:
            r, g, b = r + 1.05 * q, g + 1.0 * q, b + 1.08 * q
        else:
            c = c % n
            w = .16 * q
            r, g, b = r + cols[c, 0] * q + w, g + cols[c, 1] * q + w, b + cols[c, 2] * q + w
    return r, g, b


@njit(**JIT_OPTS)
def splat(n, step, P, N, Col, vis, kind, size, rnd, near, nearw, LC, C, cam, ox, oz, gain, look, heat, lamps, cols, glow, zb, rgb, mat):
    """look: rows are key colour, ambient colour, rim colour, light direction, scan colour."""
    lx, ly, lz = look[3, 0], look[3, 1], look[3, 2]
    tl, amb, lg, ht, gl, rim = C[TREEL] * gain, C[AMB], C[LG], C[HEAT], C[GLIT], C[RIM]
    loose = _clamp((C[CHUNK] + C[RAD] + C[IMP]) * 2.0, 0., 1.)
    scan, scw = C[SCAN], C[SCANW]
    starl = C[STARL]
    fr = C[FRAME]
    big = 1.0 if step == 1 else math.sqrt(step)
    for i in range(0, n, step):
        if vis[i] == 0:
            continue
        x, y, d = _view(P[i, 0] + ox, P[i, 1], P[i, 2] + oz, cam)
        if d < .16:
            continue
        sx, sy, k = _screen(x, y, d, cam)
        if sx < -4 or sy < -4 or sx > SW + 4 or sy > SH + 4:
            continue
        s = size[i] * k * big * cam[17] * FULL
        q = int(s + rnd[i, 0] * .9)
        q = 1 if q < 1 else 9 if q > 9 else q
        x0, y0 = int(sx - q * .5 + .5), int(sy - q * .5 + .5)
        x1, y1 = min(SW, x0 + q), min(SH, y0 + q)
        x0, y0 = max(0, x0), max(0, y0)
        hit = False
        for yy in range(y0, y1):
            for xx in range(x0, x1):
                if d < zb[yy, xx]:
                    hit = True
                    break
            if hit:
                break
        if not hit:
            continue
        nx = cam[0] * N[i, 0] + cam[1] * N[i, 2]
        nz = -cam[1] * N[i, 0] + cam[0] * N[i, 2]
        ny = N[i, 1]
        f = nx * lx + ny * ly + nz * lz
        f = f * (1 - loose) + abs(f) * loose
        diff = .16 + .84 * f if f > 0 else .16 + .10 * f
        fog = 1 / (1 + C[FOG] * max(0., d - 3.2) ** 2)
        kd = kind[i]
        r, g, b = Col[i, 0], Col[i, 1], Col[i, 2]
        lr = (look[0, 0] * diff + look[1, 0] * amb) * tl
        lgn = (look[0, 1] * diff + look[1, 1] * amb) * tl
        lb = (look[0, 2] * diff + look[1, 2] * amb) * tl
        r, g, b = r * lr, g * lgn, b * lb
        if kd == MIRROR:                                      # it shows what it faces
            ny2, nz2 = cam[2] * ny - cam[3] * nz, cam[3] * ny + cam[2] * nz
            q = 1 / math.sqrt(x * x + y * y + d * d)
            ix, iy, iz = x * q * (1 - loose), y * q * (1 - loose), -d * q
            iz = -math.sqrt(max(0., 1 - ix * ix - iy * iy)) if loose > 0 else iz
            q = 2 * (ix * nx + iy * ny2 + iz * nz2)
            mr, mg, mb = _room(ix - q * nx, iy - q * ny2, iz - q * nz2, lamps, cols, glow, C[KICK], C[SNARE], C[HAT])
            q = C[GLOSS]
            t = q * tl * 1.15
            r, g, b = r * (1 - q) + mr * Col[i, 0] * t, g * (1 - q) + mg * Col[i, 1] * t, b * (1 - q) + mb * Col[i, 2] * t
            kd = GIFT
        elif kd == TINSEL and gl > 0:
            t = _h(i * .013, math.floor(fr * .25 + rnd[i, 1] * 8), .7)
            if t > .93:
                t = (t - .93) * 34 * gl
                r, g, b = r * (1 + t) + .25 * t, g * (1 + t) + .22 * t, b * (1 + t) + .16 * t
        elif kd == STAR:
            r, g, b = (r + Col[i, 0] * .55) * starl, (g + Col[i, 1] * .55) * starl, (b + Col[i, 2] * .55) * starl
        j = near[i]
        w = nearw[i] * lg
        if w > .004:
            r += LC[j, 0] * w * (.25 + Col[i, 0])
            g += LC[j, 1] * w * (.25 + Col[i, 1])
            b += LC[j, 2] * w * (.25 + Col[i, 2])
        if rim > 0:
            t = 1 - abs(nz)
            t = t * t * t * rim * (.35 + .65 * tl)
            r += look[2, 0] * t
            g += look[2, 1] * t
            b += look[2, 2] * t
        if ht > 0:
            t = _clamp(ht * (.45 + .9 * rnd[i, 2]) - .15, 0., 1.)
            if t > 0:
                hr, hg, hb = _fire(t, heat)
                a = 1 + 1.6 * t
                r, g, b = r * (1 - t * .6) + hr * a, g * (1 - t * .6) + hg * a, b * (1 - t * .6) + hb * a
        if scan > -5:
            t = abs(P[i, 1] - scan)
            if t < scw:
                t = 1 - t / scw
                r += look[4, 0] * t * 1.6
                g += look[4, 1] * t * 1.6
                b += look[4, 2] * t * 1.6
        r, g, b = r * fog, g * fog, b * fog
        for yy in range(y0, y1):
            for xx in range(x0, x1):
                if d < zb[yy, xx]:
                    zb[yy, xx] = d
                    rgb[yy, xx, 0] = r
                    rgb[yy, xx, 1] = g
                    rgb[yy, xx, 2] = b
                    mat[yy, xx] = kd


@njit(**JIT_OPTS)
def glass_balls(P, R, col, vis, C, cam, ox, oz, look, heat, zb, rgb, mat):
    """Glossy baubles, drawn as true spheres so they can fly past the lens."""
    ht, og = C[HEAT], C[OGLOW]
    t0 = C[SPIN] * 1.3 + C[YAW]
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
        x0, x1 = max(0, int(sx - q)), min(SW - 1, int(sx + q) + 1)
        y0, y1 = max(0, int(sy - q)), min(SH - 1, int(sy + q) + 1)
        r0, g0, b0 = col[j, 0], col[j, 1], col[j, 2]
        iq = 1 / q
        kind = j % 4
        fog = 1 / (1 + C[FOG] * max(0., d - 3.2) ** 2)
        for yy in range(y0, y1 + 1):
            v = -(yy + .5 - sy) * iq
            for xx in range(x0, x1 + 1):
                u = (xx + .5 - sx) * iq
                e = u * u + v * v
                if e > 1:
                    continue
                w = math.sqrt(1 - e)
                z = d - w * rr
                if z >= zb[yy, xx]:
                    continue
                f = u * look[3, 0] + v * look[3, 1] + w * look[3, 2]
                diff = .20 + .85 * max(0., f)
                # Mirror direction against the key light and a soft window.
                s = max(0., 2 * f * w - look[3, 2])
                s2 = s * s
                s4 = s2 * s2
                spec = s4 * s4 * s4 * 1.9
                fres = (1 - w) ** 3
                r, g, b = r0, g0, b0
                if q > 3:
                    if kind == 1 and abs(v - .1 * math.sin((u + t0) * 6)) < .20:
                        r, g, b = .95, .93, .88
                    elif kind == 2 and abs(abs(v) - .45) < .12:
                        r, g, b = 1., .82, .40
                    elif kind == 3 and math.sin((math.atan2(u, w) + t0) * 5) * math.cos(v * 4) > .55:
                        r, g, b = .95, .93, .88
                sky = .10 + .30 * max(0., v)
                r = r * diff + spec + fres * look[2, 0] * .9 + r0 * (sky * .5 + og)
                g = g * diff + spec + fres * look[2, 1] * .9 + g0 * (sky * .5 + og)
                b = b * diff + spec + fres * look[2, 2] * .9 + b0 * (sky * .5 + og)
                if ht > 0:
                    a = ht * .5
                    r, g, b = r + heat[1, 0] * a, g + heat[1, 1] * a, b + heat[1, 2] * a
                zb[yy, xx] = z
                rgb[yy, xx, 0], rgb[yy, xx, 1], rgb[yy, xx, 2] = r * fog, g * fog, b * fog
                mat[yy, xx] = BALL


@njit(**JIT_OPTS)
def glow_lights(P, vis, LC, C, cam, ox, oz, zb, rgb, mat):
    """Bulbs: a hot core plus light spilling over whatever is around it."""
    for j in range(len(P)):
        if vis[j] == 0:
            continue
        r, g, b = LC[j, 0], LC[j, 1], LC[j, 2]
        e = max(r, g, b)
        if e < .03:
            continue
        x, y, d = _view(P[j, 0] + ox, P[j, 1], P[j, 2] + oz, cam)
        if d < .3:
            continue
        sx, sy, k = _screen(x, y, d, cam)
        q = .050 * k * C[BSC] * (.55 + .45 * min(e, 2.)) * cam[17]
        if sx < -q or sy < -q or sx > SW + q or sy > SH + q:
            continue
        ix, iy = int(sx), int(sy)
        seen = 1.0
        if 0 <= ix < SW and 0 <= iy < SH and zb[iy, ix] < d - .05:
            seen = .16
        fog = seen / (1 + C[FOG] * 1.1 * max(0., d - 3.2) ** 2)
        q = min(q, 60.)
        x0, x1 = max(0, int(sx - q)), min(SW - 1, int(sx + q) + 1)
        y0, y1 = max(0, int(sy - q)), min(SH - 1, int(sy + q) + 1)
        iq = 1 / max(q, .8)
        for yy in range(y0, y1 + 1):
            for xx in range(x0, x1 + 1):
                a = ((xx + .5 - sx) ** 2 + (yy + .5 - sy) ** 2) * iq * iq
                if a > 1:
                    continue
                a = 1 - a
                core = 1.0 if a > .80 and seen == 1. else 0.
                f = (a * a * C[HALO] + core * 1.9) * fog
                w = core * .16 * fog * e
                rgb[yy, xx, 0] += r * f + w
                rgb[yy, xx, 1] += g * f + w
                rgb[yy, xx, 2] += b * f + w
                if core > 0:
                    mat[yy, xx] = BULB


@njit(**JIT_OPTS)
def flames(P, lit, C, cam, zb, rgb, mat):
    """Candle flames: teardrops of light that lean and flicker. lit: 0 out, 1 burning, more flares up."""
    t = C[BEAT]
    for j in range(len(P)):
        e = lit[j]
        if e < .02:
            continue
        x, y, d = _view(P[j, 0], P[j, 1], P[j, 2], cam)
        if d < .3:
            continue
        sx, sy, k = _screen(x, y, d, cam)
        k = k * cam[17]
        h = (.34 * min(e, 1.) ** .6 + .20 * max(0., e - 1)) * k * (1 + .07 * math.sin(t * 13 + j * 2.1))
        w = .085 * k * (.45 + .55 * min(e, 1.4))
        lean = .30 * math.sin(t * 4.3 + j * 1.9) + .16 * math.sin(t * 9.1 + j)
        R = .95 * k * (.4 + .6 * min(e, 1.6))
        my = sy - h * .4
        g = .34 * min(e, 1.8)
        for yy in range(max(0, int(my - R)), min(SH, int(my + R) + 2)):
            for xx in range(max(0, int(sx - R)), min(SW, int(sx + R) + 2)):
                dx, dy = xx + .5 - sx, sy - yy - .5
                a = 1 - (dx * dx + (yy + .5 - my) ** 2) / (R * R)
                if a > 0:                                     # the light it throws on everything around it
                    a = a * a * a * a * g
                    rgb[yy, xx, 0] += 1.0 * a
                    rgb[yy, xx, 1] += .52 * a
                    rgb[yy, xx, 2] += .16 * a
                v = dy / h
                if v < -.05 or v >= 1 or d > zb[yy, xx] + .15:
                    continue
                u = abs(dx - lean * h * v * v * .4) / (w * 2.05 * math.sqrt(v + .05) * (1 - v) + 1e-3)
                if u > 1:
                    continue
                q = (1 - u) * (1.15 - .55 * v)
                hot, mid = _ss(.30, .62, q), _ss(.0, .34, q)
                r1 = 1.55 + .5 * mid
                g1 = .50 + .85 * mid + .55 * hot
                b1 = .08 + .30 * mid + .95 * hot
                f = _ss(.02, .22, v)                          # blue at the wick
                rgb[yy, xx, 0] = r1 * f + .25 * (1 - f)
                rgb[yy, xx, 1] = g1 * f + .32 * (1 - f)
                rgb[yy, xx, 2] = b1 * f + .95 * (1 - f)
                zb[yy, xx] = d
                mat[yy, xx] = BULB


@njit(**JIT_OPTS)
def snow_and_sparks(sn, sr, spd, spr, C, cam, snowcol, heat, zb, rgb, mat):
    amount, ph, wx = C[SNOW], C[SNOWPH], C[SNOWX]
    m = int(len(sn) * min(1., amount))
    for i in range(m):
        r0, r1 = sr[i, 0], sr[i, 1]
        y = sn[i, 1] - ph * (.55 + .9 * r0)
        y = y - 5.2 * math.floor(y / 5.2) - .6
        x = sn[i, 0] + wx * (.6 + .8 * r1) + .12 * math.sin(ph * 2 + r1 * 40)
        x = x + 4 - 8 * math.floor((x + 4) / 8) - 4
        z = sn[i, 2]
        a, b, d = _view(x, y, z, cam)
        if d < .25:
            continue
        sx, sy, k = _screen(a, b, d, cam)
        if sx < 0 or sy < 0 or sx >= SW - 1 or sy >= SH - 1:
            continue
        q = int((.021 if BIG else .012) * k * (.6 + r0) + .6)
        q = 1 if q < 1 else 5 if q > 5 else q
        f = (.35 + .65 * r1) * _clamp(2.2 / d, .15, 1.1)
        for yy in range(int(sy), min(SH, int(sy) + q)):
            for xx in range(int(sx), min(SW, int(sx) + q)):
                if d < zb[yy, xx]:
                    rgb[yy, xx, 0] += snowcol[0] * f
                    rgb[yy, xx, 1] += snowcol[1] * f
                    rgb[yy, xx, 2] += snowcol[2] * f
                    if mat[yy, xx] == BG or mat[yy, xx] == FLOOR:
                        mat[yy, xx] = SNOWM
    e, t = C[SPARK], C[SPARKT]
    if e <= 0.01:
        return
    for i in range(len(spd)):
        s = 1.2 + 6.5 * spr[i, 0] * spr[i, 0]
        life = .35 + 1.4 * spr[i, 1]
        if t > life:
            continue
        f = e * (1 - t / life)
        hr, hg, hb = _fire(_clamp(f * 1.2, 0., 1.), heat)
        for c in range(5):
            u = max(0., t - c * .012)
            p = s * (1 - math.exp(-3.2 * u)) / 3.2 * 1.9
            x, y, z = spd[i, 0] * p, OY + spd[i, 1] * p - .9 * u * u, spd[i, 2] * p
            if y < .02:
                y = .02 + (.02 - y) * .35
            a, b, d = _view(x, y, z, cam)
            if d < .2:
                break
            sx, sy, k = _screen(a, b, d, cam)
            if sx < 0 or sy < 0 or sx >= SW - 1 or sy >= SH - 1:
                continue
            ix, iy = int(sx), int(sy)
            if d < zb[iy, ix]:
                w = f * 1.7 * (1 - c * .17)
                for xx in range(ix, ix + 2):
                    rgb[iy, xx, 0] += hr * w
                    rgb[iy, xx, 1] += hg * w
                    rgb[iy, xx, 2] += hb * w
                    if mat[iy, xx] != BALL:
                        mat[iy, xx] = SPARKM


@njit(**JIT_OPTS)
def strokes(seg, col, width, C, cam, zb, rgb, mat, m):
    """Thin lit lines in space: birds, reins, beams."""
    for i in range(len(seg)):
        x0, y0, d0 = _view(seg[i, 0], seg[i, 1], seg[i, 2], cam)
        x1, y1, d1 = _view(seg[i, 3], seg[i, 4], seg[i, 5], cam)
        if d0 < .3 or d1 < .3:
            continue
        ax, ay, k0 = _screen(x0, y0, d0, cam)
        bx, by, k1 = _screen(x1, y1, d1, cam)
        L = max(abs(bx - ax), abs(by - ay))
        if L > 900:
            continue
        s = int(L) + 1
        q = max(1, min(6, int(width[i] * k0 + .5)))
        for j in range(s + 1):
            t = j / s
            sx, sy, d = ax + (bx - ax) * t, ay + (by - ay) * t, d0 + (d1 - d0) * t
            for yy in range(int(sy), int(sy) + q):
                for xx in range(int(sx), int(sx) + q):
                    if 0 <= yy < SH and 0 <= xx < SW and d < zb[yy, xx]:
                        zb[yy, xx] = d
                        rgb[yy, xx, 0], rgb[yy, xx, 1], rgb[yy, xx, 2] = col[i, 0], col[i, 1], col[i, 2]
                        mat[yy, xx] = m


@njit(inline="always", fastmath=True)
def _bend(d, trav, amp):
    """How far the tunnel has wandered sideways at distance d."""
    a, b = .31 * trav, .23 * trav + 1.
    return (amp * (math.sin(a + .31 * d) - math.sin(a) - .31 * d * math.cos(a)),
            amp * (math.sin(b + .23 * d) - math.sin(b) - .23 * d * math.cos(b)))


@njit(**JIT_OPTS)
def wreaths(C, cam, needle, tinsel, lights, flare, heat, zb, rgb, mat):
    """Inside an endless line of wreaths, lit bulbs streaming past the lens."""
    F, trav, amp, R = cam[5], C[TUNPH], C[TUNB], C[TUNR]
    sp, nb, rot, beat = C[TUNW], 11., C[TUNSP], C[BEAT]
    sn, kk, ht = C[SNARE], C[KICK], C[HEAT]
    nl = len(lights)
    bend = np.empty((1024, 2), np.float32)
    for i in range(1024):
        bend[i, 0], bend[i, 1] = _bend(i * .04, trav, amp)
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
            fog = math.exp(-.17 * d)
            v = (d + trav) / sp
            n = math.floor(v)
            f = (v - n - .5) * 2                              # -1..1 across one wreath
            sgn = 1. if int(n) % 2 == 0 else -1.
            a = math.atan2(y, x) + sgn * rot + n * .37
            u = a / 6.28318
            u -= math.floor(u)
            lump = .60 + .07 * math.sin(u * 6.28318 * 13 + n) + .05 * math.sin(u * 6.28318 * 29)
            e = abs(f) / lump
            r = g = b = 0.
            m = NEEDLE
            if e < 1:
                h = math.sqrt(1 - e * e)
                # Needles lean along the wreath; far away they melt into a tone.
                fine = _clamp(1.5 - d * .16, 0., 1.)
                t = _h(math.floor(u * 230 + f * 9), math.floor(f * 6 + u * 60), n) * fine + .5 * (1 - fine)
                k = (.16 + .84 * h) * (.35 + 1.25 * t * t)
                mix = _clamp(h * .7 + t * .5, 0., 1.)
                r = (needle[0, 0] * (1 - mix) + needle[1, 0] * mix) * k
                g = (needle[0, 1] * (1 - mix) + needle[1, 1] * mix) * k
                b = (needle[0, 2] * (1 - mix) + needle[1, 2] * mix) * k
                w = u * 5 + f * .42 + n * .13                 # tinsel wound around it
                w = abs(w - math.floor(w) - .5)
                if w < .085:
                    t = (.45 + .9 * t) * (.4 + .6 * h)
                    r, g, b = tinsel[0] * t, tinsel[1] * t, tinsel[2] * t
                    m = TINSEL
            # Bulbs, one colour chase per wreath.
            w = u * nb
            j = math.floor(w)
            da = (w - j - .5) / nb * 6.28318 * R
            dv = f * sp * .5 - .10 * math.sin(j * 2.4)
            s2 = da * da + dv * dv
            r, g, b = r * 1.7 * fog, g * 1.7 * fog, b * 1.7 * fog
            c = int(j + n * 3) % nl
            c = c + nl if c < 0 else c
            t = n * .25 + beat * .5
            if s2 < .10:
                on = .30 + 1.5 * math.exp(-2.6 * (t - math.floor(t))) + .8 * sn
                glow = (math.exp(-s2 / .0026) * 2.2 + math.exp(-s2 / .018) * .50) * on * fog * 1.9
                r, g, b = r + lights[c, 0] * glow, g + lights[c, 1] * glow, b + lights[c, 2] * glow
                if s2 < .0036:
                    m = BULB
            # Light at the far end.
            t = _ss(10., 30., d) * (.35 + .8 * kk + .5 * sn)
            r, g, b = r + flare[0] * t, g + flare[1] * t, b + flare[2] * t
            if ht > 0:
                t = _clamp(ht * (.3 + .9 * _h(n, j, 3.)), 0., 1.) * fog * 1.6
                hr, hg, hb = _fire(t, heat)
                r, g, b = r + hr, g + hg, b + hb
            rgb[yy, xx, 0], rgb[yy, xx, 1], rgb[yy, xx, 2] = r, g, b
            mat[yy, xx] = m
            zb[yy, xx] = d


@njit(**JIT_OPTS)
def beams(seg, col, wid, C, cam, zb, rgb, mat):
    """Light through haze: lasers and spotlights. col rows: r g b strength."""
    t0 = C[FRAME] * .021
    for i in range(len(seg)):
        e = col[i, 3]
        if e < .01:
            continue
        x0, y0, d0 = _view(seg[i, 0], seg[i, 1], seg[i, 2], cam)
        x1, y1, d1 = _view(seg[i, 3], seg[i, 4], seg[i, 5], cam)
        w0, w1 = wid[i, 0], wid[i, 1]
        near = .30
        if d0 < near and d1 < near:
            continue
        u0, u1 = 0., 1.
        if d1 < near:
            u1 = (d0 - near) / (d0 - d1)
        elif d0 < near:
            u0 = (near - d0) / (d1 - d0)
        ax, ay, k0 = _screen(x0 + (x1 - x0) * u0, y0 + (y1 - y0) * u0, d0 + (d1 - d0) * u0, cam)
        bx, by, k1 = _screen(x0 + (x1 - x0) * u1, y0 + (y1 - y0) * u1, d0 + (d1 - d0) * u1, cam)
        q0, q1 = (w0 + (w1 - w0) * u0) * k0 * .5 + .55, (w0 + (w1 - w0) * u1) * k1 * .5 + .55
        dx, dy = bx - ax, by - ay
        L = math.sqrt(dx * dx + dy * dy)
        if L < 1:
            continue
        steep = abs(dy) > abs(dx)
        # Keep only the stretch that crosses the screen.
        lo, hi = 0., 1.
        for a, d, m in ((ax, dx, SW), (ay, dy, SH)):
            pad = 30.
            if abs(d) < 1e-3:
                if a < -pad or a > m + pad:
                    hi = -1.
                continue
            p, q = (-pad - a) / d, (m + pad - a) / d
            if p > q:
                p, q = q, p
            lo, hi = max(lo, p), min(hi, q)
        if hi <= lo:
            continue
        n = int((abs(dy) if steep else abs(dx)) * (hi - lo)) + 1
        slant = L / max(1e-3, abs(dy) if steep else abs(dx))
        i0, i1 = k0 / cam[5], k1 / cam[5]
        for j in range(n + 1):
            s = lo + (hi - lo) * j / n
            x, y = ax + dx * s, ay + dy * s
            inv = i0 + (i1 - i0) * s
            d = 1 / max(inv, 1e-4)
            u = u0 + (u1 - u0) * _clamp((s * i1) / max(1e-6, inv), 0., 1.)
            q = q0 + (q1 - q0) * s
            haze = .72 + .28 * math.sin(u * 17 - t0 * 3 + i * 2.1) * math.sin(u * 7.3 + t0 * 1.7 + i)
            f = e * (1 - .72 * u) * haze / (1 + .10 * max(0., q - 2.5))
            r = int(q * slant * 1.9 + 1)
            r = 90 if r > 90 else r
            iq = 1 / (q * slant)
            for k in range(-r, r + 1):
                if steep:
                    yy, xx = int(y), int(x) + k
                    o = xx + .5 - x
                else:
                    yy, xx = int(y) + k, int(x)
                    o = yy + .5 - y
                if xx < 0 or yy < 0 or xx >= SW or yy >= SH or d > zb[yy, xx]:
                    continue
                o *= iq
                g = f * math.exp(-o * o * 1.25)
                if g < .004:
                    continue
                w = g * g * .35
                rgb[yy, xx, 0] += col[i, 0] * g + w
                rgb[yy, xx, 1] += col[i, 1] * g + w
                rgb[yy, xx, 2] += col[i, 2] * g + w
                if g > .06 and (mat[yy, xx] == BG or mat[yy, xx] == FLOOR):
                    mat[yy, xx] = TRAIL


@njit(inline="always", fastmath=True)
def _seg(px, py, ax, ay, bx, by):
    """Distance from a point to a line segment, and how far along it."""
    dx, dy = bx - ax, by - ay
    t = _clamp(((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy + 1e-3), 0., 1.)
    return math.sqrt((px - ax - dx * t) ** 2 + (py - ay - dy * t) ** 2), t


@njit(**JIT_OPTS)
def crowd(people, C, haze, stick, snap, comp, omat):
    """Ravers cut out black against lit haze along the bottom of the frame.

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
            f = (.050 if row == 0 else .038) * up + .10 * lit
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
                if BIG and body:                            # stage light along the edge of hair and shoulders, a knitted jumper
                    q = max(1 - u * u - v * v, 1 - abs(u2) if v2 > 0 else 1 - u2 * u2 - v2 * v2)
                    q = 1 + 2.6 * (1 - _ss(0., .42, q))
                    if v > 1.1 and int(yy / 5 + s0 * 7) % 3 == 0 and (xx + int(yy / 5) * 3) % 6 < 3:
                        q += 1.4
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
                    if glow:
                        d2, t = _seg(px, py, hx - r * 1.1, hh - r * 1.0, hx + r * 1.0, hh + r * .4)
                        if d2 < r * .28:
                            body = True
                            R, G, B = stick[c, 0] * 1.5, stick[c, 1] * 1.5, stick[c, 2] * 1.5
                if hat:
                    w = (.46 if BIG else .30) + .80 * lit
                    lean = 1. if s0 > .5 else -1.
                    v3 = (hy - r * .50 - py) / (r * 2.05)              # 0 brim .. 1 tip
                    if -.15 < v3 < .14 and abs(px - x) < r * 1.18:
                        body = True
                        R, G, B = 1.0 * w, 1.0 * w, 1.08 * w
                    elif .14 <= v3 < 1:
                        off = r * 1.25 * v3 * v3 * lean
                        if abs(px - x - off) < r * 1.0 * (1 - v3) ** .8:
                            body = True
                            R, G, B = 1.0 * w, .04 * w, .06 * w
                    dx, dy = px - (x + r * 1.32 * lean), py - (hy - r * 2.42)
                    if dx * dx + dy * dy < r * r * .18:
                        body = True
                        R, G, B = 1.0 * w, 1.0 * w, 1.08 * w
                if shoots:
                    ax, ay = px - hx, py - (hh - r * .60)
                    if abs(ax) < r * 1.55 and abs(ay) < r * 1.0:
                        body = True
                        if abs(ax) < r * 1.10 and abs(ay) < r * .64:       # its little screen shows the tree
                            q = (ay / (r * .64) + .85) / 1.7
                            if q > 0 and abs(ax) < r * .52 * q:
                                R, G, B = .12, .95, .25
                            else:
                                R, G, B = .10, .16, .34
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
        y1 = int(SH - (46 + 6 * a + 5 * abs(math.sin(math.pi * beat + xx * .02)) * jump - (1 - up) * 230) * (SW / 270. * .8 if BIG else 1.))
        for yy in range(max(0, y1), SH):
            if omat[yy, xx] != CROWDM:
                f = .045 * up if BIG else 0.
                comp[yy, xx, 0], comp[yy, xx, 1], comp[yy, xx, 2] = haze[0] * f, haze[1] * f, haze[2] * f
                omat[yy, xx] = CROWDM


# Speaker boxes of one stack: centre height, half width, half height, then cones (x, y, radius).
BOXES = np.array([[.44, .46, .42, 1, 0., 0., .36, 0., 0., 0.],
                  [1.31, .46, .42, 1, 0., 0., .36, 0., 0., 0.],
                  [2.06, .46, .30, 2, -.22, 0., .19, .22, 0., .19]], np.float32)


@njit(**JIT_OPTS)
def stacks(C, cam, edge, cone, lights, needle, party, zb, rgb, mat):
    """The sound system: two towers of bass bins with a wreath round every cone and fairy lights round every box,
    drawn as true flat fronts that always face the lens."""
    blink = int(math.floor(C[BEAT] * 2)) % 2
    nl = len(lights)
    rise = (1 - C[RIG]) * 2.9
    push, lit = C[CONE], .50 + .55 * C[SNARE] + .25 * C[KICK]
    f = cam[5]
    for side in (-1., 1.):
        a = -side * .32
        ca, sa = math.cos(a), math.sin(a)
        for b in range(len(BOXES)):
            cy, hw, hh, nc = BOXES[b, 0] - rise, BOXES[b, 1], BOXES[b, 2], int(BOXES[b, 3])
            if cy + hh < 0:
                continue
            # Centre, right, up and normal of the front face in camera space.
            X, Y, Z = side * 1.62 - cam[10], cy - cam[11], -.95 - cam[12]
            px, py, pz = X, cam[2] * Y - cam[3] * Z, cam[4] - (cam[3] * Y + cam[2] * Z)
            rx, ry, rz = ca, cam[3] * sa, cam[2] * sa               # the right vector is (ca, 0, -sa)
            ux, uy, uz = 0., cam[2], -cam[3]
            nx, ny, nz = ry * uz - rz * uy, rz * ux - rx * uz, rx * uy - ry * ux
            if pz < .8:
                continue
            x0 = y0 = 1e9
            x1 = y1 = -1e9
            for i in (-1, 1):
                for j in (-1, 1):
                    qx, qy, qz = px + rx * hw * i + ux * hh * j, py + ry * hw * i + uy * hh * j, pz + rz * hw * i + uz * hh * j
                    sx, sy, k = _screen(qx, qy, max(qz, .3), cam)
                    x0, x1, y0, y1 = min(x0, sx), max(x1, sx), min(y0, sy), max(y1, sy)
            pn = px * nx + py * ny + pz * nz
            for yy in range(max(0, int(y0)), min(SH, int(y1) + 2)):
                for xx in range(max(0, int(x0)), min(SW, int(x1) + 2)):
                    p, q = xx + .5 - cam[6], cam[7] - yy - .5
                    vx, vy = (cam[8] * p + cam[9] * q) / f, (-cam[9] * p + cam[8] * q) / f
                    den = vx * nx + vy * ny + nz
                    if abs(den) < 1e-4:
                        continue
                    d = pn / den
                    if d <= .3 or d >= zb[yy, xx]:
                        continue
                    ex, ey, ez = vx * d - px, vy * d - py, d - pz
                    u, v = ex * rx + ey * ry + ez * rz, ex * ux + ey * uy + ez * uz
                    if abs(u) > hw or abs(v) > hh or v + cy < 0:
                        continue
                    q = .10 * lit * .55
                    R, G, B = edge[0] * q, edge[1] * q, edge[2] * q
                    # Fairy lights along the edge of the box.
                    if hw - abs(u) < hh - abs(v):
                        t, m, idx = v, hw - abs(u), 0. if u > 0 else 40.
                    else:
                        t, m, idx = u, hh - abs(v), 80. if v > 0 else 120.
                    t = t / .115 + 100
                    idx += math.floor(t)
                    t = (t - math.floor(t) - .5) * .115
                    w = 1 - (t * t + (m - .040) ** 2) / .0012
                    if w > 0:
                        c = int(idx) % nl
                        q = (.40 + .60 * w) * (1.55 if (int(idx) + blink) % 2 == 0 else .30) * (.55 + .60 * lit)
                        R, G, B = R + lights[c, 0] * q, G + lights[c, 1] * q, B + lights[c, 2] * q
                    for c in range(nc):
                        ox, oy, r = BOXES[b, 4 + 3 * c], BOXES[b, 5 + 3 * c], BOXES[b, 6 + 3 * c]
                        dx, dy = (u - ox) / r, (v - oy) / r
                        e = math.sqrt(dx * dx + dy * dy)
                        if e > 1.10:
                            continue
                        g = (dy * .7 - dx * .5 * side) / (e + 1e-3)        # light from above and the middle
                        w = e / (1 + .10 * push)
                        if party and e > .86:                                # chrome with a ring of light running round it
                            if e > 1.04:
                                continue
                            a = math.atan2(dy, dx) / 6.28318
                            q = (.30 + .70 * max(0., g)) * (.5 + .5 * lit)
                            R, G, B = needle[0] * q, needle[1] * q, needle[2] * q
                            if .90 < e < .99:
                                t = a * 2 - C[BEAT] * .5 * side
                                q = .25 + 1.5 * math.exp(-3.5 * (t - math.floor(t))) + .8 * C[SNARE]
                                t = a * (28 if r > .3 else 16)
                                if t - math.floor(t) < .72:
                                    j = int(b + (side > 0)) % nl
                                    R, G, B = lights[j, 0] * q, lights[j, 1] * q, lights[j, 2] * q
                        elif e > .86:                                          # a wreath instead of a frame
                            a = math.atan2(dy, dx)
                            q = (.55 + .45 * g) * (.45 + .75 * _h(math.floor(a * 22), math.floor(e * 26), 3. + b)) * (.55 + .75 * lit)
                            if e > 1.04 and _h(math.floor(a * 16), 1., 2. + b) > .5:
                                continue
                            R, G, B = needle[0] * q * 1.5, needle[1] * q * 1.5, needle[2] * q * 1.5
                            t = a / 6.28318 * (12 if r > .3 else 7) + .5
                            j = math.floor(t)
                            t = (t - j - .5) * 6.28318 / (12 if r > .3 else 7) * .96
                            t = 1 - (t * t + (e - .97) ** 2) / (.0085 if r > .3 else .022)
                            if t > 0:                                        # berries and gold
                                q = (.45 + .75 * t) * (.6 + .5 * lit)
                                if int(j) % 2 == 0:
                                    R, G, B = 1.0 * q, .10 * q, .10 * q
                                else:
                                    R, G, B = 1.05 * q, .78 * q, .30 * q
                        elif w > .70:
                            q = max(0., .10 + .25 * math.sin((w - .70) / .20 * 3.14159) * (.6 + .4 * g) + .30 * push * max(0., g))
                            R, G, B = cone[0] * q * .5, cone[1] * q * .5, cone[2] * q * .5
                        elif w > .24:
                            q = (.16 + .50 * (w - .24) - .22 * g + .75 * max(0., push)) * (.75 if math.sin(w * 46) > .2 else 1.)
                            q = max(.03, q)
                            R, G, B = cone[0] * q, cone[1] * q, cone[2] * q
                        else:
                            t = _clamp(1 - math.sqrt((dx + .08 * side) ** 2 + (dy - .10) ** 2) * 5, 0., 1.)
                            q = .45 + .9 * max(0., push)
                            R, G, B = cone[0] * q + t * .6, cone[1] * q + t * .6, cone[2] * q + t * .6
                    fog = 1 / (1 + .05 * max(0., d - 3.2) ** 2)
                    zb[yy, xx] = d
                    rgb[yy, xx, 0], rgb[yy, xx, 1], rgb[yy, xx, 2] = R * fog, G * fog, B * fog
                    mat[yy, xx] = GIFT


@njit(**JIT_OPTS)
def star_flare(sx, sy, L, e, rot, n, r, g, b, rgb):
    """Long soft rays from the top star, added on top of everything."""
    if e <= .01 or sx < -200 or sy < -200 or sx > SW + 200 or sy > SH + 200:
        return
    R = int(L)
    for yy in range(max(0, int(sy) - R), min(SH, int(sy) + R + 1)):
        for xx in range(max(0, int(sx) - R), min(SW, int(sx) + R + 1)):
            dx, dy = xx + .5 - sx, yy + .5 - sy
            d = math.sqrt(dx * dx + dy * dy)
            if d >= R:
                continue
            f = 1 - d / R
            a = math.atan2(dy, dx) + rot
            ray = abs(math.cos(a * n * .5))
            ray = ray ** (18 + 60 * (d / R))
            v = e * (f * f * ray * .9 + .5 * f ** 7)
            if v > .004:
                rgb[yy, xx, 0] += r * v
                rgb[yy, xx, 1] += g * v
                rgb[yy, xx, 2] += b * v


# ---------------------------------------------------------------- worlds

@njit(**JIT_OPTS)
def sky(style, C, cam, pal, spec, out):
    """One colour per character, behind everything. pal: 6 colours."""
    # Fireworks: x, y, radius, spokes, phase, light, colour
    fw = np.zeros((8, 7), np.float32)
    if style == 4 and C[BGB] > .01:
        beat = C[BEAT]
        for j in range(8):
            n = math.floor(beat) - j
            if _h(n, 1., 4.) > C[BGB]:
                continue
            age = beat - n - .5 * (1. if _h(n, 2., 6.) > .6 else 0.)
            if age <= 0:
                continue
            fw[j, 0] = (_h(n, 3., 1.) - .5) * 1.7
            fw[j, 1] = -.45 - .95 * _h(n, 5., 2.) + .015 * age * age
            fw[j, 2] = (.30 + .42 * _h(n, 6., 3.)) * (1 - math.exp(-1.15 * age))
            fw[j, 3] = 14 + 2 * math.floor(_h(n, 7., 1.) * 7)
            fw[j, 4] = _h(n, 8., 8.) * 6.28
            fw[j, 5] = math.exp(-.50 * age) * (1.1 if age > .06 else 2.)
            fw[j, 6] = math.floor(_h(n, 9., 5.) * 2.999)
    e, ph = C[BGI], C[BGPH]
    cp, sp, cy, sy = cam[2], cam[3], cam[0], cam[1]
    ox, oy, od = _view(0., OY, 0., cam)
    if od > .3:
        cx, cyy, k = _screen(ox, oy, od, cam)
    else:
        cx, cyy = cam[6], cam[7]
    cx, cyy = cx / SX, cyy / SY
    yaw = C[YAW]
    for gy in range(GY):
        for gx in range(GX):
            u, v = (gx + .5 - cx) / (GX * .5), (gy + .5 - cyy) * (CELLH / CELLW) / (GX * .5)
            # Undo the camera roll so the sky leans with the shot.
            X, Y = (gx + .5) * SX - cam[6], cam[7] - (gy + .5) * SY
            X, Y = cam[8] * X + cam[9] * Y, -cam[9] * X + cam[8] * Y
            el = math.atan2(Y, cam[5]) - math.asin(_clamp(sp, -1., 1.))
            az = yaw + math.atan2(X, cam[5])
            r = math.sqrt(u * u + v * v) + 1e-4
            R = G = B = 0.
            if style == 0:           # candy-cane spiral
                a = math.atan2(v, u)
                s = math.sin(C[BGA] * a + C[BGB] * math.log(r + .03) - ph)
                t = _ss(-.25, .25, s)
                f = e * _ss(.10, 1.25, r) * (.55 + .45 * abs(s))
                c = C[BGC]
                R = (pal[0, 0] * (1 - t) + pal[1, 0] * t) * f + pal[2, 0] * (.5 + c)
                G = (pal[0, 1] * (1 - t) + pal[1, 1] * t) * f + pal[2, 1] * (.5 + c)
                B = (pal[0, 2] * (1 - t) + pal[1, 2] * t) * f + pal[2, 2] * (.5 + c)
            elif style == 1:         # neon dusk: sun with slits, stars, bars on the horizon
                t = _clamp(1 - el * 1.6, 0., 1.)
                f = t * t * t * e
                R, G, B = pal[0, 0] + pal[1, 0] * f, pal[0, 1] + pal[1, 1] * f, pal[0, 2] + pal[1, 2] * f
                w = math.sin(az * 1.0 + 1.5708 - C[BGB])      # sun sits opposite the camera's start
                s = _h(math.floor(az * 118), math.floor(el * 72), 3.1)
                if s > .982 and el > .03:
                    s = (s - .982) * 60 * (.55 + .45 * math.sin(ph * 3 + s * 9000)) * (.4 + e)
                    R, G, B = R + s * pal[4, 0], G + s * pal[4, 1], B + s * pal[4, 2]
                sr = C[BGA]
                if sr > 0:
                    dx, dy = u, v + .12
                    d = math.sqrt(dx * dx + dy * dy)
                    if d < sr:
                        hgt = -dy / sr
                        slit = math.sin((hgt * 9 + ph * 1.4) * math.pi)
                        if hgt > .25 or slit > -.2 - hgt * 1.1:
                            t = .5 + .5 * hgt
                            f = e * 1.0
                            R = (pal[3, 0] * t + pal[2, 0] * (1 - t)) * f
                            G = (pal[3, 1] * t + pal[2, 1] * (1 - t)) * f
                            B = (pal[3, 2] * t + pal[2, 2] * (1 - t)) * f
                    else:
                        t = math.exp(-(d - sr) * 3.2) * .32 * e
                        R, G, B = R + pal[2, 0] * t, G + pal[2, 1] * t, B + pal[2, 2] * t
                b = int(abs(((az * 6.0) % 32 + 32) % 32 - 16)) * 2
                b = 31 if b > 31 else b
                top = .02 + .30 * spec[b] * C[BGC]
                if 0 <= el < top:
                    t = .35 + .65 * el / top
                    if (gy & 1) == 0:
                        t *= .55
                    R, G, B = pal[5, 0] * t * e, pal[5, 1] * t * e, pal[5, 2] * t * e
            elif style == 2:         # diner sunburst and atomic stars
                a = math.atan2(v, u) + ph * .16
                n = C[BGA]
                s = math.sin(a * n)
                t = _ss(-.12, .12, s)
                f = e * _ss(.05, .9, r) * (.95 - .30 * min(1., r * .5))
                R = pal[0, 0] * (1 - t) * f + pal[1, 0] * t * f
                G = pal[0, 1] * (1 - t) * f + pal[1, 1] * t * f
                B = pal[0, 2] * (1 - t) * f + pal[1, 2] * t * f
                qx, qy = u * 1.35 + 20 + ph * .02, v * 1.35 + 20
                ix, iy = math.floor(qx), math.floor(qy)
                h = _h(ix, iy, 1.7)
                if h > .35:
                    dx = qx - ix - (.3 + .4 * _h(ix, iy, 5.))
                    dy = qy - iy - (.3 + .4 * _h(ix, iy, 9.))
                    d = math.sqrt(dx * dx + dy * dy)
                    aa = math.atan2(dy, dx) + ph * (.5 if h > .7 else -.35)
                    m = 8. if h > .7 else 5.
                    ray = abs(math.cos(aa * m * .5)) ** 14
                    size = .20 + .13 * math.sin(ph * 2 + h * 60) + C[BGC] * .14
                    if d < size * (.16 + ray):
                        t = e * (1.5 - d * 2.4)
                        c = 2 + int(h * 97) % 3
                        R, G, B = R * .2 + pal[c, 0] * t, G * .2 + pal[c, 1] * t, B * .2 + pal[c, 2] * t
            elif style == 4:         # midnight over the Thames, fireworks on the beat
                t = _clamp(1 - el * 1.5, 0., 1.)
                f = t * t * t * (.35 + .65 * e)
                R, G, B = pal[0, 0] + pal[1, 0] * f, pal[0, 1] + pal[1, 1] * f, pal[0, 2] + pal[1, 2] * f
                s = _h(math.floor(az * 118), math.floor(el * 72), 5.7)
                if s > .988 and el > .05:
                    s = (s - .988) * 60
                    R, G, B = R + s * .8, G + s * .8, B + s
                for j in range(8):
                    if fw[j, 5] > .02:
                        dx, dy = u - fw[j, 0], v - fw[j, 1]
                        d = math.sqrt(dx * dx + dy * dy)
                        rad = fw[j, 2]
                        if d < rad * 1.12 + .03:
                            a = math.atan2(dy, dx)
                            ray = abs(math.cos(a * fw[j, 3] * .5 + fw[j, 4]))
                            ray = ray ** 7
                            q = (d - rad) / (.030 + .05 * rad)
                            tip = math.exp(-q * q) * 1.7
                            tail = 0. if d > rad else math.exp(-(rad - d) * 5.5 / (rad + .12)) * .75
                            inner = math.exp(-((d - rad * .55) / (.05 + .05 * rad)) ** 2) * .55 * abs(math.cos(a * fw[j, 3] * .25 + 1.)) ** 9
                            f = (ray * (tip + tail) + inner) * fw[j, 5]
                            c = 2 + int(fw[j, 6])
                            R += (pal[c, 0] + .45 * tip * ray) * f
                            G += (pal[c, 1] + .45 * tip * ray) * f
                            B += (pal[c, 2] + .45 * tip * ray) * f
                # Skyline.
                w = az * 7.5
                bid = math.floor(w)
                fr_ = w - bid
                h = .035 + .10 * _h(bid, 3., 1.1) ** 1.5 + (.02 if _h(bid, 7., 2.) > .6 and abs(fr_ - .5) < .08 else 0.)
                solid = el < h
                lit = _h(math.floor(az * 62), math.floor(el * 48), 9.4) > .80 and el > .012
                gold = 0.
                b = az - .29                       # the clock tower
                b = b - 6.28318 * math.floor(b / 6.28318 + .5)
                if el < .33 and abs(b) < .034:
                    solid = True
                    lit = (abs(b) < .007 or abs(abs(b) - .020) < .005) and math.floor(el * 60) % 3 != 0 and el < .215
                    q = math.sqrt(b * b + (el - .265) ** 2)
                    if q < .030:
                        gold = 1.6 if q < .024 else .5
                        if q < .022 and abs(b) < .0045 and el > .262:
                            gold = .05
                elif .33 <= el < .43 and abs(b) < .034 * (1 - (el - .33) / .10):
                    solid = True
                    lit = False
                    gold = .30
                b = az + .52                       # the wheel
                b = b - 6.28318 * math.floor(b / 6.28318 + .5)
                q = math.sqrt(b * b + (el - .155) ** 2)
                if q < .135 and not solid:
                    a = math.atan2(el - .155, b) + ph * .12
                    pod = abs(math.sin(a * 12)) > .80 and q > .118
                    if q > .124 or pod or (abs(math.sin(a * 6)) < .05 + .010 / (q + .02) * .1 and q > .01):
                        t = 1.3 if pod else .40
                        R, G, B = pal[4, 0] * t, pal[4, 1] * t, pal[4, 2] * t
                if solid:
                    R, G, B = pal[0, 0] * .5, pal[0, 1] * .5, pal[0, 2] * .5
                    if lit:
                        t = .30 + .45 * _h(math.floor(az * 62), 4., math.floor(el * 48))
                        R, G, B = pal[5, 0] * t, pal[5, 1] * t, pal[5, 2] * t
                    if gold > 0:
                        R, G, B = pal[5, 0] * gold, pal[5, 1] * gold, pal[5, 2] * gold
            else:                    # aurora over a pine ridge
                t = _clamp(1 - el * 1.1, 0., 1.)
                R, G, B = pal[0, 0] * (.4 + t), pal[0, 1] * (.4 + t), pal[0, 2] * (.4 + t)
                for m in range(3):
                    base = .20 + .17 * m + .10 * math.sin(az * (1.3 + .5 * m) + ph * (.35 + .1 * m) + m * 2.1) + .05 * math.sin(az * 4.1 - ph * .6 + m)
                    q = el - base
                    if q > -.02:
                        fold = .55 + .45 * math.sin(az * (17 + 5 * m) + 3 * math.sin(az * 5 + ph * .8 + m) + ph * (.9 - .5 * m))
                        f = e * math.exp(-max(q, 0.) * (4.2 - m)) * _ss(-.02, .03, q) * (.25 + .75 * fold * fold)
                        a = _clamp(q * 2.2 + C[BGA], 0., 1.)
                        R += (pal[1, 0] * (1 - a) + pal[2, 0] * a) * f * .8
                        G += (pal[1, 1] * (1 - a) + pal[2, 1] * a) * f * .8
                        B += (pal[1, 2] * (1 - a) + pal[2, 2] * a) * f * .8
                s = _h(math.floor(az * 118), math.floor(el * 72), 8.3)
                if s > .984 and el > .1:
                    s = (s - .984) * 60 * (.55 + .45 * math.sin(ph * 4 + s * 7000))
                    R, G, B = R + s * .7, G + s * .8, B + s
                # Pines on the ridge.
                ridge = .035 + .02 * math.sin(az * 3.1) + .012 * math.sin(az * 7.7 + 1)
                w = az * 9
                h = _h(math.floor(w), 2., 4.4)
                tr = abs(w - math.floor(w) - .5) * 2
                pine = ridge + (.05 + .13 * h) * max(0., 1 - tr * 1.25) * (.8 + .2 * math.sin(el * 170))
                if el < pine:
                    R, G, B = pal[3, 0], pal[3, 1], pal[3, 2]
                    if tr < .5 and _h(gx, gy, 2.2) > .72:
                        R, G, B = R * 2.6, G * 2.6, B * 2.6
            out[gy, gx, 0], out[gy, gx, 1], out[gy, gx, 2] = R, G, B


@njit(**JIT_OPTS)
def floor(style, C, cam, pal, spec, pool, rip, skyc, tex, zb, rgb, mat):
    """Ground plane, one light sample at a time. rip rows: radius, strength."""
    e, ph = C[FLI], C[FLPH]
    cy, sy, cp, sp = cam[0], cam[1], cam[2], cam[3]
    # Camera position in the world (target sits on the axis).
    ey = cam[11] + sp * cam[4]
    z1 = cp * cam[4] + cam[12]
    ex, ez = -sy * z1 + cy * cam[10], cy * z1 + sy * cam[10]
    if ey < .05:
        return
    f = cam[5]
    hor = cam[7] - f * sp / max(cp, .05)
    for yy in range(SH):
        for xx in range(SW):
            X, Y = xx + .5 - cam[6], cam[7] - (yy + .5)
            X, Y = cam[8] * X + cam[9] * Y, -cam[9] * X + cam[8] * Y
            dx, dy, dz = X, cp * Y - sp * f, -sp * Y - cp * f
            if dy > -f * .012:
                continue
            t = -ey / dy
            wx1, wz1 = dx * t, dz * t
            wx, wz = ex + cy * wx1 - sy * wz1, ez + sy * wx1 + cy * wz1
            r = math.sqrt(wx * wx + wz * wz)
            dep = t * f
            fog = 1 / (1 + (dep * .085) ** 3)
            lift = 0.
            for j in range(len(rip)):
                if rip[j, 1] > .01:
                    d = (r - rip[j, 0]) * 3.4
                    if abs(d) < 3:
                        lift += rip[j, 1] * math.exp(-d * d) * math.cos(d * 2.2)
            light = math.exp(-r * r * .55)
            tx, tz = int(math.floor(wx * 40)) & 255, int(math.floor(wz * 40)) & 255
            if style == 0:           # drifted snow
                b = max(.03, .27 + .20 * tex[0, tz, tx] + 1.1 * lift) * e
                q = (r - .15) * 1.6
                shade = 1 - .72 / (1 + q * q * q * q)
                R, G, B = pal[0, 0] * b * shade, pal[0, 1] * b * shade, pal[0, 2] * b * shade
                if tex[2, tz, tx] > .994:
                    q = (.35 + .65 * tex[2, tx, (tz + int(ph * 4)) & 255]) * e
                    R, G, B = R + .8 * q, G + .8 * q, B + .9 * q
            elif style == 1:         # neon grid rushing past
                gz = wz + ph
                a = abs(wx * 1.6 - math.floor(wx * 1.6 + .5))
                b = abs(gz * 1.6 - math.floor(gz * 1.6 + .5))
                wdt = .020 + dep * .0055
                la, lb = max(0., 1 - a / wdt), max(0., 1 - b / (wdt * 1.3))
                s = (max(la, lb) + .10 * math.exp(-min(a, b) * 14) + abs(lift) * 1.3) * e
                R, G, B = pal[0, 0] * s + pal[1, 0], pal[0, 1] * s + pal[1, 1], pal[0, 2] * s + pal[1, 2]
            elif style == 2:         # checkerboard dance floor
                a, b = math.cos(ph), math.sin(ph)
                qx, qz = (a * wx + b * wz) * 1.55, (-b * wx + a * wz) * 1.55
                ix, iz = math.floor(qx), math.floor(qz)
                odd = (int(ix) + int(iz)) & 1
                b = max(.05, .62 + 1.2 * lift) * e
                k = 0 if odd else 1
                lit = tex[2, (int(iz) * 7 + int(C[BEAT]) * 31) & 255, (int(ix) * 13) & 255] > .80
                b *= 1 + (1.7 * C[SNARE] if lit else 0.)
                R, G, B = pal[k, 0] * b, pal[k, 1] * b, pal[k, 2] * b
            elif style == 4:         # dark river
                tx, tz = int(math.floor(wx * 26 + 3 * math.sin(ph + wz * 2))) & 255, int(math.floor(wz * 60 + ph * 9)) & 255
                q = tex[0, tz, tx]
                b = max(.02, .05 + .30 * max(0., q - .25) + 1.4 * abs(lift)) * e
                R, G, B = pal[0, 0] * b, pal[0, 1] * b, pal[0, 2] * b
            else:                    # black ice with frost lines
                b = max(.02, .07 + .75 * tex[1, tz, tx] + .05 * tex[0, tz, tx] + 1.3 * abs(lift)) * e
                R, G, B = pal[0, 0] * b, pal[0, 1] * b, pal[0, 2] * b
            if style >= 3 or BIG:    # the sky lies in it
                m = int(2 * hor - yy + (5 * tex[0, int(yy * 3) & 255, int(ph * 30) & 255]))
                if BIG and m < 0:
                    m = -m
                if 0 <= m < SH:
                    q = .72 if BIG else .50 if style == 4 else .30
                    gy, gx = m // SY, min(GX - 1, max(0, xx // SX))
                    R, G, B = R + skyc[gy, gx, 0] * q, G + skyc[gy, gx, 1] * q, B + skyc[gy, gx, 2] * q
            g = light * C[LG] * (.26 if style < 3 else .20) * (1 + lift)
            q = r / C[FLR]
            q = fog / (1 + q * q * q * q)
            R, G, B = (R + pool[0] * g) * q, (G + pool[1] * g) * q, (B + pool[2] * g) * q
            gy, gx = yy // SY, xx // SX
            q = 1 - fog
            rgb[yy, xx, 0] = R + skyc[gy, gx, 0] * q
            rgb[yy, xx, 1] = G + skyc[gy, gx, 1] * q
            rgb[yy, xx, 2] = B + skyc[gy, gx, 2] * q
            mat[yy, xx] = FLOOR if fog > .25 else BG
            zb[yy, xx] = 900.


@njit(**JIT_OPTS)
def paint_sky(skyc, zb, rgb, mat):
    for gy in range(GY):
        for gx in range(GX):
            r, g, b = skyc[gy, gx, 0], skyc[gy, gx, 1], skyc[gy, gx, 2]
            for yy in range(gy * SY, gy * SY + SY):
                for xx in range(gx * SX, gx * SX + SX):
                    rgb[yy, xx, 0], rgb[yy, xx, 1], rgb[yy, xx, 2] = r, g, b
    zb[:] = 1000.
    mat[:] = BG


@njit(**JIT_OPTS)
def mirror(C, cam, amount, wob, zb, rgb, mat):
    """Reflect what stands on the floor back into it."""
    x, y, d = _view(0., 0., 0., cam)
    if amount <= .01 or d < .5 or cam[3] < -.02:
        return
    sx, base, k = _screen(x, y, d, cam)
    if abs(cam[9]) > .25 or base < 20:
        return
    fr = C[FRAME] * .05
    for yy in range(max(0, int(base)), SH):
        m = yy - base
        src0 = base - m * 1.04
        if src0 < 0:
            break
        w = wob * (1 + m * .05)
        dy = w * math.sin(yy * .55 + fr * 2.1)
        dx = w * math.sin(yy * .31 - fr * 1.7) * 1.6
        s = int(src0 + dy)
        if s < 0 or s >= SH:
            continue
        f = amount * max(0., 1 - m / (330. * (1.25 * UNIT if BIG else 1.)))
        o = int(dx)
        for xx in range(SW):
            if mat[yy, xx] != FLOOR:
                continue
            q = xx + o
            if 0 <= q < SW and zb[s, q] < 800:
                rgb[yy, xx, 0] += rgb[s, q, 0] * f
                rgb[yy, xx, 1] += rgb[s, q, 1] * f
                rgb[yy, xx, 2] += rgb[s, q, 2] * f


# ---------------------------------------------------------------- the lens

@njit(**JIT_OPTS)
def lens(rgb, mat, prev, C, cx, cy, rings, out, omat):
    """Bend, fold, smear and repeat the picture."""
    kal, krot, kz, tile = C[KAL], C[KROT], C[KZOOM], C[TILE]
    gli, gs, chroma, mos = C[GLI], C[GLSEED], C[CHROMA], C[MOS]
    fb, fbz, fbr = C[FB], C[FBZ], C[FBR]
    punch, swirl = C[PUNCH], C[SWIRLP]
    half = SW * .5
    fold, fc, fs = C[FOLDV], math.cos(C[FOLDR]), math.sin(C[FOLDR])
    plain = kal < 2 and tile <= 1.001 and gli <= .001 and abs(chroma) < .3 and mos < 1.5 and abs(punch) < .002 and abs(swirl) < .002 and fold < -4
    act = 0
    for j in range(len(rings)):
        if rings[j, 1] > .01:
            act += 1
    cb, sb = math.cos(fbr), math.sin(fbr)
    zf = 1 - fbz
    if kal >= 2:
        seg = 2 * math.pi / kal
    ch = int(round(chroma * UNIT))
    for yy in range(SH):
        shift = 0.
        if gli > .001:
            band = math.floor(yy / 11. + 3 * _h(math.floor(yy / 37.), gs, 1.))
            q = _h(band, gs, 2.)
            if q < gli:
                shift = (_h(band, gs, 3.) - .5) * 150 * gli + (_h(band, gs, 7.) - .5) * 40
        for xx in range(SW):
            if plain and act == 0:
                sx, sy = xx, yy
            else:
                X, Y = xx + .5 + shift, yy + .5
                if mos >= 1.5:
                    X, Y = (math.floor(X / mos) + .5) * mos, (math.floor(Y / mos) + .5) * mos
                u, v = (X - cx) / half, (Y - cy) / half
                if tile > 1.001:
                    a, b = ((X / SW) - .5) * tile + .5, ((Y / SH) - .5) * tile + .5
                    ia, ib = math.floor(a), math.floor(b)
                    a, b = a - ia, b - ib
                    if int(ia) & 1:
                        a = 1 - a
                    if int(ib) & 1:
                        b = 1 - b
                    u, v = (a * SW - cx) / half, (b * SH - cy) / half
                r = math.sqrt(u * u + v * v)
                if act:
                    for j in range(len(rings)):
                        if rings[j, 1] > .01:
                            d = (r - rings[j, 0]) / rings[j, 2]
                            if abs(d) < 2.5:
                                q = rings[j, 1] * d * math.exp(-d * d) * .22 / (r + .05)
                                u, v = u - u * q, v - v * q
                if abs(swirl) > .002:
                    a = swirl * math.exp(-r * r * 1.4)
                    c, s = math.cos(a), math.sin(a)
                    u, v = c * u - s * v, s * u + c * v
                if abs(punch) > .002:
                    q = 1 + punch * (r * r - .35)
                    u, v = u * q, v * q
                if fold > -4:                                # everything above the fold is what lies below it, upside down
                    a, b = fc * u + fs * v, -fs * u + fc * v
                    b = fold + abs(b - fold)
                    u, v = fc * a - fs * b, fs * a + fc * b
                if kal >= 2:
                    r = math.sqrt(u * u + v * v) * kz
                    a = math.atan2(v, u) + krot
                    a = a - seg * math.floor(a / seg)
                    a = abs(a - seg * .5)
                    # Fold around the star's axis: up is the middle of a wedge.
                    u, v = r * math.sin(a), -r * math.cos(a) + .0
                X, Y = u * half + cx, v * half + cy
                sx, sy = int(X), int(Y)
                if sx < 0:
                    sx = min(-sx, SW - 1)
                elif sx >= SW:
                    sx = max(2 * SW - 1 - sx, 0)
                if sy < 0:
                    sy = min(-sy, SH - 1)
                elif sy >= SH:
                    sy = max(2 * SH - 1 - sy, 0)
            r1, g1, b1 = rgb[sy, sx, 0], rgb[sy, sx, 1], rgb[sy, sx, 2]
            if ch != 0:
                r1 = rgb[sy, max(0, min(SW - 1, sx - ch)), 0]
                b1 = rgb[sy, max(0, min(SW - 1, sx + ch)), 2]
            m = mat[sy, sx]
            if fb > .01:
                u, v = xx + .5 - cx, yy + .5 - cy
                X, Y = (cb * u - sb * v) * zf + cx, (sb * u + cb * v) * zf + cy
                ix, iy = int(X), int(Y)
                if 0 <= ix < SW and 0 <= iy < SH:
                    pr, pg, pb = prev[iy, ix, 0] * fb, prev[iy, ix, 1] * fb, prev[iy, ix, 2] * fb
                    lum = pr * .3 + pg * .59 + pb * .11
                    here = r1 * .3 + g1 * .59 + b1 * .11
                    if lum > here:
                        k = min(1., (lum - here) * 3.)
                        r1, g1, b1 = r1 + (pr - r1) * k, g1 + (pg - g1) * k, b1 + (pb - b1) * k
                        if m >= FLOOR and k > .5:
                            m = TRAIL
            out[yy, xx, 0], out[yy, xx, 1], out[yy, xx, 2] = r1, g1, b1
            omat[yy, xx] = m


@njit(**JIT_OPTS)
def sheet(src, mat, C, out, omat):
    """The picture as a sheet: squeezed, turned, or cut in two and pulled apart. Around it there is nothing."""
    sx, sy, turn, gap, lean = max(C[SQX], .002), max(C[SQY], .002), C[SQR], C[SLASH], C[SLASHA]
    hx, hy = SW * .5, SH * .5
    c, s, tx, ty = math.cos(turn), math.sin(turn), math.cos(lean), math.sin(lean)
    nu, nv = min(5, max(1, int(1 / sx + .5))), min(9, max(1, int(1 / sy + .5)))
    gain = min(2.4, (1 / min(sx, sy)) ** .30)
    for yy in range(SH):
        for xx in range(SW):
            X, Y = xx + .5 - hx, yy + .5 - hy
            edge, side = 0., 0.
            if gap > .0005:
                q = -X * ty + Y * tx
                side = 1. if q > 0 else -1.
                X, Y = X - side * (tx * gap - ty * gap * .30) * SW, Y - side * (ty * gap + tx * gap * .30) * SW
                q = (-X * ty + Y * tx) * side                    # how deep inside its own half
                if q < 0:
                    out[yy, xx, 0] = out[yy, xx, 1] = out[yy, xx, 2] = 0.
                    omat[yy, xx] = BG
                    continue
                edge = 1.9 * math.exp(-q / 1.6) * math.exp(-gap * 2.)
            u, v = (c * X + s * Y) / sx, (-s * X + c * Y) / sy
            if abs(u) > hx or abs(v) > hy:
                out[yy, xx, 0] = out[yy, xx, 1] = out[yy, xx, 2] = 0.
                omat[yy, xx] = BG
                continue
            r = g = b = 0.
            m = 0
            for j in range(nv):
                for i in range(nu):
                    a, d = u + hx + ((i + .5) / nu - .5) / sx * (nu > 1), v + hy + ((j + .5) / nv - .5) / sy * (nv > 1)
                    ix, iy = max(0, min(SW - 1, int(a))), max(0, min(SH - 1, int(d)))
                    r, g, b = r + src[iy, ix, 0], g + src[iy, ix, 1], b + src[iy, ix, 2]
                    m = mat[iy, ix]
            q = gain / (nu * nv)
            out[yy, xx, 0], out[yy, xx, 1], out[yy, xx, 2] = r * q + edge, g * q + edge, b * q + edge
            omat[yy, xx] = m


CGA = np.array([[0, 0, 0], [0, 0, .67], [0, .67, 0], [0, .67, .67], [.67, 0, 0], [.67, 0, .67], [.67, .33, 0], [.67, .67, .67],
                [.33, .33, .33], [.33, .33, 1], [.33, 1, .33], [.33, 1, 1], [1, .33, .33], [1, .33, 1], [1, 1, .33], [1, 1, 1]], np.float32)


@njit(**JIT_OPTS)
def coarsen(comp, mat, k):
    """Average k x k samples in place, for a grid of characters k times the size."""
    for y in range(SH // k):
        for x in range(SW // k):
            r = g = b = 0.
            m = 99
            for yy in range(y * k, y * k + k):
                for xx in range(x * k, x * k + k):
                    r, g, b = r + comp[yy, xx, 0], g + comp[yy, xx, 1], b + comp[yy, xx, 2]
                    m = min(m, mat[yy, xx])
            f = 1. / (k * k)
            comp[y, x, 0], comp[y, x, 1], comp[y, x, 2] = r * f, g * f, b * f
            mat[y, x] = m


@njit(**JIT_OPTS)
def blend(first, comp):
    """The light of two moments on one page."""
    for yy in range(SH):
        for xx in range(SW):
            for c in range(3):
                comp[yy, xx, c] = .5 * (comp[yy, xx, c] + first[yy, xx, c])


@njit(inline="always", fastmath=True)
def _drop(x, y, beat, rows):
    """A rain of signs: how brightly the one in column x, row y shines. A bright head, and a tail that dies away above it."""
    e = 0.
    for k in range(2):
        L = rows * (.16 + .34 * _h(x, k, 2.))
        P = rows * 1.2 + L
        p = beat * rows * (.040 + .070 * _h(x, k, 1.)) + _h(x, k, 3.) * P * 3
        d = p - P * math.floor(p / P) - y
        if 0 <= d < L:
            e = max(e, 1.35 if d < 1 else .80 * (1 - d / L) ** 1.6)
    return e


@njit(**JIT_OPTS)
def scour(glyph, ink, paper, lum, hues, zoom):
    """Letters that have grown big: clean black behind them, and their colour as pure as it gets."""
    n = len(hues)
    for gy in range(GY // zoom):
        for gx in range(GX // zoom):
            r, g, b = ink[gy, gx, 0], ink[gy, gx, 1], ink[gy, gx, 2]
            hi, lo = max(r, g, b), max(0., min(r, g, b))
            paper[gy, gx, 0] = paper[gy, gx, 1] = paper[gy, gx, 2] = 0
            if hi < .035:                                # only a veil
                glyph[gy, gx] = 0
                continue
            if hi - lo < .30 * hi:                       # no colour of its own: one of the fireworks'
                c = int(_h(gx, gy, 4.) * 97) % n
                r, g, b = hues[c, 0], hues[c, 1], hues[c, 2]
                lo = max(0., min(r, g, b))
            q = .94 * lo
            r, g, b = max(0., r - q), max(0., g - q), max(0., b - q)
            f = min(1.5, .10 + 1.45 * hi) / max(r, g, b, 1e-4)
            r, g, b = r * f, g * f, b * f
            ink[gy, gx, 0], ink[gy, gx, 1], ink[gy, gx, 2] = r, g, b
            lum[gy, gx, 0], lum[gy, gx, 1], lum[gy, gx, 2] = 0., 0., 0.


@njit(**JIT_OPTS)
def typeset(comp, mat, cga, party, shape_lut, ramps, blocks, words, wlen, prevt, told, C, cx, cy, rings, zoom, cover, turn, calm, seen, swell,
            glyph, ink, paper, lum):
    """Choose a character, an ink and a paper colour for every cell.

    calm: how loath a character is to change (0: never mind). turn: whose turn it is, 0 or 1; -1: everybody's, the picture has jumped.
    seen: every cell's light in the last picture, measured against that picture's level; swell: 1 / the level of this one."""
    expo, sat, hue = C[EXPO], C[SAT], C[HUE]
    ansi, inv, scr, fr, flash = C[ANSI], C[INV], C[SCRAM], C[FRAME], C[FLASH]
    tR, tG, tB, rain = C[TINTR], C[TINTG], C[TINTB], C[RAIN] * min(1., C[EXPO])
    left = _clamp(1 - C[SAT], 0., 1.)                  # how much of the picture is one colour only
    ch, sh = math.cos(hue), math.sin(hue)
    # Hue rotation about the grey axis.
    k = (1 - ch) / 3
    q = sh * .57735
    m0, m1, m2 = ch + k, k - q, k + q
    nr = ramps.shape[1]
    half = SW * .5
    for gy in range(GY // zoom):
        for gx in range(GX // zoom):
            R = G = B = 0.
            top, low, tot = 0., 1e9, 0.
            pat, solid, best, rays = 0, 0, BG, 0
            nb, bR, bG, bB = 0, 0., 0., 0.
            L = np.zeros(15, np.float32)
            j = 0
            for yy in range(gy * SY, gy * SY + SY):
                for xx in range(gx * SX, gx * SX + SX):
                    r, g, b = comp[yy, xx, 0], comp[yy, xx, 1], comp[yy, xx, 2]
                    R, G, B = R + r, G + g, B + b
                    l = r * .32 + g * .56 + b * .12 + .10 * max(r, g, b)
                    L[j] = l
                    tot += l
                    m = mat[yy, xx]
                    if l > top:
                        top = l
                    if l < low:
                        low = l
                    if m == RAYM:
                        rays += 1
                    elif m < SNOWM or m == SPARKM or m >= CROWDM:
                        solid += 1
                    if m < best:
                        best = m
                    if m == BG or m == FLOOR:
                        nb, bR, bG, bB = nb + 1, bR + r, bG + g, bB + b
                    j += 1
            if best == BG and rays > 7:
                best = RAYM
            if EASE < 1 and zoom == 1:                 # boughs shimmer as they turn: take small changes slowly, big ones at once
                a = tot * swell
                b = seen[gy, gx, 3]
                w = 1.
                if turn >= 0 and C[AERIAL] < .5 and (best <= TINSEL or best == FLOOR) and seen[gy, gx, 4] == best:
                    ease = .85 if party and (best == TRUNK or best == FLOOR) else EASE      # the windows of a town that passes by stay windows
                    w = _clamp(ease + 1.6 * (abs(a - b) / (max(a, b) + .15) - .30), ease, 1.)
                if w < 1:
                    f = w / max(tot, 1e-6)
                    q = (1 - w) / swell
                    R, G, B = R * w + seen[gy, gx, 0] * q, G * w + seen[gy, gx, 1] * q, B * w + seen[gy, gx, 2] * q
                    f = (tot * w + b * q) / max(tot, 1e-6)
                    tot *= f
                    top *= f
                    low *= f
                    for j in range(15):
                        L[j] *= f
                seen[gy, gx, 0], seen[gy, gx, 1], seen[gy, gx, 2], seen[gy, gx, 3], seen[gy, gx, 4] = R * swell, G * swell, B * swell, tot * swell, best
            R, G, B = R / 15 * expo, G / 15 * expo, B / 15 * expo
            mean = max(0., tot / 15 * expo)
            R, G, B = max(R, 0.), max(G, 0.), max(B, 0.)
            if hue != 0:
                R, G, B = m0 * R + m1 * G + m2 * B, m2 * R + m0 * G + m1 * B, m1 * R + m2 * G + m0 * B
                R, G, B = max(R, 0.), max(G, 0.), max(B, 0.)
            if sat != 1:
                a = R * .3 + G * .59 + B * .11
                p, q, a = a * tR, a * tG, a * tB
                R, G, B = max(0., p + (R - p) * sat), max(0., q + (G - q) * sat), max(0., a + (B - a) * sat)
            # Tone: bright things get dense characters and bright ink.
            tone = 1 - math.exp(-2.1 * mean)
            tone = tone ** .72
            big = max(R, G, B, 1e-4)
            hot = 0.
            rr = math.sqrt((((gx + .5) * SX * zoom - cx) / half) ** 2 + (((gy + .5) * SY * zoom - cy) / half) ** 2)
            for t in range(len(rings)):
                if rings[t, 1] > .02:
                    d = abs(rr - rings[t, 0]) / (rings[t, 2] * 1.1)
                    if d < 1:
                        hot = max(hot, rings[t, 1] * (1 - d))
            use_blocks = ansi > 0 and not (BIG and best == BG) and _h(math.floor(gx / 6.), math.floor(gy / 4.), 11. + math.floor(fr / 9)) < ansi
            if hot > .25 and rr > .1:
                use_blocks = True
            g = 0
            was = glyph[gy, gx]
            if use_blocks:
                t = tone * 1.05 + hot * .35
                idx = int(_clamp(t * 4.6, 0., 4.))
                g = blocks[idx]
                if solid > 2 and solid < 13:      # half blocks along the outline
                    up = L[0] + L[1] + L[2] + L[3] + L[4] + L[5]
                    dn = L[9] + L[10] + L[11] + L[12] + L[13] + L[14]
                    lf = L[0] + L[3] + L[6] + L[9] + L[12]
                    rt = L[2] + L[5] + L[8] + L[11] + L[14]
                    if up > dn * 2.2:
                        g = blocks[5]
                    elif dn > up * 2.2:
                        g = blocks[6]
                    elif lf > rt * 2.2:
                        g = blocks[7]
                    elif rt > lf * 2.2:
                        g = blocks[8]
                # Snap to the sixteen ANSI colours.
                bd, bi = 1e9, 0
                nr0, ng0, nb0 = R / big * (.35 + .75 * tone), G / big * (.35 + .75 * tone), B / big * (.35 + .75 * tone)
                for c in range(1, 16):
                    d = (nr0 - cga[c, 0]) ** 2 + (ng0 - cga[c, 1]) ** 2 + (nb0 - cga[c, 2]) ** 2
                    if d < bd:
                        bd, bi = d, c
                f = .75 + .5 * tone + hot * .8
                iR, iG, iB = cga[bi, 0] * f, cga[bi, 1] * f, cga[bi, 2] * f
                if idx == 0:
                    iR, iG, iB = iR * .3, iG * .3, iB * .3
                pk = .16 + .2 * tone
            else:
                contrast = (top - low) / (top + .03)
                if (2 < solid < 14 or contrast > .80) and top * expo > .10 and best != BG:
                    thr = low + (top - low) * .42
                    for j in range(15):
                        if L[j] > thr:
                            pat |= 1 << j
                    g = shape_lut[pat]
                    if calm > 0 and turn >= 0 and 0 < was < 95 and g != was:      # does the old one still do?
                        a = b = 0.
                        for j in range(15):
                            if pat >> j & 1:
                                a, b = a + (1 - cover[was, j]) ** 2, b + (1 - cover[g, j]) ** 2
                            else:
                                a, b = a + 1.25 * cover[was, j] ** 2, b + 1.25 * cover[g, j] ** 2
                        if a - b < 3.0 * calm:
                            g = was
                    t2 = 1 - math.exp(-2.1 * top * expo)
                    tone = max(tone, t2 * .8)
                    prevt[gy, gx] = tone
                elif best == BG and wlen > 0:
                    # The backdrop is set in words.
                    if tone > .10:
                        s = (gx + gy * 5 + int(C[BGPH] * 1.5)) % wlen
                        g = words[s] if tone > .20 or _h(gx, gy, 3.) < (tone - .10) * 10 else ramps[BG, 2]
                    prevt[gy, gx] = tone
                else:
                    # Hold the old tone until the new one is clearly different.
                    pt = prevt[gy, gx]
                    if abs(tone - pt) < (.028 if BIG and (best == BG or best == FLOOR) else .045 + (.055 * calm if turn >= 0 else 0.)):
                        t = pt
                    else:
                        t = tone
                        prevt[gy, gx] = tone
                    t += (_h(gx, gy, 5.5) - .5) * .06
                    g = ramps[best, int(_clamp(t * nr, 0., nr - 1.))]
                f = ((.14 + 1.22 * tone) if best < SNOWM or best == SPARKM or best >= TRAIL else (.02 + .95 * tone)) / big
                iR, iG, iB = R * f, G * f, B * f
                # Lift deep hues so thin strokes survive 4:2:0 video.
                a = C[LIFTC] * tone
                iR, iG, iB = iR + a * (1 + (tR - 1) * left), iG + a * (1 + (tG - 1) * left), iB + a * (1 + (tB - 1) * left)
                pk = C[PAPER] if best < SNOWM else .50 if best == LEDM else .34 if best == RAYM else C[PAPER] * .85
                if BIG and best <= TRUNK:                   # needles: more colour in the ground, less in the stroke
                    q = 1 - _ss(.45, .80, tone)
                    pk *= 1 + (SOFTP - 1) * q
                    f = 1 + (SOFTI - 1) * q
                    iR, iG, iB = iR * f, iG * f, iB * f
                if BIG and (best == BG or best == FLOOR):   # mostly paper: a calm ground for everything in front
                    pk = .80 * min(1., (.13 / big) ** .75)          # lasers and splashes of light go into the characters
                    f = 1.9 if tone < .5 else 1.9 - 1.2 * (tone - .5)
                    iR, iG, iB = R * f + .006, G * f + .006, B * f + .006
                if scr > 0 and best != BG and _h(gx, gy, fr) < scr:
                    g = 1 + int(_h(gy, gx, fr + .5) * 93)
            wet = 0.
            if rain > .01 and tone < .45:                 # it falls through everything that is dark
                wet = _drop(gx, gy, C[BEAT], GY // zoom) * rain * (1 - _ss(.15, .45, tone))
                if wet > .05:
                    g = 1 + int(_h(gx, gy, math.floor(C[BEAT] * 1.5 + 7 * _h(gy, gx, 7.))) * 93.9)      # any letter there is
                else:
                    wet = 0.
            if calm > 0 and turn >= 0 and wet == 0 and g != was and was > 0 and (gx // 3 + gy // 2 + turn) & 1:     # not its turn yet, unless the light jumped
                if abs(tone - told[gy, gx]) < .30:
                    g = was
            pR, pG, pB = R * pk, G * pk, B * pk
            if BIG and nb > 0 and best != BG and best != FLOOR and not use_blocks:
                q = .80 * expo / nb
                m = max(bR, bG, bB) * expo / nb
                q *= min(1., (.13 / max(m, 1e-4)) ** .75)
                pR, pG, pB = max(pR, bR * q), max(pG, bG * q), max(pB, bB * q)
            if wet > 0:
                a = .30 if wet > rain * 1.1 else 0.       # the head of a drop is white-hot
                iR, iG, iB = max(iR, (tR + a) * wet), max(iG, (tG + a) * wet), max(iB, (tB + a) * wet)
                pR, pG, pB = pR + tR * wet * .10, pG + tG * wet * .10, pB + tB * wet * .10
            m = max(pR, pG, pB)
            if m > .55:
                f = .55 / m
                pR, pG, pB = pR * f, pG * f, pB * f
            if inv > 0 and tone > .12 and best < SNOWM and _h(math.floor(gx / 5.), math.floor(gy / 3.), 21. + math.floor(fr / 6)) < inv:
                pR, pG, pB, iR, iG, iB = iR * .85, iG * .85, iB * .85, iR * .06, iG * .06, iB * .06
            if flash > 0:
                a = flash * (.30 + .30 * tone)
                pR, pG, pB = pR + a, pG + a, pB + a * 1.05
                iR, iG, iB = iR + a, iG + a, iB + a
            if g != was:
                told[gy, gx] = tone
            elif calm > 0 and turn >= 0:                        # nor does it change colour for nothing
                a = max(abs(iR - ink[gy, gx, 0]), abs(iG - ink[gy, gx, 1]), abs(iB - ink[gy, gx, 2]))
                b = max(abs(pR - paper[gy, gx, 0]), abs(pG - paper[gy, gx, 1]), abs(pB - paper[gy, gx, 2]))
                w = .25 if best == BG or best == FLOOR else 1.              # the soft lights behind stay clean and round
                if a < w * calm * (.03 + .10 * max(iR, iG, iB)) and b < w * calm * (.004 + .08 * max(pR, pG, pB)):
                    iR, iG, iB = ink[gy, gx, 0], ink[gy, gx, 1], ink[gy, gx, 2]
                    pR, pG, pB = paper[gy, gx, 0], paper[gy, gx, 1], paper[gy, gx, 2]
            glyph[gy, gx] = g
            ink[gy, gx, 0], ink[gy, gx, 1], ink[gy, gx, 2] = iR, iG, iB
            paper[gy, gx, 0], paper[gy, gx, 1], paper[gy, gx, 2] = pR, pG, pB
            # What blooms: only the part that is really bright.
            f = max(0., big - .42) * (.55 if best == BG or best == FLOOR else 1.)
            f = min(f, 2.2) / big
            lum[gy, gx, 0], lum[gy, gx, 1], lum[gy, gx, 2] = R * f, G * f, B * f


@njit(**JIT_OPTS)
def blur(src, tmp, out, w, nx, ny):
    """Separable blur over the character grid; w is a half kernel."""
    n = len(w)
    for y in range(ny):
        for x in range(nx):
            for c in range(3):
                s = src[y, x, c] * w[0]
                for k in range(1, n):
                    a, b = x - k, x + k
                    if a >= 0:
                        s += src[y, a, c] * w[k]
                    if b < nx:
                        s += src[y, b, c] * w[k]
                tmp[y, x, c] = s
    asp = CELLW / CELLH
    m = int(math.ceil((n - 1) * asp)) + 1
    v = np.zeros(m, np.float32)
    tot = 0.
    for k in range(m):
        p = k / asp
        i = int(p)
        f = p - i
        a = w[i] if i < n else 0.
        b = w[i + 1] if i + 1 < n else 0.
        v[k] = a * (1 - f) + b * f
        tot += v[k] * (1 if k == 0 else 2)
    for k in range(m):
        v[k] /= tot
    for y in range(ny):
        for x in range(nx):
            for c in range(3):
                s = tmp[y, x, c] * v[0]
                for k in range(1, m):
                    a, b = y - k, y + k
                    if a >= 0:
                        s += tmp[a, x, c] * v[k]
                    if b < ny:
                        s += tmp[b, x, c] * v[k]
                out[y, x, c] = s


@njit(**JIT_OPTS)
def press(glyph, ink, paper, b1, b2, bloom, atlas, out):
    """Ink the characters onto the page, with light spilling between them.

    out is planar: G, B, R, the order ffmpeg calls gbrp."""
    cor = np.zeros((3, GY + 1, GX + 1), np.float32)
    for y in range(GY + 1):
        for x in range(GX + 1):
            ya, yb = max(0, y - 1), min(GY - 1, y)
            xa, xb = max(0, x - 1), min(GX - 1, x)
            for c in range(3):
                cor[c, y, x] = bloom * (.1875 * (b1[ya, xa, c] + b1[ya, xb, c] + b1[yb, xa, c] + b1[yb, xb, c])
                                        + .2875 * (b2[ya, xa, c] + b2[ya, xb, c] + b2[yb, xa, c] + b2[yb, xb, c]))
    al = np.empty(W, np.float32)
    ik, pp, gl = np.empty((3, W), np.float32), np.empty((3, W), np.float32), np.empty(W, np.float32)
    order = (1, 2, 0)
    for gy in range(GY):
        for gx in range(GX):
            for c in range(3):
                a, b = ink[gy, gx, c], paper[gy, gx, c]
                for x in range(gx * CELLW, gx * CELLW + CELLW):
                    ik[c, x], pp[c, x] = a, b
        for y in range(CELLH):
            v = np.float32((y + .5) / CELLH)
            Y = gy * CELLH + y
            for gx in range(GX):
                A = atlas[glyph[gy, gx], y]
                X = gx * CELLW
                for x in range(CELLW):
                    al[X + x] = A[x]
            for p in range(3):
                c = order[p]
                top, bot = cor[c, gy], cor[c, gy + 1]
                for gx in range(GX):
                    l = top[gx] + (bot[gx] - top[gx]) * v
                    r = top[gx + 1] + (bot[gx + 1] - top[gx + 1]) * v
                    d = (r - l) * np.float32(1. / CELLW)
                    X = gx * CELLW
                    for x in range(CELLW):
                        gl[X + x] = l + d * (x + np.float32(.5))
                row, ir, pr = out[p, Y], ik[c], pp[c]
                for x in range(W):
                    t = np.float32(1.9) * (pr[x] + gl[x] * np.float32(.55) + al[x] * (ir[x] + gl[x] * np.float32(.55)))
                    t = t * (1 + t * np.float32(.0625)) / (1 + t)
                    t = t if t < 1 else np.float32(1.)
                    row[x] = np.uint8(t * np.float32(255.) + np.float32(.5))


@njit(**JIT_OPTS)
def press_big(glyph, ink, paper, b1, b2, bloom, atlas, k, out):
    """The same print with characters k times the size."""
    nx, ny, cw, ch = GX // k, GY // k, CELLW * k, CELLH * k
    order = (1, 2, 0)
    for gy in range(ny):
        for gx in range(nx):
            g = glyph[gy, gx]
            for p in range(3):
                c = order[p]
                l = bloom * (.75 * b1[gy, gx, c] + 1.15 * b2[gy, gx, c]) * .55
                a0, a1 = paper[gy, gx, c] + l, ink[gy, gx, c] + l
                for y in range(ch):
                    for x in range(cw):
                        t = 1.9 * (a0 + atlas[g, y, x] * a1)
                        t = t * (1 + t * .0625) / (1 + t)
                        t = t if t < 1 else 1.
                        out[p, gy * ch + y, gx * cw + x] = np.uint8(t * 255. + .5)
