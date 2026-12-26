"""Scenes seen from a racing drone over the real Torshavn and the Faroe Islands, for a Score.

Places are in metres: x to the east, z to the south, y up, from the middle of the harbour. Times are bars of the song."""
import math

import numpy as np

from . import drone as D
from .ctl import IDX, SH, SW, TALL
from .drone import Drone, Eye, KIND, Sky, View, basis, beat, fr, ground, last, lin, night, ramp, smooth, surge, unit
from .kernels import OY
from .score import Span, lerp
from .stage import FOCAL

PI, TAU = math.pi, 2 * math.pi
CHURCH, HOUSES, BALL = (-77.5, 27., -115.5), (74., 10., 62.), (18., 72., 46.)

MOOD = dict(
    town=dict(M=unit((.55, .60, .60)), MC=(.48, .55, .90), A=(.14, .17, .34), G=(.07, .06, .09), LAMP=4.2, WIN=7., FLOOD=.42, FOG=.02, CALM=1., GLINT=1., SEA=(.014, .042, .085)),
    disco=dict(M=unit((.55, .60, .60)), MC=(.20, .24, .46), A=(.065, .085, .20), G=(.04, .04, .07), LAMP=2.6, WIN=6., FLOOD=.34, FOG=.02, CALM=1., GLINT=1., SEA=(.012, .036, .080)),
    map=dict(M=unit((.55, .60, .60)), MC=(.16, .20, .40), A=(.05, .07, .16), G=(.03, .03, .05), LAMP=5.0, WIN=6., FLOOD=.5, FOG=.012, CALM=1.25, GLINT=1., SEA=(.012, .040, .085)),
    isles=dict(AUR=1.5, AUY=.20, MC=(.55, .70, .95), M=unit((.5, .6, -.4)), A=(.10, .20, .24), G=(.05, .08, .08), SEA=(.010, .046, .078), Z=(.010, .006, .045), H=(.020, .036, .12), LAMP=4., WIN=6., FOG=.010, GLINT=1., MOON=.8, STARS=0., CONT=1.5, CONTD=26., CO=(.10, .95, .80)),
    wire=dict(WIRE=1., WI=(.10, 1., .75), WX=20., WZ=20., STARS=0., LAMP=.0, WIN=5., A=(.02, .03, .04), MC=(.02, .03, .04), G=(.01, .01, .01), SEA=(.0, .010, .014), REFL=.8, FLOOD=.4, FOG=.004, WTH=2.4, WFAR=.34, Z=(0., 0., 0.), H=(.0, .006, .006), MOON=0.),
)


QUIET = dict(SNOW=0, STARF=0, SPOTS=0, CROWD=0, RIG=0, TOWN=0, FLI=0, REFL=0)            # what the studio adds by itself


def tint(s, c):
    """A colour of the song by its number, or as it is."""
    return np.asarray(s.look.hues[c % len(s.look.hues)] if isinstance(c, (int, np.integer)) else c, float)


def pin(C, e, pos, r, turn=0.):
    """Put the mirror ball where a ball of r metres would hang in the drone's picture. Says how far away it is; 0: out of sight."""
    v = e.R @ (np.asarray(pos, float) - e.p)
    d = float(np.linalg.norm(v))
    t = math.radians(e.fov)
    f = SW / 2 * (e.k + math.cos(t)) / math.sin(t) / max(v[2] + e.k * d, 1e-6)
    x, y, size = SW * e.cx + v[0] * f, SH * e.cy - v[1] * f, r * f * d / math.sqrt(max(d * d - r * r, r * r * .02))
    if v[2] < -.2 * d or x < -size or x > SW + size or y < -size or y > SH + size or d < r * 1.02:
        return 0.
    w = unit(np.asarray(pos, float) - e.p)
    C[[IDX[n] for n in ("CX", "CY", "DIST", "TY", "FOV")]] = x / SW - .5, y / SH - .53, 4., OY / (1 + .8 * (TALL - 1)), size * 4. / (.92 * FOCAL * 1.14)
    up = e.R @ np.array([0., 1., 0.])
    C[IDX["YAW"]], C[IDX["PITCH"]], C[IDX["ROLL"]] = 0., -math.asin(max(-1., min(1., w[1]))), math.atan2(up[0], up[1])
    C[IDX["SPIN"]] = turn - math.atan2(w[0], -w[2])
    return d


