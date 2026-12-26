"""Glamour: the tree as the star of a 1950s show. The face, the admirers, the children, Father Christmas, and a name in lights."""
import math
from functools import lru_cache

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

from . import FONTS, gags as G
from .comedy import MIDDLE, dancer, land, script, steps, wander
from .ctl import IDX
from .gags import _grid
from .score import PI, TAU, Span, _r, base, clip, ease, ease_in, ease_out, hold, lerp, spring

CHERRY, ROUGE, WINE = (1.55, .05, .12), (1.65, .62, .72), (.30, .0, .03)
CREAM, CHROME = (1.35, 1.22, .92), (1.0, 1.08, 1.2)


# ---------------------------------------------------------------- small pictures

class Card:
    """A small picture made of flat shapes. Coordinates run from -1 to 1, right and down; colours may be brighter than white."""

    def __init__(self, w, h):
        self.w, self.h = w, h
        self.t = np.zeros((h, w, 4), np.float32)

    def stencil(self, draw, k=4):
        im = Image.new("L", (self.w * k, self.h * k))
        draw(ImageDraw.Draw(im), lambda p: [((x + 1) * .5 * self.w * k, (y + 1) * .5 * self.h * k) for x, y in p], k)
        return np.asarray(im.resize((self.w, self.h), Image.BOX)) > 110

    def fill(self, m, col, inside=None):
        if inside is not None:
            m = m & inside
        self.t[m, :3], self.t[m, 3] = col, 1
        return m

    def poly(self, p, col, inside=None):
        return self.fill(self.stencil(lambda d, f, k: d.polygon(f(p), fill=255)), col, inside)

    def line(self, p, width, col, inside=None):
        return self.fill(self.stencil(lambda d, f, k: d.line(f(p), fill=255, width=max(1, int(width * .5 * self.h * k)), joint="curve")), col, inside)

    def disc(self, x, y, r, col, inside=None):
        a = self.h / self.w
        return self.poly([(x + r * a * math.cos(v), y + r * math.sin(v)) for v in np.linspace(0, TAU, 24, endpoint=False)], col, inside)


def _soft(p, n=3):
    """Round off the corners of a closed line. A point given three times stays sharp."""
    p = np.asarray(p, float)
    for _ in range(n):
        q = np.roll(p, -1, 0)
        p = np.stack([.75 * p + .25 * q, .25 * p + .75 * q], 1).reshape(-1, 2)
    return p


LENS = [(.10, -.20), (.24, -.46), (.52, -.62), (.99, -.98), (.99, -.98), (.99, -.98), (.89, -.30), (.82, .20), (.64, .74), (.36, .80), (.15, .40)]


@lru_cache(512)
def cateye(glare=0, gems=0, col=(1.45, .06, .16)):
    """Cat-eye sunglasses with rhinestones on the wings. glare: a reflection crossing the glass, 0..24; gems: which stones catch the light."""
    c = Card(126, 50)
    glass = np.zeros((50, 126), bool)
    c.line([(-.16, -.26), (0, -.40), (.16, -.26)], .20, col)
    for sd in (-1, 1):
        p = _soft(LENS) * (sd, 1)
        c.poly(p, col)
        mid = np.array([.50 * sd, .10])
        q = (_soft(LENS) * (sd, 1) - mid) * (.76, .66) + mid + (-.015 * sd, .06)
        m = c.stencil(lambda d, f, k: d.polygon(f(q), fill=255))
        x, y = _grid(50, 126)
        v = np.clip((y + .5) / 1.3, 0, 1)[..., None]
        c.t[m, :3] = (np.array([.030, .015, .060]) * (1 - v) + np.array([.42, .03, .20]) * v)[m]
        glass |= m
        u = (x * sd - .50) + .22 * y - (glare / 24 * 1.7 - .85)
        c.t[m & (np.abs(u) < .055)] = (1.15, 1.35, 1.6, 1)
        c.t[m & (np.abs(u + .13) < .022)] = (.8, 1.0, 1.25, 1)
        for j, (a, b) in enumerate(((.93, -.86), (.80, -.70), (.67, -.60))):
            c.disc(a * sd, b, .085, (1.7, 1.7, 1.9) if (gems + j) % 3 == 0 else (.75, .85, 1.05))
    return c.t


@lru_cache(4096)
def _lash(gx, gy, lid, out):
    c = Card(76, 64)
    x, y = _grid(64, 76)
    x = x * out
    n = (np.sin(x * 91 + y * 57) * np.sin(x * 43 - y * 87))[..., None]
    shade = np.array([.06, .72, .80]) * (1 + .55 * (n > .45)) * (1.15 - .35 * (y[..., None] + 1) * .5)
    wing = ((x + .04) / .80) ** 2 + ((y + .06) / .84) ** 2 < 1
    wing &= y < .30
    wing |= c.stencil(lambda d, f, k: d.polygon(f([(.30 * out, -.62), (.99 * out, -.86), (.70 * out, .12)]), fill=255))
    c.t[wing, :3], c.t[wing, 3] = shade[wing], 1
    ball = (x / .70) ** 2 + ((y - .16) / .60) ** 2
    c.t[ball < 1.18] = (.012, .012, .02, 1)
    white = ball < .92
    cy = .16
    if lid < .93:
        c.t[white] = (1.32, 1.32, 1.36, 1)
        px, py = gx * .27 * out, cy + gy * .20
        a = 76 / 64
        r = np.hypot((x - px) * a, y - py)
        c.t[white & (r < .40)] = (.06, .85, .42, 1)
        c.t[white & (r < .40) & (r > .33)] = (.01, .25, .14, 1)
        c.t[white & (r < .22)] = (.008, .008, .012, 1)
        c.t[white & (np.hypot((x - px + .13 * out) * a, y - py + .15) < .11)] = (1.5, 1.5, 1.55, 1)
        edge = cy - .60 + 1.20 * lid - .10 * (1 - (x / .70) ** 2) * (1 - 2 * lid)
        c.t[white & (y < edge)] = (.05, .60, .72, 1)
        c.t[(ball < 1.05) & (np.abs(y - edge) < .075)] = (.010, .010, .016, 1)
    else:
        c.t[white, :3] = shade[white] * .85
        c.t[(ball < 1.05) & (np.abs(y - (cy + .36 * (1 - (x / .70) ** 2) - .06)) < .085)] = (.010, .010, .016, 1)
    ink = (.012, .012, .02)
    for j in range(5):                                       # lashes, longer towards the outside
        u = -.10 + .19 * j
        L = .30 + .075 * j
        if lid < .93:
            y0 = cy - .60 * math.sqrt(max(0., 1 - (u / .70) ** 2)) + 1.20 * lid * .9
            x1, y1 = u + .16 + .10 * j, y0 - L * (1 - 1.1 * lid)
        else:
            y0 = cy + .36 * (1 - (u / .70) ** 2)
            x1, y1 = u + .08 + .06 * j, y0 + L * .85
        c.line([(u * out, y0), ((u + x1) * .5 * out + .02 * out, (y0 + y1) * .5 - .02), (x1 * out, y1)], .095, ink)
    return c.t


