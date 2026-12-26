// decode.c - WAV and FLAC (RFC 9639), which kind of file it is, and the change to another sampling rate.
#include "decode.h"
double sin(double), sqrt(double);

typedef int32_t __attribute__((may_alias)) Whole;                           // whole numbers in the place of the later floats

static int smaller(long a, long b) { return (int)(a < b ? a : b); }
static uint32_t little(const uint8_t *p, int n) { uint32_t v = 0; while (n--) v = v << 8 | p[n]; return v; }

static int usual(int rate) { return rate >= 4000 && rate <= 400000; }

// ---- WAV ------------------------------------------------------------------------------------------------------------
typedef struct { const uint8_t *in; float *out; long frames; int size, block, kind; } Wav;
enum { STRETCH = 1 << 16 };                                                 // frames for one core at a time

static void wav_piece(void *ctx, int i) {
    const Wav *w = ctx;
    for (long k = (long)i * STRETCH, end = smaller(k + STRETCH, w->frames); k < end; k++)
        for (int side = 0; side < 2; side++) {
            const uint8_t *p = w->in + (size_t)k * w->block + (side && w->block > w->size ? w->size : 0);
            union { uint32_t u; int32_t i; float f; } v = { little(p, w->size) << (32 - 8 * w->size) };
            w->out[2 * k + side] = w->kind == 3 ? v.f : (float)(int32_t)(w->size == 1 ? v.u ^ 0x80000000u : v.u) * (1 / 2147483648.f);
        }
}

static int decode_wav(const uint8_t *file, size_t bytes, float **stereo, long *frames, int *rate) {
    Wav w = { 0 };
    size_t at = 12, size;
    for (; at + 8 <= bytes; at += 8 + size + (size & 1)) {                  // a row of boxes: name, size, content
        const uint8_t *p = file + at + 8;
        size = little(p - 4, 4);
        if (size > bytes - at - 8) size = bytes - at - 8;                   // cut off, or never filled in
        uint32_t name = little(p - 8, 4);
        if (name == 0x20746d66 && size >= 16) {                             // "fmt "
            w.kind = (int)little(p, 2);
            if (w.kind == 0xfffe && size >= 26) w.kind = (int)little(p + 24, 2);
            *rate = (int)little(p + 4, 4);
            w.block = (int)little(p + 12, 2);
            w.size = (int)(little(p + 14, 2) + 7) / 8;
        }
        if (name != 0x61746164) continue;                                   // "data"
        if (!usual(*rate) || w.size < 1 || w.size > 4 || w.block < w.size || (w.kind != 1 && !(w.kind == 3 && w.size == 4))) return 0;
        w.in = p;
        w.frames = smaller((long)(size / (unsigned)w.block), LONGEST);
        if (!w.frames || !(w.out = take((size_t)w.frames * 8))) return 0;
        par_for((int)((w.frames + STRETCH - 1) / STRETCH), wav_piece, &w);
        *stereo = w.out;
        *frames = w.frames;
        return 1;
    }
    return 0;
}

// ---- FLAC -----------------------------------------------------------------------------------------------------------
// The music comes in frames of some 4096 samples that know nothing of each other. The file does not say where they
// begin, but a frame starts with 14 fixed bits, has a checksum over its first bytes and one over all of it. So every
// core takes a stretch of the file, looks for the first frame that begins in there and goes on from frame to frame.
typedef struct { const uint8_t *file; size_t bytes, start; float *out; int64_t total; int block, bits; } Flac;
enum { PIECE = 1 << 18 };                                                   // bytes for one core at a time

