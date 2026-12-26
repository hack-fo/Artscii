"""Python side of the drone renderer: the world, the lens, the light, the letters."""
import ctypes as ct, json, math, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)).replace(os.sep, '/')
W_ = HERE + '/world/'                                               # the world, unpacked by setup_engine.py
FONT = os.environ.get('XMAS_FONTS', os.path.dirname(HERE) + '/fonts') + '/DejaVuSansMono-Bold.ttf'
LIB = HERE + '/flight_' + os.environ.get('XMAS_ENGINE', 'plain') + dict(win32='.dll', darwin='.dylib').get(sys.platform, '.so')      # plain, fold or sheet: see fpv.cpp
class NotReady(Exception): pass
if not (os.path.exists(LIB) and os.path.exists(W_ + 'town_v.npy')): raise NotReady('The flight engine is not ready on this computer yet. Run this once:   python setup_engine.py')
lib = ct.CDLL(LIB); F, I = ct.c_float, ct.c_int; FP, IP, BP = ct.POINTER(F), ct.POINTER(I), ct.POINTER(ct.c_ubyte)
lib.looknames.restype = ct.c_char_p; NAMES = {n: i for i, n in enumerate(lib.looknames().decode().split())}; lib.height.restype = F; lib.height.argtypes = [F, F]
lib.light_buffer.restype = lib.depth_buffer.restype = FP; lib.mat_buffer.restype = BP
KEEP = []
def fp(a): a = np.ascontiguousarray(a, np.float32); KEEP_NOW.append(a); return a.ctypes.data_as(FP)
KEEP_NOW = []
def hold(a, t): a = np.ascontiguousarray(a, t); KEEP.append(a); return a.ctypes.data_as({np.float32: FP, np.int32: IP, np.uint8: BP}[t])
lib.add_layer.argtypes = [FP, FP, I, I, F, F, F, I]; lib.hole.argtypes = [I, F, F, F, F]; lib.set_town.argtypes = [BP, BP, I, FP, I]; lib.set_things.argtypes = [I, FP, IP, FP, IP, FP, I, I, I, F]; lib.move_things.argtypes = [I, FP]; lib.set_bend.argtypes = [FP]; lib.set_detail.argtypes = [F, F]
lib.dot_colours.argtypes = [FP, I]; lib.extras.argtypes = [I, FP, FP, F]; lib.sealevel.argtypes = [F]
SHEET = hasattr(lib, 'bend_size'); NB = 14                         # only the engine "sheet" can roll the town up and cut it into slices
if SHEET: lib.world_quads.argtypes = [FP, I, FP, I, I, F, F]; lib.set_slices.argtypes = [FP, I]; NB = lib.bend_size()
lib.type_init.argtypes = [I, I, I, I, FP, I, IP, I]; lib.moment.argtypes = [FP, FP, FP, FP, I, FP, I, FP, I, FP, I, I, I, I, F]; lib.letters.argtypes = [FP, BP]; lib.canvas.argtypes = [I, I]

