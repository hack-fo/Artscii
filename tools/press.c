// press.c - packs a finished Windows program into a much smaller one that unpacks itself. docs/PRESS.md explains how.
//
//   gcc -O3 -march=native -ffp-contract=off -fno-math-errno -o press tools/press.c -lm
//   press in.exe out.exe [-t SECONDS]
//
//   -t SECONDS   look for guessers that suit this one program better; what is found is printed as switches
//                (-m -S -b -e -l) for the next time
//   -r           leave out icon, version and manifest
//   -v           tell more
//   -s FILE      the unpacker (src/unpress.asm)      -d FOLDER  where the pieces go      -n FILE  nasm
//
// The packer guesses the next bit, notes how surprised it is, and learns. The unpacker has to make the very same guesses,
// so every number here comes out exactly as there: plain float arithmetic, step by step in the same order, nothing that
// differs between processors. At the end everything is unpacked again and compared.
#include <math.h>
#include <stdarg.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#ifdef __FAST_MATH__
#error "without -ffast-math, please"
#endif

typedef uint8_t u8; typedef uint16_t u16; typedef uint32_t u32; typedef uint64_t u64;

static void fail(const char *f, ...) { va_list a; va_start(a, f); fputs("press: ", stderr); vfprintf(stderr, f, a); fputc('\n', stderr); exit(1); }
static double seconds(void) { return (double)clock() / CLOCKS_PER_SEC; }

static u8 *load(const char *name, size_t *n) {
    FILE *f = fopen(name, "rb");
    if (!f) fail("cannot read %s", name);
    fseek(f, 0, SEEK_END); *n = (size_t)ftell(f); rewind(f);
    u8 *p = calloc(1, *n + 64);
    if (fread(p, 1, *n, f) != *n) fail("cannot read %s", name);
    fclose(f);
    return p;
}
static const char *folder = ".";
static FILE *create(const char *name) {
    char path[4096];
    snprintf(path, sizeof path, "%s/%s", folder, name);
    FILE *f = fopen(path, "wb");
    if (!f) fail("cannot write %s", path);
    return f;
}
static void save(const char *name, const void *p, size_t n) { FILE *f = create(name); fwrite(p, 1, n, f); fclose(f); }

// ---- the guessers -----------------------------------------------------------------------------------------------
// N guessers, each looks at some of the last eight bytes (its mask) and counts what came next the last times it saw the same.
// Four more say always the same. All answers are weighed and added; which weights count depends on the last bytes too.
enum { MAXN = 24, MAXSETS = 8 };
static struct { int n, sets, bits; float doubt, learn, weight; u32 prime; u8 mask[2][MAXN]; } M = {
    16, 6, 25, .24f, .00096f, .2f, 0x2F0B4C47,
    { { 0x00,0x80,0x40,0xc0,0x49,0x20,0x50,0x0e,0xa2,0x91,0xc4,0x30,0x60,0x90,0x88,0xa0 },             // for code
      { 0xc0,0x10,0x80,0x40,0x84,0x00,0x54,0x83,0x60,0x50,0x98,0x31,0xa0,0x01,0xb0,0xe0 } } };          // for data

static float as_float(u32 i) { float f; memcpy(&f, &i, 4); return f; }
static u32 as_bits(float f) { u32 i; memcpy(&i, &f, 4); return i; }

// The bits of a float, read as a whole number, are nearly its logarithm: 2^23 for every doubling, 1.0 is ONE_BITS.
#define ONE_BITS 1065353216.f
static float as_log(u32 bits) { return (float)(int32_t)bits - ONE_BITS; }

// The weight every guesser starts with. The four that never change their mind say "one" once and "zero" three times, a third
// as loud: together nothing. Their numbers are the bytes of the weight in another order, that is why it is chosen so.
static float first_weight(void) { return as_float((as_bits(M.weight / (float)M.sets) & 0xffff0000) | 0x3f40); }
static void constant(float *x) {
    u32 w = as_bits(first_weight()), one = w << 24 | (w << 8 & 0xff0000) | (w >> 8 & 0xff00) | w >> 24, zero = one << 8 | one >> 24;
    x[0] = as_log(one); x[1] = x[2] = x[3] = as_log(zero);
}

// The logarithm of the odds after n1 ones and n0 zeros. The unpacker divides with the old floating point unit, which may
// be set to 53 or to 64 bits. That could only matter in the last rounding, and here is made sure that it does not.
static float odds(int n1, int n0) {
    double a = (double)M.doubt + n1, b = (double)M.doubt + n0;
    float q = (float)(a / b);
#if defined __x86_64__ && !defined _MSC_VER
    if ((float)((long double)a / (long double)b) != q) fail("%d : %d is rounded differently on some machines; take another -e", n1, n0);
#endif
    return as_log(as_bits(q));
}
enum { FEW = 512 };
static float few[FEW][FEW];                 // one of the counts is always small, so nearly everything can be computed before
static void few_init(void) { for (int a = 0; a < FEW; a++) for (int b = 0; b < FEW; b++) if (a <= 4 || b <= 4) few[a][b] = odds(a, b); }
static inline float odds_fast(int a, int b) { return a >= 0 && b >= 0 && a < FEW && b < FEW && (a <= 4 || b <= 4) ? few[a][b] : odds(a, b); }

