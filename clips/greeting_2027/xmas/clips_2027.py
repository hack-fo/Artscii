"""The greeting that ends with "Happy 2027!", on "If you come down"."""
import math

import numpy as np

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from . import sign as G
from . import drone as D
from .air import BALL, CHURCH, HOUSES, MOOD, chase, cliffs, dive, fall, lake, loop, masts, orbit, paint, path, peaks, pin, planet, plunge, salvo, skim, storm, tint, well
from .ctl import IDX
from .demo import bars, box, clear, coppers, cube, deep, donut, dough, flames, map_roto, moire, pipe, plasma, rain, roto, screen, tower, tunnel, vivid, waves
from .drone import Drone, Eye, Sky, View, basis, lin, night, ramp, smooth, surge, unit, ground, Spline
from .flights import at, bang, closer, crashed, globe, nudge, pumped, quay, switched_off, switched_on
from .ears import ears
from .score import Span, ease, ease_out, halt, lasers, lerp, shed, stutter

PI, TAU = math.pi, 2 * math.pi
GOLD, ICE, VIOLET, TEAL, ROSE = (1., .72, .25), (.30, .85, 1.), (.60, .34, 1.), (.10, .95, .80), (1., .42, .66)

__all__ = ["comedown_happy2027", "views", "country", "palette", "ahead", "dive_off", "around", "edge", "wall", "carousel", "gables", "lane", "flood", "quayside", "midnight", "Hammer", "aerial", "through_town", "arrival", "along_the_wall", "over_the_edge", "little_planet", "fold_up", "clock", "singer", "party", "dome", "again", "tube", "steps", "notes", "sings", "ears", "clean", "CLIFF", "NORTH", "SHINE", "cast", "wheel", "Lights", "finale", "GOLD", "ICE", "VIOLET", "TEAL", "ROSE"]

HUES = ((1., .74, .24), (.58, .30, 1.), (.28, .82, 1.), (1., .88, .50), (1., .36, .62), (.20, .95, .78), (1., .52, .16))      # gold first; nothing white, it would be grey as soon as it fades


PAPER = ((1., .74, .20), (1., .56, .12), (1., .36, .30), (1., .26, .58), (.86, .26, 1.), (.52, .30, 1.), (.26, .52, 1.), (.16, .80, 1.))      # the hats: neighbours share one, so they are close to one another
GOLDEN, ICY, ROYAL = (1.25, .80, .34), (.42, .86, 1.30), (.74, .46, 1.32)
SHINE = dict(gold=0, ice=1, violet=2)
NORTH = ((.06, .92, .78), (.62, .14, 1.05))                # the northern lights: hem, rays


def clean(b=0., i=0):
    """Now and then a handful of dots of a picture are not numbers (a dot of light on the edge of a roof); the glow would make a white square of them."""
    a = D.F.light()
    m = ~np.isfinite(a)
    if m.any():
        a[m] = 0


def aerial(s, b0, b1, eye, mood="town", place="town", look=None, bangs=(), ball=None, dots=0., lines=None, bend=None, detail=1., reflect=True, sea=0., far=90000., blur=.5, expo=1.8, over=None, kick=.045, hero=False, shine=1., sign=None, houses=None, flare=.35, tones=((1., .70, .20), (.30, .85, 1.)), **ctl):
    """air.air with four things more: the ball may change its size (r: bar -> metres; 0: it is not there), the houses may dance (houses: bar -> 26 numbers, how loud each of the 26 kinds of houses is; EQ in look: how much they care),
    what is not a number is wiped off, and the ball throws its light with the bass."""
    q = Span(s, b0, b1).reset()
    s.scene = getattr(s, "scene", 0) + 1
    no, spb, E = s.scene, 4 * s.spb, ears(s)
    q.set(**{**dict(SNOW=0, STARF=0, SPOTS=0, CROWD=0, RIG=0, TOWN=0, FLI=0, REFL=0), **ctl}, AERIAL=no)
    base, sky = night(s.look, **MOOD[mood]), Sky(bangs, spb, s.look.hues)
    if ball is not None:
        ball = dict(r=20., spin=.25) | ball
        at_ = ball["at"] if callable(ball["at"]) else (lambda b, p=ball["at"]: p)
        size = ball["r"] if callable(ball["r"]) else (lambda b, r=ball["r"]: r)
    bar = lambda i: float(s.beat[min(max(i, 0), s.n - 1)]) / 4
    turned = (lambda b: TAU * ball["spin"] * surge(b, .6)) if ball is None or not callable(ball["spin"]) else ball["spin"]

    def cam(i):
        e = eye(bar(i))
        e.fov = e.fov * (1 + kick * float(s.Kslow[min(max(i, 0), s.n - 1)]))
        return e

    def make(i):
        b = bar(i)
        k, sn, w = float(s.K[i]), float(s.S[i]), float(E.bass[i])
        o = dict(TIME=float(s.t[i]), BEAT=b * 4, PULSE=k, WIN=base["WIN"] * (.62 + .60 * w + .25 * k), LAMP=base["LAMP"] * (.70 + .50 * w + .25 * sn), AUPH=float(s.t[i]) * .5)
        shells, lights = sky(b, shine * flare)
        if ball is not None:
            p, r = at_(b), size(b)
            c = tint(s, int(b * 4))
            if r > .3:
                lights = [[*p, *(c * .26 * shine * (.8 + 1.0 * k)), r * 2.0, 0]] + lights[:9]
            o.update(DOTX=p[0], DOTY=p[1], DOTZ=p[2], DOTPH=turned(b) / TAU, DOTN=15., DOTR=max(140., r * 7), DOTS=dots * (.30 + 1.15 * w) * (r > .3))
        if look is not None:
            o.update(look(b, i))
        two = np.array([tones[j % len(tones)] for j in range(6)], np.float32)
        D.lib.dot_colours(D.F.fp(two), 6)
        spec = s.spec[i]
        if houses is not None:
            spec = np.zeros(32, np.float32)
            spec[:26] = np.asarray(houses(b), np.float32)

        def after():
            clean()
            if over is not None:
                over(b, i)
        v = View(place, cam(i), base.but(**o), cam(i - 2), shells, lights, () if lines is None else lines(b, i), None if bend is None else bend(b), sea, reflect, detail, far, None, after, expo, blur, spec, None if sign is None else sign(b, i))
        if ball is not None:
            v.nearer = float(np.linalg.norm(np.asarray(at_(b)) - v.eye.p))
        return v

    def fn(i, C):
        o = dict(world=((no, i >> 1), lambda: make(min(i | 1, s.n - 1))))
        if ball is not None:
            b = bar(i)
            if size(b) <= .3 or not pin(C, cam(i), at_(b), size(b), turned(b)):
                o["copies"] = []
        elif not hero:
            o["copies"] = []
        return o
    return q.extra(fn)


# ---------------------------------------------------------------- what the drums do
class Hammer:
    """The ball as a hammer. After a kick it goes up, swells with the bass and hangs; then it comes down and lands exactly on the next one, and what it hits jumps.
    kicks: bars. spots: where it lands, (x, z) or (x, z, metres over the ground), or places=(x, y, z), one for each kick; the last one stays. up: which way it draws back."""

    def __init__(self, s, kicks, spots=None, high=26., r=11., swell=.42, place="town", hang=.60, drop=.20, step=.25, places=None, up=(0., 1., 0.)):
        D.go(place)
        self.s, self.E, self.k = s, ears(s), np.array(sorted(kicks), float)
        P = list(places) if places is not None else [(q[0], max(float(ground(q[0], q[1])), 0.) + (q[2] if len(q) > 2 else 0.), q[1]) for q in spots]
        P += [P[-1]] * max(0, len(self.k) - len(P))
        self.P, self.up = np.array(P[:len(self.k)], float), unit(up)
        self.high, self.r0, self.swell, self.hang, self.drop, self.step = high, r, swell, hang, drop, step

    def last(self, b):
        """Which kick was the last, how far it is to the next one (0..1), how many bars ago."""
        j = int(np.clip(np.searchsorted(self.k, b + 1e-6) - 1, 0, len(self.k) - 1))
        gap = self.k[j + 1] - self.k[j] if j + 1 < len(self.k) else self.step
        return j, min(max((b - self.k[j]) / gap, 0.), 1.), max(b - self.k[j], 0.), gap

    def lift(self, u):
        """0: on the ground, 1: at the top."""
        if u < self.hang:
            return 1 - (1 - u / self.hang) ** 2.4
        if u < 1 - self.drop:
            return 1.
        return 1 - ((u - 1 + self.drop) / self.drop) ** 2

    def r(self, b):
        return self.r0 * (.84 + self.swell * self.E("bass", b))

    def spot(self, b):
        j, u, _, _ = self.last(b)
        k = min(j + 1, len(self.P) - 1)
        return self.P[j] + (self.P[k] - self.P[j]) * smooth(u / .92)

    def at(self, b):
        j, u, _, gap = self.last(b)
        return self.spot(b) + self.up * (self.r(b) * .80 + self.high * min(1., gap / self.step) ** 1.2 * self.lift(u))

    def jump(self, amount=17., wide=26., speed=300., fade=6.5):
        """For bend=: a ring of ground and houses that hops, outwards from where it hit."""
        def f(b):
            j, _, t, _ = self.last(b)
            p = self.P[j]
            return (0., p[0], p[2], 0., -1., 0., 1000., 0., amount * math.exp(-t * fade) * min(1., t / .012 + .4) * (b >= self.k[0]), speed * t, wide + 60 * t, 0., .02, 0.)
        return f

    def ring(self, b, power=1.5, speed=430., colour=GOLD, wide=5., fade=6.):
        """For look=: a ring of light that runs out from there."""
        j, _, t, _ = self.last(b)
        p = self.P[j]
        return dict(SHA=power * math.exp(-t * fade) * (b >= self.k[0]), SHR=8 + speed * t, SHW=wide + 26 * t, SH=tuple(colour), SX=p[0], SZ=p[2])

    def sparks(self, size=30., n=70, colours=((0, 3), (0, 6)), power=1.5, up=2.):
        """For bangs=: what flies up where it hits."""
        return [(float(k), (p[0], p[1] + up, p[2]), "mine", size, colours[j % len(colours)], dict(n=n, power=power, rise=False, seed=j * 13 + 5)) for j, (k, p) in enumerate(zip(self.k, self.P))]


