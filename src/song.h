// song.h - the listener's own song in place of the built-in music.
//
// The platform decodes the file and calls song_analyse() once, from its own thread, while the show goes on.
// The samples (left, right, left, right, about -1..1) stay where they are until the next call.
// From then on music_render(), music_at() and music_length() answer for that song.
// song_analyse(NULL, 0, 0) goes back to the built-in music.
//
// The rate is the one of the file (44100, 48000, ...): the sound card is opened with it, nothing is resampled here.
// While song_analyse() works, music_render() and music_at() are still being called for the old music by other
// threads, so switch over in one step at the very end.
#ifndef SONG_H
#define SONG_H
#include "demo.h"
void song_analyse(const float *stereo, long frames, int rate);

// The song does not begin at its first second but at a good place: eight bars before its strongest drop. That is
// second 0 and bar 0 of music_at(); after the end it goes on with the beginning of the file, up to the good place.
// So the show may start at 0 as always. Bars and beats are those of the song, scenes of 8 or 16 bars fit its phrases.

// ---- between music.c and song.c -------------------------------------------------------------------------------
typedef struct Song Song;
extern const Song *volatile own;                // NULL = the built-in music
float song_length(const Song *);
void  song_render(const Song *, float *stereo, long first, long frames);
void  song_at(const Song *, double t, Beat *b);
#endif