// Where a guesser keeps what it knows about this situation. The known bits of this byte only change the last step, so that
// all eight questions about one byte lie close together: that alone makes the unpacker three times as fast.
static inline u32 place(u32 mask, const u8 *now, int bits) {
    u32 h = mask << 24;
    const u8 *p = now;
    for (; mask; mask = mask << 1 & 255) { p--; if (mask >> 7) h = (h ^ *p) * M.prime; }
    return h >> (32 - bits) ^ *now;
}
static inline void count(u16 *q, int bit) { q[bit]++; q[bit ^ 1] = (u16)(q[bit ^ 1] + 3) >> 2; }       // the other kind counts a quarter from now on

// ---- arithmetic coder ------------------------------------------------------------------------------------------
// The packed file is one long binary number between 0 and 1. Every bit narrows the range where it may lie.
typedef struct { u8 *bit; long n, room; u64 low; u32 range; } Out;
typedef struct { const u8 *p; u32 range, code, at; } In;
static int clamp;                           // 1 = never be quite sure. Costs nine bytes in the unpacker, so only if it has to be
static int too_sure;                        // something happened that a guess had ruled out

static void carry(Out *o) { long i = o->n; do i--; while (o->bit[i]++); for (; i < o->n; i++) o->bit[i] &= 1; o->low &= 0xffffffff; }
static void out_bit(Out *o) {
    if (o->n == o->room) o->bit = realloc(o->bit, (size_t)(o->room = o->room * 2 + 65536));
    o->bit[o->n++] = o->low >> 31 & 1;
    o->low = o->low << 1 & 0xffffffff;
    o->range <<= 1;
}
static u32 cut(u32 range, float p) {
    u32 c = (u32)(int64_t)((float)(int64_t)range * p);
    return clamp ? c - (c >> 20) + 1 : c;
}
static void out(Out *o, int bit, float p) {
    if (too_sure) return;
    while (!(o->range >> 31)) out_bit(o);
    u32 c = cut(o->range, p);
    if (c > o->range || (bit ? !c : c == o->range)) { too_sure = 1; return; }
    if (bit) o->range = c;
    else { o->low += c; o->range -= c; }
    if (o->low >> 32) carry(o);
}
static int in_bit(In *i, float p) {
    while (!(i->range >> 31)) { i->code = i->code * 2 + (i->p[i->at >> 3] >> (i->at & 7) & 1); i->at++; i->range <<= 1; }
    u32 c = cut(i->range, p);
    int bit = i->code < c;
    if (bit) i->range = c;
    else { i->code -= c; i->range -= c; }
    return bit;
}
static u8 *out_end(Out *o, size_t *bytes) {
    for (int k = 32; k >= 0; k--) {         // of all numbers in the range the one with most zeros at the end
        u64 m = ((u64)1 << k) - 1, v = (o->low + m) & ~m;
        if (v < o->low + o->range) { o->low = v; break; }
    }
    if (o->low >> 32) carry(o);
    for (int i = 0; i < 32; i++) out_bit(o);
    long n = o->n - 32, last = 0;           // the unpacker starts with 32 zeros in its register, so the first 32 are not written
    u8 *p = calloc(1, (size_t)n / 8 + 16);
    for (long i = 0; i < n; i++) if (o->bit[i + 32]) { p[i >> 3] |= (u8)(1 << (i & 7)); last = i / 8 + 1; }
    *bytes = (size_t)last;
    return p;
}