def air(s, b0, b1, eye, mood="town", place="town", look=None, bangs=(), ball=None, dots=0., lines=None, bend=None, detail=1., reflect=True, sea=0., far=90000., blur=.5, expo=1.8, over=None, kick=.045, hero=False, shine=1., sign=None, quads=None, slices=None, spec=None, tones=None, lamps=None, **ctl):
    """One shot of the drone. eye: bar -> drone.Eye. look: bar, frame -> changes of the light. bangs: see drone.Sky, in bars of the song.
    ball: dict(at=place or bar -> place, r=metres, spin=turns a bar) hangs the mirror ball in the picture. dots: how strongly it throws its lights on the town.
    over: paints on top of the light. kick: what a bass drum does to the lens. sign: bar, frame -> lamps in the air (see sign.py)."""
    q = Span(s, b0, b1).reset()
    s.scene = getattr(s, "scene", 0) + 1
    no, spb = s.scene, 4 * s.spb
    q.set(**{**QUIET, **ctl}, AERIAL=no)
    base, sky = night(s.look, **MOOD[mood]), Sky(bangs, spb, s.look.hues)
    if ball is not None:
        ball = dict(r=20., spin=.25, **{}) | ball
        ball["at"] = ball["at"] if callable(ball["at"]) else (lambda b, p=ball["at"]: p)
        size = ball["r"] if callable(ball["r"]) else (lambda b, r=ball["r"]: r)
    bar = lambda i: float(s.beat[min(max(i, 0), s.n - 1)]) / 4
    turned = lambda b: TAU * ball["spin"] * surge(b, .6)
    kicked = lambda i: 1 + kick * float(s.Kslow[min(i, s.n - 1)])

    def cam(i):
        e = eye(bar(i))
        e.fov = e.fov * kicked(i)
        return e

    def make(i):
        b = bar(i)
        k, sn = float(s.K[i]), float(s.S[i])
        o = dict(TIME=float(s.t[i]), BEAT=b * 4, PULSE=k, WIN=base["WIN"] * (.75 + .55 * k), LAMP=base["LAMP"] * (.88 + .30 * sn), AUPH=float(s.t[i]) * .5)
        shells, lights = sky(b, shine)
        if ball is not None:
            p, w = ball["at"](b), shine * (.8 + 1.0 * k)
            r = size(b)
            c = tint(s, int(b * 4)) * .55 * w if "light" not in ball else np.asarray(ball["light"](b, i), float) * shine
            lights = [[*p, *c, r * 2.2, 0]] + lights[:9]
            o.update(DOTX=p[0], DOTY=p[1], DOTZ=p[2], DOTPH=turned(b) / TAU, DOTN=15., DOTR=max(140., r * 7), DOTS=dots * (.55 + .75 * max(k, sn)))
        if lamps is not None:                                # lights of its own: rows of place, colour, how far
            lights = [[*p, *(np.asarray(c, float) * shine), r, 0] for p, c, r in lamps(b, i)] + lights[:8]
        if look is not None:
            o.update(look(b, i))
        two = np.asarray(s.look.hues if tones is None else [tones[j % len(tones)] for j in range(6)], np.float32)[:6]     # tones: the colours of the lights the ball throws
        D.lib.dot_colours(D.F.fp(np.ascontiguousarray(two)), len(two))
        v = View(place, cam(i), base.but(**o), cam(i - 2), shells, lights, () if lines is None else lines(b, i), None if bend is None else bend(b), sea, reflect, detail, far, None, over and (lambda: over(b, i)), expo, blur, s.spec[i] if spec is None else spec(b, i), None if sign is None else sign(b, i), None if quads is None else quads(b, i), None if slices is None else slices(b, i))
        if ball is not None:
            v.nearer = float(np.linalg.norm(np.asarray(ball["at"](b)) - v.eye.p))
        return v

    def fn(i, C):
        o = dict(world=((no, i >> 1), lambda: make(min(i | 1, s.n - 1))))
        if ball is not None:
            if not pin(C, cam(i), ball["at"](bar(i)), size(bar(i)) * (1 + .05 * float(s.Kslow[i])), turned(bar(i))):
                o["copies"] = []
        elif not hero:
            o["copies"] = []
        return o
    return q.extra(fn)


