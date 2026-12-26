"""Slapstick for the tree: a face that reacts, a pack of photographers, their polaroids, and two backing dancers."""
import math

import numpy as np

from . import gags as G
from .ctl import IDX, TIERS
from .score import ALT, GROVE, PI, TAU, Span, _r, base, clip, ease, ease_in, ease_out, fly, hold, lerp, spring
from .shapes import tier_table

MIDDLE = tier_table()[0] + tier_table()[1] * .35                   # where each tier sits


def script(q, v):
    """What applies on every frame of q, from [(bar, value), ...] or one value for all; and for how many beats it already has."""
    if not isinstance(v, (list, tuple)) or not isinstance(v[0], tuple):
        v = [(q.b0, v)]
    bars = np.array([p[0] for p in v], float)
    k = np.clip(np.searchsorted(bars, q.beat / 4 + 1e-6, side="right") - 1, 0, len(v) - 1)
    return [v[j][1] for j in k], (q.beat / 4 - bars[k]) * 4


def wander(q, seed=0, every=1., reach=.9):
    """Eyes that dart to somewhere new every so often."""
    k = np.floor(q.b / every).astype(int)
    f = spring((q.b / every - k) * every * 3.2, 9, 6)
    a = np.array([[(_r(j, seed, 1) * 2 - 1) * reach, (_r(j, seed, 2) * 2 - 1) * .55 * reach] for j in range(k.max() + 2)])
    return lerp(a[np.maximum(k - 1, 0), 0], a[k, 0], f), lerp(a[np.maximum(k - 1, 0), 1], a[k, 1], f)


def visage(s, b0, b1, look=None, lid=0., skin=1., lips="flat", wide=1., led=None, drop=0., red=0., size=1., y=1.37, turn=None, pupil=.44, cross=0., who=0, still=False, lipsize=1.):
    """Give the thing in the middle a face.

    look: (across, down) of the eyes, or None to let them wander. lid: how far shut. lips: a kind of mouth, or [(bar, kind)].
    led: LED shades instead of bare eyes, as a face or [(bar, face)]; drop: how high above their place the shades still are."""
    q = Span(s, b0, b1)
    n = len(q.b)
    f = lambda v: np.broadcast_to(np.asarray(v, float), n)
    gx, gy = (f(v) for v in (look if look is not None else wander(q, int(b0))))
    lid, drop, red, wide, cross = f(lid), f(drop), f(red), f(wide), f(cross)
    turn = f(.22 * gx if turn is None else turn)
    kinds, _ = script(q, lips)
    faces, since_ = script(q, led)
    size = f(size)

    def fn(i, C):
        j = i - q.i0
        z = float(size[j])
        dx = dy = 0.
        up = 1.
        if not still:
            dx, dy = (float(np.interp(y, MIDDLE, s.T[k][i])) for k in ("DX", "DY"))
            up = 1 + float(C[IDX["STRETCH"]])
        fat = 1 + max(0., float(C[IDX["BREATH"]])) + .5 * float(C[IDX["KICK"]]) * 0
        zz, h, t = .55 * fat + .05, (y + dy) * up, float(turn[j])
        out = []
        kick = float(C[IDX["KICK"]])
        if faces[j] is None or drop[j] > .015:
            for side, r, c in ((-1, .47, 1.), (1, .41, -1.)):
                if lid[j] > .99 and skin < .5:
                    continue
                a, b = float(gx[j] + c * cross[j]), float(gy[j] + .55 * kick * math.sin(i * 1.7 + side))
                out.append((G.eye(a, b, pupil, float(lid[j]), skin=skin), side * .225 * z + dx, h, zz, t, 0., r * z, r * z, 0., .12, who, 0., 0.))
        if kinds[j]:
            w, v = (.50 * lipsize, .27 * lipsize) if kinds[j] in ("grin", "tongue") else (.40 * lipsize, .21 * lipsize)
            out.append((G.mouth(kinds[j], float(wide[j]), float(q.beat[j]) * 6), dx, h - .40 * z, zz + .13, t, 0., w * z, v * z, .2, .16, who, 0., 0.))
        if red[j] > .5:
            for side in (-1, 1):
                out.append((G.blush(), side * .37 * z + dx, h - .27 * z, zz + .02, t, 0., .20 * z, .11 * z, .3, .16, who, 0., 0.))
        if faces[j] is not None:
            tex = G.shades(faces[j], float(since_[j]), float(gx[j]), float(gy[j]), q.spec[j])
            out.append((tex, dx, h + float(drop[j]), zz + .07, t, .10 * float(clip(drop[j] * 3)) * math.sin(i * .11), 1.42 * z, .42 * z, .20, .14, who, 0., 0.))
        return dict(decals=out)
    q.extra(fn)
    return q