def palette(s, lights=((1., .72, .22), (.25, .80, 1.), (.58, .28, 1.), (1., .84, .44), (1., .34, .60))):
    """Gold, ice and violet: the fireworks, the lights the ball throws, the ball itself, in three kinds of mirrors (SHA=SHINE[...]). The look belongs to this clip alone."""
    q, b = s.look, s.bank
    q.hue = 1.
    q.hues, q.lights = np.array(HUES, np.float32), np.array(lights, np.float32)
    q.paper, q.haze = np.array(PAPER, np.float32), np.array((.66, .36, 1.40), np.float32)
    m = b.kind == 16                                           # its mirrors
    if not hasattr(b, "plain"):
        b.plain = b.C[0].copy()
    for j, c in enumerate((GOLDEN, ICY, ROYAL)):               # the places of figures this clip has no use for
        if j:
            b.P[j], b.N[j], b.D[j], b.centre[:, j], b.is_tree[j], b.gloss[j] = b.P[0], b.N[0], b.D[0], b.centre[:, 0], b.is_tree[0], b.gloss[0]
        b.C[j] = b.plain
        b.C[j][m] = b.plain[m] * np.asarray(c, np.float32)
    return s


def views(b0, b1, *v):
    """For trying things out: still places one after the other. v: eye, to, fov[, roll]."""
    def eye(b):
        q = v[min(len(v) - 1, max(0, int((b - b0) / (b1 - b0) * len(v) + 1e-6)))]
        return Eye(q[0], to=q[1], fov=q[2], roll=q[3] if len(q) > 3 else 0.)
    return eye


def country(b0, b1, high=(62000., 170.), over=(-7000., 13500.), down=(-20., 40.), fov=(34., 50.), turn=-.12, size=(.95, .10, .62), r=13., hits=()):
    """The whole country from space, north up, and the ball that has just been let go: it falls away from the lens onto the town, and the lens falls after it.
    size: how wide the ball is in the picture, at first, half way and in the end (1: as wide as the picture)."""
    l0, l1 = math.log(high[0]), math.log(high[1])

    def u_(b):
        u = lin(b, b0, b1)
        return u * .55 + .45 * u ** 2.2

    def eye(b):
        u = lin(b, b0, b1)
        y = math.exp(lerp(l0, l1, u_(b)))
        m = max(0., (y - high[1]) / (high[0] - high[1]))
        p = np.array([lerp(down[0], over[0], m), y, lerp(down[1], over[1], m)])
        lean = .42 * smooth((u - .45) / .55)                   # at first straight down on the map, in the end over the roofs
        return Eye(p, to=(p[0] * (1 - 0.) + 1e-3, 0., p[2] - y * lean - y * .012), roll=TAU * turn * smooth(u), fov=lerp(*fov, u))

    def ball(b):
        e = eye(b)
        u = lin(b, b0, b1)
        w = math.exp(np.interp(u, [0, .10, .5, .85, 1.], [math.log(size[0]), math.log(size[0] * .62), math.log(size[1]), math.log(size[1] * 1.7), math.log(size[2])]))
        d = r / math.sin(min(1.2, math.radians(e.fov) * w * .98))
        aim = np.array([down[0], 40., down[1]]) - e.p
        f = unit(e.R[2] * (1 - .75 * smooth(u * 1.6)) + unit(aim) * .75 * smooth(u * 1.6))
        return e.p + f * d
    return eye, dict(at=ball, r=r)


def ahead(eye, r, way, hop=0.):
    """The ball flies in front of the lens. way: bar -> (how far, right, up), the last two in metres. hop: it bounces so high on every beat."""
    def ball(b):
        e = eye(b)
        d, x, y = way(b)
        return e.p + e.R[2] * d + e.R[0] * x + np.array([0, 1., 0]) * (y + hop * abs(math.sin(PI * b * 4)))
    return dict(at=ball, r=r)


def dive_off(s, b0, n=1.3, z=-39800.):
    """Over the grass of Kallur to the edge, and down the wall into the sea, as drones do."""
    f = n / 1.3
    return path(s, b0, [(0, (-3170, 322, z + 30), dict(to=(-3440, 372, z), fov=50)), (.36 * f, (-3395, 384, z + 8), dict(to=(-3560, 330, z), fov=52)), (.56 * f, (-3468, 372, z), dict(to=(-3560, 120, z), fov=56)),
                        (.86 * f, (-3545, 205, z), dict(to=(-3640, 0, z), fov=58)), (1.12 * f, (-3640, 70, z), dict(to=(-3900, 10, z + 20), fov=54)), (n, (-3780, 26, z), dict(to=(-4100, 60, z + 30), fov=50))], bank=.0, soft=.06)


def edge(s, b0, b1, z=-39800., r=15., gap=58., **k):
    """Off the edge of Kallur after the ball, down along the wall, and out over the sea."""
    n = b1 - b0
    e = path(s, b0, [(0, (-3428, 392, z + 6), dict(to=(-3585, 250, z), fov=56)), (.30 * n, (-3490, 344, z), dict(to=(-3590, 90, z), fov=58)), (.66 * n, (-3552, 190, z), dict(to=(-3680, 0, z + 6), fov=60)), (n, (-3680, 50, z + 14), dict(to=(-4000, 20, z + 40), fov=54))], bank=.0, soft=.06)
    ball = ahead(e, r, lambda b: (gap, 6 * math.sin(TAU * (b - b0)), -2.), hop=5.)
    return aerial(s, b0, b1, e, "isles", place="kallur", detail=2., dots=k.pop("dots", 9.), ball=ball, look=lambda b, i: dict(CONT=1.6, CONTD=22., CO=GOLD, DOTR=320., DOTN=13., GRASS=.35, AU1=NORTH[0], AU2=NORTH[1]) | k.get("lit", {}), GROW=.735, **{a: v for a, v in k.items() if a != "lit"})


CLIFF = dict(CONT=1.6, CONTD=24., CO=GOLD, DOTR=320., DOTN=13., GRASS=.30, AU1=NORTH[0], AU2=NORTH[1], MOON=0.)


def wall(s, b0, b1, keys, r=15., way=(62., -10., -4.), hop=6., lit=dict(), k=.4, fov=50., dots=9., **o):
    """Along the west wall of Kallur, close to the rock, after the ball. keys: (part of the way, eye, to)."""
    n = b1 - b0
    e = path(s, b0, [(q[0] * n, q[1], dict(to=q[2], fov=q[3] if len(q) > 3 else fov)) for q in keys], bank=.0, soft=.06, k=k)
    d, x, y = way
    return aerial(s, b0, b1, e, "isles", place="kallur", detail=2., dots=dots, ball=ahead(e, r, lambda b: (d, x + 5 * math.sin(TAU * (b - b0)), y), hop=hop), look=lambda b, i: CLIFF | lit, GROW=.735, **o)


