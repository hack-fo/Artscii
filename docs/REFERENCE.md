# Reference

Every scene and helper of the engine, module by module (`engine/xmas/`). This page is written by `python tools/reference.py` from the comments in the code.

`s` is always the score of a film (`score.Score`), `b0` and `b1` are bars of the song: a scene goes from bar `b0` to bar `b1`. `q` is a `Span`, a stretch of bars whose settings can be changed.

## The choreography

### `score`

Choreography. A Score is one row of controls per frame, written scene by scene in bars. Everything is a pure function of time, so any frame can be rendered on its own and a clip can be cut into pieces that render side by side.

- `clip(x, a=0.0, b=1.0)`
- `ease(x)`
- `ease_out(x, p=3.0)`
- `ease_in(x, p=3.0)`
- `spring(x, bounce=9.0, damp=5.0)`  
  0 to 1 with an overshoot.
- `lerp(a, b, t)`
- `noise(t, seed=0)`  
  Smooth wander, about -1..1.
- `step(b, s16)`  
  Bar position of a sixteenth inside bar b.
- **class `Span`** A stretch of bars that scenes write into.
  - `__init__(self, s, b0, b1)`
  - `set(self, **k)`
  - `add(self, **k)`
  - `mul(self, **k)`
  - `top(self, **k)`
  - `get(self, n)`
  - `vel(self, **k)`
  - `tier(self, name, v)`
  - `extra(self, fn)`
  - `knock(self, zoom=0.07, roll=0.022, shake=0.006)`  
    What the drums do to the camera.
  - `front(self, beats=0.0)`  
    Stop spinning and turn to face forward.
  - `reset(self)`  
    Start from a clean slate, keeping the listening defaults.
- **class `Score`** One clip: bars b0 to b1 of a song. mode is solo, rave or trip.
  - `__init__(self, track, bpm, b0, b1, shapes, look, mode, fps=60)`
  - `frame(self, bar)`
  - `pattern(self, b0, b1, kicks=(0, 2.5), snares=(1, 3), hats=(0.5, 1.5, 2.5, 3.5), bars=1)`  
    Lay the drum pattern of a section onto the grid (positions in beats).
  - `hits(self, bar, kicks=(), snares=())`  
    Extra hits at sixteenth steps of one bar.
  - `listen(self)`  
    Turn hits and levels into the reactive defaults every scene starts from.
  - `ring(self, bar, power=1.0, speed=2.6, width=0.15)`
  - `ripple(self, bar, power=0.35, speed=2.6)`
  - `finish(self)`
  - `controls(self, i)`  
    Everything Stage.render needs for frame i.
- `light_rig(look, kind, beat, k, s, power=1.0, seed=0)`  
  Lasers and spotlights for one frame, in camera-facing coordinates.
- `face(light, yaw)`  
  Turn a rig so it keeps facing the camera.
- `lasers(s, b0, b1, kind, power=1.0, seed=0, fade=0.0, out=0.0)`  
  Switch a laser look on for some bars; fade in/out in beats.
- `fly(s, keys, drift=1.0)`  
  One continuous camera move through keyframes. keys: (bar, ease, dict of yaw pitch dist ty roll fov cx cy). ease says how the camera gets there: '' smooth through, 'out' thrown and settling, 'in' accelerating, 'cut' jumps on the bar.
- `snaps(s, b0, b1, turn=PI / 4, bounce=8.0, damp=5.5, flip=False)`  
  The camera whips round to a new side of the tree on every snare.
- `cuts(s, b0, b1, every=2, order=(0, 1, 4, 3, 2, 5))`  
  Edit between fixed angles every few bars, always drifting.
- `since(q, times)`  
  Beats since the last of these hits, and how many there have been in this scene.
- `within(q, rise=1.0, fall=1.0)`  
  0 at both ends of the scene, 1 in between, so a move starts and ends level.
- `barrel(s, b0, b1, turns=1.0, room=0.28)`  
  The horizon goes all the way round and is level again on the bar line.
- `level(s, b0, b1, room=0.55)`  
  The picture is taller than wide: the lens opens up while the horizon stands on end.
- `clockwork(s, b0, b1, side=1, wide=4.7)`  
  The whole world clicks round a quarter turn on every beat.
- `tilts(s, b0, b1, amp=0.3, swing=0.35)`  
  A crooked horizon that snaps to the other side on every snare.
- `vertigo(s, b0, b1, far=5.6, near=1.6, ty=1.15, size=3.45, back=False)`  
  The tree stays the same size while the room stretches away behind it.
- `overhead(s, b0, b1, dist=3.9, up=1.22, rise=2.5, fall=1.75)`  
  Up over the star until the tree is a wheel of light, then a swoop down that lands on the bar line.
- `worm(s, b0, b1, dist=2.35, pitch=-0.42, ty=1.42, yaw=None, turn=0.6)`  
  From the floor between the presents, looking up at a giant.
- `swish(s, bars, side=1)`  
  The lens whips off the tree and finds it again, on the beat.
- `pendulum(s, b0, b1, amp=0.25)`  
  The whole view swings like a bauble on a thread, turning back on every snare.
- `upside(s, b0, b1, first=1.0, last=1.0)`  
  On the first snare the world turns over and hangs there like a chandelier; on the last it drops back.
- `crash(s, bars, ty=2.3, fov=2.3, hold=0.8)`  
  A crash zoom at the star on a hit, and straight back out.
- `ratchet(s, b0, b1, step=PI / 4, nod=0.16, dist=3.3)`  
  The orbit only moves when a drum does.
- `eight(s, b0, b1, yaw=0.0, wide=1.05, near=1.95, far=3.8, loops=1.0)`  
  A figure of eight: close past one side of the tree, out wide, close past the other.
- `through(s, b0, b1, yaw=0.0, start=3.4)`  
  Straight in through the branches, out at the back on a snare, and a whip round to face it again.
- `big(s, bar, first=3, second=5)`  
  The whole picture jumps to giant characters on a hit and snaps back to fine ones.
- `collapse(s, b0, b1, deepest=8)`  
  Resolution falls away in steps: fine type, large, huge, a handful of letters.
- `stutter(s, bars, amp=0.1, type_=True, end=None, ring=0.55, heat=lambda j: 0.3)`  
  Hard zoom steps on named hits. bars are positions in bars; heat(j): how much the j-th one lights up.
- `whip(s, bar, beats=1.0, turn=PI)`  
  A blurred spin that lands on the bar line.
- `flare(s, bar, power=1.0)`  
  A star burst on a hit.
- `halt(s, bar, a, b=16, how='freeze', side=1, turn=0.9, back=0.0)`  
  From sixteenth a to b of this bar there is no sound, and the world does something about it: freeze (time stands still, colour drains, the camera swings on), rewind (it all runs back to `back` bars after the bar line), crt (the picture is switched off), hole (it goes down the drain), slash (cut in two), cls (wiped, line by line).
- `shock(s, bar, power=0.8, speed=12.0, start=0.0, bars=1.5)`  
  The blast runs outwards through the town, and every house it reaches jumps with all its lights on.
- `fold(s, b0, b1, beats=1.5, away=1.5, turn=0.0, at=0.0)`  
  The town folds over: another one comes down out of the sky, upside down, until the two meet in the middle.
- `boom(s, bar, hold=4.0, back=4.0, amp=1.6, seed=0, flash=1.0, to=None, frm='tree', spin=2.2, slam=True, big_type=True, ringed=0.0)`  
  Blow the thing apart on `bar`; pull it back together after `hold` beats, over `back` beats.
- `implode(s, b0, b1, gap=1.0, amount=0.985, yaw=(0, 1.6), dist=(3.5, 1.5), pitch=None, ty=None, shape='tree', lpow=2.4, swirl=5.0, deepest=8)`  
  Suck everything into a point, faster and faster, then hold the breath for `gap` beats.
- `core(s, b0, b1, deepest=8)`  
  Everything as one white-hot point, held for a breath before a drop.
- `bloom(s, bar, frm, to, beats=2.0, swirl=4.5, bulge=0.9)`  
  One shape opens into another on a hit. Nothing breaks: it swirls out wide and lands as something new.
- `morph(q, a, b, beats=2.0, swirl=2.5, bulge=0.25, at=0.0)`
- `hold(q, name)`
- `base(s, b0, b1, lights=2)`  
  A clean stretch with the room switched on if this is the rave cut.
- `punch(s, b0, b1, shell=0.2, breath=0.13)`  
  The bread and butter: kick swells it, snare knocks the needles off for a moment.
- `gulp(s, b0, b1, amp=0.34, pop=0.42)`  
  It breathes in hard before every snare and pops on it.
- `slicer(s, b0, b1, amp=0.5)`  
  Tiers slide apart like drawers, snapping sides on every beat.
- `twister(s, b0, b1, turns=1.0)`  
  The whole tree wrings itself, tier after tier, and snaps back on the snare.
- `accordion(s, b0, b1, amp=0.34)`  
  Tiers fly up and stack back down.
- `equal(s, b0, b1, amount=1.15)`  
  The tree is the spectrum analyser: every tier rides its own band.
- `orbitals(s, b0, b1, amp=0.95)`  
  Baubles leave the tree and circle it like planets.
- `dance(s, b0, b1, amp=0.15)`  
  It bends like something made of rubber, one side per beat.
- `stomp(s, b0, b1, hop=0.28)`  
  It jumps on every beat, turns in the air, and the floor feels it.
- `top(s, b0, b1, lean=0.34, speed=1.15)`  
  A spinning top: it leans, wobbles round, throws its tinsel out, and stands straight again on the bar line.
- `voxel(s, b0, b1, size=0.15)`  
  Blocks. Real ANSI ones.
- `hologram(s, b0, b1, thick=0.26, rings=17, speed=0.5)`  
  Only rings of light are left, climbing the tree.
- `bombs(s, b0, b1, amp=1.05, every=4)`  
  Detonate, hang, slam back. Every bar.
- `bullet(s, b0, b1, amp=1.15, on=4.0, cycle=8.0, sweep=PI, yaw=0.0, camera=True)`  
  Blow up, stop time, swing around the frozen debris, run it backwards.
- `lasso(s, b0, b1, amp=1.1)`  
  Tinsel and lights unwind and whirl around.
- `forest(s, b0, b1, hop=0.42)`  
  Everyone gets a tree, and they all dance.
- `calm(s, b0, b1, light=0.45, snow=0.5)`  
  Nobody touches anything: snow, breath, a few lights.
- `grow(q, frm=0.0, to=1.0)`  
  Rise out of the ground behind a line of light.
- `gather(s, b0, b1, amp=1.25, seed=1, spin=2.4)`  
  A frozen cloud of pieces drifts home and clicks together on the last bar line.
- `slam(s, b0, b1, amp=1.8, seed=1, spin=3.0)`  
  No introduction: the pieces are already in the air and lock together on b1.
- `roll_in(s, b0, b1, hits, amp=1.8, seed=1, spin=3.0)`  
  The pieces jump closer on every hit of a drum roll until the tree stands.
- `pieces(q, out, spin, seed)`  
  The tree in pieces, `out` from its place, with the room dark while they fly.
- `tunnel(s, b0, b1, rings=2.0, bend=0.55, wide=1.0, pitch=0.55, spin=0.1, roll=0.1)`  
  Fly through an endless line of wreaths, `rings` of them per beat, in time.
- `kaleido(s, b0, b1, n=6, zoom=(0.9, 0.62))`  
  Fold the tree into a turning flower.
- `mirrors(s, b0, b1, reach=3.4)`  
  Pull back and find the room was one of many.
- `mandala(s, b0, b1, dist=(3.4, 2.0), n=8)`  
  Straight down from above, the tiers turn against each other like a rose window.
- `dive(s, b0, b1, period=4.0, gap=5.2, blow=1.5, wob=0.16)`  
  Fly straight through an endless line of trees, each one bursting as the lens goes in.
- `shed(s, b0, b1, floor=1560.0, home=1.0, to=False, tall=400.0)`  
  Every letter lets go on b0, drops and heaps up. Kicks make the heap hop; on each snare the letters leap a little further back towards the tree they were, until over the last `home` beats they make it. to: they get up as whatever picture stands on b1, not as the one they fell from.
