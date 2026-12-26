"""Shere Kahnn - Guv Lang Syne, three times: solo, rave and trip."""
from .scenes import *         # noqa: F401,F403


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


def guvlangsyne_solo(s):
    # 4 kicks, 6 riser, 8 drop, 15 gap, 16, 23 gap, 24, 34 claps, 39 stabs, 46 five stabs, 47 drop
    roll_in(s, 4, 6, [4 + j / 8 for j in range(16)], 1.7); base(s, 6, 7.4)
    fly(s, [k(4, 1.0, .35, 2.4, 1.3, .12), k(5, .3, .12, 2.8), k(6, -.2, .02, 3.3), k(7.4, -.9, .08, 3.3)])
    q = Span(s, 6, 7.4); q.set(SCALE=1 + .12 * q.u, JIT=.012 * q.u ** 2, HEAT=.4 * q.u ** 2, TWIST=2.4 * q.u ** 2)
    implode(s, 7.4, 8, 1, yaw=(-.9, .6), dist=(3.3, 1.4))
    punch(s, 8, 10); gulp(s, 10, 12); slicer(s, 12, 14); bombs(s, 14, 15)
    boom(s, 8, 4, 3, 1.8)
    fly(s, thrown(8, .7) + [k(10, 2.0, .25, 3.3), k(12, 3.4, -.15, 2.6, 1.1, .12), k(14, 4.6, .1, 3.6), k(15, 5.0, .1, 3.3), k(16, 7.2, .25, 2.7, roll=.12)])
    ratchet(s, 12, 14); shed(s, 15, 16)                                         # the drums drop out: so do the letters
    s.ring(16, 1., 2.7, .14); big(s, 16)
    twister(s, 16, 18); accordion(s, 18, 20); bullet(s, 20, 22, yaw=11.6); hologram(s, 22, 23)
    fly(s, [k(16, 7.6, .1, 2.2, ease="cut"), k(16.7, 7.9, .12, 3.7, ease="out"), k(18, 9.0, .30, 3.3), k(20, 11.6, .1, 3.3)]); fly(s, [k(22, 11.6 + PI, .1, 3.3), k(23, 15.4, .05, 3.2)])
    q = lunge(s, 23, 24, "star", [23, 23.75]); morph(q, "tree", "star", .8); fly(s, [k(23, .5, .02, 3.6, 1.2, ease="cut"), k(23.7, .1, .0, 2.9, 1.2), k(24, .0, -.02, 1.9, 1.15, 0, "in")])
    orbitals(s, 24, 28); dance(s, 28, 30); boom(s, 24, 2, 2.4, 1.4, seed=1, frm="star", to="tree")
    fly(s, thrown(24, 16.0) + [k(26, 17.4, .42, 3.3, roll=.12), k(28, 19.2, .0, 2.4, 1.4, -.12)] + climb(28.3, 1.7, 19.6, .7, 2.7, 1.75) + [k(34, 26.6, .2, 3.3)])
    worm(s, 18, 20, 2.5, -.38, 1.42, 9.0); overhead(s, 26, 28); inside(s, 30, [2, 2], "&*")
    gulp(s, 34, 36); slicer(s, 36, 38.75); q = base(s, 38.75, 39); q.set(TREEL=.08, LBR=.05, STARF=1.0)
    fly(s, [k(34, 26.6, .2, 3.3), k(36, 27.8, -.1, 2.8, 1.1, .1), k(38, 28.8, .1, 3.5), k(39, 29.2, .1, 3.3)])
    tilts(s, 36, 38.5)
    # 39: four Advent candles, lit one by one; on the five stabs they flare, on the drop they blow
    q = candles(s, 39, 46, (39, 41, 43, 45)); morph(q, "tree", "candles", .75); s.ring(39, .6, 2.8, .12); big(s, 39)
    fly(s, [k(39, .55, .10, 2.7, 1.15, -.05, "cut", cx=.10), k(41, .10, .02, 3.0, 1.25, .04), k(43, -.35, .10, 3.2, 1.30, -.04), k(45, -.05, .22, 3.5, 1.35), k(46, 0., .06, 3.7, 1.35)])
    five_candles(s, 3.7)
    core(s, 46.85, 47)
    punch(s, 47, s.b1); boom(s, 47, 40, 0, 1.75, seed=1); fly(s, thrown(47, .1, turn=.6, length=s.b1 - 47))


