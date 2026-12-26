"""A Christmas greeting with a name in it: at the end the words "Merry Christmas," and the name appear, letter by letter, on the drums.

Four films, one for each song: a spark writes the words (lastchristmas), they are a neon sign with light bulbs (rocking), a constellation (sleighbells),
or they drop in one after the other in front of the cameras (guvlangsyne).
The name comes from outside:   python render.py film christmas_greeting_rocking --name "Ada"   (without it: "Everyone")"""
import os
from functools import lru_cache, partial

import numpy as np
from PIL import ImageFont

from films import Missing
from . import FONTS, diner as D
from . import shapes as S
from .looks import diner, nordlys, tubes                       # noqa: F401  (the colours, see film.json)
from .scenes import *                                          # noqa: F401,F403
from .songs import ROLL

NAME = " ".join(os.environ.get("XMAS_NAME", "").split()) or "Everyone"
WORDS_ = NAME.split(" ", 1)                                    # a second word gets a line of its own if the film has room for one
N = len(NAME.replace(" ", ""))                                 # so many letters light up


def spread(times, n):
    """The hits for n letters, out of a list for some other number of letters. In bars, or in beats; they stay on a grid of sixteenths if there is room."""
    if n == len(times):
        return list(times)
    v = np.interp(np.linspace(0, len(times) - 1, n), np.arange(len(times)), times)
    step = 4 if times[0] > 200 else 16                         # beats, or bars
    r = np.round(v * step) / step
    return list(r if (np.diff(r) > 0).all() else v)


def line(text, width, high, middle, foot, top, font, track=0., tall=1., **own):
    """One line for shapes.lettering, as wide as it may be without getting taller than `high`."""
    f = ImageFont.truetype(str(FONTS / font), 200)
    for ch in text.replace(" ", ""):
        if bytes(f.getmask(ch)) == bytes(f.getmask("\uffff")):
            raise Missing(f'The font of this film ({font}) has no letter "{ch}". Write the name another way, or take another of the four greeting films.')
    b = f.getbbox(text)
    width = min(width, high / tall * (b[2] - b[0] + track * 200 * (len(text) - 1)) / (b[3] - b[1]))
    return (text, width, middle, foot, top, *([dict(font=font, track=track, tall=tall, **own)] if own else []))


if N > 24:
    raise Missing("The name is too long: 24 letters are the most.")

# the words at the end: (text, width, height of its middle, colour at the foot, colour at the head). They are made only for the film that is drawn,
# so a name needs its letters only in the font of that film
IVORY, ROSE = (1.15, .98, 1.02), (1.05, .72, .92)
SWASH, ROUND, SCRIPT, BRUSH = "BerkshireSwash-Regular.ttf", "LilitaOne-Regular.ttf", "Lobster-Regular.ttf", "Pacifico-Regular.ttf"
WORDS = dict(
    lastchristmas=lambda: partial(S.lettering, font=SWASH,
                          lines=[("Merry", 1.52, 1.95, ROSE, IVORY), ("Christmas,", 2.20, 1.30, ROSE, IVORY), line(NAME, 2.08, 0.74, .57, (1.15, .10, .40), (1.20, .55, .80), SWASH)]),
    guvlangsyne=lambda: partial(S.lettering, font=ROUND, deep=.085, track=.05,
                        lines=[("Merry", 1.44, 2.02, (1., .55, .05), (1.25, 1.05, .25)), ("Christmas,", 2.20, 1.46, (.10, .85, .15), (.65, 1.35, .35)),
                               line(WORDS_[0], 1.98, 0.48, .84, (1.1, .08, .50), (1.35, .45, .95), ROUND, .05)]
                        + [line(w, 1.10, 0.57, .21, (.10, .62, 1.1), (.55, 1.25, 1.4), ROUND, .05) for w in WORDS_[1:]]),
    sleighbells=lambda: partial(S.lettering, font=SCRIPT, deep=.075, track=.055, dots=True,
                        lines=(("Merry", 1.46, 1.98, (.45, .95, 1.), (1.05, 1.2, 1.25)), ("Christmas,", 2.20, 1.36, (.45, .95, 1.), (1.05, 1.2, 1.25)),
                               line(NAME, 1.94, 0.89, .575, (1.15, .72, .22), (1.35, 1.22, .80), SCRIPT, .055))),
    rocking=lambda: partial(S.lettering, font=BRUSH, deep=.07, track=.12,
                    lines=(("Merry", 1.52, 3.43, (.10, .95, .95), (.80, 1.35, 1.30)), ("Christmas,", 2.42, 2.82, (.10, .95, .95), (.80, 1.35, 1.30)),
                           line(NAME, 2.02, 0.67, 2.03, (.85, .02, .09), (1.25, .10, .20), "AlfaSlabOne-Regular.ttf", .07, 1.28, frame=(2.52, 1.02)))))


@lru_cache(None)
def words_of(film):
    """The words of one film, for show.Clip."""
    return WORDS[film]()