// ---- one piece, exactly as the unpacker does it -----------------------------------------------------------------
// Packs (o) or unpacks (in) n bytes at `to`, or only looks what they would cost. `cost` gets the bits every byte takes.
static double run(u8 *to, long n, const u8 *mask, Out *o, In *in, float *cost) {
    static u16 *table;
    static float weights[MAXSETS * 256 * (MAXN + 4)];
    static int room;
    const int N = M.n, S = M.sets, W = N + 4;
    const float learn = M.learn / 8388608.f, first = first_weight();
    float x[MAXN + 4], *w[MAXSETS];
    double sum = 0;
    u32 at[MAXN] = { 0 };
    int last = 0;
    if (room < M.bits) { free(table); table = malloc((size_t)4 << (room = M.bits)); }
    if (!table) fail("not enough memory");
    memset(table, 0, (size_t)4 << M.bits);
    for (int i = 0; i < S * 256 * W; i++) weights[i] = first;
    constant(x);
    for (long pos = 0; pos < n; pos++) {
        const u8 whole = to[pos];
        float bits = 0;
        to[pos] = 1;                        // a one in front of the bits shows when all eight are there
        for (int b = 7; b >= 0; b--) {
            for (int i = N - 1; i >= 0; i--) {
                count(table + 2 * (size_t)at[i], last);
                at[i] = place(mask[i], to + pos, M.bits);
                const u16 *q = table + 2 * (size_t)at[i];
                x[4 + i] = odds_fast((int16_t)q[1], (int16_t)q[0]);
            }
            float s[4] = { 0 };
            for (int k = S - 1; k >= 0; k--) {
                w[k] = weights + (k * 256 + to[pos + k + 1 - S]) * W;
                for (int i = N; i >= 0; i -= 4) for (int j = 0; j < 4; j++) s[j] += w[k][i + j] * x[i + j];
            }
            float f = (s[0] + s[1]) + (s[2] + s[3]) + ONE_BITS;
            if (!(f > 0 && f < 2147480000.f)) fail("a guess left all bounds; take a smaller -l");
            const float odd = as_float((u32)lrintf(f)), p = odd / (odd + 1.f);
            int bit = whole >> b & 1;
            if (in) bit = in_bit(in, p);
            else if (o) out(o, bit, p);
            float likely = bit ? p : 1 - p;
            bits -= log2f(likely > 1e-9f ? likely : 1e-9f);
            const float e = (p - (float)bit) * -learn;
            for (int k = 0; k < S; k++) for (int i = 0; i < W; i++) w[k][i] += e * x[i];
            to[pos] = (u8)(to[pos] << 1 | bit);
            last = bit;
        }
        if (cost) cost[pos] = bits;
        sum += bits;
    }
    return sum / 8;
}

// ---- which guessers? --------------------------------------------------------------------------------------------
// What a guesser says does not depend on the others, only what it is worth in their company. So the answers of the present
// ones are kept, one of them is replaced by another, and the better company stays.
static float *answers(const u8 *p, long n, u32 mask) {
    const int bits = M.bits - 4;            // its share of the memory
    static u16 *table;
    float *x = malloc(sizeof *x * 8 * (size_t)n), *o = x;
    if (!table) table = malloc((size_t)4 << 22);
    memset(table, 0, (size_t)4 << bits);
    for (long i = 0; i < n; i++) {
        u8 b[9] = { 0 };
        for (int k = 0; k < 8; k++) b[k] = i + k >= 8 ? p[i + k - 8] : 0;
        const u32 home = place(mask, b + 8, bits);
        b[8] = 1;
        for (int j = 7; j >= 0; j--) {
            u16 *q = table + 2 * (size_t)(home ^ b[8]);
            const int bit = p[i] >> j & 1;
            *o++ = odds_fast((int16_t)q[1], (int16_t)q[0]);
            count(q, bit);
            b[8] = (u8)(b[8] << 1 | bit);
        }
    }
    return x;
}
static double worth(const u8 *p, long n, float **x) {                   // the same sums as in run(), without the counting
    static float w[MAXSETS * 256 * (MAXN + 4)];
    const int N = M.n, S = M.sets, W = N + 4;
    const float learn = M.learn / 8388608.f;
    double sum = 0, part = 1;
    for (int i = 0; i < S * 256 * W; i++) w[i] = first_weight();
    float a[MAXN + 4], *v[MAXSETS];
    constant(a);
    for (long i = 0, t = 0; i < n; i++) {
        u32 c = 1;
        for (int j = 7; j >= 0; j--, t++) {
            float s[4] = { 0 };
            for (int k = 0; k < N; k++) a[4 + k] = x[k][t];
            for (int k = 0; k < S; k++) {
                v[k] = w + (k * 256 + (int)(k ? i >= k ? p[i - k] : 0 : (u8)c)) * W;
                for (int g = 0; g < W; g += 4) for (int h = 0; h < 4; h++) s[h] += v[k][g + h] * a[g + h];
            }
            float f = s[0] + s[1] + s[2] + s[3] + ONE_BITS;
            float odd = as_float((u32)lrintf(f < 9e8f ? 9e8f : f > 1.23e9f ? 1.23e9f : f)), q = odd / (odd + 1.f);
            const int bit = p[i] >> j & 1;
            part *= bit ? q : 1 - q;
            if (part < 1e-200) { sum -= log2(part); part = 1; }
            const float e = (q - (float)bit) * -learn;
            for (int k = 0; k < S; k++) for (int g = 0; g < W; g++) v[k][g] += e * a[g];
            c = c * 2 + (u32)bit;
        }
    }
    return (sum - log2(part)) / 8;
}
static void search(const u8 *p, long n, u8 *mask, double time) {
    static u32 dice = 1;
    const double stop = seconds() + time;
    float *x[MAXN];
    long tries = 0;
    for (int i = 0; i < M.n; i++) x[i] = answers(p, n, mask[i]);
    double best = worth(p, n, x), was = best;
    while (seconds() < stop) {
        dice = dice * 1664525 + 1013904223;
        int i = (int)((dice >> 24) % (u32)M.n), used = 0;
        u32 m = dice >> 13 & 3 ? mask[(dice >> 15 & 255) % (u32)M.n] ^ 1u << (dice >> 10 & 7) : dice >> 16 & 255;      // a neighbour, or anything
        for (int k = 0; k < M.n; k++) used |= mask[k] == m;
        if (used) continue;
        float *old = x[i], *other = answers(p, n, m);
        x[i] = other;
        double now = worth(p, n, x);
        tries++;
        if (now < best) { best = now; mask[i] = (u8)m; free(old); }
        else { x[i] = old; free(other); }
    }
    printf("  other guessers: %.0f -> %.0f bytes after %ld tries\n", was, best, tries);
    for (int i = 0; i < M.n; i++) free(x[i]);
}