def lash(gx, gy, lid, out):
    """A made-up eye: turquoise glitter, lashes. out: +1 if its outer corner is on the right."""
    return _lash(round(float(np.clip(gx, -1, 1)) * 12) / 12, round(float(np.clip(gy, -1, 1)) * 12) / 12, round(float(np.clip(lid, 0, 1)) * 16) / 16, out)


@lru_cache(512)
def _lips(kind, a):
    x, y = _grid(50, 78)
    out = np.zeros((50, 78, 4), np.float32)
    w = dict(pout=.82, smile=.97, sing=.70, kiss=.46, side=.84, print=.86, stamp=.98)[kind]
    u = x / w
    v = np.clip(np.abs(u), 0, 1)
    s = np.sqrt(1 - v ** 2.0)                                # how full, from corner to corner
    lift = dict(pout=-.10, smile=-.46, sing=-.06, kiss=0., side=-.10, print=-.12, stamp=-.30)[kind] * u * u + (-.24 * u if kind == "side" else 0.)
    o = dict(pout=0., smile=.16 + .34 * a, sing=.06 + .56 * a, kiss=.07, side=0., print=.05, stamp=.22)[kind]
    m = y - lift + dict(smile=.26, sing=.10 * a).get(kind, .02)
    up, low = (.46, .58) if kind != "kiss" else (.52, .56)
    top = -up * s * (1 - .30 * np.exp(-(u / .19) ** 2)) - .45 * o * s
    foot = low * s ** .8 + o * s
    lips = (m > top) & (m < foot) & (np.abs(u) < 1)
    out[lips] = (*CHERRY, 1)
    if kind == "stamp":                                      # the same mark for small sizes: two clear lips, a few bold creases
        out[lips] = 0
        rim = (m > top) & (m < foot) & (np.abs(u) < 1) & ~((m > -.34 * o - .10 * s) & (m < .72 * o * s + .02))
        rim &= ~((np.abs(np.sin(u * 7.5 + .4)) < .16) & (np.abs(u) < .80))
        out[rim] = (1.55, .03, .16, 1)
        return out
    if kind == "print":
        gap = np.abs(m - .02) < .055 + .02 * np.sin(u * 9)
        out[lips & gap] = 0
        crease = np.sin(u * 27 + 1.3 * np.sin(m * 7)) > .86
        out[lips & crease] = 0
        out[lips & ~crease & ~gap] = (1.30, .0, .10, 1)
        return out
    shade = lips & (m > foot * .72) & (m > 0)
    out[shade] = (1.05, .02, .07, 1)
    si = np.sqrt(np.clip(1 - (v / .88) ** 2.2, 0, 1))
    if kind == "kiss":
        t = np.arctan2(m, u)
        out[lips & (np.sin(t * 11) > .82) & (np.hypot(u, m) > .30)] = (.70, .0, .04, 1)
        out[np.hypot(u / .34, m / .15) < 1] = (*WINE, 1)
    elif o:
        inside = (m > -.45 * o * si) & (m < o * si) & (v < .88)
        out[inside] = (.12, .0, .02, 1)
        teeth = inside & (m < -.45 * o * si + (.62 if kind == "smile" else .34) * o * 1.45 * si)
        out[teeth] = (1.42, 1.40, 1.36, 1)
        if kind == "smile":
            out[teeth & (np.abs((x * 5.2) % 1 - .5) > .455)] = (.75, .72, .72, 1)
        out[inside & ((u / .5) ** 2 + ((m - o) / (.55 * o + .01)) ** 2 < 1)] = (1.25, .28, .42, 1)
    else:
        out[lips & (np.abs(m - .02 - .045 * np.cos(u * PI * 2) * (1 - v)) < .05)] = (*WINE, 1)
    for a0, b0, ra, rb in ((-.30, .60, .20, .075), (.12, .66, .08, .05), (-.36, -.62, .11, .06)):
        yy = b0 * low + o if b0 > 0 else b0 * up - .45 * o
        out[lips & (((u - a0) / ra) ** 2 + ((m - yy * (.9 if kind != "kiss" else .8)) / rb) ** 2 < 1)] = (*ROUGE, 1)
    return out


def lips(kind="pout", a=.5):
    """Red lips. kind: pout, smile, sing, kiss, side, or print for the mark they leave; a: how open."""
    return _lips(kind, round(float(np.clip(a, 0, 1)) * 10) / 10)


@lru_cache(None)
def pearls(n=15):
    c = Card(136, 46)
    for u in np.linspace(-1, 1, n):
        x, y = .93 * math.sin(u * PI / 2 * .92) / math.sin(PI / 2 * .92), -.78 + 1.50 * math.cos(u * PI / 2) ** .85
        c.disc(x, y, .215, (.50, .44, .52))
        c.disc(x - .010, y - .03, .165, (1.18, 1.10, 1.08))
        c.disc(x - .022, y - .09, .07, (1.65, 1.65, 1.70))
    return c.t


