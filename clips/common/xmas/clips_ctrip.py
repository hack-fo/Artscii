""""Fuck My Computer" without words: inside the machine (trip). Every sound has something in the picture that does it: the ball is the drums and the bass, the houses are the notes, the windows are the voice."""
import ctypes as ct
import math

import numpy as np

from . import ctrip_fx as X
from . import drone as D
from . import looks
from .air import CHURCH, MOOD, QUIET, orbit, path, pin, planet
from .ctl import IDX
from .demo import KEPT, bars, clear, coppers, spin, vivid
from .drone import Eye, Sky, View, fr, lin, night, smooth, surge, unit
from .ears import ears
from .flights import at, bang, closer, globe, pumped
from .score import Span, ease_out, lerp

PI, TAU = math.pi, 2 * math.pi
F, L = D.F, D.lib
L.demo_polys.argtypes = [F.FP, ct.c_int]

__all__ = ["computer_trip", "computer_loop"]

GREEN = (.06, .95, .62)
WIRES = (.08, 1., .66)
CY, PK, VI, OR, LI, GO, BL = (.05, .85, 1.), (1., .10, .52), (.50, .16, 1.), (1., .42, .06), (.20, 1., .42), (1., .72, .10), (.10, .30, 1.)


def machine():
    """Black and the green of an old tube; and when the colours come on, every one of them is a colour."""
    look, pal, extra, *rest = looks.cyber()
    look.hues = np.array([(.10, .85, 1.), (1., .12, .56), (.58, .24, 1.), (.28, 1., .46), (1., .48, .10), (.10, .42, 1.), (1., .76, .20)], np.float32)
    return look, pal, extra, *rest


looks.WORLDS[("computer", "trip")] = machine


def sound(a):
    """Once in a while one point of the wire is not a number; the glow would make a white block of it."""
    if not np.isfinite(a).all():
        np.nan_to_num(a, copy=False, nan=0., posinf=4., neginf=0.)
    return a


def _light(v, rgb, mat, hide=None, light=getattr(D.light, "whole", D.light)):
    """What hid the ball in the last flight must not hide it in a painted scene (drone.light leaves the old mask there)."""
    after = v.over
    v.over = lambda: (sound(F.light()), after and after())
    light(v, rgb, mat, hide)
    if hide is not None and v.draw is not None:
        hide[:] = 0
        if getattr(v, "nearer", 0):
            D.before(F.depth(), np.float32(v.nearer), hide)


_light.whole = getattr(D.light, "whole", D.light)
D.light = _light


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


def hammer(hits, high, grip=.40, grow=.8, wait=.25):
    """The ball as a hammer: at the bottom on every one of these hits (bars); then it is torn up, hangs, and comes down with all its weight. high: metres when there is a beat between two hits."""
    h = np.asarray(hits, float)

    def f(b):
        j = int(np.searchsorted(h, b + 1e-6)) - 1
        if j < 0:
            T, u, up = wait, max(0., 1 - (h[0] - b) / wait), 1.
        else:
            T = h[j + 1] - h[j] if j + 1 < len(h) else .25
            u = min(1., (b - h[j]) / T)
            up = 1 - (1 - min(1., u / (1 - grip))) ** 2.4
            if j + 1 >= len(h):
                return high * up
        down = 1 - max(0., (u - (1 - grip)) / grip) ** 2.6
        return high * min(1.3, T / .25) ** grow * up * down
    return f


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


def leap(b, hits, spot, high=15., speed=300., width=24., fall=3., on=None):
    """Every house the ring reaches jumps. For bend=; on: the fourteen numbers of a bend that is there already."""
    a, _ = since(b, hits)
    o = list(on or (0., spot[0], spot[2], 0., -1., 0., 1e9, 4.2, 0., 0., 40., 0., .02, 0.))
    o[8], o[9], o[10] = (high * math.exp(-a * fall) if a < 2 else 0.), 6 + speed * a, width
    return tuple(o)


def raining(s, col=(.02, .62, .36), head=(.45, 1., .70), gain=.8, speed=22., dens=.6, tail=16., cw=12, ch=20, front=False, stop=None, t=None):
    """For over=: the rain of signs, behind what stands there (or in front of it)."""
    c, h = arr(col), arr(head)

    def over(b, i):
        X.k_rain(F.light(), F.material(), float(s.t[i]) if t is None else t(b, i), c, h, gain if not callable(gain) else gain(b), speed, cw, ch, dens, tail, 1. if front else 0., 0. if stop is None else stop(b))
    return over


def dyed(s, eye, pal=(CY, BL, VI, PK, VI, BL), scale=.022, speed=5., gain=1.5, sky=.6):
    """For wover=: the lines of the wire take their colours from a plasma that flows over the town."""
    q = arr(pal)

    def over(b, i):
        X.k_dye(F.light(), F.material(), F.depth(), packed(eye(b)), q, scale, surge(b, .9) * speed, gain, sky, -1., 1., 0., 0.)
    return over


# ==================================================================== 55-56: the machine is switched on. A thin tone ticks, and on every tick a piece of the ball is drawn
SPOT = np.array([37., 0., 77.])                                   # the water in front of the old houses: here the ball comes down
R0 = 6.5


def hung(b, t):
    """Where the ball hangs before it falls, and falls: it is down at bar t."""
    u = lin(b, t - .085, t) ** 2.
    top, foot = SPOT + (0, 24., -2.), SPOT + (0, R0, 0)
    return top + (foot - top) * u + np.array([0, .3 * math.sin(b * 9.), 0]) * (1 - u)


def shore(b0, b1, a=(.0, -.12), r=(24., 27.), y=(7., 10.), aim=(40., 9., 70.), fov=(46., 48.)):
    """Low over the water, the ball in front, and behind it the old houses."""
    return orbit(b0, b1, aim, r, y, *a, fov=fov, k=.7)