def carousel(s, b0, b1, r=2.5, wide=8.6, turns=1., a0=.0, eye=(1.5, 31.5, 15.5), to=(0., 6.0, 0.), fov=(44., 44.), lit=dict(), drift=.10, high=31., dots=5., time=(11., 56.), **o):
    """The ball flies round the church tower at the height of the clock, one swing on every beat."""
    C = np.array([CHURCH[0], 0., CHURCH[2]])

    def ball(b):
        a = TAU * (a0 + turns * surge((b - b0), .5))
        return C + np.array([wide * math.sin(a), high + 1.6 * math.sin(a + 1.), wide * math.cos(a)])

    def lens(b):
        a = drift * TAU * (b - b0 - .5 * (b1 - b0))
        x, z = eye[0] * math.cos(a) + eye[2] * math.sin(a), eye[2] * math.cos(a) - eye[0] * math.sin(a)
        return Eye(C + (x, eye[1], z), to=C + (to[0], CHURCH[1] + to[1], to[2]), fov=lerp(*fov, smooth((b - b0) / (b1 - b0))), k=.4)
    return aerial(s, b0, b1, lens, o.pop("mood", "disco"), dots=dots, ball=dict(at=ball, r=r), look=lambda b, i: dict(HOURS=time[0], MINUTES=time[1], MC=(.30, .22, .9), A=(.10, .08, .34), FLOOD=.22, DOTN=9., DOTR=30., AUR=1.2, AUY=.35, AU1=NORTH[0], AU2=NORTH[1]) | (lit(b, i) if callable(lit) else lit), GROW=.735, **o)


def gables(s, b0, b1, p0=(62., 7.5, 45.5), p1=(62., 7.5, 38.5), turns=.5, steps=(.17, .28, .42, .60), r=4.4, lit=dict(), bangs=None, **o):
    """On your back between the houses: the ball comes down from the sky, nearer on every beat, until it fills the gap between the gables."""
    e = well(b0, b1, p0, p1, turns=turns, fov=(86., 90.))
    far = [r / math.sin(.95 * math.radians(88.) * v) for v in steps]                           # how far away it has to be to look that big

    def ball(b):
        j = (b - b0) * 4
        i = min(int(j), 3)
        w = 1 - math.exp(-(j - i) * 5.) * math.cos((j - i) * 7.)
        d = lerp(far[max(i - 1, 0)] * (1.6 if i == 0 else 1.), far[i], w)
        return e(b).p + np.array([.10 * d * math.sin(b * 3), d, .10 * d * math.cos(b * 3)])
    if bangs is None:
        bangs = [(b0 + j / 4, (p0[0], 200, p0[2] - 3), k, z, c, dict(n=300, power=3.4, rise=False, seed=j + 1)) for j, (z, k, c) in enumerate(((190, "chrys", (0, 3)), (200, "peony", (1, 4)), (210, "chrys", (2, 0)), (220, "chrys", (0, 6))))]
    return aerial(s, b0, b1, e, o.pop("mood", "disco"), dots=o.pop("dots", 9.), ball=dict(at=ball, r=r), bangs=bangs, look=lambda b, i: dict(WIN=2.4, LAMP=1.6, MC=(.40, .26, 1.0), A=(.08, .06, .26), DOTR=60., DOTN=12.) | lit, GROW=.735, **o)


def lane(s, b0, b1, keys, r=2.2, way=(13., 0., .4), hop=1.4, fov=52., bank=.02, k=.8, mood="town", lit=dict(), dots=7., soft=.10, lead=.18, **o):
    """Through the streets between the houses, at the height of their windows, after the ball. keys: x, z, height over the ground, spread evenly over the time."""
    D.go("town")
    t = np.linspace(0, b1 - b0, len(keys))
    e = path(s, b0, [(float(t[j]), (q[0], float(ground(q[0], q[1])) + q[2], q[1]), dict(fov=fov) | (q[3] if len(q) > 3 else {})) for j, q in enumerate(keys)], bank=bank, soft=soft, lead=lead, k=k)
    return aerial(s, b0, b1, e, mood, ball=ahead(e, r, lambda b: way, hop=hop), dots=dots, look=lambda b, i: dict(DOTR=45., DOTN=12., WIN=3.6, LAMP=2.6) | (lit(b, i) if callable(lit) else lit), GROW=.735, **o)


def flood(s, b0, b1, steps=((0., 0.), (.25, 62.), (.5, 170.), (.75, 1600.)), at_=(34., 40., 40.), r=21., eye=None, lit=dict(), dots=8., **o):
    """The town as a computer sees it, in green wire; on every beat the ball pushes the colours further out, until everything is lit."""
    at_ = np.asarray(at_, float)
    e = eye or orbit(b0, b1, (at_[0], 10., at_[2] - 30), (128, 92), (92, 66), -.06, .08, fov=(50, 54), su=.4, k=.6)

    def wave(b):
        q = 0.
        for t, v in steps:
            if b >= b0 + t:
                q = q + (v - q) * (1 - math.exp(-(b - b0 - t) / .045))
        return q
    ball = dict(at=lambda b: at_ + (0, 7 * abs(math.sin(PI * 4 * b)), 0), r=r)

    def look(b, i):
        w = wave(b)
        d = smooth((w - 60) / 400)
        return dict(WIRE=1., WI=(.12, 1.25, .92), WTH=3.0, WFAR=.55, WX=at_[0], WZ=at_[2], WRAD=max(w, .5), LITR=max(w, 1.), LITX=at_[0], LITZ=at_[2], DOTR=150., Z=(0., .0, .004 + .03 * d), H=(.0, .018 * (1 - d) + .02 * d, .018 + .06 * d)) | (lit(b, i) if callable(lit) else lit)
    return aerial(s, b0, b1, e, "town", ball=ball, dots=dots, expo=2.0, look=look, GROW=.735, **o)


def quayside(s, b0, b1, kind="fan", every=.25, way=1, r=24., at_=(2., 46., 70.), bangs=None, eye=None, hits=None, **k):
    """The whole town is out on the quay, and the ball hangs over the harbour."""
    o = dict(mood="disco", ball=dict(at=at_, r=r), dots=9., bangs=salvo(s, b0, b1, every, where=(0, 285, -200), spread=(200, 35, 60), size=125, power=3.4, seed=9) if bangs is None else bangs, CROWD=1., ARMS=.85, JUMP=1., GROW=.735) | k
    hits = [v / 4 for v in s.kicks if b0 <= v / 4 < b1] if hits is None else hits
    c = np.asarray(at_)
    e = eye or (lambda b: Eye((-44 * way + 3 * way * (b - b0), 7., 122.), to=(c[0], c[1] - 6, c[2]), fov=46))
    aerial(s, b0, b1, pumped(e, closer(s, hits, .06)), **o)
    if kind:
        lasers(s, b0, b1, kind)
    return s


def midnight(s, b0, b1, hits, first=56., lit=dict(), **o):
    """The church clock, as big as the screen. Everything holds its breath; on each of the hits the hand jumps a minute, and on the last one it is midnight."""
    C = np.array([CHURCH[0], 31., CHURCH[2]])
    hits = list(hits)

    def eye(b):
        n = sum(1 - math.exp(-(b - h) / .012) for h in hits if b >= h)
        u = lin(b, b0, hits[0])
        z = lerp(12.5, 10.4, 1 - math.exp(-(b - b0) * 9)) - .5 * u - .42 * n
        w = .9 * (1 - u) + .25 * math.sin(n * PI)
        return Eye(C + (w, .55 * (1 - u), z), to=C, fov=21., k=.2, roll=.05 * (1 - u) + .045 * math.sin(n * PI / 2) * (n > 0))

    def look(b, i):
        n = sum(b >= h for h in hits)
        k = max([math.exp(-(b - h) * 22) for h in [b0] + hits if b >= h] or [0.])
        c = (ICE, VIOLET, ROSE, GOLD, GOLD)[n]
        a = np.asarray(c, float)
        return dict(HOURS=11 + (first + n) / 60 * (1 if n < len(hits) else 1), MINUTES=first + n * (60 - first) / len(hits), FLOOD=.30 + .16 * k, MC=tuple(.25 * a + .75 * k * a), A=tuple(.10 * np.array((.5, .35, 1.4)) + .30 * k * a), LAMP=1., WIN=1.) | (lit(b, i) if callable(lit) else lit)
    return aerial(s, b0, b1, eye, "disco", look=look, kick=0., **o)