@lru_cache(None)
def bow(col=(1.35, .05, .11)):
    """A polka-dot bow."""
    c = Card(104, 54)
    dark = tuple(v * .55 for v in col)
    for sd in (-1, 1):
        c.poly(_soft([(.06 * sd, .10), (.18 * sd, .92), (.18 * sd, .92), (.36 * sd, .70), (.52 * sd, .98), (.52 * sd, .98), (.30 * sd, .06)], 2), dark)
        m = c.poly(_soft([(.04 * sd, -.05), (.42 * sd, -.86), (.88 * sd, -.90), (.99 * sd, -.10), (.88 * sd, .58), (.44 * sd, .52)]), col)
        for j in range(5):
            for i in range(6):
                c.disc((.20 + .165 * i + .08 * (j % 2)) * sd, -.74 + .33 * j, .115, (1.4, 1.36, 1.28), m)
        c.line([(.10 * sd, -.02), (.34 * sd, -.16)], .10, dark)
        c.line([(.10 * sd, .08), (.36 * sd, .20)], .10, dark)
    c.poly(_soft([(-.13, -.34), (.13, -.34), (.15, .34), (-.15, .34)], 2), tuple(v * 1.15 for v in col))
    c.disc(0, -.02, .10, (1.4, 1.36, 1.28))
    return c.t


@lru_cache(None)
def earring():
    c = Card(20, 36)
    c.line([(0, -.98), (0, -.20)], .07, (1.3, .95, .35))
    c.disc(0, .34, .52, (.05, .60, .62)); c.disc(-.06, .28, .40, (.10, .95, .95)); c.disc(-.22, .12, .13, (1.6, 1.7, 1.7))
    c.disc(0, -.22, .14, (1.4, 1.05, .40))
    return c.t


@lru_cache(None)
def microphone():
    """The chrome one, with ribs."""
    c = Card(46, 92)
    x, y = _grid(92, 46)
    shine = .30 + 1.0 * np.exp(-((x + .28) / .20) ** 2) + .45 * np.exp(-((x - .45) / .14) ** 2)
    c.poly([(-.10, .02), (.10, .02), (.10, 1), (-.10, 1)], (1, 1, 1))
    c.poly(_soft([(-.34, .0), (.34, .0), (.26, .20), (-.26, .20)], 1), (1, 1, 1))
    m = c.poly(_soft([(-.80, -.60), (-.62, -.97), (.62, -.97), (.80, -.60), (.78, -.10), (.50, .08), (-.50, .08), (-.78, -.10)], 2), (1, 1, 1))
    on = c.t[..., 3] > .5
    c.t[on, :3] = (shine[..., None] * np.array(CHROME))[on]
    ribs = m & (np.abs(x) > .17) & (np.abs(x) < .70) & (y > -.88) & (y < -.02) & (((y + .88) / .108) % 1 > .52)
    c.t[ribs, :3] = (.03, .03, .05)
    c.t[m & (np.abs(x) < .10) & (y > -.9), :3] *= 1.25
    c.t[m & (np.abs(y + .44) < .025), :3] = (1.4, 1.45, 1.55)
    return c.t


@lru_cache(None)
def heart(col=(1.65, .10, .34)):
    x, y = _grid(34, 38)
    X, Y = x * 1.22, -y * 1.22 + .10
    t = np.zeros((34, 38, 4), np.float32)
    f = (X * X + Y * Y - 1) ** 3 - X * X * Y ** 3
    t[f < 0] = (*col, 1)
    t[(f < 0) & (np.hypot((X + .52) / .22, (Y - .48) / .16) < 1)] = (1.7, 1.1, 1.25, 1)
    return t


