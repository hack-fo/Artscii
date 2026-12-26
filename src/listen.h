// listen.h - hears a whole song before it is played: beats, bars, parts, drops, drums. docs/LISTEN.md explains the way.
#ifndef LISTEN_H
#define LISTEN_H
#include "demo.h"

enum { HEARD_NOTHING, HEARD_BEATS, HEARD_BARS };            // sure: only loudness and attacks count | beats, too | bars, parts and drops, too
enum { PART_CALM, PART_MIDDLE, PART_BUILD, PART_FULL, PART_DROP };
typedef struct { int bar, bars, kind; float power, better; } Part;  // first bar, how many; power 0..1; better: how much more than the part before

typedef struct {
    int sure;                                               // HEARD_...
    float beat_sure, bar_sure;                              // 0..1, .5 and more = sure
    int steps;                                              // of 10 ms
    int beats; float *beat; unsigned char *place;           // seconds; place in the bar, 0 = the one
    int bars; float *bar;                                   // seconds of the ones
    int steady;                                             // 1 = one tempo from the first beat to the last
    int metre;                                              // beats in most of the bars
    int parts; Part *part;
    int best;                                               // the part that is the high point of the song
    unsigned char *level[6];                                // every 10 ms: low, mid, high, kick, snare, lead
} Heard;

Heard *listen(const float *stereo, long frames, int rate);   // give() it back; 0 = nothing to hear, or no memory
#endif
