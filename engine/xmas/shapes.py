"""The tree as a cloud of lit points, and everything it can turn into.

Every shape holds the same number of points in a matching order, so point i of
the tree has a sensible partner in the heart or the bell.
"""

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

from . import FONTS
from .ctl import TALL, TIERS

SLICES, SECTORS = 60, 12
CHUNKS = SLICES * SECTORS
NEEDLE, TRUNK, TINSEL, STAR, GIFT, BULB, BALL = range(7)
TAU = 2 * np.pi


def unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


def tier_table():
    t = np.arange(TIERS) / TIERS
    y0 = .17 + 1.92 * t ** .93
    h = .66 * (1 - .50 * t)
    r1 = .86 * (1 - t) ** .90 + .085
    return y0, h, r1, r1 * .22


def envelope(y):
    """Outer radius of the foliage at height y."""
    y0, h, r1, r0 = tier_table()
    y = np.asarray(y, float)[..., None]
    u = np.clip(1 - (y - y0) / h, 0, 1)
    r = np.where((y >= y0 - .02) & (y <= y0 + h), r0 + (r1 - r0) * u ** 1.1, 0)
    return r.max(-1)


def tree(rng, pal, n_needles=23000, per=5):
    y0, h, r1, r0 = tier_table()
    area = r1 * h
    tier = rng.choice(TIERS, n_needles, p=area / area.sum())
    u = rng.random(n_needles) ** .62
    branches = np.array([16, 15, 13, 12, 10, 8, 6])[tier]
    lobe = rng.triangular(-1, 0, 1, n_needles) * .55 + rng.uniform(-1, 1, n_needles) * .45
    th = TAU * (rng.integers(0, 1000, n_needles) % branches + .5 * lobe) / branches + tier * 1.7
    lift = np.cos(lobe * np.pi) * .5 + .5                      # 1 along the bough, 0 between boughs
    r = r0[tier] + (r1[tier] - r0[tier]) * u ** 1.1
    r = r * (1 - .20 * (1 - lift) * u) * rng.uniform(.93, 1.05, n_needles)
    y = y0[tier] + h[tier] * (1 - u) - .05 * (1 - lift) * u - .035 * u ** 3
    radial = np.stack([np.cos(th), np.zeros_like(th), np.sin(th)], 1)
    side = np.stack([-np.sin(th), np.zeros_like(th), np.cos(th)], 1)
    up = np.array([0, 1., 0])
    p = radial * r[:, None] + up * y[:, None]
    slope = np.arctan2(h, r1 - r0)[tier]
    n = radial * np.sin(slope)[:, None] + up * np.cos(slope)[:, None] + side * (lobe * .75)[:, None]
    n = unit(n + rng.normal(0, .22, n.shape))
    d = unit(radial * 1.0 - up * .55 + side * (lobe * .9 + rng.normal(0, .5, n_needles))[:, None] + rng.normal(0, .22, n.shape))
    length = rng.uniform(.035, .075, n_needles)
    s = (np.arange(per) / (per - 1))[None, :, None]
    pts = (p[:, None] + d[:, None] * s * length[:, None, None]).reshape(-1, 3)
    nn = np.repeat(n, per, 0)
    shade = (.07 + .93 * u ** 1.9) * (.38 + .62 * lift) * rng.uniform(.65, 1.3, n_needles)
    tip = np.tile(np.linspace(0, 1, per), n_needles)
    mix = np.clip(.15 + .55 * tip + .35 * np.repeat(u * lift, per), 0, 1)[:, None]
    col = np.array(pal["needle"][0]) * (1 - mix) + np.array(pal["needle"][1]) * mix
    col = col * np.repeat(shade, per)[:, None]
    if pal.get("snow", 0):
        clump = np.sin(th * 5.3 + tier * 2.1) * np.sin(th * 11.7 + tier) + rng.normal(0, .35, n_needles)
        snowy = np.repeat((u > .50) & (lift > .35) & (clump > 1.05 - 1.5 * pal["snow"]), per)
        col[snowy] = np.array(pal["snowcol"]) * np.repeat(rng.uniform(.75, 1.1, n_needles), per)[snowy, None]
        nn[snowy] = unit(nn[snowy] + up * .8)
    kind = np.full(len(pts), NEEDLE)
    tiers = np.repeat(tier, per)

    bough = np.floor(TAU ** -1 * (th - tier * 1.7) * branches + .5).astype(int) % branches
    first = np.concatenate([[0], np.cumsum([16, 15, 13, 12, 10, 8, 6])])[tier]
    piece = np.repeat((first + bough) * 2 + (u > .52 + .1 * np.sin(th * 9)), per)       # every bough snaps in two
    parts = [(pts, nn, col, kind, tiers, np.full(len(pts), .0125))]
    pieces = [piece]
    base_id = 160

    m = 3000                                                    # trunk
    a, yy = rng.random(m) * TAU, rng.uniform(0, .36, m)
    rr = .085 + .03 * np.exp(-yy * 14)
    ns = np.stack([np.cos(a), np.zeros(m), np.sin(a)], 1)
    parts.append((ns * rr[:, None] + up * yy[:, None], ns, np.array(pal["trunk"]) * rng.uniform(.6, 1.3, (m, 1)),
                  np.full(m, TRUNK), np.zeros(m, int), np.full(m, .013)))
    pieces.append(base_id + np.minimum(yy / .19, 1).astype(int))
    base_id += 2

    m = 11000                                                   # tinsel winding down
    k = rng.random(m) ** .72
    turns = 6.2
    a = k * TAU * turns
    yy = 2.06 - 1.86 * k
    rr = envelope(yy) * 1.0 + .02
    sag = -.045 * np.abs(np.sin(a * 2.5)) * (.4 + k)
    fluff = rng.normal(0, 1, (m, 3)) * np.array([.016, .018, .016])
    base = np.stack([np.cos(a) * rr, yy + sag, np.sin(a) * rr], 1)
    parts.append((base + fluff, unit(np.stack([np.cos(a), np.full(m, .35), np.sin(a)], 1) + rng.normal(0, .6, (m, 3))),
                  np.array(pal["tinsel"]) * rng.uniform(.5, 1.5, (m, 1)), np.full(m, TINSEL), None, np.full(m, .0125)))
    pieces.append(base_id + np.minimum(k * 44, 43).astype(int))
    base_id += 44

    parts.append(star(rng, 5200, (0, 2.36, 0), .185, pal["star"]))
    pieces.append(np.full(len(parts[-1][0]), base_id))
    base_id += 1

    boxes = pal["gifts"]                                        # presents
    spots = [(-.52, .56, .15, .5), (.47, .62, .17, -.35), (.0, .82, .12, .15), (.80, .22, .13, .8), (-.84, .10, .13, -.6),
             (-.35, -.80, .19, .2), (.5, -.72, .16, 1.0)]
    for (x, z, s, rot), (c1, c2) in zip(spots, boxes):
        m = 2100
        q, qn, qc = box(rng, m, (s, s * rng.uniform(.75, 1.15), s), c1, c2)
        c, sn = np.cos(rot), np.sin(rot)
        R = np.array([[c, 0, sn], [0, 1, 0], [-sn, 0, c]])
        q = q @ R.T + np.array([x, q[:, 1].max() * 1.0, z])
        parts.append((q, qn @ R.T, qc, np.full(m, GIFT), np.zeros(m, int), np.full(m, .0145)))
        pieces.append(np.full(m, base_id))
        base_id += 1

    P, N, C, K, T, S = [], [], [], [], [], []
    mid = y0 + h * .35
    for p, n, c, kk, tt, ss in parts:
        if tt is None:
            tt = np.abs(p[:, 1:2] - mid).argmin(1)
        P.append(p); N.append(n); C.append(c); K.append(kk); T.append(tt); S.append(ss)
    return tuple(np.concatenate(v) for v in (P, N, C, K, T, S, pieces))


def star(rng, m, centre, R, col, depth=.33):
    """Five-pointed star with ridged faces."""
    k = rng.integers(0, 10, m)
    a0 = np.pi / 2 + k * np.pi / 5
    a1 = a0 + np.pi / 5
    ra = np.where(k % 2 == 0, R, R * .42)
    rb = np.where(k % 2 == 0, R * .42, R)
    A = np.stack([np.cos(a0) * ra, np.sin(a0) * ra, np.zeros(m)], 1)
    B = np.stack([np.cos(a1) * rb, np.sin(a1) * rb, np.zeros(m)], 1)
    side = np.where(rng.random(m) < .5, 1., -1.)
    O = np.stack([np.zeros(m), np.zeros(m), side * R * depth], 1)
    u, v = rng.random(m), rng.random(m)
    flip = u + v > 1
    u[flip], v[flip] = 1 - u[flip], 1 - v[flip]
    p = O + (A - O) * u[:, None] + (B - O) * v[:, None]
    n = unit(np.cross(A - O, B - O)) * side[:, None]
    n = np.where((n[:, 2:] * side[:, None]) < 0, -n, n)
    return (p + np.array(centre), n, np.array(col) * np.ones((m, 1)), np.full(m, STAR), np.full(m, TIERS - 1), np.full(m, .011))


def box(rng, m, half, c1, c2, ribbon=.16):
    face = rng.integers(0, 6, m)
    ax, sg = face // 2, (face % 2) * 2 - 1
    uv = rng.uniform(-1, 1, (m, 2))
    p, n = np.zeros((m, 3)), np.zeros((m, 3))
    o1, o2 = (ax + 1) % 3, (ax + 2) % 3
    i = np.arange(m)
    p[i, ax], p[i, o1], p[i, o2] = sg, uv[:, 0], uv[:, 1]
    n[i, ax] = sg
    on = (np.abs(p[:, 0]) < ribbon) & (ax != 0) | (np.abs(p[:, 2]) < ribbon) & (ax != 2)
    c = np.where(on[:, None], np.array(c2), np.array(c1))
    # Darken towards the edges so each face reads as a face.
    c = c * (1 - .35 * np.maximum(np.abs(uv[:, :1]), np.abs(uv[:, 1:])) ** 6)
    return p * np.array(half), n, c


