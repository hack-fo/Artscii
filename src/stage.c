// stage.c - see stage.h. How a picture of solid things comes about:
//
//   stage_show()   1  every face is projected three times: for the camera, for the camera under the floor (the reflection) and
//                     for the lamp (the shadows), and becomes triangles
//                  2  three depth pictures are filled, in strips, on all cores: how near the nearest thing is, and which face it is
//   stage_rows()   3  every sample looks up its face, and what is lit, and how near its neighbours are (the black rim);
//                     where nothing stands it meets the floor, the roof or a wall by calculation
//
// A sample of light is one ray, or two (Look.rays): then the pictures of camera and mirror have two lines for every row of samples,
// the upper one a little to the left and the lower one a little to the right, and narrow gaps neither flicker nor vanish.
#include "stage.h"
#include "song.h"

enum { SAMPLES = 1 << 20, WIDEST = 8192, SHADOW = 360, STRIP = 24, CHUNK = 256, RIM = 9 };

// ---------------------------------------------------------------- small things for frame()
static float dot1(const float *a, const float *b) { return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]; }
static void cross1(float *o, const float *a, const float *b) {
    float x = a[1] * b[2] - a[2] * b[1], y = a[2] * b[0] - a[0] * b[2], z = a[0] * b[1] - a[1] * b[0];
    o[0] = x; o[1] = y; o[2] = z;
}
static void unit1(float *a) { float l = 1 / sqrt1(max1(dot1(a, a), 1e-20f)); a[0] *= l; a[1] *= l; a[2] *= l; }

void turn3(float R[9], float x, float y, float z, float angle) {
    float a[3] = { x, y, z }, s = sin1(angle), c = cos1(angle);
    unit1(a);
    for (int i = 0; i < 9; i++) R[i] = a[i / 3] * a[i % 3] * (1 - c) + (i % 4 ? 0 : c);
    R[1] -= a[2] * s; R[2] += a[1] * s; R[3] += a[2] * s; R[5] -= a[0] * s; R[6] -= a[1] * s; R[7] += a[0] * s;
}

// ---------------------------------------------------------------- the strokes of the drums
// A stroke is looked for on every sixteenth: it is there when the level jumps up.
// The own music says exactly what it plays. In a song that is only listened to, hats and voices look like snares now and
// then, and a cymbal drowns the kick: if its bars are sure, whatever hits on two and four is the snare, whatever hits on the one is the
// kick, and other kicks have to be a quarter away from the last.
// A whole bar without a kick, or without a snare: soft ones on their places, so that nothing on the stage ever stands still.
enum { SIX = 512, KICK = 1, SNARE = 2, SOFT = 4 };              // SOFT * KICK, SOFT * SNARE: half as hard
static struct { double t; int step, is; } seen[SIX];

static int stroke_at(int s, double t) {
    const int i = s & (SIX - 1);
    if (seen[i].step == s && seen[i].t - t < .005 && t - seen[i].t < .005) return seen[i].is;
    Beat x, was;
    float kick = 0, snare = 0, high = 0;
    music_at(t - .020, &was);
    for (int j = 0; j < 5; j++) { music_at(t - .006 + j * .012, &x); kick = max1(kick, x.kick); snare = max1(snare, x.snare); if (j < 3) high = x.high - was.high; }
    const float any = max1(kick, snare), least = own ? .45f : .28f;
    int k = kick > least && kick > was.kick * 1.4f, n = snare > least && snare > was.snare * 1.4f;
    const Heard *h = song_heard();
    if (h && h->sure == HEARD_BARS && h->metre == 4) n = (s & 7) == 4 && any > .35f, k = s & 15 ? k && !(s & 1) && !n : any > .3f || high > .15f;
    else k *= kick < .45f ? SOFT : 1, n *= snare < .45f ? SOFT : 1;                 // a roll that begins quietly
    seen[i].step = s; seen[i].t = t;
    return seen[i].is = k * KICK | n * SNARE;
}

const Drums *stage_drums(const Beat *q, float bars) {
    static Drums d;
    static float length;                                        // tells one song from another
    const float b = q->k * bars;
    Beat x;
    if (length != music_length()) { length = music_length(); for (int i = 0; i < SIX; i++) seen[i].step = -9999999; }
    music_at(q->t + .5, &x);
    float bar = x.bar - q->bar, len;                            // seconds a bar
    if (bar <= 0) { music_at(q->t - .5, &x); bar = q->bar - x.bar; }
    len = .5f / max1(bar, .05f);

    const int first = (int)floor1((q->bar - b) * 16 + .5f), last = (int)floor1(q->bar * 16 + .002f);
    Strokes *all[3] = { &d.kick, &d.snare, &d.both };
    int quiet[2] = { 0, 0 };                                    // sixteenths without a kick, without a snare
    for (int k = 0; k < 3; k++) all[k]->n = 0;
    for (int s = first - 32; s <= last; s++) {
        int is = stroke_at(s, q->t - (q->bar - s * (1 / 16.f)) * len);
        for (int k = 0; k < 2; k++) {
            if (is & (1 | SOFT) << k) quiet[k] = 0;
            else if (++quiet[k] > 16 && (k ? s & 7 : s & 15) == 4 * k) is |= SOFT << k;
        }
        if (s < first - 16) continue;
        const float at = (s - first) * (1 / 16.f);
        for (int k = 0; k < 3; k++) {                           // a roll counts as eighths
            Strokes *o = all[k];
            if (!(is & (1 | SOFT) * (k + 1)) || o->n == 192 || (o->n && at - o->at[o->n - 1] < (own && !k && s & 3 ? .24f : .1f))) continue;
            // In a roll the light of every stroke is soft, or the whole picture flashes more than three times a second.
            const int roll = k == 2 && o->n > 1 && at - o->at[o->n - 2] < .3f;
            o->how[o->n] = is & (k + 1) && !roll ? 1 : .5f; o->at[o->n++] = at;
        }
    }
    return &d;
}

