"""The camera that hears the drums. It works on the picture as it is, whatever the picture shows: a kick slams it closer and bulges it, every snare throws it to a new angle,
the sub bends it, and it never stands still in between."""
import math

import numpy as np
from numba import njit

from .ctl import IDX, SH, SW

PZ, PR, PX, PY, PB, PT, PU, PW, PWP = (IDX[n] for n in ("PZ", "PR", "PX", "PY", "PB", "PT", "PU", "PW", "PWP"))


@njit(cache=True, fastmath=True)
def _fold(x, n):
    """Beyond its edge the picture goes on as in a mirror."""
    m = 2. * n
    x = x - m * math.floor(x / m)
    return m - x if x >= n else x


@njit(cache=True, fastmath=True)
def warp(rgb, mat, z, roll, px, py, bulge, tx, ty, wave, phase, cx, cy, out, om):
    c, s = math.cos(roll), math.sin(roll)
    H, W = mat.shape
    for y in range(H):
        for x in range(W):
            u, v = (x + .5 - cx) / W, (y + .5 - cy) / W
            w = max(.25, 1. + tx * u + ty * v)
            u, v = u / w, v / w
            a, b = u * c + v * s, -u * s + v * c
            r2 = a * a + b * b
            k = (1. - bulge * math.exp(-r2 * 5.)) / z
            X = cx + (a * k + px + wave * math.sin(b * 7. + phase)) * W - .5
            Y = cy + (b * k + py + wave * .5 * math.sin(a * 6. - phase * 1.3)) * W - .5
            X, Y = _fold(X, W), _fold(Y, H)
            i, j = min(int(X), W - 1), min(int(Y), H - 1)
            f, g = X - i, Y - j
            i1, j1 = min(i + 1, W - 1), min(j + 1, H - 1)
            for q in range(3):
                out[y, x, q] = (rgb[j, i, q] * (1 - f) + rgb[j, i1, q] * f) * (1 - g) + (rgb[j1, i, q] * (1 - f) + rgb[j1, i1, q] * f) * g
            om[y, x] = mat[min(int(Y + .5), H - 1), min(int(X + .5), W - 1)]


def needed(C):
    return abs(C[PZ] - 1) + abs(C[PR]) + abs(C[PX]) + abs(C[PY]) + abs(C[PB]) + abs(C[PT]) + abs(C[PU]) + abs(C[PW]) > 1e-3


def apply(C, rgb, mat, cx, cy, out, om):
    # the thing the picture is about stays in it: everything turns round a point between it and the middle
    x, y = SW * .5 + (cx - SW * .5) * .6, SH * .5 + (cy - SH * .5) * .6
    warp(rgb, mat, float(C[PZ]), float(C[PR]), float(C[PX]), float(C[PY]), float(C[PB]), float(C[PT]), float(C[PU]), float(C[PW]), float(C[PWP]), float(x), float(y), out, om)


#            closer  roll   tilt sideways, up   shift
ANGLES = np.array([(1.00, .00, .00, .00, .00, .00),
                   (1.16, -.20, .42, -.10, .03, -.03),
                   (1.05, .13, -.50, .16, -.03, .02),
                   (1.30, .05, .00, .44, .00, .04),
                   (1.02, -.09, .50, .00, .02, .00),
                   (1.20, .26, -.16, -.36, -.03, -.02),
                   (1.08, -.15, -.46, .22, .03, .02),
                   (1.38, .03, .12, .10, .00, .00)])


#            round   up   nearer  wider  roll : the real camera, for the scenes that stand in space
PLACES = np.array([(0.00, .00, 1.00, 1.00, .00),          # nearer and wider at once: the thing stays as big, and gets a front and a back
                   (0.95, -.07, .60, .64, .20),
                   (-.70, .50, .86, .88, -.14),
                   (0.30, .03, .50, .56, .06),
                   (-1.25, -.05, .72, .76, -.24),
                   (1.60, .26, 1.05, 1.04, .12),
                   (-.35, .80, .80, .82, .30),
                   (0.10, -.09, .62, .70, -.08)])


def age(times, t):
    """Seconds since the latest of these moments, and its number."""
    times = np.unique(np.asarray(times, float))
    if not len(times):
        return np.full(len(t), 9.), np.full(len(t), -1)
    j = np.searchsorted(times, t + 1e-6, side="right") - 1
    return np.where(j >= 0, t - times[np.maximum(j, 0)], 9.), j


