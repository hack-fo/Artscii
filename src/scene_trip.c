// scene_trip.c - one ride: a ball of wire is drawn on black, a town of wire grows under it, both turn to colour, and then the
// flight goes down the canal behind the mirror ball, through rings of light and into the tunnel, until only the wire is left.
//
//   bar  0   the ball is drawn, line by line; the houses rise out of the water and dance to the music
//   bar  8   the drop: from the ball outwards everything becomes paint, glass and light
//   bar 14   the camera swings behind the ball; the houses of the other bank come up; down the canal
//   bar 24   into the tunnel
//   bar 31   the tunnel goes out; the ball of wire again
//
// Every sample is one ray, and everything is met by calculation, nothing by trial: the houses are one long profile (walls and
// roofs), pushed back a few metres; ball, rings, water and tunnel are plain formulas. Metres, x along the canal, y up.
#include "demo.h"
#include "vec.h"

enum { BARS = 32, HOUSES = 128 };                               // houses on each bank before the row repeats
static const float BANK = 9, DEEP = 8, WIDE = 5, HALF = 2.5f;   // half the canal; how deep and wide a house is
static const float FLOOR = 3.5f, ROOF = 2.1f, WALL = 2.2f, LINE = .15f;     // a floor; the roof on top; half a wall; a drawn line
static const float TUBE = 8.2f, TUBE_Y = 6.5f, STEP = 24, GATE = 6.4f, GATE_Y = 7.2f;
static const float FAR_ = 500;

static const float cottage[6][4] = { {.85f,.05f,.04f}, {.95f,.50f,.04f}, {.06f,.16f,.62f}, {.95f,.10f,.42f}, {.05f,.55f,.60f}, {.42f,.10f,.80f} };
static const float lamp[5][4] = { {1,.74f,.22f}, {1,.74f,.22f}, {1,.30f,.65f}, {.25f,.95f,1}, {1,.55f,.12f} };
// Neighbours in this list give clean colours when they are mixed; pink and cyan would give grey.
static const float neon[9][4] = { {1,.10f,.52f}, {.56f,.14f,1}, {.10f,.28f,1}, {.05f,.85f,1}, {.10f,.28f,1}, {.56f,.14f,1}, {1,.10f,.52f}, {1,.58f,.06f}, {1,.10f,.52f} };
static const int gate_hue[4] = { 0, 3, 7, 1 };

// Everything rows() needs to know about this picture.
static struct {
    float eye[3], right[3], up[3], ahead[3], half_w, half_h, pix;
    float ball[3], r, cs, sn, drawn, glint, spin;
    float paint, front, front_x, edge;                          // colour has come this far from front_x
    float mouth, top, t, dots, neon, ring, ring_on, hue, tube_on, tube_wire, twist, pulse, snare, rain, gates, sky;
    float bar_y[6], bar_h[6], push, level[2];
    float body[2 * HOUSES], hot[2 * HOUSES], col[2 * HOUSES][4];
} S;

// ------------------------------------------------------------------------------------------------ the ride, once per picture
static float ramp(float b, float from, float to) {              // the way somebody has gone who speeds up from 0 to 1 between two bars
    float t = max1(0, min1(1, (b - from) / (to - from)));
    return (to - from) * (t * t * t - t * t * t * t / 2) + max1(0, b - to);
}
// Of the ball, in metres. In the tunnel it slows down, so that fewer than three hoops pass in a second: more would flicker.
static float gone(float b) { return 1.5f * ramp(b, 2, 5) + 4 * ramp(b, 8, 9) + 36 * ramp(b, 14, 17) - 18 * ramp(b, 22.5f, 24.5f); }

static float bend_y(float x) { float s = sin1(max1(0, x) * .0131f); return TUBE_Y + 9 * s * s; }        // the middle of the tunnel
static float bend_z(float x) { float s = sin1(max1(0, x) * .0093f); return 17 * s * s; }

static void cross(float *o, const float *a, const float *b) {
    o[0] = a[1] * b[2] - a[2] * b[1]; o[1] = a[2] * b[0] - a[0] * b[2]; o[2] = a[0] * b[1] - a[1] * b[0];
}
static void unit(float *a) { float l = 1 / sqrt1(a[0] * a[0] + a[1] * a[1] + a[2] * a[2]); a[0] *= l; a[1] *= l; a[2] *= l; }