def lastchristmas(s):
    """The tree finds its heart; a spark writes the greeting, one letter on every drum hit; the music
    stops to listen to one heart beating; the last hit sets off the fireworks."""
    s.gentle = .60                                                             # all the force, less of the glitch
    roll_in(s, 22.75, 23.75, [23 + r / 16 for r in ROLL[:-1]])
    fly(s, [k(22.75, -.7, .20, 2.8, 1.15, -.12), k(23.75, .5, .04, 3.3)])
    implode(s, 23.75, 24, .35, amount=.95, yaw=(.5, .9), dist=(3.3, 1.7), deepest=4)
    punch(s, 24, 26); boom(s, 24, 3, 2.3, 1.8); dance(s, 26, 28); lasers(s, 24, 26, "star")
    fly(s, thrown(24, .9) + [k(26, 2.3, .10, 3.6), k(28, 2.3, .10, 3.6)]); eight(s, 26, 28, 2.3, near=2.2)
    # the needles fall, and get up again as a heart
    beatheart(s, 30, 32); fly(s, [k(30, .35, .05, 3.8, 1.2, ease="cut"), k(31, -.35, .02, 3.9, 1.2, .06), k(32, .0, .02, 3.4, 1.2)]); lasers(s, 30, 32, "tunnel")
    shed(s, 28, 30, to=True)
    punch(s, 32, 33, breath=.06); slicer(s, 33, 34); bloom(s, 32, "heart", "tree", 1.25, swirl=0., bulge=.10); fly(s, [k(32, .0, .03, 3.6, 1.2), k(33, .8, .10, 3.8), k(34, 1.6, .10, 3.6)])
    orbitals(s, 34, 36); q = punch(s, 36, 38); q.set(LPAT=3); q.vel(LPH=.5); top(s, 38, 40)
    fly(s, [k(34, 1.6, .10, 3.6), k(34.8, 2.6, .34, 3.5, 1.1, .10), k(35.5, 3.8, -.08, 2.9, 1.2, -.10), k(36, 4.6, -.10, 2.3, .8)] + climb(36.2, 1.7, 4.9, .9, 2.0, 1.45) + [k(38.4, 11.3, .10, 3.7, ease="out"), k(40, 12.2, .06, 3.5)])
    # 40: the heaviest stretch
    punch(s, 40, 42); boom(s, 40, 3, 2.3, 1.75, seed=3); bullet(s, 42, 44, yaw=1.8); stomp(s, 44, 46); forest(s, 46, 48); twister(s, 48, 49.75)
    lasers(s, 40, 42, "cross"); lasers(s, 44, 46, "fan"); lasers(s, 46, 48, "star"); lasers(s, 48, 49.75, "sweep")
    fly(s, thrown(40, .1, 1.1, 4.1) + [k(42, 1.8, .10, 3.3)])
    fly(s, [k(44, 1.8 + PI, .10, 3.7), k(46, 5.7, .06, 3.7)]); tilts(s, 44, 46, .22)
    fly(s, [k(46, .30, .16, 4.5, 1.0, ease="cut"), k(48, -.25, .13, 4.1, 1.0)])
    fly(s, [k(48, .2, .08, 3.6, ease="cut"), k(49.75, 1.0, .08, 3.4)]); vertigo(s, 48, 49.75)
    implode(s, 49.75, 50.75, .75, yaw=(1.0, 2 * PI), dist=(3.4, 2.6), deepest=0)
    # 50.75: what is left of the tree is one spark. It writes, one letter on every hit
    hits = [51 + v / 4 for v in (0, 1, 2, 2.5, 3)] + [52 + v / 8 for v in range(10)] + spread([53 + v / 4 for v in (2.5, 3, 4, 5, 6.5)], N)
    works = [(56, -1.22, 3.62, 1.05), (56.03, 1.22, 3.62, 1.05), (56.25, .0, 4.35, 1.0), (56.625, -1.45, 4.20, .75), (57, 1.35, 4.10, .95), (57.5, -1.30, 3.50, .95), (57.875, .45, 4.45, .75), (58, 1.40, 3.45, .90), (58.5, -.75, 4.30, 1.05), (59, 1.15, 3.95, 1.05), (59.5, -1.35, 3.70, 1.0), (59.75, .10, 4.45, .85)]
    q = greeting(s, 50.75, s.b1, s.bank, hits, heart_at=55, works=works)
    fly(s, [k(50.75, 0., .02, 2.6, 1.12), k(51, -.24, .02, 2.45, 1.86, -.04, cx=.03), k(51.85, .16, .05, 2.60, 1.94, .03, cx=-.03), k(52.1, -.24, .02, 3.20, 1.40, -.04, cx=.02), k(53.1, .20, .04, 3.35, 1.36, .04, cx=-.02),
            k(53.5, -.26, -.03, 3.05, .74, -.05, cx=.03), k(54.9, .16, .04, 3.00, .74, .04, cx=-.03), k(55.25, .05, .03, 3.70, 1.36, .0, "out"), k(56, .0, .02, 3.55, 1.38)])
    fly(s, [k(56, .0, .02, 3.30, 1.38, ease="cut"), k(56.6, .06, .04, 3.86, 1.42, .0, "out"), k(58, -.10, .03, 3.84, 1.42), k(59.4, .10, .03, 3.80, 1.42), k(s.b1, .0, .02, 3.76, 1.42)])
    q.mul(FOV=1 + .07 * q.kickback); q.add(ROLL=.02 * q.kickback * q.dir)
    lasers(s, 51, 55, "fan", .42)
    s.ring(56, .45, 3.2, .12); s.ripple(56, .20)


