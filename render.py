"""Draws the films: single pictures, or whole films with all the cores of this computer.

    python render.py                                   a menu
    python render.py list                              every film: name, length, song, what it still needs
    python render.py picture <film> 100 850 12.5s      single pictures, by number or by time    -> pictures/
    python render.py film <film> [film ...]            whole films                              -> films/
    python render.py film <film> out.mp4               one film, with a file name of your own
    python render.py test <film>                       two seconds of a film, and how long the whole film would take

    --cores 4            film, test: so many pictures at a time; without it: as many as the computer can take
    --part 10-14         film: only from second 10 to second 14
    --name "Ada"         the name in a Christmas greeting
    --out folder         picture: where the pictures go
    --like finished.mp4  picture: how close it is to the same picture of a finished film (dB); --pair also puts both side by side

A film that was stopped (Ctrl+C) goes on from there the next time. Nothing goes over the network, and nothing outside this folder is written,
unless you name another place."""
import argparse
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

REPO = Path(__file__).resolve().parent
sys.path.insert(0, str(REPO / "engine"))
import films as Y                                                         # noqa: E402  (engine/films.py: which films there are)
from films import Missing                                                 # noqa: E402

FILMS, WORK = REPO / "films", REPO / "work"
WINDOWS, MAC = os.name == "nt", sys.platform == "darwin"
SR, W, H = 48000, 1080, 1920
COLOUR = ["-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709"]
HIDDEN = dict(creationflags=0x08000000) if WINDOWS else {}                # helpers without a window of their own
ENCODER = .3                                                              # GB: what writing the pictures into a file costs on top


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
    if MAC:                                                               # what is free there says little; six tenths of all there is
        return .6 * os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES") / 2 ** 30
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
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 2 ** (30 if MAC else 20)


def awake(on):
    """While films are drawn Windows does not go to sleep by itself."""
    if WINDOWS:
        _kernel().SetThreadExecutionState(0x80000001 if on else 0x80000000)


def crew(gb, cores=None):
    """How many processes draw at the same time."""
    logical = os.cpu_count() or 4
    return max(1, min(cores or (logical - 1 if logical > 4 else logical), 60, int((free_gb() - 1.5) / (gb + ENCODER))))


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
    else:
        os.nice(5)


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
        while left:                                                       # short waits: Windows hears Ctrl+C only in between
            done, left = wait(left, .5, FIRST_COMPLETED)
            for q in done:
                yield q.result()

    def one(self, fn, *job):
        return next(self.each(fn, [job]))


# ==================================================================== drawing (in the processes)
KEEP = {}


def drawer(f):
    if f["name"] not in KEEP:
        KEEP.clear()
        KEEP[f["name"]] = Y.open_film(f)
    return KEEP[f["name"]]


def warm_up(job):
    """Before everybody starts: the shapes are built and the code is compiled once, with pictures from all over the film."""
    f, spots = job
    d = drawer(f)
    n = d.last - d.first
    for j in range(spots):
        d.begin()
        d.picture(min(n - 1, int((j + .5) * n / spots)), 2)
    return dict(n=n, t0=d.t0, t1=d.t1, beat=d.beat, gb=peak_gb())


def run_up(f):
    """How long the run-up of a stretch takes, counted in pictures (most of them are drawn at half the size)."""
    return 0 if f["pages"] else .53 * f["run_up"]


def stretch_of(f, n, p):
    """How many pictures one process draws in one go: enough for the run-up to be worth it, few enough that at the end nobody waits long for the last one."""
    return min(180, max(40, round(math.sqrt(2 * (run_up(f) + 8) * n / p))))


