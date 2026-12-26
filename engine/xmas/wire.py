"""Flights over the town, half of them in glowing wire, with a wire ball in them: the way the later films see Tórshavn.

    fly(s, b0, b1, eye, wire=...)     one flight; wire says when the coloured town turns into its wire frame
    show(s, b0, b1, draw)             a picture painted by a function of the bar
    moment, taken                     one moment of the town, and the light of it as an array
    canvas, packed, flat, wires, orb  to paint on, and to put things of the world on it
    beats, bars_of, since, dying, notch     which hit was the last one, and how long ago"""
import math

import numpy as np

from . import wire_fx as X
from . import drone as D
from .air import MOOD, QUIET, path, pin
from .demo import KEPT, clear
from .drone import Eye, Sky, View, fr, lin, night, smooth, sound, surge, unit
from .ears import ears
from .flights import at, bang, closer, globe, pumped
from .score import Span, lerp


PI, TAU = math.pi, 2 * math.pi
F, L = D.F, D.lib


GREEN = (.06, .95, .62)
WIRES = (.08, 1., .66)
CY, PK, VI, OR, LI, GO, BL = (.05, .85, 1.), (1., .10, .52), (.50, .16, 1.), (1., .42, .06), (.20, 1., .42), (1., .72, .10), (.10, .30, 1.)


# ==================================================================== tools
def arr(v):
    return np.asarray(v, np.float32)


def beats(b0, b1, step=.25):
    return list(np.arange(b0, b1 - 1e-6, step))


def bars_of(b0, b1, *steps):
    """These sixteenths in every bar from b0 to b1."""
    return [b + v / 16 for b in range(int(b0), int(math.ceil(b1))) for v in steps if b0 - 1e-6 <= b + v / 16 < b1 - 1e-6]


def since(b, hits):
    """Bars since the last of these hits (9 before the first), and its number."""
    j = int(np.searchsorted(hits, b + 1e-6)) - 1
    return (b - hits[j], j) if j >= 0 else (9., -1)


def dying(b, hits, fall=8.):
    """1 on every one of the hits, dying away. fall: per bar."""
    return math.exp(-since(b, hits)[0] * fall)


def notch(b, hits, soft=.035):
    """How many of the hits have been: a whole number that jumps, but softly."""
    a, j = since(b, hits)
    return j + 1 - math.exp(-a / soft) if j >= 0 else 0.


def orb(at_, r, turn=0., done=1., col=WIRES, fat=None, glow=1.6, ways=8, rings=5, fine=28, flat=0., rope=False):
    """The ball in wire (as `globe`), but it may be squeezed where it lands (flat) and hang on nothing."""
    q = globe(at_, r, turn, done, col, r * .036 if fat is None else fat, glow, ways, rings, fine)
    if not len(q):
        return q
    if not rope:
        q = q[:-1]
    if flat:
        q = q.copy()
        for c in (1, 4):
            q[:, c] = at_[1] - r + (q[:, c] - at_[1] + r) * (1 - flat)
        for c, o in ((0, 0), (3, 0), (2, 2), (5, 2)):
            q[:, c] = at_[o] + (q[:, c] - at_[o]) * (1 + flat * .55)
    return q


def burst(c, r, apart, turn=0., n=230, cols=(CY, PK), size=.075, glow=1.25, seed=3, drop=0.):
    """The ball as lamps: together (apart 0) they are the ball, and then they fly. For lamps=."""
    k = np.arange(n) + .5
    y = 1 - 2 * k / n
    a = PI * (1 + 5 ** .5) * k + turn
    d = np.stack([np.sqrt(1 - y * y) * np.cos(a), y, np.sqrt(1 - y * y) * np.sin(a)], 1)
    q = np.random.default_rng(seed).uniform(0, 1, (n, 2))
    p = np.asarray(c, float) + d * (r * (1 + apart * (.25 + 1.5 * q[:, 0])))[:, None]
    p[:, 1] -= drop * (.4 + q[:, 1])
    col = np.asarray(cols, float)[(q[:, 1] * len(cols)).astype(int)]
    return np.concatenate([p, np.full((n, 1), size * r * (1 + .5 * min(1., apart))), col, np.full((n, 1), glow)], 1)