def rocking(s):
    """A 1950s star turn: the tree sings and winks, and the snowmen melt; the children know all the moves,
    Father Christmas gets his four kisses, and then the name goes up in lights, one stab a letter."""
    s.mode = "rave"
    P = dict(specs=None, pearl=None, ribbon=None, ears=None)
    # 85.75: a glimpse, and the band stops
    q = vogue(s, 85.75, 86); q.set(CROWD=0); D.glam(s, 85.75, 86, mouth="smile", wide=.8); lasers(s, 85.75, 86, "star"); fly(s, [k(85.75, -.45, .02, 1.75, 1.32, -.14), k(86, -.10, .05, 3.4, 1.2, ease="in")])
    # 86: one spot, one microphone
    q = base(s, 86, 87); q.vel(SPIN=0, LPH=.2)
    q.set(TREEL=.46, AMB=.05, LBR=.35, LG=.10, RIM=.25, STARF=0, STARL=.5, RIG=0, CROWD=0, LPAT=0, REFL=.25, ROCK=.06 * np.sin(q.b * PI / 2), STRETCH=.05 * q.lead, BREATH=.05 * np.exp(-q.b / .4), CHROMA=0)
    D.spot(s, 86, 87); D.glam(s, 86, 87, look=(.10 * np.sin(q.b * PI / 2), 0. * q.b), lid=.62 + .38 * (q.lead > .55), mouth="sing", wide=clip(q.lead * 1.25), mike=(.26, .0), turn=0., **P)
    fly(s, [k(86, .42, .03, 3.2, 1.22), k(87, -.10, .0, 2.35, 1.20)])
    # 87: four stabs, and the tree is dressed
    q = base(s, 87, 88); q.vel(SPIN=0); q.set(RIG=0, CROWD=0, TREEL=.80, BREATH=.10 * q.k, STRETCH=-.08 * q.K)
    D.glam(s, 87, 88, look=(0. * q.b, 0. * q.b), lid=.25, mouth="sing", wide=clip(q.lead * 1.25), pearl=D.drops_in(q, 87), ears=D.drops_in(q, 87.25), ribbon=D.drops_in(q, 87.5), specs=D.drops_in(q, 87.75), turn=0.)
    fly(s, [k(87, -.30, .06, 2.9, .95, -.08, "cut"), k(87.25, .30, .02, 2.8, 1.12, .08, "cut"), k(87.5, -.20, -.04, 3.0, 1.62, -.06, "cut"), k(87.75, .0, .02, 2.3, 1.32, .0, "cut"), k(88, .0, .02, 2.2, 1.32)])
    for b in at(87, 0, 4, 8, 12):
        z = Span(s, b, b + .25); z.mul(DIST=1 + .22 * np.exp(-z.sec / .07)); s.ring(b, .45, 2.2, .09)
    # 88: left, right, and over the rim
    q = base(s, 88, 89); q.vel(SPIN=0); q.set(RIG=0, CROWD=0, STARF=0)
    slide = -.28 * ease((q.beat - 88.5 * 4 + .15) / .3)
    look = np.where(q.beat < 353, -1., np.where(q.beat < 354, 1., 0.)), 0. * q.b
    D.glam(s, 88, 89, look=look, lid=.34, mouth=[(88, "side"), (88.5, "pout"), (88.75, "side")], specs=slide, wink=[88.78], ting=[88.80], turn=.5 * look[0])
    fly(s, [k(88, -.35, .04, 3.1, 1.22, .10, "cut"), k(88.25, .35, .04, 3.1, 1.22, -.10, "cut"), k(88.5, .0, .02, 2.55, 1.28, 0., "cut"), k(89, .0, .0, 1.75, 1.34, 0.)])
    z = Span(s, 88.72, 89); z.set(TREEL=.35, LBR=.4, LG=.1)
    # 89: that is what set it off
    punch(s, 89, 91); boom(s, 89, 2.5, 2.5, 1.7); lasers(s, 89, 91, "star"); D.glam(s, 89, 91, still=True, mouth="smile", wide=.7, look=(0., 0.), turn=0.)
    fly(s, thrown(89, -.3, 1.2, 4.0, turn=.4) + [k(91, .35, .05, 3.4, 1.22)])
    vogue(s, 91, 92); lasers(s, 91, 92, "cross"); D.glam(s, 91, 92, mouth="side"); fly(s, [k(91, .35, .05, 3.4, 1.22), k(92, -.25, -.06, 2.6, 1.2, .08)])
    # 92: two admirers. 93: no admirers
    q = base(s, 92, 93); q.vel(SPIN=0); q.set(RIG=0, CROWD=0, ROCK=.08 * np.sin(q.b * PI), BREATH=.08 * q.k)
    look = np.where(q.b < 1, -1., np.where(q.b < 2, 1., 0.)), .1 + 0. * q.b
    D.glam(s, 92, 93, look=look, lid=.34, mouth=[(92, "side"), (92.5, "pout"), (92.74, "kiss")], specs=-.28 * ease((q.b - .1) / .3), wink=[92.76], ting=[92.78], turn=.35 * look[0])
    q = gulp(s, 93, 94); q.set(RIG=0, CROWD=0); D.glam(s, 93, 94, mouth=[(93, "sing"), (93.4, "smile")], wide=.9, look=(np.where(q.b < 2, -.9, .9), .5 + 0. * q.b), specs=-.28 * (1 - ease((q.b - 2.6) / .4)), turn=0., still=True)
    q = Span(s, 92, 94); D.cast(s, 92, 94, lambda q: D.snowmen(q, melt=93., enter=.8))
    fly(s, [k(92, -.10, .06, 4.75, 1.18, 0., "cut"), k(93, .08, .04, 4.40, 1.14), k(93.4, .05, .16, 4.3, 1.0), k(94, -.10, .26, 4.1, .92)])
    # 94: from the floor up
    twister(s, 94, 96, 1.); lasers(s, 94, 96, "fan"); D.glam(s, 94, 96, mouth="smile", still=True); worm(s, 94, 96, 2.9, -.30, 1.30, .0, .5)
    # 96: one child, two children, shades; one breath
    q = base(s, 96, 97); q.vel(SPIN=0); q.set(RIG=0, CROWD=0, STRETCH=-.10 * q.K, BREATH=.08 * q.k)
    D.glam(s, 96, 97, look=(np.where(q.b < 1, -1., np.where(q.b < 2, 1., 0.)), .5 * (q.b < 2)), lid=.25, mouth=[(96, "pout"), (96.5, "side")], specs=np.where(q.b < 2, -.28, -.28 * (1 - ease((q.b - 2) / .25))), turn=0.)
    D.cast(s, 96, 97, lambda q: D.kids(q, come=(0., .25), enter=.35))
    fly(s, [k(96, -.10, .06, 4.3, 1.10, 0., "cut"), k(97, .0, .03, 3.9, 1.10)])
    # 97: the routine
    stomp(s, 97, 100); D.cast(s, 97, 100, lambda q: D.kids(q)); D.glam(s, 97, 100, mouth=[(97, "smile"), (98.5, "sing"), (99, "smile")], wide=.6); lasers(s, 97, 98.5, "cross"); lasers(s, 98.5, 100, "star")
    s.ring(97, 1.1, 2.8, .15); big(s, 97)
    fly(s, thrown(97, .3, 1.6, 4.5, p1=.08, turn=-.4) + [k(98.6, -.25, .22, 4.6, 1.10), k(99.4, .30, -.04, 4.3, 1.15, .06), k(100, .0, .02, 2.6, 1.30, .0, "in")])
    # 100: a print on every beat
    faces = [dict(mouth="smile", wide=.8), dict(mouth="kiss", specs=None, lid=1.), dict(mouth="side", specs=-.28, look=(-.9, 0.)), dict(mouth="sing", wide=1., specs=None, lid=.2, look=(0., 0.)), dict(mouth="pout", specs=-.28, look=(.9, 0.)), dict(mouth="smile", wide=1., specs=None, lid=.3, wink=[101.3], look=(0., 0.))]
    H = at(100, 0, 4, 8, 12) + at(101, 0, 4)
    q = base(s, 100, 102); q.vel(SPIN=0)
    for j, h in enumerate(H):
        e = H[j + 1] if j < 5 else 102
        D.glam(s, h, e, turn=0., **faces[j]); fly(s, [k(h, (-.12, .12, -.10, .10, -.12, .12)[j], .02, 2.90, 1.36, 0., "cut"), k(e, 0., .02, 2.78, 1.36)])
    D.popart(s, 100, H, 102, 102)
    # 102: the band stops. Look who is here
    q = base(s, 102, 103); q.vel(SPIN=0); near = ease((q.b - 1.6) / 2.2)
    q.set(RIG=0, CROWD=0, TREEL=.70, AMB=.07, LBR=.8, LG=.2, REFL=.25, MOVEX=-.55 + .17 * near, ROCK=.05 * np.sin(q.b * PI / 2) + .16 * near)
    D.spot(s, 102, 103, x=.60, wide=1.15); D.glam(s, 102, 103, look=(1. + 0. * q.b, .1 + 0. * q.b), lid=.40, mouth=[(102, "side"), (102.4, "sing"), (102.85, "kiss")], wide=clip(q.lead * 1.2), specs=-.28 * ease((q.b - .3) / .3), turn=.30)

    def shy(q):
        def m(j, i, C, sid):
            b = float(q.b[j]); come = float(ease_out(b / 1.2, 3)); t = float(near[j])
            a, r, o = D.body(s, C, "nick", .50, .93 + 1.6 * (1 - come), .25, sid, LIFT=.42 + .03 * np.sin(b * 9) * t, ROCK=.05 * np.sin(b * PI) + .10 * t, JIT=.008 * t, TREEL=1., PUMP=.25 * abs(np.sin(b * PI)))
            return a, r, D.nick(sid, (-.95, -.15) if b > 1.3 else (.0, -.6), 0, "eye", b, o, pupil=.40 - .14 * t)
        return [m]
    D.cast(s, 102, 103, shy)
    fly(s, [k(102, .06, .04, 4.4, 1.18, 0., "cut"), k(103, -.03, .02, 3.85, 1.20)])
    # 103: four stabs, four kisses. 104: it goes to his head
    D.kisses(s, 103, at(103, 0, 4, 8, 12), 104); D.smitten(s, 104, 105, at(104, 0, 4, 8), 104.6)
    fly(s, [k(103, .10, .02, 2.5, 1.12, .10, "cut"), k(103.25, -.10, .02, 2.45, 1.12, -.12, "cut"), k(103.5, .08, .06, 2.4, 1.18, .08, "cut"), k(103.75, -.06, -.02, 2.3, 1.08, -.06, "cut"), k(104, .0, .02, 2.6, 1.12, .0, "cut"), k(104.6, .0, .02, 2.9, 1.16), k(105, .0, .0, 3.3, 1.22)])
    for b in at(103, 0, 4, 8, 12):
        z = Span(s, b, b + .25); z.mul(DIST=1 - .16 * np.exp(-z.sec / .09)); s.ring(b, .5, 2.3, .07)
    # 105: off he goes, round and round the tree
    punch(s, 105, 107); boom(s, 105, 2, 2, 1.7, seed=1, frm="nick", to="tree"); lasers(s, 105, 107, "star"); D.glam(s, 105.4, 107, still=True, mouth="smile", wide=.8, turn=0.)
    slicer(s, 107, 108); D.glam(s, 107, 108, mouth="sing", wide=.8); lasers(s, 107, 108, "cross"); D.cast(s, 105.5, 108, lambda q: D.cupid(q, 105, D.orbit()))
    fly(s, thrown(105, -.4, 1.2, 4.7, turn=.6) + [k(107, .5, .16, 4.6, 1.25, .06), k(108, -.3, .0, 4.3, 1.25)])
    # 108: the children saw that
    q = jig(s, 108, 109, crowd=False); q.set(PUMP=0, LIFT=0, ROCK=0, STRETCH=-.06 * q.K, MOVEX=-.62, SCALE=.62, TREEL=1., REFL=.3)
    fall_ = np.where(q.b < 2.9, lerp(-1., 1., clip(q.b / 2.9)), 0.); up_ = np.where(q.b < 2.9, -.80, 0.)
    D.cast(s, 108, 109, lambda q: [aghast(s, q, fall_, up_)] + D.cupid(q, 108, D.flypast(), .36, 8, -1.6, .20)); pair(s, 108, 109, fall_, up_)
    fly(s, [k(108, .04, .02, 3.75, 1.35, .0, "cut"), k(109, -.04, -.02, 3.5, 1.20)])
    # 109
    equal(s, 109, 111); lasers(s, 109, 111, "fan"); D.glam(s, 109, 111, mouth="smile", still=True); eight(s, 109, 111, 0., .85, 2.3, 4.0); s.ring(109, 1.1, 2.8, .15); big(s, 109)
    top(s, 111, 112); lasers(s, 111, 112, "tunnel"); D.glam(s, 111, 112, mouth="sing", wide=.9, still=True); fly(s, [k(111, .0, .08, 3.8, 1.2, ease="cut"), k(112, .2, .05, 3.0, 1.25)]); swish(s, [111])
    # 112: an eye, a mouth, the lot, a wink
    q = base(s, 112, 113); q.vel(SPIN=0); q.set(RIG=0, CROWD=0, BREATH=.05 * q.K)
    D.glam(s, 112, 113, look=(np.where(q.b < .5, -.9, 0.), 0. * q.b), lid=np.where(q.b < 1, .20 + .8 * (np.abs(q.b - .55) < .10), .3), mouth=[(112, "side"), (112.25, "kiss"), (112.4, "smile"), (112.75, "side")], wide=.8,
           specs=np.where(q.b < 2, 9., np.where(q.b < 3, 0., -.28 * ease((q.b - 2.8) / .2))), wink=[112.80], ting=[112.82], turn=0.)
    fly(s, [k(112, .0, .0, 1.34, 1.42, .08, "cut", cx=.46), k(112.248, .0, .0, 1.28, 1.42, .05, cx=.49), k(112.25, .0, .0, 1.15, .95, -.10, "cut", cx=0.), k(112.5, .0, .0, 1.75, 1.38, .06, "cut"), k(112.75, .0, .0, 1.6, 1.34, .0, "cut"), k(113, .0, .0, 1.5, 1.34)])
    # 113: everybody
    stomp(s, 113, 115); lasers(s, 113, 115, "star"); D.glam(s, 113, 115, mouth=[(113, "smile"), (114, "sing"), (114.5, "smile")], wide=.8); D.cast(s, 113, 115, lambda q: D.kids(q, x=.80, z=.75, size=.36) + D.snowmen(q, x=1.30, z=.0, size=.46, enter=.5) )
    s.ring(113, 1.1, 2.8, .15); big(s, 113); fly(s, thrown(113, -.3, 1.5, 4.8, p1=.05, turn=.3) + [k(114.3, .25, .20, 5.0, 1.10), k(115, -.15, .02, 4.4, 1.15)])
    q = accordion(s, 115, 116, .30); D.glam(s, 115, 116, mouth="smile", specs=0.); lasers(s, 115, 115.75, "cross"); fly(s, [k(115, -.15, .02, 4.4, 1.15), k(115.75, .1, .02, 2.7, 1.30), k(116, .1, .02, 2.6, 1.32)])
    z = Span(s, 115.78, 116); z.set(TREEL=.02, LBR=.05, LG=0, AMB=.01, RIG=0, CROWD=0, STARL=.1, RIM=.05, REFL=.05)
    # 116: the sign
    hits = [116 + v / 8 for v in range(5)] + [117 + v / 16 for v in range(10)] + spread([118.25, 118.75, 119.25, 119.75], N)
    q = D.marquee(s, 116, s.b1, words_of("rocking").keywords, hits, 120, 123.375)
    shots = [k(116, -.22, .02, 2.40, 3.40, -.05, "cut"), k(116.9, .10, .02, 2.55, 3.38, .03), k(117, .16, .0, 3.62, 2.92, .03, "cut"), k(118, -.08, -.02, 3.66, 2.96, .0), k(118.248, -.05, .0, 3.70, 2.96)]
    for j, h in enumerate(hits[15:]):
        e = hits[16 + j] if j < N - 1 else 120
        shots += [k(h, (-.20, .18, -.16, .14)[j % 4], .02, 1.62, 2.03, (-.06, .05, -.05, .04)[j % 4], "cut"), k(e - .002, (-.10, .10, -.08, .06)[j % 4], .02, 1.44, 2.03, 0.)]
        z = Span(s, h, e); z.set(MOVEX=-q.middle[15 + j, 0]); z.mul(TREEL=.70 + .5 * np.exp(-z.sec / .12)); s.ring(h, .5, 2.2, .09)
    fly(s, shots + [k(120, .0, .02, 1.7, 2.10, .0, "cut"), k(121, -.05, .02, 4.05, 1.74, .0, "out"), k(122, .12, .05, 3.95, 1.72, .02), k(123, -.08, .02, 4.0, 1.72, -.02), k(123.6, .0, .02, 3.92, 1.74), k(s.b1, .0, .02, 3.84, 1.76)], drift=.5)
    z = Span(s, 120, 121.5); z.top(FB=.45 * np.exp(-z.sec / .3), SPARK=(z.sec < 1.8) * 1.); z.set(SPARKT=z.sec); s.ring(120, 1.0, 2.8, .15)
    D.cast(s, 120, s.b1, lambda q: D.star_turn(q, .52, at=120, wink=[122.75, 123.40], lower=[(122.5, 200)], mouth=[(120, "smile"), (122.5, "side"), (123.375, "kiss"), (123.9, "smile")])
           + D.kids(q, .27, .69, .55, enter=1., come=(.25, .5)) + D.snowmen(q, melt=123.375, x=1.12, size=.34, z=.1, enter=1., late=(.75, 99.)) + D.nick_waits(q, at=121.))
    D.sealed(s, 123.375)
    for b in (123, 123.375):
        z = Span(s, b, b + .3); z.mul(DIST=1 - .05 * np.exp(-z.sec / .12)); s.ring(b, .5, 2.4, .10)


