"""Midnight, the trip as it was at first."""
from .scenes import *         # noqa: F401,F403


def midnight_trip(s):
    """The last minutes of the year from the inside: clockwork, mirrors, and a town that hangs over its own reflection."""
    # 38.75: through the works, faster and faster
    q = M.tube(s, 38.75, 41, 2, 1.); q.vel(TUNPH=.62 * (1.0 + 3.6 * q.u ** 2)); q.add(ROLL=1.2 * q.u ** 2); q.set(FOV=1 + .30 * q.u ** 2)
    # 41: the clock itself, folded
    q = M.rosette(s, 41, 43, 12, (.80, .50), False, 3.6, shape="dial", lean=(0., 1.4)); q.set(HANDS=2, MINUTE=-.066 + .033 * q.u, HOUR=-.005, TREEL=1.0 + .3 * q.S)
    # 43: two of them, one in the water; the horizon goes all the way round
    base(s, 43, 45.98, 3); M.harbour(s, 43, 46, low=-.22, far=7.0, tall=1.2, lit=.34); fly(s, [k(43, -.5, .03, 5.0, .0, 0., "cut"), k(46, .7, .03, 4.4, .0)]); q = Span(s, 43, 46); q.set(CY=0); q.add(ROLL=TAU * ease((q.b - .5) / 10.5)); level(s, 43, 46)
    M.volley(s, 43, 46, 2., size=2.0, z=-6., seed=1)
    M.strike(s, 46, 46.86, .083, at(46, 0, 4, 8, 10, 12), seconds=True); fly(s, [k(46, .0, .0, 3.3, 1.12, -.5, "cut"), k(46.86, .0, .0, 1.2, 1.12, .5, "in")]); Span(s, 46, 46.86).set(FB=.7, FBZ=.03, FBR=.03)
    core(s, 46.86, 47)
    # 47: midnight
    base(s, 47, 49); M.harbour(s, 47, 49); M.burst(s, 47, frm="dial", size=3.8, menu=("willow", "peony"), c=(1, 0)); M.barrage(s, 47.12, 5, 1., size=2.2, z=-5., seed=2); fly(s, thrown(47, 0., 1.1, 5.4, p1=.06, turn=.6) + [k(48.2, .9, .10, 5.4, .62), k(49, 1.4, .06, 3.4, .9, .2, "in")])
    # 49: jewels
    M.rosette(s, 49, 51, 8, (.60, .38)); M.rosette(s, 51, 53, 12, (.40, .62), seed=2, lean=(3.4, 1.9), c=(2, 5, 0, 1))
    # 53: one ball after another, and through every one of them
    dive(s, 53, 57); M.overfly(s, 53, 57, .8); Span(s, 53, 57).set(THIN=.88)
    # 57: straight through the middle of the clock
    q = M.strike(s, 57, 59.75, 6., power=2.6); q.set(ZPIV=OY, HEAT=.30 * q.u ** 4); q.vel(ZROT=-.04 - .8 * q.u ** 2.5); M.overfly(s, 57, 59.75, .5)
    fly(s, [k(57, -.6, .12, 4.2, 1.15), k(58.5, .45, -.06, 3.4, 1.12, .1), k(59.75, .0, .0, .55, 1.05, .7, "in")])
    core(s, 59.75, 60)
    # 60: second drop, upside down
    base(s, 60, 62); M.harbour(s, 60, 62); M.burst(s, 60, 2., 2.2, seed=2, size=4.0, c=(0, 2, 3), menu=("peony", "willow", "ring")); M.barrage(s, 60.12, 7, 1., seed=2, z=-5., size=2.3); fly(s, thrown(60, 0., 1.1, 5.6, p1=.06, turn=.6) + [k(62, -.9, .08, 5.4, .62)]); upside(s, 60, 62, .5, 7.)
    # 62: rings of light
    q = M.tube(s, 62, 66, 3, 2.); barrel(s, 64, 66, -1.)
    # 66: a star, and through it
    M.sparkler(s, 66, 68, at(66, 0, 4, 8, 12) + [67.]); M.harbour(s, 66, 68, low=-.2); fly(s, [k(66, .4, .03, 4.4, 1.0, .12, "cut"), k(67.4, -.3, .05, 3.9, .95, -.05), k(68, .0, .0, 3.0, 1.1)])
    M.descend(s, 68, 70, 3.2, 8); M.harbour(s, 68, 70, low=-.35); M.volley(s, 68, 70, 1., size=2.2, z=-6., seed=4); fly(s, [k(68, .0, -.10, 4.6, 1.5, .0), k(70, .9, .12, 5.0, .8, -.1)]); clockwork(s, 69, 70)
    # 70: a hall of them
    mirrors(s, 70, 72); M.overfly(s, 70, 72, .5)
    M.rosette(s, 72, 74, 10, (.35, .60), seed=1, lean=(.9, 3.0), c=(1, 0, 4, 2), power=.26).mul(TREEL=.70, SNARE=.5, KICK=.5, HAT=.5)
    twister(s, 74, 76); M.harbour(s, 74, 76, low=-.30, far=7.0, tall=1.2, lit=.40); M.volley(s, 73.8, 76, .5, size=2.0, z=-6.); fly(s, [k(74, -.6, .04, 5.6, .05, 0., "cut"), k(76, .5, .03, 5.0, .05)]); barrel(s, 74, 76, room=0); level(s, 74, 76)
    punch(s, 76, s.b1); M.harbour(s, 76, s.b1); fly(s, [k(76, .5, .04, 5.4, .65), k(s.b1, .6, .04, 5.4, .65)]); stutter(s, at(76, 0, 2, 8, 10), .10, end=77)
    for j, b in enumerate(at(76, 0, 2, 8, 10)):
        M.shell(s, b, (-1.6, 1.6, -.7, .8)[j], 3.8 + .3 * j, -5., ("peony", "ring", "star", "crackle")[j], j, j + 3, 2.0)
    M.burst(s, 77, 40, 0, 1.2, seed=1, size=4.0, c=(3, 0, 2), menu=("peony", "willow", "ring")); M.barrage(s, 77.1, 9, 1.1, size=2.6, seed=3, z=-5.); fly(s, thrown(77, .5, 1.3, 5.6, p1=.05, turn=.5, length=s.b1 - 77))
