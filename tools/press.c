// press.c - packs a finished Windows program into a much smaller one that unpacks itself. docs/PRESS.md: method, sizes, limits.
//
//   gcc -O3 -march=native -ffp-contract=off -fno-math-errno -o press tools/press.c -lm
//   press in.exe out.exe
//
//   -t SECONDS   search for settings that suit this one program better; what is found is printed as switches for the next time:
//   -m LIST      masks and looks of the guessers         -e -l -g -f NUMBER  how much they doubt, learn, weigh; last correction
//   -b BITS      size of their memory, 25 = 134 MB       -p PRIME            how a situation becomes a place there
//   -w           writes nothing, only says how many bytes code and data take, with a fraction: to compare two builds
//   -r           leaves out the icon                    -v                  tells more
//   -s FILE      the unpacker, src/unpress.asm           -d FOLDER           where the pieces go        -n FILE  nasm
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
// N guessers, each looks at some of sixteen bytes (its mask) and counts what came next the last times it saw the same. Four more
// say always the same. All answers are weighed and added; which weights count depends on SETS of these bytes, too (looks).
//
//   0      what came the last time after the same two bytes      bit 0 of a mask
//   1, 3..6  the last six bytes without the fifth, 6 = the last one
//   2      what came the last time in the same field after the same opcode
//   7      this byte as far as it is known: every mask has it
//   8..11  field, opcode, ModRM, prefix of this instruction
//   12..15 opcode, ModRM, prefix of the one before, and the opcode before that
// For data 8 is the place inside a group of four bytes, 9..15 are 0.
// In the list of looks the numbers are higher by one; 0 there is how many guessers see something new.
enum { N = 24, SETS = 9, W = N + 4 };
static struct { int bits; float doubt, learn, weight, fix; u32 prime; u16 mask[2][N]; u8 looks[SETS]; } M = {
    25, .07872f, .00026f, .0768f, .032f, 0x2F0B4C47,
    { { 0x60,0x40,0x118,0x121,0x3b28,0x148,0x140,0x1340,0xdf00,0x144,0x1100,0x62,             // for code
        0x8300,0x100,0x1b04,0x30,0x300,0x70,0x104,0x7040,0x01,0x9304,0x9202,0x2700 },
      { 0x160,0x140,0x20,0x60,0x70,0x08,0x10,0x2c,0x100,0x30,0x5c,0x101,                       // for data
        0x2e,0x50,0x40,0x00,0x42,0x1c,0x7c,0x02,0x130,0x108,0x4e,0x22 } },
    { 5,6,7,8,9,4,13,0,10 } };

static float as_float(u32 i) { float f; memcpy(&f, &i, 4); return f; }
static u32 as_bits(float f) { u32 i; memcpy(&i, &f, 4); return i; }
static u32 swap(u32 v) { return v << 24 | (v << 8 & 0xff0000) | (v >> 8 & 0xff00) | v >> 24; }

// The bits of a float, read as a whole number, are nearly its logarithm: 2^23 for every doubling. The difference of two of them
// is the logarithm of the odds after so many ones and zeros.
static int logs[256];
static void logs_init(void) { for (int i = 0; i < 256; i++) logs[i] = (int)as_bits((float)i + M.doubt); }