def piece(job):
    """A stretch of the film, nearly without loss."""
    f, a, b, path = job
    d = drawer(f)
    tmp = path + ".part.mp4"
    e = subprocess.Popen([Y.ffmpeg(), "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "gbrp", "-s", f"{W}x{H}", "-r", str(f["fps"]), "-i", "-",
                          "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p,setsar=1", "-c:v", "libx264", "-preset", "veryfast", "-crf", "12", "-maxrate", "160M", "-bufsize", "240M",
                          "-profile:v", "high", "-level", "4.2", "-g", str(f["fps"] * 2), "-bf", "2", "-threads", "1", "-x264-params", "open-gop=0:aq-mode=3", *COLOUR, tmp], stdin=subprocess.PIPE, **HIDDEN)
    t = [time.time()]
    d.begin()
    for i in range(a, b):
        e.stdin.write(d.picture(i).tobytes())
        t.append(time.time())
    e.stdin.close()
    if e.wait():
        raise RuntimeError("ffmpeg could not write " + path)
    os.replace(tmp, path)
    each = (t[-1] - t[1]) / max(1, b - a - 1)                             # the first picture of a stretch also pays for the run-up
    return b - a, each, max(0., t[1] - t[0] - each)


# ==================================================================== too many flashes in a second are evened out
def ff(*a, **k):
    subprocess.run([Y.ffmpeg(), "-y", "-v", "error", *map(str, a)], check=True, **HIDDEN, **k)


def reader(listing):
    return subprocess.Popen([Y.ffmpeg(), "-v", "error", "-f", "concat", "-safe", "0", "-i", listing.name, "-map", "0:v:0", "-pix_fmt", "yuv420p", "-fps_mode", "passthrough", "-f", "rawvideo", "-"],
                            stdout=subprocess.PIPE, bufsize=0, cwd=str(listing.parent), **HIDDEN)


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