def watched(b, t):
    """The lens goes down with it, and opens."""
    e = shore(t, t + 1.86)(t)
    u = lin(b, t - .085, t) ** 1.2
    return Eye(e.p, to=hung(b, t) * (1 - u) + np.array([40., 9., 70.]) * u, fov=lerp(25., 46., u ** 2), k=.7)


def s_ticks(s, b0, b1):
    E = ears(s)
    tick = at(55, 0, 2, 4, 6, 8, 10)
    says = [55.625, 55.735, 55.85]
    order = [(1, 2), (0, 0), (0, 4), (1, 1), (1, 3), (0, 2), (0, 6), (1, 0), (1, 4), (0, 1), (0, 5), (0, 3), (0, 7)]        # parallels (1) and meridians (0), one after the other
    drawn = [1, 3, 5, 7, 9, 13]

    def draw(b, i):
        canvas((0., .010, .007), (0., .004, .003))
        e = watched(b, 56.)
        v = E("voice", b) if b > 55.6 else 0.
        a, j = since(b, tick)
        r = R0 * (1 + .14 * v + .14 * dying(b, says, 14.) + .05 * math.exp(-a * 20))
        n = drawn[min(j, 5)] if j >= 0 else 0
        new = drawn[min(j - 1, 5)] if j > 0 else 0
        whole = orb(hung(b, 56.), r, .05 * (b - 55) + .02 * notch(b, tick), glow=1.)
        m = 56                                               # pieces to a line
        for k, (kind, no) in enumerate(order[:n]):
            c = (8 + no if kind else no) * m
            hot = 2.6 * math.exp(-a * 22) if k >= new else 0.
            q = whole[c:c + m].copy()
            if k >= new and j < 6:                           # it runs round while it is drawn
                q = q[:max(2, int(m * min(1., a / .055)))]
            wires(q, e, 3., 1. + hot + 1.1 * v)
    show(s, b0, b1, draw, expo=1.5)


# ==================================================================== 56-57.86: it hits, and there is a town. Chords, struck six times a bar: the ball strikes them, and the houses jump
def s_struck(s, b0, b1):
    E = ears(s)
    H = bars_of(b0, b1, 0, 3, 6, 9, 12, 14)
    up = hammer(H, 17., grip=.45)
    clap = beats(b0 + .25, b1)
    return fly(s, b0, b1, pumped(shore(56, 57.86, r=(25., 21.)), closer(s, H, .05, .09)), wire=True, ball=dict(at=lambda b: SPOT + (0, R0 + up(b), 0), r=R0, flat=lambda b: .30 * dying(b, H, 45.), glow=lambda b: 1.5 + 1.6 * dying(b, H, 14.)),
               spec=lambda b, i: stretched(b, H, 2.6, 7.),
               wbangs=[(56.0, (37, 24, 30), "chrys", 46, (0, 1), dict(n=200, power=2.0, rise=False)), (56.0, (4, 30, 6), "peony", 34, (1, 2), dict(n=120, power=1.6, rise=False)), (56.03, (78, 34, 10), "peony", 34, (2, 0), dict(n=120, power=1.6, rise=False))],
               wlook=lambda b, i: dict(EQ=1., WX=SPOT[0], WZ=SPOT[2], WTH=2.2, WFAR=.34, WIN=8. * E("voice", b) + 1.5 * dying(b, clap, 14.), WBAND=2 + 560 * max(0., b - 56) ** 1.15, RISE=max(.002, 1.25 * lin(b, 56.03, 56.3))) | ring(b, H, SPOT, (.05, .75, .48), .8, 260., 4., 3.))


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
        D.lib.set_globes(F.fp(np.zeros(8, np.float32)), 0, 0., 14)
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


# ==================================================================== 60-63.63: toms; then her name, called on every beat and higher every time: the houses grow, floor by floor, and the ball climbs them
CALLS = beats(61, 63.1) + [63.16, 63.28, 63.41]
LANE = [(20.5, 7.9), (20.1, .9), (20.3, -5.9), (20.4, -12.7), (19.4, -20.1), (17.5, -26.8), (14.7, -33.4), (11.6, -39.7), (8.4, -46.), (6.5, -53.), (7.6, -59.6), (13.2, -66.6), (19.8, -72.8)]       # the middle of the old street, from the south to the north


def lane():
    """The middle of the old street: metres from its south end -> place."""
    P = np.array(LANE)
    d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    x, z = D.Spline(d, P[:, 0]), D.Spline(d, P[:, 1])
    return lambda q: np.array([float(x(q)[0]), 0., float(z(q)[0])])
HOUSES5 = 5
ONES = np.ones(16, np.float32)


