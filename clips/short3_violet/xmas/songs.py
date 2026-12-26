"""The five songs, each cut three ways: solo (the tree in the dark), rave, trip.

Bars count from the start of the recording; every song's first beat is at 0.00."""
import numpy as np

from .kernels import OY
from .score import *          # noqa: F401,F403
from .score import PI, TAU, Score, Span
from .comedy import *         # noqa: F401,F403
from .light import aurora, constellation, lighthouse
from . import diner as D, looks
from . import midnight as M, party, showtime as Z


def at(b, *steps):
    """Bar positions of sixteenth steps inside bar b."""
    return [b + s / 16 for s in steps]


def k(bar, yaw, pitch=.10, dist=3.5, ty=1.12, roll=0., ease="", fov=1., cx=0., cy=0.):
    return bar, ease, dict(yaw=yaw, pitch=pitch, dist=dist, ty=ty, roll=roll, fov=fov, cx=cx, cy=cy)


def thrown(bar, yaw, d0=1.1, d1=4.0, p0=-.10, p1=.12, roll=.22, turn=.5, length=1.):
    """Two keys: the camera is hit by the blast on `bar` and thrown back."""
    return [k(bar, yaw, p0, d0, 1.15, roll, "cut", 1.32), k(bar + length, yaw + turn, p1, d1, 1.18, 0., "out", 1.)]


def climb(bar, bars, yaw, turns=.85, d0=1.90, d1=1.30):
    """Keys for a spiral up the tree, close enough to touch it."""
    return [k(bar + bars * u, yaw + TAU * turns * u, -.10 + .30 * u, lerp(d0, d1, u ** .8), lerp(.40, 2.15, u), .10 * np.sin(PI * u))
            for u in (0, .33, .67, 1)]


# ==================================================================== Dream Scheme - Santadan









# ==================================================================== BLVCK CROWZ - Last Christmas

ROLL = (0, 2, 4, 6, 8, 9, 10, 11, 12)












# ==================================================================== Brenda Lee - Rocking Round the Christmas Tree (CLIQUES)









def pair(s, b0, b1, look, up):
    """The nearer child's eyes and mouth."""
    q = Span(s, b0, b1)
    q.extra(lambda i, C: dict(decals=gape(0, float(look[i - q.i0]), float(up[i - q.i0]), float(q.b[i - q.i0]))))


def gape(sid, look, up, b, o=(0., 0.)):
    from . import gags as G
    if b > 2.95:                                             # best not to have seen anything
        return [(D.cateye(int(b * 8) % 25, int(b * 4), (.05, .85, .90) if sid else (1.45, .06, .16)), 0., 1.90, .20, 0., 0., .96, .38, .25, .12, sid, *o), (G.mouth("flat"), 0., 1.60, .20, 0., 0., .30, .17, .1, .12, sid, *o)]
    return [(G.eye(look, up, .36), e * .19, 1.93, .20, 0., 0., .38, .38, 0., .12, sid, *o) for e in (-1, 1)] + [(G.mouth("oh"), 0., 1.60, .20, 0., 0., .36, .27, .1, .12, sid, *o)]


def aghast(s, q, look, up):
    """The other child, just as shocked."""
    def m(j, i, C, sid):
        b = float(q.b[j])
        a, r, o = D.body(s, C, "ginger", .62, .66, .0, sid, STRETCH=-.06 * float(q.K[j]), TREEL=1.)
        return a, r, gape(sid, float(look[j]), float(up[j]), b, o)
    return m




# ==================================================================== Outline x Accolade - Sleigh Bells











# ==================================================================== Shere Kahnn - Guv Lang Syne



def five_candles(s, dist, dark=False):
    """Bar 46: five stabs. Either the candles catch one per stab, or all four flare on each."""
    hits = at(46, 0, 4, 8, 10, 12)
    q = pose(s, 46, 46.85, "candles", 0., crowd=False)
    e = np.zeros((len(q.b), 4))
    for j, h in enumerate(hits):
        x = q.beat - h * 4
        up = np.where(x >= 0, np.exp(-np.maximum(x, 0) / .30), 0)
        for c in range(4):
            if dark and j < 4 and c != j:
                continue
            e[:, c] = np.maximum(e[:, c], (x >= 0) + 1.25 * up)
    if not dark:
        e = np.maximum(e, 1.)
    flames(q, e)
    fly(s, [k(46, 0., .06, dist, 1.35), k(46.85, 0., .04, dist - .1, 1.35)])
    stutter(s, hits, .06, end=46.85, ring=0)










# ==================================================================== New Year's Eve: the same song, which has always been its song









# ==================================================================== New Year's Eve: Bare Up - And You Thought
# 53.75 a chord on the last beat; 56 the build; 60 a voice on every beat; 63 stop-time, "and you thought"; 64 DROP; 80 DROP; 88 strings; 92 the build again; 96 the last one.
# Every other bar of the drop ends in complete silence, the bars in between in a wall of sound.