FLAT = lambda b: Eye((0, 0, 80), yaw=0., fov=math.degrees(math.atan(1 / 8)), k=0.)          # half the picture is ten wide, and a ball is round everywhere


def canvas(top=(0, 0, 0), foot=(0, 0, 0)):
    clear(top, foot)
    return F.light(), F.material()


def packed(e):
    t = D.PAGE
    return e.pack(t.w, t.h).astype(np.float32)


def flat(p, e):
    """Places in the world on the picture: x, y, distance (below 0: behind the lens), points of the picture to a metre."""
    t = D.PAGE
    q = (np.asarray(p, float) - e.p) @ e.R.T
    d = np.linalg.norm(q, axis=-1)
    c = e.pack(t.w, t.h)
    den = e.k * d + q[..., 2]
    ok = den > d * .02 + 1e-5
    f = c[12] * (1 + e.k) / np.where(ok, den, 1.)
    return c[14] + q[..., 0] * f, c[15] - q[..., 1] * f, np.where(ok, d, -1.), f


def wires(rows, e, thick=1.6, gain=1., most=6.):
    """Lines in the world (as for lines=) on a painted picture: they get thinner the farther away they are."""
    if not len(rows):
        return
    q = np.asarray(rows, float)
    x0, y0, d0, f0 = flat(q[:, 0:3], e)
    x1, y1, d1, f1 = flat(q[:, 3:6], e)
    ok = (d0 > 0) & (d1 > 0)
    w = np.clip(q[:, 12] * .5 * (f0 + f1), thick, most)
    g = gain * q[:, 13] * np.clip(q[:, 12] * .5 * (f0 + f1) / thick, .35, 1.)
    o = np.stack([x0, y0, x1, y1, w, q[:, 6] * g, q[:, 7] * g, q[:, 8] * g], 1)[ok]
    if len(o):
        X.k_lines(F.light(), F.material(), arr(o), 12)


COOL = (.20, .10, 1.)
NONE = np.zeros((0, 8), np.float32)


def worlds(s, b0, b1, wire):
    """Which of the two worlds one sees at every moment of the scene, and a number for every stretch: a new number is a clean cut."""
    q = Span(s, b0, b1).reset()
    f = wire if callable(wire) else (lambda b, w=bool(wire): w)
    n = np.arange(q.i0, q.i1)
    j = np.minimum(n | 1, s.n - 1)
    w = np.array([bool(f(float(s.beat[k]) / 4)) for k in j])
    no = getattr(s, "scene", 0) + 1 + np.concatenate([[0], np.cumsum(w[1:] != w[:-1])]) if len(w) else np.zeros(0)
    s.scene = int(no[-1]) if len(no) else getattr(s, "scene", 0)
    return q, w, no


def moment(s, b, i, eye, mood="town", place="town", look=None, lines=(), shells=(), lights=(), bend=None, reflect=True, detail=1., sea=0., lamps=None, spec=None, **more):
    """What the drone would see at this moment, as `air` makes it."""
    base = night(s.look, **MOOD[mood])
    k, sn = float(s.K[i]), float(s.S[i])
    o = dict(TIME=float(s.t[i]), BEAT=b * 4, PULSE=k, WIN=base["WIN"] * (.75 + .55 * k), LAMP=base["LAMP"] * (.88 + .30 * sn), AUPH=float(s.t[i]) * .5)
    v = View(place, eye, base.but(**{**o, **(look or {})}), None, shells, lights, lines, bend, sea, reflect, detail, 90000., spec=s.spec[i] if spec is None else spec, globes=lamps)
    v.__dict__.update(more)
    return v