def s_stairs(s, b0, b1):
    E = ears(s)
    n, W_, H_ = HOUSES5, D.PAGE.w, D.PAGE.h
    toms = at(60, 0, 3, 6, 8, 10, 11, 12, 14)
    T = np.array(toms + CALLS)
    who = [2, 0, 3, 1, 4, 3, 1, 0] + [1, 2, 3, 4, 3, 2, 1, 0, 1, 2, 3, 4]
    fl, low = .082 * H_, 4.0
    roof, half = W_ / n * .44 * .95, .5 * W_ / n
    eighth = beats(60, b1, .125)

    def levels(b, last=99):
        """How many floors every house has at bar b (last: only as many of the landings count)."""
        o = np.full(n, low)
        for k, t in enumerate(T[:last]):
            a = b - t
            if a < 0:
                break
            j, c = who[k], k - len(toms) + 1
            if c <= 0:                                       # a tom: it dips under the ball, leaps up and comes back
                o[j] += 1.9 * (1 - math.exp(-a * 45)) * math.exp(-a * 7) - .5 * math.exp(-a * 60)
            else:                                            # a call: it stays up, higher than all before
                goal = 4.6 + 1.05 * c
                e = 1 - math.exp(-a * 26) * math.cos(a * 34)
                o = np.where(np.arange(n) == j, o + (goal - o) * e, np.maximum(o, o + (np.maximum(o, goal - 3.4) - o) * min(1., a * 6)))
        return o

    def top_(b):                                             # the roof ridge the lens follows
        c = notch(b, CALLS, .10)
        return 1.05 * c - .3 if c > 0 else 0.
    look_ = lambda b: float(np.mean([top_(b + v) for v in (-.10, -.05, 0., .05)]))
    size = lambda b: lerp(1., .60, smooth(lin(b, 61., 63.5)))

    def ball(b):
        k = int(np.searchsorted(T, b + 1e-6)) - 1
        t0, t1 = T[k], T[k + 1] if k + 1 < len(T) else 63.75
        u = (b - t0) / (t1 - t0)
        j0, j1 = who[k], who[(k + 1) % len(who)] if k + 1 < len(T) else who[k]
        y0, y1 = levels(b)[j0], levels(t1 - 1e-4, k + 1)[j1] if k + 1 < len(T) else levels(b)[j0]
        jump = 2.5 * min(1., (t1 - t0) / .25) ** 1.2 if k + 1 < len(T) else 2.
        return (j0 + (j1 - j0) * u - (n - 1) / 2) * W_ / n, y0 * (1 - u) + y1 * u + jump * 4 * u * (1 - u if k + 1 < len(T) else 1 - .5 * u)

    def draw(b, i):
        a, m = canvas((0., .012, .008), (0., .006, .004))
        z, up = size(b), look_(b)
        shake = 6. * lin(b, 63., 63.6) * math.sin(b * 16 * TAU)
        foot = .43 * H_ + (4.6 * fl + roof) * z + up * fl * z
        wide = W_ / n * z
        for q in range(-9, 10):                              # the sky is ruled, so that one sees it go by
            X.k_lines(a, m, arr([[W_ * (.5 + q / 9 * .62), 0, W_ * (.5 + q / 9 * .62), H_, 1.6, 0, .17, .11]]), 12)
        for q in range(-2, 14):
            y = (q * H_ / 9 + up * fl * z * .5) % (H_ * 16 / 9) - H_ / 9
            X.k_lines(a, m, arr([[0, y, W_, y, 1.6, 0, .17, .11]]), 12)
        l = levels(b)
        hot = dying(b, eighth, 12.) * (.5 if b < 61 else 1.)
        X.k_meter(a, m, wide, foot / H_, arr(l), fl * z, arr(WIRES), 3.2, arr([(0, 0, 0)]), arr([(.05, .85, .52)] * 2), 1.25, .55 + .75 * hot + 1.5 * E("voice", b), b * 4, foot / H_ + .012, .55, b * 30, 0., shake, ONES)
        x, y = ball(b)
        r = .105 * W_
        px, py = W_ * .5 + x * z + shake, foot - (max(1.35, y) * fl + roof) * z - r
        flatter = .30 * dying(b, T, 50.)
        e = FLAT(b)
        p = np.array([(px / W_ - .5) * 20, (.5 - py / H_) * 20 * H_ / W_, 0])
        X.k_dots(a, m, arr([[px, py, r * .97, 0., .04, .028]]), 0., 11)
        wires(orb(p, r / W_ * 20, .5 * b, glow=1.6 + 1.5 * dying(b, T, 14.), flat=flatter), e, 2.6)
    return show(s, b0, b1, draw, expo=1.2)


def _hash(a, b):
    v = math.sin(a * 12.9898 + b * 78.233) * 43758.5453
    return v - math.floor(v)


# ==================================================================== 63.63-64: nothing but the voice, and the ball hangs in the dark as it did at the beginning
def s_breath(s, b0, b1):
    E = ears(s)
    says = [63.625, 63.745, 63.86]

    def draw(b, i):
        canvas((0., .010, .007), (0., .004, .003))
        v = E("voice", b)
        wires(orb(hung(b, 64.), R0 * (1 + .14 * v + .14 * dying(b, says, 14.)), .1 * (b - 63), glow=1.), watched(b, 64.), 3., 1. + 1.4 * v)
    return show(s, b0, b1, draw, expo=1.5)


# ==================================================================== 64-66: the drop. The same place, and the colours come out of the ring
def chops(b, b0=64, b1=71):
    """"I" and "wanna", twice a bar."""
    return dying(b, bars_of(b0, b1, 2, 5, 10, 13), 13.)


