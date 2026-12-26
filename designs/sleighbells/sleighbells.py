"""Outline & Accolade - Sleigh Bells, three times: solo, rave and trip."""
from .scenes import *         # noqa: F401,F403


def sleighbells_solo(s):
    # 29 riser, 31 cut, 32 drop, 64 long sub, 71 fill
    gather(s, 29.75, 31, 1.7, 1, 3.0); fly(s, [k(29.75, -.8, .30, 2.5, 1.3, -.15), k(31, .7, .05, 3.2)])
    q = implode(s, 31, 32, 1.75, yaw=(.7, 2.2), dist=(3.2, 1.4))
    punch(s, 32, 34); gulp(s, 34, 36); slicer(s, 36, 38); twister(s, 38, 40); bullet(s, 40, 44, yaw=8.0); orbitals(s, 44, 48)
    bombs(s, 52, 54); stomp(s, 54, 56)
    q = swing(s, 56, 60); morph(q, "tree", "bell", 1.5); gulp(s, 60, 62); dance(s, 62, 64)
    Span(s, 47, 48).mul(OGLOW=.4)                            # the baubles pass close by here
    boom(s, 32, 4, 3, 1.8)
    fly(s, thrown(32, 2.4) + [k(34, 3.8, .28, 3.3), k(36, 5.4, -.16, 2.6, 1.1, .12), k(38, 6.8, .1, 3.5), k(40, 8.0, .1, 3.3)])
    fly(s, [k(44, 8.0 + TAU, .1, 3.3), k(45.5, 15.6, .45, 3.2, roll=.12), k(47, 17.2, .0, 3.5, 1.34, -.12)] + climb(48, 2, 18.0, .8, 2.9)
        + [k(50.7, 23.4, .12, 3.6, ease="out"), k(52, 24.0, .1, 3.7), k(54, 25.2, .32, 3.4, roll=.08), k(56, 26.4, .05, 3.4)])
    fly(s, [k(56, .5, .05, 4.4, 1.2, ease="cut"), k(58, -.4, .0, 3.8, 1.25, .06), k(60, .4, .12, 4.1, 1.2)])
    boom(s, 60, 1.4, 2.4, 1.2, seed=2, frm="bell", to="tree")
    fly(s, [k(60, .6, .1, 2.2, ease="cut"), k(60.7, .9, .12, 3.8, ease="out"), k(62, 1.8, .2, 3.4), k(64, 3.2, -.05, 3.0, 1.15, .06)])
    barrel(s, 38, 40); overhead(s, 44, 46.5); eight(s, 62, 64, 2.4); inside(s, 48, [2, 2], "*A")
    # 64: one long sub note, then silence: every letter lets go, and they jump home on 66
    shed(s, 64, 66)
    s.ring(66, 1.1, 2.8, .15); big(s, 66)
    slicer(s, 66, 68); punch(s, 68, 70); twister(s, 70, 71.25)
    fly(s, [k(66, 5.4, .1, 2.2, ease="cut"), k(66.6, 5.7, .1, 3.7, ease="out"), k(68, 6.6, .3, 3.4), k(70, 8.0, .0, 2.8, 1.15, -.1), k(71.25, 8.8, .1, 3.3)])
    tilts(s, 66, 68); through(s, 68, 70, 6.6)
    implode(s, 71.25, 72, 1.0, yaw=(8.8, 10.4), dist=(3.3, 1.4))
    punch(s, 72, s.b1); boom(s, 72, 40, 0, 1.75, seed=1); fly(s, thrown(72, 10.5, turn=.6, length=s.b1 - 72))


