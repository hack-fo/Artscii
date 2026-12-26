"""The colours of a film: its light, its sky, what the tree or the ball is made of, and which other shapes it can turn into.

Every function here is one look; film.json says which one a film uses ("look"). A design can also bring its own: a function of the same kind in its own code."""
from functools import partial

import numpy as np

from . import props, shapes as S
from .stage import Look

WHITE = (1., 1., 1.)


def santadan():
    pal = dict(needle=((.01, .10, .04), (.11, .56, .16)), snow=.16, snowcol=(.90, .95, 1.), trunk=(.42, .22, .10),
               tinsel=(1., .74, .26), star=(1., .84, .30),
               gifts=[((.95, .10, .12), (1., .85, .35)), ((.95, .95, .95), (.95, .10, .12)), ((.10, .62, .28), (1., .30, .25)),
                      ((1., .72, .20), (.90, .08, .10)), ((.95, .10, .12), (1, 1, 1)), ((.1, .6, .3), (1., .85, .35)), ((.9, .9, .9), (.1, .6, .3))])
    look = Look(glow=(.011, .016, .044), laser=((1., .10, .10), (.12, 1., .28), (1., .92, .80)), key=(1.05, .96, .86), amb=(.35, .42, .65), rim=(.55, .20, .16), scan=(1., .75, .35),
                heat=((1., .16, .05), (1., .62, .12), (1.3, 1.15, .85)),
                sky=((.34, .015, .03), (.52, .47, .46), (.020, .004, .010), (0, 0, 0), (0, 0, 0), (0, 0, 0)),
                ground=((.62, .72, .98), (0, 0, 0)), snow=(.8, .85, .95), flare=(1., .82, .42),
                lights=((1., .16, .12), (1., .78, .25), (.25, 1., .35), (1., .95, .85), (.25, .55, 1.)),
                balls=((.95, .06, .08), (1., .72, .18), (.93, .93, .95), (.95, .10, .10), (.10, .62, .24)))
    extra = dict(gift=S.gift, santa=S.santa, cane=S.candycane)
    return look, pal, extra, "", 0, 0


def lastchristmas():
    pal = dict(needle=((.03, .03, .13), (.12, .27, .62)), snow=.0, snowcol=(1, 1, 1), trunk=(.20, .10, .25),
               tinsel=(1., .22, .72), star=(1., .55, .92),
               gifts=[((.45, .08, .75), (.2, 1., 1.)), ((.95, .12, .55), (1, 1, 1)), ((.05, .45, .75), (1., .25, .75)), ((.12, .10, .25), (1., .2, .6)),
                      ((.6, .1, .8), (1., .9, .4)), ((.05, .5, .8), (1, 1, 1)), ((.9, .1, .5), (.2, 1., 1.))])
    look = Look(glow=(.024, .008, .046), laser=((1., .10, .62), (.10, .90, 1.), (.62, .25, 1.)), key=(1.02, .86, 1.42), amb=(.75, .32, .95), rim=(1.05, .20, .90), scan=(.25, 1., 1.),
                heat=((.75, .05, .95), (1., .22, .62), (1.1, 1.0, 1.35)),
                sky=((.012, .006, .035), (.30, .03, .30), (1., .10, .50), (1., .72, .25), (.7, .8, 1.), (.10, .85, 1.)),
                ground=((.15, .85, 1.05), (.016, .004, .045)), snow=(.75, .62, 1.), flare=(1., .55, .95),
                lights=((1., .12, .62), (.12, .92, 1.), (.62, .25, 1.), (1., .82, .95)),
                balls=((1., .10, .55), (.10, .75, 1.), (.55, .15, .95), (.16, .14, .28)))
    extra = dict(heart=S.heart, gift=partial(S.gift, c1=(.98, .10, .56), c2=(.25, 1., 1.05)),
                 cane=partial(S.candycane, c2=S.np.array([1.05, .10, .60]), c3=S.np.array([.10, .85, 1.05])),
                 flake=partial(S.snowflake, col=(.50, .92, 1.15)))
    return look, pal, extra, "", 1, 1