float since(const Strokes *s, float b) {                         // a soft one counts as one that was a tenth of a bar ago
    for (int i = s->n; i--; ) if (s->at[i] <= b + 1e-3f) return max1(0, b - s->at[i]) + (s->how[i] < 1 ? .1f : 0);
    return 9;
}
float hit(const Strokes *s, float b, float fall) {
    float v = 0;
    for (int i = s->n; i--; ) if (s->at[i] <= b + 1e-3f) {      // a hard one may still ring louder than the soft one after it
        v = max1(v, s->how[i] * exp1(-max1(0, b - s->at[i]) * fall));
        if (s->how[i] == 1) break;
    }
    return v;
}
// A soft stroke goes half as far, in twice the time.
float went(const Strokes *s, float b, float took) {
    float sum = 0;
    for (int i = 0; i < s->n; i++) if (s->at[i] > -.01f && s->at[i] <= b + 1e-3f) {
        const int more = i + 1 < s->n && s->at[i + 1] <= b + 1e-3f;
        sum += s->how[i] * (more ? 1 : ease1((b - s->at[i]) * s->how[i] / took));
    }
    return sum;
}
float side_of(const Drums *d, float b, float took) {
    const Strokes *s = &d->snare;
    float from = -1, to = -1, way = 1, on = 1;
    for (int i = 0; i < s->n; i++) if (s->at[i] > -.01f && s->at[i] <= b + 1e-3f) {
        from = to; to = way * s->how[i]; way = -way; on = (b - s->at[i]) * s->how[i] / took;
    }
    return from + (to - from) * over1(on, 1.3f);
}

// ---------------------------------------------------------------- cameras
Cam seat(const float p[3], const float ahead[3], const float up[3], float fov) {
    Cam c;
    for (int i = 0; i < 3; i++) c.p[i] = p[i], c.f[i] = ahead[i];
    unit1(c.f);
    cross1(c.r, c.f, up);
    unit1(c.r);
    cross1(c.u, c.r, c.f);
    fov *= PI / 180;
    c.lens = sin1(fov) / cos1(fov);
    return c;
}
static void lean(Cam *c, float roll) {
    float k = cos1(roll), q = sin1(roll);
    for (int i = 0; i < 3; i++) { float r = c->r[i], u = c->u[i]; c->r[i] = r * k + u * q; c->u[i] = u * k - r * q; }
}
Cam camera(const float p[3], const float to[3], float roll, float fov) {
    static const float up[3] = { 0, 1, 0 };
    float f[3] = { to[0] - p[0], to[1] - p[1], to[2] - p[2] };
    Cam c = seat(p, f, up, fov);
    lean(&c, roll);
    return c;
}
Cam orbit(const Drums *d, float b, Ride r, float yaw, float pitch, float away, const float to[3], float fov, float roll) {
    float q = side_of(d, b, r.took);
    yaw += q * r.swing / 2; pitch += .06f * q;
    away *= (1 - r.push * hit(&d->kick, b, 11)) * (1 - .05f * hit(&d->snare, b, 14));
    float p[3] = { to[0] + away * sin1(yaw) * cos1(pitch), to[1] + away * sin1(pitch), to[2] + away * cos1(yaw) * cos1(pitch) };
    return camera(p, to, roll + q * r.lean / 2, fov);
}
Cam between(const Cam *a, const Cam *b, float g) {
    if (g <= 0) return *a;
    if (g >= 1) return *b;
    float p[3], f[3], u[3];
    for (int i = 0; i < 3; i++) p[i] = mix1(a->p[i], b->p[i], g), f[i] = mix1(a->f[i], b->f[i], g), u[i] = mix1(a->u[i], b->u[i], g);
    Cam c = seat(p, f, u, 45);
    c.lens = a->lens * pow1(b->lens / a->lens, g);
    return c;
}

// ---------------------------------------------------------------- faces
typedef struct { float x0, y0, a1, b1, a2, b2, i0, i1, i2; short xa, xb; } Tri;     // see fill()
typedef struct {                                                // one depth picture
    int w, h, line;
    float *z;                                                   // 1 / distance (or height towards the lamp): the largest one wins
    int *who;                                                   // number of the face
    Tri tri[2 * FACES_MAX];
    short top[2 * FACES_MAX], end[2 * FACES_MAX];               // first and last row
} Layer;

static struct {
    int cols, rows, w, h, line, n;
    float tx, ty;                                               // the picture reaches this far to the side and up, one unit ahead
    Cam cam; Look look;
    float lamp[3][3];                                           // towards the light, and the two directions across
    int mirror, rays, lines;                                    // lines of the depth pictures: one or two for every row
    unsigned char full[8192];                                   // is there anything solid in this line?
    float left[8192], beside[8192];                             // what of this line touches the left edge, and how dark that makes it, see stage_show()
} S;
static _Alignas(32) float corner[FACES_MAX][3][4], skin[FACES_MAX][8];      // x, y, z of the corners; normal, own light, colour
static Layer view, under, lit;
static _Alignas(64) float view_z[SAMPLES], under_z[SAMPLES], lit_z[SHADOW * SHADOW], soft[SAMPLES];
static _Alignas(64) float over_it[WIDEST];                      // what hangs into the picture from above, see stage_show()
static _Alignas(64) int view_who[SAMPLES], under_who[SAMPLES];

void stage_begin(int cols, int rows, float aspect) {
    S.cols = cols; S.rows = rows; S.w = cols * 3; S.h = rows * 5; S.line = (S.w + 15) & ~15; S.n = 0;
    S.tx = aspect < 1 ? 1 : aspect; S.ty = S.tx / aspect;       // times the lens
}

