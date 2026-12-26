"""Light: curtains of northern lights, a lighthouse on top of the tree, and a greeting drawn in stars."""
import math
from functools import lru_cache

import numpy as np
from numba import njit
from PIL import ImageFont

from . import FONTS
from .ctl import *           # noqa: F401,F403
from .gags import twinkle
from .kernels import BG, BULB, FLOOR, JIT_OPTS, RAYM, SNOWM, _clamp, _screen, _view
from .shapes import dotted
from .score import PI, TAU, Span, _r, base, clip, ease, ease_out, hold, lerp, spring



# ---------------------------------------------------------------- drawing

@njit(**JIT_OPTS)
def curtain(R, foot, head, C, cam, zb, rgb, mat):
    """Northern lights, one upright ray after another. R rows: x, hem, z, height, width, strength, how far its colour has turned."""
    for i in range(len(R)):
        e = R[i, 5]
        if e < .012:
            continue
        x0, y0, d0 = _view(R[i, 0], R[i, 1], R[i, 2], cam)
        x1, y1, d1 = _view(R[i, 0], R[i, 1] + R[i, 3], R[i, 2], cam)
        if d0 < .4 or d1 < .4:
            continue
        ax, ay, k0 = _screen(x0, y0, d0, cam)
        bx, by, k1 = _screen(x1, y1, d1, cam)
        L = max(abs(by - ay), abs(bx - ax))
        if L < 1 or L > 3000:
            continue
        up = abs(by - ay) >= abs(bx - ax)
        n = int(L) + 1
        w = max(.5, .5 * R[i, 4] * (k0 + k1) * .5)
        r = int(w + 1)
        for j in range(n + 1):
            v = j / n
            x, y = ax + (bx - ax) * v, ay + (by - ay) * v
            if x < -r or y < -r or x > SW + r or y > SH + r:
                continue
            d = d0 + (d1 - d0) * v
            f = e * _clamp(.15 + v * 16, 0., 1.) * math.exp(-2.3 * v) * (1 - v * v)
            if f < .008:
                continue
            q = _clamp(v * 1.5 - .12 + R[i, 6], 0., 1.)
            cr, cg, cb = foot[0] * (1 - q) + head[0] * q, foot[1] * (1 - q) + head[1] * q, foot[2] * (1 - q) + head[2] * q
            for k in range(-r, r + 1):
                yy, xx = (int(y), int(x) + k) if up else (int(y) + k, int(x))
                if xx < 0 or yy < 0 or xx >= SW or yy >= SH or d > zb[yy, xx]:
                    continue
                o = ((xx + .5 - x) if up else (yy + .5 - y)) / w
                g = f * math.exp(-o * o * 1.1)
                rgb[yy, xx, 0] += cr * g
                rgb[yy, xx, 1] += cg * g
                rgb[yy, xx, 2] += cb * g
                if g > .035 and (mat[yy, xx] == BG or mat[yy, xx] == FLOOR):
                    mat[yy, xx] = RAYM


@njit(**JIT_OPTS)
def sparkle(P, C, cam, zb, rgb, mat):
    """Stars hung in space. P rows: x, y, z, size on screen, strength, r, g, b."""
    for i in range(len(P)):
        if P[i, 4] < .02:
            continue
        x, y, d = _view(P[i, 0], P[i, 1], P[i, 2], cam)
        if d < .35:
            continue
        sx, sy, _ = _screen(x, y, d, cam)
        if -40 < sx < SW + 40 and -40 < sy < SH + 40:
            twinkle(sx, sy, P[i, 3], P[i, 4], P[i, 5], P[i, 6], P[i, 7], d, zb, rgb, mat)


