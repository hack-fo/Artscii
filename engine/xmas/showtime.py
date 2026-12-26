"""Set pieces for New Year's Eve: a fuse on the highest roof in town, a rocket that does not go off (and then does), pillars of champagne,
a swarm of drones that draws in the sky, a ball that is charged with light until it cannot hold any more."""
import functools
import math

import numpy as np

from . import midnight as M
from .ctl import TALL
from .kernels import OY, _h
from .midnight import BLOCK, around
from .score import *          # noqa: F401,F403
from .score import PI, TAU, Span, _r


class _Demo:
    """demo.py, fetched when a scene asks for it: it needs the compiled flight engine, and most films with fireworks do not."""

    def __getattr__(self, name):
        from . import demo
        return getattr(demo, name)


E = _Demo()

LIMP = (.10, .15)
ROOF = -.44                                                  # where the stick of the rocket ends
TAIL = OY - .62                                              # where its fire comes out


# ==================================================================== on the big chords

def battery(s, bar, n=9, wide=2.1, power=12.5, last=.20, z=-1.3, low=-.40, lean=.30, drops=1500, spread=.0, seed=0, thick=.16, until=None):
    """Mortars in a row: pillars of champagne, all at once (or running out from the middle over `spread` bars), leaning out like a fan."""
    f = min(max(s.frame(bar), 0), s.n - 1)
    dye = getattr(s.look, "rainbow", None)                       # every pillar its own colour

    def fn(i, C):
        yaw = s.C[f, IDX["YAW"]]
        rows = []
        for j in range(n):
            v = j / max(n - 1, 1) * 2 - 1
            x, zz = around(yaw, v * wide, z)
            dx, dz = around(yaw, v * lean, 0.)
            rows.append((x, low, zz, dx, 1., dz, s.t[i] - (bar + spread * abs(v)) * 4 * s.spb, power * (1.08 - .26 * v * v), seed * 13 + j + 1, drops, last, (10 if dye is None else 20 + 10 * dye[(j + seed) % len(dye)]) + thick))
        return dict(foam=np.array(rows, np.float32))
    s.extras.append((f, min(s.n, f + int((last + spread * 4 * s.spb + 1.35) * s.fps), s.n if until is None else s.frame(until)), fn))
    return s


def chord(s, bar, length=.25, power=1., seed=0, fan=True, side=1):
    """A wall of sound on the last beat of the bar: the camera is knocked back, every house jumps, pillars go up."""
    q = Span(s, bar, bar + length)
    e = np.exp(-q.sec / .13)
    q.mul(FOV=1 + .22 * power * e)
    q.add(ROLL=side * .07 * power * e, BREATH=.14 * power * e)
    q.top(CHROMA=5 * e, HEAT=.16 * power * e, STARF=1.2 * e)
    if fan:
        battery(s, bar, seed=seed, until=bar + length)
    s.ring(bar, .9 * power, 3., .13); s.ripple(bar, .5)
    return shock(s, bar, .55 * power, 16., 2.5, .9)


# ==================================================================== a fuse

@functools.lru_cache(maxsize=None)
def _tower(tall):
    """A high house among lower ones, with a line of light round its roof."""
    best = None
    for ix in range(-14, 15):
        for iz in range(-14, 15):
            high = lambda a, b: (lambda v: .35 + v + 3.4 * v ** 7)(_h(a, b, 1.))
            h = high(ix, iz)
            around_ = max(high(ix + a, iz + b) for a in range(-2, 3) for b in range(-2, 3) if a or b)
            if _h(ix, iz, 2.) > .55 and h > around_ + .5:
                far = max(high(ix + a, iz + b) for a in range(-7, 8) for b in range(-7, 8) if max(abs(a), abs(b)) > 2)
                score = min(h - around_, 1.6) + .5 * min(far - h, .8)
                if best is None or score > best[0]:
                    best = score, ix, iz, h * tall
    return best[1:]


def rooftop(q, tall=1.4, size=5., roof=ROOF):
    """We are on the roof of it, and the streets are a long way down."""
    ix, iz, h = _tower(tall)
    q.set(TOWNS=size, TOWNR=-1, TOWNH=tall, TOWNX=(ix + .5) * BLOCK, TOWNZ=(iz + .5) * BLOCK, TOWNY=roof - h * size, TOWNW=.50, TOWNV=.7, TOWND=0, TOWN=1.15, WATER=0, SNOW=0, SPOTS=0)
    q.s.home[q.sl] = True
    return q


@functools.lru_cache(maxsize=None)
def _coil(turns, r0, r1=.30, n=1600):
    """The fuse: round and round on the roof, up the stick, and into the tail. Points evenly spaced along it."""
    p = np.linspace(0, 1, n)
    r = lerp(r0, r1, p)
    a = PI / 2 + TAU * turns * (p - 1)                           # it arrives where the stick stands
    wob = .05 * np.sin(p * 61) * (1 - p)
    A = np.stack([(r + wob) * np.sin(a), np.full(n, ROOF + .05) + .03 * np.sin(p * 90), (r + wob) * np.cos(a)], 1)
    c = np.linspace(0, 1, 160)[1:, None]
    B = np.concatenate([[.30, ROOF + .05, 0]] * 1).reshape(1, 3) * (1 - c) + np.array([[.30, TAIL - .10, 0]]) * c
    B[:, 0] += .03 * np.sin(c[:, 0] * 30); B[:, 2] += .05 * np.cos(c[:, 0] * 30)
    d = np.linspace(0, 1, 30)[1:, None]
    D = np.array([[.30, TAIL - .10, 0]]) * (1 - d) + np.array([[0, TAIL + .02, 0]]) * d
    P = np.concatenate([A, B, D])
    way = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    u = np.linspace(0, way[-1], 2400)
    P = np.stack([np.interp(u, way, P[:, j]) for j in range(3)], 1)
    ang = np.interp(u, way, np.concatenate([a, np.full(len(B) + len(D), a[-1])]))
    return P, ang, u


def _burning(s, run, turns, r0, power=1.3):
    """How far the spark has got at every frame of the clip: it hurries on with every eighth, and faster all the time."""
    b = s.beat * 2
    k = np.floor(b)
    x = (k + .45 * (b - k) + .55 * ease_out(b - k, 2.6)) / 8
    g = clip((x - run[0]) / (run[1] - run[0])) ** power
    P, ang, u = _coil(turns, r0)
    f = g * (len(u) - 1)
    at_ = lambda V: np.interp(f, np.arange(len(u)), V)
    return g, np.stack([at_(P[:, j]) for j in range(3)], 1), at_(ang)


