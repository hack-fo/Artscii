"""Which films there are, and how one of them is opened. Every folder in designs/ has a film.json; a new folder with a film.json is a new film.

film.json: title, borrows (other designs whose code this one uses), films: a list of
    name       of the film, also of its file                about     one line for the list
    song       a name in engine/xmas/songs.py               bars      from which bar to which bar of the song     cut   only this part of it is shown
    code       "file:function" writes the choreography, or "file" for a film that paints its pictures itself: file.py with picture(bar), B0, B1, BPM, FPS, score()
    look       the colours: a function in engine/xmas/looks.py, or one in the film's own code
    engine     the flight engine it needs: plain, fold or sheet (without: none, and setup_engine.py is not needed)
    version    solo, rave or trip: some scenes ask for it   env       switches for the code
    fps        30 or 60        letters   12 (big, fill the picture) or 9 (small, only without an engine)      pure   false: letters are zoomed as in the first films
    folder     a folder inside the design whose files go before the others       older  true: an earlier version
    pictures   how many it has (only for films that paint themselves; the others: from the bars)
    run_up     how many moments (60 a second) are drawn before the first picture of a stretch, so that trails of light are the same as in one go
name_option: the film shows a name (render.py: --name)
How it is finished: even_out (holds back more than three flashes a second), fade (in, out: seconds), tail (the song's own end), sound (plain, round, ring, soft), rate: see render.py"""
import importlib
import json
import math
import os
import shutil
import subprocess
import sys
import warnings
from functools import lru_cache
from pathlib import Path

ENGINE = Path(__file__).resolve().parent
REPO = ENGINE.parent
DESIGNS = REPO / "designs"
SONGS = Path(os.environ["XMAS_SONGS"]).resolve() if os.environ.get("XMAS_SONGS") else REPO / "songs"
KINDS = "flac wav mp3 m4a ogg opus aiff aif".split()
BPM = dict(santadan=175., lastchristmas=175., rocking=174., sleighbells=175., guvlangsyne=176., computer=137., comedown=134., bareup=175.)
USUAL = dict(bars=None, cut=None, look="midnight", engine=None, version="", env={}, fps=30, letters=12, pure=True, folder=None, older=False, pictures=None, run_up=64,
             even_out=True, fade=None, tail=.25, sound="plain", rate="256k", options={}, name_option=False, about="")
SWITCHES = "XMAS_SAY LOOP XMAS_TYPE XMAS_PURE XMAS_FIRST XMAS_ENGINE XMAS_DESIGN XMAS_NAME".split()


class Missing(Exception):
    """Something is not there; the text says what, and what to do."""


def song(name):
    """The file of a song, whatever kind it is."""
    for k in KINDS:
        if (SONGS / f"{name}.{k}").is_file():
            return SONGS / f"{name}.{k}"
    raise Missing(f'The song "{name}" is missing. Put it here (.flac, .wav, .mp3, .m4a, .ogg, .opus or .aiff):\n   {SONGS / name}.flac\n'
                  "   songs/README.md says which song it is and where it has to begin. The songs are not part of this repository.")


@lru_cache(None)
def ffmpeg():
    """The program that reads the songs and writes the films: the one FFMPEG names, the one that is installed, or the one of the package imageio-ffmpeg."""
    named = os.environ.get("FFMPEG")
    if named and not shutil.which(named):
        raise Missing(f"FFMPEG says that ffmpeg is here, but it is not:\n   {named}")
    exe = named or shutil.which("ffmpeg")
    if exe and b"libx264" in subprocess.run([exe, "-hide_banner", "-encoders"], capture_output=True, stdin=subprocess.DEVNULL).stdout:
        return exe
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except (ImportError, RuntimeError):
        raise Missing(("The program ffmpeg was not found." if not exe else f"This ffmpeg cannot write the films, it was made without libx264:\n   {exe}\n  ") + " The simplest way to get one is\n   python -m pip install imageio-ffmpeg==0.8.2\n"
                      "   It can also be installed for the whole computer (Linux: sudo apt install ffmpeg, macOS: brew install ffmpeg, Windows: winget install Gyan.FFmpeg).") from None


def films():
    """All films: name -> settings"""
    out = {}
    for p in sorted(DESIGNS.glob("*/film.json")):
        d = json.loads(p.read_text(encoding="utf-8"))
        for f in d["films"]:
            f = {**USUAL, **f, "design": p.parent.name, "title": d["title"], "borrows": d.get("borrows", [])}
            f["pages"] = ":" not in f["code"]                             # paints its pictures itself
            if f["name"] in out:
                raise ValueError(f'{p}: there is already a film called "{f["name"]}"')
            out[f["name"]] = f
    return out