def rocking():
    pal = dict(needle=((.01, .11, .08), (.09, .50, .26)), snow=.05, snowcol=(1., .96, .86), trunk=(.45, .25, .12),
               tinsel=(1., .80, .42), star=(1., .80, .30),
               gifts=[((.90, .12, .12), (1., .93, .75)), ((.05, .55, .55), (1., .80, .35)), ((1., .70, .20), (.85, .1, .1)), ((1., .93, .78), (.9, .12, .12)),
                      ((.05, .55, .55), (1, .93, .75)), ((.9, .12, .12), (1., .8, .35)), ((1., .7, .2), (.05, .5, .5))])
    look = Look(glow=(.036, .010, .020), laser=((1., .24, .12), (.10, .95, .85), (1., .74, .22)), key=(1.10, .92, .68), amb=(.36, .42, .45), rim=(.60, .32, .10), scan=(1., .85, .45),
                heat=((.95, .14, .08), (1., .62, .16), (1.3, 1.15, .80)),
                sky=((.012, .10, .11), (.30, .035, .045), (1., .82, .50), (1., .36, .22), (.35, .95, .88), (0, 0, 0)),
                ground=((.86, .78, .62), (.52, .05, .07)), snow=(1., .92, .78), flare=(1., .80, .40),
                lights=((1., .20, .14), (1., .72, .22), (.20, .92, .82), (1., .94, .78)),
                balls=((.92, .08, .08), (.06, .62, .60), (1., .70, .20), (1., .92, .78)))
    cream, teal = S.np.array([1., .92, .76]), S.np.array([.06, .62, .60])
    extra = dict(ginger=S.gingerbread, bauble=partial(S.bauble, c1=(.92, .08, .08), c2=(1., .90, .70)),
                 wreath=partial(S.wreath, needle=pal["needle"], balls=(S.RED, S.GOLD, teal, cream)))
    return look, pal, extra, "", 2, 2


def sleighbells():
    pal = dict(needle=((.015, .06, .15), (.13, .36, .62)), snow=.26, snowcol=(.88, .95, 1.), trunk=(.25, .24, .32),
               tinsel=(.85, .93, 1.), star=(.92, .97, 1.),
               gifts=[((.55, .75, .95), (1., .85, .45)), ((.90, .95, 1.), (.35, .65, .95)), ((.12, .30, .55), (.9, .95, 1.)), ((.9, .95, 1.), (1., .8, .4)),
                      ((.3, .55, .85), (1, 1, 1)), ((.12, .3, .55), (1., .85, .45)), ((.6, .8, .95), (1, 1, 1))])
    look = Look(glow=(.007, .020, .052), laser=((.20, .75, 1.), (.75, .95, 1.), (.25, .35, 1.)), key=(.80, .92, 1.08), amb=(.20, .32, .62), rim=(.20, .62, .75), scan=(.55, 1., 1.),
                heat=((.12, .45, 1.), (.45, .92, 1.), (1.2, 1.3, 1.4)),
                sky=((.006, .014, .045), (.05, .75, .52), (.32, .16, .85), (.010, .028, .060), (0, 0, 0), (0, 0, 0)),
                ground=((.55, .85, 1.2), (0, 0, 0)), snow=(.88, .95, 1.05), flare=(.75, .92, 1.),
                lights=((.55, .88, 1.), (1., .80, .38), (.90, .97, 1.), (.30, .62, 1.)),
                balls=((1., .74, .26), (.80, .90, 1.), (1., .80, .36), (.25, .55, .95)))
    extra = dict(bell=S.bell, flake=S.snowflake, sleigh=S.sleigh, snowman=S.snowman)
    return look, pal, extra, "", 3, 3


def guvlangsyne():
    """Christmas Eve by candlelight: deep green, gold, crimson, ivory."""
    pal = dict(needle=((.010, .10, .04), (.10, .62, .20)), snow=.04, snowcol=(1., .95, .84), trunk=(.34, .18, .08),
               tinsel=(1., .80, .34), star=(1., .88, .50),
               gifts=[((.78, .05, .09), (1., .82, .36)), ((1., .93, .80), (.78, .05, .09)), ((1., .74, .26), (.72, .05, .08)), ((.06, .36, .16), (1., .82, .36)),
                      ((.78, .05, .09), (1., .93, .80)), ((1., .74, .26), (1., .95, .85)), ((.06, .36, .16), (1., .93, .80))])
    look = Look(glow=(.034, .013, .012), laser=((1., .70, .18), (1., .14, .08), (1., .92, .70)), key=(1.16, 1.0, .80), amb=(.36, .42, .46), rim=(.62, .38, .12), scan=(1., .85, .45),
                heat=((1., .20, .04), (1., .66, .14), (1.3, 1.2, .95)),
                sky=((.010, .013, .050), (.10, .085, .30), (1., .72, .22), (1., .24, .32), (.42, .72, 1.), (1., .78, .36)),
                ground=((.62, .52, .60), (0, 0, 0)), snow=(1., .90, .72), flare=(1., .86, .50),
                lights=((1., .82, .40), (1., .95, .82), (1., .58, .16), (1., .20, .12)),
                balls=((.84, .05, .09), (1., .76, .26), (.97, .94, .86), (.84, .05, .09), (1., .70, .20)))
    extra = dict(star=S.bigstar, candles=partial(S.candles, needle=pal["needle"]),
                 wreath=partial(S.wreath, needle=pal["needle"], balls=(S.RED, S.GOLD, S.WHITE, S.GOLD)))
    return look, pal, extra, "", 4, 4