def taken(v):
    """That moment as light, what it is made of, and how far away it is."""
    D.PAGE.use()
    D.go(v.place)
    g = NONE if v.globes is None else np.ascontiguousarray(v.globes, np.float32)
    L.set_globes(g.ctypes.data_as(F.FP), len(g), .0, 14)
    F.shot(v.eye, v.look, v.spec, v.lights, v.shells, v.lines, (), D.PAGE, None, v.reflect, v.sea, v.bend, v.detail, v.far, raw=True)
    return sound(F.light()), F.material(), F.depth()


def fly(s, b0, b1, eye, wire=False, mood="town", place="town", look=None, wlook=None, bangs=(), wbangs=(), ball=None, dots=0., lines=None, wlines=None, lamps=None, bend=None, spec=None, over=None, wover=None, expo=1.8, wexpo=2.2, kick=0., blur=.5, stark=1.45, top=1.1, shine=.35, detail=1., net=(8, 5), tint=(CY, PK), **ctl):
    """One shot of the drone in either of the two worlds. wire: bar -> True where one sees what the machine sees (the same view, a clean cut).
    ball: dict(at=bar -> place, r=bar -> metres, hide=bar -> True, flat=bar -> how flat, spin). lamps: bar, frame -> lamps in the air. spec: bar, frame -> what the houses dance to. wlook, wlines, wbangs, wover: the same for the wire.
    stark: how much colour there is in the colours (nothing stays grey). The rest as in air.air."""
    E = ears(s)
    q, W, no = worlds(s, b0, b1, wire)
    q.set(**{**QUIET, **ctl}, AERIAL=no)
    spb = 4 * s.spb
    sky, wsky = Sky(bangs, spb, s.look.hues), Sky(wbangs, spb, np.array([(.06, 1., .60), (.10, .95, .74), (.16, 1., .42)] * 2, np.float32))
    base = night(s.look, **MOOD[mood]), night(s.look, **MOOD["wire"])
    fn_ = lambda v: v if callable(v) else (lambda b, q=v: q)
    if ball is not None:
        ball = {k: fn_(v) for k, v in ({"spin": .25, "hide": False, "flat": 0., "glow": 1.6, "free": False} | ball).items()}
    dot = dots if callable(dots) else (lambda b, i, d=dots: d * (.35 + .95 * max(E("bass", b), .8 * float(s.S[i]))))
    bar = lambda i: float(s.beat[min(max(i, 0), s.n - 1)]) / 4
    turned = lambda b: TAU * ball["spin"](b) * surge(b, .6)
    cool = arr(COOL)

    def cam(i):
        e = eye(bar(i))
        e.fov = e.fov * (1 + kick * float(s.Kslow[min(max(i, 0), s.n - 1)]))
        return e

    def make(i):
        b, w = bar(i), bool(W[min(max(i - q.i0, 0), len(W) - 1)])
        k, sn = float(s.K[i]), float(s.S[i])
        g = base[w]
        o = dict(TIME=float(s.t[i]), BEAT=b * 4, PULSE=k, WIN=g["WIN"] * (.75 + .55 * k), LAMP=g["LAMP"] * (.88 + .30 * sn), AUPH=float(s.t[i]) * .5)
        shells, lights = (wsky if w else sky)(b, shine)
        rows = [f(b, i) for f in ((wlines if w and wlines else lines),) if f]
        there = ball is not None and not ball["hide"](b)
        if ball is not None:
            p, r = np.asarray(ball["at"](b), float), float(ball["r"](b))
            wired = orb(p, r, turned(b) / TAU, flat=ball["flat"](b), glow=ball["glow"](b), ways=net[0], rings=net[1]) if w and there else None
            free = ball["free"](b)
            if wired is not None and not free:
                rows.append(wired)
            if not w:
                c = np.asarray(tint[int(b * 4) % len(tint)], float)
                lights = [[*p, *(c * .55 * shine * (.7 + 1.2 * E("bass", b))), r * 2.2, 0]] + lights[:9]
                o.update(DOTX=p[0], DOTY=p[1], DOTZ=p[2], DOTPH=turned(b) / TAU, DOTN=15., DOTR=max(140., r * 7), DOTS=dot(b, i))
        f = wlook if w else look
        if f is not None:
            o.update(f(b, i))
        L.dot_colours(F.fp(np.asarray([tint[v % len(tint)] for v in range(6)], np.float32)), 6)
        bd = None if bend is None else bend(b)
        after = wover if w else over

        def finish():
            if not w and stark:
                X.k_vivid(F.light(), stark, cool, top)
            if ball is not None and wired is not None and free:
                e = cam(i)
                x, y, _, f = flat(p[None], e)
                X.k_dots(F.light(), F.material(), arr([[x[0], y[0], r * f[0] * .98, .0, .05, .035]]), 0., 11)
                wires(wired, e, 2.4)
            if after:
                after(b, i)
        v = View(place, cam(i), g.but(**o), None if w or not blur else cam(max(i - 2, q.i0)), shells, lights, np.concatenate(rows) if rows else (), bd, 0., bd is None or bd[0] < .5, detail, 90000., None, finish, wexpo if w else expo, blur, s.spec[i] if spec is None else spec(b, i), None if lamps is None else lamps(b, i))
        if there and not w:
            v.nearer = float(np.linalg.norm(p - v.eye.p))
        return v

    def fn(i, C):
        j = min(i | 1, s.n - 1)
        k = min(j - q.i0, len(W) - 1)
        o = dict(world=((int(no[k]), i >> 1), lambda: make(j)))
        b = bar(i)
        if ball is None or W[k] or ball["hide"](b) or not pin(C, cam(i), np.asarray(ball["at"](b), float), float(ball["r"](b)), turned(b)):
            o["copies"] = []
        return o
    return q.extra(fn)


