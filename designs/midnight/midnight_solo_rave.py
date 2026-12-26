"""Midnight: the ball over the city, twice: alone over the water (solo) and in the middle of the party (rave)."""
from .scenes import *         # noqa: F401,F403


def midnight_solo(s):
    """Everything New Year's Eve has. Twelve strikes on the first drop."""
    # a rocket goes up; 39: it opens, and there is the clock: a minute to twelve
    M.climb_out(s, 38.75, 39, speed=20., yaw=(-1.2, -.7), dist=(2.0, 3.0))
    M.strike(s, 39, 41, .055, at(39, 0, 4, 12) + at(40, 0, 4, 12), seconds=True); M.overfly(s, 39, 41)
    M.burst(s, 39, 1., 1.6, 1.0, frm="rocket", to="dial", size=2.6, menu=("peony",), c=(0, 3), flash=.3)
    fly(s, [k(39, -.55, -.10, 3.6, 1.2, -.08), k(40, .30, .12, 3.0, 1.10, .06), k(41, .85, -.22, 1.75, .85, .16, "in")])
    # 41: the ball over the town
    M.belts(s, 41, 43); M.overfly(s, 41, 43, .8); fly(s, thrown(41, -.6, 1.3, 4.3, p1=.26, turn=.5) + [k(43, 1.0, .10, 2.6, 1.2, .10, "in")])
    # 43: two glasses
    M.toast(s, 43, 45, at(43, 4, 12) + at(44, 4, 12)); M.overfly(s, 43, 45, .4); fly(s, [k(43, .45, -.12, 2.7, 1.6, .10, "cut"), k(44, -.15, .04, 3.1, 1.35, -.05), k(45, -.55, .16, 2.3, 1.7, -.12)])
    # 45: a bottle, and somebody is shaking it; 46: the last five ticks
    M.cork(s, 45, 46, 51.); fly(s, [k(45, .30, .02, 3.7, 1.25, ease="cut"), k(46, -.1, -.04, 2.5, 1.65)])
    M.strike(s, 46, 46.86, .083, at(46, 0, 4, 8, 10, 12), seconds=True); M.harbour(s, 46, 49)
    fly(s, [k(46, -.7, -.15, 1.9, 1.7, -.25, "cut"), k(46.25, .6, .15, 2.3, 1.0, .2, "cut"), k(46.5, -.2, -.25, 1.7, .9, -.1, "cut"), k(46.625, .25, .0, 2.6, 1.2, .1, "cut"), k(46.75, .0, .02, 1.5, 1.45, 0., "cut"), k(46.86, .0, .0, 1.25, 1.45)])
    core(s, 46.86, 47)
    # 47: midnight
    base(s, 47, 49); M.harbour(s, 46.86, 49); M.burst(s, 47, frm="dial", size=3.6); M.barrage(s, 47.12, 5, 1., size=2.2, z=-5.); M.volley(s, 48., 49., 1., size=2.2, z=-5.5)
    fly(s, thrown(47, .2, 1.1, 5.4, p1=.06, turn=.4) + [k(48.2, 1.0, .10, 5.6, .62), k(49, 1.3, .16, 4.2, .9, .08, "in")])
    # 49: a rocket somebody let off in the street
    M.street(s, 49, 51, [(3, 1), (7, -1)])
    # 51: the cork
    M.cork(s, 50.99, 53, 51., shake=0); M.cannons(s, 51); M.salute(s, 51.5, 53, size=1.6, seed=3)
    fly(s, [k(51, -.05, -.10, 1.9, 1.95, .0, "cut", cx=-.10, cy=.08), k(52, -.45, .04, 4.0, 1.45, -.06, "out", cx=-.10), k(53, -.9, .12, 3.6, 1.5, .06, cx=-.06)])
    # 53: a ball for every roof
    M.swarm(s, 53, 55); M.overfly(s, 53, 55, 1.2, .5, -3.4); M.volley(s, 53, 55, 1., size=2.6, seed=5, z=-7, up=1.0); q = Span(s, 53, 55); q.set(YAW=.35 - .10 * q.b, PITCH=.24, DIST=4.6, TY=1.3, ROLL=.05 * np.sin(q.b * PI / 4))
    # 55: up out of the streets, and through the works of the clock
    M.climb_out(s, 55, 57); q = M.tube(s, 57, 59.25, 2, 1.); q.vel(TUNPH=.62 * (1.4 + 4.2 * q.u ** 2)); q.add(ROLL=1.4 * q.u ** 2); q.set(FOV=1 + .30 * q.u ** 2)
    implode(s, 59.25, 60, 1., yaw=(.4, 2.2), dist=(3.4, 1.4)); M.harbour(s, 59.25, 60)
    # 60: second drop
    base(s, 60, 62); M.harbour(s, 60, 64, dance_=.8); M.burst(s, 60, 2., 2.2, seed=2, size=4.0, c=(0, 2, 3), menu=("peony", "willow", "ring")); M.barrage(s, 60.12, 7, 1., seed=2, z=-5., size=2.3); M.volley(s, 60.8, 62.2, 1., size=2.2, seed=2, z=-5.5)
    fly(s, thrown(60, -.4, 1.1, 5.6, p1=.08, turn=-.6) + [k(62, -1.9, .10, 5.4, .75)])
    # 62: the town is the equaliser, and the water shows it again
    M.equaliser(s, 62, 64); M.harbour(s, 62, 64, dance_=1.6, tall=1.5, lit=.62); fly(s, [k(62, -1.9, .10, 5.4, .75), k(63, -1.2, .15, 5.6, .65, .05), k(64, -.6, .06, 4.2, .95)])
    # 64: inside the ball
    M.tube(s, 64, 66, 1, 2.2); barrel(s, 64, 66)
    M.moons(s, 66, 68); M.overfly(s, 66, 68, .8); fly(s, [k(66, .2, .06, 1.7, 1.3, .15, "cut"), k(67, .9, .22, 4.0, 1.3, -.05, "out"), k(68, 1.7, -.10, 3.2, 1.2)])
    # 68: it goes off again and again
    base(s, 68, 70); M.harbour(s, 68, 70)
    M.burst(s, 68, 1.2, 2.4, 1.1, seed=1, size=2.9, menu=("ring", "peony"), c=(2, 0), flash=.4); M.burst(s, 69, 1.2, 2.4, 1.1, seed=3, size=2.9, menu=("willow", "crackle"), c=(3, 1), flash=.4)
    fly(s, [k(68, 1.7, -.02, 4.6, .9), k(69, 2.4, .12, 5.2, .7), k(70, 3.2, .05, 4.2, .9)])
    M.rosette(s, 70, 72, 10)
    M.toast(s, 72, 73, at(72, 4, 12)); fly(s, [k(72, -.3, .05, 3.2, 1.45, .08, "cut"), k(73, .3, -.06, 2.5, 1.7, -.08)])
    M.street(s, 73, 74, [(2.5, -1)])
    # 74: all of it
    twister(s, 74, 76); M.harbour(s, 74, s.b1); M.volley(s, 73.8, 76, .5, size=2.3, z=-6.); M.cannons(s, 74)
    fly(s, [k(74, -.9, .05, 5.8, .62, ease="cut"), k(75, .1, .12, 5.2, .6, .05), k(76, .6, .04, 5.8, .65)])
    punch(s, 76, s.b1); M.harbour(s, 76, s.b1); fly(s, [k(76, .6, .04, 5.8, .65), k(s.b1, .7, .04, 5.6, .65)]); stutter(s, at(76, 0, 2, 8, 10), .10, end=77)
    for j, b in enumerate(at(76, 0, 2, 8, 10)):
        M.shell(s, b, (-1.6, 1.6, -.7, .8)[j], 3.8 + .3 * j, -5., ("peony", "ring", "star", "crackle")[j], j, j + 3, 2.0)
    M.burst(s, 77, 40, 0, 1.2, seed=1, size=4.0, c=(3, 0, 2), menu=("peony", "willow", "ring")); M.barrage(s, 77.1, 9, 1.1, size=2.6, seed=3, z=-5.); M.barrage(s, 77.4, 6, 1., seed=4, z=-5.); fly(s, thrown(77, .7, 1.3, 5.8, p1=.05, turn=.4, length=s.b1 - 77))


