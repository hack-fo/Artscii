// stage.h - the stage of the solid scenes: cubes, knot, tower ... in a dark room of wire over a floor that mirrors.
//
// A scene only says what stands there: in its frame() it calls stage_begin(), adds flat faces with four corners (boxes, tubes,
// single faces) and ends with stage_show(). Its rows() is stage_rows(), which is the same for all of them.
//
//   stage_drums()   the strokes of kick and snare of this scene so far, of whatever song is playing
//   orbit()         a camera that rides on them: every kick pushes it in, every snare swings it over to the other side
//   stage_show()    the faces as seen by the camera, in the mirror of the floor, and from the light (for the shadows)
//   stage_rows()    light, shadow, gloss, the room with its wires, and a rim of black round everything that stands in front
//
// Units are free (the shapes are 2 to 8 large), y is up. Time is counted in bars since the scene began.
#ifndef STAGE_H
#define STAGE_H
#include "demo.h"
#include "vec.h"

// Six colours, and those of the sides of a cube: right left top foot front back. The built-in show: as named, and pink orange white yellow blue green.
// A song has its own: director.c, colours_of()
#define ICE tint[0]
#define GOLD tint[1]
#define PINK tint[2]
#define VIOLET tint[3]
#define MINT tint[4]
#define FIRE tint[5]
#define SIDES sides

// ---------------------------------------------------------------- time
VEC float lin1(float b, float from, float to) { return max1(0, min1(1, (b - from) / (to - from))); }
VEC float ease1(float x) { x = 1 - max1(0, min1(1, x)); return 1 - x * x * x; }                                 // fast away, softly there
VEC float over1(float x, float k) { x = max1(0, min1(1, x)) - 1; return 1 + (k + 1) * x * x * x + k * x * x; }   // there, a little too far, and back

enum { STROKES = 512 };
typedef struct { int n; float at[STROKES], how[STROKES]; } Strokes;     // bars since the scene began, in order; how hard: 1, or .5 where the song has no drums and the stage makes them up
typedef struct { Strokes kick, snare, both; } Drums;            // the last bar before the scene is in them too (at < 0)
const Drums *stage_drums(const Beat *, float bars);             // bars: how long the scene is. Everything up to now, nothing of what comes

float since(const Strokes *, float b);                          // bars since the last stroke, 9: none yet
float went(const Strokes *, float b, float took);               // how many strokes since the scene began, every one of them taking its time
float hit(const Strokes *, float b, float fall);                // 1 at every stroke, dying away
float side_of(const Drums *, float b, float took);              // runs between -1 and 1, to the other side with every snare

// ---------------------------------------------------------------- the camera
typedef struct { float p[3], r[3], u[3], f[3], lens; } Cam;     // place; right, up, ahead; lens = tangent of half the angle across the shorter side

typedef struct { float swing, push, lean, took; } Ride;         // what the drums do to the camera
Cam camera(const float p[3], const float to[3], float roll, float fov);                        // fov: half the angle, degrees
Cam seat(const float p[3], const float ahead[3], const float up[3], float fov);                // looks ahead, with up above it
Cam orbit(const Drums *, float b, Ride, float yaw, float pitch, float away, const float to[3], float fov, float roll);
Cam between(const Cam *, const Cam *, float g);                 // on the way from one to the other

// ---------------------------------------------------------------- what stands there
void turn3(float R[9], float x, float y, float z, float angle); // a turn about an axis, as three rows
void cross1(float *o, const float *a, const float *b);          // o = a x b
VEC void mul33(float *o, const float *a, const float *b) { for (int i = 0; i < 9; i++) o[i] = a[i / 3 * 3] * b[i % 3] + a[i / 3 * 3 + 1] * b[i % 3 + 3] + a[i / 3 * 3 + 2] * b[i % 3 + 6]; }
VEC void mul3v(float *o, const float *a, const float *v) { for (int i = 0; i < 3; i++) o[i] = a[3 * i] * v[0] + a[3 * i + 1] * v[1] + a[3 * i + 2] * v[2]; }

enum { FACES_MAX = 10240 };
void stage_begin(int cols, int rows, float aspect);
// Corners in order round the face, which way it looks (any length), colour, own light.
void stage_face(const float a[3], const float b[3], const float c[3], const float d[3], const float n[3], const float rgb[3], float glow);
// Middle, half sizes, turn (NULL: none), one colour for each side (right left top foot front back), own light.
void stage_box(const float p[3], const float half[3], const float *R, const float rgb[6][3], float glow);
// Piece i of the cube of this song (scene_cube.c). M: where its three axes point to, and where it is.
// back: how far it is moved back from its place in the cube; the same as size: it is alone, 0: M is the middle of the whole cube.
// The sides that show on the whole cube have their full colour, the others `within` of it.
void cube_piece(int i, const __m128 *M, float size, float back, float within, float glow);

// ---------------------------------------------------------------- how it is lit
typedef struct {
    float light[3], mid[3], reach;          // where the light comes from; middle and half size of what throws shadows
    float power, amb, head, gloss, sharp;   // the light, how bright it is without, a light on the camera, the gloss and how sharp it is
    float rim[3];                           // light along the edges
    float near, far, dark;                  // from near on it gets darker, and at far only this much is left
    float halo;                             // how black the rim round everything that stands in front is
    float trace;                            // how much of what the upper and left edge cut off darkens the rest, see stage_show(); 0: nothing
    int   open;                             // the backs of faces are seen too
    float nearest;                          // nothing nearer than this is seen
    float sky[3], foot[3];                  // what is nowhere: at the top and at the bottom of the picture
    float floor, roof, room;                // heights, and half the width of the room. floor < -90: no room at all
    float field, thick, line[3], shine, mirror, see;    // wires: how far apart, how thick, colour, light; how much the floor mirrors; how far one sees
    float deep, tiles;                                  // how far apart the wires are that lie across; .7 and more: a floor of tiles
    float line2[3], reached;                // the wires have another colour as far as this from the middle, squared
    float expo;
    int   rays;                             // 1, or 2: smoother edges, for things with narrow gaps; the picture takes half as long again
} Look;
Look stage_look(void);                      // the usual one; change what is different

void stage_show(const Cam *, const Look *);
void stage_rows(const Beat *, Field *, int y0, int y1);
#endif
