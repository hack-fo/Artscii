"""Fuck My Computer, for hack.fo: a computer draws itself and then a town, says its name into itself, and shows everything it can do with that town, until it writes a greeting.

Everything stands on what is sung and played; the bars come from ears.py."""
import math

import numpy as np

from . import drone as D
from . import sign as G
from .air import MOOD, air, own, salvo
from .drone import Eye, View, basis, lin, night, smooth
from .ears import ears
from .flights import bang, crashed, hack_sign
from .kernels import OY
from .machine import Machine
from .react import Deep, E_, at, count, pound, ring, sheet, since, voice
from .score import Span, core, ease_out, lerp
from . import midnight as M

PI, TAU = math.pi, 2 * math.pi
WHERE = (-10., 0., 40.)
GREEN, PINK, CYAN, AMBER = (.10, 1.15, .80), (1.30, .22, .74), (.16, .95, 1.25), (1.30, .74, .22)
VOID = dict(WIRE=1., WBAND=.5, WX=WHERE[0], WZ=WHERE[2], LAMP=0., WIN=0., A=(0, 0, 0), MC=(0, 0, 0), G=(0, 0, 0), SEA=(0, 0, 0), WAVE=0., FLOOD=0., NOGRID=1., Z=(0, 0, 0), H=(0, 0, 0), REFL=0.)
DARK = dict(LAMP=2.6, WIN=4.6, FLOOD=.30, Z=(.010, .006, .040), H=(.042, .013, .078), A=(.040, .055, .135), MC=(.12, .14, .30), GLINT=.4, SATUR=.55, STARS=0., NOGRID=1.)


def flat(w):
    w = np.asarray(w, float)
    return w / np.linalg.norm(w)