def face(who=0, z=1., y=1.45, zz=.60, ox=0., oz=0., look=(0., 0.), lids=(.3, .3), mouth="pout", wide=.5, specs=0., pearl=0., ribbon=0., ears=0., swing=0., turn=0., dx=0., dy=0.,
         glare=0, gems=0, mike=None, pop=1.):
    """Everything the tree wears, as pictures hung in front of body number `who`. specs, pearl, ribbon, ears: how high above its place each
    thing still is, or None if it is not on. Shades slide down the nose for values below 0."""
    out = []
    add = lambda tex, x, h, d, roll, w, t, curve=.2, bias=.14: out.append((tex, x * z + dx, h + dy, d, turn, roll, w * z, t * z, curve, bias, who, ox, oz))
    if ribbon is not None and ribbon < 2.5:
        add(bow(), 0., y + (.60 + ribbon) * z, zz - .30, .10 * swing, .92 * pop, .48 * pop, .1, .22)
    if pearl is not None and pearl < 2.5:
        add(pearls(), 0., y + (-.86 + pearl) * z, zz + .30, .04 * swing, 1.46, .49, .42, .24)
    if ears is not None and ears < 2.5:
        for sd in (-1, 1):
            add(earring(), sd * .72, y + (-.38 + ears) * z, zz - .10, .55 * swing, .17, .306, .0, .22)
    if specs is None or abs(specs) > .06:
        for sd in (-1, 1):
            add(lash(look[0], look[1], lids[(sd + 1) // 2], sd), sd * .27, y + .02 * z, zz, 0., .54, .455, .12, .13)
    if mouth:
        big = dict(kiss=(.44, .36), smile=(.62, .40), sing=(.52, .40)).get(mouth, (.56, .36))
        add(lips(mouth, wide), 0., y - .60 * z, zz + .22, 0., big[0], big[1], .2, .20)
    if specs is not None and specs < 2.5:
        add(cateye(glare % 25, gems), 0., y + (.03 + specs) * z, zz + (.08 if specs > -.05 else .16), .06 * swing, 1.46, .579, .20, .15)
    if mike is not None:
        add(microphone(), mike[0], y + (-1.16 + mike[1]) * z, zz + .55, mike[2], .42, .84, .0, .30)
    return out


# ---------------------------------------------------------------- on stage

def drops_in(q, at, high=2.4, fall=.7):
    """How high above its place a thing still is that lands exactly on bar `at`, and bounces."""
    x = q.beat - at * 4
    return np.where(x < -fall, 9., high * clip(-x / fall) ** 1.3 + .16 * np.abs(np.sin(PI * np.maximum(x, 0) / .42)) * np.exp(-np.maximum(x, 0) / .30))


def glam(s, b0, b1, look=None, lid=.30, mouth="pout", wide=.5, specs=0., pearl=0., ribbon=0., ears=0., wink=(), ting=(), mike=None, still=False, turn=None, size=1., y=1.45):
    """The face for a while. look, lid, wide, specs, pearl, ribbon, ears: one value or one per frame. mouth: a kind of lips, or [(bar, kind), ...].
    wink: bars on which one eye closes; ting: bars on which something sparkles at it."""
    q = Span(s, b0, b1)
    n = len(q.b)
    f = lambda v: None if v is None else np.broadcast_to(np.asarray(v, float), n)
    gx, gy = (f(v) for v in (look if look is not None else wander(q, int(b0), 1., .7)))
    lid, wide, specs, pearl, ribbon, ears, size = (f(v) for v in (lid, wide, specs, pearl, ribbon, ears, size))
    turn = f(.16 * gx if turn is None else turn)
    kinds, _ = script(q, mouth)
    shut = np.zeros(n)
    for w in wink:
        x = q.beat - w * 4
        shut = np.maximum(shut, clip((x + .18) / .16) * (1 - ease((x - .55) / .30)))
    swing = .55 * np.sin(q.beat * PI) + .45 * np.sin(q.beat * PI / 2)
    at = lambda v, j: None if v is None else float(v[j])

    def fn(i, C):
        j = i - q.i0
        dx = dy = 0.
        up = 1.
        if not still:
            dx, dy = (float(np.interp(y, MIDDLE, s.T[k][i])) for k in ("DX", "DY"))
            up = 1 + float(C[IDX["STRETCH"]])
        fat = 1 + max(0., float(C[IDX["BREATH"]]))
        b = float(q.beat[j])
        out = dict(decals=face(0, float(size[j]), (y + dy) * up, .55 * fat + .05, 0., 0., (float(gx[j]), float(gy[j])), (float(lid[j]), max(float(lid[j]), float(shut[j]))), kinds[j], float(wide[j]),
                               at(specs, j), at(pearl, j), at(ribbon, j), at(ears, j), float(swing[j]), float(turn[j]), dx, 0., int((b % 2) * 25), int(b * 4),
                               None if mike is None else (*mike, .05 * math.sin(b * PI / 2))))
        st = []
        for w in ting:
            x = b - w * 4
            if 0 <= x < 1.3:
                a = float(C[IDX["YAW"]])
                px, py, pz = .50 * size[j], (y + .26) * up, .95
                e = math.sin(PI * min(1., x / 1.3) ** .5) ** 1.2
                st.append((math.cos(a) * px - math.sin(a) * pz, py, math.sin(a) * px + math.cos(a) * pz, 58 * e, 1.8 * e, 1., 1., 1.1))
        if st:
            out["stars"] = np.array(st, float)
        return out
    q.extra(fn)
    return q


def spot(s, b0, b1, x=0., power=1., wide=.80, fade=.0):
    """One follow spot from high up."""
    q = Span(s, b0, b1)
    p = power * (clip(q.b / fade) if fade else np.ones(len(q.b)))
    x = np.broadcast_to(np.asarray(x, float), len(q.b))

    def fn(i, C):
        j = i - q.i0
        a = float(C[IDX["YAW"]])
        c, w = math.cos(a), math.sin(a)
        X = float(x[j])
        P = [(X * .4 - .5, 5.2, -.9), (X, .0, .1)]
        seg = [(c * P[0][0] - w * P[0][2], P[0][1], w * P[0][0] + c * P[0][2], c * P[1][0] - w * P[1][2], P[1][1], w * P[1][0] + c * P[1][2])]
        return dict(light=(np.array(seg), np.array([(1.15, 1.0, .74, .62 * float(p[j]))]), np.array([(.05, wide)])))
    q.extra(fn)
    return q


def cast(s, b0, b1, members):
    """More people on stage. members: functions (j, i, C, number) -> (controls and tiers, row, decals) or None. Numbers start at 1."""
    q = Span(s, b0, b1)

    def fn(i, C):
        j = i - q.i0
        alts, rows, dec = [], [(0., 0., 1, 1., 0)], []
        for m in made:
            got = m(j, i, C, len(alts) + 1)
            if got is None:
                continue
            a, r, d = got
            alts.append(a); rows.append(r); dec += d
        return dict(alt=alts, copies=rows, decals=dec) if alts else None
    made = members(q)
    q.extra(fn)
    return q


def body(s, C, name, size, x, z, sid, turn=0., step=None, **k):
    """One extra body. Returns its controls, its place in the list of copies and its offset, ready for decals."""
    a, r, _ = dancer(s, C, float(C[IDX["YAW"]]), {}, 0, size, x, z, sid, None, 0., None, name=name, turn=turn)
    d = a[0]
    lift = k.pop("LIFT", 0.)
    if name != "tree":                                       # lights and baubles belong to the tree alone
        k = {**dict(LBR=0., OSC=0., LG=0., STARF=0., OGLOW=0.), **k}
    for n_, v in k.items():
        d[IDX[n_]] = v
    d[IDX["LIFT"]] = lift
    for n_ in ("GLEAM", "HOP"):
        d[IDX[n_]] = 0
    return a, (r[0], r[1], step or r[2], 1., sid), (r[0], r[1])


def snowmen(q, melt=None, x=1.12, size=.55, z=.30, enter=0., late=(0., .25)):
    """Two admirers with hearts for eyes. On bar `melt` there is nothing left of them but their hats."""
    s = q.s

    def one(sd, late_):
        def m(j, i, C, sid):
            b = float(q.beat[j])
            x0 = x + 2. * (1 - float(ease_out((q.b[j] - late_ * 4) / max(enter, 1e-3), 3))) if enter else x
            if x0 > x + 1.9:
                return None
            f = b % 1
            t = -1. if melt is None else b - melt * 4 - .12 * (sd > 0)
            v = float(clip(t / .9)) if t > 0 else 0.
            hop = abs(math.sin(PI * b)) * (1 - v)
            wob = .22 * math.exp(-max(t - .9, 0) / .5) * math.sin((t - .9) * 14) if t > .9 else 0.
            a, r, o = body(s, C, "snowman", size, sd * x0, z, sid, turn=-sd * .55, SHB=s.ids["puddle"], MIX=v, MSTAG=.5, MSWIRL=1.2, MBULGE=.10, LIFT=.10 * hop, ROCK=.10 * math.sin(b * PI + sd) * (1 - v),
                           PUMP=.5 * hop, STRETCH=(.05 * hop - .10 * math.exp(-f * 8)) * (1 - v) + wob * .8, BREATH=.12 * v * math.exp(-max(t - .9, 0) / .4), TREEL=1.05)
            dec = []
            if v < .22:
                p = .30 * (1 + .30 * math.exp(-f * 5))
                for e in (-1, 1):
                    dec.append((heart(), e * .165, 1.93, .40, -sd * .55, .12 * e, p, p * .9, .1, .16, sid, *o))
                dec.append((G.mouth("oh"), 0., 1.66, .40, -sd * .55, 0., .30, .20, .1, .16, sid, *o))
            return a, r, dec
        return m
    return [one(-1, late[0]), one(1, late[1])]


def kids(q, size=.40, x=.98, z=.55, late=.5, enter=0., leave=0., come=(0., 0.), eyes="specs", up=0.):
    """Two gingerbread children who copy everything the tree does. One of them is half a beat late."""
    s = q.s
    A, B = steps(q.b), steps(q.b - late, -1.)

    def one(sd, mv, at):
        def m(j, i, C, sid):
            t = float(q.b[j]) - at * 4
            away = 0.
            if enter:
                away = 1 - float(ease_out(t / enter, 3))
            if leave:
                away = max(away, float(ease_in((q.b[j] - q.n + leave) / leave, 2.)))
            if t < 0 or away > .98:
                return None
            a, r, o = body(s, C, "ginger", size, sd * (x + 1.8 * away), z, sid, PUMP=float(mv["PUMP"][j]), LIFT=float(mv["LIFT"][j]) * size / .55 + up, ROCK=float(mv["ROCK"][j]), STRETCH=float(mv["STRETCH"][j]), BREATH=0., TREEL=1.)
            h = 1.90 * (1 + float(mv["STRETCH"][j]))
            dec = [(cateye(int((q.beat[j] % 2) * 25) % 25, int(q.beat[j] * 4), (.05, .85, .90) if sd > 0 else (1.45, .06, .16)), 0., h, .20, 0., 0., .96, .38, .25, .12, sid, *o)] if eyes == "specs" else [
                (G.eye(eyes[0], eyes[1], .40), e * .16, h + .02, .20, 0., 0., .30, .30, 0., .12, sid, *o) for e in (-1, 1)]
            return a, r, dec
        return m
    return [one(-1, A, come[0]), one(1, B, come[1])]


# ---------------------------------------------------------------- Father Christmas

MARKS = [(-.26, 1.00, -.30, .35), (.29, 1.03, .30, .34), (.03, 1.47, .12, .36), (.01, 1.13, -.14, .30)]


def nick(sid=0, look=(0., 0.), marks=99, eyes="eye", b=0., o=(0., 0.), hot=0., spin=0., pupil=.40, fresh=None):
    """The face of Father Christmas: big eyes and as many kisses as he has had. spin: how far he has turned over."""
    out = []
    for e in (-1, 1):
        if eyes == "heart":
            p = .36 * (1 + .25 * math.exp(-(b % 1) * 5))
            out.append((heart(), e * .20, 1.29, .60, 0., .10 * e, p, p * .9, 0., .16, sid, *o))
        else:
            out.append((G.eye(look[0], look[1], pupil), e * .20, 1.29, .52, 0., 0., .35, .35, 0., .16, sid, *o))
    for j, (x, y, a, w) in enumerate(MARKS[:marks]):
        g = 1. + (.9 * math.exp(-fresh / .10) if fresh is not None and j == marks - 1 else 0.)
        out.append((lips("print"), x, y, .74, 0., a, w * g, w * .64 * g, .1, .30, sid, *o))
    if spin:
        c, w = math.cos(spin), math.sin(spin)
        out = [(t, c * x - w * (y - 1.10), w * x + c * (y - 1.10) + 1.10, z, u, r + spin, *rest) for t, x, y, z, u, r, *rest in out]
    return out


def kisses(s, b0, hits, b1):
    """Close on his face: a kiss on every stab, and then he has to cope with it."""
    q = base(s, b0, b1)
    hold(q, "nick")
    q.front()
    h = np.array(hits) * 4
    k = np.searchsorted(h, q.beat + 1e-6, side="right")
    x = q.beat - h[np.maximum(k - 1, 0)]
    e = np.exp(-np.maximum(x, 0) / .22) * (k > 0)
    sg = np.where(k % 2 == 0, 1., -1.)
    q.vel(SPIN=0)
    q.set(CROWD=0, RIG=0, TREEL=.74, PUMP=.12 * e, ROCK=.20 * sg * e * np.cos(x * 9), STRETCH=-.12 * e, BREATH=.06 * e, SNOW=.1, REFL=.2, STARF=0, CHROMA=3 * e)
    i0 = q.i0

    def fn(i, C):
        j = i - i0
        n = int(k[j])
        look = (-.9, -.1) if n == 0 else ((.75, .5), (-.75, .5), (.2, -.9), (0., .9))[min(n, 4) - 1]
        return dict(decals=nick(0, look, n, "eye", float(q.beat[j]), pupil=.40 - .16 * float(e[j]), fresh=float(x[j])))
    q.extra(fn)
    return q


def smitten(s, b0, b1, hits, off):
    """He takes it badly: hearts for eyes, redder on every stab; from `off` he shakes, and then he goes up like a rocket."""
    q = base(s, b0, b1)
    hold(q, "nick")
    q.vel(SPIN=0)
    n = sum((q.beat >= h * 4 - 1e-6).astype(int) for h in hits)
    e = np.max([np.where(q.beat >= h * 4, np.exp(-np.maximum(q.beat - h * 4, 0) / .25), 0) for h in hits], 0)
    v = clip((q.beat - off * 4) / max(b1 * 4 - off * 4, 1e-3))
    held = q.beat >= off * 4
    q.set(CROWD=0, RIG=0, TREEL=.95, HEAT=np.minimum(.95, .16 * n + .25 * e + .55 * v), SCALE=1 + .06 * n + .12 * e - .22 * ease(v), PUMP=.5 * n * .33 + .9 * e, JIT=.02 * held + .05 * v, SPARK=held * .5, SPARKT=v * .25,
          REFL=.2 * (1 - v), SNOW=0, STARF=0, LIFT=.10 * e + .16 * v)
    i0 = q.i0

    def fn(i, C):
        j = i - i0
        b = float(q.beat[j])
        d = nick(0, (0., 0.), 4, "heart", b)
        for m in range(int(2 * n[j]) + 2):                  # hearts coming off him
            t = (b * .55 + _r(m, 3, 1)) % 1
            sd = 1 if m % 2 else -1
            w = .30 * math.sin(PI * t) ** .6
            d.append((heart(), sd * (.55 + .55 * _r(m, 4, 1)) + .12 * math.sin(6 * t + m), 1.0 + 1.9 * t, .55, 0., .3 * math.sin(4 * t + m), w, w * .9, 0., .2, 0, 0., 0.))
        return dict(decals=d)
    q.extra(fn)
    return q


def cupid(q, at, path, size=.40, trail=7, spin=-1.3, gap=.24):
    """Father Christmas in love: weightless, head over heels, with a trail of hearts. path: beats -> (across, up, towards us)."""
    s = q.s

    def m(j, i, C, sid):
        b = float(q.beat[j]) - at * 4
        x, up, z = path(b)
        roll = b * spin
        c, r, o = body(s, C, "nick", size, x, z, sid, ZROT=roll, ZPIV=1.10, LIFT=up - 1.10 * size, TREEL=1.05, PUMP=.5 + .4 * float(q.k[j]))
        d = nick(sid, eyes="heart", b=float(q.beat[j]), o=o, spin=roll)
        for h in range(trail):
            X, Y, Z = path(b - (h + 1.6) * gap)
            w = .26 * (1 - h / (trail + 1.5)) / size
            d.append((heart(), X / size, (Y + .06 * math.sin(h * 2 + b * 3) - (up - 1.10 * size)) / size, Z / size, 0., .35 * math.sin(h + b * 2), w, w * .9, 0., .06, sid, 0., 0.))
        return c, r, d
    return [m]


def orbit(R=1.45, up=1.15):
    return lambda b: (R * math.cos(b * PI / 3 - 1.2), up + .45 * math.sin(b * PI / 4), R * math.sin(b * PI / 3 - 1.2))


def flypast(beats=3.):
    return lambda b: (lerp(-1.75, 1.75, b / beats), 2.05 + .45 * math.sin(PI * min(max(b / beats, 0.), 1.)), .0)


# ---------------------------------------------------------------- pop art

INKS = [((1.25, .16, .50), 0.), ((.05, .85, .95), 2.1), ((1.35, 1.0, .10), -1.9), ((.45, .20, 1.15), 1.0), ((1.25, .45, .08), 3.1), ((.20, 1.05, .35), -1.0)]


def popart(s, b0, hits, b1, clear):
    """Six prints of the star on six beats, two by three, until they cover everything. Then they jump to the beat, and on `clear` they are blown away."""
    for j, h in enumerate(hits):
        col, hue = INKS[j]
        q = Span(s, h, hits[j + 1] if j + 1 < len(hits) else b1)
        q.set(HUE=hue, SAT=1.25, CROWD=0, RIG=0, SNOW=0, FLI=0, REFL=0, CHROMA=0, FB=0, BLOOM=.25)
        key = s.frame(h) + 3
        s.album[key] = (2, (8, 52), (15, 47), 2, col)
        place = 270 + 540 * (j % 2), 322 + 638 * (j // 2)
        z = Span(s, h, min(clear + 1.2, s.b1))
        ang = math.atan2(place[1] - 960, place[0] - 540)
        w = 5 * (_r(j, 3, 3) - .5)

        def fn(i, C, z=z, key=key, place=place, ang=ang, w=w, j=j):
            if i <= key:
                return None
            a = i - z.i0
            t, b = float(z.sec[a]), float(z.beat[a])
            u = 1 - (1 - min(1., t / .20)) ** 4
            X, Y, A, Z = lerp(540, place[0], u), lerp(960, place[1], u), 0., lerp(1.32, .660, u)
            if b >= hits[-1] * 4 + 1:                        # everything is up: they take turns
                k = math.floor(b)
                e = math.exp(-(b - k) / .30) * (1 if (k + j) % 2 == 0 else -.35)
                Z *= 1 + .085 * e
                A = .05 * e * (1 if j % 2 else -1)
            f = (b - clear * 4) * s.spb
            if f > 0:
                X, Y, A, Z = X + math.cos(ang) * 3000 * f, Y + math.sin(ang) * 3000 * f + 1800 * f * f, A + w * f, Z * (1 + 2.2 * f)
                if f > .75:
                    return None
            return dict(photos=[(key, X, Y, A, Z, .22 * math.exp(-t / .07))])
        z.extra(fn)


# ---------------------------------------------------------------- the sign

@lru_cache(None)
def bulbs_in(text, width, cy, font, track=0., tall=1., gap=.092, PX=420.):
    """Where the light bulbs sit in the strokes of some letters: rows of x, y, letter."""
    path = str(FONTS / font)
    b = ImageFont.truetype(path, 200).getbbox(text)
    size = 200 * width * PX / (b[2] - b[0] + track * 200 * (len(text) - 1))
    f = ImageFont.truetype(path, int(size))
    b = f.getbbox(text)
    room = track * size
    w, h = int(b[2] - b[0] + room * (len(text) - 1)) + 24, b[3] - b[1] + 24
    out, seat = [], np.cumsum([c != " " for c in text]) - 1             # a space has no bulbs
    for j, ch in enumerate(text):
        if ch == " ":
            continue
        im = Image.new("L", (w, h))
        ImageDraw.Draw(im).text((12 - b[0] + f.getlength(text[:j]) + j * room, 12 - b[1]), ch, font=f, fill=255)
        im = im.resize((w, int(h * tall)), Image.BICUBIC)
        d, q = np.asarray(im, np.float32) / 255, im
        while q.getextrema()[1] > 40:
            q = q.filter(ImageFilter.MinFilter(3))
            d = d + np.asarray(q, np.float32) / 255
        top = np.asarray(Image.fromarray(d).filter(ImageFilter.MaxFilter(5))) if False else np.max([np.roll(np.roll(d, a, 0), c, 1) for a in (-2, 0, 2) for c in (-2, 0, 2)], 0)
        ridge = (d >= top - .6) & (d > .62 * np.percentile(d[d > .5], 97))
        y, x = np.nonzero(ridge)
        p = np.stack([(x - w / 2) / PX, cy - (y - int(h * tall) / 2) / PX], 1)
        far = np.full(len(p), 1e9)
        new = p[np.argmin(p[:, 0] - p[:, 1])]
        while True:
            out.append((*new, seat[j]))
            far = np.minimum(far, np.hypot(*(p - new).T))
            ok = np.flatnonzero(far >= gap)
            if not len(ok):
                break
            new = p[ok[np.argmin(far[ok])]]
    return np.array(out)


def frame_path(w, h, cy, r=.16, tip=.20, gap=.098):
    """Bulbs round a sign with a pointer underneath: rows of x, y, evenly spaced."""
    p = []
    arc = lambda x, y, a: [(x + r * math.cos(a + t), y + r * math.sin(a + t)) for t in np.linspace(0, PI / 2, 9)]
    X, Y = w / 2 - r, h / 2 - r
    p += arc(X, Y, 0) + arc(-X, Y, PI / 2) + arc(-X, -Y, PI) + [(-tip * .95, -h / 2), (0, -h / 2 - tip), (tip * .95, -h / 2)] + arc(X, -Y, 1.5 * PI)
    p = np.array(p + p[:1])
    d = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(p, axis=0).T))])
    n = int(round(d[-1] / gap / 3)) * 3                      # a multiple of three, so that the lights can run round it for ever
    t = np.arange(n) / n * d[-1]
    return np.stack([np.interp(t, d, p[:, 0]), np.interp(t, d, p[:, 1]) + cy], 1)


