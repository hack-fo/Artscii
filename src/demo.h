// demo.h - what every part of the demo knows about the others.
#ifndef DEMO_H
#define DEMO_H
#include <stdint.h>
#include <stddef.h>

// Where the music is: t seconds, bar with fraction, beat 0..1 inside the beat, k 0..1 through the scene, levels 0..1.
typedef struct { float t, bar, beat, k; float low, mid, high, kick, snare, lead, all; } Beat;

// What a scene fills in. w = cols*sx, h = rows*sy samples; four planes of floats, 64-byte aligned,
// a row is w rounded up to 16 floats long. Colours are linear light (may be above 1), z = distance (0 = nothing there).
typedef struct { int cols, rows, sx, sy, w, h; float *r, *g, *b, *z; float *m; } Field;
// m = what it is made of (M_...), which only chooses the family of letters. Optional: every picture starts with 0.
enum { M_ANY, M_WALL, M_ROOF, M_WATER, M_LAMP, M_WIRE, M_MIRROR, M_SKY };
static inline int row_len(const Field *f) { return (f->w + 15) & ~15; }

typedef struct {
    const char *name;
    float bars;                                                             // how long it plays
    void (*init)(void);                                                     // once, at the start of the program
    void (*frame)(const Beat *, int cols, int rows, float aspect);          // once per picture, one thread
    void (*rows)(const Beat *, Field *, int y0, int y1);                    // sample rows y0..y1-1, called from many threads
} Scene;

// platform
void   par_for(int n, void (*fn)(void *ctx, int i), void *ctx);             // all cores, returns when all are done
void   spare_for(int n, void (*fn)(void *ctx, int i), void *ctx);           // the same for work that can wait: the pieces of par_for() go first
void  *mem(size_t bytes);                                                   // zeroed, 64-byte aligned, never freed
double now(void);                                                           // seconds

// music
void  music_init(int rate);
void  music_render(float *stereo, int64_t first, long frames);              // frames `first`.. of the endless loop
void  music_at(double t, Beat *b);                                          // straight from the score
float music_length(void);                                                   // seconds of one round

// world.h describes it
typedef struct World World;
const World *world(void);

// engine
void engine_init(int width, int height);
void engine_draw(const Beat *, const Scene *, uint32_t *bgra, int pitch_in_pixels);
// bgra often is memory of the graphics driver ("write combined"): fast only if every pixel is written once, a whole
// row of dots from left to right, and never read back.
extern float step_ms[3];                                                    // engine: milliseconds of the last picture: scene, choosing letters, setting letters

extern int engine_turned;                                                   // other colours for the scene, 0..4
extern const char engine_orders[];                                          // their names, four letters each with the space
extern float engine_light;                                                  // 0 dark .. 1 as always
extern float waited;                                                        // seconds since the last picture, by the clock of the computer

// What belongs to the song alone, and makes its show a demo of its own: director.c works it out, every scene asks for it.
// what < OWN_LUCK: heard in the song. From OWN_LUCK on: luck, the same in the whole show; from OWN_ACT on: other luck every time the scene comes back.
// Every scene has numbers of its own from OWN_LUCK and OWN_ACT on, or two would vary alike. The built-in music: always `usual`, the show as it was composed.
enum { OWN_BASS, OWN_BRIGHT, OWN_BUSY, OWN_WIDE, OWN_LEAD, OWN_LUCK = 8, OWN_ACT = 128 };   // much bass; much treble; many strokes; loud and soft parts far apart; much melody or voice
float vary(int what, float from, float to, float usual);                    // somewhere between the two
int   choose(int what, int many, int usual);                                  // 0 .. many-1
extern int made;                                                            // another number: the answers have changed, tables have to be made anew
extern float tint[6][3], sides[6][3];                                        // the colours of the show, see stage.h

// show.c: what plays when. The acts follow each other; after the last one the first comes again.
typedef struct { const Scene *scene; float from, bars; int turned; } Act;  // from: the bar of the scene where the act begins. turned: engine_turned; in a song the order of its colours, see colours_of() in director.c
extern const Act *show_plan;
extern int show_acts;
void show_title(void);                                                      // the first act shows the words of text_title
extern const Scene *const scene_list[];                                     // every scene once
extern const int scene_count;

#endif
