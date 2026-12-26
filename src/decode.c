// decode.c - WAV and FLAC (RFC 9639), which kind of file it is, and the change to the rate of the sound card.
#include "decode.h"
double sin(double), cos(double);

static int smaller(long a, long b) { return (int)(a < b ? a : b); }
static uint32_t little(const uint8_t *p, int n) { uint32_t v = 0; while (n--) v = v << 8 | p[n]; return v; }

static int usual(int rate) { return rate >= 8000 && rate <= 400000; }

// ---- the beginning first --------------------------------------------------------------------------------------------
void (*decode_begun)(const float *stereo, long frames, int rate);
static struct { void (*fn)(void *, int); void *ctx; int first; } rest;
static void later(void *unused, int i) { (void)unused; rest.fn(rest.ctx, rest.first + i); }

void in_order(int n, void (*fn)(void *, int), void *ctx, const float *out, long frames, int rate) {
    const int64_t minute = (int64_t)n * 60 * rate / (frames + 1) + 1;
    rest.fn = fn; rest.ctx = ctx; rest.first = minute < n ? (int)minute : n;
    spare_for(rest.first, fn, ctx);
    if (decode_begun) decode_begun(out, frames, rate);
    spare_for(n - rest.first, later, 0);
}

// ---- WAV ------------------------------------------------------------------------------------------------------------
typedef struct { const uint8_t *in; float *out; long frames; int size, block, kind; } Wav;
enum { STRETCH = 1 << 16 };                                                 // frames for one core at a time

static void wav_piece(void *ctx, int i) {
    const Wav *w = ctx;
    for (long k = (long)i * STRETCH, end = smaller(k + STRETCH, w->frames); k < end; k++)
        for (int side = 0; side < 2; side++) {
            const uint8_t *p = w->in + (size_t)k * w->block + (side && w->block > w->size ? w->size : 0);
            union { uint32_t u; float f; } v = { w->size < 8 ? little(p, w->size) << (32 - 8 * w->size) : 0 };
            if (w->size == 8) { double d; __builtin_memcpy(&d, p, 8); v.f = (float)d; }
            if (w->kind == 3 && v.u << 1 >= 0x90000000u) v.u = 0;           // a float that is no number, or far too large for a sound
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
        if (!usual(*rate) || w.size < 1 || w.block < w.size || !(w.kind == 1 ? w.size <= 4 : w.kind == 3 && (w.size == 4 || w.size == 8))) return 0;
        w.in = p;
        w.frames = smaller((long)(size / (unsigned)w.block), LONGEST);
        if (!w.frames || !(w.out = take((size_t)w.frames * 8))) return 0;
        in_order((int)((w.frames + STRETCH - 1) / STRETCH), wav_piece, &w, w.out, w.frames, *rate);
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
enum { PIECE = 1 << 18 };                                                   // bytes for one core at a time

static void flac_piece(void *ctx, int i) {
    const Flac *f = ctx;
    size_t at = f->start + (size_t)i * PIECE, end = at + PIECE, size;
    int64_t want = -1, spot[2] = { 0 };
    if (end > f->bytes) end = f->bytes;
    for (; at < end; at += size + !size) {
        size = want < 0 ? 0 : frame(f, at, want, spot);
        if (!size && (size = frame(f, at, -1, spot))) frame(f, at, spot[0], spot);                  // found one: now for real
        want = size ? spot[0] + spot[1] : -1;
    }
}

static int decode_flac(const uint8_t *file, size_t bytes, float **stereo, long *frames, int *rate) {
    Flac f = { .file = file, .bytes = bytes };
    size_t at = 4;
    int last = 0;
    int64_t spot[2];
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
    for (at = bytes; at-- > f.start; ) if (frame(&f, at, -1, spot)) { f.total = spot[0] + spot[1]; break; }       // the last frame knows how long it is
    if (at < f.start || f.total > LONGEST || !(f.out = take((size_t)f.total * 8 + 32))) return 0;
    in_order((int)((bytes - f.start + PIECE - 1) / PIECE), flac_piece, &f, f.out, (long)f.total, *rate);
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
// (Blackman's and Harris') lets the weights fade out after 40 of them on both sides: flat up to 20 kHz, mirror tones 90 dB down.
// 44100 to 48000 is 147 to 160: only 160 different distances ever happen, so their weights are worked out once.
enum { AROUND = 80, STEPS = 1024, MOST_TAPS = 2048 };

Rate *rate_new(int from, int to) {
    int a = from, b = to, i, j;
    while (b) { int left = a % b; a = b; b = left; }                        // the largest number that divides both
    const int steps = smaller(to / a, STEPS), taps = from > to ? (int)((int64_t)AROUND * from / to + 7) & ~7 : AROUND;     // to a lower rate: what is too high for it has to go
    Rate *r = taps > MOST_TAPS ? 0 : take(sizeof *r + (size_t)steps * (unsigned)taps * 8);
    if (!r) return 0;
    r->from = from / a; r->to = to / a; r->steps = steps; r->taps = taps;
    const float cut = from > to ? (float)to / (float)from : 1;
    for (i = 0; i < steps; i++) for (j = 0; j < taps; j++) {
        double x = 3.14159265358979 * ((double)i / steps + taps / 2 - 1 - j), c = cos(x / (taps / 2)), w = x == 0 ? cut : sin(cut * x) / x;
        r->weight[(i * taps + j) * 2] = r->weight[(i * taps + j) * 2 + 1] = (float)(w * (.21747 + c * (.45325 + c * (.28256 + c * .04672))));
    }
    return r;
}

void rate_play(const Rate *r, const float *in, long frames, long start, int64_t first, float *out, long n) {
    float edge[2 * MOST_TAPS];
    for (; n--; first++, out += 2) {
        const int64_t at = first * r->from;
        const long from = (long)((at / r->to + start) % frames) - r->taps / 2 + 1;
        const float *w = r->weight + (size_t)(at % r->to * r->steps / r->to) * (unsigned)(2 * r->taps), *p = in + 2 * from;
        if (from < 0 || from + r->taps > frames) {                          // round the end
            for (int j = 0; j < 2 * r->taps; j++) edge[j] = in[(from + j / 2 + frames) % frames * 2 + (j & 1)];
            p = edge;
        }
        __m256 sum = _mm256_setzero_ps();
        for (int j = 0; j < 2 * r->taps; j += 8) sum = _mm256_fmadd_ps(_mm256_loadu_ps(p + j), _mm256_loadu_ps(w + j), sum);
        __m128 two = _mm_add_ps(_mm256_castps256_ps128(sum), _mm256_extractf128_ps(sum, 1));
        _mm_storel_pi((__m64 *)out, _mm_add_ps(two, _mm_movehl_ps(two, two)));
    }
}
