"""Ready-made scenes for New Year's Eve. Every one brings its own camera, so that a cut is a list:

    play(s, [(bar, "name@place", way, options), ..., last bar])

place: town (above the streets), water (the harbour), crowd (the rave). way: which of the camera moves."""
import numpy as np

from .score import *          # noqa: F401,F403
from .score import PI, TAU, Span
from .kernels import OY
from .props import Tower
from . import midnight as M

# Camera moves by what they look at: share of the scene, yaw, pitch, distance, height, roll, how it gets there.
WAYS = dict(
    town=[[(0, -.6, -.10, 1.4, 1.15, .22, "cut"), (.45, -.1, .24, 4.3, 1.18, 0, "out"), (1, .9, .10, 2.9, 1.2, .10, "")],
          [(0, .2, .06, 1.9, 1.3, .15, "cut"), (.5, .9, .22, 4.2, 1.3, -.05, "out"), (1, 1.7, -.10, 3.3, 1.2, 0, "")],
          [(0, .35, .26, 4.8, 1.3, -.05, "cut"), (.5, -.1, .16, 4.2, 1.25, .05, ""), (1, -.55, .06, 3.5, 1.2, 0, "")],
          [(0, -.3, -.32, 2.7, 1.75, .10, "cut"), (1, .5, .05, 4.1, 1.35, -.06, "")]],
    water=[[(0, -.4, .02, 1.5, 1.15, .22, "cut"), (.5, -1.0, .08, 5.6, .72, 0, "out"), (1, -1.6, .10, 5.2, .75, 0, "")],
           [(0, -1.9, .10, 5.4, .75, 0, "cut"), (.5, -1.2, .15, 5.7, .65, .05, ""), (1, -.6, .06, 4.5, .92, 0, "")],
           [(0, 1.7, -.01, 4.7, .9, -.06, "cut"), (.5, 2.4, .12, 5.4, .7, 0, ""), (1, 3.2, .05, 4.5, .88, .04, "")],
           [(0, -.9, .05, 5.9, .62, 0, "cut"), (.5, .1, .12, 5.3, .6, .05, ""), (1, .6, .04, 5.8, .65, 0, "")]],
    crowd=[[(0, -.4, -.08, 1.4, 1.15, .22, "cut"), (.5, .3, .07, 4.8, 1.5, 0, "out"), (1, .5, .11, 4.1, 1.4, 0, "")],
           [(0, .3, .06, 4.3, 1.45, 0, "cut"), (1, -.4, .02, 4.6, 1.5, 0, "")],
           [(0, -.9, .08, 4.5, 1.5, .06, "cut"), (1, .2, .05, 4.1, 1.45, 0, "")],
           [(0, .6, .03, 4.4, 1.45, 0, "cut"), (.5, -.2, .10, 4.8, 1.5, -.05, ""), (1, -.8, .04, 4.2, 1.4, 0, "")],
           [(0, -.7, .04, 5.1, 1.75, 0, "cut"), (.5, .1, .08, 4.5, 1.65, .05, ""), (1, .5, .04, 4.9, 1.7, 0, "")]],
    glass=[[(0, .45, -.12, 2.8, 1.6, .10, "cut"), (.5, -.15, .04, 3.3, 1.35, -.05, ""), (1, -.55, .16, 2.6, 1.6, -.10, "")],
           [(0, -.4, .02, 3.5, 1.55, -.08, "cut"), (.5, .3, .08, 4.3, 1.45, 0, ""), (1, .0, -.05, 3.6, 1.55, .06, "")],
           [(0, .3, .02, 3.8, 1.5, .05, "cut"), (.5, -.35, .06, 4.3, 1.45, -.05, ""), (1, .2, -.06, 3.7, 1.55, 0, "")]],
    face=[[(0, -.55, -.10, 3.7, 1.2, -.08, "cut"), (.5, .30, .12, 3.2, 1.10, .06, ""), (1, .75, -.20, 2.4, .95, .14, "")],
          [(0, .6, .15, 4.2, 1.12, .12, "cut"), (1, -.35, -.05, 2.6, 1.12, -.10, "")]],
)
BEAMS = ("star", "cross", "fan", "cage", "sweep", "tunnel")
SCENES, MOVES = {}, {}


def key(bar, yaw, pitch, dist, ty, roll, how):
    return bar, how, dict(yaw=yaw, pitch=pitch, dist=dist, ty=ty, roll=roll, fov=1., cx=0., cy=0.)