QUIET = {64: (13.25, 16), 70: (13.25, 16), 72: (14.5, 16), 73: (13.75, 16), 76: (14.25, 16), 77: (14.25, 16), 80: (13.25, 16), 83: (2.5, 4)}


def hush(s, bar, how, **o):
    """What becomes of the picture where there is no sound at all."""
    return halt(s, bar, *QUIET[bar], how, **o)


def bareup_drums(s):
    eighths = tuple(np.arange(8) / 2)
    s.hits(53, (0,), (12,)); s.hits(54, (0,), (12,)); s.hits(55, (0,), ())
    s.pattern(56, 60, (0, 2), (1, 3), eighths); s.pattern(60, 63, (), (0, 1, 2, 3), (.5, 1.5, 2.5, 3.5)); s.hits(63, (2, 6, 10, 12), (0, 4, 8))
    for b in range(64, 92):
        if b not in (71, 78, 79, 86, 87):
            s.pattern(b, b + 1, (0, 2.5), (1, 3), (.5, 1.5, 2.))
    s.hits(71, (0, 10), (4, 12, 14, 15)); s.hits(78, (0, 6, 14), (4, 8, 12)); s.hits(79, (0, 4, 8, 12), (2, 6, 10)); s.hits(86, (0, 2, 13), (4, 10, 15)); s.hits(87, (0, 2, 10), (4, 8, 12))
    s.pattern(92, 95, (0, 2), (1, 3), eighths); s.hits(95, (0, 8, 12), (4,)); s.hits(96, (0,), (12,)); s.hits(97, (0,), (4,))


def curtain_call(s, place, way=0, seed=0):
    """96: the last one of the year, a second one on the chord, and a third."""
    party.drop(s, 96, s.b1, way, place, last=True); shock(s, 96, 1.2, 14., 4.)
    Z.battery(s, 96, 11, seed=seed); Z.battery(s, 96.75, 13, wide=2.6, power=14., seed=seed + 1); Z.battery(s, 97, 13, wide=2.6, power=13., lean=.5, seed=seed + 2)
    M.barrage(s, 96.75, 7, .9, .05, size=2.8, seed=seed + 5, z=-4.5); M.cannons(s, 96.75); M.barrage(s, 97, 7, 1., .05, size=2.6, seed=seed + 8, z=-5.)


def bouquet(s, bar, rows, z=-7., power=1.1):
    """A handful of shells at once, every one in its own place: rows of x, y, kind, colour, second colour, size."""
    for x, y, kind, c, c2, size in rows:
        M.shell(s, bar, x, y, z, kind, c, c2, size, None, power)
    return s


def cheers(s, bar, hit, place):
    """The last picture: two glasses, meeting on the very last hit, and everything that is left goes up behind them."""
    M.toast(s, bar, s.b1, [hit], spark=1.3)
    if place == "water":
        M.harbour(s, bar, s.b1)
    else:
        M.overfly(s, bar, s.b1, .5)
    fly(s, [k(bar, .30, -.10, 3.5, 1.45, .08, "cut"), k(hit, .02, -.02, 2.9, 1.55, .0, "in"), k(s.b1, -.22, .04, 3.3, 1.45, -.05, "out")])
    Z.battery(s, bar, 9, wide=2.6, z=-3.2, power=13., drops=900, seed=3); Z.battery(s, hit, 11, wide=3., z=-3.4, power=14., drops=900, lean=.5, seed=4)
    bouquet(s, bar, [(-1.9, 5.3, "ring", 1, 3, 2.6), (2., 5.7, "peony", 2, 3, 2.7)]); bouquet(s, hit, [(0., 6.4, "peony", 0, 3, 3.6), (-2.5, 4.4, "crackle", 3, 1, 2.6), (2.6, 4.5, "ring", 1, 0, 2.8)], power=1.2)
    return shock(s, hit, .9, 14., 3.)


