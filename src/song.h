// song.h - the listener's own song in place of the built-in music.
//
// song_load() of app.h does it all, in a thread of its own, while the show goes on. As soon as the first minute is decoded the
// song plays: song_start(). Loudness and attacks alone move the picture then. When the rest is decoded, song_analyse() hears the
// whole song, and its bars and beats take over softly, in about four seconds.
// From then on music_render(), music_at() and music_length() answer for that song. The samples (left, right, left, right, about
// -1..1) stay where they are.
//
// The rate is the one of the file (44100, 48000, ...). Only song_render() changes it to `song_rate`, for the sound card: what is
// heard in a song, and so its show, is the same on every computer.
// Other threads call music_render() and music_at() all the time, so every change comes in one step at the very end.
#ifndef SONG_H
#define SONG_H
#include "demo.h"
#include "listen.h"
void song_start(const float *stereo, long frames, int rate);
void song_analyse(const float *stereo, long frames, int rate);
extern float *song_before;                      // the samples of the song before; whoever called song_load() may give them back half a second later

// Second 0 of music_at() is the first second of the song. Bars and beats are those of the song. One bar of the show always has
// four beats: in 3/4 the beats are right and the bar lines run across those of the song. Without a sure beat a bar is four seconds.
// After the last second the file begins again.

// -DCOMPOSED=60.5 builds a program for one song: its show is not made by director.c, it is the plan of show.c. It begins eight
// bars before the bar at this second of the file; after the last second the file goes on with its beginning, up to that place.
#ifndef COMPOSED
#define COMPOSED 0
#endif

typedef struct Song Song;
extern const Song *volatile own;                // the song that plays. NULL = the built-in music
extern float song_ms;                           // milliseconds listen() took
const Heard *song_heard(const Song *);          // what listen() found: bars, parts, drops, how sure it is. 0 = no song, or not known yet
double song_bar_of(const Song *, double second);        // second of the file -> bar of the show, as music_at() counts
int   song_bars(const Song *);                  // the last bar of the show
void  song_levels(const Song *, double second, float level[6]);     // second of the file -> Heard.level there, 0..1
unsigned song_number(const Song *);             // belongs to this song; 0: a build with COMPOSED
struct Show *song_show(const Song *);           // what direct_song() made for it

// ---- between music.c and song.c -------------------------------------------------------------------------------
float song_length(const Song *);
void  song_render(const Song *, float *stereo, int64_t first, long frames);
void  song_at(const Song *, double t, Beat *b);
#endif