def cells(listing):
    """The light of 4 x 7 parts of every picture."""
    import numpy as np
    size, rows, out = W * H * 3 // 2, H / 7, []
    part = np.zeros((7, H), np.float32)
    for i in range(7):
        j = np.arange(H)
        part[i] = np.clip(np.minimum((i + 1) * rows, j + 1) - np.maximum(i * rows, j), 0, 1) / rows
    p = reader(listing)
    for y in pictures(p.stdout, size):
        x = np.frombuffer(y, np.uint8, W * H).reshape(H, 4, W // 4).mean(2, dtype=np.float32)
        for _ in range(2):                                                # twice: the delivered films were evened out with these numbers
            x = (np.minimum(x, 235.85) - 16) * (255 / 219)
        out.append(np.clip(np.round(part @ x), 0, 255).ravel())
    if p.wait():
        raise RuntimeError("the stretches could not be read")
    return (np.array(out) / 255.) ** 2.2


def events(v, fps):
    """The pictures in which a quarter of the frame gets brighter: as a flash of the whole picture, and counting whatever something that moves causes as well."""
    import numpy as np
    n, m = v.shape
    ups, dns, lo, hi, state = np.zeros((n, m), bool), np.zeros((n, m), bool), v[0].copy(), v[0].copy(), np.zeros(m)
    for i in range(1, n):
        x = v[i]
        lo, hi = np.minimum(lo, x), np.maximum(hi, x)
        up, dn = (state <= 0) & (x - lo >= .10) & (lo < .8), (state >= 0) & (hi - x >= .10)
        ups[i], dns[i] = up, dn
        state = np.where(up, 1, np.where(dn, -1, state))
        hi, lo = np.where(up | dn, x, hi), np.where(up | dn, x, lo)
    win, out = max(2, round(fps / 15)), []
    for fall in (dns, np.zeros_like(dns)):
        ev, i = [], 0
        while i < n:
            if ups[i:i + win].any(0).mean() - fall[i:i + win].any(0).mean() >= .25:
                ev.append(i)
                i += win
            else:
                i += 1
        out.append(np.array(ev, int))
    return out


def gains(v, fps, most=3, move=4):
    """How much of its light every picture keeps, so that no second has more than `most` flashes."""
    import numpy as np
    n = len(v)
    g = np.ones(n)
    for _ in range(400):
        a, b = events(v * g[:, None], fps)
        bad = [(ev, t) for ev, cap in ((a, most), (b, move)) for t in ev if ((ev >= t) & (ev < t + fps)).sum() > cap]
        if not bad:
            break
        ev, t = bad[0]
        e = ev[(ev >= t) & (ev < t + fps)]
        w = v * g[:, None]                                                # the smallest rise of this second is pressed down, and the light comes back smoothly on both sides
        rise = [np.sort((w[min(n - 1, i + 1):i + 4].max(0) if i + 2 < n else w[i]) - w[max(0, i - 6):i + 1].min(0))[-max(1, v.shape[1] // 4):].mean() for i in e]
        i = int(e[int(np.argmin(rise))])
        j1, L = i, w.mean(1)
        while j1 + 1 < n and j1 < i + 8 and L[j1 + 1] >= L[j1] * .97:
            j1 += 1
        x = np.arange(n)
        d = np.where(x < i, i - x, np.where(x > j1, (x - j1) / 2.2, 0))
        g *= 1 - .07 * np.exp(-(d / 2.2) ** 2)
    return g


def finish(f, listing, n, out):
    """All stretches -> the picture as it is delivered. Returns in how much of the film the light was evened out."""
    import numpy as np
    if f["even_out"]:
        v = cells(listing)
        if len(v) != n:
            raise RuntimeError(f"{len(v)} pictures instead of {n}")
        keep, quality = np.clip(gains(v, f["fps"]), 0, 1) ** (1 / 2.2), ["-crf", "18", "-maxrate", "22M", "-bufsize", "44M"]
    else:
        keep, quality = np.ones(n), ["-crf", "19", "-maxrate", "45M", "-bufsize", "67M"]
    lut = (lambda s: np.clip(np.round(16 + (np.arange(256) - 16) * s), 0, 255).astype(np.uint8)), (lambda s: np.clip(np.round(128 + (np.arange(256) - 128) * s), 0, 255).astype(np.uint8))
    r = reader(listing)
    e = subprocess.Popen([Y.ffmpeg(), "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "yuv420p", "-s", f"{W}x{H}", "-r", str(f["fps"]), "-color_range", "tv", *COLOUR, "-i", "-", "-c:v", "libx264", "-preset", "fast",
                          *quality, "-profile:v", "high", "-level", "4.2", "-g", str(2 * f["fps"]), "-bf", "2", "-pix_fmt", "yuv420p", "-x264-params", "open-gop=0:aq-mode=3", *COLOUR,
                          "-movflags", "+faststart", str(out)], stdin=subprocess.PIPE, bufsize=0, **HIDDEN)
    size, ny = W * H * 3 // 2, W * H
    i = 0
    try:
        for mv in pictures(r.stdout, size):
            a, s = np.frombuffer(mv, np.uint8), keep[min(i, n - 1)]
            if s < .995:
                o = np.empty(size, np.uint8)
                np.take(lut[0](s), a[:ny], out=o[:ny])
                np.take(lut[1](s), a[ny:], out=o[ny:])
                data = memoryview(o)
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
    return float((keep < .987).mean())


# ==================================================================== the song
def stretch(song, t0, t1):
    """The whole song, and what plays from t0 to t1 (seconds)."""
    import numpy as np
    raw = subprocess.run([Y.ffmpeg(), "-v", "error", "-i", str(Y.song(song)), "-map", "0:a:0", "-ar", str(SR), "-ac", "2", "-f", "s16le", "-"], stdout=subprocess.PIPE, check=True, **HIDDEN).stdout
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
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(np.round(x).astype(np.int16).tobytes())


def sound(f, r, first, n, video, out, work):
    """Lays the song under the finished picture. plain: faded in and out (fade, tail); round, ring: for films that start again where they end,
    the last beat melts into the beat before the first note; soft: a very loud song, lowered and held under -1.5 dBFS, so that nothing crackles."""
    import numpy as np
    fps = f["fps"]
    t0, wav, aac = r["t0"] + first / fps, work / "a.wav", work / "a.m4a"
    how = f["sound"] if n == r["n"] else "plain"
    t1 = r["t1"] if n == r["n"] else t0 + n / fps
    if how == "round":
        x, _ = stretch(f["song"], 0, 0)
        i, m, q = round(t0 * SR), round(n / fps * SR), round(r["beat"] * SR)
        y, u = x[i:i + m].astype(np.float64), np.linspace(0, 1, q)[:, None]
        y[-q:] = y[-q:] * np.cos(u * np.pi / 2) + x[i - q:i] * np.sin(u * np.pi / 2)
        store(np.clip(y, -32700, 32700), wav)
        return ff("-i", video, "-i", wav, "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy", "-c:a", "aac", "-b:a", "320k", "-movflags", "+faststart", out)
    if how == "ring":
        _, x = stretch(f["song"], t0 - r["beat"], t0 + n / fps)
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
    fade = f"afade=t=in:st=0:d={a}:curve=qsin,afade=t=out:st={max(0, n / fps - b):.3f}:d={b}:curve=qsin"
    if how == "soft":
        src, extra, fade = wav, ["-aac_tns", "0"], "volume=-6.0dB,alimiter=limit=0.84:level=disabled:latency=1," + fade
    else:
        ff("-i", wav, "-c:a", "aac", "-b:a", f["rate"], aac)
        src, extra = aac, []
    ff("-i", video, "-i", src, "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy", "-af", fade, "-c:a", "aac", *extra, "-b:a", "320k", "-ar", str(SR), "-movflags", "+faststart", "-shortest", out)


# ==================================================================== one film from beginning to end
SHOWN = [-1]


def bar(x, text):
    if sys.stdout.isatty():
        print(f"\r   [{'#' * int(36 * x):36s}] {100 * x:3.0f}%   {text:44s}", end="", flush=True)
    elif int(10 * x) != SHOWN[0]:                                         # into a file: a line now and then
        SHOWN[0] = int(10 * x)
        print(f"   {100 * x:3.0f}%   {text}", flush=True)


def spoken(seconds):
    m = seconds / 60
    return "less than a minute" if m < .8 else f"about {m:.0f} minute{'s' * (round(m) != 1)}" if m < 90 else f"about {m / 60:.1f} hours"


def film(f, part=None, to=None, cores=None):
    """Draws a film. part: (first picture, how many). to: the file, if not films/<name>.mp4. Returns what was measured."""
    Y.ready(f)
    name = f["name"] + (f"_{f['options']['XMAS_NAME'].replace(' ', '_')}" if f["options"].get("XMAS_NAME") else "") + (f"_{part[0]}_{part[0] + part[1]}" if part else "")
    name = "".join(c if c.isalnum() or c in "_-." else "_" for c in name)
    out, work = Path(to).resolve() if to else FILMS / f"{name}.mp4", WORK / name
    if out.exists() and not part:
        print(f"{name}: is there already, so it is not drawn again. To have it drawn again, move or delete\n   {out}\n", flush=True)
        return None
    need = .3 if part else 1.6 * f["fps"] / 30
    if shutil.disk_usage(REPO).free < need * 1e9:
        raise Missing(f"There is not enough space on this disk: {need:.1f} GB have to be free.")
    if part:
        shutil.rmtree(work, ignore_errors=True)
    work.mkdir(parents=True, exist_ok=True)
    out.parent.mkdir(parents=True, exist_ok=True)
    Y.surroundings(f)
    t = time.time()
    print(f"{name}: getting ready (the first time this takes a few minutes) ...", flush=True)
    try:
        with Pool(1) as one:                                              # in a process of its own, so that its memory is free again
            r = one.one(warm_up, f, 4 if part else 6 if f["pages"] else 10)
    except BrokenProcessPool:
        raise RuntimeError("the drawing program was stopped by the system. Mostly that is too little memory: 3 GB have to be free") from None
    t1 = time.time()
    first, n = part or (0, r["n"])
    n = min(n, r["n"])
    first = max(0, min(first, r["n"] - n))
    p = crew(1.05 * r["gb"], cores)
    size = max(4, math.ceil(n / p)) if part and n < 40 * p else stretch_of(f, n, p)
    plan = work / "plan.json"                                             # whoever goes on after an interruption cuts the film in the same way
    old = json.loads(plan.read_text()) if plan.exists() else {}
    if old.get("n") == n:
        size = old["size"]
    else:
        for q in work.glob("*.mp4"):
            q.unlink()
        plan.write_text(json.dumps(dict(n=n, size=size)))
    todo = [(f, a, min(a + size, first + n), str(work / f"{a:05d}.mp4")) for a in range(first, first + n, size)]
    left = [q for q in todo if not Path(q[3]).exists()]
    done = start = n - sum(q[2] - q[1] for q in left)
    print(f"{name}: {n} pictures ({n / f['fps']:.0f} seconds), {min(p, max(1, len(left)))} at a time" + (f"; {start} are there from last time" if start else ""), flush=True)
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
        except (BrokenProcessPool, MemoryError, OSError) as e:            # mostly: not enough memory for so many at once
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
    dimmed = finish(f, work / "list.txt", n, work / "video.mp4")
    sound(f, r, first, n, work / "video.mp4", work / "done.mp4", work)
    print(flush=True)
    shutil.move(work / "done.mp4", out)
    shutil.rmtree(work, ignore_errors=True)
    if dimmed:
        print(f"   the light was evened out in {100 * dimmed:.1f}% of the pictures (to hold back more than three flashes in a second; count with tools/flash.py)")
    print(f"{name}: finished in {(time.time() - t) / 60:.1f} minutes, {out.stat().st_size / 1e6:.0f} MB\n   {out}\n", flush=True)
    mean = lambda j: sum(q[j] for q in seen) / max(1, len(seen))
    return dict(ready=t1 - t, each=mean(1), warm=mean(2), end=(time.time() - t3) / n, p=p, n=r["n"])


def test(f, cores=None):
    """Two seconds, and how long the whole film would take here."""
    n = min(Y.length(f), 2 * f["fps"])
    m = film(f, (int(.4 * Y.length(f)), n), cores=cores)
    whole, size = m["n"], stretch_of(f, m["n"], m["p"])
    s = 15 + (m["each"] * whole + m["warm"] * math.ceil(whole / size)) / m["p"] + m["each"] * size / 2 + m["end"] * whole
    print(f"The whole film has {whole} pictures ({whole / f['fps']:.0f} seconds) and would take {spoken(s)} on this computer, {m['p']} pictures at a time.\n"
          f"That is a rough estimate; the first time, a few minutes of getting ready come on top.\n", flush=True)


# ==================================================================== single pictures
def number(word, f):
    """850, or 12.5s"""
    try:
        k = int(float(word[:-1]) * f["fps"]) if word.endswith("s") else int(word)
    except ValueError:
        raise Missing(f'"{word}" is no picture: write a number like 850, or a time like 12.5s.') from None
    if not 0 <= k < Y.length(f):
        raise Missing(f"This film has the pictures 0 to {Y.length(f) - 1} ({Y.length(f) / f['fps']:.1f} seconds).")
    return k


def of_file(path, first, n, fps):
    """Pictures first .. first + n - 1 of a finished file, height x width x (red, green, blue)."""
    import numpy as np
    skip, first = max(-first, 0), max(first, 0)
    r = subprocess.run([Y.ffmpeg(), "-v", "error", "-ss", f"{max((first - .3) / fps, 0):.4f}", "-i", str(path), "-frames:v", str(n - skip), "-vf", "scale=in_color_matrix=bt709:in_range=tv", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                       stdout=subprocess.PIPE, check=True, **HIDDEN)
    return first, np.frombuffer(r.stdout, np.uint8).reshape(-1, H, W, 3)


def close(a, b):
    """dB; 4 x 4 dots are taken together, because a video file is soft in the small and the letters are not."""
    import numpy as np
    s = lambda v: v.reshape(H // 4, 4, W // 4, 4, 3).astype(np.float32).mean((1, 3))
    return 10 * np.log10(255 ** 2 / max(float(((s(a) - s(b)) ** 2).mean()), 1e-6))


def picture(f, words, out, like=None, pair=False):
    Y.ready(f)
    ks = [number(w, f) for w in words]
    t = time.time()
    print(f"{f['name']}: getting ready (the first time this takes a few minutes) ...", flush=True)
    d = Y.open_film(f)
    import numpy as np
    from PIL import Image
    out.mkdir(parents=True, exist_ok=True)
    for k in ks:
        d.begin()
        a = d.picture(k)[[2, 0, 1]].transpose(1, 2, 0)
        path = out / f"{f['name']}_{k:04d}.png"
        Image.fromarray(np.ascontiguousarray(a)).save(path)
        note = ""
        if like:
            j, b = of_file(like, k - 2, 5, f["fps"])
            e = [close(a, v) for v in b]
            i = max(range(len(e)), key=e.__getitem__)
            note = f"   {e[k - j]:.1f} dB from the same picture of the file; closest of its neighbours: picture {j + i} with {e[i]:.1f} dB"
            if pair:
                Image.fromarray(np.concatenate([a, b[k - j]], 1)).save(out / f"{f['name']}_{k:04d}_pair.png")
        print(f"{path}{note}   ({time.time() - t:.0f} s)", flush=True)


# ==================================================================== what was asked for
def state(f):
    """What is still missing for a film, in one word or two."""
    if (FILMS / f"{f['name']}.mp4").exists():
        return "finished"
    try:
        Y.song(f["song"])
    except Missing:
        return f"needs songs/{f['song']}.*"
    try:
        Y.ready(f)
    except Missing as e:
        return "needs setup_engine.py" if "setup_engine" in str(e) else "needs ffmpeg"
    return "can be drawn"


def table(numbers=False):
    rows, last = [], None
    for i, f in enumerate(Y.films().values(), 1):
        if f["design"] != last:
            last = f["design"]
            rows.append(f"\n designs/{last}: {f['title']}")
        rows.append(f"  {f'{i:3d}  ' if numbers else ''}{f['name']:52s} {Y.length(f) / f['fps']:3.0f} s   {f['song']:14s} {state(f):28s} {'' if numbers else f['about']}".rstrip())
    return "\n".join(rows)


def chosen(words):
    """Films out of names or numbers."""
    F = Y.films()
    names, out = list(F), []
    for w in words:
        a, _, b = w.partition("-")
        if w == "all":
            out += names
        elif w in F:
            out.append(w)
        elif a.isdecimal() and (b.isdecimal() or not _) and 1 <= int(a) <= int(b or a) <= len(names):
            out += names[int(a) - 1:int(b or a)]
        else:
            near = [n for n in names if w.lower() in n]
            raise Missing(f'There is no film "{w}".' + (" Did you mean:\n   " + "\n   ".join(near) if near else " All names:  python render.py list"))
    return [F[n] for n in dict.fromkeys(out)]


def many(fs, do):
    """One film after the other; when one fails, the others still get their turn. Returns how many failed."""
    awake(True)
    bad = []
    try:
        for f in fs:
            try:
                do(f)
            except Missing as e:
                bad.append(f["name"])
                print(f"\n{f['name']}: {e}\n", file=sys.stderr, flush=True)
            except Exception as e:
                bad.append(f["name"])
                import traceback
                with (REPO / "error.txt").open("a", encoding="utf-8") as o:
                    o.write(f"{time.strftime('%Y-%m-%d %H:%M')} {f['name']}\n{traceback.format_exc()}\n")
                print(f"\n{f['name']} FAILED: {type(e).__name__}: {e}\n   More about it is in {REPO / 'error.txt'}\n", file=sys.stderr, flush=True)
    except KeyboardInterrupt:
        print("\n\nStopped. What was drawn so far is kept; start the same film again to go on.", flush=True)
        return 1
    finally:
        awake(False)
    if len(fs) > 1:
        print(f"{len(fs) - len(bad)} of {len(fs)} done." + (f" Not: {', '.join(bad)}" if bad else ""), flush=True)
    return len(bad)


def menu(name=None, cores=None):
    while True:
        print(f"\n  ASCII films\n  -----------{table(True)}\n\n  Type a number to draw a film, several (1 4 7 or 10-12), or \"all\".\n  T and a number draws two seconds and tells how long the film would take. Q quits.")
        try:
            words = input("\n  Your choice, then Enter: ").lower().replace(",", " ").split()
        except (EOFError, KeyboardInterrupt):
            return
        if not words:
            continue
        if words[0] in ("q", "quit", "exit"):
            return
        probe = words[0] in ("t", "test")
        try:
            fs = [named(f, name) for f in chosen(words[probe:])]
        except Missing as e:
            print(f"\n  {e}")
            continue
        many(fs, (lambda f: test(f, cores)) if probe else (lambda f: film(f, cores=cores)))
        try:
            input("  Press Enter to go back to the list. ")
        except (EOFError, KeyboardInterrupt):
            return


def named(f, name):
    return {**f, "options": {"XMAS_NAME": name}} if name and f["name_option"] else f


def main():
    if WINDOWS:
        k = _kernel()                                                     # a click into the window must not hold everything up ("quick edit")
        k.GetConsoleMode.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
        k.SetConsoleMode.argtypes = [ctypes.c_void_p, ctypes.c_ulong]
        h, m = k.GetStdHandle(-10), ctypes.c_ulong()
        if k.GetConsoleMode(h, ctypes.byref(m)):
            k.SetConsoleMode(h, m.value & ~0x40 | 0x80)
    p = argparse.ArgumentParser(prog="render.py", usage="python render.py [list | picture | film | test] ...", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("do", nargs="?", choices=["list", "picture", "film", "test"], help=argparse.SUPPRESS)
    p.add_argument("words", nargs="*", help=argparse.SUPPRESS)
    p.add_argument("--cores", type=int, help=argparse.SUPPRESS)
    p.add_argument("--part", help=argparse.SUPPRESS)
    p.add_argument("--name", help=argparse.SUPPRESS)
    p.add_argument("--out", type=Path, default=REPO / "pictures", help=argparse.SUPPRESS)
    p.add_argument("--like", type=Path, help=argparse.SUPPRESS)
    p.add_argument("--pair", action="store_true", help=argparse.SUPPRESS)
    q = p.parse_intermixed_args()
    if not q.do:
        return menu(q.name, q.cores)
    if q.do == "list":
        print(table())
        return 0
    to = Path(q.words.pop()) if q.do == "film" and len(q.words) > 1 and q.words[-1].lower().endswith(".mp4") else None
    if not q.words:
        raise Missing("Which film?  python render.py list  shows them all.")
    if q.do == "picture":
        if len(q.words) < 2:
            raise Missing("Which picture? For example:  python render.py picture " + q.words[0] + " 100 12.5s")
        fs = chosen(q.words[:1])
    else:
        fs = chosen(q.words)
    if q.name and not any(f["name_option"] for f in fs):
        raise Missing("--name is only for the films christmas_greeting_...")
    fs = [named(f, q.name) for f in fs]
    if q.do == "picture":
        picture(fs[0], q.words[1:], q.out, q.like, q.pair)
        return 0
    if to and len(fs) > 1:
        raise Missing("One file name, but several films.")
    if q.do == "test":
        return int(bool(many(fs, lambda f: test(f, q.cores))))
    if q.part:
        try:
            a, b = (float(v) for v in q.part.split("-"))
            assert 0 <= a < b
        except (ValueError, AssertionError):
            raise Missing("--part is written like this:  --part 10-14  (seconds)") from None
        return int(bool(many(fs, lambda f: film(f, (round(a * f["fps"]), round((b - a) * f["fps"])), to, q.cores))))
    return int(bool(many(fs, lambda f: film(f, to=to, cores=q.cores))))


if __name__ == "__main__":
    mp.freeze_support()
    try:
        sys.exit(main())
    except Missing as e:
        print(e, file=sys.stderr)
        sys.exit(1)
    except ModuleNotFoundError as e:
        if e.name not in ("numpy", "numba", "llvmlite", "PIL", "fontTools"):
            raise
        print(f"The Python package {e.name} is missing. Either the environment is not switched on (README.md, Install), or this was not run yet:\n   python -m pip install -r requirements.txt", file=sys.stderr)
        sys.exit(1)
    except KeyboardInterrupt:
        sys.exit(130)