COLD void frame(const Beat *q, int cols, int rows, float aspect) {
    (void)rows;
    const float b = q->k * BARS, tau = TAU;
    S.t = q->t;
    S.mouth = gone(24.6f) - 15;

    // The ball hangs over the canal, rides ahead down the middle, and keeps to the middle of the tunnel.
    float turn = smooth1(13.8f, 16.6f, b), x = gone(b), in = x - S.mouth, inside = smooth1(-30, 6, in);
    S.r = mix1(2.5f, 2.3f, turn);
    S.ball[0] = x;
    S.ball[1] = mix1(mix1(18.2f - 1.2f * smooth1(7.2f, 8.4f, b) + .5f * sin1(b * tau / 4), 9.2f + 1.6f * sin1(b * tau / 4), turn), bend_y(in), inside);
    S.ball[2] = mix1(3.2f * sin1(b * tau / 8) * turn, bend_z(in), inside);
    S.spin = b * .9f;
    S.cs = cos1(S.spin); S.sn = sin1(S.spin);
    S.drawn = min1(b * 4.6f, (BARS - b) * 14);
    S.glint = .5f + q->high;

    // The camera goes round the ball: first it looks across the canal, swings to and fro, and ends up behind it.
    float near = smooth1(.8f, 4.5f, b), swing = .62f * sin1((b - 4) * tau / 9) * smooth1(4, 6, b) * (1 - turn);
    float angle = mix1(-PI / 2 + swing, -PI + .10f * sin1(b * tau / 8), turn), away = mix1(mix1(10, 25 - 6 * smooth1(7.2f, 8.4f, b) - 2 * sin1((b - 8) * tau / 8) * (b > 8 && b < 14), near), mix1(17, 14 + 4.5f * sin1((b - 24) * tau / 6.5f), inside), turn);
    if (aspect > 1) away *= 1 + .30f * near * (1 - turn);       // a wide picture is low: stand back, or the ball is cut off
    away = mix1(away, 9, smooth1(30.6f, 31.6f, b));
    S.eye[0] = S.ball[0] + cos1(angle) * away;
    S.eye[2] = S.ball[2] * (1 - .55f * turn) + sin1(angle) * away * (1 - turn * .75f);
    float ey = mix1(mix1(S.ball[1], mix1(6.2f + 3.2f * sin1((b - 5) * tau / 10), 5.5f - 3.4f * cos1((b - 8) * tau / 7), smooth1(7.2f, 8.6f, b)), near), mix1(6.2f + 2.2f * sin1(b * tau / 8 + 1), bend_y(in - away) + .6f, inside), turn);
    S.eye[1] = ey;
    if (inside > 0) S.eye[2] = mix1(S.eye[2], bend_z(in - away), inside);
    float look[3] = { S.ball[0], mix1(mix1(S.ball[1], 12.2f - 1.4f * smooth1(7.2f, 8.4f, b), near), mix1(S.ball[1] - .3f, S.ball[1], inside), turn), S.ball[2] * mix1(.6f, 1, inside) };
    if (turn < 1) look[2] = mix1(BANK * near, look[2], turn);
    for (int i = 0; i < 3; i++) S.ahead[i] = look[i] - S.eye[i];
    float flat[3] = { S.ahead[0], 0, S.ahead[2] };
    unit(flat); S.level[0] = flat[0]; S.level[1] = flat[2];
    unit(S.ahead);
    float roll = .10f * sin1(b * tau / 8 + .6f) * turn + .22f * sin1(b * tau / 6) * inside, up[3] = { 0, 1, 0 }, side[3];
    cross(side, up, S.ahead); unit(side); cross(up, S.ahead, side);
    for (int i = 0; i < 3; i++) S.right[i] = side[i] * cos1(roll) + up[i] * sin1(roll), S.up[i] = up[i] * cos1(roll) - side[i] * sin1(roll);
    float lens = .50f + .10f * turn + .06f * inside;            // the shorter side of the picture sees this much to each side
    S.half_w = aspect < 1 ? lens : lens * aspect * .92f; S.half_h = S.half_w / aspect;
    S.pix = 2 * S.half_w / (cols * 3);

    // Colour runs out from the ball at the drop.
    S.front_x = gone(8); S.front = b < 8 ? -9 : (b - 8) * 40; S.paint = smooth1(8, 8.3f, b);
    S.edge = 1 - smooth1(8.5f, 9.6f, b);
    S.tube_wire = smooth1(29.6f, 30.6f, b);
    S.twist = b > 25 && b < 30.5f ? .05f * sin1((b - 25) * tau / 11) : 0;      // one slow swing: there and back would make the bars flicker
    S.tube_on = 1 - smooth1(30.5f, 31.2f, b);
    S.push = q->kick; S.snare = q->snare; S.pulse = S.eye[0] + q->beat * 90 - 8;
    S.dots = S.paint * (.75f + 1.1f * q->low) * (1 - inside) * (1 - .35f * turn);
    S.neon = smooth1(14.5f, 16.5f, b);                          // in the canal the walls go dark and their edges glow: a street has to be read at a glance
    S.ring = 3 + 42 * (1 - q->kick); S.ring_on = q->kick * q->kick * smooth1(4, 4.1f, b);         // the bass drum: a ring that runs away from the ball
    S.hue = b * .25f; S.gates = smooth1(15.5f, 17, b);
    S.rain = (1 - S.paint) * smooth1(1.4f, 3.6f, b) * .55f;
    S.sky = 1 - smooth1(14.5f, 17.5f, b) * .55f;

    // The bars of copper behind the town.
    for (int i = 0; i < 6; i++) {
        float a = b * PI * .5f + q->kick * .12f - i * .52f;
        S.bar_y[i] = .32f + .62f * sin1(a); S.bar_h[i] = 1 / (.085f * (1 + .25f * cos1(a)));
    }

    // The houses are the equaliser: each listens to one part of the music. The other bank only rises when nobody stands in its way.
    const float level[4] = { q->low, q->mid, q->high, q->lead };
    float drop = smooth1(7.4f, 7.95f, b) * (b < 8), other = smooth1(-8.5f, -3.5f, S.eye[2]) * (b > 12);
    int first = (int)floor1(S.eye[0] / WIDE) - 20;
    S.top = 0;
    for (int s = 0; s < 2; s++) for (int n = 0; n < HOUSES; n++) {
        int i = first + n, at = (i & (HOUSES - 1)) + s * HOUSES;
        float hx = (i + .5f) * WIDE, h = hash1(i, s * 7 + 1), h2 = hash1(i, s * 7 + 2), d = hx - S.ball[0]; if (d < 0) d = -d;
        float loud = level[(int)(h * 4)], l = 2.4f + 1.5f * h2 + loud * (1.2f + 2.6f * h2);
        float jump = S.ring_on * exp1(-(d - S.ring) * (d - S.ring) * .03f);
        l = mix1(l + jump * 1.5f, 1.4f, drop);
        float up_ = s ? other : smooth1(2 + d * .05f, 3.2f + d * .05f, b);
        S.body[at] = up_ > 0 ? l * FLOOR * up_ - (1 - up_) * 3 : -9;
        S.hot[at] = .64f + .60f * loud * loud * h2 + .9f * jump;
        const float *c = cottage[((i * 5 + s * 3) % 6 + 6) % 6];
        for (int k = 0; k < 3; k++) S.col[at][k] = c[k];
        S.top = max1(S.top, S.body[at] + ROOF);
    }
}

