"""Draws the films with all the cores of this computer. START.bat opens it with a menu; the finished films lie in the folder "films".

    render.py                 the menu
    render.py 3 5 10-12       these films, one after the other
    render.py all             every film
    render.py test 5          two seconds of film 5, and how long whole films would take here

Nothing is installed, nothing goes over the network, and nothing outside this folder is touched."""
import ctypes
import json
import math
import multiprocessing as mp
import os
import shutil
import signal
import subprocess
import sys
import threading
import time
import wave
from concurrent.futures import FIRST_COMPLETED, ProcessPoolExecutor, wait
from concurrent.futures.process import BrokenProcessPool
from pathlib import Path

KIT = Path(__file__).resolve().parent
FILMS, WORK, ENGINE, CLIPS = KIT / "films", KIT / "work", KIT / "engine", KIT / "clips"
WINDOWS = os.name == "nt"
FFMPEG = str(KIT / "ffmpeg.exe") if WINDOWS else "ffmpeg"
SR, FPS, W, H = 48000, 30, 1080, 1920
COLOUR = ["-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709"]
HIDDEN = dict(creationflags=0x08000000) if WINDOWS else {}           # helpers without a window of their own


# ==================================================================== the films
def F(name, code, song, version, cost, gb, **k):
    """name: of the finished file   code: folder in clips   cost: how long a picture takes (seconds on the computer where the films were made)   gb: memory of one process   spot: where in the film the 2-second test looks: there it takes about as long as on average
    warm: how many pictures are drawn before the first one of a stretch, so that no seam is seen: trails of light and letters remember what was before
    engine: folder in engine   env: switches   bars: only this stretch of the song   module: a film that paints its pictures itself (not through show.Clip)
    tail: the song's own way out (seconds)   fade: in and out, seconds   sound: anything but "plain" -> see sound()"""
    return dict(dict(name=name, code=code, song=song, version=version, cost=cost, gb=gb, engine="fo", env={}, bars=None, module=None, tail=.25, fade=None, sound="plain", rate="256k", spot=.4, warm=64), **k)


SHORT = dict(tail=.05)
TABLE = [
    F("computer_trip", "computer_trip", "computer", "trip", 0.092, 0.79, spot=0.41),
    F("computer_rave_v1_tinganes", "computer_rave", "computer", "rave", 0.21, 0.9, spot=0.41, fade=(.35, 1.4)),
    F("computer_flight_v2_steady", "computer_flight", "computer", "flight", 0.182, 0.84, spot=0.76, warm=100, engine="fo_fold", fade=(.35, 1.4)),
    F("comedown_trip_v2_record_ride", "comedown_trip", "comedown", "trip", 0.249, 0.73, spot=0.71, fade=(.35, 1.4)),
    F("comedown_rave_v1_mothership", "comedown_rave", "comedown", "rave", 0.241, 0.92, spot=0.61, fade=(.35, 1.4)),
    F("comedown_flight_v1_undersea_to_space", "comedown_flight", "comedown", "flight", 0.338, 1.32, spot=0.61, warm=64, fade=(.35, 1.4)),
    F("bareup_trip", "bareup_trip", "bareup", "trip", 0.068, 0.66, spot=0.71),
    F("greeting_happy_2027", "greeting_2027", "comedown", "happy2027", 0.389, 1.05, spot=0.26, warm=64, tail=.9, fade=(.35, 1.4)),
    F("greeting_happy_new_year_from_hackfo", "greeting_hackfo", "computer", "hackfo", 0.162, 0.92, spot=0.36, warm=64, engine="fo_ring", tail=.9, fade=(.25, 1.6)),
    F("jolabass_computer", "jolabass", "computer", "trip", 0.11, 0.88, spot=0.16, env=dict(XMAS_SAY="a"), fade=(.35, 1.4)),
    F("jolabass_computer_lineup", "jolabass", "computer", "trip", 0.114, 0.84, spot=0.26, env=dict(XMAS_SAY="b"), fade=(.35, 1.4)),
    F("jolabass_computer_loop_for_post", "jolabass", "computer", "loop", 0.154, 0.84, spot=0.21, env=dict(XMAS_SAY="loop"), sound="round"),
    F("jolabass_comedown", "jolabass", "comedown", "trip", 0.193, 0.98, spot=0.81, env=dict(XMAS_SAY="a"), fade=(.35, 1.4)),
    F("jolabass_comedown_lineup", "jolabass", "comedown", "trip", 0.183, 0.84, spot=0.81, env=dict(XMAS_SAY="b"), fade=(.35, 1.4)),
    F("jolabass_comedown_loop_for_post", "jolabass_comedown_loop", "comedown", "loop", 0.195, 0.85, spot=0.81, env=dict(XMAS_SAY="loop"), sound="round"),
    F("jolabass_short1_arcade_red_v1", "short1_red", "computer", "trip", 0.094, 0.91, spot=0.16, module="red", fade=(.35, 1.), rate="320k", **SHORT),
    F("jolabass_short2_nfo_purple_v2_23s", "short2_purple", "bareup", "trip", 0.218, 0.87, spot=0.26, module="nfo_long", fade=(.35, 1.7), **SHORT),
    F("jolabass_short2_nfo_purple_v2_loop", "short2_purple", "bareup", "trip", 0.22, 0.81, spot=0.41, module="nfo_long", env=dict(LOOP="1"), sound="ring", **SHORT),
    F("jolabass_short3_snow_violet_v1", "short3_violet", "comedown", "snow", 0.195, 1.22, spot=0.81, bars=(46.9, 56.), fade=(.2, 1.)),
    F("jolabass_short4_copper_v1", "short4_copper", "computer", "trip", 0.09, 0.85, spot=0.66, module="film", fade=(.3, 1.25), **SHORT),
    F("jolabass_short5_ascii_vector_v1", "short5_vector", "comedown", "trip", 0.321, 1.15, spot=0.51, module="film", fade=(.4, 1.7), **SHORT),
    F("jolabass_short6_mirror_sea_v1", "short6_sea", "bareup", "trip", 0.191, 0.93, spot=0.81, module="film", sound="soft", fade=(.35, 1.3), **SHORT),
]
LONG = [1794, 1794, 1794, 1797, 1797, 1797, 1798, 1797, 1794, 1794, 1794, 946, 1797, 1797, 860, 526, 695, 658, 489, 513, 548, 448]        # pictures
for _f, _n in zip(TABLE, LONG):
    _f["n"] = _n