def bareup_solo(s):
    """A rocket on the highest roof in town, a very long fuse - and you thought it was a dud."""
    a = s.b0 - .01
    # 53.75: a cork, on the first chord
    M.cork(s, a, 55, 53.75, shake=0, last=1.5, aim=(-.26, -.40)); M.overfly(s, a, 55, .5); M.cannons(s, 53.75); M.volley(s, 54., 55., 1., size=1.8, z=-7., up=.9, seed=2)
    fly(s, [k(a, -.05, -.10, 1.9, 1.95, 0., "cut", cx=-.10, cy=.08), k(54.7, -.5, .05, 4.0, 1.45, -.06, "out", cx=-.10), k(55, -.62, .08, 3.7, 1.45, -.03, cx=-.08)]); Z.chord(s, 54.75)
    # 55: minutes to go
    Z.clock(s, 55, 56, 5., 3., at(55, 0, 4, 8, 12)); M.overfly(s, 55, 56, .5); fly(s, [k(55, -.45, -.12, 3.3, 1.2, -.10, "cut"), k(56, .25, .10, 2.7, 1.12, .06)])
    # 56: up there somebody has lit a fuse
    run = (55.6, 63.)
    Z.fuse(s, 56, 57, run, "rise"); Z.fuse(s, 57, 58, run, "ahead", side=-1); Z.searchlights(s, 56, 58); M.volley(s, 56., 58., 2., size=1.5, z=-9., up=1.2, power=.7, seed=1)
    Z.clock(s, 58, 59, 3., 2., at(58, 0, 2, 4, 6, 8, 10, 12, 14)); M.overfly(s, 58, 59, .5); fly(s, [k(58, .5, .16, 2.9, 1.0, .12, "cut"), k(59, .1, -.08, 2.2, 1.2, -.04)])
    M.cork(s, 59, 60, 60.3); M.overfly(s, 59, 60, .4); fly(s, [k(59, .35, .02, 3.6, 1.25, .05, "cut"), k(60, -.15, -.10, 2.4, 1.7, -.05)])
    # 60: from above
    Z.fuse(s, 60, 61.5, run, "top", side=-1)
    Z.clock(s, 61.5, 62, 1., .5, at(61, 8, 10, 12, 14)); M.overfly(s, 61.5, 62, .5); fly(s, [k(61.5, -.12, .05, 2.3, 1.25, -.05, "cut"), k(62, .0, .0, 1.55, 1.35)])
    Z.fuse(s, 62, 63, run, "close", side=-1); Z.searchlights(s, 62, 63)
    # 63: it gets there, and ...
    Z.dud(s, 63, 64, at(63, 0, 2, 4, 6, 8, 10), limp=63.75)
    # 64: ... it was not
    party.drop(s, 64, 66, 0, "water", frm="rocket", size=4.2); shock(s, 64, 1.1, 14., 4.); Z.battery(s, 64, 9); hush(s, 64, "freeze"); Z.chord(s, 65.75, seed=1)
    # 66: another one, in the streets
    M.street(s, 66, 68, [(3, 1), (7, -1)])
    party.play(s, [(68, "moons@town"), 70]); Z.chord(s, 69.75, side=-1, seed=2)
    # 70: off it goes, and comes back
    party.drop(s, 70, 71, 1, "town"); shock(s, 70, .9, 13., 1.); hush(s, 70, "rewind")
    punch(s, 71, 72); M.overfly(s, 71, 72, .8); M.salute(s, 71, 72, size=1.8, seed=4, z=-5.5, up=.6); fly(s, [k(71, -.6, .12, 4.2, 1.3, .05, "cut"), k(72, -.1, .06, 3.4, 1.25)]); stutter(s, at(71, 12, 14, 15), .12, end=72, heat=lambda j: .2 if j == 0 else 0.)
    # 72: cheers
    M.toast(s, 72, 74, at(72, 4, 12) + at(73, 4, 12)); M.overfly(s, 72, 74, .5); fly(s, [k(72, .45, -.12, 2.8, 1.6, .10, "cut"), k(73, .0, .03, 3.2, 1.4, .0), k(73, -.5, .14, 3.0, 1.55, -.10, "cut"), k(74, .0, -.04, 2.7, 1.6, .04)]); hush(s, 72, "slash"); hush(s, 73, "cls")
    # 74: ... and in
    Z.sunk(s, 74, 76, top=(5.4, 1.7)); fly(s, [k(74, -.5, -.16, 2.3, 1.0, .10, "cut"), k(74.6, -.1, -.06, 3.9, 1.05, -.04, "out"), k(76, .7, -.30, 4.3, .75, .05)])
    # 76: a voice on every beat, and a bottle that knows how to dance
    M.jive(s, 76, 78); M.harbour(s, 76, 78, dance_=.6); M.volley(s, 76.25, 78, 1., size=2., seed=3, z=-5.5); fly(s, [k(76, .3, .02, 3.7, 1.5, .05, "cut"), k(77, -.3, .06, 4.2, 1.45, -.05), k(77, -.5, -.08, 3.5, 1.6, -.08, "cut"), k(78, .2, .04, 4.1, 1.45, .04)]); hush(s, 76, "freeze", turn=.7); hush(s, 77, "crt")
    party.play(s, [(78, "fly_through@town"), 79])
    # 79: four strokes
    Z.clock(s, 79, 79.75, .75, 0., at(79, 0, 4, 8)); M.harbour(s, 79, 80); fly(s, [k(79, -.6, -.14, 2.5, 1.20, -.20, "cut"), k(79.25, .55, .15, 2.4, 1.0, .18, "cut"), k(79.5, .0, .02, 2.0, 1.2, 0., "cut"), k(79.75, .0, .0, 1.4, 1.3, 0., "in")]); core(s, 79.75, 80); M.harbour(s, 79.75, 80)
    # 80: second drop
    party.drop(s, 80, 82, 2, "water", frm="dial", size=4.2); shock(s, 80, 1.1, 14., 4.); Z.battery(s, 80, 9, seed=3); hush(s, 80, "hole"); Z.chord(s, 81.75, side=-1, seed=4)
    # 82: straight up, and it opens over the town
    party.play(s, [(82, "rise", 1), 83]); base(s, 83, 84); M.overfly(s, 83, 84, .5); M.burst(s, 83, 1.6, 1.6, 1.1, frm="rocket", seed=5, size=3.4, menu=("ring", "crackle", "peony"), c=(3, 1)); shock(s, 83, .8, 13., 1.); fly(s, [k(83, .4, .5, 2.2, 1.2, .2, "cut"), k(84, .9, .22, 4.6, 1.2, 0., "out")]); hush(s, 83, "freeze", turn=.6)
    party.play(s, [(84, "top@water", 2), 86]); Z.chord(s, 85.75, seed=5)
    # 86: a shell on every drum
    twister(s, 86, 88); M.harbour(s, 86, 88, dance_=.6); fly(s, [k(86, -1.4, .02, 4.7, .75, .04, "cut"), k(87, .2, .10, 4.3, .72, -.04), k(88, 2.0, .03, 4.0, .85, .05)]); Z.fusillade(s, at(86, 0, 2, 4, 10, 13, 15) + at(87, 0, 2, 4, 8, 10, 12), size=2.0)
    # 88: strings: hundreds of drones over the harbour, a new figure on every chord
    Z.drones(s, 88, 92, ["rocket", "bottle", "flutes", "dial"], [88.75, 89.75, 90.75, 91.75]); M.harbour(s, 88, 92, dance_=.35); Z.searchlights(s, 88, 92, power=.35)
    fly(s, [k(88, -.75, .16, 3.6, .45, .06, "cut"), k(89, -.30, .06, 4.3, .85), k(90, .25, .12, 3.9, .82, -.04), k(91, .10, .03, 3.9, .88, .03), k(92, -.25, .02, 3.3, 1.02)])
    # 92: once more, faster
    Z.clock(s, 92, 93, 10., 6.); M.overfly(s, 92, 93, .7); fly(s, [k(92, .7, -.15, 3.4, 1.2, .10, "cut"), k(93, -.2, .10, 2.6, 1.15, -.06)])
    party.play(s, [(93, "works", 1), 94])
    q = M.descend(s, 94, 95.75, 4.6, 7); q.set(TREEL=.70 + .75 * q.u + .5 * q.S, HEAT=.10 * q.u ** 2, BLOOM=1. + .5 * q.u); M.harbour(s, 94, 96, dance_=.5); Z.searchlights(s, 94, 95.75, power=.9); M.fountains(s, at(94, 0, 4, 8, 12) + at(95, 0, 4, 8)); fly(s, [k(94, -.7, .16, 5.2, 1.75, .05, "cut"), k(95, -.2, .04, 5.0, 1.35), k(95.75, .2, .02, 3.9, 1.12)]); core(s, 95.75, 96); M.harbour(s, 95.75, 96)
    party.drop(s, 96, 96.75, 0, "water", size=4.4, dry=True); shock(s, 96, 1.2, 14., 4.); Z.battery(s, 96, 11, until=96.75); cheers(s, 96.75, 97, "water")


