// decode.h - music files into samples: FLAC, MP3 and WAV, all of it in here, nothing from the system.
//
// decode(): the whole file is in memory, followed by DECODE_PAD readable bytes (the bit readers look a little ahead).
// Gives left, right, left, right.. as floats, -1..1, in memory from take(); one channel goes to both sides, of more than
// two only the first two play. Returns 0 if this is no such file. It uses all cores and is never harmed by a broken
// file: what cannot be read stays silent.
#ifndef DECODE_H
#define DECODE_H
#include "app.h"
#include <immintrin.h>

enum { DECODE_PAD = 64, LONGEST = 1 << 28 };    // frames: 100 minutes at 44100, 2 GB
int    decode(const void *file, size_t bytes, float **stereo, long *frames, int *rate);

// The same music at another rate, again in memory from take(). *frames changes, too. 0 = no memory.
float *resample(const float *stereo, long *frames, int from, int to);

// ---- inside ---------------------------------------------------------------------------------------------------------
int decode_mp3(const uint8_t *file, size_t bytes, float **stereo, long *frames, int *rate);

// A place in a row of bits, the highest bit of a byte first. Never reads further than 8 bytes after `bytes`.
typedef struct { const uint8_t *data; size_t bytes, pos; } Bits;
typedef uint64_t __attribute__((may_alias, aligned(1))) Eight;
static inline uint64_t next64(const uint8_t *p) { return __builtin_bswap64(*(const Eight *)p); }
static inline uint64_t peek(const Bits *b) {                                // at least 57 bits, the first one on top
    size_t at = b->pos >> 3;
    return next64(b->data + (at < b->bytes ? at : b->bytes)) << (b->pos & 7);
}
static inline uint32_t get(Bits *b, int n) { uint64_t w = peek(b); b->pos += (size_t)n; return (uint32_t)(w >> 1 >> (63 - n)); }     // 0..32 bits

// ---- decode_hot.asm (or decode_hot.c, the same in plain C) ----------------------------------------------------------
#define HOT __attribute__((sysv_abi))           // Linux and Windows hand over arguments differently: here always the Linux way

// FLAC tells how far each sample is from a guess, and the guess is a weighted sum of the samples before it.
// rice(): n such differences (2, -3 written as 4, 5: the lowest bit is the sign), each a row of zeros, a 1 and k bits,
// to every step-th place of out. Returns 0 if the data ends before.
HOT int  rice(Bits *b, int32_t *out, int64_t step, int64_t n, int k);
// predict(): n differences left, right, left, right.. become samples, both channels at once, each with its own weights
// (newest sample first, then zeros). Before the first sample all is 0. pairs = half the number of weights, 1..16.
typedef struct { int64_t shift[2], c[36][2]; int waste[2], most; } Guess;
HOT void predict(int32_t *s, int64_t n, const Guess *g, int64_t pairs);

// MP3: numbers come in pairs, each pair one Huffman code, then a bit for the sign of each one that is not 0.
// quick[first 9 bits of the code] is the answer: bits 0..5 the length with signs, 6..11 where the sign of the second one
// is, 12..17 where that of the first one is, 18..21 the second number, 22..25 the first. Bit 30: 15 stands for more, `more`
// bits follow. Bit 31: the code is longer, and what is above is the number of the first leaf it can be. A leaf is the
// code (left in the upper half) and the answer. Out come the numbers to the power of 4/3, with their signs.
typedef struct { float power[8208]; uint64_t leaf[1600]; uint32_t quick[17][512]; } Codes;
HOT void pairs(Bits *b, float *out, int64_t n, const uint32_t *quick, const Codes *codes, int more);
// 64 sums of `rows` products: two numbers from x (then two `step` bytes further on..) times a row of 64: 1st, 2nd, 1st, 2nd..
HOT void mix(float *sum, const float *x, int64_t step, const float *matrix, int64_t rows);
// 32 moments of sound out of the last 16 rows of 64, v = the newest: from the 1st row the left half, from the 2nd the right..
HOT void fold(float *out, const float *v, const float *window);
#endif
