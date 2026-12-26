// letters.h - the two inner loops of the letter engine. letters.asm holds them in assembler, letters.c the same in plain C
// (build with -DPLAIN_C to use those); both give exactly the same picture, test/twins.c proves it.
#ifndef LETTERS_H
#define LETTERS_H
#include <stdint.h>

// One row of cells: light in, letters and colours out. letters.asm knows the order of these fields.
typedef struct {
    const float *r, *g, *b, *z, *m;     // the first of the five sample rows
    int64_t pitch;                      // bytes from one sample row to the next
    int64_t cells;                      // rounded up to a multiple of 8
    int32_t *letter;                    // in: the letter of the picture before, out: the new one (0 = space, 94 = ~)
    float *told, *held;                 // brightness when the letter last changed; brightness it was chosen for
    float *ink, *paper, *lum;           // r, g and b one after the other, `plane` bytes apart. lum: the light that glows
    int64_t plane;
    const float *grain;                 // a little noise for every cell, so that even areas are not one letter
    const int32_t *turn;                // -1: this cell may change its letter now
    const float *curve;                 // three curves of CURVE steps over sqrt(light)
    const int32_t *ramps;               // 8 families of LEVELS letters, dark to bright
    const uint8_t *shape;               // the best letter for each of the 32768 patterns of 3 x 5 samples
    const float *miss;                  // how badly each letter fits a pattern: 96 numbers a letter, three of them to be added
} Choose;

// Some lines of pixels through one row of cells.
typedef struct {
    uint32_t *out;
    int64_t pitch;                      // bytes from line to line
    int64_t cells, fours;               // how many cells; width of a cell in steps of four pixels
    int64_t lines;
    const int16_t *light;               // 32 numbers a cell, see engine.c
    const uint8_t *const *letter;       // the picture of every cell's letter, one byte a pixel
    const int16_t *down;                // for every line 16 times how far down in the cell it is, 0..32767
    const int16_t *dither;              // 4 lines of 16
    int64_t first;                      // number of the first line, for the dither
} Set;

enum { CURVE = 1024, LEVELS = 20 };

void letters_choose(const Choose *);
void letters_set(const Set *);
#endif