- `inside(s, b0, levels, letters='*8&A', turn=0.35, step_=0.55, focus=0.0, light=1.0)`  
  Dive into a letter, find it is made of tiny trees, fly into one of them; again. levels: bars each dive takes. The zoom lurches forward on every beat. focus: how far the other letters step back, light: how bright it is while they fly past (one number, or one for every dive).
- `spell(s, b0, name, scene, turn=0.1, land=0.535, drift=0.05)`  
  One bar per letter. On the kick the lens falls into a letter of the name; it lands on the snare; on the next snare it flies on, into one of the tiny pictures the letter is made of. scene(s, b0, b1) sets what those pictures show.
- `lubdub(b, period=2.0)`  
  The two knocks of a heart, `period` beats apart. b: beats.
- `pose(s, b0, b1, name, kick=0.35, snare=0.0, spin=0.0, crowd=True)`  
  A held shape that pumps with the drums.
- `flakeworks(t, x, y, z, size, seed, cols)`  
  A firework that opens as a snowflake. t: seconds since it went off. Returns thin bright lines.
- `greeting(s, b0, b1, bank, hits, heart_at=None, small=0.25, high=2.52, heart='heart', works=(), cols=((1.2, 0.3, 0.7), (0.3, 1.1, 1.3), (1.2, 1.0, 0.8)), start=(0.0, 1.1))`  
  A spark writes the words, one letter on every named drum hit. Then the letters hop and gleam. hits: the bar of every letter. heart_at: bar on which a small beating heart appears above the words. works: (bar, x, y, size) of snowflake fireworks behind them.
- `record(s, b0, b1, scratches=())`  
  The wreath goes round like a record, with hands on it at the named hits (bars).
- `swing(s, b0, b1, amp=0.33)`  
  A bell that strikes on the snares.
- `lunge(s, b0, b1, name, hits, power=1.0)`  
  It swells at the lens on the named hits (bars).
- `jig(s, b0, b1, name='ginger', crowd=True)`  
  The gingerbread man knows the steps: arms swap on every beat, with a hop in between.
- `cheer(s, b0, b1, name='snowman', crowd=True)`  
  The snowman throws his arms up and his hat off on every snare.
- `rattle(s, b0, b1, hits, name='gift')`  
  Something inside the present wants out.
- `candles(s, b0, b1, lit)`  
  Four Advent candles. lit: bar on which each one is lit.
- `flames(q, e)`  
  Put flames of brightness e (frames, 4) on the candles; the room is as bright as they make it.
- `beatheart(s, b0, b1, crack=None)`  
  Lub on the kick, dub on the snare.
- `ride(s, b0, b1)`  
  The sleigh in full flight: nose up, nose down, snow tearing past.

### `scenes`

Everything a choreography is made of, under one roof: "from .scenes import *". score the clock of the film: bars, drums, camera keys (fly), Span (settings from one bar to another), shocks, stutters, strobes comedy dancers and faces light aurora, lighthouse, words as constellations M midnight: fireworks, the harbour, the ball, toasts, crowds Z showtime: batteries of fireworks, drones, tiles party the drop, the crowd, the mirror ball G gags: faces, glasses, small pictures Bars count from the start of the recording; the first beat of a song is at 0.00.

- `at(b, *steps)`  
  Bar positions of sixteenth steps inside bar b.
- `k(bar, yaw, pitch=0.1, dist=3.5, ty=1.12, roll=0.0, ease='', fov=1.0, cx=0.0, cy=0.0)`
- `thrown(bar, yaw, d0=1.1, d1=4.0, p0=-0.1, p1=0.12, roll=0.22, turn=0.5, length=1.0)`  
  Two keys: the camera is hit by the blast on `bar` and thrown back.
- `climb(bar, bars, yaw, turns=0.85, d0=1.9, d1=1.3)`  
  Keys for a spiral up the tree, close enough to touch it.
- `hush(s, bar, how, **o)`  
  What becomes of the picture where there is no sound at all.
- `curtain_call(s, place, way=0, seed=0)`  
  96: the last one of the year, a second one on the chord, and a third.
- `bouquet(s, bar, rows, z=-7.0, power=1.1)`  
  A handful of shells at once, every one in its own place: rows of x, y, kind, colour, second colour, size.
- `cheers(s, bar, hit, place)`  
  The last picture: two glasses, meeting on the very last hit, and everything that is left goes up behind them.
- `twins(s, b0, b1, look=0.7, dist=(3.2, 4.4), yaw=(-0.3, 0.8), turn=(0.4, 1.3), speed=6.5)`  
  Two rockets side by side, swirling round one another: the town is folded in two, and the fold turns.

### `punch`

The camera that hears the drums. It works on the picture as it is, whatever the picture shows: a kick slams it closer and bulges it, every snare throws it to a new angle, the sub bends it, and it never stands still in between.

- `warp(rgb, mat, z, roll, px, py, bulge, tx, ty, wave, phase, cx, cy, out, om)`
- `needed(C)`
- `apply(C, rgb, mat, cx, cy, out, om)`
- `age(times, t)`  
  Seconds since the latest of these moments, and its number.
- `drive(s, power=1.0, angles=1.0, space=1.0, spans=(), seed=0, sub=1.0, fast=1.0, light=None)`  
  Write it into the controls of a whole clip. power: the hits; angles: how far the picture is thrown about on the snares; space: how far the real camera is. spans: (bar, bar, power, angles, space) where it should be more or less than that; the later ones win.

### `party`

Ready-made scenes for New Year's Eve. Every one brings its own camera, so that a cut is a list: play(s, [(bar, "name@place", way, options), ..., last bar]) place: town (above the streets), water (the harbour), crowd (the rave). way: which of the camera moves.

- `key(bar, yaw, pitch, dist, ty, roll, how)`
- `look(s, b0, b1, what, way=0, turn=0.0)`  
  One of the camera moves; every other time round the list it goes the other way.
- `ground(s, b0, b1, place, way=0, sky=True, beams=True)`  
  What the thing hangs over.
- `scene(what=None, sky=True)`  
  what: which camera moves it takes; none if it brings its own.
- `ticks(s, b0, b1, hits=None, left=None, crowd=False)`  
  The clock jumps nearer to twelve on every hit and is there at the end.
- `rush(s, b0, b1, laps=5.0, crowd=False)`  
  The hands go round faster and faster and stop at midnight.
- `shake(s, b0, b1)`  
  Somebody is shaking the bottle.
- `down(s, b0, b1, way, place, high=5.0, steps=None)`  
  The ball comes down its cable a step at a time.
- `rise(s, b0, b1, way, place)`  
  Straight up out of the streets on a rocket.
- `suck(s, b0, b1, way, place, gap=1.0, shape='tree')`  
  Everything goes into one point.
- `drop(s, bar, b1, way=0, place='town', frm='tree', to='tree', size=3.8, hold_=2.0, back=2.0, last=False, cannon=True, dry=False, dye=None, menu=None)`  
  It goes off like a shell, and every shell there is goes off with it. dry: none of those that rain down for a long time.
- `again(s, b0, b1, way, place)`  
  It goes off on every bar line.
- `finale(s, b0, b1, way, place, hits=())`  
  Shell after shell over the town, for as long as it lasts.
- `clink(s, b0, b1)`  
  Two glasses meet on every snare.
- `pop(s, b0, b1, way, place)`  
  The cork, straight at the lens.
- `write(s, b0, b1, way, place, figure=None, hits=None)`  
  Somebody draws with a sparkler: a star, a heart, a glass.
- `street(s, b0, b1, way, place)`  
  After a rocket through the streets.
- `swarm(s, b0, b1, way, place)`  
  One for every roof.
- `skyline(s, b0, b1, way, place)`  
  The town is the equaliser.
- `frozen(s, b0, b1, way, place)`  
  Blown up, stopped in the air, and the lens goes round it.
- `works(s, b0, b1, way, place)`  
  Through the clockwork, faster and faster.
- `hall(s, b0, b1, way, place)`  
  Inside the ball.
- `rings(s, b0, b1, way, place)`  
  Rings of light.
- `jewel(s, b0, b1, way, place, shape='tree')`  
  Folded into a turning flower.
- `dialflower(s, b0, b1, way, place)`  
  The clock, folded.
- `many(s, b0, b1, way, place)`  
  The picture was one of many.
- `fly_through(s, b0, b1, way, place)`  
  One after another, and through every one of them.
- `roll(s, b0, b1, way, place)`  
  The harbour goes all the way round.
- `pour(s, b0, b1, way, place, flow=1.0)`  
  It is poured in at the top and runs down from storey to storey, one of them on every beat (or two); each lights up as it fills.
- `play(s, cut)`  
  The whole cut. After the name: which camera move, and options (move= lays one of MOVES over it).

### `midnight`

New Year's Eve, scene by scene: shells on the drums, a clock that strikes on the drop, corks, a toast, a rocket through the streets.

- `around(yaw, x, z)`  
  From left-right and near-far as the camera sees them to places in the room.
- `full(s, haze=0.4, tint=(0.3, 0.95, 1.75), sat=1.15)`  
  For a whole film: there is colour in the sky up to the very edge of the picture, letters that grow big stand on clean black, and what loses its colour turns to ice, never to grey.
- `shell(s, bar, x, y, z=-4.0, kind='peony', c=0, c2=None, size=1.8, n=None, power=1.0, climb=True)`  
  One firework that opens on `bar`. x: left-right as the camera sees it at that moment; climb: a comet leads up to it.
- `salute(s, b0, b1, on='snares', menu=MENU, size=1.8, power=1.0, seed=0, z=-4.0, climb=True, up=0.0, skip=0)`  
  A shell on every drum of that kind, left and right in turn.
- `volley(s, b0, b1, every=0.5, menu=('peony', 'ring', 'willow', 'crackle', 'star', 'peony', 'palm', 'heart'), size=2.0, power=1.0, seed=0, z=-4.5, up=0.2)`  
  The end of the show: one shell after another, right across the sky, every so many beats.
- `barrage(s, bar, count=7, power=1.1, spread=0.0, menu=MENU, size=2.0, seed=0, z=-4.5)`  
  Everything at once, or one after another over `spread` bars.
- `burst(s, bar, hold=2.0, back=2.0, amp=1.15, frm='tree', to='tree', seed=1, size=3.3, thin=0.8, flash=0.6, c=(3, 0), menu=('peony', 'willow'), power=1.15, spin=1.6)`  
  The thing itself goes off like a shell, and we are standing in it: its stars fly past the lens on every side. A few of the mirrors fly along; then it comes together again.
- `cannons(s, bar, power=6.5, count=170, sides=(-1, 1), low=-0.35, near=0.5, lean=0.42)`  
  Confetti from both corners.
- `strike(s, b0, b1, laps=2.0, hits=None, power=2.2, crowd=False, seconds=False)`  
  A clock on its way to midnight, there on b1. laps: how often the long hand still goes round, faster and faster; or hits (bars): it jumps a step nearer on each of them.
- `mouth(C, high=2.38)`  
  Where the top of the bottle is, and which way it points.
- `cork(s, b0, b1, pop, lean=-0.38, shake=1.0, drops=5200, power=9.0, last=2.8, crowd=False, at_lens=True, aim=(0.0, 0.35))`  
  A bottle, shaken harder and harder, and then the cork. It comes straight at the lens.
- `toast(s, b0, b1, hits, crowd=False, spark=1.0)`  
  Two glasses, meeting on the named hits (bars).
- `fountains(s, bars, sides=(-1, 1), near=0.1, wide=1.05, low=-0.45, power=8.5, last=0.36, lean=0.05, drops=2200)`  
  Stage fireworks: a jet of golden sparks on both sides, on the named hits (bars).
- `sparkler(s, b0, b1, hits, figure='star', burst_=True, c=(0, 3), keep=9.0, crowd=False, size=1.0, glow=1.0)`  
  Somebody draws in the dark with a sparkler: one stroke on every named hit (bars), and the line stays there burning. On the last bar line the whole figure goes off as a shell of the same shape.