def tubes():
    """The same song with the lights of a warehouse: acid green, hot pink, cyan, under a deep green tree."""
    pal = dict(needle=((.005, .10, .05), (.09, .70, .24)), snow=.0, snowcol=(1, 1, 1), trunk=(.34, .18, .08), tinsel=(1., .22, .70), star=(1., .90, .28),
               gifts=[((1., .10, .55), (.95, 1., .2)), ((.10, .75, 1.), (1., .15, .6)), ((1., .85, .12), (1., .1, .5)), ((.35, 1., .2), (.6, .1, .9)),
                      ((.65, .15, 1.), (.2, 1., 1.)), ((1., .35, .08), (1., 1., .9)), ((1., .10, .55), (1., 1., 1.))])
    look = Look(laser=((.22, 1., .10), (1., .08, .58), (.10, .85, 1.)), key=(1.10, 1.0, 1.02), amb=(.40, .32, .62), rim=(.75, .16, .70), scan=(1., 1., .45),
                heat=((1., .10, .30), (1., .62, .12), (1.3, 1.25, .95)),
                sky=((.010, .013, .050), (.10, .085, .30), (1., .72, .22), (1., .24, .32), (.42, .72, 1.), (1., .78, .36)),
                ground=((.40, .28, .58), (0, 0, 0)), snow=(.95, .85, 1.), flare=(1., .92, .55), haze=(.55, .12, .80),
                lights=((1., .10, .58), (.18, 1., .28), (.12, .85, 1.), (1., .85, .15), (1., .42, .08)),
                balls=((1., .08, .52), (.10, .78, 1.), (1., .84, .10), (.35, 1., .15), (1., .36, .06)))
    return look, pal, dict(ginger=S.gingerbread, bare=S.bare), "", 4, 4


def nordlys():
    """The same winter under northern lights: a dark teal tree, frost, gold, and lights in green, violet and rose."""
    pal = dict(needle=((.005, .07, .08), (.06, .48, .40)), snow=.14, snowcol=(.85, 1., 1.), trunk=(.22, .20, .28), tinsel=(.80, 1., .95), star=(1., .90, .52),
               gifts=[((.30, .12, .75), (.4, 1., .7)), ((.90, 1., 1.), (.45, .2, .9)), ((.05, .50, .42), (1., .85, .45)), ((1., .78, .35), (.35, .12, .7)),
                      ((.10, .30, .60), (.5, 1., .8)), ((.75, .20, .65), (1., 1., 1.)), ((.05, .45, .40), (1, 1, 1))])
    look = Look(laser=((.10, 1., .48), (.62, .20, 1.), (.15, .85, 1.)), key=(.88, .98, 1.02), amb=(.16, .36, .46), rim=(.20, .85, .60), scan=(.6, 1., .8),
                heat=((.10, .85, .45), (.60, 1., .75), (1.25, 1.35, 1.25)),
                sky=((.006, .014, .045), (.05, .75, .52), (.32, .16, .85), (.010, .028, .060), (0, 0, 0), (0, 0, 0)),
                ground=((.45, .95, 1.0), (0, 0, 0)), snow=(.88, 1., 1.05), flare=(1., .93, .68), aurora=((.05, 1., .36), (.66, .12, 1.)),
                lights=((.16, 1., .45), (.70, .28, 1.), (1., .82, .42), (1., .30, .62), (.25, .85, 1.)),
                balls=((1., .76, .30), (.12, .85, .50), (.55, .20, .95), (.85, .95, 1.), (.95, .28, .60)))
    return look, pal, dict(bell=S.bell, star=S.bigstar), "", 3, 3