# ---------------------------------------------------------------- letters
GLYPHS = " .,:;'`\"^~-_=+*!|/\\()[]{}<>?iltfjrvxzcsunoeaymwkhdbpqXYZUCLJTVFPAEKHDRNGQOSBMW#%&$@░▒▓█▄▀▌▐■"
RAMP = dict(SKY=" .'`:-", GRASS=" .,;'\"vyrVYwWM", ROCK=" .:;/\\%xXK&#@", ROAD=" .:-=+oxO#@", WATER=" .-~_=+oesaO%#@", WALL=" .:!|iIlH[#HNM@", ROOF=" .-=/\\+xX%#@", LIGHT=" .:*oO0%#@█", METAL=" .:=|+HN#%@", FOLK=" .:;+xoO&%#M@", AURORA=" .:'|!iltfjX", FX=" .'*+oO%#@█", WIRE=" .-+=/\\|xX#@")
ORDER = ['SKY', 'GRASS', 'ROCK', 'ROAD', 'WATER', 'WALL', 'ROOF', 'LIGHT', 'METAL', 'FOLK', 'AURORA', 'FX', 'WIRE']
class Type:
    now = None
    def __init__(s, cw=8, ch=16, size=None, glyphs=GLYPHS, sx=None, sy=None):
        s.cw, s.ch = cw, ch; s.sx = sx or cw // 2; s.sy = sy or ch // 2; k = 4; size = size or ch * .86
        f = ImageFont.truetype(FONT, int(round(size * k))); a = np.zeros((len(glyphs), ch, cw), np.float32); asc, desc = f.getmetrics()
        for i, g in enumerate(glyphs):
            if g in '█▄▀▌▐░▒▓■':
                m = np.zeros((ch, cw), np.float32); y, x = np.mgrid[:ch, :cw]
                if g == '█': m[:] = 1
                elif g == '▄': m[ch // 2:] = 1
                elif g == '▀': m[:ch // 2] = 1
                elif g == '▌': m[:, :cw // 2] = 1
                elif g == '▐': m[:, cw // 2:] = 1
                elif g == '■': m[ch // 4:ch - ch // 4, 1:cw - 1] = 1
                else: p = max(2, cw // 4); q = ((x // (p // 2 or 1)) + (y // (p // 2 or 1))) % (4 if g == '░' else 2 if g == '▒' else 4); m[:] = (q == 0) if g != '▓' else (q != 0)
                a[i] = m; continue
            im = Image.new('L', (cw * k, ch * k)); d = ImageDraw.Draw(im); b = f.getbbox(g); w = f.getlength(g); d.text(((cw * k - w) / 2, (ch * k - (asc + desc)) / 2), g, font=f, fill=255); a[i] = np.asarray(im.resize((cw, ch), Image.BOX), np.float32) / 255
        s.atlas = np.ascontiguousarray(np.clip(a * 1.08, 0, 1)); mean = s.atlas.mean((1, 2)); lv = 64; s.ramp = np.zeros((len(ORDER), lv, 3), np.int32)
        for m, n in enumerate(ORDER):
            c = [glyphs.index(g) for g in RAMP[n] if g in glyphs]; c = sorted(set(c), key=lambda i: mean[i]); mm = mean[c]; top = mm[-1]
            for l in range(lv): q = np.argsort(np.abs(mm - top * ((l + .5) / lv) ** 1.05), kind='stable'); near = [c[i] for i in q[:3] if abs(mm[i] - mm[q[0]]) < .055 + .02 * l / lv]; s.ramp[m, l] = [near[0], near[1 % len(near)], near[2 % len(near)]]
        s.n = len(glyphs); s.levels = lv; s.w, s.h = 1080 // cw * s.sx, 1920 // ch * s.sy
    def use(s):
        if Type.now is not s: lib.type_init(s.cw, s.ch, s.sx, s.sy, s.atlas.ctypes.data_as(FP), s.n, s.ramp.ctypes.data_as(IP), s.levels); Type.now = s
        return s

# ---------------------------------------------------------------- the world
TOWN = json.load(open(W_ + 'town.json')); PLACES = json.load(open(W_ + 'places.json')) if os.path.exists(W_ + 'places.json') else {}
def L_(n, mm='r'): return np.load(W_ + n + '.npy', mmap_mode=None)
def town(back=True):
    """the real town, and the islands around it"""
    lib.clear_layers(); h, sdf = L_('town_h'), L_('town_sdf'); n = 0
    if back: far(hole=True); n = 1
    lib.add_layer(hold(h, np.float32), hold(sdf, np.float32), h.shape[0], h.shape[1], TOWN['x0'], TOWN['z0'], TOWN['cell'], 0)
    lamps = L_('town_lamps'); lib.set_town(hold(L_('town_kind'), np.uint8), hold(L_('town_lamp'), np.uint8), 4096, hold(lamps, np.float32), len(lamps))
    v, k, a, st, b = (L_('town_' + q) for q in ('v', 'n', 'a', 'start', 'ball')); info = L_('town_info')
    water(); lib.set_things(0, hold(v.reshape(-1, 15), np.float32), hold(k, np.int32), hold(a, np.float32), hold(st, np.int32), hold(b, np.float32), len(b), len(k), len(info), 9000.)
def far(hole=False):
    p = PLACES['isles']; h = L_('isles_h'); lib.add_layer(hold(h, np.float32), None, h.shape[0], h.shape[1], p['x0'], p['z0'], p['cell'], 0); lib.extras(0, hold(L_('isles_glow'), np.float32), None, 0.)
    if hole: m = 60; lib.hole(0, TOWN['x0'] + m, TOWN['x0'] + 7200 - m, TOWN['z0'] + m, TOWN['z0'] + 7200 - m)
def place(name, back=True):
    lib.clear_layers(); lib.set_town(None, None, 0, None, 0); lib.drop_things(0); p = PLACES[name]; h = L_(name + '_h')
    if back: far(); m = 90; lib.hole(0, p['x0'] + m, p['x0'] + h.shape[1] * p['cell'] - m, p['z0'] + m, p['z0'] + h.shape[0] * p['cell'] - m)
    lib.add_layer(hold(h, np.float32), None, h.shape[0], h.shape[1], p['x0'], p['z0'], p['cell'], 0)
    if name == 'lake': lib.extras(1 if back else 0, None, hold(L_('lake_sd'), np.float32), p['level'])
def water(half=9000., cell=60.):
    n = int(2 * half / cell); lib.add_layer(hold(np.zeros((n, n)), np.float32), None, n, n, -half, -half, cell, 1)          # only seen when the world is bent
ground = lambda x, z: float(lib.height(x, z))

# ---------------------------------------------------------------- the lens
def unit(v): v = np.asarray(v, float); return v / max(np.linalg.norm(v), 1e-12)
def basis(f, roll=0., up=(0, 1, 0)):
    f = unit(f); r = np.cross(f, up); r = unit(r) if np.linalg.norm(r) > 1e-6 else np.array([1., 0, 0]); u = np.cross(r, f); c, s = math.cos(roll), math.sin(roll); return np.stack([r * c + u * s, u * c - r * s, f])
def aim(yaw, pitch): return np.array([math.sin(yaw) * math.cos(pitch), math.sin(pitch), -math.cos(yaw) * math.cos(pitch)])       # yaw 0: north; turning right goes east
class Eye:
    """fov: half the angle seen across the width, degrees; k: 0 ordinary lens, 1 action camera"""
    def __init__(s, p, to=None, yaw=0., pitch=0., roll=0., fov=45., k=1., R=None, cx=.5, cy=.5): s.p = np.asarray(p, float); f = unit(np.asarray(to, float) - s.p) if to is not None else aim(yaw, pitch); s.R = basis(f, roll) if R is None else R; s.fov, s.k, s.cx, s.cy = fov, k, cx, cy
    def pack(s, w, h): t = math.radians(s.fov); foc = w / 2 * (s.k + math.cos(t)) / ((1 + s.k) * math.sin(t)); return np.array([*s.p, *s.R.ravel(), foc, s.k, w * s.cx, h * s.cy], np.float32)

# ---------------------------------------------------------------- the light
class Look(dict):
    def __init__(s, *a, **k): super().__init__(*a, **k)
    def but(s, **k): q = Look(s); q.update(k); return q
    def pack(s):
        v = np.zeros(len(NAMES), np.float32)
        for n, x in s.items():
            if isinstance(x, (tuple, list, np.ndarray)):
                for i, c in enumerate(x): v[NAMES[{'M': 'MX MY MZ', 'MC': 'MR MG MB', 'A': 'AR AG AB', 'G': 'GR GG GB', 'F': 'FR FG FB', 'AU1': 'AU1R AU1G AU1B', 'AU2': 'AU2R AU2G AU2B', 'Z': 'ZR ZG ZB', 'H': 'HR HG HB', 'WI': 'WIR WIG WIB', 'SH': 'SHCR SHCG SHCB', 'CO': 'COR COG COB', 'SEA': 'SEAR SEAG SEAB', 'RM': 'RMR RMG RMB'}[n].split()[i]]] = c
            elif n in NAMES: v[NAMES[n]] = x
        return v
def mixlook(a, b, t): return Look({k: (tuple(np.asarray(a.get(k, 0 if np.isscalar(b.get(k, 0)) else (0, 0, 0)), float) * (1 - t) + np.asarray(b.get(k, a.get(k)), float) * t) if not np.isscalar(a.get(k, b.get(k))) else a.get(k, 0) * (1 - t) + b.get(k, a.get(k, 0)) * t) for k in {**a, **b}})
NIGHT = Look(M=unit((-.45, .55, .55)), MC=(.10, .13, .22), A=(.030, .042, .085), G=(.018, .016, .022), LAMP=1.15, WIN=1.5, WINP=1., FOG=.055, F=(.020, .030, .070), FLOOD=1., WAVE=1., REFL=1., Z=(.006, .010, .034), H=(.045, .060, .135), STARS=.9, AU1=(.10, 1., .42), AU2=(.45, .16, .95), SEA=(.010, .022, .040), GRASS=1., HOURS=12., MINUTES=0., MISTY=30.)
STYLE = dict(expo=1.7, satur=1.18, hue=0., shape=1., paper=.42, lift=.03, calm=1., gamma=2.1, pal=0., bloom=1., punch=1., fine=1.)
def shot(eye, look=NIGHT, spec=None, lights=(), shells=(), lines=(), people=(), typ=None, style=None, reflect=True, sea=0., bend=None, detail=1., far_=90000., out=None, raw=False, slices=None):
    t = (typ or Type.now).use(); KEEP_NOW.clear(); B = np.zeros(NB, np.float32); q_ = np.asarray(bend if bend is not None else (0, 0, 0, 0, -1, 0, 1e9, 4.2, 0, 0, 40, 0, .02, 0), np.float32); B[:len(q_)] = q_; lib.set_bend(fp(B)); lib.set_detail(detail, far_)
    if SHEET: sl = np.zeros(0, np.float32) if slices is None else np.asarray(slices, np.float32); lib.set_slices(fp(sl), len(sl))
    arr = lambda a, n: np.asarray(a, np.float32).reshape(-1, n) if len(a) else np.zeros((0, n), np.float32); a, b, c, d = arr(lights, 8), arr(shells, 18), arr(lines, 14), arr(people, 10); sp = np.zeros(32, np.float32) if spec is None else np.asarray(spec, np.float32)
    lib.moment(fp(eye.pack(t.w, t.h)), fp(look.pack()), fp(sp), fp(a), len(a), fp(b), len(b), fp(c), len(c), fp(d), len(d), t.w, t.h, int(reflect), sea)
    if raw: return light()
    return letters(style, out)
def light(): t = Type.now; return np.ctypeslib.as_array(lib.light_buffer(), (t.h, t.w, 3))
def depth(): t = Type.now; return np.ctypeslib.as_array(lib.depth_buffer(), (t.h, t.w))
def material(): t = Type.now; return np.ctypeslib.as_array(lib.mat_buffer(), (t.h, t.w))
def letters(style=None, out=None):
    st = {**STYLE, **(style or {})}; out = np.zeros((1920, 1080, 3), np.uint8) if out is None else out; q = np.array([st[k] for k in ('expo', 'satur', 'hue', 'shape', 'paper', 'lift', 'calm', 'gamma', 'pal', 'bloom', 'punch', 'fine')], np.float32); lib.letters(q.ctypes.data_as(FP), out.ctypes.data_as(BP)); return out
def forget(): lib.forget()
def sheet(pics, path, cols=5, w=360):
    h = w * 16 // 9; rows = (len(pics) + cols - 1) // cols; im = Image.new('RGB', (cols * w, rows * h))
    for i, p in enumerate(pics): im.paste(Image.fromarray(p).resize((w, h), Image.LANCZOS), (i % cols * w, i // cols * h))
    im.save(path, quality=92); return path
def rawpic(expo=1.7, gamma=2.1):
    a = light() * expo; a = a * (2.51 * a + .03) / (a * (2.43 * a + .59) + .14); return (np.clip(a, 0, 1) ** (1 / gamma) * 255).astype(np.uint8)
def strip(pics, path, h=960):
    ims = [Image.fromarray(p).resize((int(p.shape[1] * h / p.shape[0]), h), Image.LANCZOS) for p in pics]; im = Image.new('RGB', (sum(i.width for i in ims) + 6 * len(ims), h)); x = 0
    for i in ims: im.paste(i, (x, 0)); x += i.width + 6
    im.save(path, quality=93); return path