- `jive(s, b0, b1, lean=0.36, drops=2600, power=8.5)`  
  A bottle that dances: over to the other side on every beat, and a gush over the crowd as it gets there.
- `hats(s, b0, b1, hop=0.4)`  
  A paper hat for everyone: they jump on every beat and turn in the air.
- `belts(s, b0, b1, amp=0.62)`  
  The belts of the ball part on the kick, each turning its own way, and the fire inside shows.
- `moons(s, b0, b1, amp=1.0)`  
  Small mirror balls leave the big one and circle it.
- `descend(s, b0, b1, high=3.6, steps=8, bounce=True)`  
  The ball comes down its cable, a step on every beat, and is home on b1.
- `equaliser(s, b0, b1, dance_=1.5)`  
  The whole town is the equaliser.
- `swarm(s, b0, b1, hop=0.3)`  
  One ball for every roof, all of them jumping, every other one on the off-beat.
- `overfly(s, b0, b1, speed=0.55, tall=0.62, low=-3.0, side=0.0)`  
  The town slides by underneath. Lay it over any other scene.
- `harbour(s, b0, b1, low=-0.42, far=7.6, tall=1.3, dance_=0.3, lit=0.5, on=1.25)`  
  Black water, the town across it, and the whole show a second time, upside down. Lay it over any other scene.
- `route(q, turns, speed, lag=0.44, W=0.8, slow=0.56)`  
  A way through the streets: heading, bank and place at every moment, and where a camera that follows on the same way stands and looks. turns: (beat, -1 left or 1 right), each at a crossing. Corners are taken slowly, so that nobody cuts through a house.
- `street(s, b0, b1, turns=(), speed=1.35, size=5.0, low=-2.3, high=-2.3, lean=-0.98, lag=0.44, scale=0.55, shape='rocket', tall=1.5, pitch=0.13)`  
  Chasing a rocket through the streets. turns: (beat, side). low, high: the ground under it at the start and at the end.
- `exhaust(q, power=3.0, drops=1500, tail=1.52)`  
  The burning end of a rocket.
- `climb_out(s, b0, b1, size=5.0, speed=9.0, scale=0.55, x=0.0, z=0.675, look=1.02, dist=(2.4, 3.4), low=-2.3, yaw=(0.0, 1.4))`  
  Straight up out of the streets, seen from above: the houses fall away.
- `tube(s, b0, b1, kind=1, rings=2.0, bend=0.55, wide=1.0, spin=0.1, roll=0.1, pitch=None)`  
  Through mirrors (1), clockwork (2) or rings of light (3), in time.
- `rosette(s, b0, b1, n=8, zoom=(0.62, 0.4), shells=True, far=5.4, seed=0, c=(0, 1, 2, 4), lean=(0.45, 2.6), shape='tree', power=0.5)`  
  The ball and the shells around it, folded into a turning flower: one shell opens on every snare.

### `showtime`

Set pieces for New Year's Eve: a fuse on the highest roof in town, a rocket that does not go off (and then does), pillars of champagne, a swarm of drones that draws in the sky, a ball that is charged with light until it cannot hold any more.

- `battery(s, bar, n=9, wide=2.1, power=12.5, last=0.2, z=-1.3, low=-0.4, lean=0.3, drops=1500, spread=0.0, seed=0, thick=0.16, until=None)`  
  Mortars in a row: pillars of champagne, all at once (or running out from the middle over `spread` bars), leaning out like a fan.
- `chord(s, bar, length=0.25, power=1.0, seed=0, fan=True, side=1)`  
  A wall of sound on the last beat of the bar: the camera is knocked back, every house jumps, pillars go up.
- `rooftop(q, tall=1.4, size=5.0, roof=ROOF)`  
  We are on the roof of it, and the streets are a long way down.
- `fuse(s, b0, b1, run, view='chase', turns=4.0, r0=2.35, side=1, count=7, shape='rocket', power=1.3)`  
  A spark runs along a long fuse, round and round and closer and closer, to a rocket on the highest roof in town. run: the bars on which it was lit and on which it gets there; several scenes can show the same run.
- `dud(s, b0, b1, coughs, side=1, limp=None, cuts_=True)`  
  It has reached the rocket, and ... a cough on every named hit (bars), each smaller than the last; then it lets its head hang.
- `clock(s, b0, b1, frm, to, hits=None, crowd=False, power=1.0)`  
  The minutes that are left, from `frm` to `to`: a jump on every named hit (bars), or a run.
- `dots(bank, name, pitch=0.15, most=420, light=1.0)`  
  A shape as a formation: one drone for every square of a grid that the shape covers. Places and colours.
- `swirl_order(P, mid=(0, OY))`  
  A numbering that makes neighbours in one figure neighbours in the next.
- `drones(s, b0, b1, figures, hits, beats=1.1, count=300, size=0.032, sway=0.1, enter='below', bright=1.0, high=0.0, leave=0.0)`  
  Hundreds of drones over the water: they draw one figure after another, and are in a new one on every named hit (bars). figures: names of shapes, one more than hits if they start inside the first.
- `tiles(s, b0, b1, figures, hits, beats=0.9, count=820, size=0.03, spin=0.55, tilt=0.42, at_=(0.0, OY, 0.0), bright=1.0, big=1.0, grow=0.9, solid=0.0)`  
  The ball comes apart into its mirrors; they hang in the air in one figure after another, and are in the next one on every named hit (bars). figures: one more than hits, they start inside the first.
- `torches(s, b0, b1, hits=(), n=420, power=1.0, low=-0.38, seed=0)`  
  A light in everybody's hand, as far as one can see, and all of them sway to the same side. On the named hits (bars) they go up.
- `sunk(s, b0, b1, top=(5.6, 5.6), amount=1.0, shape='tree', seed=0, power=1.0)`  
  We are in the glass, and so is the ball. Every drum sends a rush of bubbles up; top: how high the surface is at the start and at the end.
- `fusillade(s, hits, size=2.3, seed=0, kick=0.12, menu=('peony', 'ring', 'willow', 'crackle', 'peony', 'star'), c=(0, 3, 1, 2, 6, 3, 4), power=1.15)`  
  One shell opens on every named hit (bars), each somewhere else, and each knocks the camera.
- `charge(s, b0, b1, steps=None, frm=0.06, to=1.0, sweat=1.0)`  
  The ball fills up with light from below, a little more on every eighth, and starts to shake: beams from both sides feed it.
- `searchlights(s, b0, b1, n=5, power=0.55, z=-11.0, low=-3.4, seed=0, wide=7.5)`  
  Beams that sweep the sky over the town, turning back on every other bar.
- `siren(s, bar, n=5, c=0, seed=0, z=-4.5, size=1.7, menu=('crackle', 'ring', 'peony', 'star', 'willow'))`  
  Whistling rockets go up side by side on the last beat and open together on the next bar line.
- `clock_cube(s, b0, b1, minutes=(-3.0, 0.0), size=(0.25, 0.31), turns=1.0, back='bars', c=0, **k)`  
  The clock on every side of a cube that jumps round on the beat.
- `clock_roto(s, b0, b1, minutes=(-4.0, 0.0), zoom=(1.9, 0.55), turns=0.5, **k)`  
  A sheet of clocks without an end, turned and zoomed on the beat.
- `bounce(s, b0, b1, beats=1.0, wide=0.15, high=0.36, dist=3.9, laps=4.0, c=(4, 1), start=0.0)`  
  The mirror ball jumps about in a room of lines, down on the floor on every beat, just as a chequered one did in every shop window.
- `rasters(s, b0, b1, dist=(4.2, 3.2), what='ball', gain=0.8, size=(0.31, 0.36), turns=1.0)`  
  Bars of light, and in front of them the ball or a striped ring.
- `wrung(s, b0, b1, half=0.27, seed=3.0, speed=2.6, **k)`  
  A tower of the town's own houses, wrung on every beat; the white ones in the colours of the song.
- `pipe(s, b0, b1, square=False, ball=True, side=1, speed=5.0)`  
  Down a chequered pipe behind the ball; or, without it, down a square one.
- `plasma(s, b0, b1, side=1)`  
  The ball swings in front of slow coloured waves.
- `fire(s, b0, b1, h=(0.62, 1.05), dist=(4.8, 2.9))`  
  The ball in the flames, and they climb.
- `streets(s, b0, b1, zoom=(2.1, 0.72), turns=0.6)`  
  The whole town from straight above, streets of gold, turned and zoomed on the beat.

### `comedy`

Slapstick for the tree: a face that reacts, a pack of photographers, their polaroids, and two backing dancers.

- `script(q, v)`  
  What applies on every frame of q, from [(bar, value), ...] or one value for all; and for how many beats it already has.
- `wander(q, seed=0, every=1.0, reach=0.9)`  
  Eyes that dart to somewhere new every so often.
- `visage(s, b0, b1, look=None, lid=0.0, skin=1.0, lips='flat', wide=1.0, led=None, drop=0.0, red=0.0, size=1.0, y=1.37, turn=None, pupil=0.44, cross=0.0, who=0, still=False, lipsize=1.0)`  
  Give the thing in the middle a face. look: (across, down) of the eyes, or None to let them wander. lid: how far shut. lips: a kind of mouth, or [(bar, kind)]. led: LED shades instead of bare eyes, as a face or [(bar, face)]; drop: how high above their place the shades still are.
- `paparazzi(s, b0, b1, shots=(), rate=9.0, far=1.0, power=1.0, seed=0, shooters=9)`  
  Flashguns. The ones on named hits light up the whole tree; small ones go off all through the crowd and far out in the dark.
- `gallery(s, shots, clear, pop=0.85, cut=(2, (8, 52), (13, 45), 6))`  
  Freeze a hit as a polaroid that shrinks away onto a pile. shots: (bar, x, y, angle, size, and how white it flashes if not `pop`). On `clear` they are blown off.
- `steps(b, way=1.0)`  
  The one routine they know: arms swap on every beat, with a hop in between.
- `dancer(s, C, yaw, move, j, size, x, z, sid, led, t, spec, name='ginger', lift=0.0, turn=0.0)`  
  One extra body with its own control row. Returns controls, its place, and its shades.
- `band(s, b0, b1, size=0.57, x=1.13, z=0.42, led='eq', late=0.5, enter=0.0, leave=0.0)`  
  Two gingerbread backing dancers. One of them is always half a beat behind.
- `vogue(s, b0, b1, amp=0.3)`  
  Strike a pose on every beat: hip out, shoulders the other way, hold it.
- `twerk(s, b0, b1, amp=0.11)`  
  Everything below the waist goes twice as fast as the music.
- `undress(s, b0, b1)`  
  After shed(): what the letters were hiding. A bare trunk in polka-dot shorts.
- `land(q, hits, fall=0.9, high=3.4, seed=2)`  
  Letters drop in one by one, each on its beat, bounce and wobble to rest. Rows of across, up, roll, size.
- `grove(s, b0, b1)`  
  Shades for the whole forest.
- `headline(s, b0, b1, hits, party)`  
  The greeting lands letter by letter. On `party` the tree jumps on top of it and the dancers slide in beside the last word.
- `portrait(s, bar, pile)`  
  The last hit takes the last picture: everything becomes one big polaroid on top of the worst of the others.

### `light`

Light: curtains of northern lights, a lighthouse on top of the tree, and a greeting drawn in stars.

- `curtain(R, foot, head, C, cam, zb, rgb, mat)`  
  Northern lights, one upright ray after another. R rows: x, hem, z, height, width, strength, how far its colour has turned.
- `sparkle(P, C, cam, zb, rgb, mat)`  
  Stars hung in space. P rows: x, y, z, size on screen, strength, r, g, b.
- `globes(P, C, cam, zb, rgb, mat)`  
  The bulbs of a sign: dark glass until they are lit. P rows: x, y, z, radius, how bright, r, g, b.
- `ribbon(kind, beat, t, spec, kick, seed=0, power=1.0)`  
  The rays of one curtain, for one frame.