def bulbs(rng, count, turns=9.5, phase=0., hand=1):
    k = (np.arange(count) + .5) / count
    k = k ** .66
    a = hand * k * TAU * turns + phase
    y = 2.08 - 1.86 * k
    r = envelope(y) * 1.03 + .018
    return np.stack([np.cos(a) * r, y, np.sin(a) * r], 1)


def balls(rng, count):
    y0, h, r1, r0 = tier_table()
    out, rad = [], []
    w = r1[:-1] / r1[:-1].sum()
    per = np.maximum(2, np.round(w * count).astype(int))
    for t, c in enumerate(per):
        for j in range(c):
            a = TAU * (j + rng.uniform(-.18, .18)) / c + t * 2.4
            r = r1[t] * rng.uniform(.93, 1.02)
            s = rng.uniform(.056, .086) * (1 - .42 * t / TIERS)
            out.append((np.cos(a) * r, y0[t] - s * .35 + rng.uniform(0, .05), np.sin(a) * r))
            rad.append(s)
    return np.array(out), np.array(rad)


# ---------------------------------------------------------------- other shapes
# Each returns points, normals, colours and a "pump" direction for that shape.

def heart(rng, m, col=(1., .12, .38), col2=(1., .55, .75), size=.98, y=1.18):
    d = unit(rng.normal(0, 1, (m * 2, 3)) * np.array([1, 1, .8]))
    lo, hi = np.zeros(len(d)), np.full(len(d), 2.2)
    base = np.array([0, .12, 0])

    def f(q):
        a, b, c = q[:, 0], q[:, 1], q[:, 2]
        g = a * a + 2.6 * c * c + b * b - 1
        return g ** 3 - a * a * b ** 3 - .1125 * c * c * b ** 3
    for _ in range(26):
        mid = (lo + hi) / 2
        inside = f(base + d * mid[:, None]) < 0
        lo, hi = np.where(inside, mid, lo), np.where(inside, hi, mid)
    p = base + d * lo[:, None]
    e = 1e-3
    g = np.stack([f(p + np.eye(3)[k] * e) - f(p - np.eye(3)[k] * e) for k in range(3)], 1)
    n = unit(g)
    # Even out the density: distant parts of the surface get too few rays.
    w = lo ** 2 / np.maximum(.25, np.abs((n * d).sum(1)))
    keep = rng.choice(len(p), m, replace=False, p=w / w.sum())
    p, n = p[keep], n[keep]
    t = np.clip(.5 + .5 * p[:, 1:2], 0, 1) ** 1.5
    c = np.array(col) * (1 - t * .5) + np.array(col2) * t * .5
    c = c * rng.uniform(.8, 1.15, (m, 1))
    # Piped icing: a line inside the edge, dots along it, a snowflake in the middle.
    x, yy = p[:, 0], p[:, 1]
    lo, hi = np.zeros(m), np.full(m, 3.)
    for _ in range(24):
        k = (lo + hi) / 2
        u, v = x / np.maximum(k, 1e-3), (yy - .12) / np.maximum(k, 1e-3) + .12
        inside = (u * u + v * v - 1) ** 3 - u * u * v ** 3 < 0
        lo, hi = np.where(inside, lo, k), np.where(inside, k, hi)
    ice = np.array([1.25, 1.2, 1.3])
    ang = np.arctan2(yy - .12, x)
    c[np.abs(hi - .78) < .024] = ice
    c[(np.abs(hi - .885) < .024) & (np.sin(ang * 30) > .15)] = ice
    r, sect = np.hypot(x, yy - .16), (np.arctan2(yy - .16, x) + np.pi / 6) % (np.pi / 3) - np.pi / 6
    along, off = r * np.cos(sect), np.abs(r * np.sin(sect))
    flake = (along < .46) & ((off < .022) | ((off > .0) & (np.abs(off - (along - .20) * 1.0) < .024) & (along < .32)) | ((np.abs(off - (along - .33) * 1.0) < .022) & (along < .43)))
    c[flake & (np.abs(n[:, 2]) > .3)] = ice
    q = p * size * .86 + np.array([0, y, 0])
    mc = int(m * .035)                                          # gold cap and loop
    j = rng.choice(np.flatnonzero(np.abs(p[:, 2]) < .2), mc, replace=False)
    a, b = rng.random(mc) * TAU, rng.random(mc) * TAU
    top = q[np.abs(p[:, 0]) < .03, 1].max()
    ring = np.stack([np.cos(a) * (.10 + .022 * np.cos(b)), np.sin(a) * (.10 + .022 * np.cos(b)) + top + .16, .022 * np.sin(b)], 1)
    cap = np.stack([np.cos(a) * .085, top - .03 + .10 * rng.random(mc), np.sin(a) * .085], 1)
    pick = rng.random(mc) < .5
    q[j] = np.where(pick[:, None], ring, cap)
    n[j] = np.where(pick[:, None], np.stack([np.cos(a) * np.cos(b), np.sin(a) * np.cos(b), np.sin(b)], 1), np.stack([np.cos(a), 0 * a, np.sin(a)], 1))
    c[j] = GOLD
    d = n * .16 + p * .08
    d[j] = np.array([0, .05, 0])
    return q, n, c, d


def revolve(rng, m, prof, col, y=0.):
    """Surface of revolution from a polyline of (radius, height)."""
    prof = np.asarray(prof, float)
    a, b = prof[:-1], prof[1:]
    w = np.linalg.norm(b - a, axis=1) * (a[:, 0] + b[:, 0] + .02)
    k = rng.choice(len(a), m, p=w / w.sum())
    t = rng.random(m)
    r = a[k, 0] + (b[k, 0] - a[k, 0]) * t
    h = a[k, 1] + (b[k, 1] - a[k, 1]) * t
    th = rng.random(m) * TAU
    dr, dh = (b - a)[k].T
    nr, nh = dh, -dr
    L = np.hypot(nr, nh) + 1e-9
    n = np.stack([np.cos(th) * nr / L, nh / L, np.sin(th) * nr / L], 1)
    p = np.stack([np.cos(th) * r, h + y, np.sin(th) * r], 1)
    return p, n, np.array(col) * np.ones((m, 1)), th, h


def bell(rng, m, col=(1., .72, .22), dark=(.75, .42, .10), y=.25, s=1.):
    prof = np.array([(.02, 1.78), (.16, 1.77), (.30, 1.70), (.40, 1.55), (.455, 1.35), (.49, 1.1), (.535, .85),
                     (.61, .60), (.74, .38), (.86, .27), (.90, .20), (.88, .14), (.80, .15), (.70, .22)])[::-1] * s
    m1 = int(m * .84)
    p, n, c, th, h = revolve(rng, m1, prof, col, y)
    band = ((np.abs(h - .62 * s) < .035 * s) | (np.abs(h - .33 * s) < .03 * s) | (np.abs(h - 1.42 * s) < .03 * s))
    c = np.where(band[:, None], np.array(dark), c) * rng.uniform(.90, 1.08, (m1, 1))
    a = np.arctan2(n[:, 0], n[:, 2])                             # polished: a bright streak, a dark one, a warm edge
    streak = lambda at, wide: np.exp(-((a - at) / wide) ** 2)[:, None]
    c = c * (1.02 - .55 * streak(-.02, .30) - .62 * streak(1.05, .42) - .35 * streak(-1.25, .30)) + np.array([.95, .88, .62]) * .85 * streak(-.55, .12) + np.array([.55, .32, .08]) * streak(1.50, .14)
    m2 = int(m * .07)                                            # clapper
    d = unit(rng.normal(0, 1, (m2, 3)))
    p2 = d * .15 * s + np.array([0, y + .10 * s, 0])
    m3 = m - m1 - m2                                             # bow
    t = rng.random(m3) * TAU
    lobe = np.where(rng.random(m3) < .5, 1, -1)
    rr = np.sin(t / 2) ** 2
    q = np.stack([lobe * .42 * rr * np.abs(np.cos(t / 2 - np.pi / 2)) ** .4, .17 * np.sin(t) * np.sqrt(rr), rng.uniform(-.09, .09, m3)], 1) * s
    q += np.array([0, y + 1.86 * s, 0])
    red = np.array([1., .13, .16])
    P = np.concatenate([p, p2, q])
    N = np.concatenate([n, d, unit(np.stack([np.cos(t) * lobe, np.sin(t), rng.normal(0, .4, m3) + .5], 1))])
    C = np.concatenate([c, np.array(dark) * 1.1 * np.ones((m2, 1)), red * rng.uniform(.7, 1.2, (m3, 1))])
    return P, N, C, np.stack([P[:, 0], np.zeros(m), P[:, 2]], 1) * .22


def gift(rng, m, c1=(.86, .08, .12), c2=(1., .80, .30), s=.80, y=.0):
    m1 = int(m * .84)
    p, n, c = box(rng, m1, (s, s * .86, s), c1, c2, .13)
    p += np.array([0, s * .86 + y, 0])
    # Lid: a slightly wider band around the top.
    lid = (p[:, 1] > y + s * 1.45) & (np.abs(n[:, 1]) < .5)
    p[lid] = p[lid] * np.array([1.06, 1, 1.06])
    c[lid] *= 1.18
    stripes = (np.sin((p[:, 0] + p[:, 1] + p[:, 2]) * 11) > .55) & (np.abs(c - np.array(c2)).sum(1) > .5)
    c[stripes] = c[stripes] * .55 + np.array([.45, .38, .36])
    m2 = m - m1
    t = rng.random(m2) * TAU
    k = rng.integers(0, 4, m2)
    a = k * np.pi / 2 + np.pi / 4
    rr = np.sin(t / 2) ** 2
    out = .52 * s * rr
    top = y + s * 1.72
    wid = rng.uniform(-.08, .08, m2) * s
    q = np.stack([np.cos(a) * out - np.sin(a) * wid, top + .30 * s * np.abs(np.sin(t)) * np.sqrt(rr) + .02, np.sin(a) * out + np.cos(a) * wid], 1)
    nn = unit(np.stack([np.cos(a) * np.cos(t), np.abs(np.sin(t)) + .3, np.sin(a) * np.cos(t)], 1))
    P, N = np.concatenate([p, q]), np.concatenate([n, nn])
    C = np.concatenate([c, np.array(c2) * rng.uniform(.75, 1.2, (m2, 1))])
    cen = np.array([0, y + s * .86, 0])
    return P, N, C, (P - cen) * .30