def around(b0, b1, every=.25, centre=(0., 0.), r=330., y=210., size=120., seed=0, colours=(0, 1, 4, 2, 0, 5), power=4., n=240, kinds=("chrys", "peony", "chrys", "ring")):
    """Shells all round the town."""
    out = []
    for j, b in enumerate(np.arange(b0, b1 - 1e-6, every)):
        a = j * 2.39996 + seed
        out.append((float(b), (centre[0] + r * math.sin(a), y * (1 + .18 * math.sin(j * 1.7)), centre[1] + r * math.cos(a)), kinds[j % len(kinds)], size, (colours[j % len(colours)], colours[(j + 2) % len(colours)]), dict(n=n, power=power, seed=seed * 37 + j * 7 + 3, rise=False)))
    return out


def notes(s, eye, hits, y=(.62, .95, .74, 1.08), far=300., size=88., kinds=("chrys", "peony", "chrys", "ring"), colours=((0, 3), (1, 4), (2, 0), (4, 0)), power=3.6, n=230, left=-.62, right=.62, seed=1):
    """A shell for every note, on the note. They stand in the picture as in a score: the bar runs from the left to the right. y: how high over the middle, in half widths."""
    out = []
    for j, b in enumerate(hits):
        e = eye(b + .06)
        t = math.tan(math.radians(e.fov)) * far
        u = ((b * 16 + 1e-6) % 16) / 16
        p = e.p + e.R[2] * far + e.R[0] * (left + (right - left) * u) * t + e.R[1] * y[j % len(y)] * t
        out.append((float(b), tuple(p), kinds[j % len(kinds)], size, colours[j % len(colours)], dict(n=n, power=power, seed=seed * 41 + j * 7, rise=False)))
    return out


def sings(E, b, low=.30, much=2.4, y=.20, **k):
    """The northern lights are the voice: they flare up when it sings."""
    v = E("voice", b)
    return dict(AUR=low + much * v, AUY=y, AU1=NORTH[0], AU2=NORTH[1]) | k


# ---------------------------------------------------------------- the film, scene by scene
STEPS = lambda b0, b1, *steps: [b + q / 16 for b in range(int(b0), int(b1)) for q in steps]


def through_town(s, b0=32., b1=36., **k):
    """The drop. The town lies there as a drawing in green wire, and it is the machine that plays the song: every house is one bar of the spectrum. We fly low over the roofs, in one go, from the harbour up the hill; on every kick the ground jumps ahead of us, a ring of light runs out, and for a moment the real town flares up there. In the last bar it stays, and spreads, until everything is lit.
    In the sky: the plucked chords (shells) and the voice (northern lights)."""
    D.go("town")
    E = ears(s)
    K = [b0 + j / 4 for j in range(int((b1 - b0) * 4) + 1)]
    q = np.array(k.get("way", [(66, 40), (44, 14), (20, -20), (-6, -52), (-30, -92), (-56, -128)]), float)
    way = [tuple(np.interp(v, np.arange(len(q)), q[:, a]) for a in range(2)) for v in np.linspace(0, len(q) - 1, len(K))]
    h = Hammer(s, K, way, high=0., r=8.)
    T = Spline(h.k, h.P)

    def eye(b):
        j, u, t, _ = h.last(b)
        g, e = 1 - math.exp(-(b - b0) * 3.2), smooth(lin(b, b1 - 1.1, b1))
        a = lerp(1.05, -.55, smooth(lin(b, b0, b1))) + .10 * math.sin((b - b0) * PI)     # round it in one long bend, as a drone does
        far, up = lerp(128., 74., g) + 30 * e, lerp(98., 52., g) + 44 * e
        far *= 1 - .06 * math.exp(-t * 16)
        c = T(b)
        lean = -.16 * math.cos((b - b0) * PI) * g * (1 - e)
        return Eye(c + np.array([far * math.sin(a), up - 1.5 * math.exp(-t * 26), far * math.cos(a)]), to=c + (0, 9. + 10 * e, 0), fov=k.get("fov", 45.), roll=lean + .04 * math.exp(-t * 18) * (1 if j % 2 else -1))
    bands = lambda b: [E("low", b)] * 9 + [E("bass", b)] * 9 + [min(1.5, E("lead", b) * 1.6)] * 8
    first = lambda b: 1 + 1.2 * math.exp(-max(b - b0, 0) * 5)
    lit = lambda b: 900. * lin(b, b1 - 1., b1) ** 2.6

    def look(b, i):
        j, _, t, _ = h.last(b)
        q = h.P[j]
        w = 7 + 26 * math.exp(-t * 6.5) * first(b) + lit(b)
        return h.ring(b, .8 * first(b), speed=330., wide=2.4, fade=7.5) | sings(E, b, *k.get("sky", (.25, 1.9))) | dict(EQ=k.get("eq", .46), GLINT=.15, LAMP=.35 + .5 * E("bass", b) + 1.4 * lin(b, b1 - 1, b1), WIN=1.5 + 1.8 * E("bass", b), SATUR=.55,
            WIRE=1., WI=(.08, .95 + .55 * math.exp(-t * 14), .70), WTH=2.8, WFAR=.55, WX=q[0], WZ=q[2], WRAD=w, LITR=w, LITX=q[0], LITZ=q[2]) | (k["lit"](b) if "lit" in k else {})
    jump = h.jump(k.get("hop", 20.))
    bend = lambda b: tuple(v * (first(b) if n_ == 8 else 1) for n_, v in enumerate(jump(b)))
    return aerial(s, b0, b1, eye, "town", bend=bend, bangs=notes(s, eye, E.hits("lead", b0, b1 - .1, .16), colours=((0, 3),)) if k.get("shells", False) else (), houses=bands, look=look, shine=.5, GROW=.735)


def steps(b, hits, soft=.016):
    """How many of the hits have been: a stair with quick steps."""
    return sum(1 - math.exp(-(b - h) / soft) for h in hits if b >= h)


def arrival(s, b0=31., b1=32., goal=(70., 58.)):
    """The country from space. The beat runs out, and every hit of it throws us a step nearer and sends a ring of light out over the islands from the town. Then a dark chord: the colours go out, a drawing in green wire is left, and while the noise swells we fall into it, faster and faster, through rings that close in on the town."""
    H = [31 + q / 16 for q in (0, 2, 4, 6, 7)]
    half = 31.5

    def warp(b):
        if b < half:
            return .10 * steps(b, H) - .02 + .012 * (b - b0) * 8
        return .765 + .235 * lin(b, half, b1) ** 1.7
    e_, _ = country(0., 1., high=(62000., 96.), over=(-7000., 13500.), down=(goal[0] - 4, goal[1] + 6), fov=(34., 52.), turn=-.16)
    eye = lambda b: e_(warp(b))
    E = ears(s)
    since_ = lambda b: b - max([h for h in H if h <= b + 1e-6] or [b])

    def shore(b, i):
        t, y = since_(b), eye(b).p[1]
        return dict(CONT=.75 + 1.5 * math.exp(-t * 26), CONTD=100., CO=GOLD, SHA=2.6 * math.exp(-t * 10), SHR=y * (.05 + 5.2 * t), SHW=y * (.022 + .12 * t), SH=(1.2, .80, .30), SX=goal[0], SZ=goal[1])
    aerial(s, b0, half, pumped(eye, closer(s, H, .05, .05)), "map", detail=2., look=shore, GROW=.735, kick=0.)

    def draw(b, i):
        u = lin(b, half, b1)
        y = eye(b).p[1]
        q = 1 - ((b - half) * 8 * (1 + u)) % 1
        return dict(WX=goal[0], WZ=goal[1], WTH=2.4, WFAR=1.3, WI=(.08, .90 + .4 * E("lead", b), .58 + .15 * u), H=(0., .012 + .03 * u, .012 + .025 * u), SHA=1.5 * (1 - q) ** .5, SHR=y * 1.15 * q, SHW=y * .022, SH=(.16, 1.3, .95), SX=goal[0], SZ=goal[1])
    aerial(s, half, b1, eye, "wire", detail=2., expo=1.8, look=draw, kick=0.)
    return s


def wall_x(y, z):
    """How far to the west the rock of Kallur reaches at this height."""
    for x in np.arange(-3860., -3300., 6.):
        if float(ground(x, z)) >= y:
            return float(x)
    return -3480.