def bareup_rave(s):
    """They charge the ball with light until it bursts; and when the strings are over it comes down for good."""
    a = s.b0 - .01
    punch(s, a, 55); lasers(s, a, 55, "star", 1.2); fly(s, [k(a, .5, -.06, 1.5, 1.15, .22, "cut", 1.3), k(54.6, -.1, .07, 4.7, 1.5, 0., "out"), k(55, -.2, .08, 4.4, 1.45)]); Z.chord(s, 53.75, .5, seed=1); Z.chord(s, 54.75, side=-1); M.cannons(s, 53.75)
    party.play(s, [(55, "stomp@crowd", 3), 56])
    # 56: charging
    Z.charge(s, 56, 63)
    fly(s, [k(56, -.9, -.12, 2.5, 1.15, .16, "cut"), k(57, -.2, .04, 4.4, 1.5, .0, "out"), k(58, .3, .08, 5.0, 1.6, -.04), k(58, .8, -.34, 3.0, 1.75, .14, "cut"), k(59, .3, -.20, 3.4, 1.7, .05), k(59, -.6, .40, 4.2, 1.25, -.12, "cut"), k(60, .0, .26, 4.7, 1.45, -.03), k(60, .5, .0, 2.7, 1.25, .16, "cut"), k(61, -.1, .04, 3.4, 1.35, -.03), k(61, -.7, -.22, 2.9, 1.6, -.14, "cut"), k(62, -.2, -.08, 3.3, 1.5), k(62, .3, .14, 3.4, 1.25, .08, "cut"), k(63, .0, .0, 2.0, 1.15, -.10, "in")])
    lasers(s, 60, 63, "cross", .7); q = Span(s, 60, 63); q.mul(FOV=1 + .07 * q.S)
    # 63: and you thought
    base(s, 63, 63.75, 5).set(LLEVEL=1.1, LBR=2.4, TREEL=.9, JIT=.02, OSC=0); lasers(s, 63, 63.75, "star", 1.1)
    fly(s, [k(63, .55, -.10, 3.6, 1.35, .14, "cut"), k(63.125, -.6, .12, 3.8, 1.3, -.14, "cut"), k(63.25, .25, -.22, 3.5, 1.5, .10, "cut"), k(63.375, -.3, .25, 3.7, 1.2, -.10, "cut"), k(63.5, .7, .04, 3.5, 1.3, .12, "cut"), k(63.625, .0, .0, 3.6, 1.25, 0., "cut"), k(63.75, .0, .0, 3.4, 1.25)])
    stutter(s, at(63, 0, 2, 4, 6, 8, 10), .06, end=63.75, heat=lambda j: .22 if j < 2 else 0.); M.fountains(s, at(63, 0, 4)); core(s, 63.75, 64); j = Span(s, 63.75, 63.85); j.mul(EXPO=.60 + .40 * j.u)
    # 64: it bursts
    party.drop(s, 64, 66, 0, "crowd", size=4.); lasers(s, 64, 66, "star"); hush(s, 64, "crt"); Z.chord(s, 65.75)
    party.play(s, [(66, "jive@crowd", 1), (68, "twister@crowd", 3, dict(move="barrel")), 70]); Z.siren(s, 67, seed=1); Z.chord(s, 69.75, side=-1, seed=1)
    party.drop(s, 70, 71, 1, "crowd"); lasers(s, 70, 71, "star"); hush(s, 70, "freeze")
    accordion(s, 71, 72); lasers(s, 71, 72, "cage"); M.fountains(s, at(71, 0, 4, 10, 12, 14, 15), sides=lambda m: (1 - m % 2 * 2,)); fly(s, [k(71, -.8, .08, 4.4, 1.5, .06, "cut"), k(72, -.1, .04, 3.9, 1.4)])
    party.play(s, [(72, "hats@crowd"), (73, "gulp@crowd", 1), (74, "rings"), 76]); hush(s, 72, "slash"); hush(s, 73, "hole", side=-1)
    # 76: a voice on every beat
    party.play(s, [(76, "belts@crowd", 1), (77, "stomp@crowd", 2), (78, "equal@crowd", 4), 79]); hush(s, 76, "freeze", side=-1, turn=.7); hush(s, 77, "cls")
    # 79: four strokes
    punch(s, 79, 79.75); lasers(s, 79, 79.75, "tunnel"); fly(s, [k(79, .5, -.08, 3.8, 1.4, .10, "cut"), k(79.25, -.5, .10, 3.6, 1.35, -.10, "cut"), k(79.5, .15, .0, 3.4, 1.3, .0, "cut"), k(79.75, .1, .0, 2.9, 1.25)]); stutter(s, at(79, 0, 4, 8), .09, end=79.75, heat=lambda j: .2 if j == 0 else 0.); M.fountains(s, at(79, 0, 4, 8)); core(s, 79.75, 80)
    # 80: second drop
    party.drop(s, 80, 82, 2, "crowd", size=4.); lasers(s, 80, 82, "fan"); hush(s, 80, "rewind"); Z.chord(s, 81.75, side=-1, seed=2)
    party.play(s, [(82, "pop@crowd", 1), (84, "swarm@crowd"), 86]); Z.siren(s, 83, seed=3); hush(s, 83, "freeze", turn=.6); lasers(s, 84, 86, "sweep"); Z.chord(s, 85.75, seed=3)
    party.play(s, [(86, "dance@crowd", 3, dict(move="pendulum")), 88]); M.fountains(s, at(87, 0, 2, 4, 8, 10, 12), sides=lambda m: (1 - m % 2 * 2,))
    # 88: strings: somebody has a sparkler
    M.sparkler(s, 88, 90, at(88, 0, 4, 8, 12) + [89.], "star", crowd=True); fly(s, [k(88, .5, .02, 4.0, 1.05, .12, "cut"), k(89, -.1, .06, 4.9, 1.20, -.02), k(90, -.5, .10, 4.3, 1.20, -.06)])
    # ... and everybody else a light
    q = base(s, 90, 92, 5); q.set(LLEVEL=.75 + .25 * q.S, LIFT=.9, RIG=0, BREATH=.06 * q.K); fly(s, [k(90, -.5, .40, 6.8, 2.1, .03, "cut"), k(91, .1, .30, 6.0, 2.0), k(92, .6, .16, 4.9, 1.9, -.03)])
    Z.torches(s, 88, 92, hits=[88.75, 89.75, 90.75, 91.75]); Span(s, 88, 92).set(CROWD=1, ARMS=1.); Z.searchlights(s, 88, 92, power=.45, z=-9., low=-1.)
    # 92: down it comes, brighter with every step
    q = M.descend(s, 92, 95.75, 3.7, 15); x = q.u * 15 % 1; q.set(CROWD=1, RIG=1, ARMS=.9, LPAT=6, LLEVEL=.22 + .45 * q.u + (.35 + .35 * q.u) * np.exp(-x * 2.6), LBR=1.2 + .8 * q.u, TREEL=.6 + .4 * q.u, HEAT=.12 * q.u ** 3)
    lasers(s, 92, 93.5, "star", .8, fade=2); lasers(s, 93.5, 95, "fan"); lasers(s, 95, 95.75, "cross", 1.2); Z.torches(s, 92, 95.75)
    fly(s, [k(92, -.7, -.10, 5.0, 2.7, .06, "cut"), k(93, -.2, -.04, 4.9, 2.35), k(93.5, -.05, .0, 4.9, 2.1), k(93.5, .6, -.34, 3.7, 2.15, -.12, "cut"), k(95, .1, -.12, 3.9, 1.7), k(95.75, .0, .02, 3.3, 1.3)]); M.fountains(s, at(94, 4, 12) + at(95, 0, 4, 8)); core(s, 95.75, 96)
    # 96: it bursts, slams back together on the chord, and stands there with everything on
    party.drop(s, 96, 96.75, 1, "crowd", size=4.4, hold_=1.5, back=1.5, dry=True); shock(s, 96, 1.2, 14., 4.); lasers(s, 96, 96.75, "star"); Z.battery(s, 96, 11, until=96.75)
    q = base(s, 96.75, s.b1, 5); x = np.where(q.b < 1, q.b, q.b - 1); q.set(CROWD=1, RIG=1, ARMS=1., LPAT=6, LLEVEL=.55 + .45 * np.exp(-x * 1.2), LBR=2., TREEL=1.0, BREATH=.12 * np.exp(-x * 3.)); q.top(HEAT=.14 * np.exp(-x * 5.), CHROMA=6 * np.exp(-x * 6.))
    fly(s, [k(96.75, .34, -.16, 4.4, 1.75, .12, "cut"), k(97, .22, -.12, 4.0, 1.70, .07), k(97, -.10, -.06, 3.5, 1.45, -.08, "cut"), k(s.b1, -.24, .02, 4.7, 1.50, -.02, "out")]); lasers(s, 96.75, 97, "fan"); lasers(s, 97, s.b1, "star", 1.2)
    bouquet(s, 96.75, [(-2.1, 4.6, "ring", 1, 3, 2.4), (2.2, 5., "peony", 5, 3, 2.5)]); bouquet(s, 97, [(-1.5, 6., "peony", 4, 3, 3.), (1.7, 6.3, "ring", 1, 2, 3.)]); M.cannons(s, 97, 7.5); Z.battery(s, 97, 9, wide=2.7, z=-2.4, drops=900, lean=.45, seed=2); M.fountains(s, [96.75, 97.]); shock(s, 97, .9, 14., 3.)