def s_drop(s, b0, b1):
    E = ears(s)
    K = beats(b0, b1)
    up = hammer(K, 24., grip=.42)
    hue = (np.array(CY), np.array(PK)) * 3
    clap = [65.25, 65.75]
    out = [(64 + v, p, k, z, c, dict(n=240, power=3., rise=False, seed=4 + int(v * 8))) for v, p, k, z, c in ((.25, (-8, 62, 10), "peony", 46, (1, 1)), (.75, (76, 66, 0), "chrys", 50, (0, 0)), (1.25, (30, 72, -6), "ring", 50, (1, 1)), (1.75, (100, 60, 20), "peony", 50, (0, 0)))]
    r = lambda b: R0 * (1 + .45 * E("bass", b))
    low, high_ = shore(64, 66, (0., -.10), (23., 23.), (6.5, 6.5)), shore(64, 66, (0., -.16), (23., 40.), (6.5, 34.), aim=(40., 7., 64.), fov=(46., 46.))

    def eye(b):                                              # one bar down at the water, then up and round
        a, c, u = low(b), high_(b), smooth(lin(b, 64.9, 65.9))
        e = Eye(a.p * (1 - u) + c.p * u, to=np.array([40., 9., 70.]) * (1 - u) + np.array([40., 7., 64.]) * u, fov=46., k=.7)
        return e
    fly(s, b0, b1, pumped(eye, closer(s, K, .07, .10)), wire=lambda b: any(c <= b < c + .125 for c in clap), mood="disco", ball=dict(at=lambda b: SPOT + (0, r(b) + up(b), 0), r=r), dots=lambda b, i: .6 + 2.4 * E("bass", b), bangs=out,
        spec=lambda b, i: stretched(b, K, 3.0, 5.5),
        look=lambda b, i: dict(EQ=1., LAMP=3.4, WIN=5. + 9. * chops(b)) | ring(b, K, SPOT, hue[int(b * 4) % 6] * .8, .95, 260., 5., 3.6) | (dict(WIRE=1., WI=WIRES, WTH=2.2, WFAR=.34, WBAND=-1., WX=SPOT[0], WZ=SPOT[2], WRAD=2 + 800 * max(0., b - 64) ** 1.3) if b < 64.6 else {}),
        wlook=lambda b, i: dict(EQ=1., WX=SPOT[0], WZ=SPOT[2], WTH=2.2, WBAND=3000., WIN=4.) | ring(b, K, SPOT, (.05, .9, .6), 1.2, 260., 5., 3.))
    bang(s, b0)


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


def siren(b, t=67.4):
    """Up, down, up."""
    x = np.array([0., .10, .25, .41, .60]) + t
    return float(np.interp(b, x, [0., .10, 1., .05, 1.15]))


def s_race(s, b0, b1):
    keys = [(-.3, (6.5, 7.6, -58)), (0, (7.8, 7.4, -47)), (.25, (13., 7.2, -36.5)), (.5, (17.6, 7.2, -26)), (.75, (20., 7.2, -15.5)), (1., (20.3, 7.4, -5)), (1.25, (20.2, 9., 6)), (1.42, (20.3, 17., 16)), (1.55, (22., 32., 27)), (1.66, (25, 42., 38)), (1.80, (29, 20., 60)), (2., (34, 44., 92)), (2.25, (36, 58., 124)), (2.6, (38, 62., 170))]
    P = path(s, b0, keys, bank=0.)
    return s_gates(s, b0, b1, P, r=lambda b: 3.6 + 4.4 * smooth(lin(b, b0 + 1.2, b0 + 1.6)), look=lambda b, i: dict(WIN=3.6 + 7. * chops(b), LAMP=1.1), wlook=lambda b, i: dict(WTH=2., WIN=2. + 6. * chops(b)))


# ==================================================================== 68-71: the ball in the middle swells with the bass, and on every kick the whole town jumps round it
COTTAGES = [(.85, .05, .04), (.95, .50, .04), (.06, .16, .62), (.95, .10, .42), (.05, .55, .60), (.42, .10, .80)]
WINDOWS = [(1., .74, .22), (1., .74, .22), (1., .30, .65), (.25, .95, 1.), (1., .55, .12)]


def s_wheel(s, b0, b1):
    E = ears(s)
    cols, lamps, hue = arr(COTTAGES), arr(WINDOWS), vivid(s)
    K = beats(b0, b1)
    n, n2 = 9, 15
    drop = lambda b: 1.15 * lin(b, 70.75, 71.) ** 1.7
    ball = lambda b: .150 + .085 * E("bass", b)

    def draw(b, i):
        a, m = canvas()
        y = .5 + drop(b)
        bass = E("bass", b)
        X.k_rays(a, m, .5, y, .5 / 14 * notch(b, K, .04) + .01 * b, 14, arr([np.asarray((VI, BL, VI)[min(2, max(0, int(b - 68)))]) * (.10 + .42 * bass) * g for g in (1., .35)]), .10, b * 2)
        at_, j = since(b, K)
        push = (1 - math.exp(-at_ * 80)) * math.exp(-at_ * 9.)
        two = smooth(lin(b, 68.97, 69.06))
        lit = 1.5 + 2.6 * chops(b)
        if two > 0:
            hop2 = arr([.9 * push * (1. if (q + j) % 2 else .3) for q in range(n2)])
            X.k_wheel(a, m, .5, y, lerp(.95, .53, two), n2, -notch(b, K, .04) / n2, 1.15 + .3 * push, cols, lamps, .62, b * 4, lit * .8, hop2, arr((.0, .0, .02)), arr((0, 0, 0)))
            X.k_disc(a, m, .5, y, lerp(.95, .53, two) - .004, arr((.004, .0, .02)), arr([np.asarray((VI, BL, VI)[min(2, max(0, int(b - 68)))]) * (.08 + .30 * bass) * g for g in (1., .35)]), 18, .5 / 18 * notch(b, K, .04))
        hop = arr([1.0 * push * (1. if (q + j) % 2 else .25) for q in range(n)])
        X.k_wheel(a, m, .5, y, .245, n, notch(b, K, .04) / n, 1.05 + .55 * push, cols, lamps, 1.15, b * 4, lit, hop, arr((.0, .0, .02)), arr((0, 0, 0)))
        if snap(b):
            X.k_mono(a, m, arr(WIRES), 1.15)
            wires(orb((0., -drop(b) * 35.5, 0.), ball(b) * 20, .3 * b, glow=1.7), FLAT(b), 2.6)
    clap = [69.75, 70.25]
    snap = lambda b: any(c <= b < c + .125 for c in clap)
    return show(s, b0, b1, draw, FLAT, lambda b: np.array([0., -drop(b) * 35.5, 0.]), lambda b: ball(b) * 20, hide=snap, cut=snap, expo=1.)