// ------------------------------------------------------------------------------------------------ what a ray meets
typedef struct { v3 c; f8 t, m; } Light;                        // colour, distance (FAR_: nothing), what it is made of

// How much of a sample as wide as 1/ipx is covered by a line, x away from its middle.
VEC f8 cover(f8 x, float half, f8 ipx) { return clamp01((half - vabs(x)) * ipx + .5f) * vmin(2 * half * ipx, F(1)); }
VEC f8 bump(f8 x) { return vexp(-(x * x)); }

VEC f8 house(const float *table, i8 i, int scale) { return _mm256_i32gather_ps(table, scale == 4 ? _mm256_slli_epi32(i, 2) : i, 4); }
VEC i8 number(f8 i, i8 bank) { return _mm256_add_epi32(_mm256_and_si256(_mm256_cvtps_epi32(i), I(HOUSES - 1)), bank); }

// Points of light the mirror ball throws on everything.
ONCE v3 dots(v3 p) {
    f8 x = p.x - S.ball[0], y = p.y - S.ball[1], z = p.z - S.ball[2], far = x * x + y * y + z * z;
    f8 u = x * S.cs - z * S.sn, v = x * S.sn + z * S.cs, s = 1.f / (vabs(u) + vabs(y) + vabs(v) + .01f);     // the sphere folded into a square
    u *= s; v *= s;
    f8 under = lt(y, F(0)), sign = F(-0.f);
    f8 fu = _mm256_or_ps(1.f - vabs(v), _mm256_and_ps(u, sign)), fv = _mm256_or_ps(1.f - vabs(u), _mm256_and_ps(v, sign));
    u = sel(under, fu, u) * 8.f; v = sel(under, fv, v) * 8.f;
    f8 i = vfloor(u), j = vfloor(v), h = hash(i, j);
    u = u - i - .5f; v = v - j - .5f;
    f8 g = clamp01((.40f - vsqrt(u * u + v * v)) * 5.f) * keep(gt(h, F(.42f)), F(S.dots)) / (1.f + far * .0035f);
    f8 pink = gt(h, F(.71f));
    return V(g * sel(pink, F(1), F(.05f)), g * sel(pink, F(.10f), F(.85f)), g * sel(pink, F(.52f), F(1)));
}