def diner():
    """The same record in a 1950s diner: cherry red, turquoise, cream and pink, a checkered floor."""
    pal = dict(needle=((.01, .10, .08), (.08, .52, .30)), snow=.04, snowcol=(1., .92, .92), trunk=(.45, .25, .12), tinsel=(1., .42, .66), star=(1., .84, .34),
               gifts=[((1., .30, .58), (1., .95, .82)), ((.05, .66, .66), (1., .80, .35)), ((.95, .08, .14), (1., .95, .82)), ((1., .93, .78), (.95, .10, .16)),
                      ((.05, .66, .66), (1., .95, .85)), ((1., .72, .24), (.95, .08, .14)), ((1., .30, .58), (.1, .8, .8))])
    look = Look(laser=((1., .10, .34), (.08, .95, .90), (1., .78, .28)), key=(1.10, .95, .82), amb=(.40, .40, .46), rim=(.70, .22, .34), scan=(1., .85, .45),
                heat=((1., .10, .14), (1., .52, .20), (1.35, 1.15, .85)),
                sky=((.012, .10, .11), (.30, .035, .045), (1., .82, .50), (1., .36, .22), (.35, .95, .88), (0, 0, 0)),
                ground=((.86, .78, .66), (.55, .04, .08)), snow=(1., .90, .86), flare=(1., .84, .50), haze=(.75, .10, .25),
                lights=((1., .14, .34), (1., .76, .28), (.12, .95, .90), (1., .94, .82)),
                balls=((.95, .06, .14), (.05, .70, .68), (1., .74, .26), (1., .38, .62), (1., .94, .82)))
    return look, pal, dict(nick=partial(S.santa, cool=False), snowman=partial(S.snowman, hat=(.92, .05, .13), ribbon=S.WHITE), puddle=partial(S.puddle, hat=(.92, .05, .13), ribbon=S.WHITE), ginger=S.gingerbread), "", 2, 2


# ---------------------------------------------------------------- New Year's Eve

def midnight():
    """Navy, gold and champagne with a shot of magenta: the ball over the city."""
    pal = dict(hero=props.Orb, mirror=(1.02, 1.0, 1.02), core=((1.6, .85, .25), (1.9, 1.6, 1.0)), tinsel=(1., .74, .28), gloss=props.GLOSS)
    look = Look(party=True, glow=(.030, .014, .052), laser=((1., .70, .22), (1., .12, .52), (.25, .60, 1.)), key=(1.12, 1.0, .92), amb=(.34, .34, .56), rim=(.75, .34, .55), scan=(1., .85, .45),
                heat=((1., .36, .06), (1., .70, .22), (1.35, 1.27, 1.02)), sky=((0, 0, 0),) * 6,
                ground=((.40, .40, .62), (0, 0, 0)), snow=(1., .90, .72), flare=(1., .84, .48), haze=(.60, .22, .52),
                lights=((1., .74, .28), (1., .22, .58), (.32, .66, 1.), (1., .92, .78)), balls=((1., .8, .4),),
                hues=((1., .72, .24), (1., .24, .55), (.35, .72, 1.), (1., .95, .85), (.70, .35, 1.), (.35, 1., .62), (1., .38, .14)),
                foil=((1., .74, .24), (1., .92, .70), (.92, .95, 1.05), (1., .20, .55), (1., .60, .14)), neon=((1., .62, .20), (1., .16, .55), (.22, .62, 1.), (1., .85, .55)),
                town=((.020, .022, .050), (1.05, .66, .26), (.50, .72, 1.05), (1., .55, .20), (.060, .030, .085)), wine=((1.05, .78, .34), (1.15, 1.10, .98)))
    extra = dict(bottle=props.bottle, dial=props.dial, flutes=props.flutes, rocket=props.rocket, hat=props.party_hat, star=props.star)
    return look, pal, extra, "", 3, 3


