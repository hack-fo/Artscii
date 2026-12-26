"""Rocking Around the Christmas Tree, three times: solo, rave and trip."""
from .scenes import *         # noqa: F401,F403


def rocking_solo(s):
    # 86 stop, 89 drop, 105 drop, 116 outro, 120 finale
    slam(s, 85.75, 86); fly(s, [k(85.75, -1.5, .14, 2.7, 1.2, -.12), k(86, -.8, .10, 3.3)])
    q = base(s, 86, 87); dark = .10 + .95 * np.exp(-q.b / .45); q.set(TREEL=np.where(q.b < 1.75, dark, .95), LBR=np.where(q.b < 1.75, 1.6 * dark, 1.7)); fly(s, [k(86, -.8, .10, 3.3), k(87, -.6, .02, 2.7, 1.3)])
    s.ring(step(86, 7), 1., 2.6, .12); big(s, step(86, 7))
    accordion(s, 87, 88, .26); base(s, 88, 88.5); fly(s, [k(87, -.6, .05, 3.3), k(88.5, .3, .05, 3.3)])
    stutter(s, at(88, 0, 4, 7), .10, end=88.5); implode(s, 88.5, 89, .75, yaw=(.3, 1.5), dist=(3.3, 1.4))
    twister(s, 89, 92); q = record(s, 92, 93, at(92, 0, 4, 8, 14)); q.set(MIX=1)
    gulp(s, 93, 94); stomp(s, 94, 96); q = record(s, 96, 97, at(96, 0, 7, 8)); bullet(s, 97, 99, yaw=9.0); orbitals(s, 99, 100.01); dance(s, 100, 102)
    boom(s, 89, 4, 3, 1.8)
    fly(s, thrown(89, 1.6) + [k(91, 3.2, .30, 3.3), k(92, 3.9, .05, 3.1)])
    for b in (92, 96):
        fly(s, [k(b, .25, .04, 3.3, 1.18, ease="cut"), k(b + 1, -.25, .04, 2.8, 1.18)])
    fly(s, [k(93, 5.0, -.16, 2.5, 1.1, .12, "cut"), k(94.5, 6.3, .1, 3.3), k(96, 7.6, .35, 3.4)])
    barrel(s, 90, 92); worm(s, 94, 96, 2.7, -.34, 1.35, 6.0)
    fly(s, [k(99, 9.0 + PI, .1, 3.3), k(100, 13.0, .2, 3.2, roll=-.1), k(102, 14.2, .05, 3.4)])
    pendulum(s, 100, 102)
    q = base(s, 102, 103); q.set(TREEL=np.where(q.b < 1.75, .10, .95), LBR=np.where(q.b < 1.75, .10, 1.7)); fly(s, [k(102, 14.2, .05, 3.4), k(103, 14.6, .0, 2.6, 1.4)])
    s.ring(step(102, 7), 1., 2.6, .12); big(s, step(102, 7))
    hologram(s, 103, 104); base(s, 104, 104.5); fly(s, [k(103, 14.6, .1, 3.4), k(104.5, 15.5, .05, 3.3)]); stutter(s, at(104, 0, 4, 7), .10, end=104.5)
    implode(s, 104.5, 105, .75, yaw=(15.5, 16.9), dist=(3.3, 1.4))
    slicer(s, 105, 108); q = record(s, 108, 109, at(108, 0, 4, 8, 14)); voxel(s, 111, 112); q = record(s, 112, 113, at(112, 0, 7, 8)); equal(s, 113, 115)
    boom(s, 105, 3, 2, 1.7, seed=1)
    fly(s, thrown(105, 17.0) + [k(107, 18.6, -.12, 2.7, 1.1, .1), k(108, 19.4, .1, 3.2)])
    for b in (108, 112):
        fly(s, [k(b, .25, .04, 3.3, 1.18, ease="cut"), k(b + 1, -.25, .04, 2.8, 1.18)])
    fly(s, [k(109, 20.0, .1, 3.7, ease="cut"), k(110.5, 21.0, .32, 3.4, roll=.1), k(112, 22.4, .05, 3.2)])
    ratchet(s, 106, 108)
    fly(s, [k(113, 22.8, .05, 3.5, ease="cut")] + climb(113.3, 1.7, 23.0, .7, 2.45, 1.6) + [k(116, 28.6, .1, 3.6, ease="out")])
    dance(s, 115, 116, .13); orbitals(s, 120, 122.5)
    fly(s, [k(116, 28.6, .1, 3.6), k(118, 29.4, .05, 3.0, roll=.08), k(120, 30.8, .20, 3.6), k(122.5, 33.0, .10, 3.4)])
    shed(s, 109, 111); inside(s, 116, [2, 2], "@*"); overhead(s, 120, 122.5)
    implode(s, 122.5, 123, .25, amount=.8, yaw=(33.0, 33.8), dist=(3.4, 2.4), deepest=2)
    punch(s, 123, s.b1); boom(s, 123, 40, 0, 1.6, seed=3); fly(s, thrown(123, 34., turn=.5, length=s.b1 - 123))