def show(s, b0, b1, draw, cam=None, ball=None, r=1., hide=None, spin_=.25, expo=1., cut=None, **ctl):
    """An effect that fills the picture, and the ball in it if there is one. draw: bar, frame. cam: bar -> Eye; ball: bar -> place; r: metres (or bar -> metres). cut: bar -> True, False: where it changes there is a clean cut."""
    q, W, no = worlds(s, b0, b1, cut or False)
    q.set(**{**QUIET, **ctl}, AERIAL=no)
    rad = r if callable(r) else (lambda b: r)

    def fn(i, C):
        j = min(i | 1, s.n - 1)
        k = min(j - q.i0, len(W) - 1)
        o = dict(world=((int(no[k]), i >> 1), lambda: View(None, draw=lambda: draw(float(s.beat[j]) / 4, j), expo=expo(float(s.beat[j]) / 4) if callable(expo) else expo)))
        b = float(s.beat[i]) / 4
        if ball is None or (hide and hide(b)) or not pin(C, cam(b), ball(b), rad(b), TAU * spin_ * surge(b, .6)):
            o["copies"] = []
        return o
    return q.extra(fn)


def grown(g):
    """What the houses have to be told to be g times as high as they are (look key EQ=1). g: 26 numbers, one for every kind of house."""
    o = np.zeros(32, np.float32)
    o[:26] = (np.asarray(g) - .65) / 3.2
    return o


def stretched(b, hits, much=1.6, fall=9., rest=.25, some=2):
    """On every hit the houses shoot up and sink back; every other one more than its neighbours (rest: what those do). For spec=, with EQ=1 in the look."""
    a, j = since(b, hits)
    k = np.arange(26)
    w = np.where((k * 7 + j) % some == 0, 1., rest)
    return grown(1 + much * w * (1 - math.exp(-a * 70)) * math.exp(-a * fall) * (j >= 0))