def santa_hat(rng, m, y=.05):
    m1, m2 = int(m * .66), int(m * .24)
    k = rng.random(m1) ** .62                                   # 0 at the tip
    th = rng.random(m1) * TAU
    r = .74 * k ** .92
    h = 1.72 * (1 - k)
    bend = (1 - k) ** 2.2
    cx = .78 * bend
    drop = -.55 * bend ** 1.5
    folds = 1 + .05 * np.sin(th * 5 + k * 9) * (1 - k * .5)
    p = np.stack([cx + np.cos(th) * r * folds, y + .30 + h + drop, np.sin(th) * r * folds], 1)
    n = unit(np.stack([np.cos(th) - .25 * bend, np.full(m1, .42) + .4 * bend, np.sin(th)], 1))
    c = np.array([.92, .07, .10]) * rng.uniform(.75, 1.15, (m1, 1)) * (.65 + .35 * (np.sin(th * 5 + k * 9) * .5 + .5))[:, None]
    t, f = rng.random(m2) * TAU, rng.random(m2) * TAU            # fur brim
    lump = 1 + .10 * np.sin(t * 13) + rng.normal(0, .05, m2)
    p2 = np.stack([np.cos(t) * (.78 + .15 * np.cos(f) * lump), y + .26 + .17 * np.sin(f) * lump, np.sin(t) * (.78 + .15 * np.cos(f) * lump)], 1)
    n2 = unit(np.stack([np.cos(t) * np.cos(f), np.sin(f), np.sin(t) * np.cos(f)], 1) + rng.normal(0, .25, (m2, 3)))
    m3 = m - m1 - m2
    d = unit(rng.normal(0, 1, (m3, 3)))
    p3 = d * (.20 + rng.normal(0, .012, (m3, 1))) + np.array([.80, y + 1.42, 0])
    white = np.array([.95, .96, 1.])
    P = np.concatenate([p, p2, p3]) + np.array([-.14, 0, 0])
    N = np.concatenate([n, n2, unit(d + rng.normal(0, .2, d.shape))])
    C = np.concatenate([c, white * rng.uniform(.8, 1.1, (m2, 1)), white * rng.uniform(.8, 1.1, (m3, 1))])
    return P, N, C, np.stack([P[:, 0], np.zeros(m), P[:, 2]], 1) * .2


def vinyl(rng, m, label=(.95, .16, .14), y=1.18, R=1.12):
    m1 = int(m * .93)
    r = np.sqrt(rng.uniform(.012, 1, m1)) * R
    th = rng.random(m1) * TAU
    front = np.where(rng.random(m1) < .72, 1., -1.)
    p = np.stack([np.cos(th) * r, np.sin(th) * r + y, front * .014], 1)
    radial = np.stack([np.cos(th), np.sin(th), np.zeros(m1)], 1)
    groove = np.sin(r * 160)
    n = unit(radial * (.85 * np.sign(groove))[:, None] + np.stack([np.zeros(m1), np.zeros(m1), front * .9], 1))
    black = np.array([.16, .15, .19])
    c = black * (1 + .6 * (np.sin(r * 38) > .86))[:, None] * rng.uniform(.8, 1.2, (m1, 1))
    gap = (np.abs(r - .47 * R) < .012) | (np.abs(r - .72 * R) < .010) | (r > .975 * R)
    c[gap] = np.array([.42, .40, .46])
    lab = r < .345 * R
    c[lab] = np.array(label) * rng.uniform(.9, 1.1, (lab.sum(), 1))
    ringed = lab & (np.abs(r - .30 * R) < .012 * R)
    c[ringed] = np.array([1., .92, .75])
    # Label print: one bright wedge so the spin is easy to read.
    wedge = lab & (r > .10 * R) & (r < .27 * R) & (np.abs((th * 5 / TAU) % 1 - .5) < .13)
    c[wedge] = np.array([1., .90, .70])
    n[lab] = np.array([0, 0, 1.]) * front[lab, None]
    m2 = m - m1
    s = star(rng, m2, (0, y, .03), .085, (1., .86, .35))
    P = np.concatenate([p, s[0]]); N = np.concatenate([n, s[1]]); C = np.concatenate([c, s[2]])
    return P, N, C, (P - np.array([0, y, 0])) * .16


def speaker(rng, m, y=1.18, R=1.08, col=(.95, .55, .16)):
    """A subwoofer facing the camera. The pump vector drives the cone."""
    r = np.sqrt(rng.uniform(.0, 1, m)) * R
    th = rng.random(m) * TAU
    q = r / R
    z = np.where(q > .90, .10, np.where(q > .74, .10 + .09 * np.sin((q - .74) / .16 * np.pi), np.where(q > .26, .10 - .52 * (.74 - q), -.15 + .20 * np.sqrt(np.maximum(0, 1 - (q / .26) ** 2)))))
    dz = np.where(q > .90, 0, np.where(q > .74, .09 * np.pi / .16 * np.cos((q - .74) / .16 * np.pi), np.where(q > .26, .52, -.20 * (q / .26 ** 2) / np.sqrt(np.maximum(.05, 1 - (q / .26) ** 2))))) / R
    n = unit(np.stack([-np.cos(th) * dz, -np.sin(th) * dz, np.ones(m)], 1))
    p = np.stack([np.cos(th) * r, np.sin(th) * r + y, z], 1)
    c = np.where((q > .90)[:, None], np.array([.62, .60, .66]), np.where((q > .74)[:, None], np.array([.30, .28, .34]), np.where((q > .26)[:, None], np.array(col) * .8, np.array([1., .90, .72]))))
    ribs = (q > .26) & (q < .74) & (np.sin(q * 70) > .55)
    c = np.where(ribs[:, None], c * .45, c) * rng.uniform(.85, 1.15, (m, 1))
    bolt = (q > .92) & (q < .98) & (np.abs((th * 8 / TAU) % 1 - .5) < .07)
    c = np.where(bolt[:, None], np.array([1., .9, .6]), c)
    drive = np.where(q > .90, 0, np.where(q > .74, (.90 - q) / .16, 1.))
    return p, n, c, np.stack([np.zeros(m), np.zeros(m), drive * .55], 1)


def snowflake(rng, m, y=1.18, R=1.18, col=(.80, .93, 1.)):
    segs = []
    for k in range(6):
        a = k * TAU / 6 + np.pi / 6
        e = np.array([np.cos(a), np.sin(a)])
        segs.append((np.zeros(2), e, .040))
        for f, L, w in ((.30, .20, .026), (.50, .34, .028), (.70, .24, .024), (.86, .13, .02)):
            for s in (-1, 1):
                b = a + s * np.pi / 3
                segs.append((e * f, e * f + np.array([np.cos(b), np.sin(b)]) * L, w))
        a2 = a + np.pi / 6
        e1 = np.array([np.cos(a), np.sin(a)]) * .20
        e2 = np.array([np.cos(a + TAU / 6), np.sin(a + TAU / 6)]) * .20
        segs.append((e1, e2, .026))
    A = np.array([s[0] for s in segs]); B = np.array([s[1] for s in segs]); W = np.array([s[2] for s in segs])
    L = np.linalg.norm(B - A, axis=1)
    w = L * W
    k = rng.choice(len(segs), m, p=w / w.sum())
    t = rng.random(m)
    phi = rng.random(m) * TAU
    d = (B - A)[k] / L[k, None]
    side = np.stack([-d[:, 1], d[:, 0]], 1)
    q = A[k] + (B - A)[k] * t[:, None] + side * (np.cos(phi) * W[k])[:, None]
    z = np.sin(phi) * W[k] * 1.2
    n = unit(np.stack([side[:, 0] * np.cos(phi), side[:, 1] * np.cos(phi), np.sin(phi)], 1))
    p = np.stack([q[:, 0] * R, q[:, 1] * R + y, z], 1)
    c = np.array(col) * rng.uniform(.75, 1.15, (m, 1))
    return p, n, c, (p - np.array([0, y, 0])) * .2


def blobs(rng, m, parts, whole=()):
    """Skin of a pile of ellipsoids. parts: centre, radii, tag, share of points.
    Parts tagged in `whole` are kept even where others cover them."""
    P, N, T = [], [], []
    area = [(r[0] * r[1] + r[1] * r[2] + r[0] * r[2]) * w for _, r, _, w in parts]
    for i, (c, r, tag, _) in enumerate(parts):
        c, r = np.array(c, float), np.array(r, float)
        k = int(m * 2.6 * area[i] / sum(area)) + 40
        d = unit(rng.normal(0, 1, (k, 3)))
        g = np.linalg.norm(d / r, axis=1)
        d = d[rng.random(k) < g / g.max()]
        p = d * r + c
        ok = np.ones(len(p), bool)
        if tag not in whole:
            for j, (c2, r2, t2, _) in enumerate(parts):
                if j != i and t2 not in whole:
                    ok &= (((p - np.array(c2)) / np.array(r2)) ** 2).sum(1) > .985
        P.append(p[ok]); N.append(unit(d / r)[ok]); T += [tag] * int(ok.sum())
    P, N, T = np.concatenate(P), np.concatenate(N), np.array(T)
    k = rng.choice(len(P), m, replace=len(P) < m)
    return P[k], N[k], T[k]


def tube(rng, m, path, r):
    """A round tube along a polyline. Returns points, normals, distance along it, angle around it."""
    path = np.asarray(path, float)
    seg = np.linalg.norm(np.diff(path, axis=0), axis=1)
    cum = np.concatenate([[0], np.cumsum(seg)])
    s = rng.random(m) * cum[-1]
    k = np.clip(np.searchsorted(cum, s) - 1, 0, len(seg) - 1)
    f = (s - cum[k]) / seg[k]
    p = path[k] + (path[k + 1] - path[k]) * f[:, None]
    t = unit(np.gradient(path, axis=0))
    t = unit(t[k] * (1 - f[:, None]) + t[k + 1] * f[:, None])
    u = unit(np.cross(t, np.array([0, 0, 1.]) + 1e-6))
    v = np.cross(t, u)
    a = rng.random(m) * TAU
    n = u * np.cos(a)[:, None] + v * np.sin(a)[:, None]
    return p + n * np.asarray(r)[..., None] if np.ndim(r) else p + n * r, n, s, a