def _embers(X, i, fps, count, speed=2.2, lit=lambda a: 1., seed=0, up=.6, fall=2.6, back=34):
    """What a burning end throws off: little streaks, for frame i, given where the end was at every frame."""
    seg, col, wid = [], [], []
    for a in range(max(0, i - back), i + 1):
        w0 = lit(a)
        if w0 <= .02:
            continue
        t = (i - a) / fps
        for m in range(int(count * w0 + _r(a, 9, seed))):
            r = [_r(a, m + seed, w) for w in range(5)]
            life = .16 + .42 * r[0]
            if t >= life:
                continue
            an, v = TAU * r[1], speed * (.25 + r[2] ** 1.4) * (.7 + .3 * w0)
            vx, vz, vy = math.cos(an) * v * .8, math.sin(an) * v * .8, up * v * (r[3] + .2)
            x, y, z = X[a, 0] + vx * t, X[a, 1] + vy * t - fall * t * t, X[a, 2] + vz * t
            y = max(y, ROOF + .01)
            w = (1 - t / life) * 2.2
            seg.append((x, y, z, x - vx * .028, y - (vy - 2 * fall * t) * .028, z - vz * .028))
            col.append((1.3 * w, (.62 + .5 * r[4]) * w, (.22 + .5 * r[4]) * w))
            wid.append(.010)
    return seg, col, wid


