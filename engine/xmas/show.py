"""Loads everything one film needs: shapes, the analysis of the song, colours. Slow parts are worked out once and kept in cache/."""
import functools
import hashlib
import inspect
import os
import pickle
from pathlib import Path

from . import CACHE, looks, shapes, songs
from .ctl import BIG, IDX, TALL
from .stage import Stage


def _kept(path, make):
    """What was worked out before, or it is worked out now and kept."""
    if path.exists():
        return pickle.loads(path.read_bytes())
    b = make()
    CACHE.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(f".{os.getpid()}.tmp")
    tmp.write_bytes(pickle.dumps(b, protocol=4))
    tmp.replace(path)
    return b


def bank(look, words=None):
    """The point clouds of a film; made again whenever the shapes or colours change. words: letters that belong to the shapes (shapes.lettering with its settings)."""
    _, pal, extra, *_ = look()
    if words:
        extra = {**extra, "words": words}
    code = b"".join(Path(f).read_bytes() for f in (shapes.__file__, looks.__file__, looks.props.__file__, inspect.getsourcefile(look)))
    code += f"{TALL} {words and sorted(words.keywords.items())}".encode()
    return _kept(CACHE / f"bank_{look.__name__}_{hashlib.sha1(code).hexdigest()[:10]}.pkl", lambda: shapes.Bank(pal, extra, seed=7))


@functools.lru_cache(maxsize=1)
def stage(look, words=None):
    colours, _, _, text, sky, floor = look()
    return Stage(colours, bank(look, words), text, sky, floor)


def track(name):
    """The analysed song: levels, spectrum. This is made from your own file of the song, once (about a minute)."""
    f = songs.file(name)
    s = f.stat()

    def make():
        from . import analysis
        return analysis.analyse(str(f), songs.BPM[name])
    return _kept(CACHE / f"track_{name}_{s.st_size:x}_{s.st_mtime_ns:x}.pkl", make)


def clock(song, bars, look, fps=60):
    """Only the score of a film: its time, its drums and how loud everything is. For films that paint their pictures themselves (module.picture(bar))."""
    return songs.score(song, bars, track(song), None, getattr(looks, look)()[0], fps=fps)


class Clip:
    """One film, ready to draw any picture of it.

    song, bars: which stretch of which song   scenes: the function that writes the choreography   look: a function like those in looks.py, or its name there
    words: see bank()   version: some scenes ask for it ("solo", "rave" or "trip")   fps: moments of the world in a second; shot() makes one picture of two of them"""

    def __init__(self, song, bars, scenes=None, look="midnight", words=None, version="", fps=60):
        look = getattr(looks, look) if isinstance(look, str) else look
        self.stage = stage(look, words)
        self.score = songs.score(song, bars, track(song), self.stage.bank, self.stage.look, version, fps, scenes)
        self.last = None
        self.fallen, self.album = {}, {}
        from . import say
        self.say = self.stage.say = say.make(song, self.score)

    def draw(self, j, half=False):
        """One frame; if letters are loose in it, they come from the picture just before they let go."""
        a, ex = self.score.controls(j)
        if "shed" in ex:
            i0, _, _, *rest = ex["shed"]
            ex = {**ex, "shed": (self.fallen[i0], *rest)}
        if "photos" in ex:
            ex = {**ex, "photos": [(self.album[k], *rest) for k, *rest in ex["photos"]]}
        if self.say is None:
            return self.stage.render(*a, half=half, **ex)
        self.stage.say_b = float(self.score.beat[j]) / 4
        out = self.stage.render(*a, half=half, **ex)
        if out is not None:
            self.say.pixels(self.stage.say_b, out)
        return out

    def run_up(self, i, warm, pairs=False):
        st = self.stage
        st.prev[:] = 0
        st.prevt[:] = 0
        st.before = st.then = None
        st.turn = i // 2 & 1
        for j in range(max(0, i - warm), i):
            self.loosen(j)
            self.draw(j, half=pairs and j % 2 == 0)

    def loosen(self, i):
        """Keep the page that frame i's loose letters fell from, set in type twice the size.

        Always reached the same way, so clips drawn in pieces agree on where every letter lies."""
        turn = self.stage.turn
        self._let_go(i)
        self.stage.turn = turn                          # what was drawn in between does not change whose turn it is

    def _let_go(self, i):
        ex = self.score.controls(i)[1]
        for k, *_ in ex.get("photos", ()):
            if k not in self.album:
                keep = self.stage.prev.copy(), self.stage.prevt.copy()
                self.run_up(k, 12)
                zoom, *cut = self.score.album[k]
                self.page(k, zoom)
                self.album[k] = self.stage.photo(zoom, *cut)
                self.stage.prev[:], self.stage.prevt[:] = keep
        if "shed" not in ex or ex["shed"][0] in self.fallen:
            return
        i0, i1, floor = ex["shed"][:3]
        goal = None
        if i1 is not None:
            self.stage.prev[:] = 0
            self.stage.before = self.stage.then = None
            self.page(i1)
            goal = self.stage.glyph.copy(), self.stage.ink.copy()
        self.run_up(i0, 12)
        self.page(i0 - 1)
        self.fallen[i0] = self.stage.letters(floor, i0, goal)

    def page(self, i, zoom=2):
        """Set frame i in letters twice the size."""
        (C, *a), ex = self.score.controls(i)
        C = C.copy()
        C[IDX["TYPE"]] = zoom
        if BIG:                                         # only what stands in front falls, not the night behind it
            C[IDX["BGI"]] = 0
            C[IDX["FLI"]] *= .3
        self.stage.render(C, *a, **{k: v for k, v in ex.items() if k not in ("shed", "inside", "photos")})

    def frame(self, i, warm=24):
        """Frame i as planar G, B, R. Jumping in runs a few frames first so trails and tones settle."""
        self.loosen(i)
        if self.last != i - 1:
            self.run_up(i, warm)
        self.last = i
        return self.draw(i)

    def shot(self, k, warm=24):
        """Picture k of a film with 30 a second: the light of two moments, set in type once."""
        i = 2 * k
        if self.last != i - 1:
            self.loosen(i)
            self.run_up(i, warm // 2 * 2, pairs=True)
        self.last = i + 1
        self.loosen(i)
        if i + 1 >= self.score.n:
            return self.draw(i)
        self.draw(i, half=True)
        first, before = self.stage.first.copy(), self.stage.before
        self.loosen(i + 1)
        self.stage.first[:], self.stage.before = first, before
        return self.draw(i + 1)