def length(f):
    """How many pictures a film has."""
    if f["pages"]:
        return f["pictures"]
    at = lambda b: math.ceil(b * 240 / BPM[f["song"]] * 60 - .5)
    a, b = f["cut"] or f["bars"]
    return (at(b) - at(f["bars"][0])) * f["fps"] // 60 - (at(a) - at(f["bars"][0])) * f["fps"] // 60


def surroundings(f):
    """Sets the switches for a film; has to come before the engine is imported."""
    for k in SWITCHES:
        os.environ.pop(k, None)
    own = DESIGNS / f["design"]
    way = ([own / f["folder"]] if f["folder"] else []) + [own] + [DESIGNS / b for b in f["borrows"]]
    os.environ.update({k: "1" for k in ("OPENBLAS_NUM_THREADS", "NUMBA_NUM_THREADS", "OMP_NUM_THREADS")})
    os.environ.update(XMAS_DESIGN=os.pathsep.join(map(str, way)), XMAS_TYPE=str(f["letters"]), XMAS_PURE=str(int(f["pure"])), XMAS_ENGINE=f["engine"] or "plain", **f["env"], **f["options"])


class Clip:
    """A film with a choreography: xmas/show.py draws it."""

    def __init__(self, f):
        from xmas import looks, show
        warnings.filterwarnings("ignore", "invalid value", RuntimeWarning, r"xmas\.figs")   # rings that are behind the camera already: they fall out by themselves
        file, function = f["code"].split(":")
        code = importlib.import_module("xmas." + file)
        look = getattr(looks, f["look"], None) or getattr(code, f["look"])
        words = code.words_of(function) if hasattr(code, "words_of") else None      # letters that belong to the shapes (the Christmas greetings)
        self.c = c = show.Clip(f["song"], f["bars"], getattr(code, function), look, words, f["version"], 60)
        self.warm, self.two = f["run_up"], f["fps"] == 30                 # two moments of the world in one picture
        s, q = c.score, 60 // f["fps"]
        self.first, self.last = (s.frame(f["cut"][0]) // q, s.frame(f["cut"][1]) // q) if f["cut"] else (0, s.n // q)
        self.t0, self.t1 = ((s.f0 + q * k) / 60 for k in (self.first, self.last))
        self.beat = (s.frame(s.b0 + 1) - s.frame(s.b0)) / 240             # in whole moments of the world, as the delivered films have it

    def begin(self):
        self.c.last = None

    def picture(self, i, warm=None):
        """Picture i of the film: 3 x 1920 x 1080 bytes, green, blue, red."""
        return (self.c.shot if self.two else self.c.frame)(self.first + i, self.warm if warm is None else warm)


class Pages:
    """A film with a painter of its own: a module with picture(bar)."""

    def __init__(self, f):
        self.m = m = importlib.import_module("xmas." + f["code"])
        self.bar, s = 240 / m.BPM, m.score()
        self.first, self.last, self.beat = 0, f["pictures"], 60 / m.BPM
        self.t0 = s.f0 / 60 + (m.B0 - s.b0) * self.bar
        self.t1 = self.t0 + self.last / m.FPS

    def begin(self):
        pass

    def picture(self, i, warm=None):
        return self.m.picture(self.m.B0 + i / self.m.FPS / self.bar)


def ready(f):
    """Raises Missing if something the film needs is not there."""
    song(f["song"])
    ffmpeg()
    if f["engine"]:
        end = ".dll" if os.name == "nt" else ".dylib" if sys.platform == "darwin" else ".so"
        if not (ENGINE / "drone" / f"flight_{f['engine']}{end}").exists() or not (ENGINE / "drone" / "world" / "town_v.npy").exists():
            raise Missing("This film flies over the town, and the flight engine is not ready on this computer yet. Run this once (a minute or two):\n   python setup_engine.py")


def open_film(f):
    """Ready to draw: .picture(i), .first, .last, .t0, .t1 (seconds in the song), .beat. Only one film in one process."""
    if f["engine"] and f["letters"] == 9:
        raise Missing('Small letters ("letters": 9 in film.json) work only in films without an "engine". The town and the painted scenes would stay black.')
    surroundings(f)
    if str(ENGINE) not in sys.path:
        sys.path.insert(0, str(ENGINE))
    return (Pages if f["pages"] else Clip)(f)