// What comes behind an opcode: up to this one that. 0x20 = a ModRM byte, and so many bytes more; 0x80 = a second opcode byte, from
// list 0 or 1 (behind 0F); 0xC0 = one byte of VEX before it, 0xE0 = two. Good enough for what compilers write; a wrong guess
// costs a few bits. Up to 3F only the last three bits count, for ADD, OR .. CMP are all alike; 0F lands on 7.
static const u8 list0[] = { 0x03,0x20, 0x04,0x01, 0x06,0x04, 0x07,0x81, 0x57,0x80, 0x68,0x20, 0x69,0x24, 0x6D,0x21, 0x7F,0x01, 0x80,0x21, 0x81,0x24, 0x83,0x21, 0x8F,0x20, 0xA7,0x00, 0xB4,0x01, 0xBF,0x04, 0xC1,0x21, 0xC3,0x00, 0xC4,0xE0, 0xC5,0xC1, 0xC6,0x21, 0xC7,0x24, 0xDE,0xC0, 0xE5,0xC0, 0xE9,0x04, 0xF4,0x01, 0xF5,0x01, 0xF6,0x21, 0xFF,0x20 };
static const u8 list1[] = { 0x6F,0x20, 0x72,0x02, 0x7F,0x20, 0x8F,0x04, 0xC1,0x20, 0xC7,0x21, 0xFF,0x20 };
static void follow(u8 *w, u8 c) {
    int k = w[8];
    if (k >= 0x80 && k & 0x40) { w[11] = c; k = k & 0x20 ? 0xC0 | (c & 3) : k & ~0x40; }
    else if (k >= 0x80 || !k) {
        w[9] = c;
        const u8 *l = k & 3 ? list1 : list0;
        if ((k & 3) == 3) c = 0xC6;                                     // every opcode behind 0F 3A is like this one
        if (!(k & 3) && c < 0x40) c &= 7;
        while (c > *l) l += 2;
        k = l[1];
    } else if (k & 0x20) {
        w[10] = c;
        k -= 0x20;
        if (c < 0xC0) k += ((c & 7) == 4) + (c & 0x80 || (c < 0x40 && (c & 7) == 5) ? 4 : c >> 6);
    } else k--;
    if (!k) { memmove(w + 11, w + 8, 5); memset(w + 8, 0, 3); }          // the next instruction
    w[8] = (u8)k;
}
// Before every byte: what the guessers look at. `at` = its place in the program, 0 = from the beginning.
typedef struct { u8 fresh, w[16], *two, *op, after[2 << 16]; } Look;
static void look(Look *l, const u8 *to, u32 at, int part) {
    if (part) l->w[8] = at & 3; else follow(l->w, to[-1]);
    l->op = l->after + (l->w[8] | l->w[9] << 8);
    l->two = l->after + (65536 | to[-2] | to[-1] << 8);
    memcpy(l->w, to - 7, 7);
    l->w[0] = *l->two;
    l->w[7] = 1;                            // a one in front of the bits shows when all eight are there
    l->w[2] = *l->op;
}
// Where a guesser keeps what it knows about this situation. That is asked twice for every byte; the three bits that come next only
// change the last step, so that four answers lie side by side.
static inline u32 home(u32 mask, const u8 *w) {
    u32 h = mask |= 0x80;
    for (int i = 15; mask; i--, mask = mask << 1 & 0xffff) if (mask >> 15) h = (h ^ w[i]) * M.prime;
    return h;
}
typedef struct { u8 n[2]; u16 check; } Count;                           // zeros and ones in this situation, and the rest of its number
static inline void count(Count *q, int bit) {
    if (q->n[bit] < 255) q->n[bit]++;
    q->n[bit ^ 1] = (u8)(q->n[bit ^ 1] + 7) >> 3;                       // the other kind counts an eighth from now on
}
static inline Count *find(Count *table, u32 h, int bits, u32 known, u8 *fresh) {
    Count *q = table + (h >> (32 - bits) ^ known);
    if (q->check != (u16)h) { *q = (Count) { { 0, 0 }, (u16)h }; ++*fresh; }
    return q;
}

