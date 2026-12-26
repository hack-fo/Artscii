// world.h - Tórshavn and the Faroe Islands, unpacked from 75 KB (docs/WORLD.md).
// Metres. x = east, y = north, z = up; (0, 0) is the middle of the old town, the sea lies at z = 0.
// Map: (c) OpenStreetMap contributors, ODbL. Terrain: ArcticDEM, Polar Geospatial Center.
#ifndef WORLD_H
#define WORLD_H
#include "demo.h"

// ---- the ground: six square grids round the origin, each twice as wide and half as fine as the one before
enum { HN = 512, HLEVELS = 6 };                 // h[k]: HN x HN heights, HCELL << k metres apart, point (HN/2, HN/2) at the origin
#define HCELL 16                                // finest: 4 km each way; coarsest: 131 km
// Below sea level = sea. Along the coast of the town the ground runs on for 30 m under the water: cut it with TEX.

// ---- what lies on the ground of the town: four grids of TN x TN dots, four bytes each
enum { TN = 512, TLEVELS = 4 };                 // tex[k]: TCELL << k metres apart, dot (TN/2, TN/2) at the origin
#define TCELL 4                                 // finest: 1 km each way; coarsest: 8 km
// byte 0: metres to the coast (land above 128), byte 1: metres to the edge of the nearest street (street above 128),
//         both in 1/32 of a dot; byte 2: light of the street lamps (255 * sqrt(light / 3)); byte 3: metres to the nearest wall, 1/4 m
#define TUNIT 32

// ---- everything that stands on it: flat pieces of three to five corners, each thing a run of pieces
enum { WALL, ROOF, FLAT, PLAIN, GLOW, CABINS, CLOCK, HULL, PIER };             // what a piece is made of
typedef struct {
    float n[4];                                 // its plane: n.x x + n.y y + n.z z = n[3], looking outwards
    float v[5][3];                              // corners, counter-clockwise from outside
    float u[2], o;                              // u.x x + u.y y - o: metres along the piece from its left end
    float len, foot, tall;                      // its length, where it starts (z), how high the wall is up to the eaves
    float seed;                                 // 0..1, a number of the house
    uint8_t corners, made, colour, below;       // made: see above; below: colour of the lowest metre (WALL) or of the light (CABINS)
    uint8_t lit, old, more[2];                  // lit: how many windows are lit (0..255), floodlight (PLAIN, CLOCK, HULL); old: small panes
} Piece;
typedef struct { float x, y, z, r; int first, count; uint8_t wall, roof, lit, kind; } Thing;   // ball around it, its pieces
enum { HOUSE, WING, SPECIAL, BOAT, SHIP, LIGHTHOUSE, JETTY };                   // kind

enum { GN = 128, GCELL = 64 };                  // cells of GCELL metres, i east and j north, cell (GN/2, GN/2) starts at the origin

typedef struct { float x, y, z, e; } Lamp;      // e: how bright (0.9 .. 1.25)
typedef struct { const char *name; float x, y, z; } Place;

struct World {
    const float *h[HLEVELS];                    // the grids of h and of tex lie one after the other in memory
    const uint32_t *tex[TLEVELS];
    const Thing *thing; int things;             // houses first, then boats, jetties, ships and the lighthouse
    const Piece *piece; int pieces;
    const int *cell; const uint16_t *in_cell;   // who stands near here? cell c = j * GN + i holds the things in_cell[cell[c]] .. in_cell[cell[c + 1] - 1]
    const Lamp *lamp; int lamps;
    const Place *place; int places;             // named places, see the end of world.c
    float unpacked;                             // seconds that it took
};
extern const float world_colour[32][4];         // linear light, by the numbers in Piece

float ground_at(float x, float y);              // height of the ground, finest grid there; 0 on the sea
float shore_at(float x, float y);               // metres to the coast, land > 0 (exact to a metre within 16 m, then roughly)
const Place *place_named(const char *name);
#endif