# what runs outwards from where something hit
def ring(b, hits, spot, col=WIRES, power=1.2, speed=420., width=9., fall=4.):
    """A ring of light over town and water, new on every hit. For look=."""
    a, _ = since(b, hits)
    return dict(SHA=power * math.exp(-a * fall) if a < 2 else 0., SHR=4 + speed * a, SHW=width * (1 + 3 * a), SX=spot[0], SZ=spot[2], SH=tuple(col))


def raining(s, col=(.02, .62, .36), head=(.45, 1., .70), gain=.8, speed=22., dens=.6, tail=16., cw=12, ch=20, front=False, stop=None, t=None):
    """For over=: the rain of signs, behind what stands there (or in front of it)."""
    c, h = arr(col), arr(head)

    def over(b, i):
        X.k_rain(F.light(), F.material(), float(s.t[i]) if t is None else t(b, i), c, h, gain if not callable(gain) else gain(b), speed, cw, ch, dens, tail, 1. if front else 0., 0. if stop is None else stop(b))
    return over


# ==================================================================== 55-56: the machine is switched on. A thin tone ticks, and on every tick a piece of the ball is drawn
SPOT = np.array([37., 0., 77.])                                   # the water in front of the old houses: here the ball comes down


# ==================================================================== 57.86-60: "no one in the WORLD": word by word we rise, and the streets close to a globe
def s_world(s, b0, b1):
    E = ears(s)
    say = [57.86, 58.03, 58.18, 58.30, 58.38, 58.50, 59.63, 59.72, 59.88, 59.97]
    size = [3.4, 2.4, 1.7, 1.2, .82, .60, .43, .52, .70, 1.05, 2.2]
    H = bars_of(b0, b1, 0, 3, 6, 9, 12, 14)
    clap = beats(58, b1)
    tex = [None]

    def R(b):
        n = notch(b, say, .028)
        k = min(int(n), len(size) - 2)
        return size[k] * (size[k + 1] / size[k]) ** (n - k)

    def draw(b, i):
        if tex[0] is None:
            tex[0] = streets(s, True)
        a, m = canvas((0., .012, .008), (0., .006, .004))
        t = TAU * (.055 * notch(b, H, .03) + .02 * (b - b0))
        q = .75 * smooth(lin(b, 58.3, 58.9))
        c, sn, cq, sq = math.cos(t), math.sin(t), math.cos(q), math.sin(q)
        M = arr(np.array([[c, -sn, 0], [sn, c, 0], [0, 0, 1]]) @ np.array([[1, 0, 0], [0, cq, -sq], [0, sq, cq]]))
        r = R(b)
        g, _ = since(b, H)
        v = E("voice", b)
        X.k_globe(a, m, tex[0], .5, .49, r * (1 + .05 * dying(b, clap, 12.)), M, lerp(250., 340., smooth(lin(b, 57.9, 58.5))), 2.0 + 1.2 * dying(b, H, 12.), .40, arr(GREEN) * (.55 + .5 * dying(b, clap, 10.)), .22 + .75 * v, arr((0, .030, .020)), 12, 1500. * g, 40., 1.2 * math.exp(-g * 7.))
    return show(s, b0, b1, draw, expo=1.15)


def charted(look, name, half=900., n=1024, gain=1.):
    """The town from straight above, as `chart`, in more than one light."""
    key = (name, half, n)
    if key not in KEPT:
        t = F.Type(12, 20)
        t.w = t.h = n
        t.use()
        D.go("town")
        h = half / math.tan(math.radians(8))
        L.set_globes(F.fp(np.zeros(8, np.float32)), 0, 0., 14)                # the map is painted once and kept: no lamps of the scene before in it
        a = F.shot(Eye((0., h, -60.), pitch=-PI / 2 + 1e-4, yaw=0., fov=8., k=0.), look, typ=t, raw=True, detail=2., reflect=False, far_=90000.)
        KEPT[key] = np.minimum(a.copy() * gain, 3.).astype(np.float32)
        F.Type.now = None                                    # the page has to be laid out anew
        D.PAGE.use()
    return KEPT[key]