def own(s, b0, b1, make, **ctl):
    """A place, seen the way `make` says: bar, frame -> drone.View."""
    q = Span(s, b0, b1).reset()
    s.scene = getattr(s, "scene", 0) + 1
    no = s.scene
    q.set(**{**QUIET, **ctl}, AERIAL=no)

    def fn(i, C):
        j = min(i | 1, s.n - 1)
        return dict(world=((no, i >> 1), lambda: make(float(s.beat[j]) / 4, j)), copies=[])
    return q.extra(fn)


def paint(s, b0, b1, draw, hero=False, expo=1.6, **ctl):
    """An effect instead of a place. draw: bar, frame; it paints into the light. hero: the figure stands in front of it."""
    q = Span(s, b0, b1).reset()
    s.scene = getattr(s, "scene", 0) + 1
    no = s.scene
    q.set(**{**QUIET, **ctl}, AERIAL=no)

    def fn(i, C):
        j = min(i | 1, s.n - 1)
        o = dict(world=((no, i >> 1), lambda: View(None, draw=lambda: draw(float(s.beat[j]) / 4, j), expo=expo)))
        if not hero:
            o["copies"] = []
        return o
    return q.extra(fn)


# ==================================================================== flights: every one gives bar -> Eye
def path(s, b0, keys, **o):
    """keys: bars since b0, place, options (see drone.Drone)."""
    return Drone([(b0 + q[0], *q[1:]) for q in keys], bar=4 * s.spb, **o)


def orbit(b0, b1, centre, r, y, a0, a1, fov=46., roll=0., su=.0, aim=0., k=1., cy=.5):
    """Round and round something. Angles in turns, 0: from the south. r, y, fov: a number or (from, to)."""
    pair = lambda v: v if isinstance(v, tuple) else (v, v)
    r, y, fov = pair(r), pair(y), pair(fov)
    c = np.asarray(centre, float)

    def eye(b):
        u = (surge(b, su) - b0) / (b1 - b0)
        a = TAU * lerp(a0, a1, u)
        e = smooth(u)
        R = lerp(*r, e)
        return Eye((c[0] + R * math.sin(a), lerp(*y, e), c[2] + R * math.cos(a)), to=c + (0, aim, 0), roll=roll if not callable(roll) else roll(b), fov=lerp(*fov, e), k=k, cy=cy)
    return eye


def skim(s, b0, n=2., side=0.):
    """Two metres above the water, straight at the red houses, up over their turf roofs, and there is the town."""
    f = n / 2
    return path(s, b0, [(0, (-46 + side, 4.6, 212), dict(to=(60, 16, 60), fov=46)), (.62 * f, (0 + side, 2.6, 142), dict(to=(66, 15, 60), fov=46)), (1.15 * f, (30 + side * .5, 4.2, 92), dict(to=(70, 13, 48), fov=50)),
                        (1.5 * f, (36, 20., 58), dict(to=(20, 10, -40), fov=52)), (2 * f, (18, 44., 0), dict(to=(-60, 14, -130), fov=48))], bank=.8)


def chase(s, b0, keys, gap=42., up=9., r=13., hop=9., side=0., fov=48., bank=.10, lead=0., soft=.10, most=.42):
    """After the mirror ball. keys: bars since b0, places the ball flies through (its lowest height). It bounces on every beat; the drone keeps `gap` metres behind.
    Gives the lens and the ball for air()."""
    B = Drone([(b0 + q[0], q[1]) for q in keys], bar=4 * s.spb, bank=0.)
    dist = [0.]
    t = np.linspace(b0 - 1.5, b0 + keys[-1][0] + .5, 700)
    P = np.array([B.p(v) for v in t])
    L_ = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])

    def ball(b):
        p = np.array(B.p(b), float)
        p[1] += hop * abs(math.sin(PI * b * 4)) + r
        return p

    def seat(b):
        l = np.interp(b, t, L_) - gap
        p = np.array([np.interp(l, L_, P[:, a]) for a in range(3)])
        if l < 0:
            d = unit(P[1] - P[0])
            p = P[0] + d * l
        return p

    def eye(b):
        w = np.linspace(-soft, soft, 7)
        p = np.mean([seat(b + v) for v in w], axis=0)
        q = np.mean([B.p(b + v + lead) for v in w], axis=0)
        way = unit(q - p)
        right = unit(np.cross(way, (0, 1, 0)))
        a, c = seat(b - .12), seat(b + .12)
        push = (c - 2 * seat(b) + a) @ right / (.12 * 4 * s.spb) ** 2
        p = p + np.array([0, up, 0]) + right * side
        p[1] = max(p[1], ground(p[0], p[2]) + 3.)
        m = q + (0, r + hop * .45, 0)
        return Eye(p, to=m, roll=-most * math.tanh(push * bank / 9.8 / most), fov=fov if not callable(fov) else fov(b))
    return eye, dict(at=ball, r=r)