def twins(s, b0, b1, look=.70, dist=(3.2, 4.4), yaw=(-.3, .8), turn=(.40, 1.30), speed=6.5):
    """Two rockets side by side, swirling round one another: the town is folded in two, and the fold turns."""
    q = M.climb_out(s, b0, b1, speed=speed, look=look, dist=dist, yaw=yaw)
    e, d = spring(q.b / .8 * .9, 5.5, 4.5), lerp(*turn, ease(q.u))
    return q.set(FOLDV=lerp(-2.4, -.5, e), FOLDR=PI / 2 + d, CX=-.25 * e * np.cos(d), CY=-.25 * 9 / 16 * e * np.sin(d))


def bareup_trip(s):
    """Black and white until midnight, and then every colour there is."""
    a = s.b0 - .01
    # 53.75: the works of the clock; 55: its face, folded
    q = M.tube(s, a, 55, 2, 1.); q.vel(TUNPH=.62 * (1.2 + 2.0 * q.u)); q.add(ROLL=.9 * q.u ** 2); q.top(CHROMA=5 * np.exp(-q.sec / .15)); q.mul(FOV=1 + .25 * np.exp(-q.sec / .15)); Span(s, 54.75, 55).mul(FOV=1.2)
    party.play(s, [(55, "dialflower"), 56])
    # 56: into a letter, and into one of those, and so on, faster and faster
    inside(s, 56, [1.5, 1.5, 1., 1., .5, .5], letters="@O&#*Q", focus=[.3, .3, .6, .6, .9, .9], light=[1., 1., 1., 1., .9, .9]); q = hold(Span(s, 56, 62), "dial"); q.set(HANDS=2, MINUTE=-.05 + .04 * q.u, HOUR=-.004, LBR=0, OSC=0, TOWN=0, SNOW=0, SPOTS=0, YAW=0, PITCH=0, CY=-.03, DIST=3.3); q.vel(SPIN=0).front()
    q = M.strike(s, 62, 63, 5., power=2.); q.set(ZPIV=OY); q.vel(ZROT=-.3 - .9 * q.u ** 2); M.overfly(s, 62, 63, .5); fly(s, [k(62, -.4, .10, 3.9, 1.15, ease="cut"), k(63, .0, .0, 1.0, 1.08, .5, "in")])
    # 63: it is twelve; and you thought
    q = M.rosette(s, 63, 63.75, 4, (.80, .80), False, 3.4, shape="dial", lean=(0., 0.)); j = np.floor(q.b * 2 + 1e-6); q.set(HANDS=2, MINUTE=0, HOUR=0, KAL=4 + 2 * j, KROT=j * PI / 5, KZOOM=.95 - .07 * j, FB=.2, TREEL=1.1); core(s, 63.75, 64)
    Span(s, 64, s.b1).mul(SAT=1.35)
    q = Span(s, a, 64); x, _ = since(Span(s, 63, 64), [v * 4 for v in at(63, 0, 2, 4, 6, 8, 10)]); q.set(SAT=0.); Span(s, 63, 64).set(SAT=.75 * np.exp(-x / .16))
    # 64: colour
    party.drop(s, 64, 66, 1, "water", frm="dial", size=4.4, dye=(1, 2, 4), menu=("peony", "ring", "peony")); shock(s, 64, 1.1, 14., 4.); hush(s, 64, "hole"); Z.chord(s, 65.75)
    M.street(s, 66, 68, [(3, -1), (7, 1)]); q = Span(s, 66, 68); q.mul(DIST=1.25); q.set(CY=.13); fold(s, 66, 68, 1.2, 0, at=-.46)
    party.play(s, [(68, "jewel", 1), 70]); Z.chord(s, 69.75, fan=False)
    # 70: it goes off, and comes back
    party.drop(s, 70, 71, 2, "water", cannon=False, dry=True); hush(s, 70, "rewind")
    twister(s, 71, 72); M.overfly(s, 71, 72, 1.6); fold(s, 71, 72, .8, 0); fly(s, [k(71, -.4, .30, 5.4, 2.5, 0., "cut"), k(72, .4, .34, 4.7, 2.45)]); twins(s, 72, 74); hush(s, 72, "slash", side=-1); hush(s, 73, "crt")
    party.play(s, [(74, "fly_through"), (76, "jewel", 2), (77, "jewel", 0), (78, "roll", 1), 79]); hush(s, 76, "hole", side=-1); hush(s, 77, "cls", side=-1)
    # 79: a quarter turn on every stroke
    punch(s, 79, 80); M.harbour(s, 79, 80); clockwork(s, 79, 80, -1)
    # 80: second drop, upside down
    party.drop(s, 80, 82, 2, "water", size=4.4, dye=(5, 1, 0)); shock(s, 80, 1., 14., 4.); upside(s, 80, 82, .5, 7.); hush(s, 80, "rewind", back=.14); Z.chord(s, 81.75, side=-1)
    party.play(s, [(82, "rings", 1), 83]); mirrors(s, 83, 85); M.overfly(s, 83, 85, .8); hush(s, 83, "freeze", turn=.5)
    party.play(s, [(85, "dialflower"), (86, "works"), 88]); Z.chord(s, 85.75, fan=False)
    # 88: strings: the ball comes apart into its mirrors, and they stand in the air in one figure after another
    Z.tiles(s, 88, 92, ["burst", "ring", "cube", "knot", "ball"], [88.75, 89.75, 90.75, 91.75]); M.harbour(s, 88, 92, dance_=.35)
    fly(s, [k(88, -.6, .02, 4.0, .85, .08, "cut"), k(89, .1, .10, 4.4, .88), k(90, .8, .04, 3.9, .92, -.05), k(91, 1.5, .12, 4.2, .90, .04), k(91.75, 2.0, .04, 3.7, 1.0), k(92, 2.15, .0, 1.3, 1.12, .20, "in")])
    # 92: through the middle of the ball and of the clock
    party.play(s, [(92, "hall", 1), 94]); q = M.strike(s, 94, 95.75, 7., power=2.4); q.set(ZPIV=OY, HEAT=.30 * q.u ** 4, KAL=np.select([q.b < 2, q.b < 4, q.b < 6], [0, 3, 6], 10), KZOOM=np.select([q.b < 4, q.b < 6], [.80, .72], .62)); q.vel(ZROT=-.04 - .8 * q.u ** 2.5); M.overfly(s, 94, 95.75, .5)
    fly(s, [k(94, -.6, .12, 4.2, 1.15, ease="cut"), k(95, .45, -.06, 3.4, 1.12, .1), k(95.75, .0, .0, .55, 1.05, .7, "in")]); core(s, 95.75, 96)
    # 96: every colour there is
    Z.tiles(s, 96, s.b1, ["burst", "ring", "ball"], [96.75, 97.], count=1000, size=.046, big=1.7, grow=1.6, spin=.8, solid=1., bright=1.25); M.harbour(s, 96, s.b1); shock(s, 96, 1.2, 14., 4.)
    q = Span(s, 96, 97); q.top(FLASH=.6 * np.exp(-q.sec / .05), HEAT=.5 * np.exp(-q.sec / .12), CHROMA=6 * np.exp(-q.sec / .2)); s.ring(96, 1.4, 3., .2)
    fly(s, [k(96, .3, .0, 1.3, 1.15, .25, "cut", 1.3), k(96.6, -.1, .05, 4.9, .95, 0., "out"), k(97, -.3, .06, 4.4, 1.05, .03, "in"), k(s.b1, -.6, .06, 5.6, 1.15, -.03, "out")])
    bouquet(s, 96, [(-2.2, 5., "peony", 1, 3, 2.4), (2.3, 5.4, "ring", 5, 3, 2.6), (0., 6.6, "crackle", 2, 3, 2.8)]); bouquet(s, 96.75, [(-1.7, 6., "ring", 6, 0, 2.6), (2.1, 6.2, "peony", 4, 3, 2.6)]); bouquet(s, 97, [(0., 6.8, "peony", 3, 2, 3.4), (-2.6, 4.8, "ring", 5, 3, 2.6), (2.7, 4.7, "crackle", 1, 3, 2.6)]); Z.battery(s, 96, 11); Z.battery(s, 96.75, 9, wide=2.8, z=-3., power=14., seed=1); Z.battery(s, 97, 11, wide=3.4, z=-3.6, power=14., lean=.5, seed=2)