void stage_face(const float a[3], const float b[3], const float c[3], const float d[3], const float n[3], const float rgb[3], float glow) {
    if (S.n >= FACES_MAX) return;
    float (*v)[4] = corner[S.n], *s = skin[S.n++], l = 1 / sqrt1(max1(dot1(n, n), 1e-20f));
    for (int i = 0; i < 3; i++) v[i][0] = a[i], v[i][1] = b[i], v[i][2] = c[i], v[i][3] = d[i], s[i] = n[i] * l, s[4 + i] = rgb[i];
    s[3] = glow;
}
void stage_box(const float p[3], const float half[3], const float *R, const float rgb[6][3], float glow) {
    static const float none[9] = { 1, 0, 0, 0, 1, 0, 0, 0, 1 };
    if (!R) R = none;
    for (int k = 0; k < 6; k++) {
        int i = k / 2, j = (i + 1) % 3, l = (i + 2) % 3;
        float v[4][3], n[3], s = k & 1 ? -1 : 1;
        for (int c = 0; c < 3; c++) {
            float q = p[c] + s * half[i] * R[3 * c + i], a = half[j] * R[3 * c + j], b = half[l] * R[3 * c + l];
            n[c] = s * R[3 * c + i];
            v[0][c] = q + a + b; v[1][c] = q - a + b; v[2][c] = q - a - b; v[3][c] = q + a - b;
        }
        stage_face(v[0], v[1], v[2], v[3], n, rgb[k], glow);
    }
}
void stage_cube(const float p[3], float half, const float *R, int outer, float within, float glow) {
    static const float body[6][3] = { { .035f, .035f, .035f }, { .035f, .035f, .035f }, { .035f, .035f, .035f }, { .035f, .035f, .035f }, { .035f, .035f, .035f }, { .035f, .035f, .035f } };
    const float k = half * .96f, size[3] = { k, k, k };
    stage_box(p, size, R, body, 0);
    // The plates are the six sides of three boxes; the two sides of each box that stick out are used.
    int n = S.n;
    float rgb[6][3];
    for (int i = 0; i < 18; i++) rgb[i / 3][i % 3] = SIDES[i / 3][i % 3] * (outer >> (i / 3) & 1 ? 1 : within);
    for (int i = 0; i < 3; i++) {
        const float plate[3] = { k * (i == 0 ? 1.03f : .83f), k * (i == 1 ? 1.03f : .83f), k * (i == 2 ? 1.03f : .83f) };
        int m = S.n;
        stage_box(p, plate, R, rgb, glow);
        for (int j = 0; j < 2; j++, n++) if (m + 2 * i + j < S.n) for (int c = 0; c < 8; c++) skin[n][c] = skin[m + 2 * i + j][c], corner[n][c / 4][c % 4] = corner[m + 2 * i + j][c / 4][c % 4], corner[n][2][c % 4] = corner[m + 2 * i + j][2][c % 4];
        S.n = n;
    }
}

// ---------------------------------------------------------------- 1: faces become triangles
VEC void add_tri(Layer *l, int at, const float *x, const float *y, const float *i, int b) {
    float x0 = x[0], y0 = y[0], x1 = x[b], y1 = y[b], x2 = x[b + 1], y2 = y[b + 1];
    float area = (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0);
    if (area < 1e-5f && area > -1e-5f) return;
    int xa = (int)max1(min1(min1(x0, x1), x2), 0), xb = (int)min1(max1(max1(x0, x1), x2) + 1, l->w - 1);
    int ya = (int)max1(min1(min1(y0, y1), y2), 0), yb = (int)min1(max1(max1(y0, y1), y2) + 1, l->h - 1);
    if (xa > xb || ya > yb) return;
    float v = 1 / area;
    l->tri[at] = (Tri){ x0 - .5f, y0 - .5f, (y2 - y0) * v, -(x2 - x0) * v, -(y1 - y0) * v, (x1 - x0) * v, i[0], i[b] - i[0], i[b + 1] - i[0], (short)xa, (short)xb };
    l->top[at] = (short)ya; l->end[at] = (short)yb;
}

VEC __m128 dot4(const float *a, __m128 x, __m128 y, __m128 z) { return _mm_fmadd_ps(_mm_set1_ps(a[0]), x, _mm_fmadd_ps(_mm_set1_ps(a[1]), y, _mm_mul_ps(_mm_set1_ps(a[2]), z))); }

