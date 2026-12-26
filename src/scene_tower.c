// scene_tower.c - a tower of slabs, each as wide as its part of the sound, in two colours that wind round each other.
//
//   bar 0     one tower; every snare wrings it the other way, and with every stroke light runs from its middle to both ends
//   bar 4     it is three, and they plait
//   bar 6.5   the camera goes over the top and falls down between them, faster and faster
//   bar 7.9   dark, for whatever comes next
//
// What a slab is: a flat box, turned round the upright axis a little further than the one below it. All the rest - light, shadow,
// the room, the floor, the black round the edges - is stage.c.
#include "stage.h"

enum { BARS = 8, SLABS = 48, MOST = 104, PARTS = 24 };          // slabs of the standing tower; most at a time while falling; parts of the sound from the middle to the ends
static const float PITCH = .165f, SPLIT = 4, FALL = 6.5f, DARK = 7.9f;

// How much of every level goes into the width of a slab, at six heights from the middle (the bass) to the ends (melody and snare).
//                              low   mid   lead  high  kick  snare always
static const float share[6][7] = { { 1.10f, 0,    0,    .05f, .05f, 0,    .02f }, { .57f, .10f, .05f, .04f, .22f, 0,    .03f },
                                   { .13f, .32f, .05f, .10f, .18f, .10f, .05f }, { .02f, .38f, .24f, .02f, .12f, .15f, .06f },
                                   { 0,    .08f, .49f, .02f, .17f, .39f, .06f }, { 0,    .03f, .49f, .19f, .02f, .47f, .05f } };

// How loud each part of the sound is. No two parts are equally loud: hills and valleys that wander.
COLD void loud(float *part, const Beat *q, float b) {
    const float calm = 1 - .9f * smooth1(FALL - .4f, FALL, b);  // falling, a slab that jumps with every stroke would be a flash of the whole picture
    const float level[7] = { q->low, q->mid, q->lead, q->high, q->kick * calm, q->snare * calm, 1 };
    for (int i = 0; i < PARTS; i++) {
        float x = i * 5.f / (PARTS - 1), sum = 0;
        int k = x < 4 ? (int)x : 4;
        for (int j = 0; j < 7; j++) sum += level[j] * mix1(share[k][j], share[k + 1][j], x - k);
        sum *= .25f + 1.6f * noise(F(i * .45f + 7), F(b * 1.6f + 3))[0];
        part[i] = min1(sum * (.32f + .75f * sum), 1.15f);         // what is quiet becomes thin, what is loud stays wide
    }
}
static float at_height(const float *part, float y) {            // the parts lie from the middle to the ends, and then back again
    float v = y * (1 / 3.9f); if (v < 0) v = -v;
    v -= 2 * floor1(v * .5f); if (v > 1) v = 2 - v;
    v *= PARTS - 2;
    int i = (int)v;
    return mix1(part[i], part[i + 1], v - i);
}

// Falling, what comes close to the eye fills the picture. It gets darker there, or every slab that flies past would be a flash.
static float passing(const float *p, const float *eye) {
    const float x = p[0] - eye[0], y = p[1] - eye[1], z = p[2] - eye[2];
    return mix1(.33f, 1, smooth1(.5f, 2.6f, sqrt1(x * x + y * y + z * z)));
}

