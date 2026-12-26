"""Makes the flight engine ready: once, before the first film that flies over the town.

    python setup_engine.py            unpacks the world and compiles the engine for this computer
    python setup_engine.py --check    only says what is there and what is missing

It needs a C++ compiler: g++ or clang++ (Linux, macOS), g++ of MinGW-w64 (Windows). README.md says how to get one.
Nothing outside this folder is touched, and nothing goes over the network. Films without the flight engine do not need this step."""
import hashlib
import os
import platform
import shutil
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parent
DATA, ENGINE = REPO / "data", REPO / "engine" / "drone"
WINDOWS, MAC = os.name == "nt", sys.platform == "darwin"
KINDS = dict(plain=[], fold=["-DFOLD"], sheet=["-DSHEET"])                # see engine/drone/fpv.cpp
SOURCES = [p for k in ("*.cpp", "*.h") for p in sorted(ENGINE.glob(k))]
END = ".dll" if WINDOWS else ".dylib" if MAC else ".so"
FILES = 22                                                                # so many files has the world
GET = ("Get MinGW-w64, for example with\n      winget install BrechtSanders.WinLibs.POSIX.UCRT\n   then open a new window and try again."
       if WINDOWS else "Install it with\n      xcode-select --install" if MAC else "Install it, for example with\n      sudo apt install g++")


class Trouble(Exception):
    pass


def world():
    """data/world.tar.xz.part1, .part2 ... -> engine/drone/world"""
    to = ENGINE / "world"
    if len(list(to.glob("*"))) == FILES:
        print("world: is there already")
        return
    parts = sorted(DATA.glob("world.tar.xz.part*"), key=lambda p: int(p.name.rsplit("part", 1)[1]))
    if not parts:
        raise Trouble(f"The packed world is missing: {DATA / 'world.tar.xz.part1'}. Get the whole repository again (git clone, or the zip file).")
    if shutil.disk_usage(REPO).free < 4e8:
        raise Trouble("There is not enough space on this disk: the unpacked world needs 300 MB.")
    print("world: unpacking 290 MB ...", flush=True)
    want, digest = (DATA / "world.sha256").read_text().split()[0], hashlib.sha256()
    with tempfile.TemporaryDirectory(dir=ENGINE) as tmp:
        whole = Path(tmp) / "world.tar.xz"
        with whole.open("wb") as o:
            for p in parts:
                b = p.read_bytes()
                digest.update(b)
                o.write(b)
        if digest.hexdigest() != want:
            raise Trouble("The packed world is damaged: its checksum is wrong. Download data/ again. (With Git LFS or a proxy in between, look at the sizes of the files in data/.)")
        with tarfile.open(whole, "r:xz") as t:
            t.extractall(tmp, filter="data")
        if len(list((Path(tmp) / "world").glob("*"))) != FILES:
            raise Trouble("The packed world does not hold what it should. Download data/ again.")
        shutil.rmtree(to, ignore_errors=True)
        (Path(tmp) / "world").rename(to)
    print("world: ready")


def compiler():
    for name in ([os.environ["CXX"]] if os.environ.get("CXX") else ["g++", "clang++"]):
        exe = shutil.which(name)
        if exe:
            return exe
    raise Trouble(f"No C++ compiler was found (g++ or clang++).\n   {GET}\n   If it lies in an unusual place, say where:  CXX=/path/to/g++")


def flags():
    x86 = platform.machine().lower() in ("x86_64", "amd64")
    if WINDOWS:                                                           # everything in one file, and no aligned vector moves: Windows does not keep the stack aligned for them
        return ["-O3", "-march=x86-64-v3", "-ffast-math", "-fno-finite-math-only", "-shared", "-static", "-std=c++17", "-s", "-Wa,-muse-unaligned-vector-move"]
    return ["-O3", *(["-march=native"] if x86 or not MAC else []), "-ffast-math", "-fno-finite-math-only", "-shared", "-fPIC", "-std=c++17"]


def stamp(command):
    return hashlib.sha256(b"".join(p.read_bytes() for p in SOURCES) + " ".join([*command, platform.node(), platform.processor()]).encode()).hexdigest()


def engines():
    exe = compiler()
    for kind, more in KINDS.items():
        out, note = ENGINE / f"flight_{kind}{END}", ENGINE / f"flight_{kind}.stamp"
        what = [exe, *flags(), *more]
        if out.exists() and note.exists() and note.read_text() == stamp(what):
            print(f"engine {kind}: is there already")
            continue
        print(f"engine {kind}: compiling ...", flush=True)
        r = subprocess.run([*what, "fpv.cpp", "-o", out.name], cwd=ENGINE, capture_output=True, text=True)
        if r.returncode:
            raise Trouble(f"The engine could not be compiled with {exe}:\n{r.stderr[-1500:]}")
        note.write_text(stamp(what))


def missing():
    """What is not ready yet, in words."""
    out = [] if len(list((ENGINE / "world").glob("*"))) == FILES else ["the world (engine/drone/world)"]
    return out + [f"engine/drone/flight_{k}{END}" for k in KINDS if not (ENGINE / f"flight_{k}{END}").exists()]


def main():
    if sys.argv[1:] in (["-h"], ["--help"]):
        print(__doc__)
        return 0
    if sys.argv[1:] == ["--check"]:
        print("Missing: " + ", ".join(missing()) if missing() else "Everything is ready.")
        return int(bool(missing()))
    try:
        world()
        engines()
    except Trouble as e:
        print(f"\n{e}", file=sys.stderr)
        return 1
    print("\nThe flight engine is ready. See the films:  python render.py list")
    return 0


if __name__ == "__main__":
    sys.exit(main())
