"""Dream Scheme - Santadan, three times: alone in the dark (solo), as a rave, and as a trip."""
from .scenes import *         # noqa: F401,F403


def santadan_solo(s):
    slam(s, 46.75, 47)
    base(s, 47, 49.25)
    fly(s, [k(46.75, -.3, .12, 2.7, 1.2, -.12), k(47, .5, -.04, 3.35), k(49.25, 1.2, .08, 3.35)])
    stutter(s, at(47, 0, 4, 7, 9, 10, 13, 15) + at(48, 0, 4, 8, 12, 15) + at(49, 0, 2), end=49.25)
    implode(s, 49.25, 50, 1, yaw=(1.2, 3.0), dist=(3.35, 1.4))
    punch(s, 50, 52); twister(s, 52, 54); punch(s, 54, 56); slicer(s, 56, 58); gulp(s, 58, 60)
    bullet(s, 60, 62, yaw=8.4); stomp(s, 62, 64); orbitals(s, 64, 68); accordion(s, 68, 70); hologram(s, 70, 72)
    boom(s, 50, 3, 2.3, 1.8); boom(s, 54, 3, 2.3, 1.5, seed=2, ringed=.75)
    q = pose(s, 74, 76, "gift", .7, .6, spin=.12); morph(q, "tree", "gift", 1.)
    punch(s, 79, 81)
    fly(s, thrown(50, 3.1) + [k(52, 4.3, .2, 3.4), k(53, 5.2, .50, 3.3, roll=-.10)] + thrown(54, 5.9, 1.25, 4.0)
        + [k(56, 7.0, -.20, 2.6, 1.05, .12), k(58, 7.9, .05, 3.2), k(60, 8.4, .10, 3.3)])
    fly(s, [k(62, 8.4 + PI, .10, 3.3), k(63, 12.2, -.12, 2.6, 1.2, -.10), k(64, 12.9, .10, 3.5), k(65.5, 14.4, .42, 3.2, roll=.12),
            k(67, 16.2, .05, 2.3, 1.45, -.12), k(68, 17.0, .10, 3.5)] + climb(68.5, 2.5, 17.4)
        + [k(72, 23.4, .15, 3.7, ease="out"), k(74, 24.4, .30, 3.3, roll=.08), k(76, 25.4, .05, 3.4), k(78, 27.2, .22, 3.3, .95), k(79, 27.7, .10, 2.9, .95)])
    barrel(s, 52, 54); tilts(s, 56, 58); overhead(s, 64, 68)
    shed(s, 72, 74); inside(s, 76, [2, 1], "*&"); s.ring(76, .7, 2.4, .12)
    boom(s, 79, 1.0, 2.5, .9, seed=3)
    fly(s, [k(79, 27.7, .0, 2.0, 1.0, .1, "cut"), k(79.5, 27.9, .10, 3.5, ease="out"), k(81.01, 28.6, .08, 3.4)])
    stutter(s, at(79, 13, 15) + at(80, 0, 4, 6, 10, 12) + at(81, 0), .07, end=81.01)
    implode(s, 81, 82, 1.25, yaw=(28.6, 30.2), dist=(3.4, 1.4))
    punch(s, 82, s.b1)
    boom(s, 82, 40, 0, 1.75, seed=1)
    fly(s, thrown(82, 30.3, turn=.8, length=s.b1 - 82))