# ==================================================================== 71-72: four stabs, four places; between the second and the third there is no sound at all
def s_stabs(s, b0):
    way = lane()
    c = CHURCH
    eyes = [(shore(b0, b0 + .25, (-.20, -.15), (22., 19.), (3., 4.), aim=(44., 14., 66.), fov=(48., 48.)), dict(at=(40., 15., 70.), r=7.), dict(EQ=1.)),
            (orbit(b0 + .25, b0 + .5, c, (31., 27.), (17., 19.), .02, .06, fov=(46., 46.), aim=9., k=.8), dict(at=(c[0] + 6, 58., c[2] - 6), r=11.), dict(FLOOD=.32, LAMP=1.8)),
            (lambda b: Eye(way(8) + (0, 5.2, 0), to=way(22) + (0, 7.6 - 6 * (b - b0 - .5), 0), fov=52., k=.7), dict(at=way(19.5) + (0, 8.6, 0), r=4.4), dict(LAMP=.7)),
            (lambda b: Eye((26, 84 - 30 * notch(b, [b0 + .75, b0 + .875], .02), 66), to=(26, 0, 52), fov=50.), dict(at=(26., 10., 52.), r=10.), {})]
    for j, (e, q, l) in enumerate(eyes):
        a = b0 + j / 4
        z = a + .25 if j != 1 else a + .14
        fly(s, a, z, pumped(e, closer(s, [a, a + .125], .10, .08)), wire=lambda b, a=a: b >= a + .125 and a != b0 + .25, mood="disco", ball=q, dots=2.6, spec=lambda b, i, a=a: stretched(b, [a], 2.6, 7.),
            look=lambda b, i, l=l: dict(WIN=7., LAMP=3.6) | l, wlook=lambda b, i, l=l: dict(WTH=2.2, WBAND=3000., WIN=4., EQ=l.get("EQ", 0.)))
        bang(s, a, .6)
    show(s, b0 + .39, b0 + .5, lambda b, i: canvas())


# ==================================================================== 72, 74, 76: the bass plays five notes, and there are five houses
FLOORS = (2.6, 4.7, 5.9, 3.7, 6.7, 3.3)                          # from where the first note slides up; then how high each of the five is


def s_riff(s, b0, way=1, second=False, back=True):
    E = ears(s)
    b1 = b0 + 1
    n, W_, H_ = HOUSES5, D.PAGE.w, D.PAGE.h
    N = np.array(at(b0, 2, 6, 7, 10, 14))
    K = at(b0, 0, 2, 4, 8, 12)
    hue = vivid(s)
    cols, lamps = arr(COTTAGES), arr(WINDOWS)
    fl, foot, low = .080 * H_, .86 * H_, 2.6
    roof = W_ / n * .44 * .95
    who = list(range(5)) if way > 0 else list(range(4, -1, -1))
    x_ = lambda j: (j - (n - 1) / 2) * W_ / n

    def one(k, b):
        """The k-th note's house: how high it stands."""
        a = b - N[k]
        if a < 0:
            return low
        goal = FLOORS[k + 1]
        if k == 0:
            goal = lerp(FLOORS[0] + .4, goal, smooth(a / .19))
        e = 1 - math.exp(-a * 60) * math.cos(a * 60)
        off = N[k + 1] + .02 if k < 4 else b1
        o = low + (goal - low) * e
        return o if b < off else low + (o - low) * math.exp(-(b - off) * 9)

    def levels(b):
        o = np.zeros(n)
        for k, j in enumerate(who):
            o[j] = one(k, b)
        return o + .35 * dying(b, K, 14.)

    def ball(b):
        k = int(np.searchsorted(N, b + 1e-6)) - 1
        r = .105 * W_
        top = lambda y: foot - max(1.35, y) * fl - roof - r
        if k < 0:                                            # it falls in from above, on to the first house
            u = (b - b0) / (N[0] - b0)
            return x_(who[0]), top(low) - (1 - u ** 2) * .55 * H_
        t1 = N[k + 1] if k < 4 else b1
        u = (b - N[k]) / (t1 - N[k])
        y0 = top(levels(b)[who[k]])
        if k == 4:
            return x_(who[4]) * (1 - .5 * u), y0 - u ** 1.2 * .8 * H_
        wait = .30 if k in (0, 2) else .12                   # it rides up on the house, and then it is thrown to the next
        v = max(0., (u - wait) / (1 - wait))
        y1 = top(low + .35)
        return x_(who[k]) + (x_(who[k + 1]) - x_(who[k])) * v, y0 + (y1 - y0) * v - .17 * H_ * min(1., (t1 - N[k]) / .19) * 4 * v * (1 - v)

    def draw(b, i):
        a, m = canvas()
        push = dying(b, K, 9.)
        if back:
            coppers(bars(b * TAU * .5 + .35 * notch(b, K, .04), [tuple(np.asarray(c) * (.24 + .46 * push)) for c in (VI, PK, BL, VI, PK, BL)], y=.42, amp=.38, half=.040, gap=.52, shine=.10))
        l = levels(b)
        hot = np.full(16, .80)
        for k, j in enumerate(who):
            on = N[k] <= b < (N[k + 1] if k < 4 else b1)
            hot[j] = .80 + (1.0 + .6 * math.exp(-(b - N[k]) * 16) if on else 0.)
        X.k_meter(a, m, W_ / n, foot / H_, arr(l), fl, arr((1., .80, .45)), 3.2, cols, lamps, 1.0, 1.35, b * 4, foot / H_ + .012, .60, b * 30, 1., 0., arr(hot))

    def spot(b):
        x, y = ball(b)
        x = min(.375 * W_, max(-.375 * W_, x))
        return np.array([x / W_ * 20, (.5 - y / H_) * 20 * H_ / W_, 0.])
    return show(s, b0, b1, draw, FLAT, spot, .105 * 20, expo=.95)