def computer_hackfo(s):
    E = ears(s)
    m = Machine(WHERE, -.12, .62)
    c, n, gw, gh = m.glass()
    front, side = flat((n[0], 0, n[2])), flat(np.cross((0, 1, 0), n))
    out = lambda d, x=0., y=0.: c + front * d + side * x + np.array([0, y, 0])
    a = s.b0 - .01
    wire = night(s.look, **MOOD["wire"]).but(NOGRID=1.)
    GRID = dict(NOGRID=1., Z=(0, 0, 0), H=(0, .004, .003), WFAR=.16, WTH=1.7, LAMP=1.4, WIN=1.2, SEA=(0, .004, .004))        # near lines only, and the lamps far away: the town is a drawing, not a haze
    face = dict(face=(.0, .030, .024), edge=(.06, 1.05, .78))
    hero = dict(face=(.0, .045, .036), edge=(.12, 1.70, 1.28), ew=1.25)
    said = lambda b, i, **o: voice(s, b, i, **o)
    keysdown = lambda b, hits: 1.2 + 2.2 * math.exp(-since(b, hits)[1] * 9)

    # ------------------------------------------------ 55: five ticks, and there is a computer. It says "I wanna"
    ticks = at(55, 0, 2, 4, 6, 8)
    air(s, a, 56, lambda b: Eye(out(lerp(150., 118., smooth(lin(b, 55., 56.))), 16 * (1 - smooth(lin(b, 55, 55.9))), 6.), to=c + np.array([0, -10., 0]), fov=20.5 - 1.2 * math.exp(-since(b, ticks)[1] * 26), roll=.03 * math.sin(b * 5), k=0.), mood="wire", reflect=False, expo=2.1, kick=0.,
        look=lambda b, i: VOID, lines=lambda b, i: m.drawing([E_((b - t) / .085) if b >= t else 0. for t in ticks], fat=1.0, glow=3.4),
        quads=lambda b, i: (m.only_glass(gain=1.25, rim=(0, 0, 0), dim=.1), said(b, i, open_=E_((b - 55.5) / .06)), .0, 0.) if b >= 55.5 else (np.zeros((0, 20), np.float32), None))
    Span(s, a, 55).set(EXPO=0)

    # ------------------------------------------------ 56: it stands in a town, and the town jumps with every chord
    chords = [b + v / 16 for b in range(56, 60) for v in (0, 3, 6, 9, 12, 14)]
    mine = [56.70, 56.79, 56.88, 57.0]

    def away(b):
        g = E_((b - 56) / .45, 4.)
        near = sum(E_((b - t) / .05) for t in mine if b >= t) / 4
        d = lerp(118., 262., g) * (1 - .52 * near)
        w = 1.05 * smooth(lin(b, 56., 56.7)) - 1.05 * near + .62 * (count(b, [t for t in chords if t > 57.05], .06) / 5)
        hop = math.exp(-since(b, chords)[1] * 16)
        f = front * math.cos(w) + side * math.sin(w)
        return Eye(c + f * d * (1 - .05 * hop) + np.array([0, lerp(6., 86., g) * (1 - .80 * near), 0]), to=c + np.array([0, lerp(-10, -14, g), 0]), fov=lerp(20.5, 25., g), roll=.10 * math.sin(w * 2), k=.25 * g * (1 - near))
    town = lambda b, i: GRID | dict(WX=WHERE[0], WZ=WHERE[2], WBAND=4 + 1500 * E_((b - 56) / .9, 2.2) ** 1.4, WI=(.08, .80 + .5 * math.exp(-since(b, chords)[1] * 12), .58))

    def inside(b, i):
        tex = said(b, i)
        if b >= 57.0:                                    # "computer": it shows what we see: itself
            q = View("town", away(b), wire.but(**town(b, i)), quads=(m.quads(**face, led=1.), said(b, i), .3, 0.), reflect=False, bend=ring(b, chords, 12., at_=(WHERE[0], WHERE[2])))
            tex = D_screen(q)
        return m.quads(**hero, keys=tuple(v * keysdown(b, mine) for v in (.06, 1.05, .78)), gain=1.5, dim=.1), tex, .3, .8
    air(s, 56, 57.86, away, mood="wire", expo=2.0, kick=0., look=town, bend=lambda b: ring(b, chords, 13., at_=(WHERE[0], WHERE[2])), quads=inside, spec=lambda b, i: np.where(np.arange(32) % 3 == int(b * 16) % 3, .9, .1).astype(np.float32) * math.exp(-since(b, chords)[1] * 10))

    # ------------------------------------------------ 57.86: "cause no one in the world": the streets close to a globe, a step on every word
    from .clips_ctrip import s_world
    s_world(s, 57.86, 59.63)

    # ------------------------------------------------ 59.63: "it says my name"; 60: the toms throw it about
    toms = at(60, 3, 6, 8, 10, 11, 12, 14)

    def close(b):
        w = .10 * math.sin(b * 6)
        d = lerp(74., 62., lin(b, 59.63, 60)) if b < 60 else lerp(150., 105., lin(b, 60, 61))
        return Eye(out(d, d * w, lerp(-3., 16., float(b >= 60))), to=c + np.array([0, -14. * (b >= 60), 0]), fov=25. if b < 60 else 25., k=.0, roll=.05 * math.sin(b * 9))

    def hop(b):
        j, t, _ = since(b, toms)
        if j < 0:
            return m
        q = math.exp(-t * 16)
        return m.but(up=15 * 4 * min(t / .055, 1) * (1 - min(t / .055, 1)), lean=.17 * q * (1 if j % 2 else -1), nod=.10 * q)
    air(s, 59.63, 61, close, mood="wire", expo=2.0, kick=0., look=lambda b, i: GRID | dict(WX=WHERE[0], WZ=WHERE[2], WBAND=5000., WI=(.08, .8, .58)), bend=lambda b: ring(b, toms, 14., at_=(WHERE[0], WHERE[2])),
        quads=lambda b, i: (hop(b).quads(**hero, keys=tuple(v * keysdown(b, toms) for v in (.06, 1.05, .78)), gain=1.5, dim=.1), said(b, i, power=1.25), .3, .8))

    # ------------------------------------------------ 61: she calls her name into it, twelve times, and every time we fall one screen deeper
    calls = [61 + j / 4 for j in range(8)] + [63., 63.16, 63.28, 63.41]
    pose = lambda level: (118., .50 * (1 if level % 2 else -1), .34, .42 * (1 if level % 2 else -1))
    path_ = np.array([(.06, 1.05, .78), (.05, .98, 1.05), (.10, .72, 1.35), (.34, .46, 1.40), (.74, .34, 1.34), (1.30, .24, .78)])

    def hue(level):
        x = min(level, 11) / 11 * 5
        q = min(int(x), 4)
        return path_[q] + (path_[q + 1] - path_[q]) * (x - q)

    def rows(b, i, level):
        h = hue(level) * 1.55
        return m.quads(face=tuple(h * .030), edge=tuple(h), ew=1.35, gain=1., bulge=0., dim=0., rim=tuple(h), keys=tuple(h * keysdown(b, calls)))
    deep = Deep(m, pose, lambda e, q, b, i, level: View("town", e, wire.but(**VOID), quads=q, reflect=False, detail=.5), fov=25., rows=rows, tall=1.12)

    def falling(b, i):
        j, t, nx = since(b, calls)
        gap = min(t + nx, .25)
        u = min(1., t / gap)
        x = max(j, 0) + (.72 * E_(u / .55, 3.) + .28 * u ** 3)
        v = deep(x, b, i)
        v.expo = 2.0
        return v
    own(s, 61, 63.5, falling)

    # ------------------------------------------------ 63.5: everything off; one line, and it speaks
    air(s, 63.5, 64, lambda b: Eye(c + n * 24., to=c, fov=26., k=0.), mood="wire", reflect=False, expo=2.0, kick=0., look=lambda b, i: VOID,
        quads=lambda b, i: (m.only_glass(gain=1.5, rim=(0, 0, 0), dim=.0, bulge=0., edge=(0, 0, 0)), said(b, i, power=1.35, ground=(0, 0, 0)), .0, 0.))
    return drop(s, E, m, c, n, front, side, out)