ENCODER = .05, .3                                                    # what writing the pictures into a file costs on top: time and memory
SWITCHES = ("XMAS_SAY", "LOOP", "XMAS_TYPE", "NUMBA_CACHE_DIR")


# ==================================================================== this computer
def _kernel():
    k = ctypes.windll.kernel32
    k.GetCurrentProcess.restype = ctypes.c_void_p
    k.GetStdHandle.restype = ctypes.c_void_p
    return k


def free_gb():
    """Memory that is free now."""
    if WINDOWS:
        class M(ctypes.Structure):
            _fields_ = [("n", ctypes.c_ulong), ("load", ctypes.c_ulong)] + [(k, ctypes.c_ulonglong) for k in ("total", "free", "tp", "fp", "tv", "fv", "fe")]
        m = M()
        m.n = ctypes.sizeof(M)
        _kernel().GlobalMemoryStatusEx(ctypes.byref(m))
        return min(m.free, m.fp) / 2 ** 30
    return int(next(q for q in open("/proc/meminfo") if q.startswith("MemAvailable")).split()[1]) / 2 ** 20


def peak_gb():
    """The most memory this process has had."""
    if WINDOWS:
        class C(ctypes.Structure):
            _fields_ = [("n", ctypes.c_ulong), ("faults", ctypes.c_ulong)] + [(k, ctypes.c_size_t) for k in ("peak", "now", "a", "b", "c", "d", "page", "peakpage")]
        c, k = C(), _kernel()
        c.n = ctypes.sizeof(C)
        k.K32GetProcessMemoryInfo.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_ulong]
        return max(c.peak, c.peakpage) / 2 ** 30 if k.K32GetProcessMemoryInfo(k.GetCurrentProcess(), ctypes.byref(c), c.n) else 0.
    import resource
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 2 ** 20


def awake(on):
    """While films are drawn the computer does not go to sleep by itself."""
    if WINDOWS:
        _kernel().SetThreadExecutionState(0x80000001 if on else 0x80000000)


def crew(gb):
    logical = os.cpu_count() or 4
    return max(1, min(logical - 1 if logical > 4 else logical, 60, int((free_gb() - 1.5) / (gb + ENCODER[1]))))


def orphan():
    """If the main process is gone, however that came about, nobody goes on drawing."""
    from multiprocessing.connection import wait as until
    until([mp.parent_process().sentinel])
    os._exit(1)


