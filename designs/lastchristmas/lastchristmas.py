"""BLVCK CROWZ - Last Christmas, three times: solo, rave and trip."""
from .scenes import *         # noqa: F401,F403

from .songs import ROLL


def lastchristmas_solo(s):
    # 23 drum roll, 24 drop, 40 the heaviest stretch, 55 everything stops, 56 the last hit
    roll_in(s, 22.75, 23.75, [23 + r / 16 for r in ROLL[:-1]])
    fly(s, [k(22.75, -.7, .20, 2.8, 1.15, -.12), k(23.75, .5, .04, 3.3)])
    implode(s, 23.75, 24, .35, amount=.95, yaw=(.5, .9), dist=(3.3, 1.7), deepest=4)
    punch(s, 24, 26); gulp(s, 26, 28); slicer(s, 28, 30); top(s, 30, 32); punch(s, 32, 34); accordion(s, 34, 36); hologram(s, 36, 38)
    q = beatheart(s, 38, 40); morph(q, "tree", "heart", 1.)
    punch(s, 40, 42); bullet(s, 42, 44, yaw=1.8); dance(s, 44, 46); orbitals(s, 46, 48); twister(s, 50, 52)
    boom(s, 24, 3, 2.3, 1.8); boom(s, 32, 3, 2.3, 1.5, seed=2, ringed=.75); bloom(s, 40, "heart", "tree")
    fly(s, thrown(24, .9) + [k(26, 2.3, .22, 3.3), k(28, 3.6, -.18, 2.5, 1.1, .12), k(30, 4.5, .06, 3.4), k(32, 5.5, .30, 3.3)]
        + thrown(32, 5.8, 1.25, 4.0) + climb(33.6, 3, 6.7, 1.) + [k(37.2, 13.6, .1, 3.6, ease="out"), k(38, 14.0, .08, 3.4)])
    fly(s, [k(38, -.55, .06, 4.0, 1.2, ease="cut"), k(39, .35, .0, 3.6, 1.2, .06), k(40, 0., .0, 2.9, 1.2)])
    fly(s, thrown(40, .1, 2.2, 4.1) + [k(42, 1.8, .10, 3.3)])
    eight(s, 44, 46, 1.8 + PI)
    fly(s, [k(46, 5.0, .10, 3.6), k(48, 6.3, .08, 3.5), k(50, 7.0, .1, 3.4), k(52, 8.6, .08, 3.4)])
    ratchet(s, 28, 30); overhead(s, 46, 48); vertigo(s, 50, 52)
    shed(s, 48, 50); inside(s, 52, [2, 1], "*@")
    # 55: the music stops and the lights go out. Only the star is left, holding its breath
    q = base(s, 55, 56); dark = .06 + .9 * np.exp(-q.b / .22)
    q.set(TREEL=dark, AMB=.10 * dark, LBR=1.6 * dark, OGLOW=0, RIM=.5 * dark, FLI=.04, SNOW=.2, STARL=1.1 + .5 * np.sin(q.b * PI) ** 2, STARF=1.0 + .8 * np.sin(q.b * PI) ** 2)
    fly(s, [k(55, .10, .06, 3.6, 1.3, ease="cut"), k(56, .25, .02, 2.5, 1.95, .05, "in")])
    s.ring(55, 1., 2.4, .12); big(s, 55)
    punch(s, 56, s.b1); boom(s, 56, 40, 0, 1.75, seed=1); fly(s, thrown(56, .3, turn=.6, length=s.b1 - 56))