def pair(s, b0, b1, look, up):
    """The nearer child's eyes and mouth."""
    q = Span(s, b0, b1)
    q.extra(lambda i, C: dict(decals=gape(0, float(look[i - q.i0]), float(up[i - q.i0]), float(q.b[i - q.i0]))))


def gape(sid, look, up, b, o=(0., 0.)):
    from . import gags as G
    if b > 2.95:                                             # best not to have seen anything
        return [(D.cateye(int(b * 8) % 25, int(b * 4), (.05, .85, .90) if sid else (1.45, .06, .16)), 0., 1.90, .20, 0., 0., .96, .38, .25, .12, sid, *o), (G.mouth("flat"), 0., 1.60, .20, 0., 0., .30, .17, .1, .12, sid, *o)]
    return [(G.eye(look, up, .36), e * .19, 1.93, .20, 0., 0., .38, .38, 0., .12, sid, *o) for e in (-1, 1)] + [(G.mouth("oh"), 0., 1.60, .20, 0., 0., .36, .27, .1, .12, sid, *o)]


def aghast(s, q, look, up):
    """The other child, just as shocked."""
    def m(j, i, C, sid):
        b = float(q.b[j])
        a, r, o = D.body(s, C, "ginger", .62, .66, .0, sid, STRETCH=-.06 * float(q.K[j]), TREEL=1.)
        return a, r, gape(sid, float(look[j]), float(up[j]), b, o)
    return m