def helper():
    """Every process that draws: no answer to Ctrl+C (the main one takes care of that), and everything else on the computer goes first."""
    signal.signal(signal.SIGINT, signal.SIG_IGN)
    if mp.parent_process():
        threading.Thread(target=orphan, daemon=True).start()
    if WINDOWS:
        k = _kernel()
        k.SetPriorityClass.argtypes = [ctypes.c_void_p, ctypes.c_ulong]
        k.SetPriorityClass(k.GetCurrentProcess(), 0x4000)
        dll = KIT / "python" / "fribidi.dll"                         # the setting of words needs it
        if dll.exists():
            ctypes.WinDLL(str(dll))


def run_up(f):
    """How long the run-up of a stretch takes, counted in pictures (most of them are drawn at half the size)."""
    return 0 if f["module"] else .53 * f["warm"]


def cut(f, n, p):
    """How many pictures a stretch has: long enough for its run-up to be worth it, short enough that at the end nobody waits long for the last one."""
    return min(180, max(40, round(math.sqrt(2 * (run_up(f) + 8) * n / p))))


def surroundings(f):
    for k in SWITCHES:
        os.environ.pop(k, None)
    os.environ.update(XMAS_WORLD=str(ENGINE / f["engine"]), OPENBLAS_NUM_THREADS="1", NUMBA_NUM_THREADS="1", OMP_NUM_THREADS="1", **f["env"])


class Stopped(Exception):
    pass


class Pool:
    """Processes that are gone for certain when it is over, whatever happens."""

    def __init__(self, n):
        self.x = ProcessPoolExecutor(n, mp_context=mp.get_context("spawn"), initializer=helper)

    def __enter__(self):
        return self

    def __exit__(self, *_):
        ps = list((self.x._processes or {}).values())
        self.x.shutdown(wait=_[0] is None, cancel_futures=True)
        for p in ps:
            if p.is_alive():
                p.terminate()

    def each(self, fn, jobs):
        left = {self.x.submit(fn, j) for j in jobs}
        while left:                                                   # short waits: Windows hears Ctrl+C only in between
            done, left = wait(left, .5, FIRST_COMPLETED)
            for q in done:
                yield q.result()

    def one(self, fn, *job):
        return next(self.each(fn, [job]))


# ==================================================================== drawing (in the processes)
KEEP = {}