def fuse(s, b0, b1, run, view="chase", turns=4., r0=2.35, side=1, count=7, shape="rocket", power=1.3):
    """A spark runs along a long fuse, round and round and closer and closer, to a rocket on the highest roof in town.
    run: the bars on which it was lit and on which it gets there; several scenes can show the same run."""
    q = pose(s, b0, b1, shape, 0., crowd=False)
    rooftop(q)
    g, X, ang = _burning(s, run, turns, r0, power)
    P, _, u = _coil(turns, r0)
    n = len(u)
    fear = clip((g[q.sl] - .55) / .45) ** 2                       # the rocket has noticed
    q.set(ROCK=0, LIFT=0, STRETCH=0, BREATH=0, PUMP=0, SPIN=0, TREEL=.62 + .18 * q.S + .20 * fear, JIT=.010 * fear, CHROMA=2 * q.S, HEAT=.10 * fear)
    q.vel(SPIN=0)

    def fn(i, C):
        j = int(g[i] * (n - 1))
        seg, col, wid = _embers(X, i, s.fps, count, lit=lambda a: 1. + .8 * s.S[a] if 0 < g[a] < 1 else 0.)
        step_ = 9
        for a in range(j, n - step_, step_):                      # still to burn
            v = .75 + .25 * math.sin(a * .7)
            seg.append((*P[a], *P[a + step_])); col.append((.40 * v, .31 * v, .20 * v)); wid.append(.034)
        for a in range(max(0, j - 420), j, step_):                # glowing, and then ash
            v = math.exp(-(j - a) / 95.) * (.8 + .4 * _r(a, i // 5, 3))
            b = min(a + step_, j)
            if b > a:
                seg.append((*P[a], *P[b])); col.append((.06 + 1.7 * v, .045 + .62 * v * v + .12 * v, .04 + .14 * v ** 3)); wid.append(.030 + .02 * v)
        out = dict(strokes=(np.array(seg), np.array(col), np.array(wid)))
        if 0 < g[i] < 1:
            x, y, z = X[i]
            f = .85 + .25 * math.sin(i * 2.1) + .5 * s.S[i]
            out["lamps"] = np.array([(x, y + .03, z, .085, 1.35 * f, 1.25, .92, .50)], np.float32)
            out["stars"] = np.array([(x, y + .03, z, 34 + 20 * s.S[i], 1.5 * f, 1.25, 1.0, .66)], np.float32)
            c, w = math.cos(C[IDX["YAW"]]), math.sin(C[IDX["YAW"]])
            r = math.hypot(x, z) + .5
            out["bulbs"] = np.array([(c * x + w * z, y - .6, -w * x + c * z + .3, min(.42, .34 * f / r))], np.float32)
        return out
    q.extra(fn)
    r, a = np.hypot(X[q.sl, 0], X[q.sl, 2]), ang[q.sl]
    if view == "chase":                                          # right behind it, the town turning round us
        q.set(YAW=-a + side * (.30 - .10 * q.u), DIST=r + 2.45 - .10 * q.k, PITCH=.17, TY=.42, ROLL=side * .10, CY=-.06, FOV=1.)
    elif view == "ahead":                                        # it runs towards us, along the roof, and past
        q.set(YAW=-a - side * lerp(.72, .10, ease(q.u)), DIST=r + lerp(2.7, 1.5, ease(q.u)) - .10 * q.k, PITCH=lerp(.30, .06, ease(q.u)), TY=lerp(.62, .22, q.u), ROLL=side * lerp(-.14, .12, q.u), CY=-.08, FOV=1.)
    elif view == "rise":                                         # from right behind it, on the ground, up into the air
        e = ease(q.u)
        q.set(YAW=-a + side * lerp(.06, .42, e), DIST=r + lerp(1.15, 3.0, e) - .10 * q.k, PITCH=lerp(.05, .42, e), TY=lerp(.02, .52, e), ROLL=side * lerp(.16, -.05, e), CY=lerp(-.10, -.05, e), FOV=lerp(1.10, 1., e))
    elif view == "top":                                          # from straight above, and the streets are a long way down
        q.set(YAW=side * (.4 + .9 * q.u), DIST=5.3 - 1.1 * ease(q.u), PITCH=1.18 - .10 * q.u, TY=.3, ROLL=side * .25 * q.u, CX=0, CY=0, FOV=1 + .05 * q.S)
    else:                                                        # close: it whirls round the stick and climbs up
        q.set(YAW=side * (-.5 + .7 * q.u), DIST=lerp(3.3, 2.1, ease(q.u)) - .08 * q.k, PITCH=lerp(.10, -.12, ease(q.u)), TY=lerp(.62, .55, q.u), ROLL=side * (-.08 + .16 * q.u), CX=0, CY=0, FOV=1.)
    if view in ("chase", "ahead", "rise"):                      # the rocket on one side of the picture, the spark on the other
        t = ang[q.sl] + q.get("YAW")
        q.set(CX=-np.clip(.62 * r * np.sin(t) * 400 / np.maximum(q.get("DIST") - r * np.cos(t), .6) / 270, -.20, .20))
    return q


def dud(s, b0, b1, coughs, side=1, limp=None, cuts_=True):
    """It has reached the rocket, and ... a cough on every named hit (bars), each smaller than the last; then it lets its head hang."""
    q = pose(s, b0, b1, "rocket", 0., crowd=False)
    rooftop(q)
    x, k = since(q, [c * 4 for c in coughs])
    n = len(coughs)
    size = np.where(k > 0, 1 - .62 * (k - 1) / max(n - 1, 1), 0.)
    hop = size * np.where(x < .9, np.sin(PI * clip(x / .42)) * (x < .42), 0.)
    end = (limp if limp is not None else b1 - .25) * 4
    sag = spring(np.maximum(q.beat - end, 0) * 1.5, 7, 3.2) * (q.beat >= end)
    q.set(LIFT=.16 * hop, STRETCH=.10 * hop - .10 * size * np.exp(-x * 9), ROCK=side * (.10 * size * np.exp(-x * 4) * np.sin(x * 26) + LIMP[0] * sag), BEND=side * LIMP[1] * sag, BREATH=0, PUMP=0, SPIN=0,
          TREEL=.55 + .55 * size * np.exp(-x * 5) - .10 * sag, HEAT=.30 * size * np.exp(-x * 7), CHROMA=5 * size * np.exp(-x * 8), EXPO=1 - .25 * sag)
    q.vel(SPIN=0)

    def fn(i, C):
        rows = []
        for m, c in enumerate(coughs):
            t = s.t[i] - c * 4 * s.spb
            if 0 <= t < 1.2:
                w = 1 - .62 * m / max(n - 1, 1)
                rows.append((0, TAIL - .02, 0, 0, -1., 0, t, 4.6 * w, 5 + m, int(1100 * w), .07, -.75))
        return dict(foam=np.array(rows, np.float32)) if rows else None
    q.extra(fn)
    shots = [(-.55, -.16, 2.0, .66, -.10), (.75, .10, 2.5, .95, .10), (-1.2, .34, 2.3, .80, -.16), (.25, -.24, 1.75, .60, .14), (-.25, .06, 2.9, 1.0, -.06), (.55, -.10, 1.9, .70, .10)]
    j = np.clip(k - 1, 0, None) % len(shots) if cuts_ else np.zeros(len(q.b), int)
    v = np.array(shots)[j]
    push = ease_out(clip(x / 1.2), 2.) if n else q.u
    q.set(YAW=side * v[:, 0] + .10 * push, PITCH=v[:, 1], DIST=v[:, 2] * (1 - .10 * push), TY=v[:, 3], ROLL=side * v[:, 4] * (1 - .5 * push), CX=0, CY=0, FOV=1.)
    late = q.beat >= end
    if late.any():                                               # we look it in the face
        w = clip((q.beat - end) / max(b1 * 4 - end, .1))
        q.set(YAW=np.where(late, side * .10, q.get("YAW")), PITCH=np.where(late, .04, q.get("PITCH")), CX=np.where(late, side * .10, 0.), DIST=np.where(late, 3.7 - .5 * w, q.get("DIST")), TY=np.where(late, 1.12, q.get("TY")), ROLL=np.where(late, 0, q.get("ROLL")))
    return q


def clock(s, b0, b1, frm, to, hits=None, crowd=False, power=1.):
    """The minutes that are left, from `frm` to `to`: a jump on every named hit (bars), or a run."""
    q = pose(s, b0, b1, "dial", 0., crowd=crowd)
    if hits is None:
        left = lerp(frm, to, ease_in(q.u, power))
        q.set(CHROMA=2.5 * q.u ** 3, FB=.35 * q.u ** 2)
    else:
        left = np.full(len(q.b), float(frm))
        for h in hits:
            left -= np.where(q.beat >= h * 4 - 1e-6, spring(np.maximum(q.beat - h * 4, 0) * 2.2, 9, 6), 0) * (frm - to) / len(hits)
    q.set(HANDS=2, MINUTE=-left / 60, HOUR=-left / 720, TREEL=.95 + .30 * q.S, PUMP=0, BREATH=.05 * q.K, STRETCH=0, SNOW=0, SPOTS=0)
    return q


# ==================================================================== drones

def dots(bank, name, pitch=.150, most=420, light=1.):
    """A shape as a formation: one drone for every square of a grid that the shape covers. Places and colours."""
    k = bank.names.index(name)
    P, C = bank.P[k][:bank.n].copy(), bank.C[k][:bank.n]
    if name == "flutes":                                        # a little further apart, or they run into each other
        P[:, 0] += np.sign(P[:, 0]) * .20
    ij = np.floor(P[:, :2] / pitch).astype(int)
    key, inv, cnt = np.unique(ij, axis=0, return_inverse=True, return_counts=True)
    inv = inv.ravel()
    lum = C @ np.array([.3, .59, .11])
    front = P[:, 2] >= np.array([np.quantile(P[inv == j, 2], .5) if cnt[j] > 2 else -9 for j in range(len(key))])[inv]
    w = (.05 + lum) * front
    tot = np.bincount(inv, w, len(key)) + 1e-9
    col = np.stack([np.bincount(inv, w * C[:, c], len(key)) for c in range(3)], 1) / tot[:, None]
    keep = cnt > max(3, .10 * np.median(cnt))
    key, col = key[keep], col[keep]
    if len(key) > most:
        pick = np.argsort(_scatter(len(key)))[:most]
        key, col = key[pick], col[pick]
    col = col / np.maximum(col.max(1, keepdims=True), .25) * light
    P = np.concatenate([(key + .5) * pitch, np.zeros((len(key), 1))], 1)
    if name == "dial":                                           # a minute to twelve
        r = np.hypot(P[:, 0], P[:, 1] - OY)
        P, col = P[(r > .70) | (r < .08)], col[(r > .70) | (r < .08)]
        for a, long in ((-.105, .64), (.52, .60), (-.02, .44)):
            u = np.arange(.12, long, pitch * .8)
            P = np.concatenate([P, np.stack([np.sin(a) * u, OY + np.cos(a) * u, np.full(len(u), .02)], 1)])
            col = np.concatenate([col, np.tile([[1.15, 1.1, .95]] if a != .52 else [[1.2, .25, .2]], (len(u), 1))])
    return P, col


def _scatter(n):
    return (np.arange(n) * .61803398875) % 1


def swirl_order(P, mid=(0, OY)):
    """A numbering that makes neighbours in one figure neighbours in the next."""
    a = np.arctan2(P[:, 1] - mid[1], P[:, 0] - mid[0])
    r = np.hypot(P[:, 1] - mid[1], P[:, 0] - mid[0])
    return np.lexsort((r, np.floor(a / (TAU / 40))))


def drones(s, b0, b1, figures, hits, beats=1.1, count=300, size=.032, sway=.10, enter="below", bright=1., high=0., leave=0.):
    """Hundreds of drones over the water: they draw one figure after another, and are in a new one on every named hit (bars).
    figures: names of shapes, one more than hits if they start inside the first."""
    q = base(s, b0, b1)
    q.set(GROW=-1, OSC=0, LBR=0, LG=0, SPOTS=0, RIG=0, CROWD=0, STARF=0, BREATH=0, STRETCH=0)
    q.vel(SPIN=0)
    sets = []
    for name in figures:
        if name == "cloud":
            a, r = _scatter(count) * TAU * 7, np.sqrt((np.arange(count) + .5) / count)
            P = np.stack([np.cos(a) * r * 1.9, OY + 1.2 * np.sin(a) * r * 1.1, 1.0 * np.sin(np.arange(count) * 1.7) * r], 1)
            C = np.tile(np.array([[1., .92, .75]]), (count, 1))
        else:
            P, C = dots(s.bank, name, most=count)
        o = swirl_order(P)
        P, C = P[o], C[o]
        m = np.minimum((np.arange(count) * len(P)) // count, len(P) - 1)
        spare = np.concatenate([[False], np.diff(m) == 0])        # two on one place: the second one stands behind it
        P, C = P[m].copy(), C[m]
        P[:, 2] += np.where(spare, -.10, 0)
        C = C * np.maximum(1., .55 / np.maximum(C.max(1, keepdims=True), 1e-3))      # dark glass is lit as well, or there is a hole in the bottle
        sets.append((P, C))
    h = [b * 4 for b in hits]
    if len(figures) == len(hits):                                # they come up from the water first
        a = _scatter(count) * TAU
        P0 = np.stack([1.35 * np.cos(a), np.full(count, -.30), 1.35 * np.sin(a)], 1)
        sets.insert(0, (P0, np.tile(np.array([[1., .9, .7]]), (count, 1))))
    late = _scatter(count) * .45                                  # not all of them set out at once ...
    sharp = _scatter(count) * .12                                 # ... but they leave a figure together
    i0, beat = q.i0, q.beat
    tw = _scatter(count) * TAU

    def fn(i, C):
        b = beat[i - i0]
        P, col = sets[0]
        go = np.zeros(count)
        for j, x in enumerate(h):
            first = j == 0 and len(sets) > len(figures)
            u = clip((b - (x - beats - .10) - (late if first else sharp)) / (beats * (.68 if first else .92)))
            if u.max() <= 0:
                break
            e = u * u * (3 - 2 * u)
            A, B = P, sets[j + 1][0]
            Q = A + (B - A) * e[:, None]
            w = np.sin(PI * u)
            v = np.sqrt(w) if not first else .4 * w                 # out in every direction at once, so that no half of the old one is left standing
            Q[:, 2] += w * (.9 * np.cos(tw * 3)); Q[:, 0] += .85 * v * np.sin(tw * 5); Q[:, 1] += .60 * v * np.cos(tw * 7)
            P, col = Q, col + (sets[j + 1][1] - col) * e[:, None]
            go = np.maximum(go * (1 - e), w)
        a = sway * math.sin(b * PI / 4)
        x = P[:, 0] * math.cos(a) - P[:, 2] * math.sin(a)
        z = P[:, 0] * math.sin(a) + P[:, 2] * math.cos(a)
        near = max([math.exp(-max(b - x_, 0) / .5) * (b >= x_) for x_ in h] or [0])
        e = (.80 + .22 * np.sin(b * 6.3 + tw * 9) + .55 * near + .35 * float(s.S[i]) + .30 * go) * bright
        if leave:
            e = e * min(1., max(0., (b1 * 4 - b) / leave))
        return dict(lamps=np.stack([x, P[:, 1] + high + .02 * np.sin(b * 1.5 + tw), z, np.full(count, size), e, col[:, 0], col[:, 1], col[:, 2]], 1).astype(np.float32))
    q.extra(fn)
    return q


# ==================================================================== mirrors that fly

def _solid(name, n):
    """Places and directions for n mirrors: ball, ring, knot, burst, cube, spiral."""
    i = np.arange(n) + .5
    g = i * PI * (3 - math.sqrt(5))
    if name == "ball":
        y = 1 - 2 * i / n
        N = np.stack([np.cos(g) * np.sqrt(1 - y * y), y, np.sin(g) * np.sqrt(1 - y * y)], 1)
        return N * 1.02, N
    if name == "ring":
        m = 14
        v, u = TAU * (np.arange(n) % m) / m, TAU * i / n
        R, r = 1.12, .34
        N = np.stack([np.cos(v) * np.cos(u), np.cos(v) * np.sin(u), np.sin(v)], 1)
        return np.stack([(R + r * np.cos(v)) * np.cos(u), (R + r * np.cos(v)) * np.sin(u), r * np.sin(v)], 1), N
    if name == "knot":
        m = 7
        v, u = TAU * (np.arange(n) % m) / m, TAU * i / n
        f = lambda u: np.stack([(.80 + .40 * np.cos(3 * u)) * np.cos(2 * u), (.80 + .40 * np.cos(3 * u)) * np.sin(2 * u), -.55 * np.sin(3 * u)], 1) * 1.02
        T = f(u + .01) - f(u - .01)
        T /= np.linalg.norm(T, axis=1, keepdims=True)
        A = np.cross(T, [[0, 0, 1.]]); A /= np.linalg.norm(A, axis=1, keepdims=True) + 1e-9
        N = A * np.cos(v)[:, None] + np.cross(T, A) * np.sin(v)[:, None]
        return f(u) + .17 * N, N
    if name == "burst":
        rays = 46
        k = np.arange(n) % rays
        y = 1 - 2 * (k + .5) / rays
        a = k * PI * (3 - math.sqrt(5))
        N = np.stack([np.cos(a) * np.sqrt(1 - y * y), y, np.sin(a) * np.sqrt(1 - y * y)], 1)
        r = .25 + 1.25 * ((np.arange(n) // rays + .5) / (n / rays)) ** .8
        P = N * r[:, None]
        P[:, 1] -= .16 * r ** 2.2
        return P, N
    if name == "cube":
        m = max(2, int(math.sqrt(n / 6)))
        P = np.zeros((n, 3)); N = np.zeros((n, 3))
        for j in range(n):
            f, w = j % 6, (j // 6) % (m * m)
            u, v = ((w % m) + .5) / m * 2 - 1, (w // m + .5) / m * 2 - 1
            a, sg = f // 2, 1 - 2 * (f % 2)
            P[j, a], P[j, (a + 1) % 3], P[j, (a + 2) % 3] = sg, u, v
            N[j, a] = sg
        return P * .80, N
    a, r = i / n, _scatter(n)                                     # spiral: a streamer, wound round nothing
    t = TAU * 3.2 * a
    N = np.stack([np.cos(t), np.zeros(n), np.sin(t)], 1)
    return np.stack([np.cos(t) * .86, (a - .5) * 2.9 + (r - .5) * .34, np.sin(t) * .86], 1), N


def tiles(s, b0, b1, figures, hits, beats=.9, count=820, size=.030, spin=.55, tilt=.42, at_=(0., OY, 0.), bright=1., big=1., grow=.9, solid=0.):
    """The ball comes apart into its mirrors; they hang in the air in one figure after another, and are in the next one on every named hit (bars).
    figures: one more than hits, they start inside the first."""
    q = base(s, b0, b1)
    grow = big * ease_out(q.b / grow, 3.)
    q.set(GROW=-1, OSC=0, LBR=0, LG=0, SPOTS=0, RIG=0, CROWD=0, STARF=0, BREATH=0, STRETCH=0)
    q.vel(SPIN=0)
    sets = [_solid(f, count) for f in figures]
    h = [b * 4 for b in hits]
    near = np.zeros(len(q.b))
    for x in h:
        near = np.maximum(near, np.exp(-np.maximum(q.beat - x, 0) / .55) * (q.beat >= x))
    turn = np.cumsum(spin * (1 + 3.2 * near + .5 * q.k)) / s.fps / s.spb
    late, tw = _scatter(count) * .40, _scatter(count) * TAU
    L, H = s.look.hues, len(getattr(s.look, "rainbow", (0, 1, 2, 4)))
    order = np.array(getattr(s.look, "rainbow", (0, 1, 2, 4)))
    sun = np.array([-.42, .62, .66])
    i0, beat = q.i0, q.beat

    def fn(i, C):
        j = i - i0
        b = beat[j]
        P, N = sets[0]
        for m, x in enumerate(h):
            u = clip((b - (x - beats - .08) - late) / (beats * .66))
            if u.max() <= 0:
                break
            e = (u * u * (3 - 2 * u))[:, None]
            w = np.sin(PI * u)
            A, B = sets[m + 1]
            P = P + (A - P) * e
            P = P * (1 + .55 * w * (.4 + .6 * np.sin(tw * 5) ** 2))[:, None]
            N = N + (B - N) * e
        N = N / (np.linalg.norm(N, axis=1, keepdims=True) + 1e-6)
        a, t = turn[j], tilt * math.sin(b * PI / 8 + .6)
        ca, sa, ct, st = math.cos(a), math.sin(a), math.cos(t), math.sin(t)
        R = np.array([[ca, 0, -sa], [0, 1, 0], [sa, 0, ca]]) @ np.array([[1, 0, 0], [0, ct, -st], [0, st, ct]])
        P, N = P @ R.T * (1 + .10 * float(s.K[i]) + .16 * near[j]) * grow[j], N @ R.T
        yaw = float(C[IDX["YAW"]])
        lx, lz = around(yaw, sun[0], sun[2])
        g = np.maximum(N @ np.array([lx, sun[1], lz]), 0)
        c = (np.arctan2(N[:, 2], N[:, 0]) / TAU + .5 * N[:, 1] + b / 16) * H
        k = np.floor(c).astype(int); f = (c - k)[:, None]; f = f * f * (3 - 2 * f)
        col = L[order[k % H]] * (1 - f) + L[order[(k + 1) % H]] * f
        flash = g ** 14 * 2.2 + np.maximum(np.sin(b * 5.1 + tw * 11), 0) ** 24 * 1.6
        e = (.42 + .75 * g + .7 * near[j] + .35 * float(s.S[i])) * bright
        col = col * e[:, None] + flash[:, None] * np.array([1.05, 1.05, 1.1])
        if solid:                                            # the far side does not shine through
            vx, vz = around(yaw, 0., 1.)
            col = col * (1 - solid + solid * clip(.12 + 1.9 * (N @ np.array([vx, 0., vz])), .10, 1.25))[:, None]
        return dict(lamps=np.concatenate([P + np.array(at_), np.full((count, 1), size), np.ones((count, 1)), col], 1).astype(np.float32))
    q.extra(fn)
    return q


# ==================================================================== lights in the air

def torches(s, b0, b1, hits=(), n=420, power=1., low=-.38, seed=0):
    """A light in everybody's hand, as far as one can see, and all of them sway to the same side. On the named hits (bars) they go up."""
    q = Span(s, b0, b1)
    r = np.array([[_r(j, seed, w) for w in range(5)] for j in range(n)])
    far = np.sort(r[:, 1])
    z, x = lerp(2.5, -9., far), lerp(-1., 1., r[:, 0]) * lerp(1.5, 8.5, far)
    warm = np.array([1., .86, .62])
    H = s.look.hues[[1, 5, 4, 2]]
    col = np.where((r[:, 2] < .34)[:, None], H[(r[:, 3] * 4).astype(int) % 4], warm)
    up = np.zeros(len(q.b))
    for v in hits:
        up = np.maximum(up, np.exp(-np.maximum(q.beat - v * 4, 0) / .7) * (q.beat >= v * 4))

    def fn(i, C):
        b, e = float(s.beat[i]), up[i - q.i0]
        a = math.sin(b * PI / 4)
        X, Z = around(float(C[IDX["YAW"]]) * .55, x + (.24 + .10 * r[:, 4]) * np.sin(b * PI / 4 + far * .7), z)
        Y_ = low + lerp(.24, .0, far) + .30 * r[:, 4] - .07 * a * a + .30 * e * (.6 + .8 * r[:, 3])
        w = (.85 + .30 * np.sin(b * 3.1 + r[:, 2] * 40) + 1.0 * e + .35 * float(s.S[i])) * power
        Y_ = (Y_ - C[IDX["LIFT"]]) / C[IDX["SCALE"]]            # they stay where they are when the ball goes up
        return dict(lamps=np.concatenate([np.stack([X, Y_, Z, lerp(.036, .056, far), w], 1), col], 1).astype(np.float32))
    q.extra(fn)
    return q


# ==================================================================== in the glass

def sunk(s, b0, b1, top=(5.6, 5.6), amount=1., shape="tree", seed=0, power=1.):
    """We are in the glass, and so is the ball. Every drum sends a rush of bubbles up; top: how high the surface is at the start and at the end."""
    q = base(s, b0, b1)
    if shape != "tree":
        hold(q, shape)
    x = np.minimum(since(q, s.kicks)[0], since(q, s.snares)[0]) * s.spb
    rise = np.cumsum(1.5 + 9. * np.exp(-x / .11)) / s.fps + 7 * seed
    q.set(TOWN=0, WATER=0, SNOW=0, SPOTS=0, RIG=0, CROWD=0, FLI=0, REFL=0, LIFT=.10 * np.sin(q.b * PI / 2), ROCK=.10 * np.sin(q.b * PI / 4), CHROMA=1.5 * q.S, TREEL=.95 + .25 * q.S, FB=.12)
    q.add(BREATH=.07 * q.k)
    q.vel(SPIN=.22)
    h = lerp(*top, ease(q.u))
    q.extra(lambda i, C: dict(fizz=np.array([rise[i - q.i0], amount, h[i - q.i0], seed + 1, power * (1 + .25 * float(s.S[i]))], np.float32)))
    return q.knock(.05)


# ==================================================================== a shell on every drum

PLACES = [(-1.5, 2.9, -2.6), (1.6, 3.3, -3.2), (.1, 4.1, -2.2), (-1.9, 4.0, -3.6), (1.8, 2.3, -2.4), (-.7, 3.2, -1.8), (.9, 4.4, -3.4)]


def fusillade(s, hits, size=2.3, seed=0, kick=.12, menu=("peony", "ring", "willow", "crackle", "peony", "star"), c=(0, 3, 1, 2, 6, 3, 4), power=1.15):
    """One shell opens on every named hit (bars), each somewhere else, and each knocks the camera."""
    for j, b in enumerate(hits):
        x, y, z = PLACES[(j * 3 + seed) % len(PLACES)]
        M.shell(s, b, x, y, z, menu[(j + seed) % len(menu)], c[(j + seed) % len(c)], c[(j + seed + 2) % len(c)], size * (.9 + .25 * _r(j, seed, 2)), None, power)
        end = hits[j + 1] if j + 1 < len(hits) else b + .25
        q = Span(s, b, min(end, b + .25, s.b1))
        e = np.exp(-q.sec / .10)
        q.mul(FOV=1 + kick * e)
        q.add(ROLL=(-1 if j % 2 else 1) * .055 * e)
        q.top(CHROMA=4 * e)
        s.ring(b, .7, 3., .11)
    return s


# ==================================================================== charged with light

def charge(s, b0, b1, steps=None, frm=.06, to=1., sweat=1.):
    """The ball fills up with light from below, a little more on every eighth, and starts to shake: beams from both sides feed it."""
    q = base(s, b0, b1, 5)
    n = steps or int(round((b1 - b0) * 8))
    x = q.u * n
    k = np.floor(x)
    e = clip((k + ease_out((x - k) * 1.6, 3.)) / n)
    lev = lerp(frm, to, e)
    near = np.exp(-(x - k) * 3.)
    q.set(LLEVEL=lev, LBR=1.5 + .9 * near + .8 * lev, TREEL=.52 + .42 * lev + .25 * near * (1 - lev), LG=.20 + .60 * lev, OSC=0, JIT=.020 * sweat * lev ** 3, HEAT=.22 * lev ** 4, STARF=.8 * near * lev, SPOTS=.2 + 1.0 * lev,
          BREATH=-.06 * lev + .07 * near, CHROMA=2.5 * near * lev, ARMS=.35 + .65 * lev, SCALE=1 - .06 * lev)
    q.vel(SPIN=.10 + .55 * lev ** 2)

    def fn(i, C):
        j = i - q.i0
        yaw, lv, hot = float(C[IDX["YAW"]]), float(lev[j]), float(near[j])
        seg, col, wid = [], [], []
        L = s.look.laser
        for side in (-1, 1):
            m = 1 + int(5.99 * lv)
            for a in range(m):
                y0, x0 = 5.2 - .34 * a, 1.0 + .46 * a             # out of the rig, over our heads
                y1 = OY + .25 + (a / max(m - 1, 1) - .5) * .9 * (1 - .3 * lv)
                ex = side * .55
                fl = .55 + .45 * math.sin(s.beat[i] * TAU * 2 + a * 1.9 + side)
                X0, Z0 = around(yaw, side * x0, -.9)
                X1, Z1 = around(yaw, ex, .15)
                seg.append((X0, y0, Z0, X1, y1, Z1))
                c = L[(a + (side > 0)) % len(L)]
                w = (.55 + .9 * hot) * (.6 + .6 * fl) * (.7 + .8 * lv)
                col.append((c[0], c[1], c[2], w)); wid.append((.030, .012))
        return dict(light=(np.array(seg), np.array(col), np.array(wid)))
    q.extra(fn)
    return q


def searchlights(s, b0, b1, n=5, power=.55, z=-11., low=-3.4, seed=0, wide=7.5):
    """Beams that sweep the sky over the town, turning back on every other bar."""
    q = Span(s, b0, b1)

    def fn(i, C):
        yaw, b = float(C[IDX["YAW"]]), float(s.beat[i])
        L = s.look.laser
        seg, col, wid = [], [], []
        for j in range(n):
            v = (j / max(n - 1, 1) * 2 - 1)
            a = .30 * v + .34 * math.sin(b * PI / 8 + j * 1.9 + seed) + .10 * math.sin(b * PI / 4 + j)
            t = math.sin(yaw * .5) * 1.2                          # far away: it hardly turns with us
            X, Z = around(yaw, v * wide - t, z)
            U, W = around(yaw, v * wide - t + math.sin(a) * 17, z)
            seg.append((X, low, Z, U, low + math.cos(a) * 17, W))
            c = .5 * np.array(L[j % len(L)]) + .5 * np.array(s.look.flare)
            col.append((c[0], c[1], c[2], power * (.8 + .5 * float(s.S[i])))); wid.append((.10, .62))
        return dict(light=(np.array(seg), np.array(col), np.array(wid)))
    q.extra(fn)
    return q


def siren(s, bar, n=5, c=0, seed=0, z=-4.5, size=1.7, menu=("crackle", "ring", "peony", "star", "willow")):
    """Whistling rockets go up side by side on the last beat and open together on the next bar line."""
    for j in range(n):
        v = j / max(n - 1, 1) * 2 - 1
        M.shell(s, bar, v * 2.0, 4.2 - .8 * v * v, z, menu[(j + seed) % len(menu)], (c + j) % 7, (c + j + 2) % 7, size, None, 1.1)
    return s


# ==================================================================== what an Amiga did with a ball and a clock

BARE = (OY + 1.03) / 2.5 / TALL                              # GROW: the ball without its cable


def _face(minute, look, n=240):
    """The great clock as a picture, to be put on something: a rainbow for a rim, light bars for the hours, and the hands."""
    y, x = (np.mgrid[:n, :n] + .5) / n * 2 - 1
    r, a = np.hypot(x, y), np.arctan2(x, -y)
    out = np.zeros((n, n, 3), np.float32)
    dark, light, hand = np.asarray(look.town[4], float) * .9, np.asarray(look.hands[0], float), np.asarray(look.hands[2], float)
    out[r < .90] = dark
    rim = (r > .80) & (r < .97)
    q = np.abs((a[rim][:, None] / TAU * 6 + np.array([0., 4., 2.])) % 6 - 3) - 1
    out[rim] = np.clip(q, .05, 1.) * (.45 + .75 * np.sqrt(np.clip(1 - ((r[rim] - .885) / .095) ** 2, 0, 1)))[:, None]
    h = np.round(a / TAU * 12)
    off = np.abs(np.sin(a - h * TAU / 12)) * r
    big = h.astype(int) % 3 == 0
    out[(off < np.where(big, .062, .036)) & (r > np.where(big, .50, .60)) & (r < .74)] = light
    top = h.astype(int) % 12 == 0
    out[top & (off < .11) & (off > .025) & (r > .50) & (r < .74)] = light * 1.15
    out[top & (off < .025) & (r > .50) & (r < .74)] = dark
    for turn, length, wide, c in ((minute / 60, .66, .050, light), (minute / 720, .44, .075, light), (minute, .60, .016, hand)):
        b = turn * TAU
        u, v = x * math.sin(b) - y * math.cos(b), x * math.cos(b) + y * math.sin(b)
        out[(u > -.10) & (u < length) & (np.abs(v) < wide * (1 - .45 * np.clip(u / length, 0, 1)))] = c
    out[r < .075] = hand
    return out


def _bars(s, i, w, gain, n=9, amp=.47, half=.040, speed=.5, shine=.35):
    """Bars of light, rolling up in front and down behind, from the top of the picture to the bottom."""
    hue = E.vivid(s)
    E.coppers(E.bars(w * TAU * speed, [tuple(np.asarray(hue[j % len(hue)]) * gain * (1 + .35 * float(s.K[i]))) for j in range(n)], amp=amp, half=half, gap=TAU / n, shine=shine))


def clock_cube(s, b0, b1, minutes=(-3., 0.), size=(.25, .31), turns=1., back="bars", c=0, **k):
    """The clock on every side of a cube that jumps round on the beat."""
    hue = E.vivid(s)

    def draw(b, i):
        u, w = E.lin(b, b0, b1), E.surge(b, .9)
        E.clear()
        if back == "bars":
            _bars(s, i, w, .42)
        elif back == "rain":
            E.rain(float(s.t[i]), col=tuple(np.asarray(hue[c]) * .40), gain=.8, speed=24.)
        E.box(_face(lerp(*minutes, u), s.look), E.spin(w * TAU * .25 * turns, .50 + .30 * math.sin(w * 1.9), .22 * math.sin(w * 1.3)), .5, .49, lerp(*size, E.smooth(u)) * (1 + .10 * float(s.Kslow[i])), 1.25 + .35 * float(s.S[i]), tuple(np.asarray(hue[int(b * 4) % len(hue)]) * 1.4), .055)
    return E.paint(s, b0, b1, draw, **(dict(expo=1.05) | k))


def clock_roto(s, b0, b1, minutes=(-4., 0.), zoom=(1.9, .55), turns=.5, **k):
    """A sheet of clocks without an end, turned and zoomed on the beat."""
    def draw(b, i):
        w = E.surge(b, .9)
        u = (w - b0) / (b1 - b0)
        E.clear()
        E.roto(_face(lerp(*minutes, u), s.look), TAU * turns * u, lerp(*zoom, .5 - .5 * math.cos(TAU * u)) * (1 + .12 * float(s.Kslow[i])), (.5 + .6 * math.sin(w * 1.1), .5 + .5 * math.cos(w * .9)), 1.05 + .4 * float(s.S[i]))
    return E.paint(s, b0, b1, draw, **(dict(expo=1.0) | k))


def bounce(s, b0, b1, beats=1., wide=.15, high=.36, dist=3.9, laps=4., c=(4, 1), start=0.):
    """The mirror ball jumps about in a room of lines, down on the floor on every beat, just as a chequered one did in every shop window."""
    lines, floor = np.asarray(s.look.hues[c[0]], float), np.asarray(s.look.hues[c[1]], float)
    x = lambda b: 1 - 2 * abs(((b - b0) * 4 / laps + start) % 1 * 2 - 1)
    up = lambda b: 1 - (2 * (((b - b0) * 4 / beats) % 1) - 1) ** 2

    def draw(b, i):
        hit = float(s.Kslow[i]) + .7 * float(s.Sslow[i])
        E.clear(np.asarray(s.look.glow) * .5, np.asarray(s.look.glow) * 1.4)
        E.L.demo_grid(.72, 54., 20. * x(b), E.fp(np.asarray([*(lines * (.62 + .75 * hit)), 1.], np.float32)), 4., .62, (b - b0) * 260.)
        a, h, X = E.F.light(), up(b), 270 * (1 + 2 * wide * x(b))
        yy, xx = np.mgrid[700:960, :540]                       # where it is going to land: its light on the floor, small and bright as it touches
        r = np.hypot((xx - X) / (185 - 55 * h), (yy - 872) / (50 - 14 * h))
        a[700:960] = a[700:960] * np.clip(.25 + .75 * r, 0, 1)[..., None] + floor * (np.clip(1.08 - r, 0, 1) ** .7 * (.55 - .42 * h))[..., None]
    q = E.paint(s, b0, b1, draw, hero=True, expo=1.3)
    h = np.array([up(v) for v in q.beat / 4]); X = np.array([x(v) for v in q.beat / 4])
    land = np.exp(-(((q.b / beats) % 1) * beats) * 5.)
    q.set(CX=wide * X, CY=.175 - high * h, DIST=dist, TY=1.12, PITCH=.06, ROLL=.05 * X, STRETCH=.10 * h - .16 * land, STARF=.5 * land, LIFT=0, BREATH=0, GROW=BARE)
    q.vel(SPIN=.55)
    return q


def rasters(s, b0, b1, dist=(4.2, 3.2), what="ball", gain=.8, size=(.31, .36), turns=1.):
    """Bars of light, and in front of them the ball or a striped ring."""
    hue = E.vivid(s)

    def draw(b, i):
        w = E.surge(b, .9)
        E.clear()
        _bars(s, i, w, gain * (1. if what == "ball" else .55))
        if what != "ball":
            E.donut(E.spin(w * TAU * .25 * turns, .9 + w * TAU * .37 * turns, .3 * math.sin(w * 2.1)), hue[:5], .5, .49, lerp(*size, E.lin(b, b0, b1)) * (1 + .10 * float(s.Kslow[i])), ph=-w * 1.5, gain=1.2 + .35 * float(s.K[i]))
    q = E.paint(s, b0, b1, draw, hero=what == "ball", expo=.75 if what == "ball" else .95)
    if what == "ball":
        q.set(DIST=lerp(*dist, ease(q.u)), TY=1.15, PITCH=.04, ROLL=.14 * np.sin(q.b * PI / 4), STARF=.9 * q.S, BREATH=.06 * q.K)
        q.vel(SPIN=.5)
    return q


def wrung(s, b0, b1, half=.27, seed=3., speed=2.6, **k):
    """A tower of the town's own houses, wrung on every beat; the white ones in the colours of the song."""
    hue = [np.asarray(h, float) for h in s.look.hues]
    hue = [h for h in hue if max(h) - min(h) > .45 and not (h[0] > .9 and h[1] > .5)]      # not the colour of the windows

    def draw(b, i):
        w = E.surge(b, .9)
        E.clear(np.asarray(s.look.glow) * .6, np.asarray(s.look.glow) * 1.8)
        E.rain(float(s.t[i]), col=tuple(np.asarray(s.look.hues[1]) * .40), gain=.7, speed=22.)
        E.L.demo_tower(w * speed, .5, half * (1 + .08 * float(s.Kslow[i])), 1.3 + 1.1 * math.sin(w * PI * .5), 2.2 * math.sin(w * PI * .25 + .4), -w * 2.5, .06, 1.1 + 1.3 * float(s.K[i]), seed)
        a = E.F.light()
        hi, lo = a.max(2), a.min(2)
        pale = np.clip((lo / np.maximum(hi, 1e-3) - .62) / .22, 0, 1)
        house = np.floor(np.floor((np.arange(960) + .5) / 960 * 9 - w * 2.5) / 4).astype(int)
        a *= 1 - pale[..., None] + pale[..., None] * np.array(hue)[house % len(hue)][:, None] * 1.35
    return E.paint(s, b0, b1, draw, **(dict(expo=.85) | k))


def pipe(s, b0, b1, square=False, ball=True, side=1, speed=5.):
    """Down a chequered pipe behind the ball; or, without it, down a square one."""
    q = E.pipe(s, b0, b1, square=square, hero=ball, speed=speed)
    if ball:
        q.set(DIST=np.interp(q.u, [0, .45, 1], [6., 2.7, 3.6]) * (1 - .06 * q.k), CX=side * .12 * np.sin(q.b * PI / 2), CY=.05 * np.cos(q.b * PI / 2), ROLL=side * .25 * np.sin(q.b * PI / 4), GROW=BARE, STARF=.8 * q.S)
        q.vel(SPIN=.5)
    return q


def plasma(s, b0, b1, side=1):
    """The ball swings in front of slow coloured waves."""
    q = E.waves(s, b0, b1)
    q.set(DIST=np.interp(q.u, [0, .5, 1], [2.6, 4.3, 3.1]) * (1 - .06 * q.k), CX=side * .10 * np.sin(q.b * PI / 4), ROLL=side * .22 * np.cos(q.b * PI / 4), TY=1.12, STARF=.8 * q.S)
    q.vel(SPIN=.5)
    return q


def fire(s, b0, b1, h=(.62, 1.05), dist=(4.8, 2.9)):
    """The ball in the flames, and they climb."""
    q = E.flames(s, b0, b1, h=h)
    q.set(DIST=lerp(*dist, ease(q.u)) * (1 - .06 * q.k), CY=-.02, TY=1.12, ROLL=.10 * np.sin(q.b * PI / 4), GROW=BARE, STARF=.9 * q.S)
    q.vel(SPIN=.6)
    return q


def streets(s, b0, b1, zoom=(2.1, .72), turns=.6):
    """The whole town from straight above, streets of gold, turned and zoomed on the beat."""
    return E.map_roto(s, b0, b1, zoom=zoom, turns=turns)
