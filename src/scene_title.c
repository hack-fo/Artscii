// scene_title.c - the words of --title, built of small cubes. Without them this scene is not in the show.
//
//   bar 0     a block of cubes bursts into letters, as large as the picture allows
//   bar 1     every beat a wave of light runs through them, from left to right
//   bar 2.1   they are whirled away, letter by letter; the next scene begins with cubes in a whirl
#include "stage.h"
#include "text.h"

enum { BARS = 3, HIGH = 6 };
static const float GAP = 1.6f;

static float room(int c) { return text_wide(c) + GAP; }

static void frame(const Beat *q, int cols, int rows, float aspect) {
    static const float still[3] = { 0, 0, 0 };
    static Line line[TITLE_MAX + 1];
    static float had, unit, pitch;                              // for which shape of the picture; how large a cube is; from line to line
    static int lines, side;
    const Text *text = &text_title;
    const float b = q->k * BARS, beat = b * 4 - floor1(b * 4);
    if (had != aspect) {                                        // the way to break the lines that gives the largest letters
        const float across = aspect > 1 ? 6.2f * min1(aspect, 2.4f) : 6.9f, high = aspect > 1 ? 5.6f : 7;
        float limit = 0;
        int cubes = 0, accent, accents = 0;
        had = aspect; unit = 0; side = 1;
        for (int i = 0; i < text->n; i++) cubes += __builtin_popcount(text_dots(text->letter[i], &accent)) + 2 * accent, accents |= accent;
        while (side * side * side < cubes) side++;
        pitch = HIGH + (accents ? 3.4f : 1.2f);
        for (float most = 6; most < 600; most += 2) {
            float widest = 1;
            int n = text_lines(text, most, most > 110 * min1(aspect, 1), room, line);
            for (int i = 0; i < n; i++) widest = max1(widest, line[i].wide - GAP);
            float u = min1(min1(across / widest, high / (n * pitch - 1.2f)), .8f);
            if (n && u >= unit) unit = u, limit = most;
        }
        lines = text_lines(text, limit, 1, room, line);
    }
    stage_begin(cols, rows, aspect);
    for (int l = 0, no = 0; l < lines; l++) {
        const float left = (GAP - line[l].wide) / 2, top = (lines * pitch - pitch + HIGH) * .5f - l * pitch;
        float x = left;
        for (int i = line[l].from; i < line[l].to; x += room(text->letter[i++])) {
            int accent;
            const uint32_t dots = text_dots(text->letter[i], &accent);
            for (int d = 0; d < 30 + 2 * accent; d++) {
                if (d < 30 && !(dots >> (29 - d) & 1)) continue;
                const float r0 = hash1(no, 1), r1 = hash1(no, 2), r2 = hash1(no, 3), mid = (side - 1) * .5f, small = 2.5f / side;
                const float up = d < 30 ? -(d / 5) - .5f : d == 30 ? .95f : 1.75f;
                const float home[3] = { (x + (d < 30 ? d % 5 + .5f : text_wide(text->letter[i]) * .5f + (d - 30) * .9f)) * unit, (top + up) * unit, 0 };
                const float block[3] = { (no % side - mid) * small, (no / side % side - mid) * small, (no / side / side - mid) * small };
                const float at = lin1(home[0], left * unit, -left * unit);          // 0 .. 1 across the line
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
                const float tone = (l + at) / lines;                                // pink, violet, ice
                for (int k = 0; k < 18; k++) {
                    const float *from = tone < .5f ? PINK : VIOLET, *to = tone < .5f ? VIOLET : ICE;
                    rgb[k / 3][k % 3] = mix1(from[k % 3], to[k % 3], tone < .5f ? tone * 2 : tone * 2 - 1) * (k / 3 == 4 ? 1.1f : .55f);
                }
                const float h = (unit < .25f ? .52f : .46f) * unit, half[3] = { h, h, h };
                stage_box(p, half, R, rgb, .30f + .9f * ring + .5f * bow);
                no++;
            }
        }
    }
    const float yaw = (aspect > 1 ? .27f : .36f) * sin1((b - 1.4f) * 1.3f), pitch_ = .10f + .05f * sin1(b * 2), away = 9.4f - 1.1f * ease1(b * .8f) + 1.2f * smooth1(2.1f, 3, b);
    const float eye[3] = { away * sin1(yaw) * cos1(pitch_), away * sin1(pitch_), away * cos1(yaw) * cos1(pitch_) };
    Cam cam = camera(eye, still, .05f * sin1(b * 1.7f), 28);
    Look k = stage_look();
    k.reach = 5; k.near = away - 2; k.far = away + 5; k.dark = .1f; k.halo = 3; k.floor = -3.9f; k.roof = 5.4f; k.shine = .5f + .8f * exp1(-beat * 2);
    k.rays = unit < .25f ? 2 : 1;                               // small cubes stand without gaps and need the finer picture
    for (int i = 0; i < 3; i++) k.line[i] = ICE[i] * .7f;
    stage_show(&cam, &k);
}

const Scene scene_title = { "title", BARS, 0, frame, stage_rows };