def look(s, b0, b1, what, way=0, turn=0.):
    """One of the camera moves; every other time round the list it goes the other way."""
    W = WAYS[what]
    side = -1 if (way // len(W)) % 2 else 1
    return fly(s, [key(lerp(b0, b1, u), side * y + turn, p, d, ty, side * r, how) for u, y, p, d, ty, r, how in W[way % len(W)]])


def ground(s, b0, b1, place, way=0, sky=True, beams=True):
    """What the thing hangs over."""
    q = Span(s, b0, b1)
    on = place == "crowd"
    q.set(CROWD=1. * on, RIG=1. * on, ARMS=.8, JUMP=1.)
    if place == "water":
        M.harbour(s, b0, b1, dance_=.45)
    elif place == "town":
        M.overfly(s, b0, b1, (.5, .8, -.5, .3)[way % 4])
    elif on and beams:
        lasers(s, b0, b1, BEAMS[way % 6], .9)
    if sky:
        M.volley(s, b0 + .25, b1, 1., size=2.1, seed=way * 3 + int(b0), z=-5.5 if place != "town" else -6.5, up=.3 if place != "town" else .9)


def scene(what=None, sky=True):
    """what: which camera moves it takes; none if it brings its own."""
    def put(f):
        def go(s, b0, b1, place, way, **o):
            f(s, b0, b1, **{**(dict(way=way, place=place) if what is None else {}), **o})
            if what is not None:
                ground(s, b0, b1, place, way, sky)
                look(s, b0, b1, place if what == "place" else what, way)
        SCENES[f.__name__.rstrip("_")] = go
        return f
    return put


for _f in (punch, gulp, accordion, twister, slicer, equal, stomp, top, dance, bombs, voxel, M.belts, M.moons):
    scene("place")(_f)
for _f, _w in ((M.jive, "glass"), (M.hats, "crowd")):
    scene(_w)(_f)
MOVES.update(barrel=barrel, tilts=tilts, pendulum=pendulum, vertigo=vertigo, clockwork=clockwork, upside=upside, snaps=snaps)


# ---------------------------------------------------------------- before the drop

@scene("face")
def ticks(s, b0, b1, hits=None, left=None, crowd=False):
    """The clock jumps nearer to twelve on every hit and is there at the end."""
    hits = [b + d for b in np.arange(b0, b1 - 1e-6) for d in (0, .25, .75)] if hits is None else hits
    M.strike(s, b0, b1, left or .0092 * len(hits), hits, seconds=True, crowd=crowd)


@scene("face")
def rush(s, b0, b1, laps=5., crowd=False):
    """The hands go round faster and faster and stop at midnight."""
    M.strike(s, b0, b1, laps, power=2.4, crowd=crowd).set(ZPIV=OY)


@scene("glass", sky=False)
def shake(s, b0, b1):
    """Somebody is shaking the bottle."""
    M.cork(s, b0, b1, b1 + 9)


@scene()
def down(s, b0, b1, way, place, high=5.0, steps=None):
    """The ball comes down its cable a step at a time."""
    n = steps or int(round((b1 - b0) * 4))
    M.descend(s, b0, b1, high, n)
    ground(s, b0, b1, place, way)
    side = 1 if way % 2 else -1
    fly(s, [key(b0, side * .8, .10, 5.2, 1.9, 0, "cut"), key(lerp(b0, b1, .55), side * .1, .03, 4.8, 1.65, -.05, ""), key(b1, side * -.5, .06, 4.4, 1.4 if place != "water" else .95, 0, "")])


@scene()
def rise(s, b0, b1, way, place):
    """Straight up out of the streets on a rocket."""
    M.climb_out(s, b0, b1, speed=9. if b1 - b0 > .6 else 20., yaw=(-1.2 + .5 * way, -.7 + 1.1 * way) if b1 - b0 < .6 else (.3 * way, 1.4 + .3 * way), dist=(2.0, 3.0) if b1 - b0 < .6 else (2.4, 3.4))


@scene()
def suck(s, b0, b1, way, place, gap=1., shape="tree"):
    """Everything goes into one point."""
    implode(s, b0, b1, gap, yaw=(.4, 2.2) if way % 2 else (.0, 1.3), dist=(3.6, 1.4), shape=shape)
    if place == "water":
        M.harbour(s, b0, b1)


# ---------------------------------------------------------------- the drop, and the end

def drop(s, bar, b1, way=0, place="town", frm="tree", to="tree", size=3.8, hold_=2., back=2., last=False, cannon=True, dry=False, dye=None, menu=None):
    """It goes off like a shell, and every shell there is goes off with it. dry: none of those that rain down for a long time."""
    kw = dict(menu=("peony", "ring", "crackle", "star")) if dry else {}
    menu = menu or (("willow", "peony"), ("peony", "willow", "ring"), ("ring", "crackle", "peony"), ("palm", "willow", "peony"))[way % 4]
    base(s, bar, b1)
    ground(s, bar, b1, place, 0, sky=False)
    if last:
        M.burst(s, bar, 40, 0, 1.2, seed=way + 1, size=4.0, c=(3, 0, 2), menu=menu)
        M.barrage(s, bar + .1, 9, 1.1, size=2.6, seed=way + 3, z=-5.)
    else:
        M.burst(s, bar, hold_, back, seed=way + 1, size=size, menu=menu, frm=frm, to=to, c=dye or ((3, 0), (0, 2, 3), (1, 0), (2, 3))[way % 4])
        M.barrage(s, bar + .12, 6, 1., seed=way + 2, size=2.2, z=-5., **kw)
        if b1 - bar > 1.3:
            M.volley(s, bar + 1, b1, 1., size=2.1, seed=way, z=-5.5)
    if cannon:
        M.cannons(s, bar)
    side, wet = (-1 if way % 2 else 1), place == "water"
    n = min(1., (b1 - bar) * .55)
    path = [(bar, "cut", dict(yaw=side * .3, pitch=.0, dist=1.2, ty=1.15, roll=.22 * side, fov=1.32, cx=0, cy=0)), (bar + n, "out", dict(yaw=-side * .2, pitch=.07, dist=5.5 if wet else 4.8, ty=1.12, roll=0, fov=1., cx=0, cy=0))]
    if b1 - bar > n + .2:
        path += [key(b1, -side * .8, .10, 5.2 if wet else 4.2, .72 if wet else 1.35, 0, "")]
    fly(s, path)


@scene()
def again(s, b0, b1, way, place):
    """It goes off on every bar line."""
    base(s, b0, b1)
    ground(s, b0, b1, place, 0)
    for j, b in enumerate(np.arange(b0, b1 - 1e-6)):
        M.burst(s, b, 1.2, 2.4, 1.1, seed=j * 2 + 1 + way, size=2.9, menu=(("ring", "peony"), ("willow", "crackle"), ("palm", "ring"))[(j + way) % 3], c=((2, 0), (3, 1), (0, 4))[(j + way) % 3], flash=.4)
    look(s, b0, b1, place, way)


@scene()
def finale(s, b0, b1, way, place, hits=()):
    """Shell after shell over the town, for as long as it lasts."""
    twister(s, b0, b1)
    ground(s, b0, b1, place, way, sky=False)
    M.volley(s, b0 - .2, b1, .5, size=2.3, z=-6., seed=way)
    M.cannons(s, b0)
    if place == "crowd":
        M.fountains(s, [b + d for b in np.arange(b0, b1 - 1e-6) for d in (.25, .75)])
    look(s, b0, b1, place, len(WAYS[place]) - 1)


# ---------------------------------------------------------------- things

@scene("glass")
def clink(s, b0, b1):
    """Two glasses meet on every snare."""
    M.toast(s, b0, b1, [b + d for b in np.arange(b0, b1 - 1e-6) for d in (.25, .75)])


@scene()
def pop(s, b0, b1, way, place):
    """The cork, straight at the lens."""
    M.cork(s, b0 - .01, b1, b0, shake=0)
    ground(s, b0, b1, place, way)
    M.cannons(s, b0)
    side = -1 if way % 2 else 1
    m = b0 + min(1., (b1 - b0) * .5)
    fly(s, [(b0, "cut", dict(yaw=-.05, pitch=-.10, dist=1.9, ty=1.95, roll=0, fov=1., cx=-.10, cy=.08)), (m, "out", dict(yaw=-.45 * side, pitch=.04, dist=4.1, ty=1.45, roll=-.06, fov=1., cx=-.10, cy=0)), (b1, "", dict(yaw=-.9 * side, pitch=.12, dist=3.7, ty=1.5, roll=.06, fov=1., cx=-.06, cy=0))])


@scene()
def write(s, b0, b1, way, place, figure=None, hits=None):
    """Somebody draws with a sparkler: a star, a heart, a glass."""
    f = figure or ("star", "heart", "glass")[way % 3]
    n = 5 if f == "star" else 4
    hits = hits or [b0 + (b1 - b0) * .5 * j / 4 for j in range(n)]
    M.sparkler(s, b0, b1, hits, f, crowd=place == "crowd")
    ground(s, b0, b1, place, way, sky=False, beams=False)
    fly(s, [key(b0, .4, .03, 4.6, 1.02 if place == "water" else 1.25, .12, "cut"), key(lerp(b0, b1, .7), -.3, .05, 4.1, 1.0 if place == "water" else 1.2, -.05, ""), key(b1, .0, .0, 3.3, 1.12, 0, "")])


@scene()
def street(s, b0, b1, way, place):
    """After a rocket through the streets."""
    n = (b1 - b0) * 4
    side = -1 if way % 2 else 1
    M.street(s, b0, b1, [(3, side), (7, -side), (11, -side), (15, side)][:int((n + 1) // 4)] if n > 4 else [(2.5, side)])


@scene()
def swarm(s, b0, b1, way, place):
    """One for every roof."""
    M.swarm(s, b0, b1)
    if place == "crowd":
        ground(s, b0, b1, place, 4, sky=False)
        Span(s, b0, b1).set(RIG=0)
    else:
        M.overfly(s, b0, b1, 1.2, .5, -3.4)
        M.volley(s, b0, b1, 1., size=2.6, seed=5 + way, z=-7, up=1.0)
    q = Span(s, b0, b1)
    side = -1 if way % 2 else 1
    q.set(YAW=side * (.35 - .10 * q.b), PITCH=.24 if place != "crowd" else .18, DIST=4.6, TY=1.3, ROLL=.05 * np.sin(q.b * PI / 4))


@scene()
def skyline(s, b0, b1, way, place):
    """The town is the equaliser."""
    M.equaliser(s, b0, b1, 2.2 if place == "crowd" else 1.5)
    if place == "crowd":
        lasers(s, b0, b1, "cross", .8)
    else:
        M.harbour(s, b0, b1, dance_=1.6, tall=1.5, lit=.62)
    look(s, b0, b1, "crowd" if place == "crowd" else "water", way)


@scene()
def frozen(s, b0, b1, way, place):
    """Blown up, stopped in the air, and the lens goes round it."""
    bullet(s, b0, b1, cycle=(b1 - b0) * 4, sweep=PI * (-1 if way % 2 else 1), on=2.)
    Span(s, b0, b1).set(THIN=.45)
    if place == "water":
        M.harbour(s, b0, b1)
    else:
        M.overfly(s, b0, b1, .06)


# ---------------------------------------------------------------- from the inside

@scene()
def works(s, b0, b1, way, place):
    """Through the clockwork, faster and faster."""
    q = M.tube(s, b0, b1, 2, 1.)
    q.vel(TUNPH=.62 * (1.4 + 4.2 * q.u ** 2))
    q.add(ROLL=(-1 if way % 2 else 1) * 1.4 * q.u ** 2)
    q.set(FOV=1 + .30 * q.u ** 2)


@scene()
def hall(s, b0, b1, way, place):
    """Inside the ball."""
    M.tube(s, b0, b1, 1, 2.2)
    barrel(s, b0, b1, -1 if way % 2 else 1)


@scene()
def rings(s, b0, b1, way, place):
    """Rings of light."""
    M.tube(s, b0, b1, 3, 2.)
    barrel(s, lerp(b0, b1, .5), b1, -1 if way % 2 else 1)


@scene()
def jewel(s, b0, b1, way, place, shape="tree"):
    """Folded into a turning flower."""
    n, zoom, lean, c = ((8, (.60, .38), (.45, 2.6), (0, 1, 2, 4)), (12, (.40, .62), (3.4, 1.9), (2, 5, 0, 1)), (10, (.35, .60), (.9, 3.0), (1, 0, 4, 2)), (6, (.70, .42), (2.2, .2), (0, 3, 1, 2)))[way % 4]
    M.rosette(s, b0, b1, n, zoom, seed=way, lean=lean, c=c, shape=shape, power=.30).mul(TREEL=.80, SNARE=.6, KICK=.6)


@scene()
def dialflower(s, b0, b1, way, place):
    """The clock, folded."""
    q = M.rosette(s, b0, b1, 12, (.80, .50), False, 3.6, shape="dial", lean=(0., 1.4))
    q.set(HANDS=2, MINUTE=-.066 + .033 * q.u, HOUR=-.005, TREEL=1.0 + .3 * q.S)


@scene()
def many(s, b0, b1, way, place):
    """The picture was one of many."""
    mirrors(s, b0, b1)
    M.overfly(s, b0, b1, .5)


@scene()
def fly_through(s, b0, b1, way, place):
    """One after another, and through every one of them."""
    dive(s, b0, b1)
    M.overfly(s, b0, b1, .8)
    Span(s, b0, b1).set(THIN=.88)


@scene()
def roll(s, b0, b1, way, place):
    """The harbour goes all the way round."""
    twister(s, b0, b1)
    ground(s, b0, b1, "water", way)
    look(s, b0, b1, "water", 3)
    Span(s, b0, b1).mul(DIST=.93)
    barrel(s, b0, b1, -1 if way % 2 else 1, room=0)
    level(s, b0, b1)


# ---------------------------------------------------------------- the tower of glasses

@scene()
def pour(s, b0, b1, way, place, flow=1.):
    """It is poured in at the top and runs down from storey to storey, one of them on every beat (or two); each lights up as it fills."""
    T = Tower
    q = base(s, b0, b1, 10)
    n = T.FLOORS
    each = max(1., np.floor(q.n / (n + 1)))                     # beats a storey
    x = q.b / each
    e = clip((np.floor(x) + ease_out((x % 1) * 1.7, 3.)) / n)
    q.set(LLEVEL=e, LBR=1.5 + .5 * q.S, LG=.55, TREEL=.80 + .2 * q.S, SPOTS=0, BREATH=.03 * q.K, STRETCH=0)
    G = T.glasses()
    lip = .455 * T.S
    i0, t0 = q.i0, b0 * 4 * s.spb

    def fn(i, C):
        b, t = float(q.b[i - i0]), s.t[i] - t0
        rows = [(0, MIDTOP + 2.0, 0, .0, -1., 0, t, 2.6 * flow, 3 + b0, 900, 99., .05)]
        for f in range(n - 1, 0, -1):                           # over the rim, once it is full
            on = (n - f) * each
            if b < on:
                continue
            ring = G[G[:, 3] == f]
            for j, (gx, y, gz, _) in enumerate(ring[:: max(1, len(ring) // 6)]):
                a = math.atan2(gz, gx) if abs(gx) + abs(gz) > .01 else j * TAU / 6 + .4
                m = 4 if f == n - 1 else 1
                for w in range(m):
                    a_ = a + w * TAU / m
                    dx, dz = math.cos(a_), math.sin(a_)
                    rows.append((gx + dx * .24 * T.S, y + lip, gz + dz * .24 * T.S, dx * .55, .25, dz * .55, t - on * s.spb, .95 * flow, f * 11 + j + w, 150, 99., .35))
        return dict(foam=np.array(rows, np.float32))
    q.extra(fn)
    ground(s, b0, b1, place, way, sky=place != "crowd")
    side = -1 if way % 2 else 1
    wet = place == "water"
    fly(s, [key(b0, side * -.5, .42, 2.3, 2.35, 0, "cut"), key(lerp(b0, b1, .5), side * .3, .30, 3.6, 1.55, .05 * side, ""), key(b1, side * 1.1, .16, 5.2 if wet else 4.6, .85 if wet else 1.25, 0, "")])
    return q


MIDTOP = OY + 1.1


def play(s, cut):
    """The whole cut. After the name: which camera move, and options (move= lays one of MOVES over it)."""
    ends = [c if np.isscalar(c) else c[0] for c in cut]
    for j, c in enumerate(cut):
        if np.isscalar(c):
            continue
        b0, spec, way, o = (*c, 0, {})[:4] if len(c) == 2 else (*c, {})[:4]
        b1 = ends[j + 1] if j + 1 < len(cut) else s.b1
        name, _, place = spec.partition("@")
        place = place or ("crowd" if s.mode == "rave" else "town")
        o = dict(o)
        move = o.pop("move", None)
        if name == "drop":
            drop(s, b0, b1, way, place, **o)
        elif name == "core":
            core(s, b0, b1)
        else:
            SCENES[name](s, b0, b1, place, way, **o)
        if move:
            MOVES[move](s, b0, b1)
    return s