# ==================================================================== 73, 75, 77: one long chord, and the kicks push it down: inside a doughnut of light
def s_long(s, b0, cols=(PK, VI, CY, BL), start=0., turn=1., lift=None, b1=None):
    b1 = b1 or b0 + 1
    K = at(b0, 0, 2, 4, 7, 8, 12)
    pal = arr(cols)
    R, r0, na, nb = 1., .36, 40, 12
    go = lambda b: start + turn * (.030 * notch(b, K, .045) + .10 * (b - b0))
    rise = lift
    lift = (lambda b: rise(b) if b >= 77.4 else 0.) if rise else (lambda b: 0.)

    def place(b):
        A = TAU * go(b)
        q = .22 * r0
        w = b * 2.2
        o = np.array([math.cos(w) * q, math.sin(w * .8) * q + .16 * lift(b)])
        return A, np.array([(R + o[0]) * math.cos(A), o[1], (R + o[0]) * math.sin(A)])

    def eye(b):
        A, p = place(b)
        t = A + turn * .55
        return Eye(p, to=((R + .02) * math.cos(t), -.10 * lift(b), (R + .02) * math.sin(t)), roll=.45 * math.sin(b * PI) + 1.1 * lift(b), fov=52. * (1 + .10 * dying(b, K, 12.)), k=1.)

    def ball(b):
        A, _ = place(b)
        u = A + turn * (.52 + .34 * dying(b, K, 9.))
        return np.array([R * math.cos(u), -.10 + .10 * lift(b), R * math.sin(u)])

    def draw(b, i):
        a, m = canvas()
        g, _ = since(b, K)
        down = 1 - .62 * math.exp(-g * 13.)                  # the kick pushes the chord down, and it comes up again
        A = go(b)
        X.k_torus(a, m, packed(eye(b)), R, r0 * (1 - .16 * math.exp(-g * 16.)), na, nb, .012, pal, .25 * notch(b, K, .03), 0., 1.7 * down, .34, .55, (A + turn * (.02 + .9 * g)) % 1., .014)
    return show(s, b0, b1, draw, eye, ball, .150, expo=1.15)


# ==================================================================== 78-80: one hit, and the machine is dark again. On every little slide the ball is pulled up a bit
def s_break(s, b0, b1):
    E = ears(s)
    pull = bars_of(b0, b1, 2, 4, 8, 10, 14)
    high = lambda b: R0 + 7.5 * notch(b, pull, .05) + 1.2 * math.sin(b * 5)

    def at_(b):
        u = lin(b, 79.915, 80.) ** 2
        return SPOT + (0, lerp(high(b), R0, u), 0)

    def eye(b):
        h = float(np.mean([high(b + v) for v in np.linspace(-.12, .04, 7)]))
        u = smooth(lin(b, 78., 79.6))
        return Eye(SPOT + (-3, h + lerp(3., 13., u), lerp(24., 30., u)), to=SPOT + (0, h - lerp(1., 9., u), -lerp(6., 10., u)), fov=46., k=.75)
    drops = raining(s, gain=lambda b: .75 * (1 - lin(b, 78.6, 79.75)), dens=.55, speed=15., stop=lambda b: lin(b, 78.8, 79.8) ** 1.5)
    return fly(s, b0, b1, eye, wire=True, ball=dict(at=at_, r=R0, glow=lambda b: 1.5 + 1.3 * dying(b, pull, 10.)), wover=drops,
               wlook=lambda b, i: dict(WX=SPOT[0], WZ=SPOT[2], WTH=2.2, WIN=0., WBAND=max(1., 900. * (1 - lin(b, 78.2, 79.7)) ** 2.2)) | ring(b, [78.], SPOT, (.05, .9, .6), 1.3, 200., 6., 2.),
               wlines=lambda b, i: np.array([[*(at_(b) + (0, R0, 0)), *(at_(b) + (0, R0 + 90, 0)), *WIRES, *WIRES, .22, 1.5]]) if b < 79.915 else np.zeros((0, 14)))


# ==================================================================== 80-87: the second drop. Every kick folds the town a bit further, until it is a ring round us; the beep at the beginning of the bar shows the machine; and the voice blows the ball apart
KICKS2 = (0, 2, 4, 5, 7, 8, 10, 11, 12)


def beeps(b):
    """The machine speaks: steps 1 and 2 of every bar."""
    return 1 / 16 - 1e-6 <= b - math.floor(b + 1e-9) < 3 / 16 - 1e-6


def screamed(s):
    """How far apart the ball is: the voice, from step 4 on."""
    E = ears(s)
    q = lambda b: float(np.mean([E("voice", b + v) for v in (-.012, 0., .012)]))
    return lambda b: 1.25 * smooth((q(b) - .22) / .6) if fr(b + 1e-9) > .22 else 0.


def drill(s, b0, b1, eye, at_, r, bend, mood="map", look=None, dots=2.2, K=None, wlook=None, cols=(CY, PK), size=.085, free=False, **k):
    """What the three scenes of the second drop have in common."""
    E = ears(s)
    K = K or bars_of(b0, b1, *KICKS2)
    apart = screamed(s)
    rad = lambda b: r * (1 + .30 * E("bass", b))
    fly(s, b0, b1, pumped(eye, closer(s, K, .05, .07)), wire=beeps, mood=mood, ball=dict(at=at_, r=rad, hide=lambda b: apart(b) > .03 and not beeps(b), spin=.4, free=free), dots=lambda b, i: dots * (.45 + .8 * E("bass", b)), bend=bend,
        lamps=lambda b, i: burst(at_(b), rad(b), apart(b), TAU * .4 * b, cols=cols, size=size, glow=1.3 + .8 * dying(b, K, 14.)) if apart(b) > .03 and not beeps(b) else None,
        look=look, wlook=wlook or (lambda b, i: dict(WTH=2.4, WFAR=.5, WBAND=-1.)), wover=dyed(s, eye, pal=(LI, CY, LI, CY), gain=1.6), **k)