@njit(**JIT_OPTS)
def globes(P, C, cam, zb, rgb, mat):
    """The bulbs of a sign: dark glass until they are lit. P rows: x, y, z, radius, how bright, r, g, b."""
    for i in range(len(P)):
        x, y, d = _view(P[i, 0], P[i, 1], P[i, 2], cam)
        if d < .3:
            continue
        sx, sy, k = _screen(x, y, d, cam)
        R, e = max(1.1, P[i, 3] * k * cam[17]), P[i, 4]
        far = R * (1 + 1.5 * min(e, 1.4))
        if sx < -far or sy < -far or sx > SW + far or sy > SH + far:
            continue
        for yy in range(max(0, int(sy - far)), min(SH, int(sy + far) + 1)):
            for xx in range(max(0, int(sx - far)), min(SW, int(sx + far) + 1)):
                q = math.sqrt((xx + .5 - sx) ** 2 + (yy + .5 - sy) ** 2) / R
                if q < 1:
                    if d - .03 < zb[yy, xx]:
                        f = .16 * (1 - .6 * q * q) + e * (1.45 - .65 * q * q)
                        zb[yy, xx] = d - .03
                        rgb[yy, xx, 0], rgb[yy, xx, 1], rgb[yy, xx, 2] = P[i, 5] * f, P[i, 6] * f, P[i, 7] * f
                        mat[yy, xx] = BULB
                elif e > .05 and q * R < far and d < zb[yy, xx] + .25:
                    f = .42 * e * (1 - (q * R - R) / (far - R)) ** 2
                    rgb[yy, xx, 0] += P[i, 5] * f
                    rgb[yy, xx, 1] += P[i, 6] * f
                    rgb[yy, xx, 2] += P[i, 7] * f


# ---------------------------------------------------------------- northern lights

def ribbon(kind, beat, t, spec, kick, seed=0, power=1.):
    """The rays of one curtain, for one frame."""
    n = dict(ring=300, helix=330, veil=300, wall=300)[kind]
    u = (np.arange(n) + .5) / n
    j = np.arange(n)
    grain = .55 + .45 * np.sin(j * 2.39996 * 3 + 1.7 * np.sin(j * .37 + t * 1.1)) * np.sin(j * .61 - t * 1.9)     # fine upright streaks
    fold = .5 + .5 * np.sin(TAU * u * 5 + 1.6 * np.sin(TAU * u * 2 - t * .8 + seed) + t * 1.3)
    run = np.exp(-(((u - beat / 4) % 1 - .5) / .07) ** 2) + np.exp(-(((u - beat / 4 + .5) % 1 - .5) / .07) ** 2)  # a pulse running through it, twice a bar
    band = spec[np.minimum((np.abs(((u * 2) % 1) * 2 - 1) * 24).astype(int), 31)]
    if kind == "ring":                                   # round the tree, like a fence of light
        a = TAU * u + .30 * np.sin(TAU * u * 2 + t * .9 + seed) - beat * PI / 16
        R = 1.42 + .20 * np.sin(TAU * u * 3 - t * .9) + .10 * np.sin(TAU * u * 7 + t * 1.4)
        x, z = np.cos(a) * R, np.sin(a) * R
        y = .10 + .26 * (1 + np.sin(TAU * u * 2 + t * .6)) * .5
        h, w, e = .55 + 1.9 * band + .6 * run, .034, (.30 + .70 * fold * grain) * (.45 + .9 * band + .7 * run)
    elif kind == "helix":                                # wound round it like a garland
        a = TAU * 1.9 * u + beat * PI / 8 + seed
        y = .02 + 2.15 * u
        R = 1.20 * (1 - u) + .34 + .06 * np.sin(TAU * u * 6 + t * 2)
        x, z = np.cos(a) * R, np.sin(a) * R
        h, w, e = .34 + .55 * band + .35 * run, .030, (.35 + .65 * fold * grain) * (.7 + .8 * band + .9 * run)
    elif kind == "veil":                                 # high up behind everything
        x = lerp(-3.3, 3.3, u) + .30 * np.sin(TAU * u * 2 + t * .5)
        z = -2.3 + .55 * np.sin(TAU * u * 1.5 + t * .45 + seed) + .20 * np.sin(TAU * u * 5 - t * .8)
        y = 2.92 + .38 * np.sin(TAU * u * 1.2 + t * .40 + seed * 2) + .12 * np.sin(TAU * u * 4 + t * .9)
        h, w, e = 1.5 + 1.2 * band + .5 * run, .046, (.22 + .78 * fold * grain) * (.55 + .55 * band + .35 * run)
    else:                                                # a wall behind the tree, down to the ground
        x = lerp(-3.4, 3.4, u)
        z = -1.9 + .50 * np.sin(TAU * u * 2 + t * .7 + seed) + .16 * np.sin(TAU * u * 6 - t)
        y = .06 + .10 * np.sin(TAU * u * 3 + t * .8)
        h, w, e = .8 + 3.2 * band + .5 * run, .046, (.25 + .75 * fold * grain) * (.40 + .9 * band + .5 * run)
    ends = np.minimum(1, np.minimum(u, 1 - u) / .05) if kind != "ring" else 1.
    return np.stack([x, y, z, h, np.full(n, w), e * (1 + .5 * kick) * power * ends, .30 * np.sin(TAU * u * 1.5 - t * .5 + seed) + .15 * run], 1)