def rocking_rave(s):
    # 29 drum fill, 30 stop, 33 drop, 49 drop, 63 cut
    slam(s, 28.75, 29); base(s, 29, 30); lasers(s, 28.75, 30, "cross")
    fly(s, [k(28.75, -.3, .12, 2.8, 1.2, -.10), k(29, .2, .06, 3.5), k(30, .3, .05, 3.4)])
    stutter(s, at(29, 0, 4, 6, 8, 12), .06, end=30)
    q = base(s, 30, 31); q.set(TREEL=np.where(q.b < 1.75, .10, .95), LBR=np.where(q.b < 1.75, .10, 1.7)); fly(s, [k(30, .3, .05, 3.6), k(31, .2, .02, 3.2, 1.2)])
    s.ring(step(30, 7), 1., 2.6, .12); big(s, step(30, 7)); lasers(s, step(30, 7), 31, "star")
    accordion(s, 31, 32, .26); lasers(s, 31, 32, "sweep"); base(s, 32, 32.5); fly(s, [k(31, .2, .05, 3.5), k(32.5, .4, .05, 3.4)]); stutter(s, at(32, 0, 4, 7), .08, end=32.5)
    implode(s, 32.5, 33, .75, yaw=(.4, 1.4), dist=(3.4, 1.4))
    plan = [(33, punch, "star"), (35, gulp, "fan"), (36, None, "tunnel"), (37, slicer, "cross"), (39, stomp, "cage"), (40, None, "tunnel"), (41, None, ""), (43, voxel, "tunnel"),
            (44, forest, "spots"), (46, None, ""), (47, accordion, "sweep"), (48, None, ""), (49, punch, "star"), (51, equal, "cross"), (52, None, "tunnel"), (53, twister, "fan"),
            (55, gulp, "cage"), (56, None, "tunnel"), (57, None, "cross"), (59, dance, "tunnel"), (60, None, "tunnel"), (61, slicer, "star")]
    for j, (b, fn, las) in enumerate(plan):
        e = plan[j + 1][0] if j + 1 < len(plan) else 63
        if fn:
            fn(s, b, e)
        if las:
            lasers(s, b, e, las, seed=j)
    cuts(s, 33, 63)
    for b in (36, 40, 52, 56, 60):                       # the break bars belong to the gingerbread man and the bauble
        q = jig(s, b, b + 1) if b in (36, 52, 60) else pose(s, b, b + 1, "bauble", .9, .5); far = 0 if b in (36, 52, 60) else .7; fly(s, [k(b, .3, .03, 3.9 + far, 1.24, ease="cut"), k(b + 1, -.1, .03, 3.5 + far, 1.24)])
    q = base(s, 46, 47); q.set(TREEL=np.where(q.b < 1.75, .10, .95), LBR=np.where(q.b < 1.75, .10, 1.7)); fly(s, [k(46, -.3, .05, 3.6, ease="cut"), k(47, -.2, .02, 3.2, 1.2)])
    s.ring(step(46, 7), 1., 2.6, .12); big(s, step(46, 7)); lasers(s, step(46, 7), 47, "star")
    base(s, 48, 48.5); fly(s, [k(48, .0, .05, 3.5, ease="cut"), k(48.5, .1, .05, 3.4)]); stutter(s, at(48, 0, 4, 7), .08, end=48.5)
    implode(s, 48.5, 49, .75, yaw=(.1, 1.2), dist=(3.4, 1.4))
    boom(s, 33, 3, 2, 1.7); fly(s, thrown(33, -.4, 1.2, 4.1) + [k(35, .4, .10, 3.6)])
    boom(s, 49, 3, 2, 1.7, seed=2); fly(s, thrown(49, .4, 1.2, 4.1, turn=-.5) + [k(51, -.4, .10, 3.6)])
    tilts(s, 37, 39); barrel(s, 43, 44); clockwork(s, 54, 55); pendulum(s, 59, 60); vertigo(s, 61, 63)
    Span(s, 43, 44).mul(TREEL=.76, LBR=.85)                 # bright blocks turning over: not too bright
    shed(s, 41, 43); inside(s, 57, [2], "@")
    implode(s, 63, 64, 1.5, yaw=(0, 1.5), dist=(3.5, 1.5))
    punch(s, 64, s.b1); boom(s, 64, 40, 0, 1.75, seed=1); fly(s, thrown(64, 1.6, turn=.6, length=s.b1 - 64))