static void project(void *ctx, int part) {
    (void)ctx;
    int q0 = part * CHUNK, q1 = q0 + CHUNK < S.n ? q0 + CHUNK : S.n;
    const Cam *c = &S.cam;
    const float half_w = S.w * .5f, half_h = S.lines * .5f, zoom = SHADOW / (2 * S.look.reach);
    for (int q = q0; q < q1; q++) {
        __m128 x = _mm_load_ps(corner[q][0]), y = _mm_load_ps(corner[q][1]), z = _mm_load_ps(corner[q][2]);
        float X[4], Y[4], I[4];
        const float *n = skin[q];
        for (int m = 0; m < 1 + S.mirror; m++) {                // seen by the camera, and turned over at the floor
            Layer *l = m ? &under : &view;
            for (int t = 0; t < 2; t++) l->top[2 * q + t] = 32767, l->end[2 * q + t] = -1;
            __m128 yy = m ? _mm_sub_ps(_mm_set1_ps(2 * S.look.floor), y) : y;
            __m128 dx = _mm_sub_ps(x, _mm_set1_ps(c->p[0])), dy = _mm_sub_ps(yy, _mm_set1_ps(c->p[1])), dz = _mm_sub_ps(z, _mm_set1_ps(c->p[2]));
            __m128 far = dot4(c->f, dx, dy, dz);
            if (_mm_movemask_ps(_mm_cmplt_ps(far, _mm_set1_ps(S.look.nearest)))) continue;
            if (!S.look.open) {                                 // the back of a face is never seen
                float a = (dx[0] + dx[2]) * .5f, b = (dy[0] + dy[2]) * .5f, e = (dz[0] + dz[2]) * .5f;
                if (n[0] * a + (m ? -n[1] : n[1]) * b + n[2] * e > .02f * sqrt1(a * a + b * b + e * e)) continue;
            }
            __m128 i = _mm_div_ps(_mm_set1_ps(1), far);
            _mm_storeu_ps(I, i);
            _mm_storeu_ps(X, _mm_fmadd_ps(_mm_mul_ps(dot4(c->r, dx, dy, dz), i), _mm_set1_ps(half_w / S.tx), _mm_set1_ps(half_w)));
            _mm_storeu_ps(Y, _mm_fnmadd_ps(_mm_mul_ps(dot4(c->u, dx, dy, dz), i), _mm_set1_ps(half_h / S.ty), _mm_set1_ps(half_h)));
            add_tri(l, 2 * q, X, Y, I, 1);
            add_tri(l, 2 * q + 1, X, Y, I, 2);
        }
        for (int t = 0; t < 2; t++) lit.top[2 * q + t] = 32767, lit.end[2 * q + t] = -1;
        if (S.look.power <= 0 || (!S.look.open && dot1(n, S.lamp[0]) <= 0)) continue;     // no light, or the back of a closed thing: its front throws the same shadow
        __m128 dx = _mm_sub_ps(x, _mm_set1_ps(S.look.mid[0])), dy = _mm_sub_ps(y, _mm_set1_ps(S.look.mid[1])), dz = _mm_sub_ps(z, _mm_set1_ps(S.look.mid[2]));
        _mm_storeu_ps(I, dot4(S.lamp[0], dx, dy, dz));
        _mm_storeu_ps(X, _mm_mul_ps(_mm_add_ps(dot4(S.lamp[1], dx, dy, dz), _mm_set1_ps(S.look.reach)), _mm_set1_ps(zoom)));
        _mm_storeu_ps(Y, _mm_mul_ps(_mm_add_ps(dot4(S.lamp[2], dx, dy, dz), _mm_set1_ps(S.look.reach)), _mm_set1_ps(zoom)));
        add_tri(&lit, 2 * q, X, Y, I, 1);
        add_tri(&lit, 2 * q + 1, X, Y, I, 2);
    }
}

// ---------------------------------------------------------------- 2: triangles become depth pictures
// Rows y0..y1-1. Inside a triangle, p and r say how far a sample is on the way from corner 0 to corners 1 and 2; both are plain slopes, and so is 1 / distance.
// over: a triangle reaches this far over its edges. For the light it is 2 in 100: the upper edge of a thing draws a line of shadow on its own side.
__attribute__((optimize("O2")))                                  // the one loop that -Os makes three times slower; 220 bytes
static void fill(const Layer *l, int y0, int y1, float empty, float over, float aside) {
    for (int i = y0 * l->line; i < y1 * l->line; i += 8) _mm256_store_ps(l->z + i, F(empty));
    const __m256i lo = _mm256_set1_epi16((short)(y0 - 1)), hi = _mm256_set1_epi16((short)y1);
    for (int k = 0; k < 2 * S.n; k += 16) {
        __m256i a = _mm256_loadu_si256((const __m256i *)(l->top + k)), b = _mm256_loadu_si256((const __m256i *)(l->end + k));
        unsigned here = (unsigned)_mm256_movemask_epi8(_mm256_and_si256(_mm256_cmpgt_epi16(hi, a), _mm256_cmpgt_epi16(b, lo))) & 0x55555555;
        if (2 * S.n - k < 16) here &= (1u << 2 * (2 * S.n - k)) - 1;
        for (; here; here &= here - 1) {
            int at = k + __builtin_ctz(here) / 2;
            const Tri *t = l->tri + at;
            const f8 a1 = F(t->a1), a2 = F(t->a2), i1 = F(t->i1), i2 = F(t->i2), i0 = F(t->i0), eps = F(-over);
            const i8 who = I(at >> 1);
            int ya = l->top[at] > y0 ? l->top[at] : y0, yb = l->end[at] < y1 - 1 ? l->end[at] : y1 - 1;
            // From where to where a row lies between the three edges, a sample wider on either side: only there it is worth looking.
            // Each edge crosses row e at first + e * step; it is the limit on the left or on the right, by the sign of its slope.
            const __m128 a = _mm_setr_ps(t->a1, t->a2, -t->a1 - t->a2, 1), left = _mm_cmpgt_ps(a, _mm_set1_ps(1e-6f)), right = _mm_cmplt_ps(a, _mm_set1_ps(-1e-6f));
            const __m128 inv = _mm_div_ps(_mm_set1_ps(-1), a), step = _mm_mul_ps(_mm_setr_ps(t->b1, t->b2, -t->b1 - t->b2, 0), inv);
            const __m128 first = _mm_add_ps(_mm_mul_ps(_mm_setr_ps(over, over, 1 + over, 1e9f), inv), _mm_set1_ps(t->x0));
            const __m128 l0 = _mm_blendv_ps(_mm_set1_ps(t->xa), _mm_sub_ps(first, _mm_set1_ps(1.3f)), left), l1 = _mm_and_ps(step, left);
            const __m128 r0_ = _mm_blendv_ps(_mm_set1_ps(t->xb), _mm_add_ps(first, _mm_set1_ps(1.3f)), right), r1 = _mm_and_ps(step, right);
            for (int y = ya; y <= yb; y++) {
                float e = y - t->y0;
                const f8 p0 = F(e * t->b1), r0 = F(e * t->b2);
                const float x0 = t->x0 + (y & 1 ? -aside : aside);
                float *z = l->z + y * l->line;
                __m128 from = _mm_fmadd_ps(_mm_set1_ps(e), l1, l0), to = _mm_fmadd_ps(_mm_set1_ps(e), r1, r0_);
                from = _mm_max_ps(from, _mm_movehl_ps(from, from)); from = _mm_max_ss(from, _mm_movehdup_ps(from));
                to = _mm_min_ps(to, _mm_movehl_ps(to, to)); to = _mm_min_ss(to, _mm_movehdup_ps(to));
                const int xb = min1(_mm_cvtss_f32(to), t->xb);
                for (int x = (int)min1(max1(_mm_cvtss_f32(from), t->xa), l->w) & ~7; x <= xb; x += 8) {
                    f8 d = steps8(x - x0, 1), p = mad(d, a1, p0), r = mad(d, a2, r0);
                    f8 i = mad(p, i1, mad(r, i2, i0)), was = _mm256_load_ps(z + x);
                    f8 in = both(gt(vmin(vmin(p, r), 1.f - p - r), eps), gt(i, was));
                    _mm256_store_ps(z + x, sel(in, i, was));
                    if (l->who) _mm256_maskstore_epi32(l->who + y * l->line + x, _mm256_castps_si256(in), who);
                }
            }
        }
    }
}