- `aurora(s, b0, b1, kinds='ring', power=1.0, rise=0.5, fall=0.5, turn=0.0, lift=0.0)`  
  Northern lights for a while. kinds: one or more of ring, helix, veil, wall. turn: how far the ring swings with the camera; lift: how much higher it hangs.
- `lighthouse(s, b0, b1, dark=0.1, power=1.0)`  
  The star sends out two beams that sweep round; the tree is only lit while one of them comes past, once a beat.
- `outlines(lines, font, track=0.0, tol=0.016, PX=420.0)`  
  Every letter as closed loops of a few stars, exactly where shapes.lettering puts it. In the last line the dot of a j (or i) is left out; its middle comes back separately.
- `firmament(n, seed=5)`  
  Places in the night sky for n stars, spread evenly and at different depths.
- `constellation(s, b0, b1, bank, words, up, gather, hits, trace, star_at, high=2.42)`  
  The lights of the tree become the night sky, the sky becomes a constellation, and the constellation becomes the words. words: the arguments the letters were made with. up: bar on which the lights leave the tree; gather: bar on which every star is in its place. hits: the bar on which each letter lights up; trace: how many beats earlier its outline starts to be drawn. star_at: bar on which a shooting star lands and becomes the dot of the j or i in the last line; without one it comes to rest above the words.

## The town and the islands, seen from a drone

### `drone`

A drone over the real Torshavn and the rest of the Faroe Islands, and effects from the days of the Amiga. Both only make light. The letters come from the same press as everything else.

- `fr(x)`
- `smooth(x)`
- `ramp(b, a, c)`
- `lin(b, a, c)`
- `beat(b, fall=3.2)`  
  1 on every beat, dying away; b in bars.
- `surge(b, k=0.45, n=4)`  
  Time that rushes on every beat and hangs before the next.
- `last(b, hits, fall=9.0)`  
  The last of these moments (bars), dying away.
- **class `Spline`** Smooth to the second derivative: a drone has weight.
  - `__init__(self, t, v)`
- **class `Drone`** keys: bar, (x, y, z), {to: look there (a place or a function of the bar); fov; roll: extra turns, radians; k: 1 action lens, 0 plain}. It leans into its turns by itself. bar: seconds in a bar.
  - `__init__(self, keys, bar=1.79, bank=1.0, lead=0.1, fov=54.0, k=1.0, surge=0.0, g=9.8, soft=0.1)`
  - `between(self, b, name, default)`
  - `val(self, b, name, default)`
  - `at(self, b)`
- **class `Sky`** bangs: bar, (x, y, z), kind, size, colour, {n, seed, power, src: (x, z), rise}. They climb first, and burst on the bar.
  - `__init__(self, bangs, bar, hues)`
- `night(look, **k)`  
  The colours of the song on the town: its glow is the sky, the lamps stay warm.
- **class `View`** What the drone sees at one moment. draw: a function that paints an effect instead.
  - `__init__(self, place='town', eye=None, look=None, prev=None, shells=(), lights=(), lines=(), bend=None, sea=0.0, reflect=True, detail=1.0, far=90000.0, draw=None, over=None, expo=1.8, blur=1.0, spec=None, globes=None, quads=None, slices=None)`
- `go(place)`  
  Load a world only when it changes.
- `page(light, mat, expo, table, rgb, out)`  
  Four dots to a sample; whatever shines decides what the sample is made of.
- `before(depth, d, out)`
- `shoot(v, typ)`  
  The place, and whatever stands in it that is not part of the town. quads: rows of the engine's quads.h, the picture on the screens (or None), light on their sides, how well the water shows them.
- `sound(a)`  
  Once in a while one point of the wire is not a number; the glow would make a white block of it.
- `light(v, rgb, mat, hide=None)`  
  Paint one moment into the light the letters are set from. hide: gets a 1 wherever something stands in front of the ball (v.nearer metres away).

### `air`

Scenes seen from a racing drone over the real Torshavn and the Faroe Islands, for a Score. Places are in metres: x to the east, z to the south, y up, from the middle of the harbour. Times are bars of the song.

- `tint(s, c)`  
  A colour of the song by its number, or as it is.
- `pin(C, e, pos, r, turn=0.0)`  
  Put the mirror ball where a ball of r metres would hang in the drone's picture. Says how far away it is; 0: out of sight.
- `air(s, b0, b1, eye, mood='town', place='town', look=None, bangs=(), ball=None, dots=0.0, lines=None, bend=None, detail=1.0, reflect=True, sea=0.0, far=90000.0, blur=0.5, expo=1.8, over=None, kick=0.045, hero=False, shine=1.0, sign=None, quads=None, slices=None, spec=None, tones=None, lamps=None, **ctl)`  
  One shot of the drone. eye: bar -> drone.Eye. look: bar, frame -> changes of the light. bangs: see drone.Sky, in bars of the song. ball: dict(at=place or bar -> place, r=metres, spin=turns a bar) hangs the mirror ball in the picture. dots: how strongly it throws its lights on the town. over: paints on top of the light. kick: what a bass drum does to the lens. sign: bar, frame -> lamps in the air (see sign.py).
- `own(s, b0, b1, make, **ctl)`  
  A place, seen the way `make` says: bar, frame -> drone.View.
- `paint(s, b0, b1, draw, hero=False, expo=1.6, **ctl)`  
  An effect instead of a place. draw: bar, frame; it paints into the light. hero: the figure stands in front of it.
- `path(s, b0, keys, **o)`  
  keys: bars since b0, place, options (see drone.Drone).
- `orbit(b0, b1, centre, r, y, a0, a1, fov=46.0, roll=0.0, su=0.0, aim=0.0, k=1.0, cy=0.5)`  
  Round and round something. Angles in turns, 0: from the south. r, y, fov: a number or (from, to).
- `skim(s, b0, n=2.0, side=0.0)`  
  Two metres above the water, straight at the red houses, up over their turf roofs, and there is the town.
- `chase(s, b0, keys, gap=42.0, up=9.0, r=13.0, hop=9.0, side=0.0, fov=48.0, bank=0.1, lead=0.0, soft=0.1, most=0.42)`  
  After the mirror ball. keys: bars since b0, places the ball flies through (its lowest height). It bounces on every beat; the drone keeps `gap` metres behind. Gives the lens and the ball for air().
- `salvo(s, b0, b1, every=0.25, where=(0.0, 175.0, -90.0), spread=(170.0, 45.0, 90.0), size=130.0, kinds=('chrys', 'peony', 'ring', 'chrys', 'willow'), seed=0, colours=(0, 3, 1, 4, 2, 5), power=4.6, n=260, rise=False)`  
  A shell on every so many bars, each in its own place.
- `dive(s, b0, n=2.0, top=620.0, turns=1.0, to=(-52, 9.0, 92))`  
  Straight down on the lights of the town, turning like a drill, and out over the water at the last moment.
- `storm(s, b0, b1, a=(-190.0, 135.0, 330.0), z=(30.0, 175.0, -120.0), down=0.24, fov=50.0, every=0.25, size=62.0, near=44.0, ahead=70.0, seed=0, colours=(0, 1, 3, 5, 2, 4), power=3.0, sway=16.0, n=230)`  
  Straight through the fireworks, high over the town. Gives the lens and the shells for air().
- `plunge(b0, b1, at_, top=640.0, end=17.0, turns=1.25, fov=(52.0, 60.0))`  
  Straight down, turning like a drill, on something that hangs over the harbour, until it fills the picture.
- `masts(s, b0, n=2.0)`  
  Between the masts along the long pier.
- `loop(s, b0, n=2.0)`  
  Up the church tower, over on its back, and round.
- `planet(b0, b1, p=(40.0, 60.0, 40.0), turns=0.5, fov=(94.0, 76.0), y=None, su=0.5)`  
  The whole town as a ball.
- `well(b0, b1, p0=(-60.0, 9.0, -14.0), p1=(-60.0, 9.0, -24.0), turns=0.6, fov=(84.0, 92.0), su=0.5)`  
  Looking straight up: the town stands all round the rim, and the sky is the middle.
- `fall(b0, b1, start=(-9000.0, 60000.0, 30000.0), end=(-30.0, 260.0, 60.0), fov=(34.0, 50.0), turn=0.25, tilt=1.0)`  
  Down from space to the harbour, every bit of time the same factor nearer.
- `lake(s, b0, n=2.5)`  
  Low over the lake that seems to hang above the ocean, and over the edge.
- `cliffs(b0, b1)`  
  The lighthouse at the end of the world.
- `peaks(b0, b1)`  
  Tindholmur, five teeth in the sea.

### `flights`

The clips with the drone: the real Torshavn, the islands, and what computers did for show when they had sixteen colours.

- `at(b, *steps)`
- `switched_on(s, b0, b1)`  
  A tube warms up: a line, then the picture.
- `bang(s, bar, power=1.0)`  
  What a drop does to the picture.
- `switched_off(s, b0, b1)`  
  The same tube, going out: the picture falls into a line, the line into a dot, and it is dark.
- `nudge(s, hits, zoom=0.06, chroma=3.0)`  
  Every one of these hits (bars) knocks the picture.
- `closer(s, hits, amount=0.1, fall=0.1)`  
  A factor for the lens: it jumps closer on each of the hits (bars) and lets go again.
- `pumped(eye, f)`
- `crashed(s, b0, b1, blink=4.0, col=(0.55, 1.2, 1.25), size=(0.3, 0.5), **k)`  
  Every letter falls off the picture, and on the empty screen the cursor waits.
- `globe(at_, r, turn=0.0, done=1.0, col=(0.06, 0.95, 0.72), fat=0.32, glow=1.5, ways=12, rings=7, fine=28)`  
  The ball as a computer draws it before it has colours: meridians and parallels, as many of them as are `done` (0 to 1).
- `quay(s, b0, b1, seed=9, kind='fan', power=3.2, every=0.5, way=1, r=25.0, at_=(2.0, 44.0, 70.0), **k)`  
  The whole town is out on the quay, and the ball hangs over the harbour.

### `places`

Places of Torshavn that a word can stand in front of: the lighthouse on Skansin, the cathedral, the red houses of Tinganes. The words stand low in the picture, the place above them. way(b0, b1, (bar, place, where it looks, fov, cy), ...) the lens on a smooth way

- `seat(p, to, fov, cy=0.36, k=0.0, roll=0.0)`
- `sweep(b, turn=1.0, long=230.0, col=WIRES, power=1.0, n=9, open_=0.075)`  
  The light of the lighthouse: two beams, round once a bar.
- `lighthouse(s, b0, b1, t0, wire=True, a=(50.5, 74.0), far=300.0, near=(66.0, 54.0), fov=(12.0, 12.5), **k)`  
  Low over the sea, and there it stands. t0: the bar at which we have arrived.
- `cathedral(s, b0, b1, a=(3.62, 4.0), r=(66.0, 54.0), y=(13.0, 16.0), fov=(17.5, 17.0), aim=4.5, wire=True, cy=0.37, **k)`  
  The white church, with its clock.
- `tinganes(s, b0, b1, eye, hits, wire=True, col=(PK, CY), high=2.4, fall=7.0, rings=True, **k)`  
  The red houses on the point; they jump to the music.
- `way(b0, b1, *keys)`  
  The lens on a smooth way: keys are (bar, place, where it looks, fov, cy).

### `wire`

Flights over the town, half of them in glowing wire, with a wire ball in them: the way the later films see Tórshavn. fly(s, b0, b1, eye, wire=...) one flight; wire says when the coloured town turns into its wire frame show(s, b0, b1, draw) a picture painted by a function of the bar moment, taken one moment of the town, and the light of it as an array canvas, packed, flat, wires, orb to paint on, and to put things of the world on it beats, bars_of, since, dying, notch which hit was the last one, and how long ago

- `arr(v)`
- `beats(b0, b1, step=0.25)`
- `bars_of(b0, b1, *steps)`  
  These sixteenths in every bar from b0 to b1.
- `since(b, hits)`  
  Bars since the last of these hits (9 before the first), and its number.
- `dying(b, hits, fall=8.0)`  
  1 on every one of the hits, dying away. fall: per bar.