def paparazzi(s, b0, b1, shots=(), rate=9., far=1., power=1., seed=0, shooters=9):
    """Flashguns. The ones on named hits light up the whole tree; small ones go off all through the crowd and far out in the dark."""
    q = Span(s, b0, b1)
    n = len(q.b)
    rng = np.random.default_rng(seed + int(b0 * 16))
    sec = q.beat * s.spb
    crew = np.random.default_rng(4).permutation(14)[:shooters]
    snap = np.full((n, 14), -1.)
    snap[:, crew] = 0
    bulbs = np.zeros((n, 3, 4))
    total = np.zeros(n)
    for j, b in enumerate(shots):
        x = sec - b * 4 * s.spb
        e = np.where(x >= -1e-6, np.exp(-np.maximum(x, 0) / .060) + .10 * np.exp(-np.maximum(x, 0) / .30), 0) * power
        for p in rng.choice(crew, 3, replace=False):
            snap[:, p] = np.maximum(snap[:, p], e)
        side = -1 if j % 2 else 1
        m = x >= -1e-6
        bulbs[m, j % 3] = np.stack([np.full(m.sum(), side * 1.3), np.full(m.sum(), .45), np.full(m.sum(), 1.6), e[m]], 1)
        total = np.maximum(total, e)
    T = (b1 - b0) * 4 * s.spb
    pops = [[] for _ in range(n)]
    for _ in range(rng.poisson(rate * T)):
        t0 = sec[0] + rng.random() * T
        i0 = int(np.searchsorted(sec, t0))
        near = rng.random() < .35
        p, x, y, size, v = rng.choice(crew), rng.random(), .03 + .60 * rng.random() ** .8, rng.uniform(9, 26) * far, rng.uniform(.5, 1.)
        for i in range(i0, min(n, i0 + int(.30 * s.fps))):
            e = v * math.exp(-(sec[i] - t0) / .055)
            if e < .04:
                break
            if near:
                snap[i, p] = max(snap[i, p], .55 * e)
            elif far > 0:
                pops[i].append((x, y, size, e))
    q.top(FLASH=.10 * total, TREEL=.92 * np.minimum(total, 1.))
    q.add(TREEL=.08 * total)
    i0 = q.i0
    q.extra(lambda i, C: dict(snap=snap[i - i0], bulbs=bulbs[i - i0], pops=pops[i - i0] or None))
    return q


def gallery(s, shots, clear, pop=.85, cut=(2, (8, 52), (13, 45), 6)):
    """Freeze a hit as a polaroid that shrinks away onto a pile. shots: (bar, x, y, angle, size, and how white it flashes if not `pop`).
    On `clear` they are blown off."""
    for j, (bar, x, y, a, z, *own) in enumerate(shots):
        key = s.frame(bar) + 2
        s.album.setdefault(key, cut)
        q = Span(s, bar, min(clear + 1.2, s.b1))
        ang = math.atan2(y - 960, x - 540 + .01) + (_r(j, 3, 1) - .5)
        v, w = 2600 + 900 * _r(j, 3, 2), 9 * (_r(j, 3, 3) - .5)

        def fn(i, C, q=q, key=key, x=x, y=y, a=a, z=z, ang=ang, v=v, w=w, pop=own[0] if own else pop):
            if i <= key:
                return None
            j = i - q.i0
            t = float(q.sec[j])
            u = float(1 - (1 - min(1., t / .30)) ** 4)
            X, Y, A, Z = lerp(540, x, u), lerp(930, y, u), a * u, lerp(1.35, z, u)
            f = float(q.beat[j] - clear * 4) * s.spb
            if f > 0:
                X, Y, A = X + math.cos(ang) * v * f, Y + math.sin(ang) * v * f + 2400 * f * f, A + w * f
                if not (-700 < X < 1780 and -900 < Y < 2700):
                    return None
            return dict(photos=[(key, X, Y, A, Z, pop * math.exp(-t / .09))])
        q.extra(fn)


STILL = ("CHUNK", "CHSPIN", "RAD", "RING", "FALL", "JIT", "IMP", "IMPSW", "VOX", "MELT", "SPLIT", "ORB", "UNSP", "TWIST", "WAVE", "BEND", "TILT", "MIX", "HEAT", "MOVEX", "MOVEZ", "GROW")