class Clip:
    """A film that show.Clip draws."""

    def __init__(self, f):
        from xmas import show
        self.c, self.warm = show.Clip(f["song"], f["version"], 60), f["warm"]
        s = self.c.score
        self.first, self.last = (s.frame(f["bars"][0]) // 2, s.frame(f["bars"][1]) // 2) if f["bars"] else (0, s.n // 2)
        self.t0 = (s.f0 + 2 * self.first) / 60
        self.t1 = (s.f0 + 2 * self.last) / 60
        self.beat = (s.time(s.b0 + .25) - s.time(s.b0)) if hasattr(s, "time") else (s.frame(s.b0 + 1) - s.frame(s.b0)) / 60 / 4

    def begin(self):
        self.c.last = None

    def picture(self, i, warm=None):
        return self.c.shot(self.first + i, warm or self.warm)


class Paint:
    """A film with a painter of its own: a module with picture(bar)."""

    def __init__(self, f):
        import importlib
        self.m = m = importlib.import_module(f["module"])
        bpm = getattr(m, "BPM", 175)
        self.bar = 240 / bpm
        self.at = (lambda i: m.B0 + i / m.FPS * 175 / 240) if f["module"] == "nfo_long" else (lambda i: m.B0 + i / m.FPS / m.BAR)
        n = round((m.B1 - m.B0) * self.bar * m.FPS)
        s = m.score()
        self.first, self.last, self.beat = 0, n, 60 / bpm
        self.t0 = s.f0 / 60 + (m.B0 - s.b0) * self.bar
        self.t1 = self.t0 + n / m.FPS

    def begin(self):
        pass

    def picture(self, i, warm=None):
        return self.m.picture(self.at(i))


def drawer(k):
    if k not in KEEP:
        f = TABLE[k]
        root = str(CLIPS / f["code"])
        if root not in sys.path:
            sys.path.insert(0, root)
        KEEP.clear()
        KEEP[k] = Paint(f) if f["module"] else Clip(f)
    return KEEP[k]


def ready(job):
    """Before everybody starts: the shapes are built and the code is compiled once, with pictures from all over the film."""
    k, spots = job
    d = drawer(k)
    n = d.last - d.first
    for j in range(spots):
        d.begin()
        d.picture(min(n - 1, int((j + .5) * n / spots)), 2)
    return dict(n=n, t0=d.t0, t1=d.t1, beat=d.beat, gb=peak_gb())


def piece(job):
    """A stretch of the film, nearly without loss."""
    k, a, b, path = job
    d = drawer(k)
    tmp = path + ".part.mp4"
    e = subprocess.Popen([FFMPEG, "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "gbrp", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                          "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p,setsar=1", "-c:v", "libx264", "-preset", "veryfast", "-crf", "12", "-maxrate", "160M", "-bufsize", "240M",
                          "-profile:v", "high", "-level", "4.2", "-g", str(FPS * 2), "-bf", "2", "-threads", "1", "-x264-params", "open-gop=0:aq-mode=3", *COLOUR, tmp], stdin=subprocess.PIPE, **HIDDEN)
    t = [time.time()]
    d.begin()
    for i in range(a, b):
        e.stdin.write(d.picture(i).tobytes())
        t.append(time.time())
    e.stdin.close()
    if e.wait():
        raise RuntimeError("ffmpeg could not write " + path)
    os.replace(tmp, path)
    each = (t[-1] - t[1]) / max(1, b - a - 1)                         # the first picture of a stretch also pays for the run-up
    return b - a, each, max(0., t[1] - t[0] - each)


# ==================================================================== too many flashes in a second are evened out
def ff(*a, **k):
    subprocess.run([FFMPEG, "-y", "-v", "error", *map(str, a)], check=True, **HIDDEN, **k)


def cells(listing):
    """The light of 4 x 7 parts of every picture. Worked out here and not by ffmpeg, whose versions do not agree about it; the numbers are those the delivered films were made with."""
    import numpy as np
    size, rows, out = W * H * 3 // 2, H / 7, []
    part = np.zeros((7, H), np.float32)
    for i in range(7):
        j = np.arange(H)
        part[i] = np.clip(np.minimum((i + 1) * rows, j + 1) - np.maximum(i * rows, j), 0, 1) / rows
    p = subprocess.Popen([FFMPEG, "-v", "error", "-f", "concat", "-safe", "0", "-i", listing.name, "-map", "0:v:0", "-pix_fmt", "yuv420p", "-fps_mode", "passthrough", "-f", "rawvideo", "-"],
                         stdout=subprocess.PIPE, bufsize=0, cwd=str(listing.parent), **HIDDEN)
    for y in pictures(p.stdout, size):
        x = np.frombuffer(y, np.uint8, W * H).reshape(H, 4, W // 4).mean(2, dtype=np.float32)
        for _ in range(2):
            x = (np.minimum(x, 235.85) - 16) * (255 / 219)
        out.append(np.clip(np.round(part @ x), 0, 255).ravel())
    if p.wait():
        raise RuntimeError("the stretches could not be read")
    return (np.array(out) / 255.) ** 2.2


def pictures(pipe, size):
    """One raw picture after the other, always in the same piece of memory."""
    buf = bytearray(size)
    mv = memoryview(buf)
    while True:
        got = 0
        while got < size:
            k = pipe.readinto(mv[got:got + (1 << 20)])
            if not k:
                return
            got += k
        yield mv


def events(v, fps):
    """The pictures in which a quarter of the frame gets brighter: as a flash of the whole picture, and counting whatever something that moves causes as well."""
    import numpy as np
    n, m = v.shape
    ups = np.zeros((n, m), bool); dns = np.zeros((n, m), bool); lo = v[0].copy(); hi = v[0].copy(); state = np.zeros(m)
    for i in range(1, n):
        x = v[i]; lo = np.minimum(lo, x); hi = np.maximum(hi, x)
        up = (state <= 0) & (x - lo >= .10) & (lo < .8); dn = (state >= 0) & (hi - x >= .10)
        ups[i] = up; dns[i] = dn; state = np.where(up, 1, np.where(dn, -1, state)); hi = np.where(up | dn, x, hi); lo = np.where(up | dn, x, lo)
    win = max(2, round(fps / 15)); out = []
    for fall in (dns, np.zeros_like(dns)):
        ev, i = [], 0
        while i < n:
            if ups[i:i + win].any(0).mean() - fall[i:i + win].any(0).mean() >= .25:
                ev.append(i); i += win
            else:
                i += 1
        out.append(np.array(ev, int))
    return out


def gains(v, fps, most=3, move=4):
    """How much of its light every picture keeps, so that no second has more than `most` flashes."""
    import numpy as np
    n = len(v); g = np.ones(n)
    for _ in range(400):
        a, b = events(v * g[:, None], fps)
        bad = [(ev, t) for ev, cap in ((a, most), (b, move)) for t in ev if ((ev >= t) & (ev < t + fps)).sum() > cap]
        if not bad:
            break
        ev, t = bad[0]
        e = ev[(ev >= t) & (ev < t + fps)]
        w = v * g[:, None]                                            # the smallest rise of this second is pressed down, and the light comes back smoothly on both sides
        rise = [np.sort((w[min(n - 1, i + 1):i + 4].max(0) if i + 2 < n else w[i]) - w[max(0, i - 6):i + 1].min(0))[-max(1, v.shape[1] // 4):].mean() for i in e]
        i = int(e[int(np.argmin(rise))])
        j1, L = i, w.mean(1)
        while j1 + 1 < n and j1 < i + 8 and L[j1 + 1] >= L[j1] * .97:
            j1 += 1
        x = np.arange(n)
        d = np.where(x < i, i - x, np.where(x > j1, (x - j1) / 2.2, 0))
        g *= 1 - .07 * np.exp(-(d / 2.2) ** 2)
    return g


def finish(listing, n, out):
    """All stretches -> the picture as it is delivered."""
    import numpy as np
    v = cells(listing)
    if len(v) != n:
        raise RuntimeError(f"{len(v)} pictures instead of {n}")
    f = np.clip(gains(v, FPS), 0, 1) ** (1 / 2.2)
    lut = (lambda s: np.clip(np.round(16 + (np.arange(256) - 16) * s), 0, 255).astype(np.uint8)), (lambda s: np.clip(np.round(128 + (np.arange(256) - 128) * s), 0, 255).astype(np.uint8))
    r = subprocess.Popen([FFMPEG, "-v", "error", "-f", "concat", "-safe", "0", "-i", listing.name, "-map", "0:v:0", "-pix_fmt", "yuv420p", "-fps_mode", "passthrough", "-f", "rawvideo", "-"],
                         stdout=subprocess.PIPE, bufsize=0, cwd=str(listing.parent), **HIDDEN)
    e = subprocess.Popen([FFMPEG, "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "yuv420p", "-s", f"{W}x{H}", "-r", str(FPS), "-color_range", "tv", *COLOUR, "-i", "-", "-c:v", "libx264", "-preset", "fast",
                          "-crf", "18", "-maxrate", "22M", "-bufsize", "44M", "-profile:v", "high", "-level", "4.2", "-g", "60", "-bf", "2", "-pix_fmt", "yuv420p", "-x264-params", "open-gop=0:aq-mode=3", *COLOUR,
                          "-movflags", "+faststart", str(out)], stdin=subprocess.PIPE, bufsize=0, **HIDDEN)
    size, ny = W * H * 3 // 2, W * H
    i = 0
    try:
        for mv in pictures(r.stdout, size):
            a, s = np.frombuffer(mv, np.uint8), f[min(i, n - 1)]
            if s < .995:
                o = np.empty(size, np.uint8); np.take(lut[0](s), a[:ny], out=o[:ny]); np.take(lut[1](s), a[ny:], out=o[ny:]); data = memoryview(o)
            else:
                data = mv
            w = 0
            while w < size:
                w += e.stdin.write(data[w:w + (1 << 20)])
            i += 1
            if i % 15 == 0 or i == n:
                bar(i / n, "putting the film together")
        e.stdin.close()
        if e.wait() or r.wait() or i != n:
            raise RuntimeError(f"the film could not be put together ({i} of {n} pictures)")
    finally:
        for p in (r, e):
            if p.poll() is None:
                p.kill()
    return float((f < .987).mean())


# ==================================================================== the song
def stretch(song, t0, t1):
    import numpy as np
    raw = subprocess.run([FFMPEG, "-v", "error", "-i", str(ENGINE / "songs" / f"{song}.flac"), "-map", "0:a:0", "-ar", str(SR), "-ac", "2", "-f", "s16le", "-"], stdout=subprocess.PIPE, check=True, **HIDDEN).stdout
    x = np.frombuffer(raw, np.int16).reshape(-1, 2)
    y = x[round(t0 * SR):round(t1 * SR)].astype(np.float64)
    return x, np.concatenate([y, np.zeros((round(t1 * SR) - round(t0 * SR) - len(y), 2))])


def ends(x, a, b):
    import numpy as np
    n, m = min(int(a * SR), len(x)), min(int(b * SR), len(x))
    x[:n] *= np.linspace(0, 1, n)[:, None]
    x[-m:] *= np.cos(np.linspace(0, np.pi / 2, m))[:, None]
    return x


def store(x, path):
    import numpy as np
    with wave.open(str(path), "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes(np.round(x).astype(np.int16).tobytes())


def sound(f, r, first, n, video, out, work):
    """Lays the song under the finished picture, exactly as in the films that were delivered."""
    import numpy as np
    t0, wav, aac = r["t0"] + first / FPS, work / "a.wav", work / "a.m4a"
    how = f["sound"] if n == r["n"] else "plain"
    t1 = r["t1"] if n == r["n"] else t0 + n / FPS
    if how == "round":                                                # the last beat melts into the beat that comes before the first note
        x, _ = stretch(f["song"], 0, 0)
        i, m, q = round(t0 * SR), round(n / FPS * SR), round(r["beat"] * SR)
        y, u = x[i:i + m].astype(np.float64), np.linspace(0, 1, q)[:, None]
        y[-q:] = y[-q:] * np.cos(u * np.pi / 2) + x[i - q:i] * np.sin(u * np.pi / 2)
        store(np.clip(y, -32700, 32700), wav)
        return ff("-i", video, "-i", wav, "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy", "-c:a", "aac", "-b:a", "320k", "-movflags", "+faststart", out)
    if how == "ring":
        _, x = stretch(f["song"], t0 - r["beat"], t0 + n / FPS)
        x = np.round(ends(x, .004, .002))
        q = round(r["beat"] * SR)
        y, u = x[q:].copy(), np.linspace(0, 1, q)[:, None]
        y[-q:] = y[-q:] * np.cos(u * np.pi / 2) + x[:q] * np.sin(u * np.pi / 2)
        store(np.clip(y, -32700, 32700), wav)
    else:
        store(ends(stretch(f["song"], t0, t1)[1], .004, f["tail"]), wav)
    if not (f["fade"] and how in ("plain", "soft")):
        ff("-i", wav, "-c:a", "aac", "-b:a", f["rate"], aac)
        return ff("-i", video, "-i", aac, "-map", "0:v:0", "-map", "1:a:0", "-c", "copy", "-movflags", "+faststart", out)
    a, b = f["fade"]
    fade = f"afade=t=in:st=0:d={a}:curve=qsin,afade=t=out:st={n / FPS - b:.3f}:d={b}:curve=qsin"
    if how == "soft":                                                 # a very loud song: lowered and held under -1.5 dBFS, so that nothing crackles
        src, extra, fade = wav, ["-aac_tns", "0"], "volume=-6.0dB,alimiter=limit=0.84:level=disabled:latency=1," + fade
    else:
        ff("-i", wav, "-c:a", "aac", "-b:a", f["rate"], aac)
        src, extra = aac, []
    ff("-i", video, "-i", src, "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy", "-af", fade, "-c:a", "aac", *extra, "-b:a", "320k", "-ar", str(SR), "-movflags", "+faststart", "-shortest", out)


# ==================================================================== one film from beginning to end
def bar(x, text):
    print(f"\r   [{'#' * int(36 * x):36s}] {100 * x:3.0f}%   {text:44s}", end="", flush=True)


def spoken(seconds):
    m = seconds / 60
    return "less than a minute" if m < .8 else f"about {m:.0f} minute{'s' * (round(m) != 1)}" if m < 90 else f"about {m / 60:.1f} hours"


def film(k, part=None):
    """part: (first picture, how many): a try-out. Returns what was measured."""
    f = TABLE[k]
    name = f["name"] + ("_test" if part else "")
    out, work = FILMS / f"{name}.mp4", WORK / name
    if out.exists() and not part:
        print(f"{name}: is there already, so it is not drawn again. To have it drawn again, move or delete\n   {out}\n", flush=True)
        return None
    if part:
        shutil.rmtree(work, ignore_errors=True)
    need = .3 if part else 1.6
    if shutil.disk_usage(KIT).free < need * 1e9:
        raise RuntimeError(f"there is not enough space on this disk: {need} GB have to be free")
    work.mkdir(parents=True, exist_ok=True)
    surroundings(f)
    t = time.time()
    print(f"{name}: getting ready (the first time this takes a few minutes) ...", flush=True)
    try:
        with Pool(1) as one:                                          # in a process of its own, so that its memory is free again
            r = one.one(ready, k, 4 if part else 10 if not f["module"] else 6)
    except BrokenProcessPool:
        raise RuntimeError("the drawing program was stopped by Windows. It needs a processor with AVX2 (Intel since 2013, AMD since 2015), 64-bit Windows 10 or 11 and 3 GB of free memory") from None
    t1 = time.time()
    first, n = part or (0, r["n"])
    first = min(first, r["n"] - n)
    p = crew(max(f["gb"], 1.05 * r["gb"]))
    size = max(4, math.ceil(n / p)) if part else cut(f, n, p)
    plan = work / "plan.json"                                         # whoever goes on after an interruption cuts the film in the same way
    old = json.loads(plan.read_text()) if plan.exists() else {}
    if old.get("n") == n:
        size = old["size"]
    else:
        for q in work.glob("*.mp4"):
            q.unlink()
        plan.write_text(json.dumps(dict(n=n, size=size)))
    todo = [(k, a, min(a + size, first + n), str(work / f"{a:05d}.mp4")) for a in range(first, first + n, size)]
    left = [q for q in todo if not Path(q[3]).exists()]
    done = start = n - sum(q[2] - q[1] for q in left)
    print(f"{name}: {n} pictures ({n / FPS:.0f} seconds), {min(p, max(1, len(left)))} at a time" + (f"; {start} are there from last time" if start else ""), flush=True)
    seen, tries, t2 = [], 0, time.time()
    while left:
        try:
            with Pool(min(p, len(left))) as pool:
                bar(done / n, "")
                for q in pool.each(piece, left):
                    done += q[0]
                    seen.append(q)
                    bar(done / n, spoken((n - done) * (time.time() - t2) / max(1, done - start)) + " left to draw")
            left = []
        except (BrokenProcessPool, MemoryError, OSError) as e:        # mostly: not enough memory for so many at once
            left = [q for q in todo if not Path(q[3]).exists()]
            done = n - sum(q[2] - q[1] for q in left)
            tries += 1
            if tries > 4 or not left:
                raise RuntimeError(f"drawing failed again and again ({type(e).__name__}: {e})") from None
            p = max(1, p // 2)
            print(f"\n{name}: that was too much at once for the memory of this computer, going on with {p} at a time", flush=True)
    bar(1, "drawn")
    print(flush=True)
    t3 = time.time()
    (work / "list.txt").write_text("".join(f"file '{Path(q[3]).name}'\n" for q in todo))
    dimmed = finish(work / "list.txt", n, work / "video.mp4")
    sound(f, r, first, n, work / "video.mp4", work / "done.mp4", work)
    print(flush=True)
    FILMS.mkdir(exist_ok=True)
    if out.exists() and not part:
        out = next(q for q in (FILMS / f"{name}_{i}.mp4" for i in range(2, 1000)) if not q.exists())
    os.replace(work / "done.mp4", out)
    shutil.rmtree(work, ignore_errors=True)
    if dimmed:
        print(f"   the light was evened out in {100 * dimmed:.1f}% of the pictures (never more than three flashes in a second)")
    print(f"{name}: finished in {(time.time() - t) / 60:.1f} minutes, {out.stat().st_size / 1e6:.0f} MB\n   {out}\n", flush=True)
    return dict(ready=t1 - t, p=p, each=sum(q[1] for q in seen) / max(1, len(seen)), warm=sum(q[2] for q in seen) / max(1, len(seen)), end=(time.time() - t3) / n, gb=max(f["gb"], 1.05 * r["gb"]))


def test(k):
    f = TABLE[k]
    p = crew(f["gb"])
    n = min(f["n"], max(60, 4 * p))
    m = film(k, (int(f["spot"] * f["n"]), n))

    speed = m["each"] / (f["cost"] + ENCODER[0])                      # how many of our seconds a second of the table is here

    def whole(g):
        n, each = g["n"], speed * (g["cost"] + ENCODER[0])
        q = crew(g["gb"])
        size = cut(g, n, q)
        return 15 + (each * n + run_up(g) * speed * g["cost"] * math.ceil(n / size)) / q + each * size / 2 + m["end"] * n
    print(f"How long whole films would take on this computer ({os.cpu_count()} threads, {free_gb():.0f} GB of memory free).\nRough estimates, it can also take half as long again; the first time a few minutes\nare added for every new kind of film:\n")
    total = 0
    for i, g in enumerate(TABLE, 1):
        s = whole(g)
        total += s
        print(f"  {i:2d}  {g['name']:42s} {spoken(s)}{'   <- the one that was tested' if g is f else ''}")
    print(f"\n      all of them{'':31s} {spoken(total)}\n", flush=True)


# ==================================================================== the menu
MENU = """
  ASCII films
  -----------
{}
   A  all films
   T  2-second test: draws two seconds and tells how long whole films
      would take on this computer (T alone takes film 5, T 3 takes film 3)
   Q  quit

  Type one or several numbers, for example  3   or   1 4 7   or   10-15"""


def menu():
    rows = [f"  {i:2d}  {f['name']:42s} {f['n'] / FPS:3.0f} s{'   (finished)' if (FILMS / (f['name'] + '.mp4')).exists() else ''}" for i, f in enumerate(TABLE, 1)]
    print(MENU.format("\n".join(rows)), flush=True)


def chosen(words):
    """Numbers out of what was typed; None if it cannot be understood."""
    out = []
    for w in words:
        if w in ("a", "all"):
            out += range(len(TABLE))
            continue
        a, _, b = w.partition("-")
        if not (a.isdecimal() and (b.isdecimal() or not _)):
            return None
        q = range(int(a) - 1, int(b or a))
        if not q or q[0] < 0 or q[-1] >= len(TABLE):
            return None
        out += q
    return list(dict.fromkeys(out)) or None


def run(words):
    """True if it was understood."""
    probe = bool(words) and words[0] in ("t", "test")
    ks = chosen(words[1:] or ["5"]) if probe else chosen(words)
    if ks is None:
        return False
    awake(True)
    bad, t = [], time.time()
    print(f"\n{len(ks)} film{'s' * (len(ks) > 1)}. To stop, press Ctrl+C or close this window; next time it goes on from there.\n", flush=True)
    try:
        for k in ks:
            try:
                test(k) if probe else film(k)
            except Exception as e:                                    # the others still get their turn
                bad.append(TABLE[k]["name"])
                print(f"\n\n{TABLE[k]['name']} FAILED: {type(e).__name__}: {e}\n", flush=True)
                with (KIT / "error.txt").open("a", encoding="utf-8") as o:
                    import traceback
                    o.write(f"{time.strftime('%Y-%m-%d %H:%M')} {TABLE[k]['name']}\n{traceback.format_exc()}\n")
    except KeyboardInterrupt:
        print("\n\nStopped. What was drawn so far is kept; choose the same film again to go on.", flush=True)
        return True
    finally:
        awake(False)
    if not probe:
        print(f"Done in {(time.time() - t) / 60:.0f} minutes. The films are in\n   {FILMS}" if not bad else f"{len(bad)} film(s) failed: {', '.join(bad)}. What went wrong is written in error.txt. Try them once more; the others are in\n   {FILMS}", flush=True)
    return True


def main():
    if WINDOWS:
        k = _kernel()                                                 # a click into the window must not hold everything up ("quick edit")
        k.GetConsoleMode.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
        k.SetConsoleMode.argtypes = [ctypes.c_void_p, ctypes.c_ulong]
        h, m = k.GetStdHandle(-10), ctypes.c_ulong()
        if k.GetConsoleMode(h, ctypes.byref(m)):
            k.SetConsoleMode(h, m.value & ~0x40 | 0x80)
    words = [w.lower() for w in sys.argv[1:]]
    if words:
        if not run(words):
            print("Not understood:", *words)
        return
    while True:
        menu()
        try:
            words = input("\n  Your choice, then Enter: ").lower().replace(",", " ").replace(";", " ").split()
        except (EOFError, KeyboardInterrupt):
            return
        if words and words[0] in ("q", "quit", "exit"):
            return
        if words and not run(words):
            print("\n  That was not understood. Type numbers from the list, A, T or Q.")
        elif words and words[0] in ("t", "test"):                     # else the list of films would push the times out of the window
            try:
                input("  Press Enter to go back to the list of films. ")
            except (EOFError, KeyboardInterrupt):
                return


if __name__ == "__main__":
    mp.freeze_support()
    main()