def gold():
    """Black, gold and emerald, a hotel ballroom of the twenties with the roof off: a tower of champagne glasses."""
    pal = dict(hero=props.Tower, core=((1.6, .85, .25), (1.9, 1.6, 1.0)), tinsel=(1., .74, .28), gloss=props.GLOSS)
    look = Look(party=True, glow=(.034, .024, .012), laser=((1., .74, .24), (.10, .95, .50), (1., .92, .70)), key=(1.20, 1.0, .74), amb=(.42, .34, .24), rim=(.95, .70, .30), scan=(1., .85, .45),
                heat=((1., .42, .06), (1., .74, .24), (1.35, 1.27, 1.02)), sky=((0, 0, 0),) * 6,
                ground=((.40, .40, .62), (0, 0, 0)), snow=(1., .90, .72), flare=(1., .86, .50), haze=(.62, .40, .12), glint=(0., 1.06),
                lights=((1., .72, .24), (1., .86, .52), (1., .60, .14), (.30, .95, .55)), balls=((1., .8, .4),),
                hues=((1., .74, .26), (1., .92, .72), (.20, .95, .52), (1., .95, .85), (1., .52, .12), (.62, 1., .74), (1., .30, .22)),
                foil=((1., .74, .24), (1., .92, .70), (1., .84, .44), (.16, .80, .44), (1., .60, .14)), neon=((1., .66, .20), (.12, .95, .50), (1., .86, .52), (1., .48, .10)),
                town=((.026, .022, .016), (1.10, .72, .28), (1.0, .90, .66), (1., .60, .20), (.052, .036, .016)), wine=((1.05, .78, .34), (1.15, 1.10, .98)),
                paper=((1., .74, .26), (1., .93, .80), (.95, .40, .10), (1., .86, .50), (.78, .16, .16)), metal=(1., .74, .30), hands=((1.35, 1.25, 1.05), (1.35, 1.25, 1.05), (.20, 1.3, .60)))
    green = dict(glass=(.02, .20, .10), mark=(.72, .42, .08))                  # no green star on it: from the side it is a fir tree
    extra = dict(bottle=lambda r, m: props.bottle(r, m, **green), dial=lambda r, m: props.dial(r, m, face=(.010, .040, .026)), flutes=props.flutes, rocket=lambda r, m: props.rocket(r, m, body=(.03, .34, .18), tip=(1., .74, .26), band=props.IVORY),
                 hat=lambda r, m: props.party_hat(r, m, (.05, .42, .24), (1., .80, .36), props.IVORY), star=props.star)
    return look, pal, extra, "", 3, 3


def neon():
    """Violet night, cyan and hot pink: a crystal ball of light over a town that never sleeps."""
    pal = dict(hero=props.Crystal, crystal=(.34, .37, .52), frame=(.05, .05, .10), core=((.35, 1.1, 1.7), (1.7, .5, 1.5)), tinsel=(.45, .75, 1.), gloss={**props.GLOSS, "tree": .62})
    look = Look(party=True, glow=(.026, .012, .062), laser=((.10, .85, 1.), (1., .10, .62), (.55, .20, 1.)), key=(.88, .92, 1.12), amb=(.34, .30, .62), rim=(.40, .62, 1.1), scan=(.4, .95, 1.),
                heat=((1., .10, .55), (.55, .55, 1.), (1.15, 1.25, 1.40)), sky=((0, 0, 0),) * 6,
                ground=((.40, .40, .62), (0, 0, 0)), snow=(.80, .92, 1.1), flare=(.70, .90, 1.2), haze=(.42, .18, .85),
                lights=((.10, .85, 1.), (.30, .40, 1.), (.75, .20, 1.), (1., .12, .60), (1., .42, .34), (.40, 1., .85)), balls=((.6, .8, 1.),),
                hues=((.15, .85, 1.), (1., .16, .60), (.62, .32, 1.), (.90, .95, 1.10), (1., .55, .22), (.25, 1., .72), (1., .80, .30)),
                foil=((.70, .85, 1.1), (1., .20, .62), (.15, .85, 1.), (.90, .95, 1.1), (.55, .25, 1.)), neon=((.10, .85, 1.), (1., .12, .60), (.60, .24, 1.), (.25, 1., .70)),
                town=((.020, .018, .056), (.42, .78, 1.10), (1.05, .40, .82), (.55, .30, 1.), (.050, .024, .100)), wine=((.70, .86, 1.10), (1.10, .84, 1.12)),
                hue=1., paper=((.15, .85, 1.), (1., .16, .60), (.62, .32, 1.), (.92, .95, 1.10), (1., .55, .22)), metal=(.62, .74, 1.), band=(1.1, .9, 1.2), fall=(.46, .52, .66), hands=((.95, 1.15, 1.35), (.95, 1.15, 1.35), (1.5, .20, .80)))
    extra = dict(bottle=lambda r, m: props.bottle(r, m, glass=(.07, .04, .22), foil=(.80, .88, 1.05), label=(.92, .94, 1.05), mark=(1., .12, .55)), dial=lambda r, m: props.dial(r, m, face=(.016, .012, .070), mark=(.55, .95, 1.15), rim=(.72, .80, 1.05)),
                 flutes=lambda r, m: props.flutes(r, m, wine=(1., .34, .50)), rocket=lambda r, m: props.rocket(r, m, body=(.52, .10, .95), tip=(1., .16, .60), band=(.20, .90, 1.)), hat=lambda r, m: props.party_hat(r, m, (.45, .14, .95), (.12, .85, 1.), (1., .30, .66)),
                 star=lambda r, m: props.star(r, m, col=(.55, .90, 1.10), back=(1., .20, .62)))
    return look, pal, extra, "", 3, 3