def speckle(rng, m, lo=.88, hi=1.1):
    return rng.uniform(lo, hi, (m, 1))


WHITE, RED, GOLD, GREEN = np.array([.96, .97, 1.02]), np.array([.95, .07, .09]), np.array([1., .74, .26]), np.array([.08, .50, .17])


def santa(rng, m, y=1.10, cool=True):
    """Father Christmas in shades, unless he is not cool. The pump vector is a belly laugh."""
    mh = int(m * .30)
    k = m - mh
    parts = [((0, .10, 0), (.50, .52, .46), "face", 1.1), ((0, .035, .50), (.12, .108, .12), "nose", 2.),
             ((0, -.50, .10), (.60, .62, .42), "beard", 1.), ((0, -.345, .43), (.17, .11, .12), "mouth", 2.2), ((0, .20, .46), (.09, .028, .05), "rim", 4.)]
    for q in (-1, 1):
        parts += [((q * .27, -.02, .34), (.15, .13, .13), "cheek", 1.5), ((q * .43, -.13, .04), (.20, .42, .34), "beard", 1.),
                  ((q * .17, -.170, .47), (.235, .105, .13), "stache", 1.7), ((q * .205, .175, .425), (.190, .140, .080), "lens", 2.6),
                  ((q * .21, .355, .40), (.165, .050, .07), "brow", 2.5)]
    if not cool:
        parts = [p for p in parts if p[2] not in ("lens", "rim")]
    P, N, T = blobs(rng, k, parts)
    x, yy, z = P.T
    col = dict(face=(1., .62, .44), cheek=(1., .34, .30), nose=(1., .38, .32), beard=WHITE, stache=WHITE * 1.08, mouth=(.55, .03, .05), lens=(.015, .015, .025),
               rim=(.015, .015, .025), brow=WHITE)
    C = np.array([col[t] for t in T]) * speckle(rng, k)
    curl = T == "beard"
    lock = .5 + .5 * np.sin(np.arctan2(x, -yy + .25) * 15 + 1.8 * np.sin(yy * 10) + 1.2 * np.sin(yy * 23))      # wavy locks running down
    C[curl] *= (np.array([.52, .58, .74]) * (1 - lock[:, None] ** .7) + np.array([1.06, 1.05, 1.04]) * lock[:, None] ** .7)[curl]
    P[curl] += N[curl] * (rng.normal(0, .008, curl.sum()) + .045 * lock[curl])[:, None]
    N[curl] = unit(N[curl] + rng.normal(0, .18, (curl.sum(), 3)))
    lens = T == "lens"
    u, v = (np.abs(x) - .205) / .19, (yy - .175) / .14
    C[lens & (np.abs(u * np.sign(x) + .55 * v + .30) < .13)] = np.array([1.5, 1.6, 1.9])          # a glint across each glass
    C[lens & (np.abs(u * np.sign(x) + .55 * v + .02) < .05)] = np.array([1.5, 1.6, 1.9])
    mouth = T == "mouth"
    t = (yy + .345) / .11
    C[mouth] = np.where((t < -.10 - .25 * np.abs(x / .17))[:, None], np.array([.95, .26, .26]), np.array([.16, .012, .02]))[mouth]
    N[mouth] = np.array([0, .25, .97])
    D = np.zeros((k, 3))
    low = np.clip((-.20 - yy) / .5, 0, 1)
    D[T == "beard"] = (np.array([0, -.17, .03]) * low[:, None])[T == "beard"]
    D[T == "mouth"] = np.stack([x * .25, (yy + .30) * 1.1 - .05, np.full(k, .05)], 1)[T == "mouth"]
    D[T == "stache"] = np.stack([np.sign(x) * .015, .03 + .10 * np.abs(x), np.full(k, .03)], 1)[T == "stache"]
    D[np.isin(T, ["brow", "lens", "rim"])] = np.array([0, .035, .02])
    q, qn, qc, _ = santa_hat(rng, mh, 0.)
    a = .10
    q = (q + np.array([.14, 0, 0])) * .68
    q = np.stack([np.cos(a) * q[:, 0] + np.sin(a) * q[:, 1], -np.sin(a) * q[:, 0] + np.cos(a) * q[:, 1], q[:, 2]], 1) + np.array([-.02, .25, -.02])
    hd = np.stack([q[:, 0] * .05, .05 + .10 * np.clip(q[:, 1] - .5, 0, 1), np.zeros(mh)], 1)
    P, N, C, D = np.concatenate([P, q]), np.concatenate([N, qn]), np.concatenate([C, qc]), np.concatenate([D, hd])
    return P + np.array([0, y, 0]), N, C, D


def snowman(rng, m, y=1.13, hat=(.085, .085, .13), ribbon=RED):
    """Carrot, coal, scarf, top hat. The pump vector throws his arms up and his hat off."""
    m1, m2, m3 = int(m * .16), int(m * .075), int(m * .10)
    k = m - m1 - m2 - m3
    parts = [((0, -.56, 0), (.62, .57, .60), "snow", 1.), ((0, .16, 0), (.46, .43, .45), "snow", 1.), ((0, .755, 0), (.345, .330, .34), "snow", 1.),
             ((0, .735, .46), (.058, .058, .27), "carrot", 5.), ((.17, .20, .42), (.085, .25, .055), "scarf", 2.5)]
    parts += [((q * .125, .855, .285), (.050, .058, .045), "coal", 6.) for q in (-1, 1)]
    parts += [((np.sin(a) * .21, .755 - .02 - np.cos(a) * .165, .285), (.027, .027, .03), "coal", 8.) for a in (-.95, -.48, 0, .48, .95)]
    parts += [((0, h, z), (.045, .045, .04), "coal", 7.) for h, z in ((.34, .405), (.17, .450), (.0, .425))]
    P, N, T = blobs(rng, k, parts)
    col = dict(snow=(.90, .95, 1.06), carrot=(1., .40, .05), coal=(.02, .02, .03), scarf=RED)
    C = np.array([col[t] for t in T]) * speckle(rng, k, .90, 1.06)
    band = (T == "scarf") & (np.sin(P[:, 1] * 38) > .35)
    C[band] = WHITE
    D = np.zeros((k, 3)); D[P[:, 1] > .45] = np.array([0, .045, 0])
    prof = [(.0, 1.46), (.235, 1.46), (.250, 1.10), (.43, 1.09), (.43, 1.05), (.0, 1.05)]
    h, hn, hc, _, hh = revolve(rng, m1, prof, hat, 0.)
    hc = np.where((np.abs(hh - 1.16) < .045)[:, None], ribbon, hc) * speckle(rng, m1)
    a, b = rng.random(m2) * TAU, rng.random(m2) * TAU                                                   # scarf round the neck
    s = np.stack([np.cos(a) * (.33 + .085 * np.cos(b)), .475 + .075 * np.sin(b), np.sin(a) * (.33 + .085 * np.cos(b))], 1)
    sn = np.stack([np.cos(a) * np.cos(b), np.sin(b), np.sin(a) * np.cos(b)], 1)
    sc = np.where((np.sin(a * 13) > .35)[:, None], WHITE, RED) * speckle(rng, m2)
    arms, an, ad = [], [], []
    sticks = [((.40, .22, 0), (.98, .66, .10), .030), ((.80, .52, .07), (.96, .44, .12), .018), ((.86, .57, .08), (.88, .80, .08), .018)]
    for j in range(6):
        p0, p1, r = sticks[j % 3]
        q = 1 if j < 3 else -1
        w = m3 // 6 if j < 5 else m3 - 5 * (m3 // 6)
        p, n, t, _ = tube(rng, w, [np.array(p0) * (q, 1, 1), np.array(p1) * (q, 1, 1)], r)
        arms.append(p); an.append(n); ad.append(np.stack([-q * .10 * (np.abs(p[:, 0]) - .4), .62 * (np.abs(p[:, 0]) - .38), 0 * t], 1))
    P = np.concatenate([P, h, s, *arms]); N = np.concatenate([N, hn, sn, *an])
    C = np.concatenate([C, hc, sc, np.array([.52, .28, .12]) * speckle(rng, m3)])
    D = np.concatenate([D, np.tile([.04, .30, 0], (m1, 1)), np.tile([0, .03, 0], (m2, 1)), *ad])
    return P + np.array([0, y - .10, 0]), N, C, D