def along_the_wall(s, b0=36., b1=39.6875, **k):
    """More drums, and the wildest place there is: along the west wall of Kallur. The ball drives into the rock on every kick; the golden lines of height climb a step with every drum."""
    D.go("kallur")
    n, E = b1 - b0, ears(s)
    keys = [(0., (-3655., 505., -38560.), (-3530., 330., -39050.)), (.2, (-3650., 415., -38890.), (-3560., 250., -39380.)), (.42, (-3700., 265., -39230.), (-3600., 170., -39720.)), (.62, (-3695., 150., -39560.), (-3560., 130., -40050.)),
            (.82, (-3640., 96., -39880.), (-3600., 120., -40380.)), (1., (-3640., 130., -40090.), (-3640., 150., -40600.))]
    e_ = path(s, b0, [(q[0] * n, q[1], dict(to=q[2], fov=50.)) for q in keys], bank=.0, soft=.06, k=.4)
    K = [b0 + j / 4 for j in range(int(n * 4) + 2)]
    spots = []
    for h in K:
        e = e_(min(h, b1))
        q = e.p + e.R[2] * k.get("far", 165.) + np.array([0, -14., 0])
        spots.append((wall_x(q[1], q[2]), q[1], q[2]))
    h = Hammer(s, K, places=spots, high=k.get("high", 84.), r=k.get("r", 29.), place="kallur", up=(-1., .16, 0.))
    low = [q for q in E.hits("low", b0, b1, 1.4)]
    eye = lambda b: (lambda e: Eye(e.p, R=e.R, fov=e.fov * (1 - .05 * math.exp(-h.last(b)[2] * 20)), k=e.k))(e_(b))

    def look(b, i):
        q = max([math.exp(-(b - x) * 24) for x in low if x <= b + 1e-6] or [0.])
        return CLIFF | sings(E, b, .55, 2.2, AUY=.20) | h.ring(b, 1.5, speed=900., wide=8.) | dict(CONT=.80 + .5 * E("bass", b) + 1.3 * q, CONTPH=.25 * steps(b, low))
    return aerial(s, b0, b1, eye, "isles", place="kallur", detail=2., bangs=notes(s, eye, E.hits("lead", b0, b1 - .1, .16), y=(.95, 1.15, 1.0, 1.2), left=-.75, right=.35, far=420., size=105., colours=((0, 3),)), look=look, shine=.4, GROW=.735, SHA=SHINE["ice"], SHB=SHINE["ice"], kick=0.)


def over_the_edge(s, b0=39.6875, b1=40., hits=None):
    """The fill: four snares, and with every one of them we drop a quarter of the way down the wall."""
    hits = hits or [39 + q / 16 for q in (11, 13, 14, 15)]
    e_ = path(s, 0., [(0, (-3428, 392, -39794), dict(to=(-3585, 250, -39800), fov=56)), (.30, (-3490, 344, -39800), dict(to=(-3590, 90, -39800), fov=58)), (.66, (-3552, 190, -39800), dict(to=(-3680, 0, -39794), fov=60)), (1., (-3680, 50, -39786), dict(to=(-4000, 20, -39760), fov=54))], bank=.0, soft=.06)
    warp = lambda b: .06 + .20 * steps(b, hits, .010) + .06 * lin(b, b0, b1)
    eye = lambda b: e_(warp(b))
    return aerial(s, b0, b1, pumped(eye, closer(s, hits, .07, .04)), "isles", place="kallur", detail=2., look=lambda b, i: CLIFF | dict(CONT=1.7, CONTD=22., AUR=1.2), GROW=.735, SHA=SHINE["ice"], SHB=SHINE["ice"], kick=0.)


def little_planet(s, b0=40., b1=44., gone=()):
    """Everything is running now, so here is everything: the whole town as a little planet with the northern lights round it. Its houses are the bars of the song, so it wears a crown that dances; on every kick they hop away in a ring from the middle, the hats turn it, tick by tick, and it rolls away under us."""
    E = ears(s)
    K = [b0 + j / 4 for j in range(int((b1 - b0) * 4) + 1)]
    mid = lambda b: np.array([lerp(30., -26., lin(b, b0, b1)), lerp(34., -52., lin(b, b0, b1))])
    h = Hammer(s, K, [(*mid(q), 0.) for q in K], high=0., r=7.6)
    hats = [b0 + j / 16 for j in range(int((b1 - b0) * 16))]
    toms = [x for x in E.hits("low", b0, b1, 1.4) if min(abs(x - k_) for k_ in K) > .03]

    def eye(b):
        u = lin(b, b0, b1)
        j, _, t, _ = h.last(b)
        c = mid(b)
        return Eye((c[0] + .01, 62. - 5 * math.exp(-t * 14), c[1]), pitch=-PI / 2 + .015 + .16 * math.sin((b - b0) * PI / 2), yaw=.6 + .052 * steps(b, hats, .010) + .035 * steps(b, K, .02) + 1.1 * steps(b, gone, .05), fov=shrunk(b, lerp(112., 98., smooth(u)) * (1 + .055 * math.exp(-t * 16))))

    def shrunk(b, f):
        """On every one of the last hits it is a step smaller. f: half the angle across the picture."""
        size = 1 / math.tan(math.radians(f) / 2) * math.exp(-.85 * steps(b, gone, .022))
        return math.degrees(2 * math.atan(1 / size))
    bands = lambda b: [E("low", b)] * 9 + [E("bass", b)] * 9 + [min(1.5, E("lead", b) * 1.6)] * 8
    return aerial(s, b0, b1, eye, "map", reflect=False, bend=h.jump(24., 30., 420., 5.), houses=bands, look=lambda b, i: sings(E, b, .06, .30, AUY=.10) | h.ring(b, 1.8, speed=560., wide=8., fade=5.) | dict(EQ=1.15), GROW=.735, kick=0.)


def fold_up(s, b0=44., b1=47.):
    """The town folds up over the harbour, a notch further with every kick; when the drums leave and only the chord is left it closes above us."""
    E = ears(s)
    K = [b0 + j / 4 for j in range(int((b1 - b0) * 4) + 1)]
    R = [1500., 1000., 740., 590., 480., 400., 340., 295., 260., 232., 208., 186., 160.]
    h = Hammer(s, K, [(6., 116.)] * len(K), high=44., r=21.)

    def radius(b):
        j = min(int(np.searchsorted(K, b + 1e-6)) - 1, len(R) - 2)
        j = max(j, 0)
        t = b - K[j]
        w = 1 - math.exp(-t / .028) * math.cos(t * 46)
        return math.exp(lerp(math.log(R[j]), math.log(R[j + 1]), w))
    f = lambda b: smooth(lin(b, b0, b1))
    g = lambda b: smooth(lin(b, b0 + 2.35, b1))

    def eye(b):
        t = h.last(b)[2]
        return Eye((-34 + 34 * f(b), 60 - 16 * f(b) + 46 * g(b) - 1.5 * math.exp(-t * 24), 236 - 56 * f(b) - 20 * g(b)), to=(12, 42 + 22 * f(b) + 46 * g(b), -40 + 20 * g(b)), fov=50 * (1 + .035 * math.exp(-t * 16)), roll=-.42 * g(b))
    return aerial(s, b0, b1, eye, "town", reflect=False, bend=lambda b: (1., 20., 40., 0., -1., 0., radius(b), 4.2, 0., 0., 40., 0., .02, 0.), houses=lambda b: [E("low", b)] * 9 + [E("bass", b)] * 9 + [min(1.5, E("lead", b) * 1.6)] * 8, look=lambda b, i: h.ring(b, 1.5, wide=5.) | dict(EQ=.9), GROW=.735, kick=0.)


def clock(s, b0=47., b1=48.):
    """The church clock. Kick, clap, then nothing but a rising chord: everything is a drawing in the dark. On each of the four hits the hand jumps a minute; the last one is midnight."""
    hits = at(47, 12, 13, 14.5, 15.5)
    n_ = np.array([math.sin(math.radians(12.)), 0., math.cos(math.radians(12.))])
    C = np.array([CHURCH[0], 30.1, CHURCH[2]]) + n_ * 3.9
    side = np.array([n_[2], 0., -n_[0]])

    def eye(b):
        n = steps(b, hits, .010)
        u = lin(b, b0, hits[0])
        z = 13. - 3.4 * (1 - math.exp(-(b - b0) * 12)) - 1.6 * steps(b, [b0 + .25], .012) - .5 * u - .36 * n
        return Eye(C + n_ * z + side * (.8 * (1 - u) * math.cos(b * 9)) + (0, .4 * (1 - u), 0), to=C, fov=21., k=.2, roll=.05 * (1 - u) + .06 * math.sin(n * PI / 2) * (n > 0))

    def look(b, i):
        n = sum(b >= h for h in hits)
        k = max([math.exp(-(b - h) * 20) for h in [b0, b0 + .25] + hits if b >= h] or [0.])
        quiet = lin(b, b0 + .02, b0 + .2) * (1 - (n > 0))
        a = np.asarray((1.15, .50, .06) if n else (.10, .12, 1.3), float)
        return dict(HOURS=11 + (56. + n) / 60, MINUTES=56. + n, FLOOD=.05 + .16 * k, MC=tuple(a * (.20 + .5 * k)), A=tuple(np.array((.05, .01, .30)) * (1 - .4 * quiet) + .22 * k * a), LAMP=1., WIN=1.)
    return aerial(s, b0, b1, eye, "disco", look=look, kick=0.)