def rocking_trip(s):
    tunnel(s, 28.75, 30, 1.); q = Span(s, 28.75, 30); q.vel(TUNPH=.55 * (2. + 4. * q.u ** 2)); q.set(TUNB=.5, FOV=1 + .35 * q.u ** 2); q.add(ROLL=.9 * q.u ** 2)
    for h in at(29, 0, 4, 6, 8, 12):
        j = Span(s, h, min(h + .25, 30)); j.top(CHROMA=7 * np.exp(-j.sec / .08), GLI=.18 * np.exp(-j.sec / .07)); j.mul(FOV=1 + .20 * np.exp(-j.sec / .09)); s.ring(h, .5, 2.2, .09)
    q = record(s, 30, 32, at(30, 7) + at(31, 0, 8)); q.set(CROWD=0, TREEL=np.where(q.b < 1.75, .10, 1.)); fly(s, [k(30, .3, .05, 4.2, 1.18), k(31, .0, .05, 3.2, 1.18), k(32, -.5, .1, 2.8, 1.18, .2)])
    s.ring(step(30, 7), 1., 2.6, .12); big(s, step(30, 7))
    q = record(s, 32, 32.5, at(32, 0, 4)); q.set(CROWD=0); fly(s, [k(32, -.5, .1, 2.8, 1.18, .2), k(32.5, .0, .05, 3.2, 1.18)]); stutter(s, at(32, 0, 4, 7), .08, end=32.5)
    implode(s, 32.5, 33, .75, yaw=(0., 1.4), dist=(3.2, 1.4), shape="wreath")
    punch(s, 33, 36); boom(s, 33, 3, 3, 1.8); fly(s, thrown(33, 0., 1.0, 4.0) + [k(35, 1.2, .1, 3.3), k(36, 1.8, .1, 3.2)])
    kaleido(s, 36, 40, 6); dive(s, 40, 44)
    q = jig(s, 44, 48.5, crowd=False); morph(q, "tree", "ginger", 1.5)
    fly(s, [k(44, .5, .05, 3.8, 1.18), k(46, -.5, .05, 3.0, 1.18, .1), k(48, .2, .0, 2.4, 1.18, -.1), k(48.5, 0., 0., .75, 1.18, .4, "in")])
    core(s, 48.5, 49)
    punch(s, 49, 51); boom(s, 49, 3, 3, 1.8, seed=2); fly(s, thrown(49, 0., 1.0, 4.0, turn=-.6) + [k(51, -1.2, .1, 3.3)])
    tunnel(s, 51, 55, 2.); mandala(s, 55, 58); twister(s, 58, 59); fly(s, [k(58, .0), k(59, .7)]); clockwork(s, 58, 59); inside(s, 59, [2, 2], "@*"); implode(s, 63, 64, 1.5, yaw=(0, 1.5), dist=(3.5, 1.5))
    punch(s, 64, s.b1); boom(s, 64, 40, 0, 1.75, seed=1); fly(s, thrown(64, 1.6, turn=.6, length=s.b1 - 64))