// A checksum is the remainder of a division of polynomials: the bits of the data by x^16 + x^15 + x^2 + 1. What stands 128
// places further left has the remainder of itself times x^128, so sixteen bytes are folded onto the next sixteen.
static uint32_t crc_bytes(const uint8_t *p, size_t n, uint32_t c, uint32_t by) {        // the plain way, for a few bytes
    while (n--) {
        c ^= (uint32_t)*p++ << 8;
        for (int i = 0; i < 8; i++) c = c << 1 ^ (c & 0x8000 ? 0x10000 | by : 0);
    }
    return c;
}
static uint32_t crc16(const uint8_t *p, size_t n) {
    __m128i turn = _mm_set_epi8(0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15), by = _mm_set_epi64x(0x1666, 0x106), x = _mm_setzero_si128();     // x^192, x^128
    uint8_t rest[16];
    for (; n >= 16; n -= 16, p += 16)
        x = _mm_shuffle_epi8(_mm_loadu_si128((const __m128i *)p), turn) ^ _mm_clmulepi64_si128(x, by, 0x00) ^ _mm_clmulepi64_si128(x, by, 0x11);
    _mm_storeu_si128((__m128i *)rest, _mm_shuffle_epi8(x, turn));
    return crc_bytes(p, n, crc_bytes(rest, 16, 0, 0x8005), 0x8005);
}

static int32_t signed_last(int32_t v) { return (int32_t)((uint32_t)v << 1) ^ v >> 31; }     // 0 -1 1 -2 2 -> 0 1 2 3 4
static int32_t get_signed(Bits *b, int n) { return n ? (int32_t)(get(b, n) << (32 - n)) >> (32 - n) : 0; }

// One channel of a frame: the first samples as they are, then how far each one is from its guess. `side` is its place
// in the guesses for predict(). step = 0: nobody wants to hear it, only find its end.
static int channel(Bits *b, Whole *s, int64_t step, int n, int bits, Guess *g, int side) {
    static const int8_t simple[4][4] = { { 1 }, { 2, -1 }, { 3, -3, 1 }, { 4, -6, 4, -1 } };
    int kind = (int)get(b, 8), order, first, zeros = 0, i, j;
    if (kind & 1) do zeros++; while (!get(b, 1) && zeros < bits);           // the lowest bits are all 0 and left out
    kind >>= 1;
    bits -= zeros;
    order = kind == 0 ? 1 : kind == 1 ? 0 : kind >= 32 ? kind - 31 : kind - 8;
    first = kind == 1 ? n : order;
    if (kind > 63 || order < 0 || (kind < 32 && order > 4) || first > n || bits < 1) return 0;
    for (i = 0; i < first; i++) s[i * step] = get_signed(b, bits);
    if (kind == 0) for (; i < n; i++) s[i * step] = 0;                      // always the same value: no difference
    if (kind >= 32) {
        int size = (int)get(b, 4) + 1;
        if ((g->shift[side] = get(b, 5)) > 15) return 0;
        for (i = 0; i < order; i++) g->c[i][side] = get_signed(b, size);
    } else for (i = 0; i < 4 && order; i++) g->c[i][side] = simple[order - 1][i];

    if (kind > 1) {                                                         // the differences, in 1, 2, 4.. parts with a k of their own
        int five = (int)get(b, 2), parts = (int)get(b, 4), size = n >> parts, done = order;
        if (five > 1 || size << parts != n || size < order) return 0;
        for (int end = size; end <= n; done = end, end += size) {
            int k = (int)get(b, 4 + five);
            if (k == (five ? 31 : 15)) {                                    // written out plainly
                for (k = (int)get(b, 5); done < end; done++) s[done * step] = signed_last(get_signed(b, k));
            } else if (b->pos > b->bytes * 8 || !rice(b, (int32_t *)s + done * step, step, end - done, k)) return 0;
        }
    }
    if (step) for (i = first; i--; ) {                                      // make the first ones differences, too, from a guess out of silence
        int64_t sum = 0;
        for (j = 0; j < i && j < order; j++) sum += g->c[j][side] * s[(i - 1 - j) * step];
        s[i * step] = signed_last((int32_t)((uint32_t)s[i * step] - (uint32_t)(sum >> g->shift[side])));
    }
    g->waste[side] = zeros;
    if (g->most < order) g->most = order;
    return b->pos <= b->bytes * 8;
}

