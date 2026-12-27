// show.c - what plays when. main.c goes through the plan bar by bar and begins again after the last act.
//
// The own track has 88 bars: intro, 8 build-up, 16 drop, 40 break, 48 second drop, 64 half time, 72 finale, 80 ending.
// The plan has 88 bars as well (176 with EXTRAS: two rounds of the track), so picture and music go round together.
#include "demo.h"
extern const Scene scene_title, scene_cube, scene_knot, scene_tunnel, scene_tower, scene_whirl, scene_mirrors;
#ifdef EXTRAS
extern const Scene scene_trip, scene_torshavn;
#endif

static Act plan[] = {              // scene, from which bar of it, how many bars, colours changed: engine_turned
    { &scene_title,    0,  0, 0 },  // only with --title, see show_title()
    { &scene_cube,     0, 16, 0 },  // 16: wound up to nothing, and with the drop comes
    { &scene_knot,     0,  4, 0 },
    { &scene_tunnel,   0,  4, 0 },
    { &scene_whirl,    0,  8, 0 },
    { &scene_tower,    0,  8, 0 },
    { &scene_knot,     0,  4, 1 },  // 40: the break
    { &scene_tunnel,   0,  4, 1 },  // 44: its black end is the silence before the second drop
    { &scene_whirl,    0,  8, 1 },  // 48: the second drop
    { &scene_mirrors,  0,  4, 0 },
    { &scene_mirrors,  0,  4, 2 },
    { &scene_tower,    0,  8, 2 },  // 64: half time; at the end the fall into the dark
    { &scene_cube,    16, 16, 0 },  // 72: back with the finale, taken apart, solved
#ifdef EXTRAS
    { &scene_torshavn, 0, 32, 0 },
    { &scene_knot,     0,  4, 0 },
    { &scene_tunnel,   0,  4, 0 },
    { &scene_trip,     0, 32, 0 },  // 40: the town of wire in the break; its colours come with the second drop
    { &scene_cube,    16, 16, 0 },
#endif
};
const Act *show_plan = plan;
int show_acts = sizeof plan / sizeof *plan;
void show_title(void) { plan[0].bars = plan[1].from = 3; plan[1].bars = 13; }

const Scene *const scene_list[] = { &scene_title, &scene_cube, &scene_knot, &scene_tunnel, &scene_tower, &scene_whirl, &scene_mirrors,
#ifdef EXTRAS
    &scene_trip, &scene_torshavn,
#endif
    0, 0                            // for the words of a plan file that are no scene: plan_read() in main.c
};
const int scene_count = sizeof scene_list / sizeof *scene_list - 2;