def santadan_rave(s):
    slam(s, 126.75, 127)
    base(s, 127, 129.3)
    fly(s, [k(126.75, .0, .10, 2.8, 1.2, -.10), k(127, .5, .06, 3.5), k(129.3, .7, .06, 3.5)])
    stutter(s, at(127, 0, 4, 7, 9, 10, 13, 15) + at(128, 0, 2, 4, 8, 10, 12) + at(129, 0, 2), .06, end=129.3)
    lasers(s, 127, 129.3, "cross")
    implode(s, 129.25, 130, 1, yaw=(.7, 2.0), dist=(3.5, 1.5))
    plan = [(130, punch, "star"), (132, dance, "cross"), (134, punch, "fan"), (136, slicer, "sweep"), (138, bombs, "star"), (140, accordion, "cage"),
            (142, twister, "tunnel"), (144, stomp, "cross"), (146, gulp, "fan"), (148, None, ""), (150, None, "star"), (152, slicer, "star"), (154, None, "tunnel"), (158, punch, "cross")]
    for j, (b, fn, las) in enumerate(plan):
        e = plan[j + 1][0] if j + 1 < len(plan) else s.b1
        if fn:
            fn(s, b, e)
        if las:
            lasers(s, b, e, las, seed=j)
    q = pose(s, 154, 158, "santa", .75, .65); morph(q, "tree", "santa", 1.5); q.set(ROCK=.10 * np.sin(q.b * PI / 2))
    cuts(s, 130, s.b1)
    boom(s, 130, 3, 2.3, 1.7); boom(s, 134, 3, 2.3, 1.4, seed=2)
    fly(s, thrown(130, -.4, 1.2, 4.1) + [k(132, .4, .10, 3.6)])
    q = Span(s, 154, 158); q.set(YAW=.35 * np.sin(q.b * PI / 8), PITCH=.06, DIST=3.9, TY=1.25, ROLL=0, CROWD=1, RIG=1)
    boom(s, 158, 1, 3, 1.2, seed=1, frm="santa", to="tree")
    pendulum(s, 132, 134); tilts(s, 136, 138); swish(s, [138, 140, 144, 146]); vertigo(s, 142, 144); upside(s, 152, 154)
    shed(s, 148, 150); inside(s, 150, [2], "&")


def santadan_trip(s):
    tunnel(s, 46.75, 49.75, .5)
    q = Span(s, 46.75, 49.75); q.vel(TUNPH=.55 * (1.6 + 2.4 * q.u ** 2)); q.set(TUNB=.5); q.set(FOV=1 + .4 * q.u ** 2, TUNR=1 - .2 * q.u ** 2, HEAT=.22 * q.u ** 4)
    q.add(ROLL=1.2 * q.u ** 2 * TAU * .25)
    for h in at(47, 0, 4, 7, 9, 10, 13, 15) + at(48, 0, 4, 8, 12, 15) + at(49, 0, 2, 4, 8, 10):
        j = Span(s, h, min(h + .125, 49.75)); j.top(CHROMA=7 * np.exp(-j.sec / .08), GLI=.18 * np.exp(-j.sec / .07)); j.mul(FOV=1 + .12 * np.exp(-j.sec / .09)); s.ring(h, .5, 2.2, .09)
    core(s, 49.75, 50)
    punch(s, 50, 52); boom(s, 50, 3, 2.3, 1.8)
    fly(s, thrown(50, 0., 1.0, 4.0) + [k(52, 1.2, .1, 3.3)])
    kaleido(s, 52, 55, 6); twister(s, 55, 56); fly(s, [k(55, .0), k(56, .7)]); clockwork(s, 55, 56); dive(s, 56, 60); mandala(s, 60, 64)
    q = pose(s, 64, 68, "santa", .75, .65, crowd=False); morph(q, "tree", "santa", 1.5)
    fly(s, [k(64, 0., .10, 3.6, 1.2), k(65, .4, .05, 3.0, 1.2, .1), k(66, -.4, .10, 3.3, 1.2, -.1), k(67.5, .3, .0, 2.4, 1.2, 0), k(68, .1, .0, .9, 1.1, .5, "in")])
    tunnel(s, 68, 72, 2.); inside(s, 72, [2, 2], "*&")
    q = pose(s, 76, 79, "cane", .5, crowd=False); morph(q, "tree", "cane", 1.5); q.vel(SPIN=.8)
    fly(s, [k(76, 0., .1, 3.6, 1.2), k(77.5, 1.5, .35, 3.2, 1.2, .25), k(79, 4.0, .1, 3.0, 1.2, 0.)])
    kaleido(s, 79, 81, 10, (.7, .5)); implode(s, 81, 82, 1.25, yaw=(0, 2), dist=(3.4, 1.4))
    punch(s, 82, s.b1); boom(s, 82, 40, 0, 1.75, seed=1)
    fly(s, thrown(82, 2., turn=.8, length=s.b1 - 82))