def sleighbells(s):
    """It starts in the dark with one star; everything after that is light, until the lights of the tree go up into the sky
    and come back as the name."""
    s.gentle = .75
    # 30: dark. Only the star. The northern lights come up with the riser, and the lights climb the tree
    q = base(s, 30, 31, 5); q.vel(LPH=0); up = ease(q.u)
    q.set(LLEVEL=-.05 + 1.15 * up, TREEL=.06 + .34 * up, AMB=.02 + .08 * up, LG=.10 + .35 * up, STARL=1.5, STARF=.9 + .6 * up, RIM=.1 + .4 * up)
    aurora(s, 30, 31, "ring", .15 + 1.1 * up, .8, .2)
    fly(s, [k(30, -.5, -.10, 2.6, 1.55), k(31, .6, .04, 3.4)])
    implode(s, 31, 32, 1.75, yaw=(.6, 2.1), dist=(3.4, 1.4)); aurora(s, 31, 31.6, "helix", 1.2, .2, 1.2)
    # 32: the drop
    punch(s, 32, 34); boom(s, 32, 3, 2.6, 1.8); lasers(s, 32, 34, "star"); aurora(s, 32.75, 34, "ring", 1., 1.5)
    fly(s, thrown(32, 2.2, 1.1, 4.0) + [k(34, 3.6, .16, 3.7)])
    # 34: wrapped in it
    gulp(s, 34, 36, .24); aurora(s, 34, 36, "helix", 1.25); eight(s, 34, 36, 3.6, near=2.3, far=3.9)
    # 36: the star is a lighthouse, once round on every beat
    base(s, 36, 38); lighthouse(s, 36, 38); fly(s, [k(36, .4, .02, 4.0, 1.25, ease="cut"), k(37, -.2, -.05, 3.5, 1.35, .06), k(38, .3, .03, 3.9, 1.25)])
    slicer(s, 38, 40); aurora(s, 38, 40, "wall", 1.); lasers(s, 38, 40, "cross", .8); fly(s, [k(38, -.3, .06, 3.9, 1.2, ease="cut"), k(40, .3, .10, 3.5, 1.15)]); tilts(s, 38, 40, .2)
    # 40: time stops, twice
    bullet(s, 40, 44, yaw=8.0); aurora(s, 40, 44, "ring", .9)
    orbitals(s, 44, 46); fly(s, [k(44, 8.0 + TAU, .1, 3.5), k(45, 15.0, .42, 3.3, roll=.10), k(46, 15.9, .08, 3.5)])
    twister(s, 46, 48, 1.5); aurora(s, 46, 48, "helix", 1.3); fly(s, [k(46, 15.9, .08, 3.5), k(48, 17.4, .02, 3.1, 1.2)]); barrel(s, 46, 48)
    inside(s, 48, [2, 2], "*o")
    # 52: a whole wood under the lights
    forest(s, 52, 54); aurora(s, 52, 54, ("veil", "wall"), 1.); q = Span(s, 52, 54); q.set(YAW=.26 - .06 * q.b, PITCH=.10, DIST=5.2, TY=1.55, ROLL=0)
    stomp(s, 54, 56); aurora(s, 54, 56, "ring", 1.); lasers(s, 54, 56, "fan", .8); fly(s, [k(54, .2, .05, 4.2, 1.2, ease="cut"), k(56, -.5, .02, 3.5, 1.15)])
    # 56: the bell. Every stroke sends out a ring
    q = swing(s, 56, 60); morph(q, "tree", "bell", 1.5); aurora(s, 56, 60, "wall", 1.)
    fly(s, [k(56, .5, .05, 4.5, 1.25, ease="cut"), k(58, -.4, .0, 3.9, 1.28, .06), k(60, .4, .10, 4.2, 1.25)])
    boom(s, 60, 1.4, 2.4, 1.2, seed=2, frm="bell", to="tree"); q = Span(s, 60, 62); aurora(s, 61, 62, "ring", 1.2, 1.)
    fly(s, [k(60, .6, .1, 2.2, ease="cut"), k(60.7, .9, .12, 3.8, ease="out"), k(62, 1.8, .12, 3.6)])
    equal(s, 62, 64); aurora(s, 62, 64, "helix", 1.2, .5, 1.5); fly(s, [k(62, 1.8, .12, 3.6), k(63, 2.6, .30, 3.4, 1.1, .08), k(64, TAU, .02, 3.3, 1.18)])
    # 64: one long note. The lights leave the tree and become the sky; in the silence they find their places
    hits = [66 + v / 16 for v in range(5)] + [66.5 + v / 16 for v in range(10)] + spread([67.25, 67.5, 67.75, 68.0, 68.25], N)
    trace = [2.0 + v / 6 for v in range(5)] + [3.4 + v / 6 for v in range(10)] + [1.] * N
    q = constellation(s, 64, s.b1, s.bank, words_of("sleighbells").keywords, 64, 66, hits, trace, 69)
    aurora(s, 64.5, 69, "veil", .30, 2., .1, lift=.35); q = Span(s, 69, s.b1); aurora(s, 69, s.b1, "veil", 1.0 + .5 * np.exp(-q.b / 1.5) + .6 * (q.b >= 12) * np.exp(-np.maximum(q.b - 12, 0) / 1.5), .12, 0., lift=.35)
    fly(s, [k(64, .0, .02, 3.3, 1.18), k(65, .10, -.12, 4.2, 2.1), k(66, .06, -.02, 3.6, 1.62), k(67.1, -.10, .02, 3.45, 1.34), k(68.4, .10, .0, 3.4, 1.10), k(69, .02, .02, 3.3, 1.12)])
    fly(s, [k(69, .0, .02, 3.35, 1.30, ease="cut"), k(69.8, .05, .03, 4.05, 1.52, 0., "out"), k(71.2, -.12, .02, 3.95, 1.50), k(72.5, .10, .02, 3.90, 1.50), k(s.b1, .0, .02, 3.86, 1.50)])
    s.ring(69, .7, 3.0, .14); s.ripple(69, .4); s.ring(72, .5, 3.0, .12); s.ripple(72, .3)