def star_turn(q, size=.50, x=0., z=.30, at=0., wink=(), lower=(), mouth="smile"):
    """The star, small, under the sign. lower: bars between which the shades are down."""
    s = q.s
    kinds, _ = script(q, mouth)

    def m(j, i, C, sid):
        b = float(q.beat[j])
        t = b - at * 4
        if t < 0:
            return None
        g = float(spring(np.array([t * .9]), 6, 4)[0])
        f = b % 1
        hop = abs(math.sin(PI * b))
        a, r, o = body(s, C, "tree", max(.02, size * g), x, z, sid, step=1, LIFT=.07 * hop, STRETCH=.10 * hop - .12 * math.exp(-f * 8), BREATH=.10 * float(q.k[j]), ROCK=.13 * math.sin(b * PI / 2),
                       LBR=1.5, LG=.42, STARL=1.3, OSC=1., TREEL=1.0, LPAT=1, HANG=0, SPIN=float(q.beat[j]) * .4)
        shut = max([clip((b - w * 4 + .18) / .16) * (1 - ease((b - w * 4 - .55) / .3)) for w in wink] or [0.])
        down = max([ease((b - p * 4 + .4) / .4) * (1 - ease((b - e * 4) / .4)) for p, e in lower] or [0.])
        k = kinds[j]
        d = face(sid, 1., 1.45 * (1 + .10 * hop), .60, *o, look=(0., 0.), lids=(.28, max(.28, float(shut))), mouth=k, wide=.35 + .5 * hop, specs=-.28 * float(down), swing=.6 * math.sin(b * PI), glare=int((b % 2) * 25), gems=int(b * 4))
        return a, r, d
    return [m]