def spin(axis, a):
    """Turned by a round an axis."""
    x, y, z = np.asarray(axis, float) / np.linalg.norm(axis)
    c, s_ = math.cos(a), math.sin(a)
    K = np.array([[0, -z, y], [z, 0, -x], [-y, x, 0]])
    return np.eye(3) + s_ * K + (1 - c) * K @ K


def facing(front, up=(0., 1., 0.)):
    """Its right, its top and its front, when the screen looks that way."""
    f = np.asarray(front, float) / np.linalg.norm(front)
    r = np.cross(up, f)
    r /= np.linalg.norm(r)
    return np.stack([r, np.cross(f, r), f], 1)


def wake(rider, b, corners=((-50., 6., -30.), (50., 6., -30.)), n=16, step=.018, cols=((1.3, .24, .76), (.16, .95, 1.25)), fat=1.6, glow=2.6):
    """Two lines of light that it leaves behind it in the air."""
    out = []
    M_ = [rider(b - j * step) for j in range(n)]
    for corner, col in zip(corners, cols):
        P = [q.put(corner) for q in M_]
        for j in range(n - 1):
            a, e = (1 - j / (n - 1)) ** 1.4, (1 - (j + 1) / (n - 1)) ** 1.4
            out.append([*P[j], *P[j + 1], *(np.asarray(col) * a), *(np.asarray(col) * e), fat, glow * (.3 + .7 * a)])
    return np.array(out, np.float32)


def D_screen(v):
    from .demo import screen
    return screen(v, 1.)