def steps(b, way=1.):
    """The one routine they know: arms swap on every beat, with a hop in between."""
    n = np.floor(b)
    f = b - n
    sign = np.where(n % 2 == 0, 1., -1.) * way
    x = lerp(-sign, sign, spring(f * 1.9, 7.5, 5.5))
    return dict(PUMP=1.05 * x, LIFT=.13 * np.sin(PI * clip(f * 1.12)) * (f < .9), ROCK=.13 * x, STRETCH=.10 * np.sin(PI * clip(f * 1.2)) - .13 * np.exp(-f * 8), BREATH=0 * f)


def dancer(s, C, yaw, move, j, size, x, z, sid, led, t, spec, name="ginger", lift=0., turn=0.):
    """One extra body with its own control row. Returns controls, its place, and its shades."""
    d = C.copy()
    for k in STILL:
        d[IDX[k]] = 1. if k == "GROW" else 0.
    d[IDX["SHA"]] = d[IDX["SHB"]] = s.ids[name]
    d[IDX["SCALE"]], d[IDX["SPIN"]] = size, -yaw - turn
    for k, v in move.items():
        d[IDX[k]] = v[j]
    d[IDX["LIFT"]] = d[IDX["LIFT"]] * size / .6 + lift
    d[IDX["TREEL"]] = max(.95, float(C[IDX["TREEL"]]))
    c, w = math.cos(yaw), math.sin(yaw)
    ox, oz = (c * x - w * z) / size, (w * x + c * z) / size
    tier = [np.ones(TIERS, np.float32)] + [np.zeros(TIERS, np.float32) for _ in range(3)]
    dec = []
    if led:
        dec.append((G.shades(led, t, 0., 0., spec, rim=(1.5, .25, .9)), 0., 1.90 * (1 + d[IDX["STRETCH"]]), .20, 0., 0., .84, .25, .25, .10, sid, ox, oz))
    return (d, *tier), (ox, oz, 2 if size < .5 else 1, 1., sid), dec


def band(s, b0, b1, size=.57, x=1.13, z=.42, led="eq", late=.5, enter=0., leave=0.):
    """Two gingerbread backing dancers. One of them is always half a beat behind."""
    q = Span(s, b0, b1)
    A, B = steps(q.b), steps(q.b - late, -1.)
    faces, since_ = script(q, led)
    away = np.zeros(len(q.b))
    if enter:
        away = 1 - ease_out(q.b / enter, 3)
    if leave:
        away = np.maximum(away, ease_in((q.b - q.n + leave) / leave, 2.))

    def fn(i, C):
        j = i - q.i0
        yaw = float(C[IDX["YAW"]])
        alts, rows, dec = [], [(0., 0., 1, 1., 0)], []
        for k, (side, move) in enumerate(((-1, A), (1, B))):
            a, r, d = dancer(s, C, yaw, move, j, size, side * (x + 1.6 * away[j]), z, k + 1, faces[j], float(since_[j]), q.spec[j])
            alts.append(a); rows.append(r); dec += d
        return dict(alt=alts, copies=rows, decals=dec)
    q.extra(fn)
    return q


def vogue(s, b0, b1, amp=.30):
    """Strike a pose on every beat: hip out, shoulders the other way, hold it."""
    q = base(s, b0, b1)
    k = np.floor(q.b).astype(int)
    e = spring((q.b - k) * 2.6, 8, 6)
    row = lambda v: np.array([(_r(v, 5, 1) - .5) * 2, (_r(v, 5, 2) - .5) * 2, (_r(v, 5, 3) - .5) * 2])
    P = np.array([row(j) for j in range(-1, k.max() + 1)])
    side = np.where(np.arange(-1, k.max() + 1) % 2 == 0, 1., -1.)
    hip, tilt = side, -side * .5
    now = lambda v: lerp(v[k], v[k + 1], e)
    h = now(hip) * amp
    q.tier("DX", h[:, None] * np.sin(np.linspace(0, 1.5 * PI, TIERS))[None] * np.array([.6, 1.2, 1.2, .8, .7, .6, .5])[None])
    q.tier("ROT", (now(P[:, 0]) * .8)[:, None] * ALT[None])
    q.set(ROCK=.14 * now(tilt), STRETCH=.06 * now(P[:, 1]) - .10 * np.exp(-(q.b - k) * 9))
    q.vel(SPIN=0.)
    return q