def aurora(s, b0, b1, kinds="ring", power=1., rise=.5, fall=.5, turn=0., lift=0.):
    """Northern lights for a while. kinds: one or more of ring, helix, veil, wall. turn: how far the ring swings with the camera; lift: how much higher it hangs."""
    q = Span(s, b0, b1)
    kinds = (kinds,) if isinstance(kinds, str) else kinds
    p = np.broadcast_to(power, q.b.shape) * clip(q.b / max(rise, 1e-3)) * clip((q.n - q.b) / max(fall, 1e-3))
    i0 = q.i0

    def fn(i, C):
        j = i - i0
        if p[j] < .02:
            return None
        R = np.concatenate([ribbon(k, float(q.beat[j]), float(q.t[j]), q.spec[j], float(q.k[j]), m * 1.7, float(p[j])) for m, k in enumerate(kinds)])
        R[:, 1] += lift
        a = float(C[IDX["YAW"]]) * turn
        if any(k in ("veil", "wall") for k in kinds):    # these always hang behind the tree, whatever the camera does
            a = float(C[IDX["YAW"]])
        if a:
            c, w = math.cos(a), math.sin(a)
            R[:, 0], R[:, 2] = c * R[:, 0] - w * R[:, 2], w * R[:, 0] + c * R[:, 2]
        return dict(rays=R)
    q.extra(fn)
    return q


def lighthouse(s, b0, b1, dark=.10, power=1.):
    """The star sends out two beams that sweep round; the tree is only lit while one of them comes past, once a beat."""
    q = Span(s, b0, b1)
    a = PI * (q.beat - .0)                               # half a turn a beat: one beam or the other looks at us on every beat
    near = np.maximum(0, np.cos(PI * (((q.beat + .5) % 1) - .5))) ** 5
    q.set(TREEL=dark + 1.05 * near, LBR=.35 + 1.5 * near, LG=.08 + .40 * near, AMB=.03 + .14 * near, RIM=.15 + .8 * near, STARF=.35 + 1.0 * near, STARL=1.3)
    cols = s.look.laser

    def fn(i, C):
        j = i - q.i0
        yaw = float(C[IDX["YAW"]])
        seg, col, wid = [], [], []
        for m in (0, 1):
            b = float(a[j]) + m * PI + yaw + PI / 2
            for k in range(-2, 3):
                c, w = math.cos(b + k * .035), math.sin(b + k * .035)
                seg.append((0, 2.42, 0, c * 7, 2.42 - .55 + .10 * k, w * 7))
                col.append((*(cols[k % len(cols)] if k else (1.2, 1.1, .8)), (1.5 if k == 0 else .8) * power))
                wid.append((.03, .55 if k == 0 else .30))
        return dict(light=(np.array(seg), np.array(col), np.array(wid)))
    q.extra(fn)
    return q


