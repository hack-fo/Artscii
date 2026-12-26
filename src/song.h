// song.h - the listener's own song in place of the built-in music.
//
// The platform decodes the file and calls song_analyse() once, from its own thread, while the show goes on.
// The samples (left, right, left, right, about -1..1) stay where they are until the next call.
// From then on music_render(), music_at() and music_length() answer for that song.
// song_analyse(NULL, 0, 0) goes back to the built-in music.
//
// The rate is the one of the file (44100, 48000, ...): the sound card is opened with it, nothing is resampled here.
// While song_analyse() works, music_render() and music_at() are still being called for the old music by other
// threads, so the switch comes in one step at the very end.
#ifndef SONG_H
#define SONG_H
#include "demo.h"
#include "listen.h"
void song_analyse(const float *stereo, long frames, int rate);

// Second 0 of music_at() is the first second of the song. Bars and beats are those of the song. One bar of the show always has
// four beats: in 3/4 the beats are right and the bar lines run across those of the song. Without a sure beat a bar is four seconds.
// After the last second the file begins again.

// -DCOMPOSED=60.5 builds a program for one song: its show is not made by director.c, it is the plan of show.c. It begins eight
// bars before the bar at this second of the file; after the last second the file goes on with its beginning, up to that place.
#ifndef COMPOSED
#define COMPOSED 0
#endif

// Not wait at all: song_start() plays the song from its first second, at once, while loudness and attacks alone move the
// picture. When song_analyse() for the same samples is done, its bars and beats take over softly, in about four seconds.
void song_start(const float *stereo, long frames, int rate);

// What listen() found: bars, parts, drops, how sure it is. 0 = the built-in music, or not known yet.
const Heard *song_heard(void);
extern float song_ms;                           // milliseconds listen() took
double song_bar_of(double second);              // second of the file -> bar of the show, as music_at() counts
void song_levels(double second, float level[6]);        // second of the file -> Heard.level there, 0..1
unsigned song_number(void);                     // belongs to this song; 0: the built-in music, or a build with COMPOSED

// ---- between music.c and song.c -------------------------------------------------------------------------------
typedef struct Song Song;
extern const Song *volatile own;                // NULL = the built-in music
float song_length(const Song *);
void  song_render(const Song *, float *stereo, int64_t first, long frames);
void  song_at(const Song *, double t, Beat *b);
#endif