// Whole numbers, left right left right.., become floats, and the difference of two channels becomes two channels again.
// left' = (left if A) + (right if B, turned round if S, plus K, by H places)
static void finish(Whole *s, int n, int mode, const int *waste, float scale) {
    static const int8_t how[6][5][2] = {        // A, B, S, K, H for left and right
        { { -1, -1 }, {  0,  0 }, { 0,  0 }, { 0, 0 }, { 0, 0 } },          // one channel
        { { -1,  0 }, {  0, -1 }, { 0,  0 }, { 0, 0 }, { 0, 0 } },          // two
        { { -1, -1 }, {  0, -1 }, { 0, -1 }, { 0, 1 }, { 0, 0 } },          // left and difference
        { { -1,  0 }, { -1, -1 }, { 0,  0 }, { 0, 0 }, { 0, 0 } },          // difference and right
        { { -1, -1 }, { -1, -1 }, { 0, -1 }, { 1, 2 }, { 1, 1 } },          // middle and difference
    };
    const int8_t (*h)[2] = how[mode < 8 ? mode > 0 : mode - 6];
    __m256i part[6];
    for (int i = 0; i < 5; i++) part[i] = _mm256_broadcastq_epi64(_mm_cvtepi8_epi32(_mm_loadu_si32(h[i])));
    part[5] = _mm256_broadcastq_epi64(_mm_loadl_epi64((const __m128i *)waste));
    for (Whole last[8]; n > 0; n -= 4, s += 8) {
        Whole *p = s;
        if (n < 4) { for (int i = 0; i < 2 * n; i++) last[i] = s[i]; p = last; }                // what comes after belongs to another core
        __m256i x = _mm256_sllv_epi32(_mm256_loadu_si256((__m256i *)p), part[5]);
        __m256i a = _mm256_shuffle_epi32(x, 0xa0) & part[0], b = _mm256_shuffle_epi32(x, 0xf5) & part[1];
        b = _mm256_srav_epi32(_mm256_add_epi32(b ^ part[2], part[3]), part[4]);
        _mm256_storeu_ps((float *)p, _mm256_mul_ps(_mm256_cvtepi32_ps(_mm256_add_epi32(a, b)), _mm256_set1_ps(scale)));
        if (n < 4) for (int i = 0; i < 2 * n; i++) s[i] = last[i];
    }
}

// The frame that begins at byte `at`: returns its length, 0 if there is none. want < 0: only looks whether it is a
// good one, and where it belongs. Otherwise it has to belong there, and goes into place. The samples are worked out
// as whole numbers right where the floats will stand: that saves a buffer and keeps everything near.
static size_t frame(const Flac *f, size_t at, int64_t want, int64_t *place, int *length) {
    const uint8_t *h = f->file + at;
    if (h[0] != 0xff || (h[1] & 0xfe) != 0xf8) return 0;
    Bits b = { f->file, f->bytes, at * 8 + 32 };
    int size = h[2] >> 4, rate = h[2] & 15, mode = h[3] >> 4, more, n, c;
    if (!size || rate == 15 || mode > 10 || h[3] & 1) return 0;
    uint64_t number = get(&b, 8);                                           // written like a letter in UTF-8
    more = (int)_lzcnt_u32(~(uint32_t)(number << 24));
    if (more == 1 || more > 7) return 0;
    for (number &= 0x7fu >> more; more > 1; more--) number = number << 6 | (get(&b, 8) & 63);
    n = size == 1 ? 192 : size < 6 ? 144 << size : size < 8 ? (int)get(&b, 8 * size - 40) + 1 : 1 << size;
    if (rate > 11) get(&b, rate == 12 ? 8 : 16);
    uint32_t check = crc_bytes(h, (b.pos >> 3) - at, 0, 0x700) >> 8;
    if (check != get(&b, 8)) return 0;
    *place = (int64_t)(h[1] & 1 ? number : number * (unsigned)f->block);    // counted in samples or in frames
    *length = n;
    if (want >= 0 && (*place != want || want + n > f->total)) return 0;

    Whole nowhere[1], *out = want < 0 ? nowhere : (Whole *)f->out + 2 * want;
    Guess g[2] = { 0 };                                                     // the second one for what is not heard
    int good = 1, channels = mode < 8 ? mode + 1 : 2, side;
    for (c = 0; c < channels && good; c++) {
        side = want < 0 || c > 1;                                           // the third and more are not heard
        good = channel(&b, side ? nowhere : out + c, side ? 0 : 2, n, f->bits + (mode == 9 ? !c : mode > 7 && c), g + side, c & 1);
    }
    b.pos = (b.pos + 7) & ~(size_t)7;
    size_t end = b.pos >> 3;
    good = good && end + 2 <= f->bytes && crc16(h, end - at) == get(&b, 16);
    if (want >= 0) {
        predict((int32_t *)out, n, g, (g->most + 1) / 2 + !g->most);
        finish(out, n, mode, g->waste, good ? 1.f / (float)(1u << (f->bits - 1)) : 0);
    }
    return good ? end + 2 - at : 0;
}