// The ball: wire (front and back of it are seen) or small mirrors.
VEC f8 wire_ball(v3 n, f8 ipx) {
    f8 u = n.x * S.cs - n.z * S.sn, v = n.x * S.sn + n.z * S.cs;
    f8 lon = vatan2(v, u) * (8 / PI), lat = vasin(vmin(vmax(n.y, F(-1)), F(1))) * (6 / PI);      // 16 lines from pole to pole, 5 round it
    f8 i = vround(lon), j = vround(lat), round = vsqrt(u * u + v * v);
    f8 k = vabs(i) * .7f + 2.f, a = cover((lon - i) * round * (S.r * PI / 8), .075f, ipx) * clamp01((S.drawn - k) * 2.f - lat * (1 / 6.f) + .5f);
    f8 c = cover((lat - j) * (S.r * PI / 6), .075f, ipx) * clamp01((S.drawn - vabs(j) * 1.6f) * 1.5f - lon * (1 / 16.f) + .5f);
    return vmax(a, c);
}
VEC v3 mirror_ball(v3 n, v3 d) {
    f8 u = n.x * S.cs - n.z * S.sn, v = n.x * S.sn + n.z * S.cs;
    f8 lat = (vasin(vmin(vmax(n.y, F(-1)), F(1))) * (1 / PI) + .5f) * 20.f, row = vmin(vfloor(lat), F(19));
    f8 a = (row + .5f) * (PI / 20) - PI / 2, ca = vcos(a), many = vmax(vround(ca * 40.f), F(4));
    f8 lon = (vatan2(v, u) * (1 / TAU) + .5f) * many, no = vfloor(lon), w = ((no + .5f) / many - .5f) * TAU;
    f8 h = hash(row, no), e = vabs(lat - row - .5f), f = vabs(lon - no - .5f);
    f8 x = ca * vcos(w), z = ca * vsin(w), y = vsin(a);         // the middle of this mirror, a little crooked
    v3 m = unit3(V(x * S.cs + z * S.sn + (h - .5f) * .16f, y + (vfract(h * 7.f) - .5f) * .16f, z * S.cs - x * S.sn));
    f8 k = dot3(d, m) * 2.f;
    v3 r = V(d.x - m.x * k, d.y - m.y * k, d.z - m.z * k);
    f8 cy = clamp01(r.x * -.42f + r.y * .62f + r.z * -.66f), pk = clamp01(r.x * .55f + r.y * -.66f + r.z * -.5f);
    cy = cy * cy; pk = pk * pk;
    f8 town = keep(gt(vfract(h * 13.f + vfloor(r.x * 5.f + S.t) * .37f), F(.6f)), clamp01(1.f - vabs(r.y) * 3.f)) * .7f;
    f8 hot = vfract(h * 31.f + S.t * .7f);
    hot = hot * hot; hot = hot * hot; hot = hot * hot * (hot * hot) * (1.6f * S.glint);
    f8 dim = (.28f + .95f * vfract(h * 5.f)) * sel(gt(vmax(e, f), F(.43f)), F(.4f), F(1));
    v3 c = V(.10f + cy * .75f + pk * 1.15f + town + hot, .11f + cy * 1.05f + pk * .18f + town * .62f + hot, .30f + cy * 1.25f + pk * .80f + town * .2f + hot);
    return mul3(c, dim);
}

// The empty sky: bars of copper, or the rain of signs while the town is wire.
VEC v3 sky(v3 d, f8 col, f8 row, f8 *signs) {
    v3 c = V1(0, 0, 0);
    *signs = F(0);
    if (S.paint > 0) {
        f8 e = d.y / vmax(d.x * S.level[0] + d.z * S.level[1], F(.05f));       // height over the horizon, on a wall far ahead
        static const int hue[6] = { 3, 0, 4, 3, 0, 4 };
        static const float ink[5][3] = { {1,.10f,.52f}, {0}, {0}, {.50f,.16f,1}, {.10f,.30f,1} };
        for (int i = 0; i < 6; i++) {
            f8 u = (e - S.bar_y[i]) * S.bar_h[i], q = vsqrt(1.f - u * u) * ((.30f + .36f * S.push) * S.paint * S.sky);
            f8 hit = gt(q, F(0));
            const float *k = ink[hue[i]];
            c = V(sel(hit, q * k[0], c.x), sel(hit, q * k[1], c.y), sel(hit, q * k[2], c.z));
        }
    }
    if (S.rain > 0) {                                           // in every other column of letters a bright sign runs down, and those behind it fade
        f8 n = vfloor(col * (1 / 3.f)), l = vfloor(row * .2f), h = hash(n, F(3));
        f8 after = vfract(S.t * (.16f + .10f * vfract(h * 9.f)) + h * 5.f) * 120.f - l, g = vexp(after * -.16f), head = lt(after, F(1));
        g = keep(both(gt(after, F(0)), gt(h, F(.5f))), g) * keep(gt(hash(col + l * 3.f, row + vfloor(l * .37f + S.t * 7.f)), F(.42f)), F(1));
        g = g * S.rain;
        c = V(c.x + g * sel(head, F(.6f), F(.04f)), c.y + g * sel(head, F(1.4f), F(1)), c.z + g * sel(head, F(1.1f), F(.62f)));
        *signs = gt(g, F(.03f));
    }
    return c;
}