def puddle(rng, m, hat=(.10, .10, .16), ribbon=RED):
    """What is left of a snowman: his hat, a carrot, some coal, two sticks and a scarf."""
    a, b, c, d, e = (int(m * f) for f in (.44, .27, .07, .08, .09))
    r, t = np.sqrt(rng.random(a)), rng.random(a) * TAU
    edge = .92 + .10 * np.sin(t * 3 + 1) + .07 * np.sin(t * 5 + 2) + .04 * np.sin(t * 11)
    h = .085 * np.sqrt(np.clip(1 - r ** 4, 0, 1))
    P = [np.stack([np.cos(t) * r * edge, h + .02 * np.sin(r * 14), np.sin(t) * r * edge], 1)]
    N = [unit(np.stack([np.cos(t) * r ** 3 + .30 * np.cos(r * 14) * np.cos(t), np.ones(a), np.sin(t) * r ** 3 + .30 * np.cos(r * 14) * np.sin(t)], 1))]
    C = [np.array([.62, .84, 1.08]) * (.72 + .45 * np.clip(np.sin(r * 14 + 1), 0, 1))[:, None] * speckle(rng, a)]
    prof = [(.0, .50), (.30, .50), (.32, .06), (.56, .05), (.56, .0), (.0, .0)]
    q, qn, _, _, hh = revolve(rng, b, prof, hat, 0.)
    qc = np.where((np.abs(hh - .13) < .055)[:, None], ribbon, np.array(hat)) * speckle(rng, b)
    w = -.20
    turn = lambda v: np.stack([np.cos(w) * v[:, 0] - np.sin(w) * v[:, 1], np.sin(w) * v[:, 0] + np.cos(w) * v[:, 1], v[:, 2]], 1)
    P.append(turn(q) + np.array([-.05, .12, .05])); N.append(turn(qn)); C.append(qc)
    s, f = rng.random(c), rng.random(c) * TAU                                                              # the carrot, on its side
    ax = np.array([.86, .10, .50]); ax /= np.linalg.norm(ax)
    u = unit(np.cross(ax, [0, 1., 0])[None])[0]; v = np.cross(ax, u)
    n = u * np.cos(f)[:, None] + v * np.sin(f)[:, None]
    P.append(np.array([.30, .13, .62]) + ax * (s * .52)[:, None] + n * (.085 * (1 - s) + .008)[:, None]); N.append(n); C.append(np.array([1., .40, .05]) * speckle(rng, c))
    t = rng.random(d) * TAU                                                                                # the scarf, in a wave round the hat
    s = rng.uniform(-.09, .09, d)
    P.append(np.stack([np.cos(t) * (.70 + s), .115 + .02 * np.sin(t * 9), np.sin(t) * (.62 + s)], 1)); N.append(np.tile([0, 1., .2], (d, 1)))
    C.append(np.where((np.sin(t * 15) > .3)[:, None], WHITE, RED) * speckle(rng, d))
    k = m - a - b - c - d
    st = rng.random(k)
    left = rng.random(k) < .5
    g = rng.random(k) * TAU
    x0, x1 = np.where(left, -.62, .45), np.where(left, -1.02, 1.05)
    P.append(np.stack([lerp_(x0, x1, st) + .022 * np.cos(g), .12 + .30 * st * left + .022 * np.sin(g), np.where(left, .35, -.25) + .15 * st], 1)); N.append(np.stack([.2 * np.cos(g), np.sin(g), np.cos(g)], 1))
    C.append(np.array([.52, .28, .12]) * speckle(rng, k))
    return np.concatenate(P), unit(np.concatenate(N)), np.concatenate(C), np.zeros((m, 3))


def lerp_(a, b, t):
    return a + (b - a) * t


def gingerbread(rng, m, y=1.16):
    """Iced and buttoned. The pump vector dances: one arm up, one down, a kick."""
    caps = [((0, .66), (0, .66), .40), ((0, .18), (0, -.30), .345), ((-.22, .13), (-.80, .22), .175), ((.22, .13), (.80, .22), .175),
            ((-.17, -.45), (-.40, -1.00), .205), ((.17, -.45), (.40, -1.00), .205)]

    def sdf(q):
        out = np.full(len(q), 0.)
        for a, b, r in caps:
            a, b = np.array(a), np.array(b)
            t = np.clip(((q - a) @ (b - a)) / max((b - a) @ (b - a), 1e-9), 0, 1)
            out += np.exp(-26 * (np.linalg.norm(q - a - t[:, None] * (b - a), axis=1) - r))
        return -np.log(out + 1e-30) / 26
    q = rng.uniform((-1.05, -1.28), (1.05, 1.12), (m * 5, 2))
    d = sdf(q)
    q, d = q[d < 0], d[d < 0]
    k = rng.choice(len(q), m, replace=len(q) < m, p=(1 + 3.0 * (d > -.05)) / (1 + 3.0 * (d > -.05)).sum())
    q, d = q[k], d[k]
    e = 1e-3
    g = np.stack([sdf(q + (e, 0)) - d, sdf(q + (0, e)) - d], 1) / e
    h = np.clip(-d / .13, 0, 1)
    side = np.where(rng.random(m) < .62, 1., -1.)
    z = .15 * np.sqrt(np.maximum(1 - (1 - h) ** 2, 0)) * side
    N = unit(np.stack([g[:, 0] * (1 - h), g[:, 1] * (1 - h), side * np.maximum(h, .12)], 1))
    x, yy = q.T
    C = np.array([.74, .34, .10]) * rng.uniform(.80, 1.12, (m, 1)) * (.72 + .28 * h)[:, None]
    ice = np.array([1.05, 1.0, .94])
    wave = .010 * np.sin(np.arctan2(yy, x) * 40)
    C[(np.abs(d + .078 + wave) < .019)] = ice
    front = side > 0
    C[front & (np.hypot(np.abs(x) - .145, yy - .75) < .062)] = np.array([.03, .015, .01])
    C[front & (np.hypot(np.abs(x) - .130, yy - .775) < .020)] = ice * 1.3
    C[front & (np.abs(np.hypot(x, yy - .70) - .215) < .026) & (yy < .60)] = ice
    C[front & (np.hypot(np.abs(x) - .235, yy - .615) < .042)] = np.array([1., .30, .32])
    for b, c in ((.20, RED), (-.02, GREEN * 1.6), (-.24, RED)):
        r = np.hypot(x, yy - b)
        C[front & (r < .070)] = c * 1.15
        C[front & (np.hypot(x + .02, yy - b - .025) < .020)] = ice * 1.4
    C[front & (np.abs(x) > .5) & (np.abs(np.abs(x) - .70 + .032 * np.sin(yy * 46)) < .020)] = ice
    C[front & (yy < -.7) & (np.abs(yy + .93 + .032 * np.sin(x * 46)) < .020)] = ice
    arm = np.clip((np.abs(x) - .28) / .5, 0, 1) * (yy > -.12) * (yy < .5)
    leg = np.clip((-yy - .45) / .5, 0, 1)
    D = np.stack([-.06 * arm * np.sign(x) + .22 * leg * (x > 0), .40 * arm * np.sign(x) + .12 * leg * (x > 0), .05 * arm], 1)
    return np.stack([x, yy + y, z], 1), N, C, D


def candycane(rng, m, y=1.15, c2=RED, c3=GREEN):
    a = np.linspace(0, np.pi, 40)
    path = [(.30, h, 0) for h in np.linspace(-1.12, .50, 40)] + [(.30 - .42 + .42 * np.cos(t), .50 + .42 * np.sin(t), 0) for t in a[1:]] + [(-.54, h, 0) for h in np.linspace(.48, .24, 8)]
    P, N, s, th = tube(rng, m, path, .165)
    f = (s * 2.6 + th / TAU) % 1
    C = np.where((f < .42)[:, None], c2, WHITE)
    C[(f > .62) & (f < .72)] = c3
    return P + np.array([.12, y, 0]), N, C * speckle(rng, m), N * .10


def wreath(rng, m, needle, y=1.15, R=.80, r=.25, balls=(RED, GOLD, WHITE), bow=RED):
    """Pine, baubles and a big red bow."""
    m2, m3 = int(m * .17), int(m * .19)
    m1 = m - m2 - m3
    a, b = rng.random(m1) * TAU, rng.random(m1) * TAU
    ax = np.stack([np.cos(a), np.sin(a), 0 * a], 1)
    n = ax * np.cos(b)[:, None] + np.array([0, 0, 1.]) * np.sin(b)[:, None]
    tuft = .5 + .5 * np.sin(a * 22 + 2 * np.sin(b * 3)) * np.sin(b * 4 + a * 6)
    f = rng.random(m1)
    rr = r * (.62 + .38 * tuft) * (.72 + .42 * f)
    p = ax * R + n * rr[:, None]
    n = unit(n + rng.normal(0, .30, n.shape))
    mix = np.clip(.2 + .5 * f + .4 * tuft, 0, 1)[:, None]
    c = (np.array(needle[0]) * (1 - mix) + np.array(needle[1]) * mix) * (.35 + .75 * tuft)[:, None] * rng.uniform(.7, 1.3, (m1, 1))
    nb = 20
    i = rng.integers(0, nb, m2)
    ba = np.arange(nb) * TAU * .618 + rng.uniform(-.1, .1, nb)
    bb = np.array([.35, 1.1, 1.9, 2.7])[np.arange(nb) % 4]
    br = np.array([.085, .070, .095])[np.arange(nb) % 3]
    bc = np.stack([np.cos(ba) * (R + np.cos(bb) * r * .95), np.sin(ba) * (R + np.cos(bb) * r * .95), np.sin(bb) * r * .95], 1)
    d = unit(rng.normal(0, 1, (m2, 3)))
    p2 = bc[i] + d * br[i, None]
    c2 = np.array(balls)[i % len(balls)] * speckle(rng, m2) + np.clip(d[:, 1] * .5 + d[:, 2] * .6 - d[:, 0] * .4 - .75, 0, 1)[:, None] * 5
    p3, n3, c3 = ribbon(rng, m3, bow)
    P = np.concatenate([p, p2, p3 * 1.05 + np.array([0, -R - .02, r * .9])])
    C = np.concatenate([c, c2, c3])
    return P + np.array([0, y, 0]), np.concatenate([n, d, n3]), C, np.stack([P[:, 0], P[:, 1], 0 * P[:, 0]], 1) * .16


def ribbon(rng, m, col=RED):
    """A tied bow: two loops, two tails, a knot. About one unit wide, centred on the knot."""
    k = rng.random(m)
    t, w = rng.random(m), rng.uniform(-1, 1, m)
    sg = np.where(rng.random(m) < .5, 1., -1.)
    a = t * TAU
    loop = np.stack([sg * (.02 + .44 * np.sin(a / 2) ** 1.4), .17 * np.sin(a) * np.sin(a / 2) + .07 + w * .105 * (.35 + np.sin(a / 2)), .11 * np.sin(a / 2) + .05 * np.cos(a)], 1)
    ln = np.stack([sg * .35 * np.cos(a), w * .35 + .1, .75 + 0 * a], 1)
    tail = np.stack([sg * (.05 + .30 * t + .05 * np.sin(t * 5)) + w * .085 * (.6 + .5 * t), -.06 - .58 * t + .05 * np.abs(w) * (t > .9), .09 + .04 * np.sin(t * 6)], 1)
    tn = np.stack([sg * .3 + w * .2, .15 + 0 * t, .9 + 0 * t], 1)
    d = unit(rng.normal(0, 1, (m, 3)))
    knot = d * np.array([.085, .095, .08]) + np.array([0, .05, .12])
    pick = np.digitize(k, [.50, .86])[:, None]
    P = np.where(pick == 0, loop, np.where(pick == 1, tail, knot))
    N = unit(np.where(pick == 0, ln, np.where(pick == 1, tn, d)))
    fold = np.where(pick[:, 0] == 0, .70 + .35 * np.sin(a / 2) + .12 * np.sin(w * 7), .80 + .25 * np.sin(w * 5 + 1))
    C = np.array(col) * (fold * rng.uniform(.85, 1.1, m))[:, None]
    C[(np.abs(np.abs(w) - .86) < .10) & (pick[:, 0] < 2)] = GOLD
    return P, N, C