def guvlangsyne_rave(s):
    # 39 stabs, 46 five stabs, 47 drop, 55 build, 60 drop, 76 final hits
    for b, e, fn, las in ((39, 41, dance, "spots"), (41, 43, gulp, "fan"), (43, 45, accordion, "cross"), (45, 46, slicer, "star")):
        fn(s, b, e); lasers(s, b, e, las, 1.2)
    slam(s, 38.75, 39); fly(s, [k(38.75, -.2, .12, 3.0, 1.2, -.10), k(39, .4, .04, 4.0, 1.25), k(42, -.3, .10, 3.6, 1.2), k(46, .3, .06, 3.5)])
    base(s, 46, 46.8); fly(s, [k(46, .3, .06, 3.5), k(46.8, .3, .06, 3.5)]); stutter(s, at(46, 0, 4, 8, 10, 12), .12, end=46.8); lasers(s, 46, 46.8, "cross")
    Span(s, 46.61, 46.72).mul(TREEL=.70, LBR=.55, HEAT=.35)   # the last stab before the drop fills the screen: keep its light down
    implode(s, 46.72, 47, .6, yaw=(.3, 1.), dist=(3.0, 1.4))
    plan = [(47, punch, "star"), (49, slicer, "cross"), (51, None, ""), (53, twister, "tunnel"), (55, dance, "sweep"), (56, gulp, "cage"), (57, None, "")]
    roomy = [(60, punch, "star"), (62, gulp, "cross"), (64, None, "tunnel"), (68, bombs, "star"), (70, equal, "fan"), (72, stomp, "sweep"), (74, forest, "cross")]
    for lst, end in ((plan, 58), (roomy, 76)):
        for j, (b, fn, las) in enumerate(lst):
            e = lst[j + 1][0] if j + 1 < len(lst) else end
            if fn:
                fn(s, b, e)
            if las:
                lasers(s, b, e, las, seed=j)
    cuts(s, 47, 57); cuts(s, 60, 76)
    boom(s, 47, 4, 3, 1.7); fly(s, thrown(47, -.4, 1.2, 4.1) + [k(49, .4, .10, 3.6)])
    tilts(s, 49, 51); shed(s, 51, 53); barrel(s, 53, 55); inside(s, 57, [2], "&"); lasers(s, 57, 59, "fan", 1.2, fade=6)
    implode(s, 59.0, 60, 1.5, yaw=(.5, 2.), dist=(3.2, 1.4))
    boom(s, 60, 4, 3, 1.7, seed=2); fly(s, thrown(60, .4, 1.2, 4.1, turn=-.5) + [k(62, -.4, .10, 3.6)])
    q = lunge(s, 64, 68, "star", [64, 65, 66, 67]); morph(q, "tree", "star", 1.); q = Span(s, 64, 68); q.set(YAW=.35 * np.sin(q.b * PI / 8), PITCH=.03, DIST=3.8, TY=1.25, ROLL=0, CROWD=1, RIG=1)
    boom(s, 68, 1.4, 2.4, 1.2, seed=2, frm="star", to="tree")
    q = Span(s, 74, 76); q.set(YAW=.3 + .10 * q.b, PITCH=.16, DIST=4.3, TY=1.0, ROLL=0, CROWD=1, RIG=0)
    pendulum(s, 62, 64); vertigo(s, 70, 72); swish(s, [70, 72, 74])
    punch(s, 76, s.b1); fly(s, [k(76, .2, .06, 3.6, ease="cut"), k(s.b1, .3, .06, 3.6)]); stutter(s, at(76, 0, 2, 8, 10), .10, end=77); lasers(s, 76, 77, "star")
    boom(s, 77, 40, 0, 1.75, seed=1); fly(s, thrown(77, .5, turn=.5, length=s.b1 - 77)); lasers(s, 77, s.b1, "star", out=3)


def guvlangsyne_trip(s):
    tunnel(s, 38.75, 42, 1.); q = Span(s, 38.75, 42); q.vel(TUNPH=.55 * (1.2 + 3.4 * q.u ** 2)); q.set(FOV=1 + .35 * q.u ** 2); q.add(ROLL=1.2 * q.u ** 2)
    inside(s, 42, [2, 2], "&*")
    five_candles(s, 3.7, dark=True)
    core(s, 46.85, 47)
    punch(s, 47, 49); boom(s, 47, 3, 3, 1.8); fly(s, thrown(47, 0., 1.0, 4.0) + [k(49, 1.2, .1, 3.3)])
    kaleido(s, 49, 53, 6); dive(s, 53, 57)
    q = pose(s, 57, 59.75, "wreath", .3, .3, crowd=False); morph(q, "tree", "wreath", 2.); q.set(ZPIV=1.15, FLI=0, REFL=0, HEAT=.30 * q.u ** 4); q.vel(ZROT=-.06 - 1.1 * q.u ** 2.5)
    fly(s, [k(57, -.5, .12, 4.0, 1.15), k(58.5, .45, -.06, 3.4, 1.15, .1), k(59.75, .0, .0, -.35, 1.15, .7, "in")])          # straight through the middle
    core(s, 59.75, 60)
    punch(s, 60, 62); boom(s, 60, 3, 3, 1.8, seed=2); fly(s, thrown(60, 0., 1.0, 4.0) + [k(62, -1.2, .1, 3.3)])
    tunnel(s, 62, 66, 2.)
    q = lunge(s, 66, 69, "star", [66, 67, 68]); q.set(CROWD=0); fly(s, [k(66, .5, .05, 4.4, 1.2, .2, "cut"), k(67.5, -.4, .0, 3.2, 1.2, -.1), k(69, .0, -.05, .85, .95, 0., "in")])
    mandala(s, 69, 71); twister(s, 71, 72); fly(s, [k(71, .0), k(72, .7)]); clockwork(s, 71, 72); mirrors(s, 72, 74); kaleido(s, 74, 76, 12, (.75, .5))
    punch(s, 76, s.b1); fly(s, [k(76, .2, .06, 3.6, ease="cut"), k(s.b1, .3, .06, 3.6)]); stutter(s, at(76, 0, 2, 8, 10), .10, end=77)
    boom(s, 77, 40, 0, 1.75, seed=1); fly(s, thrown(77, .5, turn=.5, length=s.b1 - 77))