def sleighbells_rave(s):
    q = calm(s, 29.75, 31, .4); grow(q, .0, 1.); q.set(CROWD=1, RIG=1); lasers(s, 29.75, 31, "spots", 1.8, fade=2)
    fly(s, [k(29.75, .4, .02, 4.2, 1.3), k(31, -.1, .08, 3.5)]); implode(s, 31, 32, 1.75, yaw=(-.1, 1.4), dist=(3.5, 1.4))
    plan = [(32, punch, "star"), (34, gulp, "cross"), (36, dance, "fan"), (38, slicer, "sweep"), (40, None, "tunnel"), (44, bombs, "star"), (46, accordion, "cage"), (48, equal, "cross"),
            (50, twister, "fan"), (52, forest, "spots"), (54, None, "sweep"), (56, None, "star"), (60, gulp, "cage"), (62, stomp, "cross"), (64, None, ""),
            (66, bombs, "star"), (68, equal, "fan"), (70, twister, "sweep")]
    for j, (b, fn, las) in enumerate(plan):
        e = plan[j + 1][0] if j + 1 < len(plan) else 71.25
        if fn:
            fn(s, b, e)
        if las:
            lasers(s, b, e, las, seed=j)
    q = swing(s, 40, 44); morph(q, "tree", "bell", 1.5)
    q = cheer(s, 56, 60); morph(q, "tree", "snowman", 1.5)
    cuts(s, 32, 71.25)
    q = Span(s, 56, 60); q.set(YAW=.35 * np.sin(q.b * PI / 8), PITCH=.05, DIST=4.0, TY=1.28, ROLL=0, CROWD=1, RIG=1)
    q = Span(s, 40, 44); q.set(YAW=.3 * np.sin(q.b * PI / 8), PITCH=.04, DIST=4.4, TY=1.25, ROLL=0, CROWD=1, RIG=1)
    q = Span(s, 52, 54); q.set(YAW=.3 + .10 * q.b, PITCH=.16, DIST=4.3, TY=1.0, ROLL=0, CROWD=1, RIG=0)
    boom(s, 32, 4, 3, 1.7); fly(s, thrown(32, -.4, 1.2, 4.1) + [k(34, .4, .10, 3.6)])
    boom(s, 44, 1.4, 2.4, 1.2, seed=2, frm="bell", to="tree"); boom(s, 60, 1.4, 2.4, 1.2, seed=3, frm="snowman", to="tree")
    Span(s, 38, 40).mul(DIST=1.34, TREEL=.82, LBR=.72)       # everything moves on every beat here: from further away
    pendulum(s, 36, 38); tilts(s, 38, 40); swish(s, [46, 48, 50]); barrel(s, 50, 52); worm(s, 62, 64, 2.7, -.34, 1.35, .2); vertigo(s, 68, 70)
    inside(s, 54, [2], "A"); shed(s, 64, 66); s.ring(66, 1.1, 2.8, .15); big(s, 66)
    implode(s, 71.25, 72, 1.0, yaw=(0, 1.5), dist=(3.4, 1.4))
    punch(s, 72, s.b1); boom(s, 72, 40, 0, 1.75, seed=1); fly(s, thrown(72, 1.6, turn=.6, length=s.b1 - 72))


def sleighbells_trip(s):
    tunnel(s, 29.75, 31, 1.); q = Span(s, 29.75, 31); q.vel(TUNPH=.55 * (1.6 + 5.4 * q.u ** 2)); q.set(FOV=1 + .5 * q.u ** 2, TUNB=.5); q.add(ROLL=1.2 * q.u ** 2)
    implode(s, 31, 32, 1.75, yaw=(0, 1.5), dist=(3.2, 1.3), shape="flake")
    punch(s, 32, 34); boom(s, 32, 3, 3, 1.8); fly(s, thrown(32, 0., 1.0, 4.0) + [k(34, 1.2, .1, 3.3)])
    kaleido(s, 34, 38, 6); dive(s, 38, 42)
    q = pose(s, 42, 46, "flake", .5, .4, crowd=False); morph(q, "tree", "flake", 1.5); q.set(ZPIV=1.18); q.vel(ZROT=.25)
    fly(s, [k(42, .4, .05, 3.8, 1.18), k(43.5, 1.1, .1, 3.0, 1.18, .2), k(45, -.4, .0, 2.8, 1.18, -.2), k(46, 0., 0., .8, 1.18, .6, "in")])
    tunnel(s, 46, 50, 2.); mandala(s, 50, 53); twister(s, 53, 54); fly(s, [k(53, .0), k(54, .7)]); clockwork(s, 53, 54, -1); inside(s, 54, [2, 2], "*A"); kaleido(s, 58, 62, 12, (.75, .5)).set(LBR=.95); dive(s, 62, 64, 4.)
    q = ride(s, 64, 66); morph(q, "tree", "sleigh", 2.); fly(s, [k(64, .5, .10, 4.3, 1.15), k(65, -.35, -.10, 3.7, 1.2, -.08), k(66, -.8, .16, 4.1, 1.15, .06)])
    tunnel(s, 66, 70, 2.5, .8); kaleido(s, 70, 71.25, 8, (.7, .6)); implode(s, 71.25, 72, 1.0, yaw=(0, 1.5), dist=(3.4, 1.4))
    punch(s, 72, s.b1); boom(s, 72, 40, 0, 1.75, seed=1); fly(s, thrown(72, 1.6, turn=.6, length=s.b1 - 72))