def bigstar(rng, m, y=1.15, R=1.18, col=GOLD):
    p, n, c, *_ = star(rng, m, (0, 0, 0), R, col, .30)
    r = np.hypot(p[:, 0], p[:, 1]) / R
    ang = (np.arctan2(p[:, 0], p[:, 1]) / TAU * 10) % 1
    ridge = np.minimum(ang, 1 - ang) < .05
    c = c * (.75 + .35 * r)[:, None] * speckle(rng, m)
    c[ridge] = c[ridge] * .5 + np.array([.7, .65, .5])
    return p + np.array([0, y, 0]), n, c, p * .22


CANDLES = [(-.69, 1.02, .06), (-.235, 1.30, -.08), (.235, 1.58, -.08), (.69, 1.86, .06)]    # x, top, z: the first one lit has burned down the most


def candles(rng, m, needle, wax=RED, y=.30):
    """Four Advent candles in a bed of pine. Flames are drawn on top, so they can be lit one by one."""
    m1, m3 = int(m * .56), int(m * .09)
    m2 = m - m1 - m3
    k = rng.choice(4, m1, p=np.array([c[1] - y for c in CANDLES]) / sum(c[1] - y for c in CANDLES))
    x0, top, z0 = np.array(CANDLES)[k].T
    a, t = rng.random(m1) * TAU, rng.random(m1)
    cap = rng.random(m1) < .07
    r = np.where(cap, .15 * np.sqrt(rng.random(m1)), .15)
    drip = .05 * np.sin(a * 3 + k) + .03 * np.sin(a * 7 + 2 * k)
    h = np.where(cap, top - y + .0, (top - y) * t)
    p = np.stack([x0 + np.cos(a) * r, h, z0 + np.sin(a) * r], 1)
    n = np.where(cap[:, None], np.array([0, 1., 0]), np.stack([np.cos(a), 0 * a, np.sin(a)], 1))
    c = np.array(wax) * speckle(rng, m1)
    melt = (h > top - y - .16 + drip) | cap
    c[melt] = c[melt] * .55 + np.array([.50, .30, .20])
    band = np.abs(h - .20) < .035
    c[band] = GOLD
    # Pine underneath
    b, u = rng.random(m2) * TAU, rng.uniform(-1, 1, m2)
    tuft = .5 + .5 * np.sin(u * 40) * np.sin(b * 5 + u * 9)
    rr = (.20 + .10 * tuft) * np.sqrt(np.maximum(1 - np.abs(u) ** 6, .05)) * rng.uniform(.75, 1.12, m2)
    q = np.stack([u * 1.02, np.cos(b) * rr * .85 - .02, np.sin(b) * rr * 1.25], 1)
    qn = unit(np.stack([u * .2, np.cos(b), np.sin(b)], 1) + rng.normal(0, .3, (m2, 3)))
    mix = np.clip(.3 + .7 * tuft, 0, 1)[:, None]
    qc = (np.array(needle[0]) * (1 - mix) + np.array(needle[1]) * mix) * (.4 + .8 * tuft)[:, None] * rng.uniform(.7, 1.3, (m2, 1))
    i = rng.integers(0, 9, m3)
    d = unit(rng.normal(0, 1, (m3, 3)))
    bx = np.linspace(-.9, .9, 9)
    s = np.stack([bx[i], .07 + .05 * (i % 2), .27 - .02 * (i % 3)], 1) + d * (.075 + .012 * (i % 3))[:, None]
    sc = np.array([GOLD, WHITE, RED])[i % 3] * speckle(rng, m3) + np.clip(d[:, 1] * .5 + d[:, 2] * .6 - d[:, 0] * .4 - .75, 0, 1)[:, None] * 5
    P = np.concatenate([p, q, s])
    return P + np.array([0, y, 0]), np.concatenate([n, qn, d]), np.concatenate([c, qc, sc]), np.concatenate([n * .05, qn * .08, d * .10])