def s_fold(s, b0, b1):
    K = bars_of(b0, b1, *KICKS2)
    up = hammer(K, 95., grip=.45)
    e = path(s, b0, [(0, (2, 26, 148), dict(to=(14, 36, 40), fov=56)), (.18, (-8, 30, 168), dict(to=(14, 50, 0), fov=54)), (.9, (-14, 38, 200), dict(to=(14, 88, -60))), (2, (6, 46, 170), dict(to=(14, 112, -60)))], fov=52, bank=0.)
    many = len(K)

    def bend(b):
        n = notch(b, K, .03) / many
        return (1., 20., 20., 0., -1., 0., 1 / lerp(1 / 900., 1 / 195., n ** .8), 4.2, 0., 0., 40., 0., .02, 0.)
    drill(s, b0, b1, e, lambda b: np.array([14., 33. + up(b), 70.]), 30., bend, mood="town", look=lambda b, i: dict(GLINT=.35) | ring(b, [b0], (14., 0., 70.), (1., .3, .9), 2., 900., 14., 5.))
    bang(s, b0, 1.2)


SHUT = (1., 0., 60., 0., -1., 0., 190., 6.2, 0., 0., 40., 0., .02, 0.)


def inside(s, b0, x0=-560., speed=430.):
    """Along the inside of the ring: on every kick a push."""
    K = bars_of(b0, b0 + 2, *KICKS2)
    x = lambda b: x0 + speed * (b - b0) * .55 + speed * .45 / len(KICKS2) * notch(b, K, .05)
    return lambda b: np.array([x(b), 178., 34.])


def s_ring(s, b0, b1):
    K = bars_of(b0, b1, *KICKS2)
    a = inside(s, b0)
    up = hammer(K, 60., grip=.45)
    drill(s, b0, b1, lambda b: Eye(a(b), to=a(b) + (300, 16, -14), fov=52., roll=.30 * math.sin((b - b0) * 2.4)), lambda b: a(b) + (105, -8. + up(b), -4), 30., lambda b: SHUT, free=True, look=lambda b, i: dict(CALM=1.6, LAMP=3.2))


def s_ringgates(s, b0, b1):
    """The same way on, and now the gates stand in it."""
    K = bars_of(b0, b1, *KICKS2)
    speed = 460.
    P = path(s, b0, [(v, (-560 + speed * v, 178 + 34 * math.sin(v * 2.6), 34 + 40 * math.sin(v * 1.9 + .4))) for v in np.arange(-.5, 4.1, .25)], bank=0.)
    s_gates(s, b0, b1, P, r=44., first=1, seen=4, mood="map", look=lambda b, i: dict(CALM=1.6, LAMP=2.8 + 3. * dying(b, K, 14.)), wlook=lambda b, i: dict(WTH=2.4, WFAR=.5, WBAND=-1.), over=lambda b, i, e: X.k_dye(F.light(), F.material(), F.depth(), packed(e), arr((LI, CY, BL, CY)), .022, b * 5, 1.6, .6, -1., 1., 0., 0.),
            bend=lambda b: SHUT, lead=.12, fov=52., lw=.030, roll=lambda b: .35 * math.sin((b - b0) * 2.2))


# ==================================================================== 86-88: out of it: the streets close to a ball, further on every kick, as they did at "the world", but now in gold
def globed(s, b, R, turn, tip, green=False, gain=1.6, wave=None, halo=.3, y=.49):
    """The ball of streets on an empty picture."""
    tex = streets(s, green)
    a, m = canvas((.012, .003, .05) if not green else (0., .012, .008), (.004, .001, .02) if not green else (0., .006, .004))
    c, sn, cq, sq = math.cos(turn), math.sin(turn), math.cos(tip), math.sin(tip)
    M = arr(np.array([[c, -sn, 0], [sn, c, 0], [0, 0, 1]]) @ np.array([[1, 0, 0], [0, cq, -sq], [0, sq, cq]]))
    w = wave or (0., 40., 0.)
    X.k_globe(a, m, tex, .5, y, R, M, lerp(340., 250., smooth((R - .5) / 2.)), gain, .40, arr(GREEN if green else VI) * .8, halo, arr((0, .030, .020)) if green else arr((.006, .008, .045)), 12 if green else 7, *w)
    return a, m


BALLED = .44


def rolled(b):
    """How far the ball of streets has turned, and how it is tipped."""
    K = beats(86, 90)
    return TAU * (.070 * notch(b, K, .04) + .10 * (b - 86)), .75 * smooth(lin(b, 86.4, 87.2))


def s_out(s, b0, b1):
    K = beats(b0, b1)
    size = [3.0, 1.75, 1.05, .66, BALLED]
    E = ears(s)

    def draw(b, i):
        n = notch(b, K, .035)
        k = min(int(n), 3)
        R = size[k] * (size[k + 1] / size[k]) ** (n - k)
        g, _ = since(b, K)
        globed(s, b, R * (1 + .06 * E("bass", b)), *rolled(b), beeps(b), 1.7 + 1.3 * dying(b, K, 11.), (1500. * g, 40., 1.4 * math.exp(-g * 7.)))
    return show(s, b0, b1, draw, expo=1.15, cut=beeps)