- `notch(b, hits, soft=0.035)`  
  How many of the hits have been: a whole number that jumps, but softly.
- `orb(at_, r, turn=0.0, done=1.0, col=WIRES, fat=None, glow=1.6, ways=8, rings=5, fine=28, flat=0.0, rope=False)`  
  The ball in wire (as `globe`), but it may be squeezed where it lands (flat) and hang on nothing.
- `burst(c, r, apart, turn=0.0, n=230, cols=(CY, PK), size=0.075, glow=1.25, seed=3, drop=0.0)`  
  The ball as lamps: together (apart 0) they are the ball, and then they fly. For lamps=.
- `canvas(top=(0, 0, 0), foot=(0, 0, 0))`
- `packed(e)`
- `flat(p, e)`  
  Places in the world on the picture: x, y, distance (below 0: behind the lens), points of the picture to a metre.
- `wires(rows, e, thick=1.6, gain=1.0, most=6.0)`  
  Lines in the world (as for lines=) on a painted picture: they get thinner the farther away they are.
- `worlds(s, b0, b1, wire)`  
  Which of the two worlds one sees at every moment of the scene, and a number for every stretch: a new number is a clean cut.
- `moment(s, b, i, eye, mood='town', place='town', look=None, lines=(), shells=(), lights=(), bend=None, reflect=True, detail=1.0, sea=0.0, lamps=None, spec=None, **more)`  
  What the drone would see at this moment, as `air` makes it.
- `taken(v)`  
  That moment as light, what it is made of, and how far away it is.
- `fly(s, b0, b1, eye, wire=False, mood='town', place='town', look=None, wlook=None, bangs=(), wbangs=(), ball=None, dots=0.0, lines=None, wlines=None, lamps=None, bend=None, spec=None, over=None, wover=None, expo=1.8, wexpo=2.2, kick=0.0, blur=0.5, stark=1.45, top=1.1, shine=0.35, detail=1.0, net=(8, 5), tint=(CY, PK), **ctl)`  
  One shot of the drone in either of the two worlds. wire: bar -> True where one sees what the machine sees (the same view, a clean cut). ball: dict(at=bar -> place, r=bar -> metres, hide=bar -> True, flat=bar -> how flat, spin). lamps: bar, frame -> lamps in the air. spec: bar, frame -> what the houses dance to. wlook, wlines, wbangs, wover: the same for the wire. stark: how much colour there is in the colours (nothing stays grey). The rest as in air.air.
- `show(s, b0, b1, draw, cam=None, ball=None, r=1.0, hide=None, spin_=0.25, expo=1.0, cut=None, **ctl)`  
  An effect that fills the picture, and the ball in it if there is one. draw: bar, frame. cam: bar -> Eye; ball: bar -> place; r: metres (or bar -> metres). cut: bar -> True, False: where it changes there is a clean cut.
- `grown(g)`  
  What the houses have to be told to be g times as high as they are (look key EQ=1). g: 26 numbers, one for every kind of house.
- `stretched(b, hits, much=1.6, fall=9.0, rest=0.25, some=2)`  
  On every hit the houses shoot up and sink back; every other one more than its neighbours (rest: what those do). For spec=, with EQ=1 in the look.
- `ring(b, hits, spot, col=WIRES, power=1.2, speed=420.0, width=9.0, fall=4.0)`  
  A ring of light over town and water, new on every hit. For look=.
- `raining(s, col=(0.02, 0.62, 0.36), head=(0.45, 1.0, 0.7), gain=0.8, speed=22.0, dens=0.6, tail=16.0, cw=12, ch=20, front=False, stop=None, t=None)`  
  For over=: the rain of signs, behind what stands there (or in front of it).
- `s_world(s, b0, b1)`
- `charted(look, name, half=900.0, n=1024, gain=1.0)`  
  The town from straight above, as `chart`, in more than one light.
- `streets(s, green=False)`  
  The lit streets of the town from straight above; green: as the machine sees them, a circuit.
- `s_gates(s, b0, b1, P, r=3.6, first=0, seen=5, mood='town', look=None, wlook=None, lead=0.15, fov=50.0, k=0.75, roll=None, cols=(PK, CY, GO, VI), lw=0.035, bend=None, shells=None, expo=2.2, stark=1.45, warp=None, over=None, spec=None, last=99.0, **ctl)`  
  P: the way (drone.Drone). first: 0 it starts in wire, 1 in colour. warp: bar -> the bar at which one would be there at an even speed; without it, it is the bass that draws us through.

### `wire_fx`

The effects of the clip "inside the machine": every one paints a single clear thing as light. Written for this clip alone.

- `k_dye(a, m, z, cam, pal, scale, t, gain, sky, ring, ringw, ox, oz)`  
  What is drawn in wire keeps its lines, and a plasma that flows over the town gives them their colours. ring: only as far as this from (ox, oz); below 0: everywhere.
- `k_room(a, m, cam, X, Yt, Zb, Zf, cell, lw, line, wall, ground, ball, r, shade, dots, turn, cols, fall, roll)`  
  Inside a box: x -X..X, y 0..Yt, z -Zb..Zf, ruled in squares. ball: its place; r: how large (its shadow lies on the wall and the floor); dots: how strongly it throws its lights about.
- `k_globe(a, m, tex, cx, cy, R, M, metres, gain, amb, rim, halo, sea, mat, pr, pw, pa)`  
  A map (from straight above) drawn on a ball. R: its radius in widths of the picture; the larger, the flatter. metres: how many points of the map go into one width of the picture where the ball is nearest. pr, pw, pa: a wave of light that runs over it: how far (points of the map), how wide, how strong.
- `k_torus(a, m, cam, R, r, na, nb, lw, pal, shift, t0, gain, fill, fall, pulse, pw)`  
  From the inside of a tube that runs in a ring (R: the ring, r: the tube): na rings round it, nb lines along it. pulse: where (turns of the ring) a wave of light is; pw: its width.
- `k_houses(a, m, scroll, wide, y0, amp, wave, phase, amp2, wave2, phase2, hop, cols, lamps, glow, beat, lit, mirror, water)`  
  The houses of the town ride a wave from the right to the left, as letters once did: every column of the picture has its own height. mirror: they stand over water that starts at this height (1: none).
- `k_wheel(a, m, cx, cy, R, n, turn, tall, cols, lamps, glow, beat, lit, hop, earth, line)`  
  The town as a little round world of its own: n houses all round it, and every one of them jumps in its turn.
- `k_dots(a, m, q, add, mat)`  
  Soft round lamps: x, y, radius (points of the picture), r, g, b. add: 1 light on light, 0 the later ones cover the earlier ones.
- `k_lines(a, m, q, mat)`  
  Lines of light: x0, y0, x1, y1, width, r, g, b (points of the picture). The brighter one wins where two cross.
- `k_rays(a, m, cx, cy, turn, n, cols, dark, pulse)`  
  Broad rays that turn round a point, black between them, with light running outwards along them.
- `k_hoops(a, m, cx, cy, n, step_, t, turn, inward, cols, lamps, glow, beat, lit, far, hop)`  
  A tunnel whose walls are the town: ring behind ring of houses, every ring `step_` times as large as the one behind it. t: how many rings have gone by. inward: the houses stand on the wall with their roofs to the middle.
- `k_rain(a, m, t, col, head, gain, speed, cw, ch, dens, tail, over, stop)`  
  Rain of signs. over: 0 only where nothing is, 1 also in front of things (they get darker behind it). stop: 0..1, how many columns have run dry.
- `k_gates(a, m, z, a2, m2, cam, G, C, base, t0, lw, glow)`  
  Two worlds in one picture. G: gates of light, each x y z (middle), nx ny nz (the way through), radius. Whoever looks through a gate sees the other world: every gate the ray goes through before it meets something turns the one into the other. C: their colours.
- `k_meter(a, m, wide, foot, lev, tall, line, lw, cols, lamps, glow, fill, beat, mirror, water, phase, skin, slide, bright)`  
  A row of houses as an equaliser: lev: how many of its floors every house has lit (it stretches with them). skin: 0 only its lines, 1 painted. foot, mirror: heights in the picture (0..1); wide: points of the picture for one house.
- `k_vivid(a, sat, cool, top)`  
  No grey: colours get stronger, what has none gets `cool`, and what is too bright keeps its colour. top: how bright a point may be.
- `k_scan(a, m, a2, m2, y0, slope, col, w, glow, flip)`  
  A sheet of light goes through the picture; above it one sees one world, below it the other. y0: where it is in the middle (points), slope: how much it is tilted. flip: 1 the other way round.
- `k_disc(a, m, cx, cy, R, ground, cols, n, turn)`  
  A round plate with rays on it, over what is there.
- `k_mono(a, m, col, gain)`  
  The same picture as the machine sees it: only its edges, in one colour.

## Effects from the days of the Amiga

### `demo`

Effects from the days of the Amiga and of the first ASCII demos. Every one paints a single clear thing as light; the letters come from the same press as everything else.

- `vivid(s, n=6)`  
  The colours of the song that are colours: white turns into grey as soon as it is dark.
- `clear(top=BLACK, foot=BLACK)`
- `pal(cols)`
- `spin(a, b, c=0.0)`  
  Turned about the upright, tipped, rolled.
- `rain(t, col=(0.02, 0.5, 0.3), gain=0.7, speed=26.0, dens=0.75)`
- `donut(R, cols, x=0.5, y=0.5, size=0.3, fat=0.46, ph=0.0, seg=8.0, ring=2.0, gain=1.15, amb=0.1)`
- `tunnel(t, cols, at=(0.5, 0.5), turn=0.0, seg=16, ring=4.0, square=False, dark=0.16, gain=1.3, bend=(0.0, 0.0))`
- `plasma(t, cols, scale=5.0, cyc=0.0, steps=0.0, gain=1.0)`
- `fractal(at, span, cols, rot=0.0, most=220, shift=0.0, bands=0.045, gain=1.15, julia=None)`
- `coppers(rows, tilt=0.0, alpha=1.0)`
- `bars(t, cols, y=0.5, amp=0.36, n=None, half=0.03, gap=0.42, shine=0.6)`
- `roto(tex, ang, zoom, at=(0.5, 0.5), gain=1.0, bend=0.0, t=0.0)`
- `box(tex, R, x=0.5, y=0.5, size=0.27, gain=1.0, edge=WHITE, ew=0.05)`
- `screen(v, expo=1.0, typ=None)`  
  A view of the drone as a picture, to be put on something else.
- `chart(look, half=900.0, n=1024)`  
  The town from straight above as one big square picture.
- `dough(s, b0, b1, back='rain', size=(0.27, 0.27), y=0.47, turns=1.0, **k)`  
  The spinning doughnut every ASCII artist starts with, as big as the screen.
- `pipe(s, b0, b1, square=False, hero=True, speed=5.0, seg=16, **k)`  
  Down a chequered pipe, faster on every beat.
- `map_roto(s, b0, b1, zoom=(1.6, 0.75), turns=0.4, live=None, **k)`  
  The town from above, turned and zoomed, for ever.
- `tower(s, b0, b1, half=0.23, **k)`  
  A tower of the town's own houses, wrung on every beat.
- `flames(s, b0, b1, h=(0.5, 0.72), hero=True, cols=None, glow=(2.0, 2.6), **k)`  
  The fire every text screen has burned at some time.
- `deep(s, b0, b1, spot='seahorse', span=(2.6, 2e-05), turns=0.5, most=420, **k)`  
  Into the Mandelbrot set, twice as deep on every beat or so.
- `cube(s, b0, b1, live, size=(0.27, 0.31), back='rain', turns=1.0, **k)`  
  The flight goes on, on every side of a spinning cube. live: bar, frame -> drone.View
- `waves(s, b0, b1, hero=True, scale=5.0, gain=0.62, **k)`  
  Plasma, the oldest of them all, with the ball in front.
- `moire(s, b0, b1, hero=False, **k)`  
  Two sets of rings that lie over one another.

## Words

### `say`