def salvo(s, b0, b1, every=.25, where=(0., 175., -90.), spread=(170., 45., 90.), size=130., kinds=("chrys", "peony", "ring", "chrys", "willow"), seed=0, colours=(0, 3, 1, 4, 2, 5), power=4.6, n=260, rise=False):
    """A shell on every so many bars, each in its own place."""
    out = []
    for j, b in enumerate(np.arange(b0, b1 - 1e-6, every)):
        r = np.random.default_rng(seed * 101 + j).uniform(-1, 1, 4)
        out.append((float(b), tuple(np.asarray(where) + np.asarray(spread) * r[:3]), kinds[(j + seed) % len(kinds)], size * (1 + .25 * r[3]), (colours[j % len(colours)], colours[(j + 2) % len(colours)]), dict(n=n, power=power, seed=seed * 37 + j * 7 + 3, rise=rise)))
    return out


def dive(s, b0, n=2., top=620., turns=1., to=(-52, 9., 92)):
    """Straight down on the lights of the town, turning like a drill, and out over the water at the last moment."""
    return path(s, b0, [(0, (-20, top, 10), dict(to=(-20, 0, 0), fov=50, roll=-TAU * turns)), (.55 * n, (-24, top * .42, 24), dict(to=(-22, 0, 14), fov=52, roll=-TAU * turns * .35)), (.84 * n, (-34, 60., 66), dict(to=(-24, 0, 20), fov=58)),
                        (n, to, dict(to=(60, 16, 30), fov=60)), (n + .5, (to[0] + 44, 8., to[2] - 10), dict(to=(80, 12, 40), fov=56))], bank=.0)


def storm(s, b0, b1, a=(-190., 135., 330.), z=(30., 175., -120.), down=.24, fov=50., every=.25, size=62., near=44., ahead=70., seed=0, colours=(0, 1, 3, 5, 2, 4), power=3.0, sway=16., n=230):
    """Straight through the fireworks, high over the town. Gives the lens and the shells for air()."""
    a, z = np.asarray(a, float), np.asarray(z, float)
    way = unit((z - a) * (1, 0, 1))
    side = np.cross(way, (0, 1, 0))
    where = lambda b: a + (z - a) * (surge(b, .5) - b0) / (b1 - b0)

    def eye(b):
        w = (b - b0) * 4 * PI / 2
        p = where(b) + side * sway * math.sin(w * .5) + np.array([0, 7. * math.sin(w * .37), 0])
        f = way * math.cos(down) - np.array([0, math.sin(down), 0]) + side * .10 * math.cos(w * .5)
        return Eye(p, R=basis(f, roll=-.30 * math.cos(w * .5)), fov=fov)
    out, kinds = [], ("peony", "chrys", "ring", "peony", "crackle", "chrys")
    r = np.random.default_rng(seed)
    for j, b in enumerate(np.arange(b0 - .5, b1 - 1e-6, every)):
        t = j * 2.4 + seed
        p = where(max(b, b0) + .30) + way * ahead * r.uniform(.5, 1.1) + side * near * math.cos(t) * r.uniform(.8, 1.3) + np.array([0, near * .8 * math.sin(t), 0])
        out.append((float(b), tuple(p), kinds[(j + seed) % len(kinds)], size * r.uniform(.8, 1.2), (colours[j % len(colours)], colours[(j + 1) % len(colours)]), dict(n=n, power=power, seed=seed * 31 + j * 5 + 1, rise=False)))
    return eye, out


def plunge(b0, b1, at_, top=640., end=17., turns=1.25, fov=(52., 60.)):
    """Straight down, turning like a drill, on something that hangs over the harbour, until it fills the picture."""
    c = np.asarray(at_, float)
    l0, l1 = math.log(top), math.log(end)

    def eye(b):
        u = lin(b, b0, b1)
        h = math.exp(lerp(l0, l1, u ** .92))
        a = TAU * turns * (1 - u) ** 1.4
        return Eye(c + (.10 * h * math.sin(a), h, .10 * h * math.cos(a) + .01), to=c, roll=a, fov=lerp(*fov, u))
    return eye