def prism():
    """Black and silver, and every colour there is as soon as light goes through it."""
    pal = dict(hero=props.Orb, mirror=(1.02, 1.05, 1.12), core=((.75, 1.0, 1.7), (1.5, 1.5, 1.7)), tinsel=(.85, .92, 1.05), gloss=props.GLOSS)
    look = Look(party=True, rainbow=(1, 6, 0, 3, 5, 2, 4), glow=(.017, .018, .030), laser=((1., .12, .46), (.10, .90, .92), (.30, .34, 1.)), key=(1.05, 1.06, 1.12), amb=(.40, .40, .50), rim=(.75, .80, 1.0), scan=(.9, .95, 1.),
                heat=((.40, .22, 1.), (1., .40, .80), (1.32, 1.30, 1.36)), sky=((0, 0, 0),) * 6,
                ground=((.40, .40, .62), (0, 0, 0)), snow=(.92, .95, 1.05), flare=(.95, .98, 1.1), haze=(.34, .36, .52),
                lights=((1., .60, .14), (1., .14, .50), (.56, .24, 1.), (.16, .54, 1.), (.10, .86, .92), (.72, .22, 1.)), balls=((.8, .85, 1.),),      # no two next to each other that make green
                hues=((1., .64, .18), (1., .16, .50), (.16, .64, 1.), (.95, .97, 1.08), (.56, .28, 1.), (.10, .92, .90), (1., .40, .12)),
                foil=((1., .22, .34), (1., .74, .20), (.22, .90, 1.), (.60, .34, 1.), (.95, .97, 1.08)), neon=((1., .18, .38), (1., .64, .18), (.14, .80, 1.), (.52, .28, 1.)),
                town=((.022, .023, .032), (.92, .95, 1.06), (.62, .78, 1.10), (.80, .86, 1.0), (.038, .040, .062)), wine=((1.0, .86, .58), (1.12, 1.12, 1.14)),
                paper=((1., .20, .38), (1., .70, .20), (.56, .30, 1.), (.95, .97, 1.08), (.16, .70, 1.)), metal=(.80, .86, 1.), band=(1.1, 1.1, 1.2), fall=(.56, .54, .62), hands=((1.3, 1.3, 1.36), (1.3, 1.3, 1.36), (1.5, .22, .40)))
    extra = dict(bottle=lambda r, m: props.bottle(r, m, glass=(.055, .055, .085), foil=(.92, .95, 1.05), label=(.95, .97, 1.05), mark=(1., .20, .45)), dial=lambda r, m: props.dial(r, m, face=(.012, .012, .018), mark=(.95, .98, 1.06), rim=(.74, .80, .92)),
                 flutes=lambda r, m: props.flutes(r, m, wine=(1., .78, .36)), rocket=lambda r, m: props.rocket(r, m, body=(1., .18, .38), tip=(.18, .62, 1.), band=(.95, .97, 1.05)), hat=lambda r, m: props.party_hat(r, m, (1., .20, .42), (.16, .78, 1.), (1., .80, .25)),
                 star=lambda r, m: props.star(r, m, col=(.92, .96, 1.08), back=(.56, .28, 1.)))
    return look, pal, extra, "", 3, 3


def _iris(u, deep=.06):
    """Every colour there is, once round."""
    return np.clip(np.abs((np.asarray(u, float)[..., None] * 6 + np.array([0., 4., 2.])) % 6 - 3) - 1, deep, 1.)


def _wheel(rng, m):
    """The great clock with a rim in every colour."""
    p, n, c, d = props.dial(rng, m, face=(.030, .010, .085), mark=(1.25, 1.0, .46), rim=(1., .70, .20))
    k = int(m * .30)                                           # the rim comes first
    c[:k] = c[:k].max(1, keepdims=True) * _iris(np.arctan2(p[:k, 0], p[:k, 1] - props.MID) / (2 * np.pi) + .08) * 1.15
    return p, n, c, d