// How near the neighbourhood is: a blur of the depth picture as wide as three letters, here across, in stage_rows() down.
static const float bell[RIM + 1] = { 37 / 361.f, 34 / 361.f, 30 / 361.f, 26 / 361.f, 22 / 361.f, 18 / 361.f, 14 / 361.f, 10 / 361.f, 6 / 361.f, 2 / 361.f };

static void depths(void *ctx, int part) {
    (void)ctx;
    int strips = (S.lines + STRIP - 1) / STRIP;
    if (part >= strips) {                                       // a strip of the shadows
        int y = (part - strips) * STRIP;
        if (S.look.power > 0) fill(&lit, y, y + STRIP < SHADOW ? y + STRIP : SHADOW, -1e9f, .02f, 0);
        return;
    }
    int y0 = part * STRIP, y1 = y0 + STRIP < S.lines ? y0 + STRIP : S.lines;
    fill(&view, y0, y1, 0, 1e-4f, S.rays == 2 ? .25f : 0);
    if (S.mirror) fill(&under, y0, y1, 0, 1e-4f, S.rays == 2 ? .25f : 0);
    _Alignas(32) float row[WIDEST + 64];
    for (int y = y0; y < y1; y++) {
        const float *z = view_z + y * S.line;
        f8 some = F(0);
        for (int x = 0; x < S.line; x += 8) { f8 v = _mm256_load_ps(z + x); some = vmax(some, v); _mm256_store_ps(row + 16 + x, v); }
        S.full[y] = any(gt(some, F(0))) != 0;
        S.left[y] = (z[0] * 31 + 2 * (z[1] + z[2] + z[3] + z[4])) * (1 / 361.f);
        if (!S.full[y]) continue;
        for (int x = 0; x < 16; x++) row[x] = z[0];
        for (int x = S.w; x < S.line + 24; x++) row[16 + x] = z[S.w - 1];       // as far as the blur reads
        for (int x = 0; x < S.line; x += 8) {
            f8 v = _mm256_load_ps(row + 16 + x) * bell[0];
            for (int i = 1; i <= RIM; i++) v = mad(_mm256_loadu_ps(row + 16 + x - i) + _mm256_loadu_ps(row + 16 + x + i), F(bell[i]), v);
            _mm256_store_ps(soft + y * S.line + x, v);
        }
    }
}

Look stage_look(void) {
    return (Look){ .light = { -.55f, .80f, .50f }, .reach = 3.4f, .power = 1.05f, .amb = .13f, .gloss = .55f, .sharp = 26, .rim = { .10f, .14f, .34f },
        .near = 2, .far = 9, .dark = .10f, .halo = 5, .trace = 1, .nearest = .12f, .sky = { .012f, .008f, .050f }, .foot = { .012f, .007f, .044f }, .floor = -99, .roof = 5, .room = 11,
        .field = 1, .thick = .018f, .line = { .16f, .34f, .95f }, .shine = .8f, .mirror = .5f, .see = 16, .expo = 1.7f, .rays = 1 };
}

