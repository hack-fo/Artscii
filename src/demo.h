// demo.h - what every part of the demo knows about the others.
#ifndef DEMO_H
#define DEMO_H
#include <stdint.h>
#include <stddef.h>

// Where the music is: t seconds, bar with fraction, beat 0..1 inside the beat, k 0..1 through the scene, levels 0..1.
typedef struct { float t, bar, beat, k; float low, mid, high, kick, snare, lead, all; } Beat;

// What a scene fills in. w = cols*sx, h = rows*sy samples; four planes of floats, 64-byte aligned,
// a row is w rounded up to 16 floats long. Colours are linear light (may be above 1), z = distance (0 = nothing there).
typedef struct { int cols, rows, sx, sy, w, h; float *r, *g, *b, *z; } Field;

typedef struct {
    const char *name;
    float bars;                                                             // how long it plays
    void (*init)(void);                                                     // once, at the start of the program
    void (*frame)(const Beat *, int cols, int rows, float aspect);          // once per picture, one thread
    void (*rows)(const Beat *, Field *, int y0, int y1);                    // sample rows y0..y1-1, called from many threads
} Scene;

// platform
void   par_for(int n, void (*fn)(void *ctx, int i), void *ctx);             // all cores, returns when all are done
void  *mem(size_t bytes);                                                   // zeroed, 64-byte aligned, never freed
double now(void);                                                           // seconds

// music
void  music_init(int rate);
void  music_render(float *stereo, long first, long frames);                 // frames `first`.. of the endless loop
void  music_at(double t, Beat *b);                                          // straight from the score
float music_length(void);                                                   // seconds of one round

// world.h describes it
typedef struct World World;
const World *world(void);

// engine
void engine_init(int width, int height);
void engine_draw(const Beat *, const Scene *, uint32_t *bgra, int pitch_in_pixels);

#endif