static void frame(const Beat *q, int cols, int rows, float aspect) {
    const float b = q->k * BARS, song = b + 72;                 // the swinging of the camera counts the bars of the song it was made for
    const Drums *d = stage_drums(q, BARS);
    const int deep = b >= FALL - .3f;
    const float kick = hit(&d->kick, b, 8), any = since(&d->both, b), stroke = hit(&d->both, b, 7), side = side_of(d, b, .18f);
    const Ride ride = { .60f, .13f, .16f, .18f };
    stage_begin(cols, rows, aspect);
    Look look = stage_look();
    look.trace = 0;                                             // no black columns beside what is higher than the picture
    look.rays = 2;                                              // the gaps between the slabs are narrower than a sample of light
    for (int i = 0; i < 3; i++) look.line[i] = ICE[i] * .7f;

    // ---- the camera: round the tower, up and down again, and at the end over the top and down
    float up = smooth1(2, 3.6f, b) * (1 - smooth1(4, 5, b)), away = 5.4f - .3f * up, eye = 9;
    Cam cam = orbit(d, b, ride, .3f + .28f * b, -.18f + .85f * up + .25f * sin1(b * 1.3f) * (1 - up), away, (float[3]){ 0, .6f * up, 0 }, 26, .10f * sin1(song * 2));
    if (deep) {
        const float u = max1(0, b - FALL), k = lin1(b, FALL - .3f, FALL);
        eye = mix1(6.4f, 3.6f, k) - 2.2f * u - 3.6f * u * u;
        Cam down = seat((float[3]){ 0, eye, 0 }, (float[3]){ .04f * sin1(song * 5), -1, .04f * cos1(song * 4) }, (float[3]){ sin1(song * .8f), 0, cos1(song * .8f) }, 44 * (1 - .05f * hit(&d->kick, b, 10)));
        const float way = smooth1(FALL - .3f, FALL + .12f, b);
        cam = between(&cam, &down, way);
        cam.p[1] += 13 * way * (1 - way);                       // high over the top: straight on it would go through the slabs
        look.power = 1.05f * (1 - lin1(b, FALL - .3f, FALL - .2f)); look.reach = 9; look.mid[1] = eye - 5;
        look.near = .8f; look.far = mix1(9, 5.5f, lin1(b, FALL, FALL + .3f)); look.dark = .02f; look.gloss = .3f; look.head = mix1(.42f, .75f, k); look.halo = 2.5f; look.nearest = .05f; look.open = 1;
    } else {
        look.reach = 4.6f; look.near = away - 2; look.far = away + 2.6f; look.dark = .07f; look.gloss = .6f; look.head = .42f;
        look.floor = -3.95f; look.roof = 4.3f; look.shine = .45f + .8f * hit(&d->both, b, 8);
    }
    if (b > DARK && q->all < .1f) look.expo = 0;

    // ---- the slabs
    float part[PARTS], width[MOST + 4];
    loud(part, q, b);
    // Falling, the tower is endless; only what lies below the eye is made.
    const int n = deep ? MOST : SLABS, first = deep && b > FALL + .12f ? (int)max1(0, (4 - eye) / PITCH - 3) : 0;
#define HEIGHT(i) (deep ? 4 - (first + (i)) * PITCH : ((i) - (SLABS - 1) * .5f) * PITCH)
    for (int i = -2; i < n + 2; i++) width[i + 2] = at_height(part, HEIGHT(deep ? i : i < 0 ? 0 : i >= n ? n - 1 : i));

    const float late = smooth1(5.6f, 6.2f, b), z = max1(0, b - 6), turn = 1.1f * b + 1.7f * z * z;
    const float wring = side * (.62f + .10f * hit(&d->kick, b, 5.3f)) * (1 - late) + .62f * late;
    const float g = b > SPLIT ? over1((b - SPLIT) / .30f, 1.2f) : 0, open = smooth1(FALL - .4f, FALL + .3f, b);          // one becomes three; they make room
    const float out = (1.02f + .62f * open) * g * (1 + .22f * kick * (1 - open)), slim = 1 - .40f * min1(g, 1);
    float paint[3][6][3];
    for (int k = 0; k < 3; k++) for (int j = 0; j < 6; j++) for (int c = 0; c < 3; c++) {
        static const float how[2][6] = { { 1, 1, .8f, .4f, .9f, .9f }, { 1, 1, .9f, .9f, 1, 1 } };        // right left top foot front back
        paint[k][j][c] = ((j < 4) == (k == 1) ? VIOLET : ICE)[c] * how[k == 1][j];
    }
    for (int i = 0; i < n; i++) {
        const float y = HEIGHT(i), loud_ = (width[i] + width[i + 1] + width[i + 2] + width[i + 3] + width[i + 4]) * .2f;
        const float a = turn + y * wring + .35f * sin1(y * 1.1f - b * PI), w = (.50f + .95f * min1(loud_, 1.1f)) * slim;
        const float run = (deep ? 4 - y - 1.2f - 16 * any : (y < 0 ? -y : y) - 9 * any) * 2, down = open * lin1(eye - y, .6f, 4);
        const float glow = .5f * (1 - open) * max1(loud_ - .55f, 0) + .25f * stroke * exp1(-run * run) + .05f * up + .08f * loud_ * down;
        const float c = cos1(a), s = sin1(a), R[9] = { c, 0, s, 0, 1, 0, -s, 0, c };
        for (int k = 0; k < (g > 0 ? 3 : 1); k++) {
            const float f = a * .9f + k * TAU / 3 + (g > 0 ? y * .55f : 0), v = k ? w * min1(g, 1) : w;      // the second and third grow out of the first
            const float p[3] = { out * sin1(f), y, out * cos1(f) };
            const float light = deep ? passing(p, cam.p) : 1;
            float rgb[6][3];
            for (int j = 0; j < 18; j++) rgb[j / 3][j % 3] = paint[k][j / 3][j % 3] * light;
            stage_box(p, (float[3]){ v, .066f, v }, R, rgb, glow);
        }
    }
    stage_show(&cam, &look);
}

const Scene scene_tower = { "tower", BARS, 0, frame, stage_rows };