// Everything but the water. seen_twice: this is what the water shows, a little less of it will do.
ONCE Light meet(v3 o, v3 d, f8 col, f8 row, const int seen_twice) {
    f8 signs;
    Light l;
    l.c = sky(d, col, row, &signs);
    l.t = sel(signs, F(FAR_ - 1), F(FAR_)); l.m = sel(signs, F(M_WIRE), F(M_SKY));
    if (seen_twice) l.c = mul3(l.c, F(.6f));

    // ---- the houses. A ray can only meet the bank it flies towards.
    f8 left = lt(d.z, F(0)), side = sel(left, F(-1), F(1)), dz = vmax(vabs(d.z), F(1e-5f));
    i8 bank = _mm256_and_si256(_mm256_castps_si256(left), I(HOUSES));
    f8 t0 = (BANK - o.z * side) / dz, t1 = t0 + DEEP / dz, open = gt(t0, F(0));
    f8 x = mad(d.x, t0, o.x), y = mad(d.y, t0, o.y), i = vfloor(x * (1 / WIDE));
    open = both(open, lt(x, F(S.mouth)));
    open = both(open, lt(vmin(y, mad(d.y, t1, o.y)), F(S.top)));
    if (any(open)) {
        i8 no = number(i, bank);
        f8 body = house(S.body, no, 1), u = x - (i + .5f) * WIDE;
        f8 face = both(open, lt(y, body + ROOF - vabs(u) * (ROOF / HALF)));
        f8 t = t0, hit = face, slope = F(0), wall = F(0);       // slope: a roof was met; wall: the side of a taller house

        // Over the roof line: on through the row, house by house, until something stands in the way.
        f8 on = but(open, face), dx = sel(lt(vabs(d.x), F(1e-5f)), F(1e-5f), d.x), right = gt(dx, F(0)), way = sel(right, F(1), F(-1));
        for (int n = 0; n < 7 && any(on); n++) {
            f8 mid = (i + .5f) * WIDE, edge = mad(way, F(HALF), mid), te = vmin((edge - o.x) / dx, t1);
            const float k = ROOF / HALF;
            f8 a = body + ROOF - o.y, m = (o.x - mid) * k;
            f8 ta = (a + m) / (d.y - dx * k), tb = (a - m) / (d.y + dx * k);        // the two halves of the roof
            f8 ga = both(both(gt(ta, t), lt(ta, te)), lt(mad(dx, ta, o.x), mid));
            f8 gb = both(both(gt(tb, t), lt(tb, te)), gt(mad(dx, tb, o.x), mid));
            f8 tr = vmin(sel(ga, ta, F(FAR_)), sel(gb, tb, F(FAR_))), roof = both(on, either(ga, gb));
            t = sel(roof, tr, t); hit = either(hit, roof); slope = either(slope, roof); on = but(on, roof);
            on = both(on, lt(te, t1));
            t = sel(on, te, t);
            f8 i2 = i + way;
            i8 no2 = number(i2, bank);
            f8 body2 = house(S.body, no2, 1), beyond = lt(mad(dx, te, o.x), F(S.mouth));
            f8 stop = both(both(on, beyond), lt(mad(d.y, te, o.y), body2));
            i = sel(on, i2, i); body = sel(on, body2, body);
            hit = either(hit, stop); wall = either(wall, stop); on = both(but(on, stop), beyond);
        }

        if (any(hit)) {
            no = number(i, bank);
            v3 p = along(o, d, t);
            f8 ipx = 1.f / vmax(t * (S.pix * (seen_twice ? 4 : 1)), F(.02f)), hot = house(S.hot, no, 1);
            u = p.x - (i + .5f) * WIDE;
            f8 v = p.y, au = vabs(u), eave = body + ROOF - au * (ROOF / HALF);

            // A front, floor by floor.
            f8 k = vfloor(v * (1 / FLOOR)), f = v - k * FLOOR - FLOOR * .54f, q = vabs(au - WALL * .46f);
            f8 e = vmax(q - WALL * .25f, vabs(f) - FLOOR * .27f), high = body - k * FLOOR;
            f8 room = both(gt(high, F(FLOOR * .82f)), lt(v, body));
            f8 glass = keep(room, clamp01(.5f - e * ipx)), bars = 1.f - cover(vmin(q, vabs(f)), .035f, ipx) * .6f;
            f8 attic = vsqrt(u * u + (v - body - ROOF * .36f) * (v - body - ROOF * .36f)) - WALL * .20f;
            glass = vmax(glass * bars, clamp01(.5f - attic * ipx));
            f8 line = vmax(cover((v - eave) * .766f, LINE * .6f, ipx), keep(lt(v, body), cover(au - WALL, LINE * .5f, ipx)));
            line = vmax(line, cover(v - body, LINE * .5f, ipx));
            line = vmax(line, vmax(keep(room, cover(e, LINE * .4f, ipx)), cover(attic, LINE * .4f, ipx)) * .8f);
            f8 h = hash(i * 7.f + sel(gt(u, F(0)), F(1), F(0)) + side * 50.f, k), topmost = lt(high, F(FLOOR * 1.82f));
            v3 lit = pick3(lamp, _mm256_cvttps_epi32(h * 4.999f));
            f8 on2 = sel(topmost, F(1.75f), .55f + .5f * vfract(h * 17.f)) * (1.f + .5f * S.snare);

            // A roof has turf on it, the side of a house only planks.
            f8 blade = .55f + .6f * hash(vfloor(p.x * 5.f), vfloor(p.z * 3.f + p.y * 5.f));
            f8 flat = either(slope, wall);
            glass = but(glass, flat);
            line = sel(slope, vmax(cover(au, .10f, ipx), cover(HALF - au, .10f, ipx)), sel(wall, cover(v - body, LINE * .5f, ipx), line));
            v3 own = pick3((const float (*)[4])S.col, no), paint = own;
            f8 turf = either(slope, but(gt(v, body), wall)), between = but(gt(au, F(WALL + .08f)), flat);
            f8 shade = sel(wall, F(.28f), .62f + .10f * vsin(v * 9.f));
            paint = V(sel(turf, .04f * blade, paint.x * shade), sel(turf, .62f * blade, paint.y * shade), sel(turf, .10f * blade, paint.z * shade));
            paint = sel3(between, V1(.01f, .01f, .03f), paint);
            f8 g = hot * (1.f - line) * (1.f - glass) * (1.f - .80f * S.neon), w = glass * on2 * hot * (1.f - line * .5f), n2 = line * (.38f + .55f * hot);
            v3 tube = mix3(V1(1, .80f, .45f), mul3(V(own.x + .06f, own.y + .04f, own.z + .06f), F(1.9f)), F(S.neon));
            v3 c = V(paint.x * g + lit.x * w + n2 * tube.x, paint.y * g + lit.y * w + n2 * tube.y, paint.z * g + lit.z * w + n2 * tube.z);

            // The same in wire. Which of the two is seen depends on how far the colour has come.
            if (S.front < 200) {
                f8 fx = p.x - S.front_x, fy = p.y - 18.f, way_ = vsqrt(fx * fx + fy * fy) - S.front, painted = clamp01(.5f - way_), glow = bump(way_ * .7f) * (1.5f * S.edge);
                f8 l2 = line * 1.15f + glass * (.36f + .50f * on2 * hot) + sel(flat, F(.02f), F(.012f));
                c = mix3(V(l2 * .05f, l2, l2 * .64f), c, painted);
                c = V(c.x + glow, c.y + glow * .35f, c.z + glow * .75f);
            }
            if (!seen_twice && S.dots > 0) {
                v3 s = dots(p);
                c = add3(c, mul3(s, F(.5f - .15f * S.neon)));
            }
            v3 r = sub3(p, V1(S.ball[0], S.ball[1], S.ball[2]));
            f8 wave = bump((vsqrt(dot3(r, r)) - S.ring) * .45f) * S.ring_on, fog = 1.f / (1.f + t * t * (.0004f + .0010f * S.neon));
            c = mul3(c, (1.f + wave * 1.8f) * fog);
            l.c = sel3(hit, c, l.c);
            l.t = sel(hit, t, l.t);
            l.m = sel(hit, sel(turf, F(M_ROOF), sel(gt(glass, F(.5f)), F(M_LAMP), F(M_WALL))), l.m);
        }
    }
    return l;
}