# ---------------------------------------------------------------- words as constellations

def _flat(font, ch, n=9):
    """The outline of a letter as dense closed loops, in font units."""
    from fontTools.pens.recordingPen import DecomposingRecordingPen
    from fontTools.ttLib import TTFont
    f = TTFont(str(FONTS / font))
    g = f.getGlyphSet()
    pen = DecomposingRecordingPen(g)
    g[f.getBestCmap()[ord(ch)]].draw(pen)
    loops, cur, p = [], [], None
    for op, a in pen.value:
        if op == "moveTo":
            cur = [a[0]]; p = a[0]
        elif op == "lineTo":
            cur.append(a[0]); p = a[0]
        elif op == "qCurveTo":
            a = list(a)
            on = [((a[i][0] + a[i + 1][0]) / 2, (a[i][1] + a[i + 1][1]) / 2) for i in range(len(a) - 2)] + [a[-1]]
            for c, e in zip(a[:-1], on):
                for t in np.linspace(0, 1, n)[1:]:
                    cur.append(tuple((1 - t) ** 2 * np.array(p) + 2 * t * (1 - t) * np.array(c) + t * t * np.array(e)))
                p = e
        elif op == "curveTo":
            for t in np.linspace(0, 1, n)[1:]:
                cur.append(tuple((1 - t) ** 3 * np.array(p) + 3 * t * (1 - t) ** 2 * np.array(a[0]) + 3 * t * t * (1 - t) * np.array(a[1]) + t ** 3 * np.array(a[2])))
            p = a[-1]
        elif op in ("closePath", "endPath") and len(cur) > 2:
            loops.append(np.array(cur, float))
    return loops, f["head"].unitsPerEm


def _few(p, tol):
    """The same line with as few points as will do (Douglas and Peucker)."""
    if len(p) < 3:
        return p
    a, b = p[0], p[-1]
    d = b - a
    L = np.hypot(*d)
    q = np.abs(d[0] * (p[:, 1] - a[1]) - d[1] * (p[:, 0] - a[0])) / L if L > 1e-9 else np.hypot(*(p - a).T)
    k = int(q.argmax())
    return np.array([a, b]) if q[k] < tol else np.concatenate([_few(p[:k + 1], tol)[:-1], _few(p[k:], tol)])


@lru_cache(None)
def outlines(lines, font, track=0., tol=.016, PX=420.):
    """Every letter as closed loops of a few stars, exactly where shapes.lettering puts it. In the last line the dot of a j (or i) is left out; its middle comes back separately."""
    out, dot = [], None
    for text, width, cy, *_ in lines:
        path = str(FONTS / font)
        b = ImageFont.truetype(path, 200).getbbox(text)
        size = int(200 * width * PX / (b[2] - b[0] + track * 200 * (len(text) - 1)))
        full = 200 * width * PX / (b[2] - b[0] + track * 200 * (len(text) - 1))
        f = ImageFont.truetype(path, size)
        b = f.getbbox(text)
        gap = track * full
        w, h = int(b[2] - b[0] + gap * (len(text) - 1)) + 24, b[3] - b[1] + 24
        up = f.getmetrics()[0]
        for k, ch in enumerate(text):
            if ch == " ":
                continue
            loops, em = _flat(font, ch)
            x0 = 12 - b[0] + f.getlength(text[:k]) + k * gap
            L = []
            for p in loops:
                q = np.stack([(x0 + p[:, 0] * size / em - w / 2) / PX, cy - (12 - b[1] + up - p[:, 1] * size / em - h / 2) / PX], 1)
                L.append(q)
            if len(L) > 1 and k == dotted(text) and text == lines[-1][0]:
                m = int(np.argmax([q[:, 1].min() for q in L]))
                dot = (L[m].min(0) + L[m].max(0)) / 2
                L.pop(m)
            few = []
            for q in L:
                far = int(np.hypot(*(q - q[0]).T).argmax())
                r = np.concatenate([_few(q[:far + 1], tol)[:-1], _few(np.concatenate([q[far:], q[:1]]), tol)])
                few.append(r)                            # first point repeated at the end
            out.append(few)
    return out, dot