# the lamps of the ball in the shapes the old demos loved: 384 of them
def shapes_():
    n = 384
    k = np.arange(n)
    v, w = np.arccos(1 - 2 * (k + .5) / n), PI * (1 + 5 ** .5) * (k + .5)
    ball = np.stack([np.sin(v) * np.cos(w), np.cos(v), np.sin(v) * np.sin(w)], 1)
    i, j = np.divmod(k, 16)
    u, q = TAU * i / 24, TAU * j / 16
    ring = np.stack([(.78 + .34 * np.cos(q)) * np.cos(u), (.78 + .34 * np.cos(q)) * np.sin(u), .34 * np.sin(q)], 1)
    f, m = np.divmod(k, 64)
    x, y = m // 8 / 3.5 - 1, m % 8 / 3.5 - 1
    o = np.ones(n)
    cube_ = np.select([(f == g)[:, None] for g in range(6)], [np.stack(c, 1) for c in ((x, y, o), (x, y, -o), (x, o, y), (x, -o, y), (o, x, y), (-o, x, y))]) * .56
    strand, m = np.divmod(k, 128)
    a = m / 128 * TAU * 1.6 + strand * TAU / 3
    helix = np.stack([.52 * np.cos(a), (m / 63.5 - 1) * 1.05, .52 * np.sin(a)], 1)
    p2 = TAU * k / n
    r2 = .62 + .26 * np.cos(3 * p2 * 8)
    knot = np.stack([(.68 + .30 * np.cos(3 * p2)) * np.cos(2 * p2), (.68 + .30 * np.cos(3 * p2)) * np.sin(2 * p2), .42 * np.sin(3 * p2)], 1) * .86 + ball * .12
    return [ball, ring, cube_, helix, knot]


SHAPES = shapes_()


def singer(s, b0, b1, middle, R=44., size=1.9, order=(3, 1, 2, 4), glow=1.0, near=(1.1, .60, .10), far=(.55, .16, 1.2), start=True, gone=None, left=.03):
    """The ball has burst, and its lamps sing the melody: with every bar another figure, with every note a leap; they swell with the voice and kick outwards with the drum. gone: from this bar on they fall back into the ball."""
    E = ears(s)
    V = [h for h in E.hits("voice", b0, b1, .12)]
    K = [v / 4 for v in s.kicks if b0 - .01 <= v / 4 < b1]
    changes = []
    for j in range(int(math.ceil(b1 - b0))):
        c = b0 + j
        near_ = [v for v in V if c - .01 <= v < c + .5]
        changes.append(c if j == 0 else (near_[0] if near_ else c))
    M = middle if callable(middle) else (lambda b, p=np.asarray(middle, float): p)

    def rows(b, i):
        j = max(sum(b >= c for c in changes) - 1, 0)
        t = b - changes[j]
        w = 1 - math.exp(-t * 13) * math.cos(t * 30)
        A, B = SHAPES[order[(j - 1) % len(order)]], SHAPES[order[j % len(order)]]
        P = B if j == 0 else A + (B - A) * w
        lk = max([math.exp(-(b - k_) * 14) for k_ in K if k_ <= b + 1e-6] or [0.])
        lv = max([math.exp(-(b - v) * 9) for v in V if v <= b + 1e-6] or [0.])
        v = E("voice", b)
        grow = (.84 + .20 * v + .14 * lv + .16 * lk) * R
        if start:
            grow *= 1 - .92 * math.exp(-(b - b0) * 11) * math.cos((b - b0) * 16)
        if gone is not None:
            grow *= 1 - (1 - left) * smooth(lin(b, gone, gone + .16))
        a, e_ = TAU * (.16 * (b - b0) + .11 * steps(b, V, .03)), .5 + .35 * math.sin(b * 1.7)
        if gone is not None and b > gone:
            a += TAU * 5. * (b - gone) ** 2
        ca, sa, ce, se = math.cos(a), math.sin(a), math.cos(e_), math.sin(e_)
        x, y, z = P[:, 0] * ca + P[:, 2] * sa, P[:, 1], -P[:, 0] * sa + P[:, 2] * ca
        y, z = y * ce - z * se, y * se + z * ce
        d = np.clip(z * .5 + .5, 0, 1)[:, None]                # the lens stands in the south: z is towards us
        c = np.asarray(far, float) * (1 - d) * .42 + np.asarray(near, float) * d ** 1.4 * 1.1
        q = np.asarray(M(b), float) + np.stack([x, y, z], 1) * grow
        o = np.full((len(q), 1), 1.)
        return np.concatenate([q, o * size * (.66 + .52 * d) * (.85 + .35 * lv + .2 * lk), c * (.40 + .34 * v + .30 * lv), o * glow], 1)
    return rows


def party(s, b0=48., b1=52.):
    """Midnight. The whole town stands on the quay, and out of the harbour come the lamps and begin to sing."""
    E = ears(s)
    c = np.array([-6., 50., 72.])
    K = [v / 4 for v in s.kicks if b0 - .01 <= v / 4 < b1]
    h = Hammer(s, K, [(c[0], c[2] - 20)] * len(K))
    eye = lambda b: Eye((-46 + 7 * (b - b0), 7. + .5 * (b - b0), 126.), to=c + (0, -7, 0), fov=47.)
    flower = [(b0, (150, 200, -120), "chrys", 270, (1, 2), dict(n=420, power=4.2, rise=False, seed=5)), (b0 + .03, (30, 235, -210), "peony", 150, (2, 2), dict(n=260, power=3.2, rise=False, seed=8))]
    flower += notes(s, eye, E.hits("lead", b0 + .5, b1, .2), colours=((1, 2),), y=(1.1,), size=130.)
    aerial(s, b0, b1, pumped(eye, closer(s, K, .045)), "disco", dots=0., bangs=flower, bend=h.jump(15.), sign=singer(s, b0, b1, c), look=lambda b, i: sings(E, b, .35, 2.0, AUY=.55) | dict(GLINT=.3), CROWD=1., ARMS=.85, JUMP=1., kick=0.)
    bang(s, b0, 1.)
    return s


def dome(s, b0=52., b1=56.):
    """The melody again, and now the town itself stands up and closes over the party: a golden dome of streets, the lamps in the middle of it. In the end one long deep note: only the drawing is left, and the coil of lamps winds itself up like a spring."""
    E = ears(s)
    hold = b1 - .5
    c = np.array([-2., 58., 104.])
    K = [v / 4 for v in s.kicks if b0 - .01 <= v / 4 < b1]
    Rk = lambda b: 172. + 900 * math.exp(-(b - b0) * 7) - 16 * max([math.exp(-(b - k_) * 12) for k_ in K if k_ <= b + 1e-6] or [0.])
    eye = lambda b: Eye((-26 + 10 * (b - b0), 9., 200 - 6 * (b - b0)), to=(6, 60, 60), fov=52., roll=.05 * math.sin(PI * (b - b0) / 2))

    def look(b, i):
        if b < hold:
            return dict(DOTR=200.)
        u = lin(b, hold, b1)
        return dict(WIRE=1., WI=(.08, .95 + .5 * u, .72), WTH=3., WFAR=.8, WX=c[0], WZ=c[2], WRAD=.6, LITR=.6, LITX=c[0], LITZ=c[2])
    aerial(s, b0, b1, pumped(eye, closer(s, K, .04)), "town", reflect=False, bend=lambda b: (1., 20., 40., 0., -1., 0., Rk(b), 4.4, 0., 0., 40., 0., .02, 0.), sign=singer(s, b0, b1, c, R=58., size=2.3, order=(4, 2, 1, 3), start=False, near=(.16, .80, 1.2), far=(.40, .16, 1.2), gone=hold, left=.66),
           look=look, CROWD=1., ARMS=.85, JUMP=1., kick=0., GROW=.735)
    return s