// ---- the program that is to be packed ---------------------------------------------------------------------------
#define R16(p) (*(const u16 *)(const void *)(p))
#define R32(p) (*(const u32 *)(const void *)(p))
#define R64(p) (*(const u64 *)(const void *)(p))
static u8 *image, *opt, *sect;                                          // the program as it stands in memory; its header; its sections
static u32 image_size, sects;
static struct { u32 at, size; } dir[16];                                // Windows' name for these: data directories
enum { EXPORTS, IMPORTS, RESOURCES, UNWIND, SIGNED, POINTERS, DEBUG };

static char *text(u32 r) { if (r >= image_size) fail("a table points out of the program"); return (char *)image + r; }
static void wipe(u32 at, size_t n) { if (at + n <= image_size) memset(image + at, 0, n); }

// What has to be packed, and in which pieces: code, data, perhaps something that is packed already, the rest of the data.
static u32 code, code_end, data, data_end, raw, raw_end, end, limit, mark = 1;
static double total(void) {
    return run(image + code, code_end - code, M.mask[0], 0, 0, 0) + run(image + data, (raw ? raw : data_end) - data, M.mask[1], 0, 0, 0)
        + (raw ? run(image + raw_end, data_end - raw_end, M.mask[1], 0, 0, 0) : 0);
}

static void read_program(const char *name, size_t *len) {
    u8 *file = load(name, len), *pe = file + R32(file + 60);
    if (*len < 512 || R16(file) != 0x5a4d || pe > file + *len - 256 || R32(pe) != 0x4550) fail("%s is no Windows program", name);
    opt = pe + 24;
    if (R16(pe + 4) != 0x8664 || R16(opt) != 0x20b) fail("only for programs of 64-bit Windows");
    if (R16(pe + 22) & 0x2000) fail("this is a library, not a program");
    if (R16(pe + 22) & 1) fail("this program can only stand at one place; build it with its list of pointers");
    image_size = R32(opt + 56);
    image = calloc(1, image_size + 4096);
    sect = opt + R16(pe + 20);
    sects = R16(pe + 6);
    for (u32 i = 0; i < sects; i++) {
        const u8 *s = sect + 40 * i;
        u32 size = R32(s + 8), at = R32(s + 12), n = R32(s + 16) < size ? R32(s + 16) : size;
        if (R32(s + 20) + (u64)n > *len || at + (u64)n > image_size) fail("%s is damaged", name);
        memcpy(image + at, file + R32(s + 20), n);
        if (R32(s + 36) & 0x20000000) { if (code) fail("two sections with code: not made for that"); code = at; code_end = at + size; }
        else if (!code) fail("code has to come first");
        else if (!data) data = at;
    }
    if (!data) fail("no data");
    memcpy(dir, opt + 112, 8 * (R32(opt + 108) < 16 ? R32(opt + 108) : 16));
    static const char *const no[16] = { [EXPORTS] = "exports", [9] = "thread variables", [10] = "a load configuration", [13] = "delayed imports", [14] = "the .NET runtime" };
    for (int i = 0; i < 16; i++) if (no[i] && dir[i].size) fail("a program with %s: not made for that", no[i]);
}

// ---- the functions it calls. Their names become a list behind the data and are packed with it: a library, its functions, an
// empty name, the next library .. The unpacker looks them up and wipes the list, for that memory has to be empty at the start.
typedef struct { char *name; u32 thunks; int first, count; } Dll;
static Dll dll[64];
static struct { char *name; } func[2048];
static int dlls, funcs;
static u32 iat, iat_end;                                                // where the addresses have to stand
static u32 names;                                                       // where the list is
static int by_place(const void *a, const void *b) { return ((const Dll *)a)->thunks < ((const Dll *)b)->thunks ? -1 : 1; }