// ---- weighing ---------------------------------------------------------------------------------------------------
// Every sum is made in the order in which the unpacker makes it. The four that never change their mind say yes, no, yes, no, together
// nothing; their number is the bytes of the first weight in another order, that is why that is chosen so.
typedef float Four __attribute__((vector_size(16)));
enum { NODES = 32 };                        // at the end something is added that depends on this byte, the field and the sum itself
typedef struct { Four weight[(SETS + 1) * 256][W / 4], y[W / 4], *used[SETS]; int fixes[NODES * 65540], *fix; } Scales;
static float first_weight(void) { return as_float((as_bits(M.weight / SETS) & 0xffff0000) | 0x8000); }
static void scales_init(Scales *s) {
    const float f = first_weight();
    for (int i = 0; i < (SETS + 1) * 256; i++) for (int j = 0; j < W / 4; j++) s->weight[i][j] = (Four) { f, f, f, f };
    memset(s->fixes, 0, sizeof s->fixes);
}
static inline float weigh(Scales *s, const int *x, const Look *l) {
    Four sum = { 0 };
    const float yes = (float)(int)swap(as_bits(first_weight()));
    s->y[0] = (Four) { yes, -yes, yes, -yes };
    for (int i = 1; i < W / 4; i++, x += 4) s->y[i] = (Four) { (float)x[0], (float)x[1], (float)x[2], (float)x[3] };
    for (int k = SETS - 1; k >= 0; k--) {
        Four *w = s->used[k] = s->weight[(k + 1) * 256 + (&l->fresh)[M.looks[k]]];
        for (int i = W / 4 - 1; i >= 0; i--) sum += w[i] * s->y[i];
    }
    const float f = (sum[0] + sum[1]) + (sum[2] + sum[3]);
    if (!(fabsf(f) < 520000000.f)) fail("a guess left all bounds; take a smaller -l");
    const int v = (int)lrintf(f);
    s->fix = s->fixes + (l->w[7] | l->w[8] << 8) * NODES + (v >> 24);
    const float odd = as_float((u32)(v + s->fix[0] + s->fix[1] + 0x3f800000));
    return odd / (odd + 1.f);
}
static inline void learn(Scales *s, float wrong) {
    const float f = wrong * (-M.learn / 8388608.f);
    const Four much = { f, f, f, f };
    for (int k = 0; k < SETS; k++) for (int i = 0; i < W / 4; i++) s->used[k][i] += much * s->y[i];
    const int v = (int)lrintf(wrong * (M.fix * 8388608.f));
    s->fix[0] -= v; s->fix[1] -= v;
}

// ---- arithmetic coder ------------------------------------------------------------------------------------------
// The packed file is one long binary number between 0 and 1. Every bit narrows the range where it may lie.
typedef struct { u8 *bit; long n, room; u64 low; u32 range; } Out;
typedef struct { const u8 *p; u32 range, code, at; } In;