def computer_drums(s):
    s.hits(55, (0,), ()); s.pattern(56, 63, (), (), (1, 3)); s.hits(63, (0, 4, 6), (8, 10, 12, 14))
    for b in range(64, 88):
        if b in (71, 87):
            s.hits(b, (0, 4, 8, 12), (0, 4, 8, 12))
        elif b in (78, 79):
            s.hits(b, (0,) if b == 78 else (0, 6), ())
        elif b < 72:
            s.pattern(b, b + 1, (0, 1, 2, 3), (1, 3), (.5, 1.5, 2.5, 3.5))
        elif b < 78:
            s.hits(b, (0, 4, 8, 14) if b % 2 == 0 else (0, 8, 14), (2, 6, 10) if b % 2 == 0 else (2, 5, 12))
        else:
            s.hits(b, (0, 2, 4, 7, 10, 12), (4, 12))
    s.hits(88, (0,), (0,))


def comedown_drums(s):
    s.hits(31, (8, 12), (4, 7))
    for b in range(32, 48):
        if b == 39:
            s.hits(b, (0, 4, 8), (4, 11, 13, 14, 15))
        elif b == 47:
            s.hits(b, (0, 12, 14), (4, 13, 15))
        else:
            s.pattern(b, b + 1, (0, 1, 2, 3), (1, 3), (.25, .5, 1.25, 1.5, 2.25, 2.5, 3.25, 3.5) if b >= 40 else (.5, 1.5, 2.5, 3.5))
    for b in range(48, 64):
        s.hits(b, (0, 4, 8) if b in (55, 63) else (0, 4, 8, 11, 14), (4, 12)); s.pattern(b, b + 1, (), (), (.25, .5, 1.25, 1.5, 2.25, 2.5, 3, 3.5))
    s.hits(64, (0,), ())