def streets(s, green=False):
    """The lit streets of the town from straight above; green: as the machine sees them, a circuit."""
    tex = charted(night(s.look, **{**MOOD["map"], "LAMP": 6., "CALM": 1.2}), "map")
    if not green:
        return tex
    if "circuit" not in KEPT:
        l = np.maximum(tex[..., 0], tex[..., 1]) - .55 * tex[..., 2]
        KEPT["circuit"] = (np.clip(l, 0, 3)[..., None] * np.array([.06, .95, .62])).astype(np.float32)
    return KEPT["circuit"]


# ==================================================================== 66-68: a gate of light on every kick, and behind every gate is the other world
def s_gates(s, b0, b1, P, r=3.6, first=0, seen=5, mood="town", look=None, wlook=None, lead=.15, fov=50., k=.75, roll=None, cols=(PK, CY, GO, VI), lw=.035, bend=None, shells=None, expo=2.2, stark=1.45, warp=None, over=None, spec=None, last=99., **ctl):
    """P: the way (drone.Drone). first: 0 it starts in wire, 1 in colour. warp: bar -> the bar at which one would be there at an even speed; without it, it is the bass that draws us through."""
    E = ears(s)
    every = .25
    f = lambda u: .45 * u + .55 * u ** 2.3
    warp = warp or (lambda b: math.floor(b * 4 + 1e-6) / 4 + .25 * f(fr(b * 4 + 1e-6)))
    g = np.arange(b0 + every, min(b1 + every * (seen + 1), last + 1e-6), every)
    way = lambda b: unit(P.p(b + .02) - P.p(b - .02))
    rows = np.array([[*P.p(v), *way(v), r(v) if callable(r) else r] for v in g])
    pal, cool = arr(cols), arr(COOL)

    def eye(b):
        q = warp(b)
        m = np.mean([P.p(q + v + lead) for v in np.linspace(-.04, .04, 5)], axis=0)
        return Eye(P.p(q), to=m, fov=fov * (1 - .06 * dying(b, g, 16.)), k=k, roll=0. if roll is None else roll(b))

    def draw(b, i):
        e = eye(b)
        o = dict(bend=None if bend is None else bend(b), spec=None if spec is None else spec(b, i))
        o["reflect"] = o["bend"] is None or o["bend"][0] < .5
        sh, li = shells(b) if shells else ((), ())
        a, m, z = taken(moment(s, b, i, e, mood, look=look(b, i) if look else None, shells=sh, lights=li, **o))
        X.k_vivid(a, stark, cool, 1.)
        a2, m2 = a * (1.8 / expo), m.copy()
        a, m, z = taken(moment(s, b, i, e, "wire", look=wlook(b, i) if wlook else dict(WTH=2., WIN=3.), **o))
        if over:
            over(b, i, e)
        q = np.nonzero((g > b + 1e-4) & (g < b + every * (seen + .5)))[0]
        n = int(np.sum(g <= b + 1e-4)) + first
        if len(q):
            X.k_gates(a, m, z, a2, m2, packed(e), arr(rows[q]), arr(np.roll(pal, -(int(q[0]) % len(pal)), axis=0)), n & 1, float(s.t[i]) * 16, lw, 1.3 + 1.3 * E("bass", b))
        elif n & 1:
            a[:], m[:] = a2, m2
    return show(s, b0, b1, draw, expo=expo, **ctl)


# ==================================================================== 80-87: the second drop. Every kick folds the town a bit further, until it is a ring round us; the beep at the beginning of the bar shows the machine; and the voice blows the ball apart
KICKS2 = (0, 2, 4, 5, 7, 8, 10, 11, 12)