static void read_imports(void) {
    iat = ~0u;
    for (u32 d = dir[IMPORTS].at; d && R32(text(d + 12)); d += 20) {
        Dll *l = &dll[dlls++];
        if (dlls == 64) fail("too many libraries");
        l->name = strdup(text(R32(image + d + 12)));
        wipe(R32(image + d + 12), strlen(l->name) + 1);
        l->thunks = R32(image + d + 16);
        l->first = funcs;
        u32 list = R32(image + d) ? R32(image + d) : l->thunks, k = 0;
        for (;; k += 8) {
            u64 v = R64(text(list + k));
            wipe(list + k, 8); wipe(l->thunks + k, 8);
            if (!v) break;
            if (funcs == 2048) fail("too many functions");
            if (v >> 63) fail("a function without a name: not made for that");
            { func[funcs].name = strdup(text((u32)v + 2)); wipe((u32)v, strlen(func[funcs].name) + 3); }
            funcs++; l->count++;
        }
        wipe(d, 20);
        if (l->thunks < iat) iat = l->thunks;
        if (l->thunks + k + 8 > iat_end) iat_end = l->thunks + k + 8;
    }
    if (!dlls || (iat & 7) || iat_end - iat > 8 * 2048) fail("a strange table of functions");
    for (u32 i = 0; i < sects; i++)                                     // some linkers give the table a section of its own, with more in it
        if (R32(sect + 40 * i + 12) == dir[IMPORTS].at && R32(sect + 40 * i + 8) <= dir[IMPORTS].size) wipe(dir[IMPORTS].at, dir[IMPORTS].size);
    qsort(dll, (size_t)dlls, sizeof *dll, by_place);
    for (int d = 1; d < dlls; d++) if (dll[d].thunks != dll[d - 1].thunks + 8 * (u32)dll[d - 1].count + 8) fail("a table of functions with holes");
}
static void write_names(void) {
    char *p = text(names = data_end);
#define ADD(s) do { size_t n = strlen(s) + 1; if (p + n + 2 > (char *)image + image_size) fail("no room for the names"); memcpy(p, s, n); p += n; } while (0)
    for (int d = 0; d < dlls; d++) {
        char *dot = strrchr(dll[d].name, '.');
        if (dot && !strcmp(dot, ".dll")) *dot = 0;                      // Windows adds that itself
        ADD(dll[d].name);
        for (int i = dll[d].first; i < dll[d].first + dll[d].count; i++) ADD(func[i].name);
        ADD("");
    }
    data_end = (u32)((u8 *)p - image + 8) & ~7u;                        // one more empty name ends the list
}

// ---- pointers: the only thing that depends on where the program stands. They become "so far from the start of the code"
// with a mark in the upper half that nothing else has there, and so need no list.
static u32 pointer[65536];
static long pointers;
static void read_pointers(void) {
    for (u32 p = dir[POINTERS].at, e = p + dir[POINTERS].size, size; p < e; p += size) {
        u32 page = R32(text(p));
        size = R32(image + p + 4);
        if (size < 8) fail("a broken list of pointers");
        for (u32 q = p + 8; q < p + size; q += 2) {
            u16 r = R16(image + q);
            u32 at = page + (r & 4095);
            if (!(r >> 12)) continue;
            if (r >> 12 != 10 || (at & 7) || pointers == 65536) fail("a pointer of a strange kind at %x", at);
            u64 v = R64(image + at) - R64(opt + 24) - code;
            if (v >= image_size) fail("a pointer out of the program at %x", at);
            memcpy(image + at, &v, 8);
            pointer[pointers++] = at;
        }
    }
}
static void mark_pointers(void) {
    for (int used = 1; used; mark += (u32)used) { used = 0; for (u32 a = data; a < data_end; a += 8) used |= R32(image + a + 4) == mark; }
    for (long i = 0; i < pointers; i++) {
        if (pointer[i] < data || pointer[i] >= data_end) fail("a pointer outside the data at %x", pointer[i]);
        memcpy(image + pointer[i] + 4, &mark, 4);
    }
}