Words over a film. A big word is made of the same signs as everything else in the picture, and every one of its signs can leave: they rain down and pile up to the word, are sucked into a point, burst out of it, hang in the air when the music holds its breath, and are blown away by the wind. While it stands the word flashes with the drums. The small lines stand there as on a terminal. Switched on by XMAS_SAY (a: the words and the signature, b: with the evening's details, loop: the round for a post).

- `ss(a, b, x)`
- `E_(x, p=3.0)`
- `beats(b0, b1, step=0.25)`
- `small()`  
  Every character at 6 x 10 dots, and which of them may be used at an edge.
- `shape(text, font, cols, rows)`  
  The word as an array of 10 rows x 6 dots a letter cell, stretched to so many cells.
- **class `Big`** One word at one size, set in the middle of the page: which cells it takes, which character stands there, how far away it reaches as a dark rim, and its side.
  - `__init__(self, im, mid, fill, deep=2)`
- **class `Dust`** The signs of a word, each with a will of its own.
  - `__init__(self, big, seed=1)`
- `worn(g, age)`  
  What is left of a sign after a while in the wind: 0 as it was, 1 a speck.
- `strew(page, x, y, g, col, light, trail=None)`  
  Signs at any place, on the grid of the page. trail: how far each has come since the last picture, for a tail.
- `rain(d, u, T)`  
  It rains signs, and they pile up to the word from the foot to the top.
- `burst(d, u, T)`  
  Out of one point.
- `blown_in(d, u, T)`  
  The wind brings it, from the left.
- `whirl(d, u, T)`  
  A storm of signs that winds itself up to the word.
- `risen(d, u, T)`  
  Out of the water: it wells up, drips and stands.
- `sucked(d, v, T)`  
  Into one point.
- `wind(d, v, T)`  
  The wind takes it, sign by sign: first the edge that lies in it, then the rest, up and away to the right.
- `blast(d, v, T)`  
  Apart, in all directions, and down.
- `melted(d, v, T)`  
  It turns liquid and runs down.
- `hang(d, v, T)`  
  The music holds its breath: the signs float apart and wait.
- **class `Word`** text: what it says; b0, b1: from when to when it stands (bars); come, go: (how, how long before or after); hits: it flashes on each; cols, rows, mid: its size and its height on the page, in letter cells. after: the word whose hanging signs this one is made of.
  - `__init__(self, text, b0, b1, hits, colours, cols, rows, mid, fill, come=None, go=None, after=None, font='LilitaOne-Regular.ttf', dim=0.42, low=0.3, fall=5.0, first=0.24, punch=0.05, deep=2, sparks=0, seed=1, water=None)`
  - `hue(self, b)`
  - `darken(self, page, much, rim=None)`
  - `put(self, b, page)`
  - `fly(self, b, page, way, u, du)`
  - `sway(self, y, b)`  
    How far the water pushes a row of the mirror image aside.
  - `wet(self, b, page, x, y, col, light, k=0.36)`  
    The signs in the air, seen in the water.
  - `stand(self, b, page)`
- **class `Line`** A line as on a terminal: typed out from b0 on, with a dark field behind it (back: how much of the picture is left there). size: height of the type in dots; y: its base line. x: left edge (or None: in the middle; below 0: from the right). away: (when, how long): the wind takes it.
  - `__init__(self, text, b0, size, y, colour=(235, 255, 246), speed=70.0, x=None, b1=1000000000.0, back=0.16, mark=True, away=None, light=1.0)`
  - `put(self, b, out)`
- `paste(out, x, y, a, col, light=1.0)`
- **class `Panel`** A dark window with a frame of line characters; it opens from the middle when it comes, and closes to a line when it goes.
  - `__init__(self, x0, y0, cols, rows, b0, colour, b1=1000000000.0, back=0.07)`
  - `put(self, b, out)`
- **class `Say`** 
  - `__init__(self, words, lines, dims=())`
  - `cells(self, b, glyph, ink, paper, lum)`
  - `pixels(self, b, out)`
- `word(name, b0, b1, hits, colours=(MINT,), mid=63, **k)`  
  mid: where it stands; the place it belongs to is seen above it.
- `signature(b0, y=1640, b1=1000000000.0, **k)`  
  Who made the picture: small, in the corner, like the name on a painting.
- `evening(b0, step, top=1040, away=None)`  
  The details of the evening, one after the other on the beat; then they stay to be read.
- `make(name, s)`

### `jola`

jola.py: our own graffiti alphabet. Every letter is written with a broad slanted marker (the nib), so strokes run from thick to thin and end in a cut; arrows grow out of some of them. No font file. lay(text, h, x, y) -> list of letters: polygons and centre lines in pixels; h: height of a capital, x: middle (or left/right), y: base line masks(L, W, H, ...) -> dict of pictures (H x W): fill, line, block, who, edge, shine, wide (floats 0..1; edge: pixels in from the rim; who: number of the letter) Letters may be moved singly: masks(L, move=lambda i, l: (dx, dy, turn, sx, sy, shear)) turns them round their own middle. paint(out, m, ...) -> a finished piece on a picture out (3 x H x W, uint8, G B R as in the engine; order="rgb" for plain RGB)

- `shape(ch, wt=1.0)`  
  (width, convex pieces, centre lines) of a letter, 100 high. wt: weight of the pen.
- `lay(text, h, x=540.0, y=400.0, gap=2.0, wild=1.0, seed=3, space=30.0, fit=None, align='m', ends=1.1, lean=-0.06, weight=1.0)`  
  Letters of a line of text. gap: distance in hundredths of h (below 0: they overlap). wild: how much they dance. fit: greatest width in pixels. ends: how much bigger the first and the last letter are. weight: of the pen (.8 for long names).
- `masks(L, W=1080, H=1920, y0=0, line=0.075, block=(-0.16, 0.2), wide=0.06, move=None, drips=0.0, seed=1, write=None)`  
  All layers of a piece. H: height of the window, which begins at y0. line/block/wide: outline, 3D block, outer rim in parts of the letter height. drips: 0..1, how far paint has run down. write: lambda i, l: 0..1, how much of the letter is written yet (stroke after stroke).
- `paint(out, m, top=(255, 120, 255), bottom=(110, 60, 255), line=(8, 2, 14), block=(96, 20, 160), block2=None, wide=(255, 255, 255), tex=0.34, light=1.0, back=1.0, span=None, order='gbr', signs='JOLABS26#%@&$XKW')`  
  The whole piece onto out (3 x H x W, uint8). Colours in RGB. span: (y of top colour, y of bottom colour). tex: how strongly the characters show in the paint. back: strength of the outer rim.

### `type`

Two effects that happen to the letters themselves, after the picture has been set in type. Shed: every letter lets go of the page, falls, piles up, dances to the drums and jumps home. Inside: the lens dives into one letter, which is built from tiny trees, and into one of those, for ever.

- `loosen(glyph, ink, floor, seed=0, zoom=2, tall=400.0, goal=None)`  
  Take the letters off the page and give each one a place in the heap. goal: the page they get up as, if it is another one. Returns old home (x, y), new home, rest, character before and after, colour before and after, four random numbers, height in the heap (0 bottom, 1 top).
- `cutouts(k=3, pad=9)`  
  Every character with room around it, and the soft shadow it throws on whatever lies behind.
- `shed(home, goal, rest, char, char1, col, col1, rnd, high, t, back, hits, hop, leap, cut, zoom, k, out)`  
  t: beats since they let go; back: 0 loose, 1 home again. hits: beats at which the drums hit, how high the heap hops, and how far the letters leap towards home.
- `halve(src, dst)`
- `pyramid(pic)`  
  The picture at every half size down to 1/64.
- `inside(flat, at, dims, glyph, ink, paper, atlas, z, tx, ty, tile, roll, light, focus, night, out)`  
  z runs 0 to 1: the whole page, one letter, one of the tiny pages it is made of, which is the whole page again.

### `glyphs`

Character images, density ramps and the outline-to-character table.

- `atlas(k=1)`  
  Every character as an image, at k times the normal size.
- `index(ch)`
- `tile(ch, nx=16, ny=15)`  
  Where to dive into a letter: the inked spot, on a grid of nx x ny, nearest its middle.
- `ramps(levels=20)`
- `shape_lut()`  
  Best character for each of the 32768 on/off patterns of a 3 x 5 cell.
- `coverage()`  
  How much of each of the 3 x 5 parts of its cell every character inks.
- `words(s)`

## Shapes and colours

### `shapes`

The tree as a cloud of lit points, and everything it can turn into. Every shape holds the same number of points in a matching order, so point i of the tree has a sensible partner in the heart or the bell.

- `unit(v)`
- `tier_table()`
- `envelope(y)`  
  Outer radius of the foliage at height y.
- `tree(rng, pal, n_needles=23000, per=5)`
- `star(rng, m, centre, R, col, depth=0.33)`  
  Five-pointed star with ridged faces.
- `box(rng, m, half, c1, c2, ribbon=0.16)`
- `bulbs(rng, count, turns=9.5, phase=0.0, hand=1)`
- `balls(rng, count)`
- `heart(rng, m, col=(1.0, 0.12, 0.38), col2=(1.0, 0.55, 0.75), size=0.98, y=1.18)`
- `revolve(rng, m, prof, col, y=0.0)`  
  Surface of revolution from a polyline of (radius, height).
- `bell(rng, m, col=(1.0, 0.72, 0.22), dark=(0.75, 0.42, 0.1), y=0.25, s=1.0)`
- `gift(rng, m, c1=(0.86, 0.08, 0.12), c2=(1.0, 0.8, 0.3), s=0.8, y=0.0)`
- `santa_hat(rng, m, y=0.05)`
- `vinyl(rng, m, label=(0.95, 0.16, 0.14), y=1.18, R=1.12)`
- `speaker(rng, m, y=1.18, R=1.08, col=(0.95, 0.55, 0.16))`  
  A subwoofer facing the camera. The pump vector drives the cone.
- `snowflake(rng, m, y=1.18, R=1.18, col=(0.8, 0.93, 1.0))`
- `blobs(rng, m, parts, whole=())`  
  Skin of a pile of ellipsoids. parts: centre, radii, tag, share of points. Parts tagged in `whole` are kept even where others cover them.
- `tube(rng, m, path, r)`  
  A round tube along a polyline. Returns points, normals, distance along it, angle around it.
- `speckle(rng, m, lo=0.88, hi=1.1)`
- `santa(rng, m, y=1.1, cool=True)`  
  Father Christmas in shades, unless he is not cool. The pump vector is a belly laugh.
- `snowman(rng, m, y=1.13, hat=(0.085, 0.085, 0.13), ribbon=RED)`  
  Carrot, coal, scarf, top hat. The pump vector throws his arms up and his hat off.
- `puddle(rng, m, hat=(0.1, 0.1, 0.16), ribbon=RED)`  
  What is left of a snowman: his hat, a carrot, some coal, two sticks and a scarf.
- `lerp_(a, b, t)`
- `gingerbread(rng, m, y=1.16)`  
  Iced and buttoned. The pump vector dances: one arm up, one down, a kick.
- `candycane(rng, m, y=1.15, c2=RED, c3=GREEN)`
- `wreath(rng, m, needle, y=1.15, R=0.8, r=0.25, balls=(RED, GOLD, WHITE), bow=RED)`  
  Pine, baubles and a big red bow.
- `ribbon(rng, m, col=RED)`  
  A tied bow: two loops, two tails, a knot. About one unit wide, centred on the knot.
- `bigstar(rng, m, y=1.15, R=1.18, col=GOLD)`
- `candles(rng, m, needle, wax=RED, y=0.3)`  
  Four Advent candles in a bed of pine. Flames are drawn on top, so they can be lit one by one.
- `sleigh(rng, m, y=0.95, red=(0.92, 0.06, 0.08))`  
  Father Christmas's sleigh, side on, loaded. It moves like something being pulled.
- `bauble(rng, m, c1, c2, y=1.12, R=0.98)`
- `bare(rng, m, star_col=(1.0, 0.9, 0.3))`  
  The tree caught without its needles: sorry branches, knobbly knees, polka-dot shorts, and two arms trying to cover them.
- `soften(z, times=2)`  
  A small blur.
- `dotted(text)`  
  Which letter of a word has a dot that can be taken off: the first j, or the first i. -1: none.
- `lettering(rng, m, lines, font, deep=0.075, track=0.0, dots=False)`  
  Words as round, solid letters, one line under another. lines: (text, width, height of its middle, colour at the foot, colour at the head). The fifth array says when each point is written (line number + how far along the line) and which letter it is in. dots: sort the points by the letter's own shape, and count the dot of a j (or i) in the last line as one letter more.
- `pen_path(words, step=0.01)`  
  Where the tip of the pen is while it writes: rows of (when, x, y), read off the letters themselves.
- `arrange(P, flat=False)`  
  Order points by height slice, then around the axis.
- `chunk_ids(n)`
- `taller(p, kind=None)`  
  Stretch the tree upwards; the star and the presents keep their shape.
- **class `Bank`** All shapes of one show, in matching order, as float32 arrays.
  - `__init__(self, pal, extra, seed=7, n_bulbs=360, n_balls=60)`

### `props`

What New Year's Eve is made of, as clouds of points in the same matching order as everything else.

- **class `Orb`** The mirror ball: 21 rows of flat mirrors in seven belts, with a fire inside that shows when the belts part.
  - `body(cls, rng, pal, gap=0.0093)`
  - `lamps(cls, rng, count)`  
    Little lights set between the mirrors, evenly all over.
  - `moons(cls, rng, count)`
  - `level(cls, p)`
- `bottle(rng, m, glass=(0.03, 0.24, 0.1), foil=GOLD, label=IVORY, mark=(0.62, 0.06, 0.12))`
- `dial(rng, m, face=(0.012, 0.016, 0.055), mark=IVORY, rim=GOLD, R=0.99)`  
  A great clock: light on a dark face, bars for the hours, no numbers. The hands are drawn on top.
- `flutes(rng, m, wine=(1.0, 0.66, 0.16), glass=(0.42, 0.52, 0.66), lean=0.2)`  
  Two glasses meeting.
- `rocket(rng, m, body=(0.9, 0.06, 0.16), band=GOLD, tip=(0.1, 0.55, 1.0))`  
  The kind you stand in a bottle.
- `party_hat(rng, m, c1=(0.98, 0.1, 0.5), c2=(0.1, 0.8, 1.0), dot=GOLD)`
- **class `Tower`** A tower of champagne glasses, five storeys, on a golden tray. Every glass has its own light in the wine.
  - `glasses(cls)`  
    Where the outer glasses stand: x, y of the foot, z, storey.
  - `body(cls, rng, pal, each=2500)`
  - `lamps(cls, rng, count)`  
    In the wine: four lights a glass, and what is left over along the edge of the tray.
  - `moons(cls, rng, count)`  
    Bubbles.
  - `level(cls, p)`
- **class `Crystal`** A ball of 320 lit crystal triangles in a dark frame, the kind that comes down a mast at midnight.
  - `faces(cls, f=4)`
  - `body(cls, rng, pal, each=330)`
  - `lamps(cls, rng, count)`  
    One behind every pane; the rest sit in the joints.
- `star(rng, m, R=1.12, col=GOLD, back=(0.95, 0.28, 0.55))`  
  A five-pointed star of folded foil.

### `figs`

Nine hundred mirrors that hang in the air in one figure after another, and do what the drums do.

- `still(name, n=N)`
- **class `Still`** 
  - `__init__(self, name, n=N)`
  - `at(self, b, i, s)`
- **class `Rubik`** The cube everybody knows. On every hit (bars) one of its slices snaps a quarter turn on; apart: how far its small cubes fly from each other on the snares.
  - `__init__(self, hits, n=N, seed=0, took=0.085, edge=0.84, apart=0.0, solve=False)`
  - `at(self, b, i, s)`
- **class `Tesseract`** A cube in four dimensions, turning through itself.
  - `__init__(self, n=N, speed=1.1)`
  - `at(self, b, i, s)`
  - `start(self, s, push)`
- **class `Speaker`** A loudspeaker as big as a house. The cone moves with the sub, and every kick throws it at us.
  - `__init__(self, n=N, r=1.32)`
  - `out(self, i, s)`
  - `at(self, b, i, s)`
  - `lit(self, b, i, s)`
- `waves(s, r=1.32, colour=GOLD, fast=5.6, n=46)`  
  Rings that a loudspeaker throws at us, one on every kick.
- **class `Equaliser`** Columns of lamps in a ring, as high as the music is loud there, and the ball in the middle of them.
  - `__init__(self, columns=36, high=18, r=1.4, ball=0.5, n=N)`
  - `at(self, b, i, s)`
  - `lit(self, b, i, s)`
- **class `Build`** A cube in eight pieces; on every hit (bars) the next one slams into its place, and the others feel it.
  - `__init__(self, hits, n=N, edge=0.86, far=2.3, k=6)`
  - `at(self, b, i, s)`
  - `lit(self, b, i, s)`
- `show(s, b0, b1, plan, beats=0.5, size=0.032, spin=0.9, tilt=0.42, react=0.22, bright=1.0, big=1.0, grow=0.0, solid=0.0, at_=(0.0, OY, 0.0), dye=((MINT, ICE),), wild=0.6, look=None, more=None)`  
  plan: (bar, figure) one after another; each of them is complete exactly on its bar. A figure is a name of still(), or something with at(). dye: the two colours of every figure, in turn. look: (bar, i) -> how it is turned, round and up; else it spins by itself. more: (bar, i) -> further lights.
- `tunnel(s, b0, b1, rings=30, speed=5.2, r=1.24, gap=0.56, size=0.06, bright=1.9, dye=(ICE, VIOLET))`  
  Through rings of mirrors, fast; the way bends, every kick runs down it as a wave, every snare changes its colours and which way it turns.
- `sea(s, b0, b1, rows=30, wide=5.6, deep=7.5, high=1.5, size=0.04, low=-1.05, bright=1.0, pace=9.0, dye=(ICE, PINK))`  
  The music as a sea: every row of mirrors is what the song sounded like a moment ago, and rolls away from us; a kick lifts all of the first one.

### `gags`

Comedy: a face for the tree, LED rave shades, photographers and the photographs they take.

- `decal(tex, x0, y0, z0, turn, roll, w, h, curve, bias, ox, oz, C, cam, zb, rgb, mat, m)`  
  A little picture hung in front of the tree, always turned to the camera. tex rows: r, g, b, opacity.
- `twinkle(x, y, L, e, r, g, b, d, zb, rgb, mat)`  
  A flashgun going off somewhere: a hard little star. d: how far away, 0 for in front of everything.
- `place(P, N, when, mid, L, oP, oN)`  
  Move every letter on its own. L rows: across, up, roll, size.
- `card(pic, x, y, a, s, white, out)`  
  Lay a photograph on the picture, with a soft shadow. white: how far it still is from developed.
- `eye(gx=0.0, gy=0.0, pupil=0.44, lid=0.0, low=0.0, skin=1.0)`  
  One googly eye. gx, gy: where it looks, -1..1, right and down. lid, low: how far the lids are closed.
- `mouth(kind, a=1.0, t=0.0)`  
  kind: grin, flat, oh, wobble, sing, tongue, smirk. a: how open; t: time.
- `blush()`
- `shades(face='eyes', t=0.0, gx=0.0, gy=0.0, spec=None, rim=(1.35, 1.3, 1.45))`  
  LED rave glasses. face: eyes, wide, eq, swirl, flash, off, or one of the ICONS; t: beats.

### `looks`

The colours of a film: its light, its sky, what the tree or the ball is made of, and which other shapes it can turn into. Every function here is one look; film.json says which one a film uses ("look"). A design can also bring its own: a function of the same kind in its own code.

- `santadan()`
- `lastchristmas()`
- `rocking()`
- `sleighbells()`
- `guvlangsyne()`  
  Christmas Eve by candlelight: deep green, gold, crimson, ivory.
- `tubes()`  
  The same song with the lights of a warehouse: acid green, hot pink, cyan, under a deep green tree.
- `nordlys()`  
  The same winter under northern lights: a dark teal tree, frost, gold, and lights in green, violet and rose.
- `diner()`  
  The same record in a 1950s diner: cherry red, turquoise, cream and pink, a checkered floor.
- `midnight()`  
  Navy, gold and champagne with a shot of magenta: the ball over the city.
- `gold()`  
  Black, gold and emerald, a hotel ballroom of the twenties with the roof off: a tower of champagne glasses.
- `neon()`  
  Violet night, cyan and hot pink: a crystal ball of light over a town that never sleeps.
- `prism()`  
  Black and silver, and every colour there is as soon as light goes through it.
- `spectrum()`  
  The same black, but nothing in it is silver: a clock with a rainbow for a rim, golden wheels, a town of violet walls and warm windows.
- `rose()`  
  Black, gold and rosé, with ice in it: the best party in town.
- `cyber()`  
  Black, electric cyan and hot pink, straight out of the machine.
- `nordic()`  
  Deep blue and violet under the northern lights, warm windows, gold and ice.
- `machine()`  
  Black and the green of an old tube; and when the colours come on, every one of them is a colour.
- `dream()`  
  Deep violet night, and only colours that stay colours in the dark.

### `night`

The night behind everything: fairy lights far out of focus over a soft glow. One colour per character.

- `far_lights(count=620, seed=21)`  
  Evenly spread over a wide shell round the scene. Rows: x, y, z, radius, colour, phase, brightness, which drum it follows.
- `bokeh(F, cols, glow, C, cam, out)`  
  The glow first, a little brighter towards the horizon, then every light as a soft disc with a brighter rim.
- `behind(skyc, tmp, hide, veil, zb, rgb, mat)`  
  Hang the night behind what has been drawn. It keeps clear of the tree, so that the dark between the boughs stays dark. veil below 1: what stands there is only a shadow, and the shadow is fading.

## The machine underneath

### `show`

Loads everything one film needs: shapes, the analysis of the song, colours. Slow parts are worked out once and kept in cache/.

- `bank(look, words=None)`  
  The point clouds of a film; made again whenever the shapes or colours change. words: letters that belong to the shapes (shapes.lettering with its settings).
- `stage(look, words=None)`
- `track(name)`  
  The analysed song: levels, spectrum. This is made from your own file of the song, once (about a minute).
- `clock(song, bars, look, fps=60)`  
  Only the score of a film: its time, its drums and how loud everything is. For films that paint their pictures themselves (module.picture(bar)).
- **class `Clip`** One film, ready to draw any picture of it. song, bars: which stretch of which song scenes: the function that writes the choreography look: a function like those in looks.py, or its name there words: see bank() version: some scenes ask for it ("solo", "rave" or "trip") fps: moments of the world in a second; shot() makes one picture of two of them
  - `__init__(self, song, bars, scenes=None, look='midnight', words=None, version='', fps=60)`
  - `draw(self, j, half=False)`  
    One frame; if letters are loose in it, they come from the picture just before they let go.
  - `run_up(self, i, warm, pairs=False)`
  - `loosen(self, i)`  
    Keep the page that frame i's loose letters fell from, set in type twice the size. Always reached the same way, so clips drawn in pieces agree on where every letter lies.
  - `page(self, i, zoom=2)`  
    Set frame i in letters twice the size.
  - `frame(self, i, warm=24)`  
    Frame i as planar G, B, R. Jumping in runs a few frames first so trails and tones settle.
  - `shot(self, k, warm=24)`  
    Picture k of a film with 30 a second: the light of two moments, set in type once.

### `songs`

The songs: how fast each one is, and on which sixteenth its drums hit. Bars count from the start of the recording, and the first beat of bar 0 is at 0.00 seconds of the file. A song that is new here needs its tempo in engine/films.py (BPM; tools/newsong.py finds it, and cuts the file so that bar 0 is at its beginning) and a function here that lays its drums onto the grid.

- `santadan_drums(s)`
- `lastchristmas_drums(s)`
- `rocking_drums(s)`
- `sleighbells_drums(s)`
- `guvlangsyne_drums(s)`
- `bareup_drums(s)`
- `computer_drums(s)`
- `comedown_drums(s)`
- `score(song, bars, track, bank, look, version='', fps=60, scenes=None)`  
  The clock of a film from bar bars[0] to bar bars[1], and in it everything that happens. scenes(s) writes the choreography. If its file has PUNCH = {its name: settings of punch.drive}, the drums push the camera that hard; DIM = {its name: [(bar, bar, how much light is left)]} darkens stretches that would flicker.

### `ears`

What the music really does at every moment. The songs were taken apart into voice, synths, bass and drums; this is what each of them does. e = ears(s) e.voice e.lead e.bass e.drums e.low e.mid e.high loudness 0..1 for every moment i of the score (low, mid, high: the drums' own bands) e("bass", b) the same at bar b, for flights and places that are functions of the bar e.tone("voice", b) the pitch at bar b as a MIDI number (0: none). Only for "computer", and only a few seconds of it: what the films use e.glide("lead", b0, b1) -> f(b): the pitch between those bars from 0 (lowest) to 1 (highest), without gaps: for sirens e.hits("bass", b0, b1) the bars on which something starts: voice, lead, bass, low (kick), mid (clap), high e.sung the bars on which a syllable is sung, by hand, exact

- **class `Ears`** 
  - `__init__(self, s)`
  - `tone(self, what, b)`
  - `glide(self, what, b0, b1, soft=3)`
  - `hits(self, what, b0, b1, least=0.0)`
- `ears(s)`

### `analysis`

Listen to a track: tempo, beat grid, kicks, snares, sections and drops. Everything is computed ahead of the render, so the picture can start sucking itself inwards before a drop and blow up on the exact frame the bass lands.

- `decode(path)`
- `stft_mag(x, n)`  
  Magnitudes at AR frames per second, window centred on the frame time.
- `band(mag, n, lo, hi)`
- `smooth(x, seconds, rate)`
- `norm(x, lo=5, hi=98)`
- `flux(env, lag=3)`  
  Rise of the log envelope, half-wave rectified.
- `peaks(x, thresh, gap)`
- **class `Track`** 
  - `beatpos(self, t)`
  - `time(self, beat)`
  - `at(self, name, t)`
  - `report(self)`
- `analyse(path, bpm=None, bpm_range=(160, 184), drops=None)`

### `stage`

Turns one row of controls into one finished picture.

- `light_string(P, C, cols, spec, rnd, out)`  
  Brightness of every bulb for the current pattern.
- `ground_texture(n=256)`  
  Tiling noise: soft drifts, frost cracks, single-sample hash.
- **class `Look`** Colours and world of one song.
  - `__init__(self, **k)`
- **class `Stage`** 
  - `__init__(self, look, bank, words, sky_style, floor_style)`
  - `camera(self, C)`
  - `swell(self, C)`  
    One over how brightly the tree is lit just now: what every bough does together, a drum hit, is not shimmer.
  - `spell(self, letters)`  
    The words with every letter moved on its own.
  - `body(self, C, TR, TDX, TDY, TROT, letters=None)`
  - `put(self, C, cam, ox, oz, step, gain)`
  - `drown(self, C, cam, strokes=None, lamps=None)`  
    What hangs over the water, upside down, for the water to show.
  - `tunnel(self, C, cam)`  
    Endless wreaths, with baubles hanging in the way. On New Year's Eve: mirrors, clockwork, rings of light.
  - `render(self, C, tiers, rings, ripples, spec, strokes=None, copies=None, alt=None, light=None, flames=None, shed=None, inside=None, pen=None, decals=(), bulbs=None, snap=None, pops=None, letters=None, photos=(), rays=None, stars=None, lamps=None, works=None, guns=None, foam=None, corks=None, fizz=None, world=None, half=False)`  
    copies: rows of (x, z, step, gain, set); alt: a second set of controls for set 1. light: (segments, colours, widths) of lasers and spotlights. flames: (positions, brightness). shed: (letters, beats since they let go, return, hits, hops, leaps); inside: (depth, letter, roll, light, spotlight on the letter). pen: (x, y, brightness). decals: little pictures hung in space (see gags.decal). bulbs: flashguns lighting the scene (x, y, z, power), seen from the camera. snap: the cameras in the crowd; pops: flashes far out in the dark (x, y, size, power). letters: every letter of the words moved on its own. photos: (picture, x, y, angle, size, white). rays: northern lights (light.curtain); stars: light.sparkle; lamps: the bulbs of a sign (light.globes). works: shells in the sky (newyear.fireworks); guns: confetti cannons; foam: bottles that have been opened; fizz: we are in the glass. world: (name of the moment, function that makes the drone.View): the real town, or an effect, in place of the city. half: only collect the light, for the next picture to add to its own (30 pictures a second from 60 moments).
  - `photo(self, zoom, cols, rows, foot, tint=None)`  
    The page that was just set, cut out as a photograph: cream card all round, wide at the foot. In characters, too. tint: print it as pop art, on this colour with darker dots.
  - `letters(self, floor, seed, goal=None)`  
    The letters of the picture that was just set, ready to fall, and to get up again as `goal` if there is one.
- `cut(a, b)`  
  Does the picture jump between these two moments?
- `leap(p, q)`  
  A step in a distance; flying through the trunk takes it past zero, where only its size counts.
- `neutral()`

### `ctl`

Names for the per-frame control vector the choreography writes and the renderer reads.


### `kernels`

The inner loops: move the points, light them, bend the picture, pick the characters.

- `splat(n, step, P, N, Col, vis, kind, size, rnd, near, nearw, LC, C, cam, ox, oz, gain, look, heat, lamps, cols, glow, zb, rgb, mat)`  
  look: rows are key colour, ambient colour, rim colour, light direction, scan colour.
- `glass_balls(P, R, col, vis, C, cam, ox, oz, look, heat, zb, rgb, mat)`  
  Glossy baubles, drawn as true spheres so they can fly past the lens.
- `glow_lights(P, vis, LC, C, cam, ox, oz, zb, rgb, mat)`  
  Bulbs: a hot core plus light spilling over whatever is around it.
- `flames(P, lit, C, cam, zb, rgb, mat)`  
  Candle flames: teardrops of light that lean and flicker. lit: 0 out, 1 burning, more flares up.
- `strokes(seg, col, width, C, cam, zb, rgb, mat, m)`  
  Thin lit lines in space: birds, reins, beams.
- `wreaths(C, cam, needle, tinsel, lights, flare, heat, zb, rgb, mat)`  
  Inside an endless line of wreaths, lit bulbs streaming past the lens.
- `beams(seg, col, wid, C, cam, zb, rgb, mat)`  
  Light through haze: lasers and spotlights. col rows: r g b strength.
- `crowd(people, C, haze, stick, snap, comp, omat)`  
  Ravers cut out black against lit haze along the bottom of the frame. people rows: x, head radius, seed, seed2, row. snap rows: how brightly their camera is flashing (-1: no camera); filled in: where the flash is.
- `stacks(C, cam, edge, cone, lights, needle, party, zb, rgb, mat)`  
  The sound system: two towers of bass bins with a wreath round every cone and fairy lights round every box, drawn as true flat fronts that always face the lens.
- `star_flare(sx, sy, L, e, rot, n, r, g, b, rgb)`  
  Long soft rays from the top star, added on top of everything.
- `sky(style, C, cam, pal, spec, out)`  
  One colour per character, behind everything. pal: 6 colours.
- `floor(style, C, cam, pal, spec, pool, rip, skyc, tex, zb, rgb, mat)`  
  Ground plane, one light sample at a time. rip rows: radius, strength.
- `mirror(C, cam, amount, wob, zb, rgb, mat)`  
  Reflect what stands on the floor back into it.
- `lens(rgb, mat, prev, C, cx, cy, rings, out, omat)`  
  Bend, fold, smear and repeat the picture.
- `sheet(src, mat, C, out, omat)`  
  The picture as a sheet: squeezed, turned, or cut in two and pulled apart. Around it there is nothing.
- `coarsen(comp, mat, k)`  
  Average k x k samples in place, for a grid of characters k times the size.
- `blend(first, comp)`  
  The light of two moments on one page.
- `scour(glyph, ink, paper, lum, hues, zoom)`  
  Letters that have grown big: clean black behind them, and their colour as pure as it gets.
- `typeset(comp, mat, cga, party, shape_lut, ramps, blocks, words, wlen, prevt, told, C, cx, cy, rings, zoom, cover, turn, calm, seen, swell, glyph, ink, paper, lum)`  
  Choose a character, an ink and a paper colour for every cell. calm: how loath a character is to change (0: never mind). turn: whose turn it is, 0 or 1; -1: everybody's, the picture has jumped. seen: every cell's light in the last picture, measured against that picture's level; swell: 1 / the level of this one.
- `blur(src, tmp, out, w, nx, ny)`  
  Separable blur over the character grid; w is a half kernel.
- `press(glyph, ink, paper, b1, b2, bloom, atlas, out)`  
  Ink the characters onto the page, with light spilling between them. out is planar: G, B, R, the order ffmpeg calls gbrp.
- `press_big(glyph, ink, paper, b1, b2, bloom, atlas, k, out)`  
  The same print with characters k times the size.

### `newyear`

New Year's Eve: fireworks, a city, mirrors, champagne, confetti, a clock.

- `fireworks(W, hues, fall_, flip, C, cam, zb, rgb, mat)`  
  Shells: rows of x, y, z, age (negative: still climbing), kind, colour, second colour, size, seed, stars, power, launch x. flip: the level of the water, if there is any (above -50): then they are drawn upside down in it.
- `heaven(glow, W, hues, C, cam, spots, cols, turn, mist, out)`  
  The dark above a city: a glow on the horizon, a few stars, smoke lit by the shells, and the dots a mirror ball throws about.
- `town(C, cam, pal, neon, spec, plan, lit, below, mist, zb, rgb, mat)`  
  Streets and houses down to the horizon, one ray per sample. pal rows: walls, warm windows, cold windows, street light, haze. plan: height, clearing, dance, ground level, windows lit, traffic, brightness, water in the clearing. below: what hangs over the water, already upside down.
- `confetti(sn, sr, cols, guns, C, cam, zb, rgb, mat)`  
  Foil drifting down through the whole room, and what the cannons throw. guns: x, y, z, dx, dy, dz, age, seed, count, power.
- `spray(S, cols, heat, hues, flip, C, cam, zb, rgb, mat)`  
  Foam out of a bottle. rows: x, y, z, dx, dy, dz, seconds since the cork, power, seed, drops, how long it lasts, spread (below 0: fire, not foam; 10 more than it is: a mortar, whose stars leave it white-hot; 20 and up: a mortar of the first colour, and so on).
- `fizz(Q, cols, C, cam, zb, rgb, mat)`  
  In the glass: gold everywhere, light from above, and bubbles. Q: how far they have risen, how many (0 to 1), how high the surface is, seed, light.
- `stoppers(Q, C, cam, zb, rgb, mat)`  
  Corks in flight. rows: x, y, z, how far they have tumbled, size.
- `hang(skyc, veil, zb, rgb, mat)`  
  The sky behind whatever has been drawn. veil below 1: what stands there is only a shadow, and the shadow is fading.
- `discos(P, R, vis, C, cam, ox, oz, tint, lamps, cols, glow, heat, zb, rgb, mat)`  
  Small mirror balls, true spheres, each turning on its own.
- `hands(turns, cols, mid, C, cam, zb, rgb, mat)`  
  Three hands on both sides of the dial. turns: how far each has gone round, clockwise from the top.
- `vault(style, C, cam, metal, band, lights, flare, heat, lamps, glow, bend, zb, rgb, mat)`  
  Endless tubes to fly through. 0: lined with mirrors; 1: the works of a clock, dial after wheel; 2: rings of light.
- `revellers(people, C, haze, stick, snap, comp, omat)`  
  New Year's Eve along the bottom of the frame: party hats, sparklers, hands in the air, black against lit haze. people rows: x, head radius, seed, seed2, row. snap rows: how brightly their camera is flashing (-1: no camera); filled in: where the flash is.