def lastchristmas_rave(s):
    # 23 drum roll, 24 drop, 40 rolling, 55 cut
    roll_in(s, 22.75, 23.75, [23 + r / 16 for r in ROLL[:-1]]); lasers(s, 22.75, 23.75, "cross")
    fly(s, [k(22.75, -.4, .14, 3.0, 1.2, -.10), k(23.75, .1, .05, 3.5)])
    implode(s, 23.75, 24, .35, amount=.95, yaw=(.1, .5), dist=(3.5, 1.7), deepest=4)
    plan = [(24, punch, "star"), (26, gulp, "fan"), (28, slicer, "cross"), (30, accordion, "cage"), (32, None, "tunnel"), (36, punch, "star"), (38, equal, "sweep"),
            (40, stomp, "cross"), (42, twister, "fan"), (44, voxel, "sweep"), (46, forest, "star"), (48, punch, "cage"), (50, None, ""), (52, None, "tunnel"), (54, slicer, "star")]
    for j, (b, fn, las) in enumerate(plan):
        e = plan[j + 1][0] if j + 1 < len(plan) else 55
        if fn:
            fn(s, b, e)
        if las:
            lasers(s, b, e, las, seed=j)
    q = beatheart(s, 32, 36); morph(q, "tree", "heart", 1.5)
    cuts(s, 24, 55)
    q = Span(s, 32, 36); q.set(YAW=.4 * np.sin(q.b * PI / 8), PITCH=.05, DIST=3.9, TY=1.22, ROLL=0, CROWD=1, RIG=1)
    q = Span(s, 46, 48); q.set(YAW=.3 + .10 * q.b, PITCH=.16, DIST=4.3, TY=1.0, ROLL=0, CROWD=1, RIG=0)
    boom(s, 24, 4, 3.5, 1.7); fly(s, thrown(24, -.4, 1.2, 4.1) + [k(26, .4, .10, 3.6)])
    bloom(s, 36, "heart", "tree", 1.5)
    tilts(s, 28, 30); swish(s, [30, 44, 46]); pendulum(s, 38, 40); barrel(s, 42, 44); vertigo(s, 48, 50)
    shed(s, 50, 52); inside(s, 52, [2], "8")
    implode(s, 55, 56, 1.5, yaw=(0, 1.5), dist=(3.5, 1.5))
    punch(s, 56, s.b1); boom(s, 56, 40, 0, 1.75, seed=1); fly(s, thrown(56, 1.6, turn=.6, length=s.b1 - 56))


def lastchristmas_trip(s):
    # 23 drum roll, 24 drop, 40 the heaviest stretch, 55 everything stops, 56 the last hit
    tunnel(s, 22.75, 23.75, .5)
    q = Span(s, 22.75, 23.75); q.vel(TUNPH=.55 * (2.2 + 5. * q.u ** 2)); q.set(TUNB=.5, FOV=1 + .45 * q.u ** 2); q.add(ROLL=1.4 * q.u ** 2)
    for h in [23 + r / 16 for r in ROLL]:
        j = Span(s, h, min(h + .125, 23.75)); j.top(CHROMA=7 * np.exp(-j.sec / .08), GLI=.18 * np.exp(-j.sec / .07)); j.mul(FOV=1 + .20 * np.exp(-j.sec / .09)); s.ring(h, .5, 2.2, .09)
    core(s, 23.75, 24)
    punch(s, 24, 26); boom(s, 24, 3, 3, 1.8); fly(s, thrown(24, 0., 1.0, 4.0) + [k(26, 1.2, .1, 3.3)])
    kaleido(s, 26, 30, 8); dive(s, 30, 34)
    q = beatheart(s, 34, 38); morph(q, "tree", "heart", 1.5)
    fly(s, [k(34, 0., .10, 3.9, 1.2), k(35.5, .75, .0, 3.4, 1.2, .15), k(37, -.55, .1, 3.5, 1.2, -.15), k(38, 0., .0, .8, 1.2, .5, "in")])
    tunnel(s, 38, 40, 2.5, .8)
    punch(s, 40, 42); boom(s, 40, 3, 2.5, 1.7, seed=2); fly(s, thrown(40, 0., 1.0, 4.0, turn=-.6) + [k(42, -1.2, .1, 3.3)])
    mandala(s, 42, 45); twister(s, 45, 46); fly(s, [k(45, .0), k(46, .7)]); clockwork(s, 45, 46, -1); inside(s, 46, [2, 2], "*8"); shed(s, 50, 52)
    q = pose(s, 52, 55, "flake", .5, .4, crowd=False); morph(q, "tree", "flake", 1.5); q.set(ZPIV=1.18); q.vel(ZROT=.25)
    fly(s, [k(52, .5, .05, 4.0, 1.18), k(53.5, -.6, .08, 3.4, 1.18, .2), k(55, .3, .0, 3.0, 1.18, -.1)])
    # 55: the music stops on a present that will not stay shut
    rattle(s, 55, 56, [55, 55.5, 55.75, 55.875])
    fly(s, [k(55, .35, .14, 5.2, 1.0, ease="cut"), k(55.25, .4, .14, 4.4, 1.0, ease="out"), k(56, .65, .10, 2.9, .95, .10, "in")])
    punch(s, 56, s.b1); boom(s, 56, 40, 0, 1.75, seed=1); fly(s, thrown(56, .7, turn=.6, length=s.b1 - 56))