def guvlangsyne(s):
    """The tree is a diva, half the crowd is press, the backing dancers only just know the steps,
    and at 51 there is a wardrobe malfunction."""
    s.mode = "rave"
    # 38.75: dark. Somebody has been spotted.
    q = base(s, 38.75, 41, 0); q.vel(SPIN=0)
    q.set(TREEL=.035, AMB=.03, LBR=.07, LG=.03, RIM=.10, STARF=.0, STARL=.30, RIG=0, REFL=.2, GLIT=0)
    wake = clip((q.beat - 156.0) / .5)
    gx = np.where(q.beat < 158, -.9, np.where(q.beat < 160, .9, 0.)); gx = np.where(q.beat < 156.8, 0., gx)
    visage(s, 38.85, 41, skin=.25, look=(gx[s.frame(38.85) - q.i0:], np.where(q.beat < 160, 0., -.05)[s.frame(38.85) - q.i0:]), lid=(1 - ease(wake))[s.frame(38.85) - q.i0:], lips=[(38.75, None), (39.5, "flat"), (40.25, "oh")])
    paparazzi(s, 38.75, 41, [39.25, 39.75, 40.25, 40.75], 26)
    fly(s, [k(38.75, -.35, -.04, 3.4, 1.25), k(40.2, .25, .00, 2.7, 1.30), k(41, .10, .02, 1.75, 1.36, .05)])
    # 41: fine. If it is pictures you want
    vogue(s, 41, 43); lasers(s, 41, 43, "fan", 1.1); visage(s, 41, 43, lid=.36, lips=[(41, "smirk"), (42, "grin")], wide=.8); paparazzi(s, 41, 43, [41.25, 41.75, 42.25, 42.75], 18)
    fly(s, thrown(41, -.3, 1.6, 3.5, turn=.3) + [k(43, .35, .04, 3.1, 1.2)])
    dance(s, 43, 45); band(s, 43, 45, enter=1.5, led=None); q = Span(s, 43, 45); visage(s, 43, 45, lips="sing", wide=clip(q.lead * 1.3)); lasers(s, 43, 45, "cross"); paparazzi(s, 43, 45, [43.25, 44.25, 44.75], 14)
    fly(s, [k(43, -.18, .10, 4.6, 1.25), k(45, .18, .05, 4.3, 1.22)])
    twerk(s, 45, 46); visage(s, 45, 46, look=(.8, .1), lips="tongue", wide=.9, lid=.2); lasers(s, 45, 46, "star"); paparazzi(s, 45, 46, [45.25, 45.75], 18)
    fly(s, [k(45, .5, -.22, 2.5, .95, .10), k(46, -.1, -.20, 2.2, 1.0, -.08)])
    # 46: five stabs, five photographs. The fourth is the one where the eyes were shut
    hits = at(46, 0, 4, 8, 10, 12) + [46.85]
    q = base(s, 46, 46.85); q.vel(SPIN=0); q.set(STRETCH=0, BREATH=0); fly(s, [k(46, 0.), k(46.85, 0.)])
    for j, (cam, face) in enumerate((
            (dict(YAW=.35, DIST=2.55, TY=1.30, ROLL=-.20, PITCH=.05), dict(look=(0., .1), cross=.75, lips="tongue")),
            (dict(YAW=-.2, DIST=3.5, TY=1.15, ROLL=PI - .12, PITCH=.05), dict(look=(0., 0.), lips="grin")),
            (dict(YAW=.05, DIST=4.1, TY=1.12, ROLL=.06, PITCH=.06), dict(look=(.0, .0), lips="grin", lid=.3)),
            (dict(YAW=-.3, DIST=2.3, TY=1.30, ROLL=.14, PITCH=.0), dict(look=(0., 0.), lid=.97, lips="wobble")),
            (dict(YAW=.0, DIST=1.55, TY=1.42, ROLL=-.10, PITCH=-.05, FOV=1.05), dict(look=(.1, .3), pupil=.30, lips="oh")))):
        z = Span(s, hits[j], hits[j + 1]); z.set(**cam); visage(s, hits[j], hits[j + 1], **face)
        if j == 2:
            band(s, hits[j], hits[j + 1], led=None)
    z = Span(s, 46, 46.85); z.mul(DIST=1 - .05 * clip(z.b % 1)); z.add(BREATH=.10 * z.S)
    paparazzi(s, 46, 46.85, [46, 46.5], 30)
    gallery(s, [(46, 320, 560, -.20, .50), (46.25, 765, 590, .17, .50, .10), (46.5, 300, 1165, .13, .50), (46.625, 780, 1190, -.15, .50, .10), (46.75, 540, 880, .05, .56)], 47)
    # 47: the tree goes off. Only the eyes are left hanging there, until the shades come down on the beat
    q = base(s, 46.85, 47); q.set(IMP=1., IMPSW=5., TREEL=1.3, SCALE=.8, LIFT=.24, FLI=0, REFL=0, SNOW=0, RIG=0); fly(s, [k(46.85, .0, .0, 3.0, 1.30), k(47, .0, .0, 2.6, 1.30)])
    visage(s, 46.85, 47, look=(0., .5), lips="flat", still=True, turn=0., pupil=.25)
    punch(s, 47, 49); boom(s, 47, 3.4, 1.6, 1.7); lasers(s, 48, 49, "star", 1.2)
    fly(s, thrown(47, -.3, 1.2, 3.3, p1=.02, turn=.3, length=1.) + [k(49, .2, .05, 3.7, 1.2)])
    q = Span(s, 47, 49); look = np.where(q.beat < 189, 0., np.where(q.beat < 190, -1., np.where(q.beat < 190.7, 1., 0.)))
    visage(s, 47, 49, look=(look, np.where(q.beat < 190.7, 0., -1.) * (q.beat < 192)), pupil=.30, led=[(47, "off"), (48, "flash"), (48.06, "eyes"), (48.5, "happy")], drop=np.where(q.beat < 190.2, 9., 1.9 * (1 - clip((q.beat - 190.2) / 1.8))), lips=[(47, "oh"), (47.7, "flat"), (48, "smirk"), (48.5, "grin")], turn=.18 * look, still=True)
    s.ring(48, .8, 2.4, .10)
    paparazzi(s, 47, 49, [48, 48.25, 48.75], 14)
    # 49: the routine
    stomp(s, 49, 51); band(s, 49, 51, enter=1.); visage(s, 49, 51, led="eq", lips="grin"); lasers(s, 49, 51, "cross"); paparazzi(s, 49, 51, [49.25, 50.25, 50.75], 12)
    fly(s, [k(49, .22, .06, 4.6, 1.25), k(50, -.2, .10, 4.4, 1.2), k(50.8, .0, .04, 4.3, 1.15), k(51, .0, .04, 3.35, 1.18, ease="in")])
    # 51: every needle falls at once
    shed(s, 51, 53, floor=1500., tall=120.); undress(s, 51, 53)
    q = Span(s, 51, 53); t = q.b; dart = np.where((t > 1.6) & (t < 6.8), np.sign(np.sin(t * PI)), 0.)
    visage(s, 51, 53, look=(dart, np.where((t > .9) & (t < 1.6), 1., -.05)), led=[(51, "eyes"), (51.3, "wide"), (52.6, "squint")], lips=[(51, "flat"), (51.3, "oh"), (52, "wobble")], red=(t > 1.2) * 1., still=True, turn=0., lipsize=1.35)
    paparazzi(s, 51, 53, [51.5, 51.75, 52.25, 52.75], 55, far=1.3)
    gallery(s, [(51.75, 235, 470, -.16, .40), (52.25, 845, 520, .14, .40)], 53)
    # 53: the diva is not amused
    gulp(s, 53, 55); barrel(s, 53, 55); q = Span(s, 53, 55); q.top(HEAT=.34 + .30 * q.K); visage(s, 53, 55, led="angry", lips="wobble"); lasers(s, 53, 55, "tunnel"); paparazzi(s, 53, 55, [], 5)
    # 55: every kick a step nearer
    twerk(s, 55, 57); band(s, 55, 57, led="happy", enter=1.); visage(s, 55, 57, led=[(55, "happy"), (56, "star")], lips="tongue"); lasers(s, 55, 57, "fan"); paparazzi(s, 55, 57, [55.25, 55.75, 56.25, 56.75], 16)
    fly(s, [k(55, -.22, .04, 4.7, 1.2), k(56, .18, -.02, 4.3, 1.15), k(57, .0, -.06, 3.9, 1.2)])
    twister(s, 57, 59, 2.); vertigo(s, 57, 59); visage(s, 57, 59, led="swirl", lips="wobble"); q = Span(s, 57, 59); q.vel(SPIN=.2 + 1.6 * q.u ** 2); lasers(s, 57, 59, "tunnel"); paparazzi(s, 57, 59, [], 10 )
    implode(s, 59.0, 60, 1.5, yaw=(.0, 1.2), dist=(3.3, 2.5), deepest=0); visage(s, 59.0, 60, led=[(59, "swirl"), (59.62, "winking")], lips=[(59, "oh"), (59.62, "smirk")], still=True, turn=0., look=(0., 0.))
    # 60: the whole forest got shades
    punch(s, 60, 62); boom(s, 60, 3, 3, 1.7, seed=2); lasers(s, 60, 62, "star"); visage(s, 60, 62, led=[(60, "wide"), (61, "heart")], lips="grin", still=True); paparazzi(s, 60, 62, [60.75, 61.25, 61.75], 12)
    fly(s, thrown(60, .4, 1.2, 4.1, turn=-.5) + [k(62, -.4, .10, 3.6)])
    forest(s, 62, 64); q = Span(s, 62, 64); q.set(YAW=.26 - .06 * q.b, PITCH=.17, DIST=5.0, TY=1.25, ROLL=0, CROWD=1); grove(s, 62, 64); lasers(s, 62, 64, "star"); paparazzi(s, 62, 64, [62.25, 63.25, 63.75], 16)
    # 64: a new face on every beat, right up the lens
    punch(s, 64, 66); visage(s, 64, 66, led=[(64 + j / 4, f) for j, f in enumerate(("heart", "dead", "star", "winking", "tree", "wide", "flake", "swirl"))], lips=[(64, "grin"), (64.75, "smirk"), (65, "tongue"), (65.75, "wobble")], look=(0., 0.), turn=0.)
    fly(s, [k(64, .20, -.03, 1.9, 1.30, .08), k(65, -.20, .04, 1.65, 1.32, -.08), k(66, .1, .0, 2.0, 1.30, .05)]); paparazzi(s, 64, 66, [64.25, 65.25, 65.75], 10); swish(s, [65])
    accordion(s, 66, 67.4); band(s, 66, 67.4, led="heart", enter=1.); visage(s, 66, 67.4, led="eq", lips="grin"); lasers(s, 66, 67.4, "cross"); paparazzi(s, 66, 67.4, [66.25, 66.75, 67.25], 14)
    fly(s, [k(66, -.2, .08, 4.7, 1.2), k(67.4, .15, .05, 4.3, 1.2)])
    implode(s, 67.4, 68, .8, yaw=(.15, .8), dist=(3.8, 2.6), deepest=0); visage(s, 67.4, 68, led="winking", lips="smirk", still=True, look=(0., 0.), turn=0.)
    # 68: the greeting drops in, letter by letter; the name lands on the drums
    b = 68 * 4
    hits = [b + j / 4 for j in range(5)] + [b + 2 + j / 4 for j in range(10)] 
    first, then = [b + 8 + v for v in (0, 1, 2, 2.5, 3, 3.5)], [b + 12 + v for v in (0, 1, 3)]
    hits += spread(first, len(WORDS_[0])) + spread(then, len(WORDS_[1])) if len(WORDS_) == 2 else spread(first + then, N)
    headline(s, 68, s.b1, hits, party=72)
    paparazzi(s, 68, 77, [68, 68.5, 69.25, 70, 70.25, 70.75, 71, 71.25, 71.75, 73, 73.25, 73.75, 74.25, 74.75, 75.25, 75.75, 76, 76.5, 77], 22)
    fly(s, [k(68, -.10, .02, 2.75, 1.78, -.05), k(68.5, .06, .02, 2.75, 1.78, .02), k(69.1, .14, .02, 3.18, 1.52, .04), k(70, -.14, .0, 3.22, 1.10, -.04), k(71, .10, .0, 3.24, .98, .03), k(71.9, -.02, .02, 3.28, .96, .0),
            k(72.6, .0, .03, 3.80, 1.38, 0., "out"), k(74, .15, .05, 3.72, 1.38, .03), k(75, -.15, .02, 3.72, 1.38, -.03), k(76, .0, .03, 3.76, 1.38), k(s.b1, .0, .03, 3.76, 1.38)], drift=.5)
    for j, b in enumerate(at(76, 0, 2, 8, 10)):                               # four hits: a step closer, a tilt
        z = Span(s, b, 77); z.mul(DIST=.965); z.set(ROLL=(.06, -.05, .04, 0.)[j])
    # 77: say cheese
    portrait(s, 77, [(46.625, 165, 330, -.22, .44), (46.25, 935, 300, .20, .44), (51.75, 930, 1560, -.13, .46), (46.5, 150, 1590, .16, .44)])