def drive(s, power=1., angles=1., space=1., spans=(), seed=0, sub=1., fast=1., light=None):
    """Write it into the controls of a whole clip. power: the hits; angles: how far the picture is thrown about on the snares; space: how far the real camera is.
    spans: (bar, bar, power, angles, space) where it should be more or less than that; the later ones win."""
    t = s.t
    kick, snare = np.asarray(s.kicks, float) * s.spb, np.asarray(s.snares, float) * s.spb
    tk, jk = age(kick, t)
    ts, js = age(snare, t)
    P, A, R = np.full(s.n, float(power)), np.full(s.n, float(angles)), np.full(s.n, float(space))
    for b0, b1, p, a, r in spans:
        i0, i1 = s.frame(b0), s.frame(b1)
        P[i0:i1], A[i0:i1], R[i0:i1] = p, a, r
    loud = np.clip(s.a["loud"] * 1.5, .25, 1.)
    P = P * loud
    k = np.exp(-tk / (.085 / fast))
    n = np.exp(-ts / (.11 / fast))
    way = np.where(js % 2 == 0, 1., -1.)
    # every snare throws the camera to the next angle; it gets there within two pictures and drifts on from there
    order = np.random.default_rng(seed).permutation(len(ANGLES))
    order = np.array([order[i % len(order)] for i in range(4096)])
    now, old = ANGLES[order[np.maximum(js, 0) + 1]], ANGLES[order[np.maximum(js, 0)]]
    go = (1 - (1 - np.clip(ts / .066, 0, 1)) ** 3)[:, None]
    pose = (old + (now - old) * go)
    hold = np.minimum(ts, 1.2)
    a = A * np.clip(P, 0, 1)
    z = 1 + (pose[:, 0] - 1) * a + .10 * hold * a
    C = s.C
    # the real camera: there in two pictures as well, and then it swings on, fast at first
    q = np.random.default_rng(seed + 7).permutation(len(PLACES))
    q = np.array([q[i % len(q)] for i in range(4096)])
    pose3 = PLACES[q[np.maximum(js, 0)]] + (PLACES[q[np.maximum(js, 0) + 1]] - PLACES[q[np.maximum(js, 0)]]) * go
    r = R * np.clip(P, 0, 1)
    C[:, IDX["YAW"]] += r * (pose3[:, 0] + way * (.30 * (1 - np.exp(-ts / .13)) + .70 * hold))
    C[:, IDX["PITCH"]] += r * pose3[:, 1]
    C[:, IDX["DIST"]] *= (1 + (pose3[:, 2] - 1) * r) * (1 - .16 * np.minimum(R, 1) * P * k)
    C[:, IDX["FOV"]] *= (1 + (pose3[:, 3] - 1) * r) * (1 + .10 * np.minimum(R, 1) * P * k)
    C[:, IDX["ROLL"]] += r * pose3[:, 4]
    C[:, PZ] *= z * (1 + .24 * P * k) * (1 + .10 * P * n)
    C[:, PR] += pose[:, 1] * a + way * (.13 * P * n * np.cos(ts * TAU / .24) + .05 * a * hold)
    C[:, PT] += pose[:, 2] * a + way * .42 * P * n
    C[:, PU] += pose[:, 3] * a - .30 * P * k
    C[:, PX] += pose[:, 4] * a + way * .055 * P * n
    C[:, PY] += pose[:, 5] * a - .040 * P * k * np.cos(tk * TAU / .16)
    C[:, PB] += .34 * P * k - .12 * P * n
    C[:, PW] += sub * .012 * P * np.clip(s.a["sub"], 0, 1) * (1 - k)
    C[:, PWP] = t * 21.
    # nearer makes the picture brighter as a whole, and that would be a flash on every drum: the light stays the same, only the thing itself comes at us
    near = (1 + .24 * P * k) * (1 + (pose[:, 0] - 1) * a) * (1 + np.minimum(R, 1) * P * k * (.30 if light is None else 0))
    C[:, IDX["EXPO"]] *= np.where(R > 0, near ** -(.95 if light is None else light), 1.)
    C[:, IDX["CHROMA"]] = np.maximum(C[:, IDX["CHROMA"]], 3.2 * P * n + 2.2 * P * k)
    return s


TAU = 2 * math.pi
