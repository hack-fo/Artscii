"""Loads everything one song needs: shapes, analysis, look. Slow parts are kept on disk."""
import hashlib
import functools
import pickle
from pathlib import Path

from . import looks, shapes
from .ctl import BIG, IDX, TALL
from .stage import Stage

ROOT = Path(__file__).resolve().parent.parent
AUDIO = dict(midnight="guvlangsyne")                         # shows that share a recording with another one
CACHE = Path(__file__).resolve().parents[3] / "engine" / "cache"
SHARED = Path(__file__).resolve().parents[2] / "common" / "xmas"


def _source(f):
    own = Path(looks.__file__).with_name(f)
    return (own if own.exists() else SHARED / f).read_bytes()


def bank(name, version=None):
    """The point clouds of one song; rebuilt whenever the shapes or colours change. Greetings bring their own words."""
    look, pal, extra, *_ = looks.world(name, version)
    code = b"".join(_source(f) for f in ("shapes.py", "looks.py", *(["props.py"] if "hero" in pal else [])))
    if version in looks.GREETINGS:
        extra = {**extra, "words": looks.GREETINGS[version]}
    if version in looks.GREETINGS or (name, version) in looks.WORLDS:
        name = f"{name}-{version}"
    code += str(TALL).encode()
    path = CACHE / f"bank_{name}_{hashlib.sha1(code).hexdigest()[:10]}.pkl"
    if path.exists():
        return pickle.loads(path.read_bytes())
    b = shapes.Bank(pal, extra, seed=7)
    CACHE.mkdir(exist_ok=True)
    tmp = path.with_suffix(f".{id(b)}.tmp")
    tmp.write_bytes(pickle.dumps(b, protocol=4))
    tmp.replace(path)
    return b


@functools.lru_cache(maxsize=1)
def stage(name, version=None):
    look, _, _, words, sky, floor = looks.world(name, version)
    return Stage(look, bank(name, version), words, sky, floor)


def track(name):
    """The analysed song (levels, spectrum) as saved by analysis.py."""
    return pickle.loads((CACHE / f"track_{AUDIO.get(name, name)}.pkl").read_bytes())


class Clip:
    """One version of one song, ready to draw any frame."""

    def __init__(self, name, version, fps=60):
        from . import songs
        self.stage = stage(name, version if version in looks.GREETINGS or (name, version) in looks.WORLDS else None)
        self.score = songs.score(name, version, track(name), self.stage.bank, self.stage.look, fps)
        self.last = None
        self.fallen, self.album = {}, {}
        if version == "arcade":
            from . import arcade as say
        else:
            from . import say
        self.say = self.stage.say = say.make(name, self.score)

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
