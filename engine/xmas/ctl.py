"""Names for the per-frame control vector the choreography writes and the renderer reads."""
import os

BIG = os.environ.get("XMAS_TYPE", "12") != "9"            # large type that fills the frame, or the small type of the greetings
W, H = 1080, 1920            # picture
CW, CH = {"9": (9, 15), "12": (12, 20), "15": (15, 24)}[os.environ.get("XMAS_TYPE", "12")]      # one character
GX, GY = W // CW, H // CH    # 90 x 96 characters, or 120 x 128
SX, SY = 3, 5                # light samples inside a character
SW, SH = GX * SX, GY * SY    # 270 x 480 or 360 x 640 samples
UNIT = SW / 360              # lengths that are given in samples were measured on the small type
TALL = 1.17 if BIG else 1.   # a taller tree for a tall screen
FULL = 1.15 if BIG else 1.   # fuller boughs
SOFTP, SOFTI = 1.25, .85     # needles: how much more colour goes into the ground, how much less into the stroke
FIRST = os.environ.get("XMAS_FIRST") == "1"                # the first midnight films: plain lamps on the high roofs, and foam that the water does not show
EASE = .4 if BIG else 1.     # how quickly a bough takes on small changes of light
TIERS = 7

_defaults = dict(
    # which shape, and how far between two of them
    SHA=0, SHB=0, MIX=0, MSWIRL=2.5, MBULGE=.25, MSTAG=.6,
    # body
    SCALE=1, BREATH=0, STRETCH=0, WAVE=0, WAVEPH=0, WAVEK=5, TWIST=0, SPIN=0, PUMP=0,
    ROCK=0, BEND=0, TILT=0, TILTD=0, LIFT=0, GROW=1, MOVEX=0, MOVEZ=0,
    # coming apart
    CHUNK=0, CHSPIN=0, CHSEED=0, RAD=0, RING=0, FALL=0, JIT=0, JITPH=0, IMP=0, IMPSW=0, VOX=0, MELT=0, SPLIT=0,
    ORB=0, ORBPH=0, UNSP=0, UNPH=0, THIN=0,
    # words: how far they are written, a hop running through the letters, a gleam running over them
    WRITE=99, HOP=0, HOPPH=-9, GLEAM=0, GLEAMPH=-9,
    # the tree unrolled into an endless wreath to fly through; the tree as stacked rings of light
    TUN=0, TUNPH=0, TUNB=.5, TUNR=1.0, TUNSP=0, TUNW=.55, SLW=1, SLN=22, SLPH=0, ZROT=0, ZPIV=1.18,
    # light
    TREEL=.85, AMB=.10, LG=.42, HEAT=0, GLIT=1, STARF=.4, STARL=1, RIM=.5, HUE=0, SAT=1, SCAN=-9, SCANW=.12, OSC=1, BSC=.56, OGLOW=.0,
    LPAT=0, LPH=0, LLEVEL=1, LBR=1.5, LHUE=0,
    # camera
    YAW=0, PITCH=.10, DIST=3.55, ROLL=0, CX=0, CY=0, TY=1.12, FOV=1.0,
    # picture
    KAL=0, KROT=0, KZOOM=1, TILE=0, GLI=0, GLSEED=0, CHROMA=0, MOS=0, FB=0, FBZ=0, FBR=0,
    ANSI=0, INV=0, FLASH=0, EXPO=1, SCRAM=0, BLOOM=.85, PUNCH=0, SWIRLP=0, TYPE=1, PAPER=.30 if BIG else .17, HALO=.45, LIFTC=.04,
    # world
    BGI=1. if BIG else .0, BGPH=0, BGA=0, BGB=0, BGC=0, FLI=.10, FLPH=0, FLR=1.9, REFL=.30, FOG=.05, SNOW=.35, SNOWPH=0, SNOWX=0, SPARK=0, SPARKT=0,
    CROWD=0, ARMS=.6, JUMP=1, RIG=0, HANG=0, CONE=0,
    # New Year's Eve: how mirror-like a figure is; the city (on, ground level, how tall, clearing in the middle, dancing, lit windows, traffic, where in it we are, how large, water instead of streets in the clearing); the dots a
    # mirror ball throws, and where they have turned to; the hands of the clock
    GLOSS=1, TOWN=0, TOWNY=-2.6, TOWNH=1, TOWNR=2.2, TOWND=0, TOWNW=.42, TOWNV=.5, TOWNX=0, TOWNZ=0, TOWNS=1, WATER=0, SPOTS=0, SPOTPH=0, HOUR=0, MINUTE=0, HANDS=0,
    SUB=0, KICK=0, SNARE=0, HAT=0, LEAD=0, LOUD=0, BEAT=0, FRAME=0,
    # the picture as a sheet of paper: how wide and high it still is, how far it is turned, how far two halves have slid apart and along which line; how many of its rows are wiped (below 0: from the bottom);
    # where it is folded into its own mirror image (off the page: nowhere) and which way that fold runs
    SQX=1, SQY=1, SQR=0, SLASH=0, SLASHA=0, WIPE=0, FOLDV=-9, FOLDR=0,
    # a shock running outwards through the town: how far it has got, how high the houses jump
    SHOCKR=0, SHOCKA=0,
    # which flight of the drone, or which effect, fills the picture behind everything else (0: none, the world is the city or the backdrop)
    AERIAL=0,
    # colour to the very edge, and no grey: what a picture that loses its colour is drained to (1, 1, 1: grey); a soft coloured haze up in the sky, and again in the water;
    # a rain of signs in every cell that is dark, in the colour of TINT (above 1: with a faint sign in every one of them); letters that have grown big stand on clean black, in pure colours
    TINTR=1, TINTG=1, TINTB=1, HAZE=0, RAIN=0, CLEAN=0,
    # the camera that hears the drums (punch.py): closer, roll, shift, bulge, tilt sideways and up, a wave and where it is
    PZ=1, PR=0, PX=0, PY=0, PB=0, PT=0, PU=0, PW=0, PWP=0,
)
NAMES = list(_defaults)
NC = len(NAMES)
IDX = {n: i for i, n in enumerate(NAMES)}
globals().update(IDX)
DEFAULT = [float(v) for v in _defaults.values()]
RINGS = 5      # shock rings alive at once: radius, strength, width