// Rings of light to fly through, on top of what is there. The ball lights them as it passes.
ONCE v3 rings(v3 c, v3 o, v3 d, f8 before) {
    if (S.gates <= 0) return c;
    f8 inv = 1.f / vmax(d.x, F(1e-4f));
    int n = (int)floor1(S.eye[0] / STEP) + 1;
    for (int i = 0; i < 5; i++, n++) {
        float at = n * STEP, r = GATE, y = GATE_Y;
        if (at > S.mouth - 6) at = S.mouth, r = TUBE - .2f, y = TUBE_Y, i = 9;        // the last one is the mouth of the tunnel
        float on = S.gates * (.35f + 1.5f * smooth1(-14, 2, S.ball[0] - at) * (.7f + .5f * S.push));
        f8 t = (at - o.x) * inv, b = mad(d.y, t, o.y) - y, a = mad(d.z, t, o.z), e = vsqrt(a * a + b * b) - r;
        f8 ipx = 1.f / vmax(t * S.pix, F(.02f)), g = cover(e, .22f, ipx) + .30f * bump(e * 1.6f);
        g = keep(both(both(gt(t, F(.3f)), lt(t, before)), gt(d.x, F(1e-3f))), g) * on;
        const float *k = neon[gate_hue[n & 3]];
        c = V(c.x + g * k[0], c.y + g * k[1], c.z + g * k[2]);
    }
    return c;
}

