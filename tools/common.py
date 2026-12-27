"""What the tools have in common: reading films and songs with ffmpeg."""
import re
import subprocess
import sys
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(REPO / "engine"), str(REPO)]
import films                                                              # noqa: E402  (engine/films.py)

SR = 48000


def fps(path):
    """How many pictures a second a film has."""
    text = subprocess.run([films.ffmpeg(), "-hide_banner", "-i", str(path)], capture_output=True, text=True, errors="replace").stderr
    m = re.search(r"([\d.]+) fps", text)
    if not m:
        sys.exit(f"{path}: that is no film")
    return float(m[1])


def frames(path, w, h, grey=True, start=None, seconds=None, every=None):
    """The pictures of a film, made small: numbers 0 to 255, picture x height x width (x 3)."""
    cut = (["-ss", f"{start:.4f}"] if start is not None else []) + ["-i", str(path)] + (["-t", f"{seconds:.4f}"] if seconds else [])
    size = (f"fps={every}," if every else "") + f"scale={w}:{h}:flags=area,format={'gray' if grey else 'rgb24'}"
    raw = subprocess.run([films.ffmpeg(), "-v", "error", *cut, "-vf", size, "-f", "rawvideo", "-"], stdout=subprocess.PIPE, check=True).stdout
    return np.frombuffer(raw, np.uint8).reshape((-1, h, w) if grey else (-1, h, w, 3))


def sound(path, sr=SR, start=None, seconds=None, stereo=False):
    """The sound of a film or a song, from -1 to 1."""
    cut = (["-ss", f"{start:.4f}"] if start is not None else []) + ["-i", str(path)] + (["-t", f"{seconds:.4f}"] if seconds else [])
    raw = subprocess.run([films.ffmpeg(), "-v", "error", *cut, "-map", "0:a:0", "-ac", "2" if stereo else "1", "-ar", str(sr), "-f", "f32le", "-"], stdout=subprocess.PIPE, check=True).stdout
    x = np.frombuffer(raw, np.float32)
    return x.reshape(-1, 2) if stereo else x


def film(name):
    """The settings of a film, by its name."""
    F = films.films()
    if name not in F:
        sys.exit(f'There is no film "{name}". All names:  python render.py list')
    return F[name]


def run(main):
    """Starts a tool; what is missing is said in plain words."""
    try:
        main()
    except Exception as e:
        if not isinstance(e, films.Missing) and type(e).__name__ != "NotReady":       # NotReady: engine/drone/fly.py, without setup_engine.py
            raise
        sys.exit(str(e))