static void flac_piece(void *ctx, int i) {
    const Flac *f = ctx;
    size_t at = f->start + (size_t)i * PIECE, end = at + PIECE, size;
    int64_t want = -1, place = 0;
    int n = 0;
    if (end > f->bytes) end = f->bytes;
    for (; at < end; at += size + !size) {
        size = want < 0 ? 0 : frame(f, at, want, &place, &n);
        if (!size && (size = frame(f, at, -1, &place, &n))) frame(f, at, place, &place, &n);        // found one: now for real
        want = size ? place + n : -1;
    }
}

static int decode_flac(const uint8_t *file, size_t bytes, float **stereo, long *frames, int *rate) {
    Flac f = { .file = file, .bytes = bytes };
    size_t at = 4;
    int last = 0, n;
    if (bytes < 42 || file[4] & 127) return 0;                              // the first box is always the one with the numbers
    f.block = file[10] << 8 | file[11];
    *rate = (int)(next64(file + 18) >> 44);
    f.bits = (int)(next64(file + 18) >> 36 & 31) + 1;
    while (!last) {                                                         // names, pictures: not needed
        if (at + 4 > bytes) return 0;
        last = file[at] >> 7;
        at += 4 + ((size_t)file[at + 1] << 16 | file[at + 2] << 8 | file[at + 3]);
    }
    if (at >= bytes || f.bits > 24 || !usual(*rate)) return 0;
    f.start = at;
    for (at = bytes; at-- > f.start; ) if (frame(&f, at, -1, &f.total, &n)) { f.total += n; break; }       // the last frame knows how long it is
    if (at < f.start || f.total > LONGEST || !(f.out = take((size_t)f.total * 8 + 32))) return 0;
    par_for((int)((bytes - f.start + PIECE - 1) / PIECE), flac_piece, &f);
    *stereo = f.out;
    *frames = (long)f.total;
    return 1;
}

// ---- which is it? -----------------------------------------------------------------------------------------------------
int decode(const void *data, size_t bytes, float **stereo, long *frames, int *rate) {
    const uint8_t *file = data;
    while (bytes > 10 && (little(file, 4) & 0xffffff) == 0x334449) {        // "ID3": names and pictures of an MP3 (some put it before others, too)
        size_t skip = 10 + ((size_t)file[6] << 21 | file[7] << 14 | file[8] << 7 | file[9]);
        if (skip >= bytes) return 0;
        file += skip; bytes -= skip;
    }
    if (bytes < 44) return 0;
    uint32_t name = little(file, 4);
    return name == 0x43614c66 ? decode_flac(file, bytes, stereo, frames, rate)                                          // "fLaC"
         : name == 0x46464952 && little(file + 8, 4) == 0x45564157 ? decode_wav(file, bytes, stereo, frames, rate)      // "RIFF" "WAVE"
         : decode_mp3(file, bytes, stereo, frames, rate);
}