# Every clip starts a beat before a hit and is into its first drop within four seconds or so.
SONGS = dict(
    computer=dict(bpm=137., hackfo=(54.95, 89.1), flight=(54.95, 89.1), rave=(54.95, 89.1), trip=(54.95, 89.1), loop=(61., 79.)),
    comedown=dict(bpm=134., happy2027=(31., 64.45), flight=(31., 64.45), rave=(31., 64.45), trip=(31., 64.45), loop=(31., 47.), snow=(46., 57.)),
    bareup=dict(bpm=175., solo=(53.75, 97.45), rave=(53.75, 97.45), trip=(53.75, 97.45)),
)


from .flights import *                                        # noqa: E402,F403  the versions with the drone
from .clips_2027 import *                                     # noqa: E402,F403
from .clips_computer import *                                 # noqa: E402,F403
from .clips_comedown import *                                 # noqa: E402,F403
from .clips_ctrip import *                                    # noqa: E402,F403
from .clips_dtrip import *                                    # noqa: E402,F403


def score(name, version, track, bank, look, fps=60):
    """Write the whole choreography of one clip."""
    song = SONGS[name]
    b0, b1 = song[version]
    s = Score(track, song["bpm"], b0, b1, bank.names, look, version, fps)
    s.bank = bank
    globals()[name + "_drums"](s)
    s.listen()
    globals()[f"{name}_{version}"](s)
    from . import beats
    beats.put(s, name, version)
    return s.finish()

import os as _os                                             # the edit for the evening
if _os.environ.get("XMAS_SAY"):
    from .clips_jola import comedown_trip, comedown_loop     # noqa: E402,F401

from .clips_s3 import comedown_snow                           # noqa: E402,F401  the short one in the snow