void stage_show(const Cam *cam, const Look *look) {
    S.cam = *cam; S.look = *look;
    float wide = S.tx > 1 ? S.tx : 1, high = S.tx > 1 ? 1 : S.ty;                   // S.tx, S.ty came from the shape of the picture
    S.tx = wide * cam->lens; S.ty = high * cam->lens;
    if (S.line > WIDEST) return;                                // a picture that wide stays black, see stage_rows()
    S.rays = look->rays == 2 ? 2 : 1;
    S.lines = S.rays * S.h;
    if (S.lines > SAMPLES / S.line) S.lines = SAMPLES / S.line;
    if (S.lines > (int)sizeof S.full) S.lines = (int)sizeof S.full;
    S.mirror = look->floor > -90 && look->mirror > 0;

    for (int i = 0; i < 3; i++) S.lamp[0][i] = look->light[i];
    unit1(S.lamp[0]);
    cross1(S.lamp[1], S.lamp[0], S.lamp[0][2] < .9f && S.lamp[0][2] > -.9f ? (float[3]){ 0, 0, 1 } : (float[3]){ 0, 1, 0 });
    unit1(S.lamp[1]);
    cross1(S.lamp[2], S.lamp[0], S.lamp[1]);

    view.w = under.w = S.w; view.h = under.h = S.lines; view.line = under.line = S.line;
    view.z = view_z; view.who = view_who; under.z = under_z; under.who = under_who;
    lit.w = lit.h = lit.line = SHADOW; lit.z = lit_z;
    par_for((S.n + CHUNK - 1) / CHUNK, project, 0);
    par_for((S.lines + STRIP - 1) / STRIP + (SHADOW + STRIP - 1) / STRIP, depths, 0);
    // What is cut off by the upper (or the left) edge leaves a trace of its nearness on everything below it (or to the right of it):
    // that makes the black columns beside a tower that is higher than the picture, and the dusk on the tower itself.
    // In a room only a thing along most of the left edge does that: a single one would draw a straight black bar across the picture.
    int n = 0;
    for (int y = 0; y < S.lines; y++) n += view_z[y * S.line] > 0;
    const float dusk = look->trace * (look->floor < -90 ? 1 : lin1((float)n / S.lines, .35f, .6f));
    for (int y = 0; y < S.lines; y++) {
        float v = 0;
        for (int j = -RIM; j <= RIM; j++) { int q = y + S.rays * j; v += bell[j < 0 ? -j : j] * S.left[q < 0 ? 0 : q >= S.lines ? S.lines - 1 : q]; }
        S.beside[y] = v * dusk;
    }
    for (int x = 0; x < S.line; x += 8) {
        f8 v = F(0);
        for (int y = 0; y < (S.rays == 2 ? 10 : 5) && y < S.lines; y++)
            if (S.full[y]) v = mad(_mm256_load_ps(soft + y * S.line + x) + S.left[y] * dusk, F(S.rays == 2 ? (y ? 1 / 361.f : 30 / 361.f) : (y ? 2 / 361.f : 31 / 361.f)), v);
        _mm256_store_ps(over_it + x, v * look->trace);
    }
}

// ---------------------------------------------------------------- 3: light
// 1 in the light, 0 in the shadow, something between at the edge.
VEC f8 lit_at(v3 p) {
    const f8 f = F(SHADOW / (2 * S.look.reach)), R = F(S.look.reach);
    v3 a = V(p.x - S.look.mid[0], p.y - S.look.mid[1], p.z - S.look.mid[2]);
    f8 u = mad(mad(a.x, F(S.lamp[1][0]), mad(a.y, F(S.lamp[1][1]), mad(a.z, F(S.lamp[1][2]), R))), f, F(-.5f));
    f8 v = mad(mad(a.x, F(S.lamp[2][0]), mad(a.y, F(S.lamp[2][1]), mad(a.z, F(S.lamp[2][2]), R))), f, F(-.5f));
    f8 d = mad(a.x, F(S.lamp[0][0]), mad(a.y, F(S.lamp[0][1]), mad(a.z, F(S.lamp[0][2]), F(.03f))));
    f8 i = vfloor(u), j = vfloor(v), in = both(gt(vmin(i, j), F(-.5f)), lt(vmax(i, j), F(SHADOW - 1.5f)));
    if (!any(in)) return F(1);
    u = u - i; v = v - j;
    i8 at = _mm256_cvtps_epi32(keep(in, mad(j, F(SHADOW), i)));
    f8 one = F(1), a00 = keep(lt(_mm256_i32gather_ps(lit_z, at, 4), d), one), a10 = keep(lt(_mm256_i32gather_ps(lit_z + 1, at, 4), d), one);
    f8 a01 = keep(lt(_mm256_i32gather_ps(lit_z + SHADOW, at, 4), d), one), a11 = keep(lt(_mm256_i32gather_ps(lit_z + SHADOW + 1, at, 4), d), one);
    return sel(in, vmix(vmix(a00, a10, u), vmix(a01, a11, u), v), one);
}

// Normal, own light and colour of eight faces.
VEC void skins(i8 who, v3 *n, f8 *glow, v3 *c) {
    _Alignas(32) int w[8];
    _mm256_store_si256((__m256i *)w, who);
    __m256 a = _mm256_load_ps(skin[w[0]]), b = _mm256_load_ps(skin[w[1]]), e = _mm256_load_ps(skin[w[2]]), d = _mm256_load_ps(skin[w[3]]);
    __m256 f = _mm256_load_ps(skin[w[4]]), g = _mm256_load_ps(skin[w[5]]), h = _mm256_load_ps(skin[w[6]]), k = _mm256_load_ps(skin[w[7]]);
    __m256 a0 = _mm256_unpacklo_ps(a, b), a1 = _mm256_unpackhi_ps(a, b), a2 = _mm256_unpacklo_ps(e, d), a3 = _mm256_unpackhi_ps(e, d);
    __m256 a4 = _mm256_unpacklo_ps(f, g), a5 = _mm256_unpackhi_ps(f, g), a6 = _mm256_unpacklo_ps(h, k), a7 = _mm256_unpackhi_ps(h, k);
    __m256 b0 = _mm256_shuffle_ps(a0, a2, 0x44), b1 = _mm256_shuffle_ps(a0, a2, 0xee), b2 = _mm256_shuffle_ps(a1, a3, 0x44), b3 = _mm256_shuffle_ps(a1, a3, 0xee);
    __m256 b4 = _mm256_shuffle_ps(a4, a6, 0x44), b5 = _mm256_shuffle_ps(a4, a6, 0xee), b6 = _mm256_shuffle_ps(a5, a7, 0x44), b7 = _mm256_shuffle_ps(a5, a7, 0xee);
    n->x = _mm256_permute2f128_ps(b0, b4, 0x20); n->y = _mm256_permute2f128_ps(b1, b5, 0x20); n->z = _mm256_permute2f128_ps(b2, b6, 0x20); *glow = _mm256_permute2f128_ps(b3, b7, 0x20);
    c->x = _mm256_permute2f128_ps(b0, b4, 0x31); c->y = _mm256_permute2f128_ps(b1, b5, 0x31); c->z = _mm256_permute2f128_ps(b2, b6, 0x31);
}