def twerk(s, b0, b1, amp=.11):
    """Everything below the waist goes twice as fast as the music."""
    q = base(s, b0, b1)
    x = np.sin(q.b * TAU * 2)
    low = np.clip(1.25 - np.arange(TIERS) * .42, 0, 1)
    q.tier("DY", (amp * x)[:, None] * low[None])
    q.tier("RAD", 1 + (.13 * x)[:, None] * low[None])
    q.tier("DX", (.13 * np.sin(q.b * PI))[:, None] * low[None])
    q.set(ROCK=.07 * np.sin(q.b * PI / 2), STRETCH=-.06 * q.K)
    q.vel(SPIN=.5)
    return q.knock(.05)


def undress(s, b0, b1):
    """After shed(): what the letters were hiding. A bare trunk in polka-dot shorts."""
    q = Span(s, b0, b1)
    hold(q, "bare")
    q.front()
    knees = .035 * np.sin(q.b * TAU * 2.0) * (q.b > 1.2)
    q.set(TREEL=.72, AMB=.30, BLOOM=.35, HANG=0, LBR=0, REFL=.25, FLI=.10, ROCK=knees * .5, STARL=.8, RIM=.4)
    return q


def land(q, hits, fall=.9, high=3.4, seed=2):
    """Letters drop in one by one, each on its beat, bounce and wobble to rest. Rows of across, up, roll, size."""
    n, m = len(q.b), len(hits)
    L = np.zeros((n, m, 4))
    L[..., 3] = 1
    for k, h in enumerate(hits):
        x = q.beat - h
        v = np.clip(-x / fall, 0, 1)
        r = (_r(k, seed, 1) - .5) * 2
        a = np.maximum(x, 0)
        L[:, k, 0] = r * .5 * v
        L[:, k, 1] = np.where(x < -fall, 60., high * v ** 1.25 + .17 * np.abs(np.sin(PI * a / .55)) * np.exp(-a / .45) * (x >= 0))
        L[:, k, 2] = r * 2.2 * v + .32 * r * np.exp(-a / .55) * np.cos(a * 8) * (x >= 0)
        L[:, k, 3] = 1 + .7 * v + .30 * np.exp(-a / .11) * (x >= 0)
    return L