// ---- another rate -----------------------------------------------------------------------------------------------------
// Between two samples a sound is the sum of all samples around, each one weighted with sin(x)/x of its distance. A window
// (Kaiser's) lets the weights fade out after 32 of them on both sides: flat up to 20 kHz, mirror tones 90 dB down.
// 44100 to 48000 is 147 to 160: only 160 different distances ever happen, so their weights are worked out once.
enum { AROUND = 64, STEPS = 1024 };
typedef struct { const float *in; float *out, *weight; long frames, count; int from, to, steps, taps; } Rate;

static float bessel(float x) { float sum = 1, part = 1; for (int i = 1; i < 30; i++) sum += part *= x * x / (4.f * (float)(i * i)); return sum; }

static void rate_piece(void *ctx, int i) {
    const Rate *r = ctx;
    float edge[4096];
    for (long k = (long)i * STRETCH, end = smaller(k + STRETCH, r->count); k < end; k++) {
        int64_t at = (int64_t)k * r->from;
        long first = (long)(at / r->to) - r->taps / 2 + 1;
        const float *w = r->weight + (size_t)(at % r->to * r->steps / r->to) * (unsigned)(2 * r->taps), *in = r->in + 2 * first;
        if (first < 0 || first + r->taps > r->frames) {                     // before the beginning and after the end is silence
            for (int j = 0; j < 2 * r->taps; j++) edge[j] = first + j / 2 >= 0 && first + j / 2 < r->frames ? in[j] : 0;
            in = edge;
        }
        __m256 sum = _mm256_setzero_ps(), more = sum;                       // two sums: the processor works on one while the other is not ready yet
        for (int j = 0; j < 2 * r->taps; j += 16) {
            sum = _mm256_fmadd_ps(_mm256_loadu_ps(in + j), _mm256_loadu_ps(w + j), sum);
            more = _mm256_fmadd_ps(_mm256_loadu_ps(in + j + 8), _mm256_loadu_ps(w + j + 8), more);
        }
        sum = _mm256_add_ps(sum, more);
        __m128 two = _mm_add_ps(_mm256_castps256_ps128(sum), _mm256_extractf128_ps(sum, 1));
        _mm_storel_pi((__m64 *)(r->out + 2 * k), _mm_add_ps(two, _mm_movehl_ps(two, two)));
    }
}

float *resample(const float *stereo, long *frames, int from, int to) {
    int a = from, b = to, i, j;
    while (b) { int rest = a % b; a = b; b = rest; }                        // the largest number that divides both
    Rate r = { .in = stereo, .frames = *frames, .from = from / a, .to = to / a };
    r.steps = smaller(r.to, STEPS);
    r.taps = from > to ? (int)((int64_t)AROUND * from / to + 7) & ~7 : AROUND;      // to a lower rate: what is too high for it has to go
    r.count = (long)((int64_t)*frames * r.to / r.from);
    if (r.taps > 2048 || r.count > LONGEST || !(r.out = take((size_t)r.count * 8)) || !(r.weight = take((size_t)r.steps * (unsigned)r.taps * 8))) return 0;
    float cut = from > to ? (float)to / (float)from : 1;
    for (i = 0; i < r.steps; i++) for (j = 0; j < r.taps; j++) {
        double x = (double)i / r.steps + r.taps / 2 - 1 - j, y = x / (r.taps / 2);
        double w = x == 0 ? cut : sin(3.14159265358979 * cut * x) / (3.14159265358979 * x);
        r.weight[(i * r.taps + j) * 2] = r.weight[(i * r.taps + j) * 2 + 1] = y * y < 1 ? (float)w * bessel(9.f * (float)sqrt(1 - y * y)) / bessel(9) : 0;
    }
    par_for((int)((r.count + STRETCH - 1) / STRETCH), rate_piece, &r);
    give(r.weight);
    *frames = r.count;
    return r.out;
}