def spectrum():
    """The same black, but nothing in it is silver: a clock with a rainbow for a rim, golden wheels, a town of violet walls and warm windows."""
    look, pal, extra, *rest = prism()
    f = lambda v: np.array(v, np.float32)
    look.glow = f((.017, .008, .042))
    look.town = f(((.026, .013, .060), (1.10, .64, .18), (.14, .74, 1.15), (1., .26, .52), (.050, .018, .110)))
    look.metal, look.band, look.fall = f((1., .66, .16)), f((.22, 1.05, 1.25)), f((.66, .40, .14))
    look.hands = f(((1.45, 1.22, .62), (1.45, 1.22, .62), (1.5, .16, .42)))
    look.hues[3] = (1., .84, .40)
    look.foil[4] = (1., .56, .10)
    look.snow, look.haze = f((1., .80, .42)), f((.30, .12, .80))
    look.mist = f(((.30, .08, 1.), (1., .06, .46), (.04, .46, 1.)))
    extra = dict(extra, dial=_wheel, rocket=lambda r, m: props.rocket(r, m, body=(1., .14, .40), tip=(.10, .72, 1.), band=(1., .74, .16)))
    return look, pal, extra, *rest


def rose():
    """Black, gold and rosé, with ice in it: the best party in town."""
    pal = dict(hero=props.Orb, mirror=(1.12, 1.03, .95), core=((1.6, .85, .25), (1.9, 1.6, 1.0)), tinsel=(1., .74, .28), gloss=props.GLOSS)
    look = Look(party=True, glow=(.042, .023, .020), laser=((1., .72, .24), (1., .34, .32), (.80, .88, 1.)), key=(1.20, 1.03, .84), amb=(.44, .35, .34), rim=(1.05, .56, .44), scan=(1., .85, .45),
                heat=((1., .34, .08), (1., .70, .24), (1.35, 1.27, 1.05)), sky=((0, 0, 0),) * 6,
                ground=((.40, .40, .62), (0, 0, 0)), snow=(1., .90, .72), flare=(1., .86, .52), haze=(.66, .32, .22),
                lights=((1., .74, .26), (1., .38, .34), (1., .90, .64), (.62, .78, 1.), (1., .56, .16)), balls=((1., .8, .4),),
                hues=((1., .72, .24), (1., .34, .36), (.66, .82, 1.06), (1., .95, .86), (1., .46, .60), (1., .84, .56), (1., .46, .14)),
                foil=((1., .74, .24), (1., .92, .70), (1., .46, .42), (1., .84, .44), (.80, .90, 1.06)), neon=((1., .66, .20), (1., .34, .34), (1., .86, .54), (.60, .76, 1.)),
                town=((.028, .021, .022), (1.10, .72, .28), (.80, .88, 1.05), (1., .60, .20), (.066, .036, .034)), wine=((1.10, .80, .34), (1.2, 1.10, .94)),
                paper=((1., .74, .26), (1., .93, .80), (1., .42, .38), (1., .86, .50), (.70, .84, 1.05)), metal=(1., .74, .30), hands=((1.35, 1.25, 1.05), (1.35, 1.25, 1.05), (1.5, .34, .28)), mist=((1., .05, .20), (.62, .06, .72), (.22, .10, 1.)))
    extra = dict(bottle=lambda r, m: props.bottle(r, m, glass=(.075, .045, .040), foil=(1., .74, .28), label=(1.05, .92, .74), mark=(1., .34, .32)), dial=lambda r, m: props.dial(r, m, face=(.030, .016, .018)),
                 flutes=lambda r, m: props.flutes(r, m, wine=(1., .66, .22)), rocket=lambda r, m: props.rocket(r, m, body=(.84, .77, .67), band=(1., .60, .14), tip=(1., .30, .28)),
                 hat=lambda r, m: props.party_hat(r, m, (1., .36, .34), (1., .80, .36), (1.05, .98, .88)), star=props.star)
    return look, pal, extra, "", 3, 3


def cyber():
    """Black, electric cyan and hot pink, straight out of the machine."""
    look, pal, extra, *rest = neon()
    pal = dict(pal, crystal=(.30, .44, .56), core=((.2, 1.3, 1.6), (1.7, .4, 1.3)))
    f = look.__dict__
    look.lazy = {5: .80, 7: .80}                               # two with sparklers who can take them down when there is something to read
    return look, pal, extra, *rest