// How much of a sample is covered by a wire: x from its middle, half as thick as `half`, soft over `wide`.
VEC f8 wire(f8 x, f8 field, f8 half, f8 wide) {
    f8 g = x / field, e = vabs(g - vround(g)) * field, i = 1.f / wide;
    return vmin(F(1), vmax(F(0), mad(half - e, i, F(.5f)))) * vmin(F(1), 2.f * half * i);
}

// A solid. t: distance along d (which is 1 long straight ahead), i = 1 / t, near = how near its neighbours are.
VEC v3 solid(const Look *k, v3 d, f8 i, f8 t, f8 near, i8 who) {
    v3 n, c; f8 glow;
    skins(who, &n, &glow, &c);
    const v3 L = V1(S.lamp[0][0], S.lamp[0][1], S.lamp[0][2]), o = V1(S.cam.p[0], S.cam.p[1], S.cam.p[2]);
    v3 to = mul3(d, -inv_sqrt(dot3(d, d)));                     // towards the camera
    f8 nv = dot3(n, to), back = _mm256_and_ps(nv, F(-0.f));
    n = V(_mm256_xor_ps(n.x, back), _mm256_xor_ps(n.y, back), _mm256_xor_ps(n.z, back)); nv = vabs(nv);

    f8 dist_ = clamp01((t - k->near) / (k->far - k->near)), e = 1.f - dist_;
    f8 f = mad(e * vsqrt(e), F(1 - k->dark), F(k->dark));
    f8 a = mad(n.y, F(.30f * k->amb), F(.70f * k->amb)) + nv * vsqrt(nv) * k->head, sp = F(0);
    if (k->power > 0) {
        f8 nl = dot3(n, L), sh = keep(gt(nl, F(0)), lit_at(along(o, d, t)));
        a = mad(vmax(nl, F(0)) * sh, F(k->power), a);
        v3 h = unit3(add3(L, to));
        sp = sh * vpow(vmax(dot3(n, h), F(0)), F(k->sharp)) * k->gloss;
    }
    f8 rim = 1.f - vmax(F(0), near - i) * t * k->halo;    // something in front of it is near: black round that
    rim = vmax(rim, F(0));
    f8 fr = 1.f - nv, both_ = f * rim, own = glow * mad(f, F(.65f), F(.35f)), mine = mad(sp, F(.55f), a) * both_ + own, white = sp * .45f * both_;
    fr = fr * fr * fr * mad(e, F(.65f), F(.35f)) * both_;
    return V(mad(c.x, mine, mad(fr, F(k->rim[0]), white)), mad(c.y, mine, mad(fr, F(k->rim[1]), white)), mad(c.z, mine, mad(fr, F(k->rim[2]), white)));
}

// The room: floor, roof and four walls, all of them drawn with wires.
VEC v3 room(const Look *k, v3 d, f8 near, f8 down, f8 mirror, i8 who, f8 *dist_) {
    v3 c = V(vmix(F(k->sky[0]), F(k->foot[0]), down), vmix(F(k->sky[1]), F(k->foot[1]), down), vmix(F(k->sky[2]), F(k->foot[2]), down));
    *dist_ = F(0);
    if (k->floor < -90) return c;
    const float *p = S.cam.p;
    const f8 big = F(1e9f), none = F(1e-6f);
    f8 s = vsqrt(dot3(d, d)), side = F(-0.f);
    f8 zx = sel(gt(vabs(d.x), none), (_mm256_or_ps(F(k->room), _mm256_and_ps(d.x, side)) - p[0]) / d.x, big);
    f8 zq = sel(gt(vabs(d.z), none), (_mm256_or_ps(F(k->room), _mm256_and_ps(d.z, side)) - p[2]) / d.z, big), zw = vmin(zx, zq);
    f8 flat = ((sel(lt(d.y, F(0)), F(k->floor), F(k->roof))) - p[1]) / d.y, level = both(gt(vabs(d.y), F(1e-4f)), lt(flat, zw));
    f8 floor = both(level, lt(d.y, F(0)));
    f8 t = sel(level, flat, zw);
    v3 q = along(V1(p[0], p[1], p[2]), d, t);
    f8 left = lt(zx, zq);                                       // on a wall to the side the wires count along z
    f8 u = sel(level, q.x, sel(left, q.z, q.x)), v = sel(level, q.z, q.y - k->floor);
    f8 field = sel(level, F(k->field), F(2 * k->field)), thick = sel(level, F(k->thick), F(2.4f * k->thick));
    f8 wide = t * s * (1.2f * 2 * S.tx / S.w), slant = 1.f / vmax(vabs(d.y), F(.05f));
    f8 w = vmax(wire(u, field, thick, wide), wire(v, field, thick, sel(level, wide * slant, wide)));
    f8 b = 1.f - vmin(F(1), t * sel(level, sel(floor, F(1 / k->see), F(1 / (1.7f * k->see))), F(1 / (2.4f * k->see))));
    b = b * sel(floor, b, vsqrt(b));
    f8 sh = F(1);
    if (any(floor) && k->power > 0) sh = sel(floor, lit_at(q), F(1));
    f8 g = mad(w * sel(floor, mad(sh, F(.75f), F(.25f)), F(1)), F(k->shine), sel(floor, .05f * sh, F(.035f))) * b;
    f8 other = clamp01((F(k->reached) - dot3(q, q)) * .05f);
    c = V(mad(g, vmix(F(k->line[0]), F(k->line2[0]), other), c.x), mad(g, vmix(F(k->line[1]), F(k->line2[1]), other), c.y), mad(g, vmix(F(k->line[2]), F(k->line2[2]), other), c.z));

    f8 seen = both(floor, gt(mirror, F(0)));
    if (any(seen)) {                                            // what hangs over the floor, the higher the fainter
        v3 n, a; f8 glow;
        skins(_mm256_and_si256(who, _mm256_castps_si256(seen)), &n, &glow, &a);
        f8 zz = 1.f / vmax(mirror, F(1e-6f)), high = vmax(F(0), k->floor - (p[1] + d.y * zz));
        f8 nl = vmax(F(0), n.x * S.lamp[0][0] + n.y * S.lamp[0][1] + n.z * S.lamp[0][2]);
        f8 f = keep(seen, (nl * (.55f * k->power) + .8f * k->amb + glow) * k->mirror * vexp(high * -.55f) * b);
        c = V(mad(a.x, f, c.x), mad(a.y, f, c.y), mad(a.z, f, c.z));
    }
    f8 rim = vmax(F(0), 1.f - near * t * (.8f * k->halo));
    *dist_ = t;
    return mul3(c, rim);
}