def midnight_rave(s):
    """The ball comes down over the crowd, a step on every beat, and touches down on the drop."""
    # 38.75: down it comes
    q = M.descend(s, 38.75, 46.86, 5.2, 32); q.set(CROWD=1, RIG=1, ARMS=.9)
    lasers(s, 41, 43, "fan", 1.1); lasers(s, 43, 45, "cross", 1.1); lasers(s, 45, 46, "star", 1.2)
    fly(s, [k(38.75, -.9, .30, 1.7, 1.2, -.25), k(39, -.6, .36, 3.6, 1.0, -.10, "out"), k(41, .5, .20, 3.2, 1.0, .08), k(41, .8, .10, 5.0, 1.75, .0, "cut"), k(43, .1, .04, 4.7, 1.6, -.05),
            k(43, -.6, -.24, 3.9, 1.7, .10, "cut"), k(45, .2, -.12, 3.9, 1.5, .0), k(45, .6, .12, 4.8, 1.5, -.08, "cut"), k(46, .1, .04, 4.4, 1.45), k(46.86, .0, .02, 3.4, 1.35)])
    q = Span(s, 38.75, 41); q.set(CROWD=0, RIG=0); q.add(TY=q.get("LIFT") / 1.136); M.overfly(s, 38.75, 41, .25, .8, -3.2); M.volley(s, 39, 41, 1., size=2.4, z=-6.5, up=3.2, seed=2)      # still up there with it
    M.fountains(s, at(41, 4, 12) + at(42, 4, 12) + at(43, 4, 12) + at(44, 4, 12) + at(45, 4, 12))
    stutter(s, at(46, 0, 4, 8, 10, 12), .11, end=46.86, heat=lambda j: .30 if j < 2 else 0.); lasers(s, 46, 46.86, "cross"); M.fountains(s, at(46, 0, 4, 8, 10, 12), sides=lambda m: (1 - m % 2 * 2,))
    core(s, 46.86, 47)
    # 47: down
    base(s, 47, 49); M.burst(s, 47, seed=1, size=3.6); M.barrage(s, 47.12, 5, 1., size=2.2, z=-5.); M.cannons(s, 47); lasers(s, 47, 49, "star"); M.volley(s, 48, 49, 1., size=2.1, z=-5.5)
    fly(s, thrown(47, -.4, 1.2, 4.7, p1=.06, turn=.5) + [k(48.2, .5, .08, 4.8, 1.55), k(49, .3, .12, 3.8, 1.35)])
    gulp(s, 49, 51); lasers(s, 49, 51, "cross"); fly(s, [k(49, .3, .06, 4.1, 1.45), k(51, -.4, .02, 4.4, 1.5)]); tilts(s, 49, 51); M.fountains(s, at(49, 0, 8) + at(50, 0, 8))
    # 51: everybody gets some
    M.jive(s, 51, 53); lasers(s, 51, 53, "sweep", .9); fly(s, [k(51, .3, .02, 3.6, 1.55, .05, "cut"), k(52, -.35, .06, 4.2, 1.5, -.05), k(53, .2, -.06, 3.6, 1.6)])
    twister(s, 53, 55); lasers(s, 53, 55, "tunnel"); fly(s, [k(53, .2, .05, 3.9, 1.35, ease="cut"), k(55, 1.3, .10, 4.3, 1.4)]); barrel(s, 53, 55)
    # 55: hats off, hats on
    M.hats(s, 55, 57); M.cannons(s, 55, count=120); lasers(s, 55, 57, "fan", .9); fly(s, [k(55, -.4, .10, 4.3, 1.2, ease="cut"), k(56, .3, .04, 3.7, 1.25, .06), k(57, .7, .14, 4.4, 1.25)])
    M.fountains(s, at(56, 0, 2, 4, 6, 8, 10, 12, 14), sides=lambda m: (1 - m % 2 * 2,))
    # 57: a star, a point at a time
    M.sparkler(s, 57, 59.25, at(57, 0, 4, 8, 12) + [58.5], burst_=False, crowd=True); Span(s, 57, 59.25).set(CROWD=1, RIG=.0); fly(s, [k(57, -.35, .04, 4.3, 1.35, ease="cut"), k(59.25, .0, .0, 3.6, 1.2)])
    implode(s, 59.25, 60, 1., yaw=(.0, 1.2), dist=(3.6, 1.4), shape="star")
    # 60: second drop
    base(s, 60, 62); M.burst(s, 60, 2., 2.2, seed=2, size=4.0, c=(0, 2, 3), menu=("peony", "willow", "ring")); M.barrage(s, 60.12, 7, 1., seed=2, z=-5., size=2.3); M.cannons(s, 60); lasers(s, 60, 62, "star"); M.volley(s, 61, 62, 1., size=2.1, seed=2, z=-5.5)
    fly(s, thrown(60, .4, 1.2, 4.9, p1=.08, turn=-.6) + [k(62, -.9, .08, 4.4, 1.5)])
    accordion(s, 62, 64); lasers(s, 62, 64, "cage"); fly(s, [k(62, -.9, .08, 4.4, 1.5), k(64, .2, .05, 4.0, 1.45)]); pendulum(s, 62, 64); M.fountains(s, at(62, 4, 12) + at(63, 4, 12))
    M.swarm(s, 64, 66); lasers(s, 64, 66, "sweep"); q = Span(s, 64, 66); q.set(YAW=.35 - .08 * q.b, PITCH=.18, DIST=4.6, TY=1.35, ROLL=.05 * np.sin(q.b * PI / 4), RIG=0)
    M.toast(s, 66, 68, at(66, 4, 12) + at(67, 4, 12)); lasers(s, 66, 68, "fan", .8); fly(s, [k(66, .5, -.08, 3.0, 1.6, .10, "cut"), k(67, -.2, .04, 3.4, 1.4, -.05), k(68, -.6, .10, 2.7, 1.65, -.10)])
    # 68: again and again
    base(s, 68, 70); lasers(s, 68, 70, "star")
    M.burst(s, 68, 1.2, 2.4, 1.1, seed=1, size=2.9, menu=("ring", "peony"), c=(2, 0), flash=.4); M.burst(s, 69, 1.2, 2.4, 1.1, seed=3, size=2.9, menu=("willow", "crackle"), c=(3, 1), flash=.4)
    fly(s, [k(68, .6, .03, 4.2, 1.45), k(69, -.2, .10, 4.7, 1.5), k(70, -.8, .04, 4.0, 1.4)])
    M.equaliser(s, 70, 72, 2.2); lasers(s, 70, 72, "cross", .9); fly(s, [k(70, -.8, .04, 4.0, 1.4), k(72, .4, .10, 4.6, 1.45)]); vertigo(s, 71, 72)
    M.jive(s, 72, 74, .42); M.fountains(s, at(72, 0, 4, 8, 12) + at(73, 0, 4, 8, 12), sides=lambda m: (m % 2 * 2 - 1,)); lasers(s, 72, 74, "tunnel", .8); fly(s, [k(72, -.4, .0, 3.4, 1.6, -.08, "cut"), k(73, .3, .08, 4.3, 1.5), k(74, .0, -.05, 3.5, 1.6, .06)])
    # 74: all of it
    twister(s, 74, 76); M.volley(s, 73.8, 76, .5, size=2.2, z=-6.); M.cannons(s, 74); M.cannons(s, 75, count=110); lasers(s, 74, 76, "cross"); M.fountains(s, at(74, 4, 12) + at(75, 4, 12))
    fly(s, [k(74, -.7, .04, 5.0, 1.75, ease="cut"), k(75, .1, .08, 4.4, 1.65, .05), k(76, .5, .04, 4.8, 1.7)])
    punch(s, 76, s.b1); fly(s, [k(76, .5, .04, 4.8, 1.7), k(s.b1, .6, .04, 4.7, 1.7)]); stutter(s, at(76, 0, 2, 8, 10), .10, end=77); lasers(s, 76, 77, "star")
    for j, b in enumerate(at(76, 0, 2, 8, 10)):
        M.shell(s, b, (-1.6, 1.6, -.7, .8)[j], 3.8 + .3 * j, -5., ("peony", "ring", "star", "crackle")[j], j, j + 3, 2.0)
    M.burst(s, 77, 40, 0, 1.2, seed=1, size=4.0, c=(3, 0, 2), menu=("peony", "willow", "ring")); M.barrage(s, 77.1, 9, 1.1, size=2.6, seed=3, z=-5.); M.cannons(s, 77); fly(s, thrown(77, .5, 1.3, 5.0, p1=.05, turn=.4, length=s.b1 - 77)); lasers(s, 77, s.b1, "star", out=3)