def again(s, b0=56., b1=58.):
    """And out it all comes: the colours run out of the ball over the whole dome, the lamps burst out of it once more, bigger than ever, and fall back into it for the count down."""
    E = ears(s)
    c = np.array([-2., 58., 104.])
    K = [v / 4 for v in s.kicks if b0 - .01 <= v / 4 < b1]
    Rk = lambda b: 172. - 22 * max([math.exp(-(b - k_) * 12) for k_ in K if k_ <= b + 1e-6] or [0.])
    eye = lambda b: Eye((-20 + 26 * lin(b, b0, b1), 9., 184 - 8 * lin(b, b0, b1)), to=(4, 58, 60), fov=54., roll=.07 * math.sin(PI * (b - b0)))

    def look(b, i):
        w = 1400 * lin(b, b0, b0 + .34) ** 1.5
        o = dict(DOTR=200., LAMP=1.6 + 1.2 * E("voice", b), WIN=2.6 + 2. * E("voice", b))
        return o if b > b0 + .36 else o | dict(WIRE=1., WI=(.08, 1.4, 1.), WTH=3., WFAR=.8, WX=c[0], WZ=c[2], WRAD=max(w, .6), LITR=max(w, .6), LITX=c[0], LITZ=c[2])
    aerial(s, b0, b1, pumped(eye, closer(s, K, .05)), "town", reflect=False, dots=0., ball=dict(at=tuple(c), r=lambda b: 0. if b < b1 - .10 else 24. * lin(b, b1 - .10, b1 - .04)), bend=lambda b: (1., 20., 40., 0., -1., 0., Rk(b), 4.4, 0., 0., 40., 0., .02, 0.),
           sign=singer(s, b0, b1, c, R=62., size=2.6, order=(1, 4), gone=b1 - .18), look=look, CROWD=1., ARMS=.85, JUMP=1., kick=0., GROW=.735, SHA=SHINE["violet"], SHB=SHINE["violet"])
    bang(s, b0, .8)
    return s


def tube(s, b0=56., b1=58.):
    """Everything on: a flight through the town rolled up into a tube, streets all around, after the ball, which strikes on every kick."""
    E = ears(s)
    K = [v / 4 for v in s.kicks if b0 - .01 <= v / 4 < b1]
    last = lambda b: b - max([k_ for k_ in K if k_ <= b + 1e-6] or [b0])
    u = lambda b: lin(b, b0, b1) * .5 + .012 * steps(b, K, .03)
    e = lambda b: Eye((-330 + 330 * u(b), 215, 40), to=(300, 225, 38), fov=62 * (1 - .05 * math.exp(-last(b) * 16)), roll=1.5 * u(b) + .05 * steps(b, K, .03))
    ball = dict(at=lambda b: e(b).p + e(b).R[2] * (62. + 34 * math.exp(-last(b) * 9)), r=lambda b: 17. * (.85 + .45 * E("bass", b)))
    return aerial(s, b0, b1, e, "town", reflect=False, ball=ball, dots=2.5, bend=lambda b: (1., 20., 40., 0., -1., 0., 225. - 14 * math.exp(-last(b) * 12), 6.1, 0., 0., 40., 0., .02, 0.), look=lambda b, i: dict(DOTR=220., LAMP=1.6 + 1.6 * E("voice", b), WIN=3. + 3. * E("voice", b)), GROW=.735, SHA=SHINE["ice"], SHB=SHINE["ice"], kick=0.)


# ---------------------------------------------------------------- what the lamps write
def cast(text, font, pitch, tall=1., track=0.):
    """Letters made of lamps, `pitch` of the type size apart; tall: that much taller than drawn. Rows: across, up (0: the base line), letter."""
    f = ImageFont.truetype(str(Path(__file__).resolve().parents[2] / "common" / "xmas" / "fonts" / font), 400)
    k, base, out, x = 400 * pitch, 100 + f.getbbox("H")[3], [], 0.
    for j, ch in enumerate(text):
        w = f.getlength(ch)
        im = Image.new("L", (int(w) + 240, 760))
        ImageDraw.Draw(im).text((100, 100), ch, font=f, fill=255)
        a = np.asarray(im, np.float32) / 255
        for r in range(int(-160 * tall / k), int(420 * tall / k)):
            for c in range(-2, int(w / k) + 3):
                X, Y = 100 + (c + .5) * k, base - (r + .5) * k / tall
                x0, x1, y0, y1 = int(X - k / 2), int(X + k / 2) + 1, int(Y - k / 2 / tall), int(Y + k / 2 / tall) + 1
                if x0 >= 0 and y0 >= 0 and x1 <= a.shape[1] and y1 <= a.shape[0] and a[y0:y1, x0:x1].mean() > .5:
                    out.append((x + c + .5, r + .5, j))
        x += math.ceil(w / k + track)
    out = np.array(out, float)
    out[:, 0] -= out[:, 0].min() - .5
    return out, float(out[:, 0].max() + .5)


def wheel(ro, ri):
    """A ring of lamps, a cell apart, from the radius ri to ro."""
    out = []
    n = max(1, int(round(ro - ri)))
    for r in np.linspace(ri + .5, ro - .5, n):
        m = int(round(TAU * r))
        a = (np.arange(m) + .5 * (len(out) % 2)) / m * TAU
        out += [(r * math.cos(v), r * math.sin(v)) for v in a]
    return np.array(out, float)


class Lights:
    """Lamps that the ball throws out and that become letters in the air, every one complete on its own drum hit.
    parts: rows of (places in the sign, metres across and up; the bar it is complete on; colour at the foot, at the head). from_: bar -> where the ball is."""

    def __init__(self, s, parts, at_, towards, from_, r=12., flight=(.26, .50), size=1.3, seed=5, glow=1.05, burst=26.):
        self.s, self.at, self.size, self.glow, self.burst = s, np.asarray(at_, float), size, glow, burst
        self.f = unit(np.asarray(towards, float) - self.at)
        self.r = unit(np.cross((0, 1, 0), self.f))
        self.u = np.cross(self.f, self.r)
        self.hits = np.array([q[1] for q in parts], float)
        self.X, self.Y = (np.concatenate([np.asarray(q[0], float)[:, a] for q in parts]) for a in (0, 1))
        self.L = np.concatenate([np.full(len(q[0]), j) for j, q in enumerate(parts)])
        C = []
        for p, _, lo, hi in parts:
            y = np.asarray(p, float)[:, 1]
            h = np.clip((y - y.min()) / max(np.ptp(y), 1), 0, 1)[:, None]
            C.append(np.asarray(lo, float) * (1 - h) + np.asarray(hi, float) * h)
        self.C = np.concatenate(C)
        self.mid = np.array([[(np.min(q[0], 0)[a] + np.max(q[0], 0)[a]) / 2 for a in (0, 1)] for q in parts])
        self.n = len(self.X)
        rng = np.random.default_rng(seed)
        self.rnd = rng.random((self.n, 4))
        d = rng.normal(0, 1, (self.n, 3))
        self.d = d / np.linalg.norm(d, axis=1, keepdims=True)
        self.home = self.place(self.X, self.Y)
        self.go = self.hits[self.L] - (flight[0] + (flight[1] - flight[0]) * self.rnd[:, 0])
        t = np.linspace(self.go.min(), self.go.max(), 200)
        P = np.array([from_(v) for v in t])
        self.away = np.stack([np.interp(self.go, t, P[:, a]) for a in range(3)], 1) + self.d * r

    def place(self, x, y, z=0.):
        x, y, z = (np.asarray(v, float)[..., None] for v in (x, y, z))
        return self.at + self.r * x + self.u * y + self.f * z

    def where(self, b):
        """Where every lamp is and how far it has come: first it flies off as a spark, then it finds its letter."""
        u = np.clip((b - self.go) / (self.hits[self.L] - self.go), 0, 1)
        e = u ** 1.7
        e = e * e * (3 - 2 * e)
        spark = self.away + self.d * (self.burst * (.35 + .9 * self.rnd[:, 1]) * (1 - np.exp(-3.4 * u)))[:, None] + np.array([0, 1., 0]) * (6 * u - 16 * u * u)[:, None]
        return spark * (1 - e[:, None]) + self.home * e[:, None], u

    def hop(self, b, jumps, letter):
        """How high a letter is in the air, and how much bigger it is, with these jumps: (letters or None for all, bar, metres, how much bigger)."""
        dy, big = 0., 1.
        for who, at_, high, grow in jumps:
            t = b - at_
            if 0 <= t < 1.2 and (who is None or letter in who):
                dy += high * math.exp(-t * 5.) * abs(math.sin(t * 4 * PI)) * (1. if t < .25 else .55)
                big += grow * math.exp(-t * 9)
        return dy, big

    def __call__(self, b, i=None, jumps=()):
        s = self.s
        i = min(max(s.frame(b), 0), s.n - 1) if i is None else i
        p, u = self.where(b)
        on = u >= 1
        flash = np.exp(-np.maximum(b - self.hits[self.L], 0) / .05) * on
        k = float(s.Kslow[i])
        h = np.array([self.hop(b, jumps, j) for j in range(len(self.hits))])[self.L]
        mid, big = self.mid[self.L], h[:, 1]
        q = np.where(on[:, None], self.place(mid[:, 0] + (self.X - mid[:, 0]) * big, mid[:, 1] + (self.Y - mid[:, 1]) * big + h[:, 0]), p)
        run = .5 + .5 * np.sin(self.Y / 9. - b * TAU * .5 + self.X * .02)
        e = u[:, None] ** 3
        col = np.where(on[:, None], self.C * (.84 + .30 * run)[:, None] + flash[:, None] * np.array([1.3, 1.2, .9]), np.array([1., .74, .36]) * (1 - e) + self.C * e)
        light = np.where(on, self.glow * (1 + .20 * k + 1.2 * flash), 1.7 + 1.2 * u)
        light = np.where(u <= 0, 0., light)
        rad = np.where(on, self.size * big * (1 + .06 * k + .30 * flash), -self.size * (.42 + .30 * u))
        out = np.concatenate([q, rad[:, None], col, light[:, None]], 1)
        return out[out[:, 7] > 0]

    def trails(self, b, back=.05):
        p, u = self.where(b)
        o, _ = self.where(b - back)
        m = (u > .02) & (u < 1)
        c = (np.array([1., .70, .30]) * (1 - u[:, None] ** 3) + self.C * u[:, None] ** 3)[m] * 1.5
        n = int(m.sum())
        return np.concatenate([p[m], o[m], c, c * .02, np.full((n, 1), .8), np.full((n, 1), 1.6)], 1)