// ---- what the packed program does not need inside: the resources stay outside, where Windows can see them, and nobody
// reads the lists for debuggers and for stepping back out of functions after a crash
static u8 *resources;
static void take_out(void) {
    if (dir[RESOURCES].size) {
        u32 todo[256] = { 0 }, base = dir[RESOURCES].at;
        resources = malloc(dir[RESOURCES].size);
        memcpy(resources, text(base), dir[RESOURCES].size);
        for (int n = 1; n;) {                                           // folders in folders; the leaves say where their data is
            u32 d = todo[--n];
            for (int i = 0, c = R16(resources + d + 12) + R16(resources + d + 14); i < c; i++) {
                u32 to = R32(resources + d + 16 + 8 * i + 4);
                if (to >> 31) { if (n < 256) todo[n++] = to & 0x7fffffff; }
                else { u32 v = R32(resources + to) - base + 4096; memcpy(resources + to, &v, 4); }      // they come first in the new .text
            }
        }
        wipe(base, dir[RESOURCES].size);
    }
    wipe(dir[POINTERS].at, dir[POINTERS].size);
    for (u32 d = dir[UNWIND].at; d < dir[UNWIND].at + dir[UNWIND].size; d += 12) {      // 12 bytes for every function, and what the third number points to
        u32 u = R32(image + d + 8);
        u8 *info = (u8 *)text(u);
        if (!u || !*info) continue;                                     // two functions may share one
        if (*info >> 3 & 3) fail("this program catches exceptions: not made for that");
        wipe(u, 4 + 2 * (size_t)((info[2] + 1) & ~1) + (*info >> 3 & 4 ? 12 : 0));
    }
    wipe(dir[UNWIND].at, dir[UNWIND].size);
    for (u32 d = dir[DEBUG].at; d < dir[DEBUG].at + dir[DEBUG].size; d += 28) wipe(R32(image + d + 20), R32(image + d + 16));
    wipe(dir[DEBUG].at, dir[DEBUG].size);
}

// ---- calls and variables ----------------------------------------------------------------------------------------
// Behind E8 (call), E9 (jump) and the bytes 05 0D 15 .. 3D (an instruction uses a variable) stands how far away the target
// is. Its place in the program is the better number, because it is the same from everywhere. Such bytes also stand where
// they mean something else; that costs a little and does no harm, as long as the way back is exact.
static int is_ref(u8 b) { return (b & 0xfe) == 0xe8 || (b & 0xc7) == 5; }
static int refs(u32 below) {                                            // from the end to the start; 0 = this limit does not work here
    for (u32 i = code_end; i > code; i--)
        if (is_ref(image[i - 1])) {
            u32 a = R32(image + i), t = a + i - code;
            if (t < below) memcpy(image + i, &t, 4);
            else if (a < below) return 0;                               // the unpacker would take it for a place
        }
    return 1;
}
static void unrefs(u8 *p) {                                             // and back, from the start to the end
    for (u32 i = code + 1; i <= code_end; i++)
        if (is_ref(p[i - 1])) { u32 a = R32(p + i); if (a < limit) { a -= i - code; memcpy(p + i, &a, 4); } }
}
static void rewrite_calls(int choose) {
    size_t n = code_end - code + 8;
    u8 *kept = malloc(n), *best = 0;
    double least = 0;
    memcpy(kept, image + code, n);
    for (u32 l = image_size, k = 0; l < 0x10000000 && k < (choose ? 4 : 1); l += l / 3 + 4096) {
        if (refs(l) && R64(image + code_end) == R64(kept + n - 8)) {
            double c = choose ? run(image + code, code_end - code, M.mask[0], 0, 0, 0) : 0;
            if (!best || c < least) { if (!best) best = malloc(n); memcpy(best, image + code, n); limit = l; least = c; }
            k++;
        }
        memcpy(image + code, kept, n);
    }
    if (!best) fail("found no way to rewrite the calls");
    memcpy(image + code, best, n);
}

// ---- is there a piece that is packed already? Where guessing costs more than copying, it is copied.
static void find_packed(void) {
    float *cost = malloc(sizeof *cost * (data_end - data));
    double here = 0, best = 60;                                         // the extra steps cost about this many bytes
    run(image + data, data_end - data, M.mask[1], 0, 0, cost);
    for (u32 i = data, from = data; i < data_end; i++) {
        here += cost[i - data] / 8 - 1;
        if (here < 0) { here = 0; from = i + 1; }
        if (here > best) { best = here; raw = from; raw_end = i + 1; }
    }
    if (raw && raw_end > data_end - 8) raw_end = data_end - 8;
    free(cost);
}

static void tune(double time) {
    search(image + code, code_end - code, M.mask[0], time * .75);
    search(image + data, (raw ? raw : data_end) - data, M.mask[1], time * .25);
    double best = total(), was = best, t;
    for (int k = 1; k <= MAXSETS; k++) { int old = M.sets; if (k == old || abs(k - old) > 1) continue; M.sets = k; if ((t = total()) < best) best = t; else M.sets = old; }
    for (int k = 0; k < 8; k++) {
        float *v = k & 1 ? &M.doubt : &M.learn, old = *v;
        *v = roundf(old * (k & 2 ? .8f : 1.25f) * 1e5f) / 1e5f;
        few_init();
        if ((t = total()) < best) best = t; else { *v = old; few_init(); }
    }
    printf("  other settings: %.0f -> %.0f bytes\n  for the next time: -S %d -b %d -e %g -l %g -m ", was, best, M.sets, M.bits, M.doubt, M.learn);
    for (int i = 0; i < 2 * M.n; i++) printf("%s%02x", i == M.n ? "," : "", M.mask[i / M.n][i % M.n]);
    puts("");
}