def masts(s, b0, n=2.):
    """Between the masts along the long pier."""
    f = n / 2
    return path(s, b0, [(0, (-262, 13., 72), dict(to=(-190, 7, 40), fov=54)), (.5 * f, (-206, 9.2, 52), dict(to=(-130, 7, 32), fov=54)), (1. * f, (-150, 8.6, 21), dict(to=(-80, 8, 40), fov=54)), (1.5 * f, (-98, 9., 49), dict(to=(20, 12, 20), fov=52)),
                        (2. * f, (-40, 14., 62), dict(to=(70, 14, 20), fov=50))], bank=.55, lead=.12)


def loop(s, b0, n=2.):
    """Up the church tower, over on its back, and round."""
    f = n / 2
    c = np.array(CHURCH)
    return path(s, b0, [(0, c + (30, -10, 74), dict(to=c + (0, -4, 0), fov=52)), (.55 * f, c + (9, 6, 27), dict(to=c + (0, 6, 0), fov=56)), (.95 * f, c + (3, 34, 12), dict(to=c + (0, 9, -2), fov=60, roll=.0)), (1.35 * f, c + (-8, 46, -14), dict(to=c + (0, 0, 0), fov=60, roll=PI * .5)),
                        (2. * f, c + (-34, 20, -46), dict(to=c + (0, 2, 0), fov=54, roll=PI))], bank=.0)


def planet(b0, b1, p=(40., 60., 40.), turns=.5, fov=(94., 76.), y=None, su=.5):
    """The whole town as a ball."""
    y = y or (p[1], p[1])

    def eye(b):
        u = (surge(b, su) - b0) / (b1 - b0)
        return Eye((p[0], lerp(*y, smooth(u)), p[2]), pitch=-PI / 2 + .015, yaw=TAU * turns * u, fov=lerp(*fov, smooth(u)))
    return eye


def well(b0, b1, p0=(-60., 9., -14.), p1=(-60., 9., -24.), turns=.6, fov=(84., 92.), su=.5):
    """Looking straight up: the town stands all round the rim, and the sky is the middle."""
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float)

    def eye(b):
        u = (surge(b, su) - b0) / (b1 - b0)
        return Eye(p0 + (p1 - p0) * u, pitch=PI / 2 - .03, yaw=.8 + TAU * turns * u, fov=lerp(*fov, smooth(u)))
    return eye


def fall(b0, b1, start=(-9000., 60000., 30000.), end=(-30., 260., 60.), fov=(34., 50.), turn=.25, tilt=1.):
    """Down from space to the harbour, every bit of time the same factor nearer."""
    a, z = np.asarray(start, float), np.asarray(end, float)
    l0, l1 = math.log(a[1]), math.log(z[1])

    def eye(b):
        u = lin(b, b0, b1)
        w = u * u * (3 - 2 * u) * .35 + u * .65
        y = math.exp(lerp(l0, l1, w))
        m = (y - z[1]) / (a[1] - z[1])                       # sideways it closes in as fast as it falls
        p = z + (a - z) * m
        p[1] = y
        return Eye(p, to=(z[0] + 1e-3, 0, z[2] - .35 * y * tilt - 1), roll=TAU * turn * (1 - w), fov=lerp(*fov, u))
    return eye


def lake(s, b0, n=2.5):
    """Low over the lake that seems to hang above the ocean, and over the edge."""
    f = n / 2.5
    return path(s, b0, [(0, (-23990, 40., -3300), dict(to=(-24150, 60, -900), fov=50)), (.9 * f, (-24040, 33.5, -2100), dict(to=(-24120, 60, -800), fov=52)), (1.7 * f, (-24090, 62., -1200), dict(to=(-24110, 90, -300), fov=54)),
                        (2.1 * f, (-24075, 140., -800), dict(to=(-24040, 60, 300), fov=56)), (2.5 * f, (-24010, 60., -430), dict(to=(-24300, 60, -700), fov=54))], bank=.5)


def cliffs(b0, b1):
    """The lighthouse at the end of the world."""
    return orbit(b0, b1, (-3560., 120., -40060.), (620., 300.), (60., 260.), .36, .86, fov=(44., 48.), aim=10.)


def peaks(b0, b1):
    """Tindholmur, five teeth in the sea."""
    return orbit(b0, b1, (-35150., 90., -6750.), (900., 430.), (20., 210.), .10, .52, fov=(40., 46.), aim=20.)
