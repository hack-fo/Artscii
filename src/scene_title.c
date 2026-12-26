// scene_title.c - the name of the demo, built of small cubes.
//
//   bar 0     a block of 123 cubes bursts into seven letters: one line on a wide picture, two on an upright one
//   bar 1     every beat a wave of light runs through them, from left to right
//   bar 2.1   they are whirled away, letter by letter; the next scene begins with cubes in a whirl
#include "stage.h"

enum { BARS = 3, LETTERS = 7, HIGH = 6 };
static const unsigned char wide[LETTERS] = { 5, 5, 5, 5, 5, 2, 2 };
static const unsigned shape[LETTERS] = {                        // 6 rows of 5 dots, the highest bit is the first one
    0x1dbdff7b, 0x3dbdfb7b, 0x3ff318c6, 0x1f870c7e, 0x1f8c630f, 0x318c6318, 0x318c6318 };

static void frame(const Beat *q, int cols, int rows, float aspect) {
    static const float still[3] = { 0, 0, 0 };
    const float b = q->k * BARS, beat = b * 4 - floor1(b * 4);
    const int lines = aspect > 1.5f ? 1 : 2, second = lines == 2 ? 3 : LETTERS;         // number of the letter that begins the second line
    const float unit = lines == 1 ? .35f : .43f, left = lines == 1 ? -18.4f : -8.9f;
    float x = left, y = lines == 1 ? 3 : 6.6f;
    stage_begin(cols, rows, aspect);
    for (int l = 0, no = 0; l < LETTERS; l++) {
        if (l == second) x = left, y -= HIGH + 1.2f;
        for (int d = 0; d < 30; d++) {
            if (!(shape[l] >> (29 - d) & 1)) continue;
            const float r0 = hash1(no, 1), r1 = hash1(no, 2), r2 = hash1(no, 3);
            const float home[3] = { (x + d % 5 + .5f) * unit, (y - d / 5 - .5f) * unit, 0 };
            const float block[3] = { (no % 5 - 2) * .5f, (no / 5 % 5 - 2) * .5f, (no / 25 - 2) * .5f };
            const float at = lin1(home[0], (left + 1) * unit, (-left - 1) * unit);        // 0 .. 1 across the word
            // there: out of the block in a bow, a little too far, and back
            const float t = lin1(b, .10f + .30f * at + .12f * r0, .62f + .30f * at + .12f * r0), g = over1(t, 1.1f), bow = sin1(PI * t);
            // away: round the middle, wider and wider
            const float u = lin1(b, 2.1f + .22f * at + .12f * r1, 3.05f + .1f * r1), turn = 5.2f * u * u;
            const float wave = beat * 1.5f - .15f - at, ring = exp1(-wave * wave * 90) * (b > .9f) * (1 - u);
            float p[3], R[9], rgb[6][3];
            for (int k = 0; k < 3; k++) p[k] = mix1(block[k], home[k], g);
            p[0] += bow * (r0 - .5f) * 3; p[1] += bow * (r1 - .5f) * 4; p[2] += bow * (.5f + 2 * r2) + .55f * ring;
            const float s = sin1(turn), c = cos1(turn), px = p[0] * (1 - .6f * u), pz = p[2] + 3.2f * u * (r2 - .5f);
            p[0] = c * px + s * pz; p[2] = c * pz - s * px; p[1] = p[1] * (1 - .2f * u) + 1.6f * u * u * (r0 - .5f);
            turn3(R, r0 - .5f, r1 - .5f, r2 - .49f, 5 * (1 - min1(g, 1)) + 7 * u * u);
            const float tone = lines == 1 ? at : l < second ? at * .5f : .5f + at * .5f;     // pink, violet, ice
            for (int i = 0; i < 18; i++) {
                const float *from = tone < .5f ? PINK : VIOLET, *to = tone < .5f ? VIOLET : ICE;
                rgb[i / 3][i % 3] = mix1(from[i % 3], to[i % 3], tone < .5f ? tone * 2 : tone * 2 - 1) * (i / 3 == 4 ? 1.1f : .55f);
            }
            const float h = .46f * unit, half[3] = { h, h, h };
            stage_box(p, half, R, rgb, .30f + .9f * ring + .5f * bow);
            no++;
        }
        x += wide[l] + 1.3f;
    }
    const float yaw = (lines == 1 ? .27f : .36f) * sin1((b - 1.4f) * 1.3f), pitch = .10f + .05f * sin1(b * 2), away = 9.4f - 1.1f * ease1(b * .8f) + 1.2f * smooth1(2.1f, 3, b);
    const float eye[3] = { away * sin1(yaw) * cos1(pitch), away * sin1(pitch), away * cos1(yaw) * cos1(pitch) };
    Cam cam = camera(eye, still, .05f * sin1(b * 1.7f), 28);
    Look k = stage_look();
    k.reach = 5; k.near = away - 2; k.far = away + 5; k.dark = .1f; k.halo = 1; k.floor = -3.9f; k.roof = 5.4f; k.shine = .5f + .8f * exp1(-beat * 2);
    for (int i = 0; i < 3; i++) k.line[i] = ICE[i] * .7f;
    stage_show(&cam, &k);
}

const Scene scene_title = { "title", BARS, 0, frame, stage_rows };