// ---- the numbers for unpress.asm --------------------------------------------------------------------------------
static void write_numbers(int with_resources) {
    FILE *f = create("press.inc");
    fprintf(f, "%%define N %d\n%%define SETS %d\n%%define BITS %d\n%%define PRIME 0%xh\n%%define CLAMP %d\n", M.n, M.sets, M.bits, M.prime, clamp);
    fprintf(f, "%%define DOUBTS __float32__(%.9g)\n%%define LEARN __float32__(%.9g)\n%%define WEIGHT __float32__(%.9g)\n%%define MASKS ", M.doubt, -M.learn / 8388608.f, first_weight());
    for (int i = 0; i < 2 * M.n; i++) fprintf(f, "%s%d", i ? "," : "", M.mask[i / M.n][i % M.n]);
    fprintf(f, "\n%%define ENTRY 0%xh\n%%define CODE 0%xh\n%%define CODELEN %u\n%%define GAP %u\n", R32(opt + 16), code, code_end - code, data - code_end);
    fprintf(f, "%%define DATALEN %u\n%%define RAWLEN %u\n%%define TAILLEN %u\n", (raw ? raw : data_end) - data, raw_end - raw, raw ? data_end - raw_end : 0);
    fprintf(f, "%%define LIMIT 0%xh\n%%define MARK %u\n%%define IMAGESIZE 0%xh\n%%define IATPLACE 0%xh\n", limit, mark, end, iat);
    fprintf(f, "%%define WINDOWS %d,%d\n%%define SUBSYSTEM %d\n%%define STACK %llu\n%%define STACKNOW %llu\n", R16(opt + 48), R16(opt + 50), R16(opt + 68), (unsigned long long)R64(opt + 72), (unsigned long long)R64(opt + 80));
    fprintf(f, "%%define RESSIZE %u\n%%define RESPLACE %d\n", with_resources ? dir[RESOURCES].size : 0, with_resources ? 4096 : 0);

    // What Windows itself looks up: only what the unpacker calls.
    static const char *const own[] = { "VirtualAlloc", "VirtualFree", "VirtualProtect", "LoadLibraryA", "GetProcAddress", 0 };
    fprintf(f, "%%define NAMES 0%xh\n%%macro IMPORTTABLE 0\nTHUNKS:\n", names);
    for (int k = 0; own[k]; k++) fprintf(f, "p%s: dq own%d-BASE-2\n", own[k], k);
    fprintf(f, "dq 0\nTHUNKEND:\nIMPORTS: dd 0,0,0,dll-BASE,THUNKS-BASE\ntimes 5 dd 0\nIMPEND:\n");
    // In front of every name there should be a guess where in the library the function is. A wrong one does no harm,
    // Windows looks for the name then, so the last two bytes of what stands before it have to do.
    for (int k = 0; own[k]; k++) fprintf(f, "own%d: db \"%s\",0\n", k, own[k]);
    fprintf(f, "dll: db \"kernel32.dll\",0\n");
    fprintf(f, "%%endmacro\n");
    fclose(f);
}

static void read_masks(const char *v) {                                 // -m code,data in hexadecimal
    int part = 0, n[2] = { 0, 0 };
    for (; *v; v++) {
        if (*v == ',') { part = 1; continue; }
        char two[3] = { v[0], v[1], 0 };
        if (n[part] < MAXN) M.mask[part][n[part]++] = (u8)strtoul(two, 0, 16);
        if (!*++v) break;
    }
    if (n[0] != n[1] || n[0] % 4 || !n[0]) fail("-m wants two lists of the same length, 8, 12, 16..");
    M.n = n[0];
}

