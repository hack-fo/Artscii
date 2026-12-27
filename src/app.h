// app.h - between main.c (the show), pool.c (threads) and platform_win.c / platform_linux.c (the system).
#ifndef APP_H
#define APP_H
#include "demo.h"

// ---- main.c ---------------------------------------------------------------------------------------------------
int    app_main(int argc, char **argv);         // the switches: exit code, or -1 = none that ends here: open the window
void   show_init(void);
void   show_size(int width, int height);        // at the start and after every change of size
void   show_draw(double t, uint32_t *bgra, int pitch);     // the picture for second t of the music
void   show_key(int key);                       // 'F', ' ', '<', '>'
double show_pace(double woke, double period);   // evens out when the screen asked for a picture; feeds the rate display
int    show_every(double period);               // show a new picture at every 1st, 2nd, 3rd.. refresh of the screen
extern int   hud, want_window, want_gdi, want_mute, threads;    // F, --window, --gdi, --mute, --threads
extern char *own_song;                          // a file given on the command line

extern volatile int quit;

// The clock of the music. The sound card says now and then what it is playing; in between time runs by itself.
// The sound thread alone lets the clock run: it looks at sound_order, and when that has changed it empties the sound
// card, starts again at clock_at(now()) and calls clock_set(that second, !paused). Without a sound card it does the same.
extern volatile int sound_order, paused;
extern int song_rate;
void   clock_set(double song, int running);     // jump, stop, go on
void   clock_heard(double song, double when);   // second `song` was in the air at now() == when
double clock_at(double when);

// ---- song.c ------------------------------------------------------------------------------------------------------
int    song_load(const char *path);             // plays the file from its first second, as soon as it can; returns when it is heard, too. 0 = cannot read it

// ---- pool.c: par_for() of demo.h on top of these ---------------------------------------------------------------
void pool_init(int threads);
void sys_thread(void (*fn)(void *), void *arg);
void sys_sleep_on(volatile int *p, int seen);   // sleep as long as *p == seen; may wake up for nothing
void sys_wake(volatile int *p);                 // everybody who sleeps on p
void fast_floats(void);                         // this thread: numbers near zero count as zero (they are slow otherwise)

// ---- platform -------------------------------------------------------------------------------------------------
void  mem_part(int part);                       // from now on mem() takes from part 0 (kept) or 1 (emptied by this call)
void *take(size_t bytes);                       // zeroed as well, but give() returns it to the system; 0 = there is not so much
void  give(void *);
void *file_load(const char *path, size_t *bytes);       // give() it back; 64 bytes of 0 follow the file; 0 = there is none
char *beside(const char *name);                 // the path of a file in the folder of this program
void  say(const char *text);                    // console, or a box when there is none
int   file_save(const char *path, const void *data, size_t bytes);
int   cores(void);
int   card_rate(void);                          // samples a second of the sound card, 0 = not known
#define NO_SONG "Cannot play this file. FLAC up to 24 bits, MP3 or WAV.\n"
#endif