def nick_waits(q, size=.34, x=1.03, z=.30, at=0., high=.12):
    """Father Christmas, kissed, dropping in on the beat and bobbing there."""
    s = q.s
    fall = drops_in(q, at, 3.2, 1.)

    def m(j, i, C, sid):
        b = float(q.beat[j])
        up = float(fall[j])
        if up > 3.3:
            return None
        bob = abs(math.sin(PI * (b + .5)))
        a, r, o = body(s, C, "nick", size, x, z, sid, LIFT=high + up + .06 * bob, PUMP=.7 * bob, ROCK=.09 * math.sin(b * PI / 2), STRETCH=.05 * bob, TREEL=1.05)
        return a, r, nick(sid, eyes="heart", b=b, o=o)
    return [m]


def marquee(s, b0, b1, words, hits, show, last, first_big=15):
    """The name in lights. hits: the bar on which each letter comes on; the letters from number `first_big` have bulbs in them.
    show: the bar on which the whole sign is switched on; last: the final hit."""
    q = base(s, b0, b1)
    hold(q, "words")
    q.set(HANG=1., OSC=0., LPAT=0, LBR=0., LG=0., SNOW=.12, FLI=.12, REFL=.26, TREEL=.92, STARF=0, CHROMA=0, BLOOM=.50, STRETCH=0, BREATH=0, LIFTC=.03, RIG=0, CROWD=0, GLEAM=0, RIM=.3)
    q.vel(SPIN=0)
    q.front()
    h = np.array(hits, float) * 4
    m, n, beat = len(h), len(q.b), q.beat
    L = np.zeros((n, m, 4))
    x = beat[:, None] - h[None]
    after = np.maximum(beat - show * 4, 0)
    on = ease(after / 1.)[:, None]
    big_ = np.arange(m) >= first_big
    L[..., 1] = np.where(x < 0, 60., 0.)
    L[..., 3] = 1 + np.where(big_, .22, .45) * np.exp(-np.maximum(x, 0) / .13)
    wave = np.sin(beat[:, None] * PI - np.arange(m)[None] * .55)
    L[..., 1] += np.where(x < 0, 0., .030 * wave * on * np.where(big_, 0., 1.))
    f = beat % 1
    turn = (np.floor(beat)[:, None] % (m - first_big) == (np.arange(m) - first_big)[None]) & big_[None]
    L[..., 3] *= 1 + on * (.10 * turn * np.exp(-f / .30)[:, None] + .03 * q.sn[:, None])
    L[..., 2] = np.where(big_, .035 * np.sin(beat[:, None] * PI + np.arange(m)[None] * PI) * on, 0.)

    # Bulbs in the letters, moved with their letter.
    line = words["lines"][-1]
    own = line[5]
    B = bulbs_in(line[0], line[1], line[2], own["font"], own.get("track", 0.), own.get("tall", 1.))
    k = s.ids["words"]
    who = s.bank.when[:, 1].astype(int)
    mid = np.array([[(s.bank.P[k][who == c][:, a].min() + s.bank.P[k][who == c][:, a].max()) / 2 for a in (0, 1)] for c in range(m)])
    c_ = B[:, 2].astype(int) + first_big
    base_ = np.random.default_rng(4).random(len(B))
    F = frame_path(*own["frame"], line[2] + own.get("up", 0.))
    ring = np.arange(len(F))
    cream, pink = np.array([1.5, 1.28, .82]), np.array([1.45, .32, .72])
    i0 = q.i0

    def fn(i, C):
        j = i - i0
        b = float(beat[j])
        out = dict(letters=L[j])
        # letters
        lx = L[j][c_]
        dx, dy = B[:, 0] - mid[c_, 0], B[:, 1] - mid[c_, 1]
        cr, sr = np.cos(lx[:, 2]), np.sin(lx[:, 2])
        X, Y = mid[c_, 0] + (cr * dx - sr * dy) * lx[:, 3] + lx[:, 0], mid[c_, 1] + (sr * dx + cr * dy) * lx[:, 3] + lx[:, 1]
        t = b - h[c_]
        e = np.where(t >= 0, 1.0 + .9 * np.exp(-np.maximum(t, 0) / .35), 0)
        since_ = b - show * 4
        if since_ < 0:                                       # a new sign: it buzzes
            fl = math.sin(b * 41) * math.sin(b * 67 + 1)
            e = e * (1 - .55 * (fl > .55) * np.exp(-np.maximum(t, 0) / 1.2))
        else:
            bar_ = math.floor(b / 4)
            g = b % 1
            if b >= last * 4:
                p = .72 + .28 * np.sin(b * PI / 2 - X * 4.5 - Y * 2)
            elif (bar_ - int(show)) % 4 == 0:                # a wave through the letters
                p = .30 + .85 * (((X * 1.1 + Y * .8 - b * .5) % 1) < .55)
            elif (bar_ - int(show)) % 4 == 1:                # one letter a beat
                p = np.where(B[:, 2] == math.floor(b) % (m - first_big), 1.35, .30)
            elif (bar_ - int(show)) % 4 == 2:                # every other bulb, swapping
                p = np.where((np.arange(len(B)) + math.floor(b * 2)) % 2 == 0, 1.2, .25)
            else:
                p = .55 + .75 * math.exp(-g / .35) + 0 * X
            e = np.where(t >= 0, p + .9 * math.exp(-since_ / .5), 0)
        keep = t >= 0
        rows = np.stack([X, Y, np.full(len(B), .115), np.full(len(B), .0275), e, np.full(len(B), cream[0]), np.full(len(B), cream[1]), np.full(len(B), cream[2])], 1)[keep]
        # the frame
        step_ = math.floor(b * 4)
        if since_ < 0:
            w = np.where(ring % 9 == 0, .06, 0.) if b > (h[first_big] - 1) else np.zeros(len(F)) - 1
        else:
            chase = np.where((ring - step_) % 3 == 0, 1.25, .16)
            w = chase + 1.0 * math.exp(-since_ / .5) + (.9 * math.exp(-(b - last * 4) / .5) if b >= last * 4 else 0.)
        seg = None
        if w[0] > -.5:
            col = np.where((ring % 2 == 0)[:, None], cream[None], pink[None])
            rows = np.concatenate([rows, np.concatenate([F, np.full((len(F), 1), .02), np.full((len(F), 1), .030), w[:, None], col], 1)])
            if since_ >= 0:
                c0 = np.array([0., line[2] + own.get("up", 0.)])
                G_ = c0 + (F - c0) * (1.045, 1.085)
                glow = .75 + .5 * float(q.sn[j])
                seg = [(*G_[a], .0, *G_[(a + 1) % len(F)], .0) for a in range(len(F))]
                out["strokes"] = np.array(seg), np.tile(np.array([1.35, .14, .58]) * glow, (len(seg), 1)), np.full(len(seg), .0085)
        if len(rows):
            out["lamps"] = rows
        return out
    q.extra(fn)
    x_ = np.where(x < 0, 99., x)
    q.kickback = np.exp(-np.maximum(x_[:, first_big:].min(1), 0) / .20)
    q.middle = mid
    return q


def sealed(s, bar, x=1.10, y=3.50, z=.15, size=1.08):
    """One kiss on the glass, and it stays there."""
    q = Span(s, bar, s.b1)

    def fn(i, C):
        j = i - q.i0
        t = float(q.sec[j])
        g = 1 + 1.6 * math.exp(-t / .055)
        return dict(decals=[(lips("stamp"), x, y, z, 0., -.24, .54 * size * g, .345 * size * g, 0., .6, 0, 0., 0.)])
    q.extra(fn)
    return q