def drop(s, E, m, c, n, front, side, out):
    base = dict(DARK)
    pink = dict(face=(.085, .070, .115), edge=(1.25, .20, .70), ew=1.1, glass=(.010, .006, .016), rim=(1.3, .24, .76))
    kicks = [v / 4 for v in sorted(set(s.kicks))]
    since_k = lambda b: since(b, kicks)
    glass = lambda b, i, col=PINK, **o: voice(s, b, i, col=col, ground=(.016, .004, .012), **o)
    lit = lambda b: .34 + 1.5 * math.exp(-since_k(b)[1] * 9)

    # ------------------------------------------------ 64: the drop: the computer has had enough of standing still. It jumps, and lands on every beat; the houses jump with it, and the town has two colours: blue night, pink light
    beats = [64 + j / 4 for j in range(17)]
    kb = lambda x: m.put((x, 9., 66.))
    K0 = kb(0.)
    knock = lambda b: math.exp(-since(b, beats)[1] * 15)

    def stomp(b, hits=beats, high=34., tilt=.20):
        """It comes down exactly on every hit, once on the left corner and once on the right one."""
        j, t, _ = since(b, hits)
        up, s_ = pound(b, hits, high), 1 if j % 2 else -1
        a_, q = min(1., up / high), math.exp(-t * 13)
        return m.but(up=up, lean=s_ * (tilt * a_ + .06 * q), nod=.13 * q - .20 * a_)

    def shots(b):
        """One long swing round it, from the ground up over the roofs."""
        u = smooth(lin(b, 64, 66))
        w = lerp(-.80, .62, u) + .05 * math.sin(b * 9)
        d = lerp(122., 108., u)
        p = c + (front * math.cos(w) + side * math.sin(w)) * d * (1 - .08 * knock(b)) + np.array([0, lerp(-27., 30., smooth(lin(b, 64.5, 66))), 0])
        return Eye(p, to=c + np.array([0, lerp(12., 2., u), 0]), fov=34. * (1 - .07 * knock(b)), roll=.16 * math.sin((b - 64) * PI) + .05 * knock(b) * (1 if since(b, beats)[0] % 2 else -1), k=.4)
    jumps = lambda b: ring(b, beats, 19., 560., at_=(WHERE[0], WHERE[2]))
    glare = lambda b, i: np.array(PINK) * (.35 + 1.1 * float(E.bass[i]) + .5 * float(s.K[i]))
    beam = lambda mc: lambda b, i: [(mc(b).put((0, 60., 90.)), glare(b, i), 60.)]              # what its screen throws on the houses
    halo = lambda b, x, z: dict(SHA=1.4 * math.exp(-since(b, beats)[1] * 6), SHR=34 + 560 * since(b, beats)[1], SHW=7., SH=PINK, SX=x, SZ=z)
    air(s, 64, 66, shots, mood="disco", expo=1.9, kick=0., look=lambda b, i: base | halo(b, WHERE[0], WHERE[2]), lamps=beam(stomp), bend=jumps,
        quads=lambda b, i: (stomp(b).quads(**pink, keys=tuple(v * lit(b) for v in PINK), gain=1.6, dim=.1), glass(b, i, power=1.2), .5, .8))
    bang(s, 64, 1.)

    # ------------------------------------------------ 66: with every swell of the bass the town folds up behind it and over us; 67.4: the siren lifts it, and us with it, up into the fold
    folds = [66., 66.25, 66.5, 66.75, 67., 67.25]
    R_ = [2600., 1150., 760., 560., 440., 360., 300.]

    def radius(b):
        j, t, _ = since(b, folds)
        w = 1 - math.exp(-t / .030) * math.cos(t * 44)
        return math.exp(lerp(math.log(R_[j]), math.log(R_[j + 1]), w))
    siren = E.glide("lead", 67.4, 68.)
    rise = lambda b: siren(b) if b >= 67.4 else 0.

    def lifts(b):
        g = rise(b)
        if b < 67.38:
            return stomp(b, folds + [67.5])
        u = lin(b, 67.38, 67.5)
        return m.but(up=14 * u + 86 * g, lean=.22 * math.sin((b - 67.4) * 30) * u, nod=-.18 * u)

    def under(b):
        f, g = smooth(lin(b, 66, 67.4)), rise(b)
        p = c + front * lerp(96., 104., f) + side * lerp(-34., 24., f) + np.array([0, lerp(-12., -8., f) + 95 * g, 0])
        return Eye(p, to=c + np.array([0, lerp(6., 26., f) + 52 * g, -30 * f]), fov=lerp(37., 45., f) * (1 - .05 * knock(b)), roll=.55 * (g - .5) * lin(b, 67.35, 67.5) - .10 * f, k=.5)
    folded = lambda b: (1., 20., 0., 0., -1., 0., radius(b) * (1 - .06 * E("bass", b)), 4.2, 0., 0., 40., 0., .02, 0.)
    air(s, 66, 68, under, mood="disco", expo=1.9, kick=0., reflect=False, look=lambda b, i: base | dict(LAMP=3.6, WIN=4.), lamps=beam(lifts), bend=folded,
        quads=lambda b, i: (lifts(b).quads(**pink, keys=tuple(v * lit(b) for v in PINK), gain=1.6, dim=.1), glass(b, i, power=1.2), .5, 0.))

    # ------------------------------------------------ 68: through the town, rolled up into a tube of golden streets. The bass presses it; the computer flies ahead of us and turns a somersault on every beat, and light runs round from the wall
    C1, W1 = np.array([-564., -366.6]), flat((-.966, .2586))
    d1, n1 = np.array([W1[0], 0, W1[1]]), np.array([-W1[1], 0, W1[0]])
    hits = [68 + j / 4 for j in range(12)]
    lw = lambda b: 700. * (1 - .16 * E("bass", b))
    wall = [0., 2.2, -1.2, 3.0, .9, -2.4, 1.6, -.6]
    AHEAD = 250.

    def along(b):
        j, t, _ = since(b, hits)
        return -790. + 325. * (b - 68) + 34. * (max(j, 0) + 1 - math.exp(-t * 14))

    def struck(b):
        j, t, _ = since(b, hits)
        j = max(j, 0)
        return C1 + W1 * (along(hits[j]) + AHEAD) + np.array([n1[0], n1[2]]) * (wall[j % 8] * lw(b) / PI), t

    def tube(b):
        q, t = struck(b)
        return sheet(at=tuple(C1), way=tuple(W1), A=900., Lw=lw(b), roll=1., inside=True, jump=(38. * math.exp(-t * 7), 760 * t, 34., q[0], q[1]))
    axis = lambda b: tube(b)[22] + lw(b) / PI

    def spot(b, x, ang, r):
        p = np.array([C1[0], axis(b), C1[1]]) + d1 * x
        return p + (n1 * math.sin(ang) - np.array([0, 1., 0]) * math.cos(ang)) * r

    def rider(b):
        """The computer, a good way ahead: on every beat it is thrown to another place and turns over, and then its screen looks back at us again."""
        j, t, _ = since(b, hits)
        j = max(j, 0)
        e = E_(min(1., t / .17), 2.4)
        spot_ = lambda k: np.array([math.cos(k * 2.4 + .6) * 34., math.sin(k * 2.4 + .6) * 30. - 6.])
        x, y = spot_(j - 1) * (1 - e) + spot_(j) * e
        p = np.array([C1[0], axis(b), C1[1]]) + d1 * (along(b) + 118. + 26 * math.exp(-t * 9)) + n1 * x + np.array([0, y, 0])
        axes = (d1, n1, d1, np.array([0, 1., 0]))
        f = -d1 + .35 * n1 * math.sin(b * 5.1) + np.array([0, .22 * math.sin(b * 4.3), 0])
        return m.free(p, spin(axes[j % 4], TAU * e * (1 if j % 3 else -1)) @ facing(f) @ spin((0, 0, 1), .25 * math.sin(b * 6.)), size=.86)

    def pilot(b):
        g = lin(b, 70.75, 71)
        q = np.array([C1[0], axis(b), C1[1]]) + d1 * along(b) + np.array([0, 22 * math.sin(b * 5) - 90 * g ** 2, 0]) + n1 * 30 * math.sin(b * 3.3)
        return Eye(q, to=q + d1 * 100 + np.array([0, 9 * math.sin(b * 4 + 1) - 70 * g ** 2, 0]) + n1 * 9 * math.sin(b * 3.3 + 1.2), fov=56 * (1 - .08 * math.exp(-since(b, hits)[1] * 12)), roll=.8 * (b - 68) + .30 * math.sin(b * PI), k=1.)

    def tubed(b, i):
        q, t = struck(b)
        return base | dict(LAMP=4.6 + 1.6 * math.exp(-t * 9), WIN=0., SEAM=45., Z=(0, 0, 0), H=(0, 0, 0), A=(.02, .025, .06), MC=(.05, .06, .13), SHA=1.5 * math.exp(-t * 5), SHR=20 + 760 * t, SHW=10., SH=PINK if since(b, hits)[0] % 2 == 0 else CYAN, SX=q[0], SZ=q[1])
    air(s, 68, 71, pilot, mood="map", expo=1.9, kick=0., reflect=False, look=tubed, lamps=beam(rider), lines=lambda b, i: wake(rider, b), bend=tube,
        quads=lambda b, i: (rider(b).quads(**pink, keys=tuple(v * lit(b) for v in PINK), gain=1.6, dim=.1), glass(b, i, power=1.2), .5, 0.))
    q = Span(s, 70.75, 71); q.mul(EXPO=(1 - q.u) ** 1.5)

    # ------------------------------------------------ 71: four stabs, four blinks of the machine, and silence
    four = [lambda u: (c + n * (46 + 10 * u), c, 25., .10), lambda u: (K0 + front * 34 + side * 30 + np.array([0, 16., 0]), K0 + np.array([0, 2., 0]), 34., -.25),
            lambda u: (out(150 - 14 * u, 60., -30.), c + np.array([0, -8., 0]), 26., .20), lambda u: (c + n * (30 - 6 * u) + side * 6, c + side * 3, 30., -.12)]

    def blink(b):
        j = min(int((b - 71) * 4 + 1e-6), 3)
        p, to, fov, roll = four[j]((b - 71) * 4 - j)
        return Eye(p, to=to, fov=fov, roll=roll, k=.2)
    air(s, 71, 72, blink, mood="disco", expo=1.9, kick=0., look=lambda b, i: base, quads=lambda b, i: (m.quads(**pink, keys=tuple(v * 3. for v in PINK), gain=1.7, dim=.1), glass(b, i, power=1.4, col=(PINK, CYAN)[int(b * 4) % 2]), .5, .8))
    q = Span(s, 71, 72); f = (q.b * 4) % 1; q.mul(EXPO=np.where(q.b < .39, np.exp(-f * 2.2), np.where(q.b < .5, 0., np.exp(-f * 1.6)))); q.top(CHROMA=4 * np.exp(-f * 6))

    # ------------------------------------------------ 72: five notes of the bass fold a piece of the town: a curl, a pipe, half a ring, a doughnut
    C2, W2 = np.array([-159., -516.]), flat((-.966, .259))
    d2, n2 = np.array([W2[0], 0, W2[1]]), np.array([-W2[1], 0, W2[0]])
    up = np.array([0, 1., 0])
    A, L2 = 600., 260.
    r1, r2 = A / PI, L2 / PI
    notes = [72.125, 72.375, 72.4375, 72.625, 72.875]
    rolls, rings, highs = [0., .34, .68, 1., 1., 1.], [0., 0., 0., .0, .52, 1.], [0., 90., 190., 290., 380., 430.]
    riff = lambda b: [b + v / 16 for v in (2, 6, 7, 10, 14)]
    pump = lambda b: [b + v / 16 for v in (0, 2, 4, 7, 8, 12)]
    after = pump(73) + riff(74) + pump(75) + riff(76) + pump(77)[:4]
    s2 = E.glide("lead", 77.4, 78.)
    wail = lambda b: s2(b) if b > 77.4 else 0.

    def step(b, v):
        j, t, _ = since(b, notes)
        if j < 0:
            return v[0]
        return lerp(v[j], v[j + 1], 1 - math.exp(-t / .028) * math.cos(t * 40))
    mid = lambda b: np.array([C2[0], step(b, highs), C2[1]])
    struck2 = lambda b: math.exp(-since(b, after if b >= 73 else notes)[1] * 14)

    grown = lambda b: 1.55 if 73 <= b < 75 or 76 <= b < 77 else 1.      # while we fly over it there is more town on it

    def dough(b):
        puls = 1 + .13 * math.exp(-since(b, after)[1] * 11) if b >= 73 else 1.
        return sheet(at=tuple(C2), way=tuple(W2), A=A * grown(b), Lw=L2 * grown(b) * puls, roll=min(1., max(0., step(b, rolls))), ring=min(1., max(0., step(b, rings))), y=mid(b)[1], shade=.62 * lin(b, 72.3, 72.9))

    def lifted(b, i):
        """Every drum sends a wave of houses round the ring, both ways from the top; after 78 the slices fly apart."""
        x = np.abs(np.arange(128) / 128 * 2 - 1)                        # 0 at the top, 1 at the foot
        if b >= 78:
            u = b - 78
            return (np.random.default_rng(4).uniform(.35, 1., 128) * 620 * (1 - math.exp(-u * 3.4))).astype(np.float32)
        if b < 73:
            return np.zeros(128, np.float32)
        h = np.zeros(128)
        for t in after:
            q = b - t
            if 0 <= q < .34:
                h += (62 if 75 <= b < 76 or b >= 77 else 20) * np.exp(-((x - q * 4.2) / .085) ** 2) * math.exp(-q * 5)
        return h.astype(np.float32)

    def seen(w, d, high, roll=0., fov=25.):
        return lambda b: Eye(mid(b) + (n2 * math.cos(w(b)) + d2 * math.sin(w(b))) * d(b) * (1 - .08 * struck2(b)) + up * high(b), to=mid(b), fov=fov, roll=roll(b) if callable(roll) else roll, k=.2)
    fold_ = seen(lambda b: -.80 + .95 * smooth(lin(b, 72, 73.2)), lambda b: lerp(520., 660., smooth(lin(b, 72, 73))), lambda b: lerp(400., 140., smooth(lin(b, 72, 73))), lambda b: .10 * math.sin(b * 2.2))
    turn_ = seen(lambda b: .15 + .24 * count(b, pump(73), .07) - .35 * (b - 73), lambda b: 650., lambda b: 130. + 60 * math.sin(b * 5), lambda b: -.12 + .10 * (b - 73))

    # 74: the computer flies through the hole on every note of the bass, towards us and away again, and rolls over as it goes
    A74 = riff(74)

    def shuttle(b):
        j, t, nx = since(b, A74)
        if j < 0:
            return mid(b) - n2 * 420 * math.cos(PI / 2 * lin(b, 74, 74.125)) ** 1
        d = t + nx if j < len(A74) - 1 else .125
        u = min(1., t / d)
        return mid(b) + n2 * (1 if j % 2 == 0 else -1) * 430 * min(1., d / .19) * math.sin(PI * u) ** .8
    def through_it(b):
        j, t, nx = since(b, A74)
        d = (t + nx if j < len(A74) - 1 else .125) if j >= 0 else .125
        u = min(1., t / d) if j >= 0 else 0.
        look_ = face_(b).p - shuttle(b)
        return m.free(shuttle(b), facing(look_) @ spin((0, 0, 1), TAU * smooth(u) * (1 if j % 2 else -1)) @ spin((0, 1, 0), .4 * math.sin(b * 7)), size=1.05 * (1 + .10 * E("bass", b)))
    face_ = seen(lambda b: -.20 + .13 * math.sin((b - 74) * 5), lambda b: 640., lambda b: 60 + 70 * math.sin((b - 74) * 3.1), lambda b: .16 * math.sin((b - 74) * 4))

    # the flight: low over the golden streets, round the pipe and through the hole, along a screw that never ends
    def on_ring(b, f_, t_, high):
        er = d2 * math.sin(f_) + up * math.cos(f_)
        N = er * math.cos(t_) + n2 * math.sin(t_)
        return mid(b) + er * r1 * 1.55 + N * (r2 * 1.55 + high), N

    def screw(b):
        """How far along the ring and round the pipe: it presses on with every drum."""
        go = b - 73 + .055 * count(b, [v for v in pump(73) + riff(74) + riff(76) if v < 77], .06)
        return .55 + .60 * go, -.35 + 3.1 * go

    def skim(b, high=None):
        f_, t_ = screw(b)
        h = high(b) if high else 96.
        p, N = on_ring(b, f_, t_, h)
        q, M_ = on_ring(b, *screw(b + .085), h * .60)
        f = q - p
        side_ = np.cross(f, N)
        N = N + side_ / np.linalg.norm(side_) * .30 * math.sin(b * 5.2)
        return Eye(p, R=basis(f / np.linalg.norm(f), 0., N / np.linalg.norm(N)), fov=50. * (1 - .07 * struck2(b)), k=.6)
    dive = lambda b: skim(b, lambda b: 96. + 560. * (1 - E_((b - 73) / .42, 3.2)))

    def ahead(b):
        """The computer on the same screw, a good way in front; on every note of the bass it turns a somersault and looks back."""
        j, t, _ = since(b, A74 if b < 75.5 else riff(76))
        f_, t_ = screw(b + .155 + .015 * math.sin(b * 6))
        p, N = on_ring(b, f_, t_, 84. + 16. * math.sin(b * 9))
        e = E_(min(1., t / .11), 2.2) if j >= 0 else 0.
        look_ = skim(b).p - p
        return m.free(p, facing(look_, N) @ spin((1, 0, 0) if j % 2 else (0, 0, 1), TAU * e) @ spin((0, 1, 0), .35 * math.sin(b * 6)), size=.78 * (1 + .10 * E("bass", b)))
    # over the ring the town is a drawing: gold, and on the notes of the riff pink and blue
    drawn = lambda col, far=.42: lambda b, i: dict(NOGRID=1., Z=(.004, .003, .020), H=(.022, .008, .050), WI=tuple(v * (1.75 + .9 * struck2(b)) for v in col), WBAND=9000., WX=C2[0], WZ=C2[1], LAMP=1.2, WIN=4.0, WFAR=far, WTH=1.6, FOG=0., SEA=(0, .002, .004))
    HONEY = (1.10, .62, .14)

    # 75: and now we do the same; behind it we whip round and see it go
    def through(b):
        u = b - 75
        x = 600. - 700 * (u / .5) ** 1.6 if u < .5 else -100. - 640 * (1 - math.exp(-(u - .5) * 3.4))
        p = mid(b) + n2 * x + up * 26 * math.sin(u * 9) * (1 - smooth(lin(u, .3, .5))) + up * 150 * smooth(lin(u, .5, 1.))
        w = PI * E_((u - .47) / .13, 2.6)                                # which way it looks: 0 ahead, pi back at the ring
        f = -n2 * math.cos(w) + d2 * math.sin(w)
        t = p + f * 300
        g = smooth(lin(u, .56, .66))
        return Eye(p, to=t * (1 - g) + mid(b) * g, fov=lerp(30., 60., smooth(lin(u, .1, .5))) if u < .52 else lerp(60., 27., smooth(lin(u, .52, .8))), roll=2.6 * smooth(lin(u, .0, .55)) - PI * smooth(lin(u, .52, .62)) * .82, k=lerp(.2, 1., smooth(lin(u, .1, .5))) if u < .52 else lerp(1., .2, smooth(lin(u, .52, .8))))

    # 76: every note of the riff another side of it, and the other world: the drawing, the town
    sides = [(.35, 620., 120., .1), (-1.05, 640., 330., -.35), (.9, 560., -120., .3), (.05, 520., 620., -.15), (-.45, 600., 40., .45), (.25, 650., 200., 0.)]

    def flipped(b):
        j = max(since(b, riff(76))[0] + 1, 0)
        w, d, h, r = sides[j]
        u = since(b, riff(76))[1] if j else b - 76
        return seen(lambda b: w + .5 * u, lambda b: d, lambda b: h, r)(b)
    whirl = seen(lambda b: .25 + .5 * (b - 77) + 5.2 * wail(b), lambda b: 640. - 45 * count(b, pump(77)[:3], .05) + 120 * wail(b), lambda b: 200. - 120 * wail(b), lambda b: .3 * (b - 77) - 1.5 * wail(b))
    gold = lambda b, i: base | dict(LAMP=8.0 + 3.0 * struck2(b), WIN=2.2, FLOOD=.35, FOG=0., SATUR=.75, Z=(.004, .003, .020), H=(.022, .008, .050))
    wired = lambda col: lambda b, i: dict(NOGRID=1., Z=(0, 0, 0), H=(0, 0, 0), WI=tuple(v * (1.75 + .8 * struck2(b)) for v in col), WBAND=9000., WX=C2[0], WZ=C2[1], LAMP=0., WIN=0., WFAR=.8, WTH=1.5)
    chase = dict(lamps=beam(ahead), lines=lambda b, i: wake(ahead, b, n=12, step=.012, fat=2.2), quads=lambda b, i: (ahead(b).quads(**pink, keys=tuple(v * lit(b) for v in PINK), gain=1.6, dim=.1), glass(b, i, power=1.2), .5, 0.))
    for b0, b1, eye, o in ((72, 73, fold_, {}), (73, 74, dive, {}), (74, 75, skim, chase), (75, 76, through, {}), (77, 77.4, whirl, {}), (77.4, 78, whirl, {})):
        low = 73 <= b0 < 75
        air(s, b0, b1, eye, mood="wire" if low else "map", expo=1.9, kick=0., reflect=False, look=drawn(HONEY) if low else gold, bend=dough, slices=lifted, **o)
    q76 = [76.] + riff(76) + [77.]
    for j in range(6):                                         # one flight; the notes only change the world we fly over
        air(s, q76[j], q76[j + 1], skim, mood="wire", expo=1.9, kick=0., reflect=False, look=drawn((HONEY, PINK, HONEY, CYAN, HONEY, PINK)[j]), bend=dough, slices=lifted, **chase)

    # ------------------------------------------------ 78: too much for it: the ring flies apart in slices; what stays is the machine, alone in the dark and green again
    away_ = seen(lambda b: .25 + .5 + 5.2 + .25 * (b - 78), lambda b: 760. - 200 * (1 - math.exp(-(b - 78) * 2.)), lambda b: 80., lambda b: -1.2 + .2 * (b - 78))
    air(s, 78, 79, away_, mood="map", expo=1.9, kick=0., reflect=False, look=lambda b, i: gold(b, i) | dict(LAMP=11. * (1 - lin(b, 78, 79)) ** 1.1), bend=dough, slices=lifted)
    q = Span(s, 78, 79); q.mul(EXPO=(1 - q.u) ** 1.1)
    face = dict(face=(.0, .045, .036), edge=(.12, 1.70, 1.28), ew=1.25)
    air(s, 79, 80, lambda b: Eye(out(lerp(170., 96., (b - 79) ** 1.6), 20 * (1 - (b - 79)), 4.), to=c + np.array([0, -10. * (1 - .8 * (b - 79) ** 2), 0]), fov=20.5, roll=.10 * (1 - (b - 79)), k=0.), mood="wire", reflect=False, expo=2.0, kick=0., look=lambda b, i: VOID,
        quads=lambda b, i: (m.quads(**face, keys=tuple(v * .5 for v in GREEN), gain=1.4, dim=.1), voice(s, b, i, least=.10 * (b > 79.5)), .3, .0))
    q = Span(s, 79, 80); q.mul(EXPO=np.where(q.u < .15, q.u / .15, np.where(q.b > 79.9, 0., 1.)))

    # ------------------------------------------------ 80: the second drop: everybody is there, the computer dances, twice as fast; four words, four blows that throw it back
    fast = [80 + b + v / 16 for b in range(2) for v in (0, 2, 4, 5, 7, 8, 10, 11, 12)]
    blows = [81.28, 81.40, 81.48, 81.58]

    def dance(b):
        j, t, _ = since(b, fast)
        j2, t2, _ = since(b, blows)
        g = math.exp(-t2 * 11) if j2 >= 0 else 0.
        if j2 >= 0:
            return m.but(up=5 * g, lean=.12 * g * (1 if j2 % 2 else -1), nod=-.26 * g)
        up = pound(b, fast, 26., .20)
        return m.but(up=up, lean=(.18 * min(1., up / 20) + .06 * math.exp(-t * 14)) * (1 if j % 2 else -1), nod=.08 * math.exp(-t * 14) - .12 * min(1., up / 20))

    def party(b):
        w = .5 * math.sin((b - 80) * 2.1) + .12 * (count(b, fast, .05) % 2)
        near = sum(E_((b - x) / .05) for x in blows if b >= x) / 4
        d = 158 - 70 * near
        k_ = math.exp(-since(b, fast)[1] * 14)
        return Eye(c + (front * math.cos(w) + side * math.sin(w)) * d * (1 - .05 * k_) + np.array([0, -16 + 10 * near, 0]), to=c + np.array([0, lerp(3., -2., near), 0]), fov=30., roll=.12 * math.sin(b * 4.2), k=.3)
    halo2 = lambda b: dict(SHA=1.3 * math.exp(-since(b, fast + blows)[1] * 8), SHR=34 + 560 * since(b, fast + blows)[1], SHW=7., SH=CYAN if since(b, fast + blows)[0] % 2 else PINK, SX=WHERE[0], SZ=WHERE[2])
    air(s, 80, 82, party, mood="disco", expo=1.9, kick=0., reflect=True, look=lambda b, i: base | dict(LAMP=3.4, WIN=4.) | halo2(b), lamps=beam(dance),
        bend=lambda b: (1., 20., -20., 0., -1., 0., 420. * (1 - .10 * E("bass", b)), 4.2, 0., 0., 40., 0., .02, 0.),
        quads=lambda b, i: (dance(b).quads(**pink, keys=tuple(v * 3. for v in PINK), gain=1.7, dim=.1), glass(b, i, power=1.4), .5, .8), CROWD=1., ARMS=.85, JUMP=1.)
    bang(s, 80, 1.)

    # ------------------------------------------------ 82: what is left of its picture flies out of the broken glass and writes
    H = at(82, 0, 2, 4, 7, 10) + at(83, 0, 2, 4, 7, 10, 11, 12) + at(84, 0, 2, 4, 7) + at(85, 0, 2, 4, 7, 10, 11, 12)
    seat = np.array([14., 9., 196.])
    keep = G.Sign

    def burst(n_, rng):
        q = rng.random((n_, 2)) - .5
        return c + side * (q[:, :1] * 44) + np.array([0, 1., 0]) * (q[:, 1:] * 33) + front * 3
    sign = hack_sign(s, H, seat, frm=burst)
    hits2 = lambda b: math.exp(-since(b, H + at(87, 0, 4, 8, 12) + [88., 89.])[1] * 14)

    def eye(b):
        w = float(np.mean([np.interp(b + d, [82, 83, 84, 85, 86, 87, 88, 89.1], [-.62, -.16, .46, .20, .0, -.05, .04, .0]) for d in np.linspace(-.35, .35, 9)]))
        r = 118 + 6 * math.sin((b - 82) * .9)
        p = np.array([14., 0., 78.]) + np.array([math.sin(w) * r, 9. + 3 * abs(w), math.cos(w) * r])
        return Eye(p, to=(14, 83, 78), fov=33 * (1 - .035 * hits2(b)), k=.3, roll=-.16 * w)
    jump = [((j,), 87 + j / 4, 9., .10) for j in range(4)] + [((0, 1, 2, 3), 88., 12., .12)]
    air(s, 82, s.b1, eye, expo=1.7, kick=.0, look=lambda b, i: base | dict(AUR=.0), sign=lambda b, i: G.all_of(sign(b, i, jump=jump), sign.cursor(b, start=81.9)), lines=lambda b, i: sign.trails(b),
        bangs=salvo(s, 88, 88.1, .04, where=(14, 680, -60), spread=(200, 40, 40), size=170, power=3.0, seed=12, colours=(1, 1)),       # one, on the last blow
        CROWD=1., ARMS=.85, JUMP=1.)
    Span(s, 84.75, s.b1).set(ARMS=.66)
    bang(s, 88, .5)
    return s