def firmament(n, seed=5):
    """Places in the night sky for n stars, spread evenly and at different depths."""
    rng = np.random.default_rng(seed)
    x = rng.uniform(-2.5, 2.5, n)
    y = .2 + 4.6 * ((np.arange(n) + rng.random(n)) / n)
    rng.shuffle(y)
    return np.stack([x, y, rng.uniform(-3.0, -.6, n)], 1)


def constellation(s, b0, b1, bank, words, up, gather, hits, trace, star_at, high=2.42):
    """The lights of the tree become the night sky, the sky becomes a constellation, and the constellation becomes the words.

    words: the arguments the letters were made with. up: bar on which the lights leave the tree; gather: bar on which every star
    is in its place. hits: the bar on which each letter lights up; trace: how many beats earlier its outline starts to be drawn.
    star_at: bar on which a shooting star lands and becomes the dot of the j or i in the last line; without one it comes to rest above the words."""
    q = base(s, b0, b1)
    hold(q, "words")
    q.set(HANG=1., OSC=0., LPAT=0, LBR=0., LG=0., SNOW=.18, FLI=.16, REFL=.42, TREEL=.95, STARF=0, CHROMA=0, BLOOM=.55, STRETCH=0, BREATH=0, LIFTC=.03, RIG=0, CROWD=0, GLEAM=0, RIM=.25)
    q.vel(SPIN=0, LPH=.25)
    q.front()
    loops, dot = outlines(words["lines"], words["font"], words.get("track", 0.))
    if dot is None:
        dot = np.array([0., high])
    m = len(loops)
    h = np.array(hits, float) * 4
    assert m == len(h), (m, len(h))
    beat, land_, at0 = q.beat, star_at * 4, b0 * 4
    n = len(beat)

    # Letters: out of sight until their hit; then there at once, a little too big, and settling.
    L = np.zeros((n, m + 1, 4))
    L[..., 3] = 1
    x = beat[:, None] - h[None]
    L[:, :m, 1] = np.where(x < 0, 60., 0.)
    L[:, :m, 3] = 1 + .30 * np.exp(-np.maximum(x, 0) / .16)
    L[:, m, 1] = 60.                                     # the dot is a star instead
    row = np.repeat(np.arange(len(words["lines"])), [len(t[0].replace(" ", "")) for t in words["lines"]])
    after = np.maximum(beat - land_, 0)
    name = row == row.max()
    wave = np.sin(beat[:, None] * PI / 2 - np.arange(m)[None] * .42)
    L[:, :m, 1] += .022 * wave * ease(after / 3)[:, None]
    burst = np.exp(-after / .30) * (beat >= land_)
    L[:, :m, 3] *= 1 + (.10 * burst[:, None] + .05 * q.sn[:, None] * ease(after / 2)[:, None]) * np.where(name, 1., .35)
    q.set(GLEAM=1.1 * ease(after), GLEAMPH=-1.9 + 5.2 * ((after + 1.) % 4) / 2.4, EXPO=1 + .30 * burst)

    # Stars: one for every corner of every letter, and some that stay where they are.
    P = np.concatenate([p[:-1] for few in loops for p in few])
    who = np.concatenate([np.full(sum(len(p) - 1 for p in few), j) for j, few in enumerate(loops)])
    k, extra = len(P), 60
    sky = firmament(k + extra)
    bulbs = bank.P[0][bank.n:bank.n + bank.nb]
    src = bulbs[np.random.default_rng(2).permutation(len(bulbs))[np.arange(k + extra) % len(bulbs)]].astype(float)
    rnd = np.random.default_rng(3).random((k + extra, 5))
    goal = np.concatenate([np.concatenate([P, np.full((k, 1), .05)], 1), sky[k:]])
    warm = np.where(rnd[:, :1] < .30, np.array([[1.25, .95, .45]]), np.where(rnd[:, :1] < .55, np.array([[.55, 1.2, .80]]), np.array([[.85, 1.0, 1.25]])))
    lead = .9 * rnd[:, 1]

    def lights(j):
        b = beat[j]
        a = np.clip((b - up * 4 - .5 * rnd[:, 2]) / 4.2, 0, 1)
        a = 1 - (1 - a) ** 2.4
        pos = src * (1 - a[:, None]) + sky * a[:, None]
        pos[:, 0] += .35 * np.sin(PI * a) * np.sin(6 * rnd[:, 3] + 3 * a)
        g = np.clip((b - (gather * 4 - 1.9 - lead)) / 1.9, 0, 1)
        g = g * g * (3 - 2 * g)
        g[k:] = 0
        pos = pos * (1 - g[:, None]) + goal * g[:, None]
        pos[:, 0] += .22 * np.sin(PI * g) * np.cos(9 * rnd[:, 4])
        tw = .60 + .40 * np.sin(b * (1.6 + 2.2 * rnd[:, 3]) + 40 * rnd[:, 4])
        e, size = (.85 + .75 * rnd[:, 0]) * tw * (1 + .8 * np.exp(-max(b - up * 4, 0) / .8)), 6.5 + 11. * rnd[:, 2] ** 3
        since = b - h[who]
        lit = since >= 0
        e[:k] = np.where(lit, 1.7 * np.exp(-np.maximum(since, 0) / .45), e[:k])
        size[:k] = np.where(lit, 11 * np.exp(-np.maximum(since, 0) / .8) + 4, size[:k] * (1 - .55 * g[:k]))
        # Later on a few corners glint, a different few every beat.
        t = b - math.floor(b)
        pick = _pick(k, math.floor(b))
        if b > h[-1] + 1:
            e[pick] = 1.3 * math.sin(PI * t) ** 2
            size[pick] = 15.
        fade = clip((b - at0) / .3)
        return np.concatenate([pos, size[:, None], (e * fade)[:, None], warm], 1)

    def _pick(k, f):
        return np.array([int(_r(f, a, 7) * k) for a in range(5)])

    # Lines from star to star.
    def threads(j):
        b = beat[j]
        seg, col, wid = [], [], []
        for c, few in enumerate(loops):
            u = (b - (h[c] - trace[c])) / min(trace[c], 1.2)
            if u <= 0 or b > h[c] + 1.4:
                continue
            e = .50 + .60 * math.exp(-max(u - 1, 0) * trace[c] / .5) if b < h[c] else 2.0 * math.exp(-(b - h[c]) / .35)
            if e < .05:
                continue
            tone = np.array([.55, 1.05, .95]) * e
            for p in few:
                d = np.hypot(*np.diff(p, axis=0).T)
                far = min(u, 1.) * d.sum()
                for i in range(len(d)):
                    if far <= 0:
                        break
                    f = min(1., far / max(d[i], 1e-9))
                    z = p[i] + (p[i + 1] - p[i]) * f
                    seg.append((p[i][0], p[i][1], .07, z[0], z[1], .07)); col.append(tone); wid.append(.004)
                    far -= d[i]
        return seg, col, wid

    # The shooting star.
    fall = 2.0                                            # beats in the air
    tip = np.array([1.9, 4.6, -1.2])
    end = np.array([dot[0] - .01, dot[1] + .045, .10])

    def path(v):
        v = np.clip(v, 0, 1)
        w = v ** 1.5
        return tip * (1 - w) + end * w + np.array([0., .55, 0.]) * np.sin(PI * w)

    big_ = .128                                           # its size once it is the dot
    trees = [dict(x=sd * 1.27, z=-.25, size=.31) for sd in (-1, 1)]
    i0 = q.i0

    def fn(i, C):
        j = i - i0
        b = float(beat[j])
        out = dict(letters=L[j], stars=lights(j))
        seg, col, wid = threads(j)
        v = (b - land_ + fall) / fall
        alts, rows = [], [(0., 0., 1, 1., 0)]
        w = (b - at0) / 3.2
        if w < 1:
            d = C.copy()
            for a, x_ in dict(SHA=0, SHB=0, MIX=0, JIT=1.1 * w ** .8, JITPH=b * .3, LIFT=.5 * w ** 1.5, BREATH=.25 * w, SPIN=.6 * w, TREEL=1.0 * (1 - w) ** 1.6, LBR=0, OSC=0, LG=.25 * (1 - w), HANG=0, WRITE=99, STARL=1.3 * (1 - w)).items():
                d[IDX[a]] = x_
            alts.append((d, *[s.T[k_][i] for k_ in ("RAD", "DX", "DY", "ROT")]))
            rows.append((0., 0., 1, 1., 1))
        if v > 0:
            p = path(v)
            sc = big_ * (1 + 1.6 * math.exp(-max(b - land_, 0) / .25) * (v >= 1) + .22 * float(q.sn[j]) * (v >= 1)) if v >= 1 else big_ * (.9 + .8 * v)
            d = C.copy()
            for a, w in dict(SHA=s.ids["star"], SHB=s.ids["star"], MIX=0, SCALE=sc, LIFT=p[1] - 1.15 * sc, MOVEX=p[0], MOVEZ=p[2], SPIN=(b - land_) * 2.2 if v < 1 else .45 * math.sin((b - land_) * PI / 4), ZROT=0,
                             HANG=0, LBR=0, OSC=0, LG=0, WRITE=99, GLEAM=0, TREEL=1.55 + .8 * math.exp(-max(b - land_, 0) / .5) * (v >= 1)).items():
                d[IDX[a]] = w
            alts.append((d, *[s.T[k_][i] for k_ in ("RAD", "DX", "DY", "ROT")]))
            rows.append((0., 0., 3, 1., 1))
            if v < 1.25:                                  # its tail
                for a in range(26):
                    v0, v1 = v - .016 * a, v - .016 * (a + 1)
                    if v1 <= 0 or v0 > 1:
                        continue
                    A, B = path(v0), path(v1)
                    e = 2.2 * (1 - a / 26) ** 1.5
                    seg.append((*A, *B)); col.append((1.2 * e, 1.0 * e, .55 * e)); wid.append(.045 * (1 - a / 28))
        if b >= land_:
            from .comedy import dancer
            g = float(spring(np.array([(b - land_) * .8]), 5, 3.6)[0])
            yaw = float(C[IDX["YAW"]])
            for m_, t in enumerate(trees):
                mv = dict(LIFT=[0.], ROCK=[.07 * math.sin(b * PI / 2 + m_ * PI)], STRETCH=[.06 * float(q.k[j])], BREATH=[.08 * float(q.k[j])], PUMP=[0.])
                a, r, _ = dancer(s, C, yaw, mv, 0, max(t["size"] * g, .01), t["x"], t["z"], m_ + 2, None, 0., None, name="tree")
                d = a[0]
                for k_, w in dict(LBR=1.5, LG=.42, HANG=0., STARL=1.3, OSC=1., TREEL=.95, LPAT=1, GLEAM=0).items():
                    d[IDX[k_]] = w
                alts.append(a); rows.append((r[0], r[1], 3, 1., m_ + 2))
        if seg:
            out["strokes"] = (np.array(seg), np.array(col), np.array(wid))
        if alts:
            out.update(alt=alts, copies=rows)
        return out
    q.extra(fn)
    q.kickback = np.exp(-np.maximum(np.where(x < 0, 99, x).min(1), 0) / .20)
    return q