// Inside the tunnel: from the middle outwards to the wall. The middle bends, so the way is walked in a few long steps.
VEC Light tunnel(v3 o, v3 d, f8 t) {
    const float R = TUBE * (1 - .04f * S.push);
    f8 across = vmax(d.y * d.y + d.z * d.z, F(1e-5f)), y = F(0), z = F(0), x = F(0);
    for (int n = 0; n < 9; n++) {
        x = mad(d.x, t, o.x) - S.mouth;
        f8 sy = vsin(vmax(x, F(0)) * .0131f), sz = vsin(vmax(x, F(0)) * .0093f);
        y = mad(d.y, t, o.y) - TUBE_Y - 9.f * sy * sy; z = mad(d.z, t, o.z) - 17.f * sz * sz;
        f8 b = d.y * y + d.z * z, c = y * y + z * z - R * R;
        f8 s = (vsqrt(b * b - across * c) - b) / across;        // as if it went on straight from here
        t = t + vmin(vmax(s, F(-6)), F(9.f + n * 5));
    }
    x = mad(d.x, t, o.x);
    // A cage of neon: 12 bars along the tunnel and a hoop every seven metres, with rounded holes between them.
    f8 a = (vatan2(y, z) * (6 / PI) + S.hue * .8f + (x - S.eye[0]) * S.twist), h = x * (1 / 7.f), i = vfloor(a), j = vfloor(h);
    f8 u = vabs(a - i - .5f) * (R * PI / 6), v = vabs(h - j - .5f) * 7.f;
    f8 qu = vmax(u - .72f, F(0)), qv = vmax(v - 1.55f, F(0)), e = vsqrt(qu * qu + qv * qv) - .85f;       // below 0: a hole
    f8 px = t * S.pix, g = clamp01(e / vmax(px * (1.f + t * .10f), F(.03f)) + .5f);
    f8 core = vmax(cover(R * PI / 12 - u, .24f, 1.f / px), cover(3.5f - v, .30f, .7f / px));    // the bright middle of the bars
    f8 wave = bump((x - S.pulse) * .20f) * (.4f + .8f * S.push), dark = vexp(t * -.020f) * (S.tube_on * (1.f + .4f * wave));      // on every beat a hoop of light runs ahead
    f8 hue = vfract(j * .045f - S.hue * .4f) * 8.f, n = vfloor(hue), f = hue - n;
    i8 c0 = _mm256_cvttps_epi32(n);
    v3 c = mix3(pick3(neon, c0), pick3(neon, _mm256_add_epi32(c0, I(1))), f * f * (3.f - 2.f * f));
    c = sel3(lt(x - S.eye[0], F(S.tube_wire * 130 - 10)), V1(.05f, 1, .64f), c);              // the green comes from behind, hoop by hoop
    f8 k = (g * .48f + core * 1.45f + (1.f - g) * keep(gt(hash(i, j), F(.5f)), F(.07f))) * dark;
    return (Light){ mul3(c, k), t, F(M_WIRE) };
}

