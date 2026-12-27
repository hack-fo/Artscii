// director.h - the show for somebody's own song, and the strokes of the drums. docs/DIRECTOR.md explains the way.
#ifndef DIRECTOR_H
#define DIRECTOR_H
#include "demo.h"

struct Song;
struct Show *direct_song(const struct Song *);  // finds the strokes of a song and makes its plan, in memory of take(). song.c calls it before the song plays
void direct(void);                              // before every picture. Another song than before: takes its strokes and its plan (show_plan, show_acts)
void act_on(const Act *, float start, Beat *);  // the act that plays, and the bar of the music where it began: sets Beat.k, colours, light and act_time

// A show set by hand (docs/PLAN.md), read by main.c. The lines are acts, but: scene 0 = as it is without a plan; bars < 0 = seconds, 0 = up to the next part
enum { PLAN_MOST = 1000 };
extern Act plan_line[PLAN_MOST];
extern int plan_lines;                          // 0 = there is none
double second_of(const struct Song *, double bar);      // of the song or, 0, of the built-in music; its last second, if there is no such bar

// Bar `start` of the music is bar 0 of the scene. With every bar of the music the scene goes on by `pace` bars, a stroke of the drums
// ages by `age` bars: slow scenes, quick drums. All of them 1 in the built-in show.
extern struct ActTime { float start, pace, age; } act_time;

// Every stroke of the music, in order. is: two bits each for the kick (1, 2), the snare (4, 8), any of them (16, 32); the first of the two = hard, the second = soft
typedef struct { float bar; int is; } Stroke;
extern Stroke *stroke;
extern int strokes, stroke_bars;                // how many; after so many bars the music begins again
#endif