def finale(s, b0=58., at_=(-10., 118., 230.), seat=(-10., 44., 348.), cell=1.86, shine="violet", lit=dict(), **k):
    """The ball comes down, throws out letters on every hit, and lands in the sign: it is the zero of the year."""
    E_ = ears(s)
    gold, pale = ((1.0, .44, .05), (1.15, .86, .30)), ((1.0, .50, .08), (1.18, .92, .42))
    F1, F2, p = k.get("F1", "PaytoneOne-Regular.ttf"), k.get("F2", "TitanOne-Regular.ttf"), k.get("p2", .0520)
    two, w2 = cast("2", F2, p, 1.55)
    end, we = cast("27!", F2, p, 1.55, 2.3)
    high = two[:, 1].max() + .5
    old = end[end[:, 2] == 1]
    left, wide7 = old[:, 0].min() - .5, max(round(.70 * high), np.ptp(old[:, 0]) + 1)
    more = wide7 - (np.ptp(old[:, 0]) + 1)
    gx, gy = (v.ravel() + .5 for v in np.meshgrid(np.arange(wide7), np.arange(int(high))))
    ux, uy = gx / wide7, gy / high
    slant = .60 + (uy - .74) / .74 * .46                       # the left side of the stem
    seven = (uy > .745) | ((ux > slant) & (ux < slant + .37 + .03 * (uy > .5)))
    end = np.concatenate([end[end[:, 2] == 0], np.stack([gx[seven] + left, gy[seven], np.ones(int(seven.sum()))], 1), end[end[:, 2] == 2] + (more, 0, 0)])
    cell *= (w2 + high + 3 + we) / (w2 + high + 3 + we + more)
    we += more
    ro, ri, gap = high / 2 + .6, high / 2 - 2.5, 1.5
    w = w2 + gap + 2 * ro + gap + we
    top, wt = cast("Happy", F1, k.get("p1", .0448), k.get("t1", 1.50), k.get("g1", .8))
    x0 = -w / 2
    xr, yr = x0 + w2 + gap + ro, high / 2
    H = at(59, 0, 4, 8, 11, 12) + [60.25, 60.] + at(60, 8, 11, 12)
    up = high + k.get("lead", 9.6)                                            # the base line of the first line
    parts = [(np.stack([top[top[:, 2] == j, 0] - wt / 2, top[top[:, 2] == j, 1] + up], 1), H[j], *pale) for j in range(5)]
    parts += [(two[:, :2] + (x0, 0), H[5], *gold), (wheel(ro, ri) + (xr, yr), H[6], *gold)]
    parts += [(np.stack([end[end[:, 2] == j, 0] + x0 + w2 + 2 * gap + 2 * ro, end[end[:, 2] == j, 1]], 1), H[7 + j], *gold) for j in range(3)]
    lo, hi = 0., max(q[0][:, 1].max() for q in parts)
    parts = [((q[0] - (0, (lo + hi) / 2)) * cell, *q[1:]) for q in parts]
    s.sizes = dict(line1=wt, line2=w, high=hi, ring=(ro, ri))
    yr = (yr - (lo + hi) / 2) * cell
    xr = xr * cell
    r = (ri - .35) * cell
    at_, seat = np.asarray(at_, float), np.asarray(seat, float)
    f = unit(seat * (1, 0, 1) - at_ * (1, 0, 1))               # the sign stands upright
    side = unit(np.cross((0, 1, 0), f))
    kicks = [58., 58.25, 58.5, 58.6875, 58.875]

    def eye(b):
        w = float(np.mean([np.interp(b + d, [58, 59, 60, 61, 62, 63, 64.5], [.26, -.16, .12, .0, .04, -.04, .0]) for d in np.linspace(-.35, .35, 9)]))
        d = np.linalg.norm((seat - at_) * (1, 0, 1))
        c = at_ * (1, 0, 1)
        q = c + f * d * math.cos(w) + side * d * math.sin(w) + (0, seat[1], 0)
        return Eye(q, to=at_ + (0, k.get("lift", -16.), 0), fov=k.get("fov", 34.), k=.3, roll=-.10 * w)
    t = math.tan(math.radians(k.get("fov", 34.)))

    def fallen(b):
        """The ball comes down a step on every kick, right in front of the lens, hangs there while it writes, and drops into its place."""
        n = sum(1 - math.exp(-max(b - q, 0) / .05) * math.cos(max(b - q, 0) * 34) for q in kicks if b >= q) / len(kicks)
        e = eye(b)
        d = lerp(*k.get("gone", (34., 60.)), n)                # how far from the lens
        y = lerp(*k.get("fall", (1.45, -.12)), n)              # in half widths of the picture, 0: the middle
        p = e.p + e.R[2] * d + e.R[1] * (y * t * d) + np.array([0, 1., 0]) * 1.6 * abs(math.sin(PI * b * 4)) * (b > 59)
        home = at_ + side * xr + (0, yr, 0)
        u = lin(b, 59.76, 60.)
        return p * (1 - u * u) + home * u * u
    jumps = [((6,), 60., 5., .16)] + [(None, 61., 5., .05), (None, 62., 5., .05)] + [(None, q + v / 16, 2.8, .03) for q in (61, 62) for v in (4, 8, 11, 14)] + [(None, 63 + j / 4, 7., .06) for j in range(3)] + [(None, 64., 9., .08)]
    sign = Lights(s, parts, at_, at_ + f, fallen, r=r, size=cell * k.get("fat", .57))

    def ball(b):
        dy = sign.hop(b, jumps, 6)[0] if b >= 60 else 0.
        return fallen(b) + (0, dy, 0)
    aerial(s, b0, s.b1, pumped(eye, closer(s, H, .03, .08)), sign=lambda b, i: sign(b, i, jumps), lines=lambda b, i: sign.trails(b), ball=dict(at=ball, r=r, spin=.25), dots=6., expo=1.7, kick=0., GROW=.735,
        look=lambda b, i: dict(AUR=.18 + .40 * E_("voice", b), AUY=1.15, AU1=(.06, .92, .78), AU2=(.62, .14, 1.05)) | lit,
        bangs=[(b_, (x, y, -120.), "chrys", z, c, dict(n=200, power=2.6, seed=90 + j, rise=False)) for j, (b_, x, y, z, c) in enumerate(((62., -165, 800, 105, (0, 3)), (63., 185, 850, 105, (0, 3)), (64., 10, 900, 150, (0, 3))))],
        CROWD=k.get("crowd", 1.), ARMS=.85, JUMP=1., SHA=SHINE[shine], SHB=SHINE[shine], TREEL=k.get("glow", 1.1))
    q = Span(s, 60., s.b1).set(**(dict(ARMS=.55, TREEL=1.25) | k.get("ball", {})))
    bang(s, 60, .7); bang(s, 64, .5)
    return sign


def comedown_happy2027(s):
    """Six things, one after the other, and each turns into the next: a mountain, a town, a planet, a drop, a country, a ball."""
    from . import melt as M
    palette(s)
    M.mountain(s, s.b0 - .01, 40.)
    M.city(s, 40., 48.)
    M.drop(s, 48., 52.)
    M.country(s, 52., 58.)
    finale(s, 58.)