// ------------------------------------------------------------------------------------------------ all rows of samples
static void rows(const Beat *q, Field *fd, int y0, int y1) {
    (void)q;
    const int len = row_len(fd);
    const float sx = 2 * S.half_w / fd->w, sy = 2 * S.half_h / fd->h;
    const v3 o = V1(S.eye[0], S.eye[1], S.eye[2]);
    for (int y = y0; y < y1; y++) for (int x = 0; x < fd->w; x += 8) {
        f8 col = steps8(x, 1), a = (col + .5f) * sx - S.half_w, b = F(S.half_h - (y + .5f) * sy);
        v3 d = unit3(V(S.ahead[0] + a * S.right[0] + b * S.up[0], S.ahead[1] + a * S.right[1] + b * S.up[1], S.ahead[2] + a * S.right[2] + b * S.up[2]));

        // Does it go into the tunnel, or have we come in already?
        f8 tm = vmax((S.mouth - o.x) / vmax(d.x, F(1e-4f)), F(0)), my = mad(d.y, tm, o.y) - TUBE_Y, mz = mad(d.z, tm, o.z);
        int in = S.eye[0] >= S.mouth;
        f8 deep = in ? lt(F(0), F(1)) : both(gt(d.x, F(1e-3f)), lt(my * my + mz * mz, F(TUBE * TUBE)));
        if (S.gates <= 0) deep = F(0);

        Light l;
        if (in) l = (Light){ V1(0, 0, 0), F(FAR_), F(0) };
        else {
            f8 tw = sel(lt(d.y, F(-1e-4f)), -o.y / vmin(d.y, F(-1e-4f)), F(FAR_)), xw = mad(d.x, tw, o.x);
            tw = sel(lt(xw, F(S.mouth)), tw, F(FAR_));
            l = meet(o, d, col, F(y), 0);
            f8 dry = lt(l.t, tw);
            // The end of the row: a dark wall with the mouth of the tunnel in it.
            f8 end = both(both(lt(tm, vmin(l.t, tw)), gt(d.x, F(1e-3f))), F(S.gates > 0 ? -1.f : 0.f));
            end = both(end, lt(tm, F(FAR_)));

            f8 wet = but(lt(tw, F(FAR_)), dry);
            if (any(wet)) {                                     // the water: the same once more from below, trembling
                v3 p = along(o, d, tw);
                f8 calm = 1.f / (1.f + tw * .02f);
                f8 rx = vsin(p.x * 1.1f + p.z * .6f + S.t * 2.1f) + vsin(p.x * 2.3f - p.z * 1.9f - S.t * 1.3f) * .6f;
                f8 rz = vsin(p.z * 1.7f + S.t * 1.6f + rx * .7f) + vsin(p.x * .9f + p.z * 3.1f + S.t * 2.7f) * .5f;
                f8 tilt = vabs(d.y) * calm * .085f + .004f;
                v3 up = V(d.x + rx * tilt * .6f, -d.y, d.z + rz * tilt);
                Light m = meet(V(p.x, F(.02f), p.z), up, col, F(y), 1);
                // The mirror ball in the water, as a soft light.
                v3 to = V(S.ball[0] - p.x, S.ball[1] - p.y, S.ball[2] - p.z);
                f8 al = dot3(to, up) * inv_sqrt(dot3(up, up)), off = vsqrt(dot3(to, to) - al * al), glow = keep(both(gt(al, F(0)), lt(off, F(S.r))), F(1));
                m.c = mix3(m.c, S.paint > .5f ? V1(.55f, .35f, .85f) : V1(.05f, .9f, .6f), glow * keep(lt(al, m.t), F(.8f)));
                m.c = rings(m.c, p, up, m.t);
                f8 dim = (.22f + .38f * (1.f - vabs(d.y))) * (.80f + .28f * rz * calm);
                v3 c = mul3(m.c, vmax(dim, F(.05f)));
                if (S.dots > 0) { v3 s = dots(p); f8 k = .55f + .25f * rz; c = add3(c, mul3(s, k)); }
                if (S.paint < 1) {
                    f8 ipx = 1.f / vmax(tw * S.pix, F(.02f)), fx = p.x * .2f, fz = p.z * .25f;
                    f8 g = vmax(cover((fx - vround(fx)) * 5.f, .05f, ipx), cover((fz - vround(fz)) * 4.f, .05f, ipx * vabs(d.y))) * ((1 - S.paint) * .5f * S.ring_on + .06f * (1 - S.paint));
                    c = V(c.x + g * .05f, c.y + g, c.z + g * .64f);
                }
                v3 r = sub3(p, V1(S.ball[0], S.ball[1], S.ball[2]));
                f8 wave = bump((vsqrt(dot3(r, r)) - S.ring) * .45f) * S.ring_on;
                c = mul3(c, 1.f + wave * 1.6f);
                l.c = sel3(wet, V(c.x + .004f * S.paint, c.y, c.z + .016f * S.paint), l.c);
                l.t = sel(wet, tw, l.t); l.m = sel(wet, F(M_WATER), l.m);
            }
            l.c = sel3(end, V1(0, 0, 0), l.c); l.t = sel(end, tm, l.t);
            deep = both(deep, end);
        }
        if (any(deep)) {
            Light m = tunnel(o, d, tm);
            l.c = sel3(deep, m.c, l.c); l.t = sel(deep, m.t, l.t); l.m = sel(deep, m.m, l.m);
        }
        l.c = rings(l.c, o, d, l.t);

        // The ball, in front of everything it hides.
        v3 to = V(S.ball[0] - o.x, S.ball[1] - o.y, S.ball[2] - o.z);
        f8 al = dot3(to, d), h2 = S.r * S.r - (dot3(to, to) - al * al), on = both(gt(h2, F(0)), lt(al - S.r, l.t));
        if (any(on)) {
            f8 h = vsqrt(h2), ipx = 1.f / (al * S.pix);
            v3 p = mul3(sub3(mul3(d, al - h), to), F(1 / S.r));
            v3 c = V1(0, 0, 0);
            float glass = S.paint * (1 - S.tube_wire);
            if (glass > 0) c = mul3(mirror_ball(p, d), F(glass));
            if (glass < 1) {
                f8 g = wire_ball(p, ipx) * 1.35f + wire_ball(mul3(sub3(mul3(d, al + h), to), F(1 / S.r)), ipx) * .5f;
                g = (g + .05f * smooth1(2, 6, S.drawn)) * ((1 - glass) * (1 + .5f * S.push));
                c = V(c.x + g * .06f, c.y + g, c.z + g * .66f);
            }
            l.c = sel3(on, c, l.c); l.t = sel(on, al - h, l.t); l.m = sel(on, F(glass > .5f ? M_MIRROR : M_WIRE), l.m);
        }

        f8 some = gt(l.c.x + l.c.y + l.c.z, F(.012f));
        long i = (long)y * len + x;
        l.c = mul3(l.c, F(1.3f));                               // exposure
        _mm256_store_ps(fd->r + i, l.c.x); _mm256_store_ps(fd->g + i, l.c.y); _mm256_store_ps(fd->b + i, l.c.z);
        _mm256_store_ps(fd->z + i, keep(both(lt(l.t, F(FAR_)), some), l.t));
        _mm256_store_ps(fd->m + i, l.m);
    }
}

const Scene scene_trip = { "trip", BARS, 0, frame, rows };
