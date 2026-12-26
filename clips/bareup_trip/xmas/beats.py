"""How hard the drums hit the camera in every clip."""
from . import punch

HOW = {
    # 88 to 91.75 stays as it was
    ("bareup", "trip"): dict(power=0., angles=0., space=0.),
    ("comedown", "happy2027"): dict(power=.75, angles=.22, space=0., seed=2, spans=[(31, 32, .5, .1, 0.), (58, 65, .28, 0., 0.)]),
    ("midnight", "trip"): dict(power=1., angles=.45, space=.0, seed=11, spans=[(38, 41, 1., .6, 0.), (41, 43, 1., .35, .65), (46, 47, 1., .4, .6), (47, 49, 1., .35, .3), (49, 51, 1., .35, .4), (51, 53, 1., .35, .7), (57, 58.5, 1., .4, .35), (58.5, 59.75, 1., .35, .7), (59.75, 60, .6, .2, 0.), (60, 64, 1., .35, .75), (64, 66, 1., .6, 0.), (70, 72, 1., .35, .3), (72, 74, 1., .35, .75), (76, 79, 1., .3, .3)]),
    ("computer", "trip"): dict(power=.85, angles=.28, space=.0, seed=4, spans=[(54, 56, .35, 0., 0.), (60, 63.6, .8, .15, 0.), (63.6, 64, 0., 0., 0.), (70.75, 72, .8, .1, 0.), (78, 80, .4, 0., 0.), (86, 90, .7, .12, 0.)]),
}


def put(s, name, version):
    how = HOW.get((name, version))
    if how:
        punch.drive(s, **how)