static const float aside[2][2] = { { 0, 0 }, { -.5f, .5f } };  // where the rays go through a sample, in halves of its width

void stage_rows(const Beat *beat, Field *o, int y0, int y1) {
    (void)beat;
    const Look *k = &S.look;
    const Cam *c = &S.cam;
    const int line = S.line;
    const int rays = S.rays;
    const float part = 1.f / rays;
    if (row_len(o) != line || line > WIDEST) {
        for (int i = y0 * row_len(o); i < y1 * row_len(o); i++) o->r[i] = o->g[i] = o->b[i] = o->z[i] = o->m[i] = 0;
        return;
    }
    for (int y = y0; y < y1; y++) {
        const int at = y * line;
        const float *r[2][2 * RIM + 1]; float weight[2][2 * RIM + 1]; int n[2];
        v3 ahead[2];
        for (int ray = 0; ray < rays; ray++) {                  // the lines round it that have anything in them; with two rays: the same ray of the rows above and below
            const int l = rays * y + ray;
            const f8 v = F(S.ty * (1 - (2 * l + 1) * part / o->h));
            ahead[ray] = V(v * c->u[0] + c->f[0], v * c->u[1] + c->f[1], v * c->u[2] + c->f[2]);
            n[ray] = 0;
            for (int j = -RIM; j <= RIM; j++) {
                int q = l + rays * j;
                q = q < 0 ? 0 : q >= S.lines ? S.lines - 1 : q;
                if (S.full[q]) r[ray][n[ray]] = soft + q * line, weight[ray][n[ray]++] = bell[j < 0 ? -j : j];
            }
        }
        const f8 down = F(y / (float)o->h);
        for (int x = 0; x < line; x += 8) {
            v3 a = V1(0, 0, 0), e = a;
            i8 face = I(-1);
            f8 t = F(0), m = F(0), on = F(0);                   // the first ray says what the sample is made of, if it meets anything at all
            for (int ray = 0; ray < rays; ray++) {
                const int l = rays * y + ray, here = l * line + x, known = l < S.lines;
                f8 u = steps8((2 * x + 1 + aside[rays - 1][ray]) * S.tx / S.w - S.tx, 2 * S.tx / S.w);
                v3 d = V(mad(u, F(c->r[0]), ahead[ray].x), mad(u, F(c->r[1]), ahead[ray].y), mad(u, F(c->r[2]), ahead[ray].z));
                f8 i = known ? _mm256_load_ps(view_z + here) : F(0), hit_ = gt(i, F(0));
                const i8 who = _mm256_load_si256((const __m256i *)(view_who + (known ? here : 0)));
                int solid_ = any(hit_);
                // Inside a face the second ray sees what the first one saw: only edges need two.
                if (solid_ == 255 && any(_mm256_castsi256_ps(_mm256_cmpeq_epi32(face, who))) == 255) { a = add3(a, e); continue; }
                f8 near = _mm256_load_ps(over_it + x) + (known ? S.beside[l] : 0), far = F(0);
                for (int j = 0; j < n[ray]; j++) near = mad(_mm256_load_ps(r[ray][j] + x), F(weight[ray][j]), near);
                if (solid_ != 255) e = room(k, d, near, down, known && S.mirror ? _mm256_load_ps(under_z + here) : F(0), _mm256_load_si256((const __m256i *)(under_who + (known ? here : 0))), &far);
                f8 made = keep(gt(far, F(0)), F(M_WIRE)), first = gt(t, F(0));
                if (solid_) {
                    f8 z = 1.f / vmax(i, F(1e-6f));
                    e = sel3(hit_, solid(k, d, i, z, near, _mm256_and_si256(who, _mm256_castps_si256(hit_))), e);
                    if (solid_ == 255) face = who;
                    far = sel(hit_, z, far); made = sel(hit_, F(M_WALL), made);
                }
                a = add3(a, e);
                t = sel(first, t, far); m = sel(first, m, made); on = sel(first, on, hit_);
            }
            // Colours a little stronger than they are; what loses its colour goes towards ice, not towards grey.
            f8 grey = (a.x * .3f + a.y * .59f + a.z * .11f) * -.15f, loud = F(k->expo * part);
            a = V(vmax(F(0), mad(a.x, F(1.15f), grey * .30f)) * loud, vmax(F(0), mad(a.y, F(1.15f), grey * .95f)) * loud, vmax(F(0), mad(a.z, F(1.15f), grey * 1.75f)) * loud);
            _mm256_store_ps(o->r + at + x, a.x);
            _mm256_store_ps(o->g + at + x, a.y);
            _mm256_store_ps(o->b + at + x, a.z);
            _mm256_store_ps(o->z + at + x, keep(on, t));                    // the room counts as empty sky: a calm ground of small letters
            _mm256_store_ps(o->m + at + x, m);
        }
    }
}