def grove(s, b0, b1):
    """Shades for the whole forest."""
    q = Span(s, b0, b1)
    faces = ("eq", "heart", "happy", "star", "eyes", "dead", "winking", "swirl", "flake", "tree", "wide", "squint")

    def fn(i, C):
        j = i - q.i0
        b = float(q.b[j])
        yaw = float(C[IDX["YAW"]])
        c, w = math.cos(yaw), math.sin(yaw)
        out = [(G.shades("eq", b, 0., 0., q.spec[j]), 0., 1.37, .62, 0., 0., 1.42, .42, .2, .14, 0, 0., 0.), (G.mouth("grin"), 0., .97, .72, 0., 0., .5, .27, .2, .16, 0, 0., 0.)]
        for m, (x, z) in enumerate(GROVE[:7]):
            f = faces[(m + int(b // 2)) % len(faces)]
            out.append((G.shades(f, b, 0., 0., q.spec[j]), 0., 1.37, .62, 0., 0., 1.42, .42, .2, .14, 1 if m % 2 == 0 else 0, c * x - w * z, w * x + c * z))
        return dict(decals=out)
    q.extra(fn)


def headline(s, b0, b1, hits, party):
    """The greeting lands letter by letter. On `party` the tree jumps on top of it and the dancers slide in beside the last word."""
    q = base(s, b0, b1)
    hold(q, "words")
    q.set(HANG=1., OSC=0., LPAT=0, LBR=0., LG=0., SNOW=.25, FLI=.10, REFL=.20, TREEL=.88, STARF=0, CHROMA=0, BLOOM=.42, STRETCH=0, BREATH=0, LIFTC=.02, RIG=0, CROWD=1., GLEAM=0)
    q.vel(SPIN=0)
    q.front()
    L = land(q, hits)
    on = ease((q.beat - party * 4) / 2)
    kick, snare = q.k * on, q.sn * on
    bob = np.sin(q.beat * PI)
    line = np.repeat(np.arange(4), (5, 10, 6, 3))
    for m in range(L.shape[1]):
        up = np.maximum(0, bob * (1 if m % 2 else -1))
        L[:, m, 1] += .050 * up * on
        L[:, m, 2] += .045 * bob * (1 if m % 2 else -1) * on
        L[:, m, 3] *= 1 + .035 * snare
    # Only the rows that go with the letter that has just landed shake the camera.
    x = q.beat[:, None] - np.array(hits)[None]
    hit = np.where(x >= 0, np.exp(-np.maximum(x, 0) / .18), 0)[:, 15:].max(1)
    s.after.append((q.sl, dict(FOV=1 + .045 * hit), dict(CY=.010 * hit * np.sin(q.t * 90))))
    A, B = steps(q.b), steps(q.b - .5, -1.)
    b = q.beat - party * 4
    inn, side = np.where(b >= 0, spring(np.maximum(b, 0) * .9, 5, 3.5), 0.), 1 - ease_out((b - 1) / 1.5, 3)
    shade = 1.9 * (1 - ease((b - 1.) / 3.)) ** 1.0
    faces = [(b0, "eyes"), (party + 1, "eq"), (party + 2, "heart"), (party + 3, "star"), (party + 4, "happy")]
    led, since_ = script(q, faces)
    gx, gy = wander(q, 9)

    def fn(i, C):
        j = i - q.i0
        out = dict(letters=L[j])
        if b[j] < 0:
            return out
        yaw = float(C[IDX["YAW"]])
        alts, rows, dec = [], [(0., 0., 1, 1., 0)], []
        z = .42
        top = dict(LIFT=[0.], ROCK=[.16 * bob[j]], STRETCH=[.10 * abs(bob[j]) - .10 * float(q.K[j])], BREATH=[.10 * float(q.k[j])], PUMP=[0.])
        a, r, _ = dancer(s, C, yaw, top, 0, z, 0., 0., 1, None, 0., None, name="tree", lift=2.33 + 2.4 * (1 - float(inn[j])) + .16 * abs(bob[j]))
        d = a[0]
        for n_, v in dict(LBR=1.5, LG=.42, HANG=0., STARL=1.2, OSC=1., TREEL=1.05, SPIN=float(q.b[j]) * .5).items():
            d[IDX[n_]] = v
        alts.append(a); rows.append((0., 0., 2, 1., 1))
        t = float(since_[j])
        if shade[j] > .02:
            for sd, rr in ((-1, .47), (1, .41)):
                dec.append((G.eye(float(gx[j]), -.8 if shade[j] < 1.6 else 0.), sd * .225, 1.37, .60, 0., 0., rr, rr, 0., .12, 1, 0., 0.))
        dec.append((G.shades(led[j], t, 0., 0., q.spec[j]), 0., 1.37 + 2.2 * float(shade[j]), .67, 0., 0., 1.55, .46, .2, .14, 1, 0., 0.))
        dec.append((G.mouth("flat" if b[j] < 4 else "grin"), 0., .95, .74, 0., 0., .50, .27, .2, .16, 1, 0., 0.))
        if side[j] < .999:
            for k, (sd, move) in enumerate(((-1, A), (1, B))):
                a, r, e = dancer(s, C, yaw, move, j, .32, sd * (.99 + 1.6 * float(side[j])), .05, k + 2, led[j] if b[j] > 4 else "eyes", t, q.spec[j], lift=-.24)
                alts.append(a); rows.append(r); dec += e
        out.update(alt=alts, copies=rows, decals=dec)
        return out
    q.extra(fn)
    return q


def portrait(s, bar, pile):
    """The last hit takes the last picture: everything becomes one big polaroid on top of the worst of the others."""
    key = s.frame(bar) + 3
    s.album[key] = (1, (5, 115), (11, 105), 8)
    q = Span(s, bar, s.b1)
    q.mul(EXPO=1 - .985 * ease((q.sec - .09) / .10))                         # lights out behind the picture

    def fn(i, C):
        if i <= key:
            return None
        t = float(q.sec[i - q.i0])
        out = []
        for j, (b, x, y, a, z) in enumerate(pile):
            u = 1 - (1 - min(1., max(0., t - .03 * j) / .22)) ** 4
            out.append((s.frame(b) + 2, lerp(x + (x - 540) * 2.2, x, u), lerp(y + (y - 960) * 1.4, y, u), a + (1 - u) * 1.5, z, 0.))
        u = 1 - (1 - min(1., t / .32)) ** 4
        out.append((key, lerp(540, 536, u), lerp(960, 905, u), -.055 * u, lerp(1.08, .84, u) + .012 * t, .9 * math.exp(-t / .13)))
        return dict(photos=out)
    q.extra(fn)
