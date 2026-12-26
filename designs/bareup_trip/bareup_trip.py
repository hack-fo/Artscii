"""Bare Up - And You Thought, the trip: long scenes, solid shapes that swirl, a room with depth."""
from .scenes import *         # noqa: F401,F403


# how hard the drums hit the camera (see engine/xmas/punch.py)
PUNCH = dict(bareup_trip=dict(power=0., angles=0., space=0.))


def bareup_trip(s):
    """A handful of things that are alive (living.py)."""
    from . import living

    def old(s):
        # 88: strings: the ball comes apart into its mirrors, and they stand in the air in one figure after another
        Z.tiles(s, 88, 92, ["burst", "ring", "cube", "knot", "ball"], [88.75, 89.75, 90.75, 91.75]); M.harbour(s, 88, 92, dance_=.35)
        fly(s, [k(88, -.6, .02, 4.0, .85, .08, "cut"), k(89, .1, .10, 4.4, .88), k(90, .8, .04, 3.9, .92, -.05), k(91, 1.5, .12, 4.2, .90, .04), k(91.75, 2.0, .04, 3.7, 1.0), k(92, 2.15, .0, 1.3, 1.12, .20, "in")])
        Span(s, 88, 92).mul(SAT=1.30)
    living.trip(s, old)
