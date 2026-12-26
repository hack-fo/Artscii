// show.c - which scenes, in which order. main.c plays them one after the other and starts again after the last.
#include "demo.h"
extern const Scene scene_cube, scene_knot, scene_tunnel, scene_tower, scene_whirl, scene_mirrors, scene_trip, scene_torshavn;
const Scene *const scene_list[] = { &scene_cube, &scene_knot, &scene_tunnel, &scene_tower, &scene_whirl, &scene_mirrors, &scene_trip, &scene_torshavn };
const int scene_count = sizeof scene_list / sizeof *scene_list;
