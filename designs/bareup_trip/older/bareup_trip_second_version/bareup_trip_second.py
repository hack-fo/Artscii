"""The trip on "And You Thought", second version."""
from .scenes import *         # noqa: F401,F403


def bareup_trip(s):
    """One colour until midnight, and then every one there is."""
    M.full(s); a = s.b0 - .01
    # 53.75: the works of the clock; 55: its face, folded
    q = M.tube(s, a, 55, 2, 1.); q.vel(TUNPH=.62 * (1.2 + 2.0 * q.u)); q.add(ROLL=.9 * q.u ** 2); q.top(CHROMA=5 * np.exp(-q.sec / .15)); q.mul(FOV=1 + .25 * np.exp(-q.sec / .15)); Span(s, 54.75, 55).mul(FOV=1.2)
    party.play(s, [(55, "dialflower"), 56])
    # 56: into a letter, and into one of those, and so on, faster and faster
    inside(s, 56, [1.5, 1.5, 1., 1., .5, .5], letters="@O&#*Q", focus=[.15, .15, .30, .30, .45, .45]); q = hold(Span(s, 56, 62), "dial"); q.set(HANDS=2, MINUTE=-.05 + .04 * q.u, HOUR=-.004, LBR=0, OSC=0, TOWN=0, SNOW=0, SPOTS=0, YAW=0, PITCH=0, CY=-.03, DIST=3.3); q.vel(SPIN=0).front()
    q = M.strike(s, 62, 63, 5., power=2.); q.set(ZPIV=OY); q.vel(ZROT=-.3 - .9 * q.u ** 2); M.overfly(s, 62, 63, .5); fly(s, [k(62, -.4, .10, 3.9, 1.15, ease="cut"), k(63, .0, .0, 1.0, 1.08, .5, "in")])
    # 63: it is twelve; and you thought
    q = M.rosette(s, 63, 63.75, 4, (.80, .80), False, 3.4, shape="dial", lean=(0., 0.)); j = np.floor(q.b * 2 + 1e-6); q.set(HANDS=2, MINUTE=0, HOUR=0, KAL=4 + 2 * j, KROT=j * PI / 5, KZOOM=.95 - .07 * j, FB=.2, TREEL=1.1); core(s, 63.75, 64)
    # so far there is only one colour, and a rain of signs behind it; and at twelve another one on every hit
    Span(s, a, 63).set(SAT=0., TINTR=.09, TINTG=1.04, TINTB=.44, RAIN=.75, HAZE=.45); Span(s, 56, 62).set(HAZE=0, RAIN=1.); q = Span(s, 63, 64)
    j = np.minimum(np.floor(q.b * 2 + 1e-6), 5).astype(int); q.set(SAT=0., RAIN=.75, HAZE=.45, **{n: np.array([(.09, 1.04, .44), (.06, .92, 1.40), (.34, .60, 2.1), (1.10, .42, 2.0), (1.75, .36, 1.0), (1.60, .72, .10)])[j, i] for i, n in enumerate(("TINTR", "TINTG", "TINTB"))})
    # 64: colour
    party.drop(s, 64, 66, 1, "water", frm="dial", size=4.4, dye=(1, 2, 4), menu=("peony", "ring", "peony")); shock(s, 64, 1.1, 14., 4.); hush(s, 64, "hole"); Z.chord(s, 65.75)
    # 66: down a chequered pipe after the ball
    Z.pipe(s, 66, 68)
    party.play(s, [(68, "jewel", 1), 70]); Z.chord(s, 69.75, fan=False)
    # 70: it goes off, and comes back
    party.drop(s, 70, 71, 2, "water", cannon=False, dry=True); hush(s, 70, "rewind")
    # 71: it jumps about in a room of lines; 72: the houses of the town, wrung like a cloth; 74: clocks without an end
    Z.bounce(s, 71, 72); Z.wrung(s, 72, 74); hush(s, 72, "slash", side=-1); hush(s, 73, "crt")
    Z.clock_roto(s, 74, 76)
    party.play(s, [(76, "jewel", 2), 77]); hush(s, 76, "hole", side=-1); Z.rasters(s, 77, 78, what="ring"); hush(s, 77, "cls", side=-1); Z.rasters(s, 78, 79)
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
    Span(s, 64, s.b1).mul(SAT=1.30)