static void carry(Out *o) { long i = o->n; do i--; while (o->bit[i]++); for (; i < o->n; i++) o->bit[i] &= 1; o->low &= 0xffffffff; }
static void out_bit(Out *o) {
    if (o->n == o->room) o->bit = realloc(o->bit, (size_t)(o->room = o->room * 2 + 65536));
    o->bit[o->n++] = o->low >> 31 & 1;
    o->low = o->low << 1 & 0xffffffff;
    o->range <<= 1;
}
static u32 cut(u32 range, float p) {
    return ((u32)((float)((range - 2) >> 12) * p) << 12) + 1;           // however sure we are, both parts are at least 1
}
static void out(Out *o, int bit, float p) {
    while (!(o->range >> 31)) out_bit(o);
    u32 c = cut(o->range, p);
    if (c >= o->range) fail("quite sure, and that must not be");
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
static double run(u8 *to, u32 at, long n, int part, Out *o, In *in, float *cost) {
    static Count *table;
    static Scales s;
    static int room;
    if (room < M.bits) { free(table); table = malloc((size_t)4 << (room = M.bits)); }
    if (!table) fail("not enough memory");
    memset(table, 0, (size_t)4 << M.bits);
    scales_init(&s);
    Look *l = calloc(1, sizeof *l);
    Count *was[N];
    for (int i = 0; i < N; i++) was[i] = table;
    double sum = 0;
    int bit = 0;
    for (long pos = 0; pos < n; pos++) {
        const u8 whole = to[pos];
        u32 h[N], known = 16;
        float bits = 0;
        look(l, to + pos, at + (u32)pos, part);
        for (int b = 7; b >= 0; b--) {
            int x[N];
            if (known & 16) { known = 1; for (int i = 0; i < N; i++) h[i] = home(M.mask[part][i], l->w); }
            l->fresh = N - 1;
            for (int i = N - 1; i >= 0; i--) {
                count(was[i], bit);
                const Count *q = was[i] = find(table, h[i], M.bits, known, &l->fresh);
                x[i] = logs[q->n[1]] - logs[q->n[0]];
            }
            const float p = weigh(&s, x, l);
            bit = whole >> b & 1;
            if (in) bit = in_bit(in, p);
            else if (o) out(o, bit, p);
            const float likely = bit ? p : 1 - p;
            bits -= log2f(likely > 1e-6f ? likely : 1e-6f);
            learn(&s, p - (float)bit);
            l->w[7] = (u8)(l->w[7] << 1 | bit);
            known = known << 1 | (u32)bit;
        }
        *l->op = *l->two = to[pos] = l->w[7];
        if (cost) cost[pos] = bits;
        sum += bits;
    }
    free(l);
    return sum / 8;
}

// ---- which guessers? --------------------------------------------------------------------------------------------
// What a guesser says does not depend on the others, only what it is worth in their company. So the answers of the present ones are
// kept, one of them is replaced by another, and the better company stays. A trial ends as soon as it is clearly worse.
enum { STEPS = 32 };
typedef struct { const u8 *p; long n; int part; u8 (*w)[16]; int *x[N], *other; double cost[STEPS + 1], trial[STEPS + 1]; } Trial;
static void answers(const Trial *t, u32 mask, int *x, long from, long to) {     // 1 = something new
    static Count *table;
    const int bits = M.bits > 22 ? 22 : M.bits;                         // its share of the memory
    if (!table) table = malloc((size_t)4 << 22);
    if (!from) memset(table, 0, (size_t)4 << bits);
    x += 8 * from;
    for (long i = from; i < to; i++) {
        u8 w[16], fresh;
        memcpy(w, t->w[i], 16);
        for (int half = 4; half >= 0; half -= 4) {
            const u32 h = home(mask, w);
            for (u32 known = 1; known < 16;) {
                Count *q = find(table, h, bits, known, &fresh);
                const int bit = t->p[i] >> (half + 3 - (known > 1) - (known > 3) - (known > 7)) & 1;
                *x++ = q->n[0] | q->n[1] ? logs[q->n[1]] - logs[q->n[0]] : 1;
                count(q, bit);
                known = known << 1 | (u32)bit;
            }
            w[7] = (u8)(16 | t->p[i] >> 4);
        }
    }
}
// What everything costs with t->other instead of the answers of guesser `in_place`, or more than is allowed: then it stopped.
static double worth(Trial *t, int in_place, u32 mask, int compare) {
    static Scales s;
    static Look l;
    double sum = 0;
    const long step = (t->n + STEPS - 1) / STEPS;
    scales_init(&s);
    for (long i = 0; i < t->n; i++) {
        if (i % step == 0) {
            t->trial[i / step] = sum;
            if (compare && sum > t->cost[i / step] + 48) return 1e9;    // six bytes
            if (in_place >= 0) answers(t, mask, t->other, i, i + step < t->n ? i + step : t->n);
        }
        memcpy(l.w, t->w[i], 16);
        for (long b = 8 * i; b < 8 * i + 8; b++) {
            int x[N];
            l.fresh = N - 1;
            for (int k = 0; k < N; k++) { x[k] = (k == in_place ? t->other : t->x[k])[b]; l.fresh += x[k] == 1; }
            const float p = weigh(&s, x, &l);
            const int bit = t->p[i] >> (7 - (b & 7)) & 1;
            sum -= log2f((bit ? p : 1 - p) + 1e-7f);
            learn(&s, p - (float)bit);
            l.w[7] = (u8)(l.w[7] << 1 | bit);
        }
    }
    return sum;
}
static u32 dice(u32 sides) { static u32 d = 1; d = d * 1664525 + 1013904223; return (d >> 8) % sides; }
static void search(const u8 *mem, u32 at, long n, int part, double time) {
    Trial t = { .p = mem + at, .n = n, .part = part };
    u16 *mask = M.mask[part];
    u8 *looks = M.looks;
    Look *l = calloc(1, sizeof *l);
    t.w = malloc(16 * (size_t)n);
    t.other = malloc(32 * (size_t)n);
    for (long i = 0; i < n; i++) { look(l, t.p + i, at + (u32)i, part); memcpy(t.w[i], l->w, 16); *l->op = *l->two = t.p[i]; }
    for (int i = 0; i < N; i++) answers(&t, mask[i], t.x[i] = malloc(32 * (size_t)n), 0, n);
    double best = worth(&t, -1, 0, 0), was = best;
    long tries = 0;
    memcpy(t.cost, t.trial, sizeof t.cost);
    for (const double stop = seconds() + time; seconds() < stop; tries++) {
        int i = -1, used = 0;
        u32 m = 0, k = dice(SETS), old = looks[k];
        if (part || dice(8)) {              // another mask: one bit of a present one changed, two bits, or anything
            i = (int)dice(N);
            m = dice(6) ? mask[dice(N)] ^ 1u << dice(16) : dice(65536) & dice(65536);
            if (!dice(4)) m ^= 1u << dice(16);
            m &= part ? 0x17f : 0xff7f;
            for (int j = 0; j < N; j++) used |= mask[j] == m;
        } else {                            // another byte that chooses weights, for the code; the data takes the same
            const u32 v = dice(17);
            for (int j = 0; j < SETS; j++) used |= looks[j] == v;
            if (!used) looks[k] = (u8)v;
        }
        if (used) continue;
        const double now = worth(&t, i, m, 1);
        if (now < best) {
            best = now;
            memcpy(t.cost, t.trial, sizeof t.cost);
            if (i >= 0) { int *x = t.x[i]; t.x[i] = t.other; t.other = x; mask[i] = (u16)m; }
        } else looks[k] = (u8)old;
    }
    printf("  other guessers: %.0f -> %.0f bytes after %ld tries\n", was / 8, best / 8, tries);
    for (int i = 0; i < N; i++) free(t.x[i]);
    free(t.other); free(t.w); free(l);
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
static double piece(u8 *mem, u32 from, u32 to, int part, Out *o, In *in) { return run(mem + from, from, to - from, part, o, in, 0); }
static double total(void) {
    return piece(image, code, code_end, 0, 0, 0) + piece(image, data, raw ? raw : data_end, 1, 0, 0) + (raw ? piece(image, raw_end, data_end, 1, 0, 0) : 0);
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
enum { RESPLACE = 4096 + 68 };                                         // in the new program: behind the table of imports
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
                else { u32 v = R32(resources + to) - base + RESPLACE; memcpy(resources + to, &v, 4); }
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
// Behind E8 (call) and the bytes 05 0D 15 .. 3D (an instruction uses a variable) stands how far away the target is. Its place in
// the program is the better number, because it is the same from everywhere; and it is written with the highest byte first, for
// that one is guessed best. Compilers put the constants of a program down in the order in which it uses them, so a place a little
// behind the last one of these is only written as that step. Such bytes also stand where they mean something else; that costs a
// little and does no harm, as long as the way back is exact: `places` is added so that no other number behind such a byte looks
// like a place.
enum { NEAR = 64 };
static u32 places, first;                                               // first: where the constants begin
static int is_ref(u8 b) { return b == 0xe8 || (b & 0xc7) == 5; }
// Writes the places if `places` is not 0; -1 = that does not work here. Otherwise how many steps there would be.
static int refs(void) {
    int steps = 0;
    for (u32 i = code + 1, last = first; i <= code_end; i++) {
        if (!is_ref(image[i - 1])) continue;
        const u32 a = R32(image + i), t = a + i - code, step = t - last;
        if (t >= NEAR && t < limit && i + 4 <= code_end) {
            if (step < NEAR) { last = t; steps++; }
            if (places) { const u32 v = swap((step < NEAR ? step : t) + places); memcpy(image + i, &v, 4); }
            i += 4;
        } else if (places && swap(a) - places < limit) return -1;       // the unpacker would take it for a place
    }
    return steps;
}
static void unrefs(u8 *p) {
    for (u32 i = code + 1, last = first; i <= code_end; i++) {
        if (!is_ref(p[i - 1])) continue;
        u32 a = swap(R32(p + i)) - places;
        if (a < NEAR) a = last += a;
        if (a < limit) { a -= i - code; memcpy(p + i, &a, 4); i += 4; }
    }
}
static void rewrite_calls(void) {
    const size_t n = code_end - code;
    u8 *kept = malloc(n);
    memcpy(kept, image + code, n);
    limit = image_size;
    int most = 0;
    u32 best = 0;
    for (first = data - code; first < data_end - code; first += 4) { const int k = refs(); if (k > most) { most = k; best = first; } }
    first = best;
    for (places = 1 << 24; refs() < 0; places += 1 << 24) {
        if (places >> 24 == 255) fail("found no way to rewrite the calls");
        memcpy(image + code, kept, n);
    }
    free(kept);
}

// ---- is there a piece that is packed already? Where guessing costs more than copying, it is copied.
static void find_packed(void) {
    float *cost = malloc(sizeof *cost * (data_end - data));
    double here = 0, best = 60;                                         // the extra steps cost about this many bytes
    run(image + data, data, data_end - data, 1, 0, 0, cost);
    for (u32 i = data, from = data; i < data_end; i++) {
        here += cost[i - data] / 8 - 1;
        if (here < 0) { here = 0; from = i + 1; }
        if (here > best) { best = here; raw = from; raw_end = i + 1; }
    }
    if (raw && raw_end > data_end - 8) raw_end = data_end - 8;
    free(cost);
}

static void tune(double time) {
    search(image, code, code_end - code, 0, time * .8);
    search(image, data, (raw ? raw : data_end) - data, 1, time * .2);
    double best = total(), was = best, t;
    for (int k = 0; k < 8; k++) {
        float *v = (float *[]) { &M.learn, &M.fix, &M.weight, &M.doubt }[k / 2], old = *v;
        *v = roundf(old * (k & 1 ? .8f : 1.25f) * 1e5f) / 1e5f;
        logs_init();
        if ((t = total()) < best) best = t; else { *v = old; logs_init(); }
    }
    printf("  other settings: %.0f -> %.0f bytes\n  for the next time: -e %g -l %g -g %g -f %g -m ", was, best, M.doubt, M.learn, M.weight, M.fix);
    for (int i = 0; i < 2 * N; i++) printf("%x,", M.mask[i / N][i % N]);
    for (int i = 0; i < SETS; i++) printf("%x%s", M.looks[i], i < SETS - 1 ? "," : "\n");
}

// ---- the numbers for unpress.asm --------------------------------------------------------------------------------
static void write_numbers(int with_resources) {
    FILE *f = create("press.inc");
    fprintf(f, "%%define N %d\n%%define SETS %d\n%%define BITS %d\n%%define PRIME 0%xh\n", N, SETS, M.bits, M.prime);
    fprintf(f, "%%define DOUBTS __float32__(%.9g)\n%%define LEARNING __float32__(%.9g)\n%%define FIXING __float32__(%.9g)\n%%define WEIGHT __float32__(%.9g)\n",
        M.doubt, -M.learn / 8388608.f, M.fix * 8388608.f, first_weight());
    for (int k = 0; k < 2; k++) {
        fprintf(f, "%%define MASKS%d ", k);
        for (int i = 0; i < N; i++) fprintf(f, "%s%d", i ? "," : "", M.mask[k][i] | 0x80);
        fputc('\n', f);
    }
    fprintf(f, "%%define LOOKING ");
    for (int i = 0; i < SETS; i++) fprintf(f, "%s%d", i ? "," : "", M.looks[i]);
    fputc('\n', f);
#define LIST(k) fprintf(f, "%%define LISTS%d ", k); for (size_t i = 0; i < sizeof list##k; i++) fprintf(f, "%s%d", i ? "," : "", list##k[i]); fputc('\n', f);
    LIST(0) LIST(1)
    fprintf(f, "%%define ENTRY 0%xh\n%%define CODE 0%xh\n%%define CODELEN %u\n%%define GAP %u\n", R32(opt + 16), code, code_end - code, data - code_end);
    fprintf(f, "%%define DATALEN %u\n%%define RAWLEN %u\n%%define TAILLEN %u\n", (raw ? raw : data_end) - data, raw_end - raw, raw ? data_end - raw_end : 0);
    fprintf(f, "%%define PLACES 0%xh\n%%define NEAR %d\n%%define FIRST 0%xh\n%%define LIMIT 0%xh\n%%define MARK %u\n%%define IMAGESIZE 0%xh\n%%define IATPLACE 0%xh\n", places, NEAR, first, limit, mark, end, iat);
    fprintf(f, "%%define WINDOWS %d,%d\n%%define SUBSYSTEM %d\n%%define STACK %llu\n%%define STACKNOW %llu\n", R16(opt + 48), R16(opt + 50), R16(opt + 68), (unsigned long long)R64(opt + 72), (unsigned long long)R64(opt + 80));
    fprintf(f, "%%define RESSIZE %u\n%%define RESPLACE %d\n", with_resources ? dir[RESOURCES].size : 0, with_resources ? RESPLACE : 0);
    fprintf(f, "%%define NAMES 0%xh\n", names);
    fclose(f);
}

static void read_masks(const char *v) {                                 // -m: masks for code, for data, looks; hexadecimal, commas between
    for (int i = 0; i < 2 * N + SETS; i++) {
        char *e;
        const u32 m = (u32)strtoul(v, &e, 16);
        if (e == v || (i < 2 * N ? m > 0xffff : m > 16)) fail("-m wants %d numbers", 2 * N + SETS);
        if (i < 2 * N) M.mask[i / N][i % N] = (u16)m; else M.looks[i - 2 * N] = (u8)m;
        v = e + (*e == ',');
    }
}

int main(int argc, char **argv) {
    const char *in_name = 0, *out_name = 0, *source = "src/unpress.asm", *nasm = "nasm";
    double time = 0;
    int verbose = 0, with_resources = 1, weigh_only = 0;
    for (int i = 1; i < argc; i++) {
        const char *a = argv[i], *v = i + 1 < argc ? argv[i + 1] : "";
        if (*a != '-') { if (!in_name) in_name = a; else out_name = a; continue; }
        switch (a[1]) {
        case 'v': verbose = 1; continue;
        case 'r': with_resources = 0; continue;
        case 'w': weigh_only = 1; continue;
        case 's': source = v; break;
        case 'd': folder = v; break;
        case 'n': nasm = v; break;
        case 't': time = atof(v); break;
        case 'e': M.doubt = (float)atof(v); break;
        case 'l': M.learn = (float)atof(v); break;
        case 'g': M.weight = (float)atof(v); break;
        case 'f': M.fix = (float)atof(v); break;
        case 'b': M.bits = atoi(v); break;
        case 'p': M.prime = (u32)strtoul(v, 0, 16) | 1; break;
        case 'm': read_masks(v); break;
        default: fail("what is %s? See the first lines of press.c", a);
        }
        i++;
    }
    if (!out_name) fail("press in.exe out.exe [-t SECONDS] [-r] [-v]");
    if (M.bits < 18 || M.bits > 26) fail("-b 18..26");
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

    logs_init();
    rewrite_calls();
    find_packed();
    if (weigh_only) { printf("%.1f\n", total()); return 0; }
    if (time > 0) tune(time);

    // ---- pack, in the order in which it is unpacked: the first guesses look at what stands in front
    Out o = { 0 };
    u8 *mem = malloc(image_size + 4096);
    const u32 part_end = raw ? raw : data_end;
    double c_code, c_data;
    memset(mem, 0, image_size + 4096);
    o.range = 1;
    memcpy(mem + code, image + code, code_end - code);
    c_code = piece(mem, code, code_end, 0, &o, 0);
    memcpy(mem + data, image + data, data_end - data);
    c_data = piece(mem, data, part_end, 1, &o, 0);
    if (raw) c_data += piece(mem, raw_end, data_end, 1, &o, 0);
    u8 *stream = out_end(&o, &packed);
    if (verbose) {
        printf("  code %u -> %.0f bytes, data %u -> %.0f, copied as it is %u, pointers %ld, functions %d\n", code_end - code, c_code, data_end - data - (raw_end - raw), c_data, raw_end - raw, pointers, funcs);
    }

    // ---- unpack again and compare
    memset(mem, 0, image_size + 4096);
    In in = { stream, 1, 0, 0 };
    piece(mem, code, code_end, 0, 0, &in);
    piece(mem, data, part_end, 1, 0, &in);
    if (raw) { memcpy(mem + raw, image + raw, raw_end - raw); piece(mem, raw_end, data_end, 1, 0, &in); }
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