def nordic():
    """Deep blue and violet under the northern lights, warm windows, gold and ice."""
    pal = dict(hero=props.Orb, mirror=(.98, 1.03, 1.10), core=((.3, 1.2, 1.0), (1.5, 1.4, 1.2)), tinsel=(1., .78, .34), gloss=props.GLOSS)
    look = Look(party=True, glow=(.012, .021, .052), laser=((.16, 1., .74), (.52, .30, 1.), (1., .80, .36)), key=(1.0, 1.04, 1.10), amb=(.26, .38, .58), rim=(.30, .95, .85), scan=(.5, 1., .9),
                heat=((.35, .25, 1.), (.25, 1., .80), (1.25, 1.35, 1.30)), sky=((0, 0, 0),) * 6,
                ground=((.40, .40, .62), (0, 0, 0)), snow=(.85, .95, 1.05), flare=(.85, 1.0, 1.05), haze=(.16, .40, .62),
                lights=((.18, .95, .80), (.42, .40, 1.), (1., .78, .34), (.80, .92, 1.05), (.75, .32, 1.)), balls=((.6, .9, 1.),),
                hues=((1., .76, .28), (.60, .34, 1.), (.30, .85, 1.), (.92, .97, 1.06), (1., .42, .66), (.24, .95, .82), (1., .56, .20)),
                foil=((1., .78, .34), (.75, .92, 1.05), (.45, .35, 1.), (.90, .96, 1.06), (.25, .90, .85)), neon=((.18, .95, .85), (.55, .32, 1.), (1., .78, .34), (.45, .75, 1.)),
                town=((.018, .024, .050), (1.05, .74, .34), (.55, .85, 1.05), (.40, .60, 1.), (.030, .044, .092)), wine=((.80, .95, 1.05), (1.10, 1.12, 1.14)),
                paper=((1., .76, .30), (.60, .34, 1.), (.30, .85, 1.), (.95, .97, 1.06), (1., .45, .66)), metal=(.86, .90, 1.), band=(1.0, 1.15, 1.2), fall=(.50, .58, .70), hands=((1.15, 1.3, 1.35), (1.15, 1.3, 1.35), (1.5, .60, .20)))
    extra = dict(bottle=lambda r, m: props.bottle(r, m, glass=(.03, .07, .16), foil=(1., .78, .34), label=(.92, .97, 1.05), mark=(.45, .30, 1.)), dial=lambda r, m: props.dial(r, m, face=(.010, .020, .055), mark=(.90, .98, 1.08), rim=(1., .78, .34)),
                 flutes=lambda r, m: props.flutes(r, m, wine=(1., .78, .34)), rocket=lambda r, m: props.rocket(r, m, body=(.42, .26, .98), tip=(1., .76, .28), band=(.85, .97, 1.05)), hat=lambda r, m: props.party_hat(r, m, (.50, .30, 1.), (.20, .85, .95), (1., .80, .36)),
                 star=lambda r, m: props.star(r, m, col=(1., .80, .38), back=(.50, .30, 1.)))
    return look, pal, extra, "", 3, 3


def machine():
    """Black and the green of an old tube; and when the colours come on, every one of them is a colour."""
    look, pal, extra, *rest = cyber()
    look.hues = np.array([(.10, .85, 1.), (1., .12, .56), (.58, .24, 1.), (.28, 1., .46), (1., .48, .10), (.10, .42, 1.), (1., .76, .20)], np.float32)
    return look, pal, extra, *rest


GOLD, PINK, CYAN, VIOLET, MINT, ORANGE = (1., .66, .16), (1., .10, .52), (.06, .74, 1.), (.50, .18, 1.), (.08, 1., .60), (1., .36, .06)


def dream():
    """Deep violet night, and only colours that stay colours in the dark."""
    look, pal, extra, *rest = neon()
    f = lambda v: np.array(v, np.float32)
    look.hues = f((PINK, CYAN, VIOLET, PINK, CYAN, VIOLET))
    look.glow = (.022, .010, .062)
    look.lights = f(((.06, .74, 1.), (.40, .30, 1.), (.85, .16, 1.), (1., .10, .52), (1., .42, .10), (1., .70, .20), (.10, 1., .62)))
    look.laser = (PINK, CYAN, VIOLET)
    return look, pal, extra, *rest