def sleigh(rng, m, y=.95, red=(.92, .06, .08)):
    """Father Christmas's sleigh, side on, loaded. It moves like something being pulled."""
    t = np.linspace(0, 1, 60)

    def bez(*pts):
        a, b, c, d = (np.array(q, float) for q in pts)
        u = t[:, None]
        return a * (1 - u) ** 3 + 3 * b * u * (1 - u) ** 2 + 3 * c * u * u * (1 - u) + d * u ** 3
    rail = np.concatenate([bez((-1.02, .74), (-1.10, .18), (-.52, .30), (-.20, .16)), bez((-.20, .16), (.18, .02), (.42, .22), (.62, .50))[1:],
                           bez((.62, .50), (.74, .70), (1.04, .72), (.98, .44))[1:]])                        # high back, dip, curled front
    floor = np.concatenate([bez((-1.02, .74), (-1.06, -.30), (-.78, -.34), (-.52, -.34)), bez((-.52, -.34), (-.1, -.34), (.2, -.34), (.42, -.30))[1:],
                            bez((.42, -.30), (.86, -.22), (1.10, .10), (.98, .44))[1:]])
    m1, m2, m3, m4 = int(m * .40), int(m * .16), int(m * .12), int(m * .20)
    m5 = m - m1 - m2 - m3 - m4
    i, f, v = rng.integers(0, len(rail) - 1, m1), rng.random(m1), rng.random(m1)                               # painted sides
    a = rail[i] + (rail[i + 1] - rail[i]) * f[:, None]
    b = floor[i] + (floor[i + 1] - floor[i]) * f[:, None]
    q = b + (a - b) * v[:, None]
    sd = np.where(rng.random(m1) < .5, 1., -1.)
    p1 = np.stack([q[:, 0], q[:, 1], sd * (.36 + .06 * np.sin(v * np.pi))], 1)
    n1 = unit(np.stack([0 * v, .35 * (v - .4), sd], 1))
    c1 = np.array(red) * speckle(rng, m1)
    w = np.abs(a[:, 1] - b[:, 1])
    trim = (np.minimum(v, 1 - v) * w < .045) & (w > .12)
    scroll = np.abs((v - .52) * w - .055 * np.sin(q[:, 0] * 14)) < .020
    stud = np.hypot((q[:, 0] * 14 / np.pi - .5) % 1 - .5, ((v - .52) * w + .075 * np.sign(np.sin(q[:, 0] * 14))) * 14 / np.pi) < .17
    c1[trim | ((scroll | stud) & (w > .24))] = GOLD
    i, f, z = rng.integers(0, len(rail) - 1, m2), rng.random(m2), rng.uniform(-.38, .38, m2)                    # the shell between them
    under = rng.random(m2) < .6
    src = np.where(under[:, None], floor[i] + (floor[i + 1] - floor[i]) * f[:, None], (rail * .82 + floor * .18)[i])
    p2 = np.stack([src[:, 0], src[:, 1], z], 1)
    c2 = np.array(red) * .55 * speckle(rng, m2)
    runs, rn, rc = [], [], []                                                                                 # gold runners and struts
    curl = [(-1.10, -.72, 0)] + [(h, -.72, 0) for h in np.linspace(-1., .80, 30)] + [(.80 + .30 * np.sin(u), -.42 - .30 * np.cos(u), 0) for u in np.linspace(.1, 3.9, 26)]
    each = m3 // 8
    for k in range(8):
        sg = 1 if k % 2 else -1
        path = np.array(curl if k < 2 else [((-.62, -.05, .55)[k // 2 - 1], -.72, 0), ((-.62, -.05, .50)[k // 2 - 1], -.30, 0)], float) + np.array([0, 0, sg * .40])
        cnt = each * 2 if k < 2 else (m3 - each * 4) // 6 if k < 7 else m3 - each * 4 - 5 * ((m3 - each * 4) // 6)
        pp, nn, _, _ = tube(rng, cnt, path, .034 if k < 2 else .028)
        runs.append(pp); rn.append(nn); rc.append(GOLD * speckle(rng, cnt))
    sack = blobs(rng, m4, [((-.42, .52, 0), (.50, .46, .36), "sack", 1.), ((-.30, .95, .02), (.16, .14, .14), "sack", 1.2), ((-.36, .84, .0), (.20, .05, .18), "tie", 3.)])
    sc = np.where((sack[2] == "tie")[:, None], GOLD, np.array([.20, .50, .22])) * speckle(rng, m4, .8, 1.1) * (.85 + .2 * np.sin(sack[0][:, :1] * 18 + sack[0][:, 1:2] * 6))
    boxes, bn, bc = [], [], []
    for k, (cx, cy, s, c, d) in enumerate(((.24, .28, .17, WHITE, RED), (.02, .46, .15, GOLD, RED), (.44, .52, .12, np.array([.15, .55, .95]), WHITE))):
        cnt = m5 // 3 if k < 2 else m5 - 2 * (m5 // 3)
        bp, nn, cc = box(rng, cnt, (s, s, s), c, d, .16)
        r = (.3, -.25, .5)[k]
        R = np.array([[np.cos(r), -np.sin(r), 0], [np.sin(r), np.cos(r), 0], [0, 0, 1]])
        boxes.append(bp @ R.T + np.array([cx, cy, (.06, -.08, .02)[k]])); bn.append(nn @ R.T); bc.append(cc)
    P = np.concatenate([p1, p2, *runs, sack[0], *boxes])
    N = np.concatenate([n1, np.tile([0, 1., 0], (m2, 1)), *rn, sack[1], *bn])
    C = np.concatenate([c1, c2, *rc, sc, *bc])
    D = np.zeros((m, 3)); D[m1 + m2 + m3:] = np.array([0, .16, 0])
    return P + np.array([0, y, 0]), N, C, D


def bauble(rng, m, c1, c2, y=1.12, R=.98):
    m1 = int(m * .95)
    k = (np.arange(m1) + .5) / m1
    phi = np.arccos(1 - 2 * k)
    th = np.pi * (1 + 5 ** .5) * np.arange(m1) + rng.normal(0, .02, m1)
    d = np.stack([np.cos(th) * np.sin(phi), np.cos(phi), np.sin(th) * np.sin(phi)], 1)
    ang = np.arctan2(d[:, 2], d[:, 0])
    zig = np.abs(((ang * 12 / TAU) % 1) - .5) * .28
    band = (np.abs(d[:, 1] - .02 - zig + .07) < .055) | (np.abs(np.abs(d[:, 1]) - .42) < .03)
    c = np.where(band[:, None], np.array(c2), np.array(c1)) * rng.uniform(.88, 1.1, (m1, 1))
    # Glass: dark towards the rim, a window's worth of light up on the left, a glow low on the right.
    c *= (.42 + .70 * np.clip(d[:, 2], 0, 1) ** .7)[:, None]
    w = d @ unit(np.array([-.46, .52, .72]))
    c[(w > .972) & (np.abs(d[:, 1] - .50) > .020) & (np.abs(d[:, 0] + .44 - .05 * d[:, 1]) > .018)] = np.array([1.25, 1.2, 1.12])
    c += (np.clip((w - .84) / .16, 0, 1) ** 2 * .22)[:, None] + np.array(c1) * (np.clip((d @ unit(np.array([.62, -.55, .56])) - .82) / .18, 0, 1) ** 2 * .8)[:, None]
    m2 = m - m1
    cap, n2, c3, _, _ = revolve(rng, m2, [(.15, R * .96), (.15, R * 1.13), (.02, R * 1.15)], (1., .8, .35), y)
    return (np.concatenate([d * R + np.array([0, y, 0]), cap]), np.concatenate([d, n2]), np.concatenate([c, c3]),
            np.concatenate([d * .18, np.zeros((m2, 3))]))


def bare(rng, m, star_col=(1., .9, .3)):
    """The tree caught without its needles: sorry branches, knobbly knees, polka-dot shorts, and two arms trying to cover them."""
    P, N, C = [], [], []

    def add(p, n, c):
        P.append(p); N.append(unit(n)); C.append(c)

    def bark(k, p, a):
        return np.array([.62, .34, .15]) * rng.uniform(.75, 1.25, (k, 1)) * np.where(np.sin(a * 6 + p[:, 1] * 24) > -.2, 1., .55)[:, None]

    def limb(k, path, r0, r1):
        p, n, s, a = tube(rng, k, path, 1.)
        r = (r0 + (r1 - r0) * s / s.max())[:, None]
        p = p - n + n * r
        add(p, n, bark(k, p, a))
    k = int(m * .13)                                                   # trunk, from the waist up
    h = rng.random(k) ** .9 * 1.75 + .48
    a = rng.random(k) * TAU
    r = .105 * (1 - (h - .48) / 2.0) + .012
    n = np.stack([np.cos(a), np.zeros(k), np.sin(a)], 1)
    p = n * r[:, None] + np.stack([.02 * np.sin(h * 5), h, np.zeros(k)], 1)
    add(p, n, bark(k, p, a))
    y0, hh, r1, _ = tier_table()
    for t, cnt in zip(range(2, TIERS), (6, 6, 6, 5, 4)):               # what is left of the boughs
        for j in range(cnt):
            th = TAU * (j + .5 * (t % 2)) / cnt + .3 * rng.normal()
            u = np.linspace(0, 1, 12)
            L = r1[t] * rng.uniform(.75, 1.05)
            rad = np.array([np.cos(th), 0, np.sin(th)])
            path = rad * (L * u)[:, None] + np.array([0, 1., 0]) * (y0[t] + hh[t] * .60 + .10 * u - .26 * u ** 2)[:, None]
            limb(int(m * .0065), path, .021, .008)
            for q in (.45, .68, .88):
                w = path[int(q * 11)]
                for sd in (-1, 1):
                    e = th + sd * .9
                    limb(int(m * .0011), np.stack([w, w + np.array([np.cos(e), .35, np.sin(e)]) * L * .11, w + np.array([np.cos(e), .25, np.sin(e)]) * L * .22]), .009, .005)
    for sd in (-1, 1):                                                 # arms: hands where they matter
        limb(int(m * .030), np.array([(sd * .05, 1.10, .04), (sd * .24, 1.05, .16), (sd * .43, .88, .26), (sd * .36, .70, .36), (sd * .15, .55, .43)]), .034, .024)
        for q in (-.5, .1, .7):
            w = np.array([sd * .15, .55, .43])
            limb(int(m * .004), np.stack([w, w + np.array([-sd * .07 + .02 * q, -.05 - .05 * q, .015]), w + np.array([-sd * .13 + .03 * q, -.10 * q - .04, .01])]), .015, .010)
        limb(int(m * .026), np.array([(sd * .20, .34, 0), (sd * .235, .20, .035), (sd * .19, .05, 0)]), .058, .050)      # legs, knees together, toes in
        k = int(m * .014)
        q = unit(rng.normal(0, 1, (k, 3)))
        c, w = np.cos(sd * .5), np.sin(sd * .5)
        f = q * np.array([.075, .045, .14])
        add(np.stack([c * f[:, 0] - w * f[:, 2] + sd * .17, f[:, 1] + .045, w * f[:, 0] + c * f[:, 2] + .06], 1), q, bark(k, f, q[:, 0] * 3))
    s = star(rng, int(m * .05), (0, 2.36, 0), .185, star_col)
    add(s[0], s[1], s[2])
    k = m - sum(len(p) for p in P)                                     # the shorts get everything that is left
    leg = rng.random(k) < .50
    a = rng.random(k) * TAU
    sd = np.where(rng.random(k) < .5, -1., 1.)
    y = np.where(leg, rng.uniform(.21, .47, k), rng.uniform(.43, .76, k))
    fold = 1 + .025 * np.sin(a * 13)
    wide = np.interp(y, [.21, .47], [1.10, .98])
    top = np.interp(y, [.43, .62, .70, .76], [1.03, 1.0, .88, .84])
    rx, rz = np.where(leg, .205 * wide, .40 * top) * fold, np.where(leg, .245 * wide, .285 * top) * fold
    p = np.stack([np.cos(a) * rx + np.where(leg, sd * .205, 0), y, np.sin(a) * rz], 1)
    n = np.stack([np.cos(a) / rx, np.full(k, .5), np.sin(a) / rz], 1)
    c = np.array([1.0, .99, 1.04]) * rng.uniform(.92, 1.05, (k, 1))
    row = np.floor((y - .02) / .150)
    u = (p[:, 0] / .20 + .5 * (row % 2)) % 1 - .5
    c[np.hypot(u * .20, ((y - .02) / .150 - row - .5) * .150) < .056] = np.array([1.25, .02, .08])
    c[(y > .705) | (leg & (y < .235))] = np.array([1.20, .05, .13])
    add(p, n, c)
    P, N, C = np.concatenate(P), np.concatenate(N), np.concatenate(C)
    return P, N, C, np.zeros_like(P)


def soften(z, times=2):
    """A small blur."""
    for _ in range(times):
        for ax in (0, 1):
            q = np.pad(z, [(2, 2) if a == ax else (0, 0) for a in (0, 1)])
            t = [np.take(q, np.arange(k, k + z.shape[ax]), ax) for k in range(5)]
            z = (t[0] + 4 * t[1] + 6 * t[2] + 4 * t[3] + t[4]) / 16
    return z


def dotted(text):
    """Which letter of a word has a dot that can be taken off: the first j, or the first i. -1: none."""
    return text.find("j") if "j" in text else text.find("i")


def lettering(rng, m, lines, font, deep=.075, track=0., dots=False):
    """Words as round, solid letters, one line under another.

    lines: (text, width, height of its middle, colour at the foot, colour at the head).
    The fifth array says when each point is written (line number + how far along the line) and which letter it is in.
    dots: sort the points by the letter's own shape, and count the dot of a j (or i) in the last line as one letter more."""
    PX = 420.
    pix, first = [], 0
    house = font, track
    for row, (text, width, cy, c1, c2, *own) in enumerate(lines):
        own = own[0] if own else {}                                      # a line may bring its own font, spacing and height
        font, track = own.get("font", house[0]), own.get("track", house[1])
        path = str(FONTS / font)
        b = ImageFont.truetype(path, 200).getbbox(text)
        size = 200 * width * PX / (b[2] - b[0] + track * 200 * (len(text) - 1))
        f = ImageFont.truetype(path, int(size))
        b = f.getbbox(text)
        gap = track * size                                               # extra room between the letters
        left = [f.getlength(text[:k]) + k * gap for k in range(len(text))]
        im = Image.new("L", (int(b[2] - b[0] + gap * (len(text) - 1)) + 24, b[3] - b[1] + 24))
        for ch, x in zip(text, left):
            ImageDraw.Draw(im).text((12 - b[0] + x, 12 - b[1]), ch, font=f, fill=255)
        if "tall" in own:
            im = im.resize((im.width, int(im.height * own["tall"])), Image.BICUBIC)
        mask = np.asarray(im, np.float32) / 255
        d, q = mask.copy(), im
        while q.getextrema()[1] > 40:                                    # how far inside the stroke each pixel lies
            q = q.filter(ImageFilter.MinFilter(3))
            d += np.asarray(q, np.float32) / 255
        r = np.percentile(d[mask > .5], 97)
        z = deep * np.sqrt(np.clip(1 - (1 - np.clip(d / r, 0, 1)) ** 2, 0, 1))
        gy, gx = np.gradient(soften(z) * PX)
        yy, xx = np.nonzero(mask > .5)
        h = np.clip(1 - (yy - yy.min()) / max(np.ptp(yy), 1), 0, 1)[:, None]
        col = np.array(c1) * (1 - h) + np.array(c2) * h
        col[d[yy, xx] < 2.6] *= 1.35
        seat = np.maximum(np.cumsum([c != " " for c in text]) - 1, 0)     # a space is no letter
        ends = np.array([12 - b[0] + f.getlength(text[:k + 1]) + (k + .5) * gap for k in range(len(text))])
        when = np.stack([row + (xx - xx.min()) / np.ptp(xx), first + seat[np.minimum(np.searchsorted(ends, xx), len(text) - 1)]], 1)
        if dots:
            who, best = np.zeros(len(yy), int), np.zeros(len(yy))
            for k, (ch, x) in enumerate(zip(text, left)):
                one = Image.new("L", im.size)
                ImageDraw.Draw(one).text((12 - b[0] + x, 12 - b[1]), ch, font=f, fill=255)
                v = np.asarray(one, np.float32)
                w = v[yy, xx]
                who = np.where(w > best, first + seat[k], who)
                best = np.maximum(w, best)
                if k == dotted(text) and row == len(lines) - 1:
                    ink = np.flatnonzero(v.max(1) > 128)
                    gap_ = ink[np.flatnonzero(np.diff(ink) > 1)[0]]           # the last row of the dot
                    who = np.where((w > 60) & (yy <= gap_ + 1), first + seat[-1] + 1, who)
            when[:, 1] = who
        first += seat[-1] + 1
        pix.append((np.stack([(xx - mask.shape[1] / 2) / PX, cy - (yy - mask.shape[0] / 2) / PX, z[yy, xx]], 1), np.stack([-gx[yy, xx], gy[yy, xx], np.ones(len(yy))], 1), col, when))
    area = np.array([len(p[0]) for p in pix], float)
    cnt = np.floor(area / area.sum() * m).astype(int)
    cnt[0] += m - cnt.sum()
    out = []
    for (p, n, c, when), k in zip(pix, cnt):
        w = np.linalg.norm(n, axis=1)                                    # steep sides get their share
        i = rng.choice(len(p), k, p=w / w.sum())
        side = np.concatenate([np.ones((k, 2)), np.where(rng.random(k) < .68, 1., -1.)[:, None]], 1)
        q = p[i] + np.concatenate([rng.uniform(-.5, .5, (k, 2)) / PX, np.zeros((k, 1))], 1)
        out.append((q * side, unit(n[i] * side), c[i] * rng.uniform(.85, 1.2, (k, 1)), np.zeros((k, 3)), when[i]))
    return tuple(np.concatenate(v) for v in zip(*out))


def pen_path(words, step=.01):
    """Where the tip of the pen is while it writes: rows of (when, x, y), read off the letters themselves."""
    P, when = words[0], words[4][:, 0]
    t = np.arange(0, np.ceil(when.max()), step)
    k = np.clip((when / step).astype(int), 0, len(t) - 1)
    n = np.maximum(np.bincount(k, minlength=len(t)), 1)
    x, y = (np.bincount(k, P[:, a], len(t)) / n for a in (0, 1))
    y2 = np.sqrt(np.maximum(np.bincount(k, P[:, 1] ** 2, len(t)) / n - y * y, 0))
    wob = y + y2 * 1.1 * np.sin(t * 44)                                  # up and down through the letters, as a hand would
    seen = np.bincount(k, minlength=len(t)) > 0
    return np.stack([t, np.interp(t, t[seen], x[seen]), np.interp(t, t[seen], wob[seen])], 1).astype(np.float32)


def arrange(P, flat=False):
    """Order points by height slice, then around the axis."""
    n = len(P)
    rank = np.empty(n, int)
    rank[np.argsort(P[:, 1], kind="stable")] = np.arange(n)
    sl = rank * SLICES // n
    key = P[:, 0] if flat else np.arctan2(P[:, 2], P[:, 0])
    return np.lexsort((key, sl))


def chunk_ids(n):
    i = np.arange(n)
    sl = i * SLICES // n
    start = (sl * n + SLICES - 1) // SLICES
    size = np.maximum(1, ((sl + 1) * n + SLICES - 1) // SLICES - start)
    return sl * SECTORS + np.minimum(SECTORS - 1, (i - start) * SECTORS // size)


def taller(p, kind=None):
    """Stretch the tree upwards; the star and the presents keep their shape."""
    p = p.copy()
    y = p[:, 1] * TALL
    if kind is not None:
        y = np.where(kind == STAR, p[:, 1] + 2.36 * (TALL - 1), np.where(kind == GIFT, p[:, 1], y))
    p[:, 1] = y
    return p


class Bank:
    """All shapes of one show, in matching order, as float32 arrays."""

    def __init__(self, pal, extra, seed=7, n_bulbs=360, n_balls=60):
        rng = np.random.default_rng(seed)
        hero = pal.get("hero")                                       # something else than a tree
        P, N, C, K, T, S, piece = hero.body(rng, pal) if hero else tree(rng, pal)
        o = arrange(P)
        P, N, C, self.kind, self.tier, self.size, piece = (v[o] for v in (P, N, C, K, T, S, piece))
        if not hero:
            P = taller(P, self.kind)
        n = self.n = len(P)
        self.names = ["tree"] + list(extra)
        self.pen, self.ends, self.when = None, None, np.zeros((n, 2))                     # only words are written
        shapes = [(P, N, C, np.stack([P[:, 0], np.zeros(n), P[:, 2]], 1) * .3)]
        for name, make in extra.items():
            q = make(rng, n)
            order = arrange(q[0], flat=np.ptp(q[0][:, 2]) < .5)
            shapes.append(tuple(v[order] for v in q[:4]))
            if len(q) > 4:
                self.pen, self.when = pen_path(q), q[4][order]
                self.ends = np.array([self.when[self.when[:, 1] == a, 0].max() for a in range(int(self.when[:, 1].max()) + 1)])

        half = n_bulbs // 2
        b = hero.lamps(rng, n_bulbs) if hero else np.concatenate([bulbs(rng, half, 8.5, 0, 1), bulbs(rng, n_bulbs - half, 7.5, 1.1, -1)])
        g, rad = hero.moons(rng, n_balls) if hero else balls(rng, n_balls)
        self.nb, self.ng = len(b), len(g)
        sp = np.concatenate([b, g])
        so = np.concatenate([np.argsort(-b[:, 1], kind="stable"), self.nb + np.arange(self.ng)])
        sp = sp[so]
        self.ball_r = rad.astype(np.float32)
        m = len(sp)
        mid = tier_table()[0] + tier_table()[1] * .35
        stier = hero.level(sp) if hero else np.abs(sp[:, 1:2] - mid).argmin(1)
        sp = sp if hero else taller(sp)
        full = []
        for k, (p, nn, c, d) in enumerate(shapes):
            if k == 0:
                q, qn = sp, unit(sp - np.array([0, hero.MID, 0])) if hero else unit(sp * np.array([1, 0, 1]) + np.array([0, .3, 0]))
                qd = np.stack([sp[:, 0], np.zeros(m), sp[:, 2]], 1) * .3
            else:
                # Hang the lights and baubles over the new surface.
                pick = np.concatenate([np.linspace(n - 1, 0, self.nb), rng.permutation(np.linspace(0, n - 1, self.ng))]).astype(int)
                q, qn, qd = p[pick] + nn[pick] * .02, nn[pick], d[pick]
                if self.names[k] == "words":
                    self.when = np.concatenate([self.when, self.when[pick]])
            full.append([np.concatenate([a, b]).astype(np.float32) for a, b in ((p, q), (nn, qn), (c, np.ones((m, 3))), (d, qd))])
        self.P, self.N, self.C, self.D = (np.stack([f[j] for f in full]) for j in range(4))
        self.total = n + m
        self.when = np.resize(self.when, (self.total, 2)).astype(np.float32) if self.pen is None else self.when.astype(np.float32)
        self.kind = np.concatenate([self.kind, np.full(self.nb, BULB), np.full(self.ng, BALL)]).astype(np.int32)
        self.tier = np.concatenate([self.tier, stier]).astype(np.int32)
        self.size = np.concatenate([self.size, np.full(m, .02)]).astype(np.float32)
        near_chunk = np.array([np.linalg.norm(P[::7] - q, axis=1).argmin() * 7 for q in sp])
        # Two ways to come apart: the tree along its boughs (baubles on their own), any other shape in blocks.
        blocks = chunk_ids(n)
        own = piece.max() + 1 + np.arange(self.ng)
        self.chunk = np.stack([np.concatenate([piece, piece[near_chunk[:self.nb]], own]),
                               np.concatenate([blocks, blocks[near_chunk]])]).astype(np.int32)
        self.rnd = rng.random((self.total, 4)).astype(np.float32)
        self.hgt = np.clip(self.P[0][:, 1] / 2.5 / TALL, 0, 1).astype(np.float32)
        # Centre of every chunk in every shape.
        cc = np.zeros((2, len(shapes), CHUNKS, 3))
        for w in range(2):
            cnt = np.maximum(np.bincount(self.chunk[w], minlength=CHUNKS), 1)
            for k in range(len(shapes)):
                for a in range(3):
                    cc[w, k, :, a] = np.bincount(self.chunk[w], self.P[k][:, a], CHUNKS) / cnt
        self.centre = cc.astype(np.float32)
        d = rng.normal(0, 1, (4, CHUNKS, 3))
        self.chrand = np.concatenate([unit(d), rng.random((4, CHUNKS, 1))], 2).astype(np.float32)
        # The bulb that lights each needle.
        bp = self.P[0][n:n + self.nb]
        near = np.empty(self.total, np.int32); dist = np.empty(self.total, np.float32)
        for a in range(0, self.total, 8192):
            q = self.P[0][a:a + 8192]
            dd = ((q[:, None] - bp[None]) ** 2).sum(-1)
            near[a:a + 8192] = dd.argmin(1); dist[a:a + 8192] = np.sqrt(dd.min(1))
        self.near = near
        self.nearw = (np.exp(-(dist / .062) ** 2) * 1.0 + .22 * np.exp(-(dist / .16) ** 2)).astype(np.float32)
        self.wreath = (pal.get("needle", ((0, 0, 0), (0, 0, 0))), pal["tinsel"])
        self.gloss = np.array([pal.get("gloss", {}).get(k, 1. if not j else .3) for j, k in enumerate(self.names)], np.float32)
        self.is_tree = np.array([1.] + [0.] * len(extra), np.float32)