int main(int argc, char **argv) {
    const char *in_name = 0, *out_name = 0, *source = "src/unpress.asm", *nasm = "nasm";
    double time = 0;
    int verbose = 0, with_resources = 1;
    for (int i = 1; i < argc; i++) {
        const char *a = argv[i], *v = i + 1 < argc ? argv[i + 1] : "";
        if (*a != '-') { if (!in_name) in_name = a; else out_name = a; continue; }
        switch (a[1]) {
        case 'v': verbose = 1; continue;
        case 'r': with_resources = 0; continue;
        case 's': source = v; break;
        case 'd': folder = v; break;
        case 'n': nasm = v; break;
        case 't': time = atof(v); break;
        case 'e': M.doubt = (float)atof(v); break;
        case 'l': M.learn = (float)atof(v); break;
        case 'w': M.weight = (float)atof(v); break;
        case 'S': M.sets = atoi(v); break;
        case 'b': M.bits = atoi(v); break;
        case 'p': M.prime = (u32)strtoul(v, 0, 16) | 1; break;
        case 'm': read_masks(v); break;
        default: fail("what is %s? See the first lines of press.c", a);
        }
        i++;
    }
    if (!out_name) fail("press in.exe out.exe [-t SECONDS] [-r] [-v]");
    if (M.sets < 1 || M.sets > MAXSETS || (M.bits && (M.bits < 18 || M.bits > 26))) fail("-S 1..%d, -b 18..26", MAXSETS);
    {   // some compilers put a * b + c into one step with one rounding, which the unpacker does not have
        volatile float a = 1.f + 1.f / 4096, b = a * a;
        if (a * a - b != 0) fail("compile me with -ffp-contract=off");
    }

    size_t len, now, packed;
    read_program(in_name, &len);
    read_imports();
    read_pointers();
    take_out();
    end = iat_end;
    for (u32 i = 0; i < sects; i++) {
        u32 at = R32(sect + 40 * i + 12), size = R32(sect + 40 * i + 8);
        if (at != dir[RESOURCES].at && at != dir[POINTERS].at && at + size > end) end = at + size;
    }
    while (code_end > code && !image[code_end - 1]) code_end--;
    for (data_end = image_size; data_end > data && !image[data_end - 1];) data_end--;
    code_end = (code_end + 7) & ~7u;                                    // the search for pointers starts right behind the code
    data_end = (data_end + 7) & ~7u;
    write_names();
    if (data_end > end) end = data_end;
    end = (end + 7) & ~7u;
    mark_pointers();
    u8 *want = malloc(image_size);                                      // what has to stand there before the pointers are set
    memcpy(want, image, image_size);

    few_init();
    int choose_bits = !M.bits;
    if (choose_bits) M.bits = 24;                                       // 64 MB while it unpacks
    rewrite_calls(time > 0);
    find_packed();
    double c24 = choose_bits ? total() : 0;
    if (choose_bits) { M.bits = 25; if (total() > c24 * .996) M.bits = 24; }       // 128 MB, if that helps
    if (time > 0) tune(time);

    // ---- pack, in the order in which it is unpacked: the first guesses look at what stands in front
    Out o = { 0 };
    u8 *mem = malloc(image_size + 4096);
    const u32 part_end = raw ? raw : data_end;
    double c_code, c_data;
    for (;; clamp = 1) {
        memset(mem, 0, image_size + 4096);
        too_sure = 0; o.n = 0; o.low = 0; o.range = 1;
        memcpy(mem + code, image + code, code_end - code);
        c_code = run(mem + code, code_end - code, M.mask[0], &o, 0, 0);
        memcpy(mem + data, image + data, data_end - data);
        c_data = run(mem + data, part_end - data, M.mask[1], &o, 0, 0);
        if (raw) c_data += run(mem + raw_end, data_end - raw_end, M.mask[1], &o, 0, 0);
        if (!too_sure) break;
        if (clamp) fail("this program cannot be packed; take a smaller -l");
    }
    u8 *stream = out_end(&o, &packed);
    if (verbose) {
        printf("  code %u -> %.0f bytes, data %u -> %.0f, copied as it is %u, pointers %ld, functions %d\n", code_end - code, c_code, data_end - data - (raw_end - raw), c_data, raw_end - raw, pointers, funcs);
        printf("  %d + 4 guessers, %d sets of weights, %d MB of memory%s\n", M.n, M.sets, 4 << M.bits >> 20, clamp ? ", never quite sure" : "");
    }

    // ---- unpack again and compare
    memset(mem, 0, image_size + 4096);
    In in = { stream, 1, 0, 0 };
    run(mem + code, code_end - code, M.mask[0], 0, &in, 0);
    run(mem + data, part_end - data, M.mask[1], 0, &in, 0);
    if (raw) { memcpy(mem + raw, image + raw, raw_end - raw); run(mem + raw_end, data_end - raw_end, M.mask[1], 0, &in, 0); }
    unrefs(mem);
    if (memcmp(mem, want, image_size)) { u32 i = 0; while (mem[i] == want[i]) i++; fail("unpacking gives something else at %x", i); }

    // ---- nasm puts it together
    save("press.bin", stream, packed);
    if (raw) save("press.raw", image + raw, raw_end - raw);
    if (with_resources && resources) save("press.res", resources, dir[RESOURCES].size);
    write_numbers(with_resources && resources);
    char command[16384];
    snprintf(command, sizeof command, "%s -f bin -Ox -I\"%s/\" -o \"%s\" \"%s\"", nasm, folder, out_name, source);
    if (system(command)) fail("nasm did not like it");
    free(load(out_name, &now));
    printf("%s: %lu bytes, packed: %lu bytes (%.1f %%)\n", in_name, (unsigned long)len, (unsigned long)now, 100. * (double)now / (double)len);
    return 0;
}