# ==================================================================== 87-88: three times a laser falls through the picture, and what it has passed is the other world; the fourth rises
def s_lasers(s, b0, b1):
    K = beats(b0, b1)
    cols = arr([PK, CY, GO, PK])

    def draw(b, i):
        j = min(3, int((b - b0) * 4 + 1e-6))
        u = min(1., ((b - b0) * 4 - j) / .80)
        g, _ = since(b, K)
        o = (BALLED * (1 + .10 * math.exp(-g * 12.)), *rolled(b))
        a, m = globed(s, b, *o, False, 1.7 + 1.0 * dying(b, K, 11.))
        a2, m2 = a.copy(), m.copy()
        a, m = globed(s, b, *o, True, 2.2 + 1.0 * dying(b, K, 11.))
        H_ = D.PAGE.h
        y = (1 - (1 - u) ** 2.2) if j < 3 else 1 - u ** 1.5
        X.k_scan(a, m, a2, m2, (-.12 + 1.24 * y) * H_, (.22, -.22, .14, 0.)[j], cols[j], 8., 2.4, 0. if j == 1 else 1.)
    show(s, b0, b1, draw, expo=1.15)


# ==================================================================== 88: the town is the ball, and round it the new year goes off, on every beat, and once more on the last hit
def s_end(s, b0, b1):
    K = beats(b0, b1)
    E = ears(s)
    up = np.array([0., 4000., 0.])
    eye = Eye(up, yaw=0., pitch=.75, fov=22., k=0.)
    wide = 520.                                              # metres across the picture where the shells burst
    at_ = lambda x, y, far=643.: tuple(up + eye.R.T @ np.array([x * wide, y * wide, far]))
    shell = lambda t, x, y, kind, size, c, n=230, power=3.4: (t, at_(x, y), kind, size, c, dict(n=n, power=power, rise=False, seed=int(t * 100) + int(x * 50) + int(y * 70)))
    g = [shell(88., -.30, .56, "peony", 120, (0, 0)), shell(88.01, .33, -.55, "chrys", 120, (1, 1)), shell(88.02, .34, .52, "ring", 100, (0, 0)), shell(88.03, -.36, -.50, "peony", 110, (1, 1)), shell(88.02, .0, .74, "chrys", 120, (0, 0)), shell(88.03, .02, -.74, "peony", 110, (1, 1)),
         shell(88.25, -.10, .62, "chrys", 130, (0, 0)), shell(88.26, .14, -.62, "peony", 120, (1, 1)), shell(88.5, .36, .44, "peony", 120, (0, 0)), shell(88.51, -.34, -.60, "chrys", 130, (1, 1)), shell(88.75, -.38, .46, "ring", 120, (0, 0)), shell(88.76, .30, -.46, "peony", 120, (1, 1)), shell(88.77, .12, .72, "peony", 110, (0, 0)),
         shell(89., -.28, .58, "chrys", 150, (1, 1)), shell(89.004, .32, -.56, "chrys", 150, (0, 0)), shell(89.008, .34, .50, "peony", 140, (1, 1)), shell(89.008, -.34, -.52, "peony", 140, (0, 0)), shell(89.012, .02, .76, "peony", 130, (1, 1)), shell(89.012, .0, -.76, "peony", 130, (0, 0))]
    sky = Sky(g, 4 * s.spb, s.look.hues)

    def draw(b, i):
        tex = streets(s)
        sh, _ = sky(b)
        a, m, _ = taken(moment(s, b, i, eye, "map", look=dict(FOG=0., Z=(.010, .003, .045), H=(.02, .005, .07), STARS=0.), shells=sh, reflect=False))
        X.k_vivid(a, 1.35, arr(COOL), 1.6)
        a *= .85
        t, q = rolled(b)
        c, sn, cq, sq = math.cos(t), math.sin(t), math.cos(q), math.sin(q)
        M = arr(np.array([[c, -sn, 0], [sn, c, 0], [0, 0, 1]]) @ np.array([[1, 0, 0], [0, cq, -sq], [0, sq, cq]]))
        g_, _ = since(b, K)
        r = lerp(BALLED, .37, smooth(lin(b, 88., 88.5))) * (1 + .09 * math.exp(-g_ * 11.) + .04 * E("bass", b))
        X.k_globe(a, m, tex, .5, .49, r, M, 340., 2.1 + 1.6 * math.exp(-g_ * 9.), .45, arr((1., .42, .10)) * (.9 + .8 * math.exp(-g_ * 9.)), .40, arr((.010, .008, .050)), 7, 1500. * g_, 45., 1.6 * math.exp(-g_ * 7.))
    show(s, b0, b1, draw, expo=1.15)
    bang(s, b0, .8)


def computer_trip(s):
    a = s.b0 - .01
    s_ticks(s, a, 56)
    s_struck(s, 56, 57.86)
    s_world(s, 57.86, 60)
    s_stairs(s, 60, 63.63)
    s_breath(s, 63.63, 64)
    s_drop(s, 64, 66)
    s_race(s, 66, 68)
    s_wheel(s, 68, 71)
    s_stabs(s, 71)
    s_riff(s, 72)
    s_long(s, 73)
    s_riff(s, 74, -1)
    s_long(s, 75, (GO, OR, PK, OR), .3, -1.)
    s_riff(s, 76)
    s_long(s, 77, (CY, LI, BL, VI), .6, lift=ears(s).glide("lead", 77.4, 78))
    s_break(s, 78, 80)
    s_fold(s, 80, 82)
    s_ring(s, 82, 84)
    s_ringgates(s, 84, 86)
    s_out(s, 86, 87)
    s_lasers(s, 87, 88)
    s_end(s, 88, s.b1)


_whole = computer_trip


def computer_trip(s):
    import os
    kind = os.environ.get("XMAS_SAY")
    if not kind:
        return _whole(s)
    from . import clips_jola                                 # the edit for the evening
    return clips_jola.film(s, kind)


def computer_loop(s):
    from . import clips_jola
    return clips_jola.film(s, "loop")
