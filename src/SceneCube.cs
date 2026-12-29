// SceneCube.cs - a cube of loose pieces in a dark room of wire: taken apart, wound up and solved, all of it by the drums.
// scene_cube.c of the C version.
//
//   bar  0        the pieces whirl loose in the dark; every drum pulls them closer
//   bar  4  (2)   they click together. Every kick and snare snaps one layer round, and the snare bursts the cube a little
//   bar 12  (4)   its layers spin against each other; in the last bar it is wound up to nothing
//   bar 16  (8)   it is back, and turns as a whole while the layers go on
//   bar 22 (14)   it flies apart and gathers again, and the room changes its colour
//   bar 25 (17)   every drum sets one layer right, the last ones as fast as they can
//   bar 30        every side has one colour. It opens once more, shuts at 31, and stands
//
// It comes back with the drop of the music. That is looked for at bar 16 and at bar 8 of the scene (the numbers in brackets).
//
// The song decides what cube it is: 2, 3 or 4 pieces along an edge, cut in the middle or not, straight, round or with points, how large the
// plates are and what is left in them, whether it stands level or on a corner. The act decides how it moves and where it is seen from.
// Only the pieces are worked out here; light, shadows, room and mirror are those of the stage.
using System.Runtime.CompilerServices;
using static Demo;

[SkipLocalsInit]
static unsafe class SceneCube
{
    public const int BARS = 32;
    const int MOST = 64, HITS = 400;

    // Turns, one letter each: axis * 6 + layer * 2 + direction. The second list is read backwards: its first turn is the one that solves the cube.
    // If the layer named here would be hidden at that moment, code() takes the one in front of it.
    const int MIX = 20, SOLVE = 17;
    static byte* mix { [MethodImpl(INLINE)] get => Text("mboaiflrblegeidldngr"u8); }
    static byte* solve { [MethodImpl(INLINE)] get => Text("jbmlokmfinckaiahq"u8); }

    // P: where a piece is, M: how it is turned, H: where it belongs. unit: one piece and its gap. off: how far the cube is beside the middle of its cuts.
    // edge, N: pieces along an edge, and in all; row: where in the lists of turns it begins
    struct State { public float tick, inside, size, unit, off; public int @is, edge, N, row; public fixed float K[WAYS], glow[MOST], P[3 * MOST], M[9 * MOST], H[3 * MOST]; }
    static State state;
    static State* S => at(ref state);

    // ------------------------------------------------------------------------------------------------ what belongs to the song
    // From, to, and what it is in the own track, in hundredths. The first five are heard, in the order of Demo.cs; those up to CORNER are luck of
    // the song: what the cube is; the rest is luck of the act: what it does.
    const int THICK = 0, MORE = 1, CUT = 2, WIDER = 3, CURVED = 4, MANY = 5, UNEVEN = 6, ROUND = 7, FACE = 8, PLATE = 9, HOLE = 10, WIRES = 11, FIELD = 12, CORNER = 13,
        LEAN = 14, SIDE = 15, PACE = 16, PITCH = 17, LENS = 18, ROW = 19, TWIST = 20, TALL = 21, LINE = 22, TURNS = 23, WAVES = 24, WAVE = 25, WAYS = 26;
    static void own_cube()
    {
        State* s = S;
        float* K = s->K;
        if (s->@is == made) return;
        s->@is = made;
        wishes(K, Table<sbyte>([
            19, -19, 0,  -20, 59, 0,  -10, 17, 0,  -8, 20, 0,  -10, 40, 0,
            -60, 120, 0,                                        // pieces along an edge: 2, 3, 4
            -45, 28, 0,  -50, 50, 0,                            // how far from the middle it is cut; 1: a ball, below 0: with points
            100, 100, 100,  76, 93, 83,  -60, 50, 0,            // black, plate, hole
            0, 99, 0,  50, 127, 100,                            // the room
            62, 127, 0,                                         // 1 and more: it stands on a corner
            5, 95, 35,  -127, 127, 100,  -99, 99, 0,  12, 69, 34,  80, 125, 100,
            0, 127, 0,                                          // which layers turn, and which sides are seen at the end
            0, 99, 0,  -4, 6, 0,                                // winding it up
            -60, 99, 0,  36, 50, 0,  35, 80, 0,  0, 85, 0]),    // above 0: the loose ones are on one line, a screw to a snake
            WAYS, .01f, MANY, OWN_LUCK + 64 - MANY, LEAN, OWN_ACT + 64 - LEAN);
        int e = s->edge = whole(3 + K[MANY] + K[MORE] + K[THICK]);
        s->N = e * e * e; s->unit = 3f / e;
        for (int i = 0; i < s->N; i++) for (int k = 3, j = i; k-- > 0; j /= e) s->H[3 * i + k] = (j % e + .5f) * s->unit - 1.5f;
        s->row = whole(K[ROW] * 47);
        s->off = max1(0, K[UNEVEN] + K[CUT]) * s->unit;
    }

    // ------------------------------------------------------------------------------------------------ the drums
    // The whole scene is worked out from the time alone, so the drums are looked up in the music and kept: when, how hard, which,
    // and which of them turn a layer. music_at() is asked in steps of 5 ms, a few steps ahead with every picture.
    struct Heard
    {
        public double start; public int @is; public float drop, length, speed, kick, snare, burst, at; public int steps, n, turns, second;
        public fixed float bar[HITS], force[HITS], turn[HITS]; public fixed bool bursts[HITS]; public fixed float near[3 * HITS];
    }
    static Heard heard;
    static Heard* D => at(ref heard);
    const double STEP = .005;
    static float JOIN => D->drop / 4;                           // here they click together
    static float SPIN => D->drop - 4;                           // the layers spin
    static float APART => D->drop + 6;                          // it flies apart

    static float rises(float b)                                 // how much more bass there is from this bar on
    {
        Beat q;
        float sum = 0;
        for (int i = -16; i < 16; i++) { music_at(D->start + (b + (i + .5f) / 8) / D->speed, &q); sum += i < 0 ? -q.low : q.low; }
        return sum / 16;
    }

    [MethodImpl(INLINE)] static void hit_at(float b, float force, bool snare)        // a snare bursts the cube, but not again at once
    {
        Heard* d = D;
        bool bursts = snare && b - d->burst > .2f;
        if (bursts) d->burst = b;
        if (d->n < HITS) { d->bar[d->n] = b; d->force[d->n] = force; d->bursts[d->n++] = bursts; }
    }
    static void turn_at(float b)
    {
        Heard* d = D;
        int n = d->turns;
        bool first = b > JOIN + .2f && b < SPIN - .15f, second = (b > d->drop + .2f && b < APART - .2f) || (b > APART + 3.1f && b < 29.9f);
        // Two may follow each other quickly, but not three: nobody could see that. Only at the very end there are more.
        if (n > 0 && b - d->turn[n - 1] < .11f) return;
        if (n > 1 && b - d->turn[n - 2] < .35f && b < 28.9f) return;
        if (!(first || second) || n == HITS) return;
        Pad pad; float* R = (float*)&pad, a = R + 9;
        looks(b, a); stands(b, R);
        for (int i = 0; i < 3; i++) d->near[3 * n + i] = -a[0] * R[i] - a[1] * R[3 + i] - a[2] * R[6 + i];      // which end of this axis looks at the eye
        d->turn[d->turns++] = b;
        if (first) d->second = d->turns;
    }
    static void listen(Beat* q, float b)
    {
        Heard* d = D;
        Beat x, y;
        double other = q->t > 5 ? q->t - 4 : q->t + 4;          // how fast the bars go by
        music_at(q->t, &x); music_at(other, &y);
        float speed = (x.bar - y.bar) / (float)(q->t - other), length = music_length();
        if (speed < .1f || speed > 2) speed = .725f;
        speed *= act_pace;
        double start = q->t - b / speed, off = start - d->start;
        if (d->@is != made || off > .05 || off < -.05 || length != d->length)
        {
            d->@is = made; d->start = start; d->speed = speed; d->length = length;
            d->kick = d->snare = 0; d->burst = d->at = -1; d->n = d->turns = d->second = 0;
            d->steps = (int)(start / STEP);                     // always the same moments of the music, wherever somebody jumps in
            float early = rises(8);
            d->drop = early > .25f && early > rises(16) + .1f ? 8 : 16;
        }
        float to = b > d->drop - 1 ? BARS : b + .02f;           // how many turns there will be has to be known at the drop
        for (int extra = 32; extra > 0 || (d->steps * STEP - d->start) * d->speed < to; extra--)
        {
            int n = d->n;
            float at = (float)(d->steps * STEP - d->start) * d->speed, last = n > 0 ? d->bar[n - 1] : 0;
            if (at >= BARS) return;
            music_at(d->steps++ * STEP, &x);
            bool k = x.kick > .25f && x.kick > d->kick + .1f, s = x.snare > .25f && x.snare > d->snare + .1f;
            d->kick = x.kick; d->snare = x.snare;
            float force = max1(x.kick, x.snare);
            if (n > 0 && at - last < .11f)                      // still the same one, or one of a roll: only a much harder one counts, or a snare after a kick
            {
                float* old = &d->force[n - 1];
                if (at - last < .02f && (k || s))
                {
                    *old = max1(*old, force);
                    if (s && at - d->burst > .2f) { d->bursts[n - 1] = true; d->burst = at; }
                    k = s = false;
                }
                if (force < *old + (s && !d->bursts[n - 1] ? 0 : .25f)) k = s = false;
            }
            // No drums: slowly on, at every half bar (looked for a moment later, a real one may come). And the quick end.
            float half = floor1(at * 2 - .02f) / 2, part = at < 29 ? 4 : 8, grid = at < 28 ? 0 : floor1(at * part) / part, before = d->at;
            d->at = at;
            if (!k && !s && half > before - .01f && half - last > .44f) { hit_at(half, .6f, false); turn_at(half); }
            if (k || s) hit_at(at, force, s);
            if (grid > before && at < 29.8f) turn_at(grid);
            if ((k || s) && at < 29) turn_at(at);
        }
    }

    // How often it has happened by now, every time with an ease of `took` bars; how much of the last one still rings.
    static float rings(float b, int which, float fall)          // 0 kicks, 1 what bursts the cube, 2 all
    {
        Heard* d = D;
        for (int i = d->n; i-- > 0;) if (d->bar[i] <= b && (which == 2 || d->bursts[i] == (which == 1))) return d->force[i] * exp1((d->bar[i] - b) * fall);
        return 0;
    }
    static float gone(float b, float after)                     // how far the drums between two bars have pulled
    {
        Heard* d = D;
        float sum = 0;
        for (int i = 0; i < d->n && d->bar[i] <= b; i++) if (d->bar[i] > after) sum += ease1((b - d->bar[i]) / .16f) * d->force[i];
        return .13f * -sum;
    }

    // ------------------------------------------------------------------------------------------------ the pieces
    static void turn(float* R, float* M)                        // M = R M
    {
        Pad pad; float* t = (float*)&pad;
        for (int i = 0; i < 9; i++) t[i] = M[i];
        mul33(M, R, t);
    }
    [MethodImpl(ONCE)] static void turn_by(float* R, int i)                        // a piece and the place where it is
    {
        State* s = S;
        float* P = s->P + 3 * i;
        float x = P[0], y = P[1], z = P[2];
        for (int k = 0; k < 9; k += 3) *P++ = R[k] * x + R[k + 1] * y + R[k + 2] * z;
        turn(R, s->M + 9 * i);
    }
    static int lies(int i, int axis) => whole((S->P[3 * i + axis] + 1.5f) / S->unit);       // the layer it is in now
    // One layer round by part * 90 degrees. Of four layers the first two go together, or it would be too little to see.
    static void layer(int code, float part, float glow)
    {
        State* s = S;
        Pad pad = default; float* R = (float*)&pad, v = R + 9;
        int axis = code / 6, last = s->edge - 1, no = code / 2 % 3 * last / 2;
        v[axis] = 1;
        turn3(R, v[0], v[1], v[2], part * ((code & 1) != 0 ? PI / 2 : -PI / 2));
        for (int i = 0; i < s->N; i++) if (lies(i, axis) * 2 / last == no * 2 / last) { turn_by(R, i); s->glow[i] = glow; }
    }
    static int code(int n)                                      // of turn number n
    {
        Heard* d = D;
        byte* list = mix;
        int at = n, many = MIX, row = S->row;
        if (n >= d->second) { list = solve; at = d->turns - 1 - n; many = SOLVE; }
        int c = (list[(at + row) % many] - 'a' + 6 * row) % 18, layer = c / 2 % 3 - 1;
        float near = d->near[3 * n + c / 6];
        if (layer == 0) return c + 2 * whole(near * (1 / .7f)); // the middle one, hidden behind the first: the first
        return layer * near < -.2f ? c - layer * 4 : c;         // it would be at the back: the opposite one
    }
    [MethodImpl(INLINE)] static void turned(float b)                                 // every turn up to now
    {
        State* s = S;
        Heard* d = D;
        for (int i = 0; i < 3 * MOST; i++) s->P[i] = s->H[i];
        for (int i = 0; i < 9 * MOST; i++) s->M[i] = i % 9 % 4 == 0 ? 1 : 0;
        for (int i = 0; i < MOST; i++) s->glow[i] = 0;
        bool early = b < d->drop;
        int from = early ? 0 : d->second, to = early ? d->second : d->turns, n = from;
        while (n < to && d->turn[n] <= b) n++;                  // n: the next one
        if (n > from) n--; else if (early) return;
        if (early) for (int i = 0; i < n; i++) layer(code(i), 1, 0);
        else for (int i = to; i-- > n;) layer(code(i) ^ 1, 1, 0);       // backwards from the solved cube
        float t = n < to ? b - d->turn[n] : -1;
        if (t >= 0) layer(code(n), over1(t / .115f, 1.4f), .55f * exp1(-9 * t) / s->unit);
    }

    static void tumble(int i, float a)                          // a piece turns about its own middle, every one about another axis
    {
        Pad pad; float* R = (float*)&pad;
        turn3(R, hash1(i, 3) - .5f, hash1(i, 4) - .5f, hash1(i, 5) - .49f, a);
        turn(R, S->M + 9 * i);
    }

    // Loose: each on its own way round the middle, or all on one line that winds round it, a screw or a snake or something between.
    // g = 1: all the way out there, 0: in its place. `home`: when they will be back there, so that nobody has to go round once too often.
    // solid: whoever comes too close is pushed away, 1 fully, 0 not at all.
    static void whirl(float g, float t, float home, float wide, float solid)
    {
        if (g <= 0) return;
        State* s = S;
        Room most; float* luck = (float*)&most, d = luck + MOST, K = s->K, all = s->P;
        int N = s->N;
        float thin = K[LINE] > 0 ? 1 - .3f * g : 1;
        for (int i = 0; i < N; i++)
        {
            float* P = all + 3 * i;
            float r = 2.1f + 1.9f * hash1(i, 1), pace = (1.9f - .35f * r) * 1.7f, high = ((luck[i] = hash1(i, 2)) - .5f) * 4.6f;
            float a = i * 2.39996f + pace * home, spin = g * (hash1(i, 6) * TAU + t * (1.5f + 3 * hash1(i, 7)));
            if (thin < 1)
            {
                float x = (2 * i + 1f) / N - 1;
                pace = 1.6f; a = s->edge * s->edge * K[TURNS] * x + pace * home; spin = 0;
                float q = (a + pace * (t - home)) * K[WAVES] * 3;
                r = 2.7f - x * x + .5f * K[WAVE] * cos1(q);
                high = mix1(2.7f * x, 1.4f * sin1(q), K[WAVE]);
            }
            float r0 = sqrt1(P[0] * P[0] + P[2] * P[2]), a0 = r0 > 1e-4f ? atan1(P[0], P[2]) : 0;       // in the middle there is no side, only what rounding left
            a += pace * (t - home) - floor1((a - a0) / TAU + .5f) * TAU;
            r = mix1(r0, r * wide, g); a = mix1(a0, a, g);
            P[0] = r * sin1(a); P[1] = mix1(P[1], high * wide, g); P[2] = r * cos1(a);
            tumble(i, spin);
        }
        // Tumbling they need more room than in the whole cube. Two that would meet pass one over the other (lift).
        s->size *= thin;
        float room = s->unit * (1 + .6f * solid) * thin * thin, lift = .2f * solid;
        for (int n = 0; n < 6 * N; n++) for (int i = n % N, j = 0; j < i; j++)
            {
                float* P = all + 3 * i, Q = all + 3 * j;
                d[0] = P[0] - Q[0]; d[1] = P[1] - Q[1] + (luck[i] > luck[j] ? lift : -lift); d[2] = P[2] - Q[2];
                float l = d[0] * d[0] + d[1] * d[1] + d[2] * d[2];
                if (l >= room * room - .15f) continue;
                l = .3f * solid * (room / sqrt1(l + .15f) - 1);
                for (int k = 0; k < 3; k++) { P[k] += d[k] * l; Q[k] -= d[k] * l; }
            }
    }

    static float ramp(float b, float from, float to)            // the way somebody has gone who speeds up from 0 to 1 between two bars
    {
        float t = lin1(b, from, to);
        return (to - from) * (t * t * t - t * t * t * t / 2) + max1(0, b - to);
    }

    static void stands(float b, float* R)                       // how the cube stands: level or on a corner, and turned as a whole
    {
        Pad pad; float* A = (float*)&pad, K = S->K;
        float a = 0, lean = .3f, side = .15f;
        if (b >= D->drop) { a = 1.023f * (b - 16) + 2.6f * ramp(b, 29.85f, 30.15f) - 3.623f * ramp(b, 30.9f, 31.6f); lean = K[LEAN]; side = .1f; }
        else if (b > JOIN && b < SPIN) a = .35f * sin1((b - JOIN) * PI / 2);
        turn3(R, -1, 0, 1, whole(K[CORNER]) * .9553f);
        turn3(A, lean, 1, side, K[PACE] < 0 ? -a : a);
        turn(A, R);
    }

    [MethodImpl(INLINE)] static void move(float b)
    {
        State* s = S;
        float join = JOIN, spin = SPIN, drop = D->drop, apart = APART;
        float* K = s->K;
        int N = s->N;
        Pad pad; float* R = (float*)&pad;
        float e = 0, all = 0;                                   // e: opened this far; all: own light of all of them
        turned(b);
        s->size = 1; s->inside = .1f; s->tick = rings(b, 2, 8);
        if (b < join)
        {
            float g = (.25f + .75f * exp1(gone(b, -9))) * (1 - .24f / join * b), shut = 1 - smooth1(join - .4f, join - .01f, b);
            whirl(g * shut * sqrt1(shut), b - 2, join - 2, 1 + 1.5f * (1 - ease1(b * .8f)), shut);
            s->inside = .85f * (1 - smooth1(join - .4f, join, b));
            all = .25f * s->tick;
        }
        else if (b < spin)
        {
            s->inside = 0;
            e = (.26f + K[WIDER]) * rings(b, 1, 6.5f) + .10f * rings(b, 0, 9);
        }
        else if (b < drop)
        {
            float u = b - spin, x = u * 4, no = min1(floor1(x), 12), wound = max1(0, u - 3);
            e = 1 - min1(1, wound / .75f); e = 1 - e * e;
            x -= no;                                            // on every beat they jump a little further apart
            float beats = no + ease1(x / .48f), beat = no < 12 ? exp1(-1.75f * x) : 0;
            float wide = 1 + ((.045f - .5f * K[TALL]) * beats + .26f * beat) * (1 - e), lift = 1 + (.085f + K[TALL]) * beats * (1 - e), left = 1 - smooth1(3.70f, 3.97f, u);
            for (int i = 0; i < N; i++)
            {
                float* P = s->P + 3 * i;
                float w = (.9f * u + .75f * u * u + 9 * wound * wound) * (TAU * .16f);
                turn3(R, 0, 1, 0, w * (((lies(i, 1) & 1) != 0 ? -1 : 1) + K[TWIST] * P[1]));
                for (int k = 0; k < 3; k++) P[k] *= (k == 1 ? lift : wide) * ((1 - .55f * e) * left);
                turn_by(R, i);
                if (e > 0) tumble(i, e * 7 * (1 + hash1(i, 7)));
            }
            s->size *= (1 - .45f * e) * max1(left, .01f);
            s->inside = .75f * smooth1(0, 1, u);
            s->tick = max1(s->tick, beat);
            all = .30f * beat + .8f * e;
            e = 0;
        }
        else
        {
            float u = b - apart;
            if (u >= 0 && u < 3)
            {
                float g = ease1(u / .6f) * (.45f + .55f * exp1(gone(b, apart + .5f))), shut = 1 - smooth1(2.55f, 2.98f, u);
                whirl(g * shut * sqrt1(shut), u, 2.2f, 1.1f, shut * ease1(u / .6f));
                s->inside = .1f + .75f * smooth1(0, .2f, u) * (1 - smooth1(2.6f, 3, u));
                all = .2f * s->tick;
            }
            else if (b < 30) e = (.24f + K[WIDER]) * rings(b, 1, 6.5f) + .08f * rings(b, 0, 9);
            else
            {
                all = .10f + .5f * exp1(-3 * (b < 31 ? b - 30 : b - 31));
                s->inside = .8f;
                if (b > 30.7f && b < 31) e = 1.1f * pow1(sin1(PI * (b - 30.7f) / .3f), .8f);
            }
            float pop = max1(over1((b - drop) / .14f, 1.6f), .01f);
            s->size *= pop;
            e = (1 + e) * pop - 1;
        }
        stands(b, R);
        for (int i = 0; i < N; i++)
        {
            for (int k = 0; k < 3; k++) s->P[3 * i + k] = s->P[3 * i + k] * (1 + e) - s->off * s->size;
            turn_by(R, i);
            s->glow[i] += all;
        }
    }

    // ------------------------------------------------------------------------------------------------ once per picture
    static float yaw_at(float b, float from) { State* s = S; return from + s->row * (s->K[CORNER] < 1 ? PI / 2 : TAU / 3) + .272f * s->K[SIDE] * (b - BARS); }
    static void looks(float b, float* ahead)
    {
        float yaw = yaw_at(b, .785f), pitch = S->K[PITCH] + .16f * sin1((b - 2) * .7f), c = -cos1(pitch);
        ahead[0] = sin1(yaw) * c; ahead[1] = -sin1(pitch); ahead[2] = cos1(yaw) * c;
    }

    // One piece: on each side a black face, on it a plate, and on that, if the song has it so, a black one again. M: how it is turned, P: where it is.
    // back: how far it is moved back from its place in the cube; the same as size: it is alone, 0: P is the middle of the whole cube.
    // The sides that show on the whole cube have their full colour, the others `within` of it.
    // The cuts lie where the layers turn. The outer sides may be out of the middle (off), and all of it drawn in towards a ball or out into points:
    // that depends on the distance from the middle alone, so every layer stays free to turn.
    public static void cube_piece(int i, float* P, float* M, float size, float back, float within, float glow)
    {
        own_cube();
        State* S_ = S;
        if (i >= S_->N && back < 0) return;                     // of the whole cube every piece once
        float* K = S_->K, H = S_->H + i % S_->N * 3;
        float unit = S_->unit;
        Pad pad; float* v = (float*)&pad, q = v + 12, a = q + 3, e = a + 3, n = e + 3, rgb = n + 3;
        for (int s = 0; s < 6; s++) for (int t = 0; t < (K[HOLE] > .15f ? 3 : 2); t++)
            {
                float way = (s & 1) != 0 ? -1 : 1;
                bool outer = H[s / 2] * way > .5f;
                if (!outer && S_->edge > 3 && t > (within > .1f ? 1 : 0)) break;        // of 64 pieces no more than can be seen, for the time it takes
                for (int c = 0; c < 4; c++)
                {
                    float l = 0;
                    for (int j = 0; j < 3; j++)                 // j = 0: outwards, 1 and 2: along the side
                    {
                        int k = (s / 2 + j) % 3;
                        float x = j != 0 ? (c + 2 - j & 2) != 0 ? -K[FACE + t] : K[FACE + t] : way + .03f * t * way;
                        x = H[k] + x * .48f * unit;
                        x += S_->off * max1(0, (max1(x, -x) - 1.5f) / unit + 1);
                        q[k] = x; l += x * x;
                    }
                    l = 1 + (K[ROUND] + K[CURVED]) * (1.95f / sqrt1(max1(2.25f, l)) - 1);
                    for (int k = 0; k < 3; k++) q[k] = q[k] * l * size - H[k] * back;
                    mul3v(v + 3 * c, M, q);
                    for (int k = 0; k < 3; k++) v[3 * c + k] += P[k];
                }
                for (int k = 0; k < 3; k++)
                {
                    a[k] = (v[k] - v[6 + k]) * way; e[k] = v[3 + k] - v[9 + k];
                    rgb[k] = (t & 1) != 0 ? SIDES[3 * s + k] * (outer ? 1 : within) : .035f;
                }
                cross1(n, a, e);
                stage_face(v, v + 3, v + 6, v + 9, n, rgb, (t & 1) != 0 ? glow : 0);
            }
    }

    public static void frame(Beat* q, int cols, int rows, float aspect)
    {
        State* s = S;
        float* K = s->K;
        float b = q->k * BARS;
        own_cube();
        listen(q, b);
        move(b);
        stage_begin(cols, rows, aspect);
        for (int i = 0; i < s->N; i++) cube_piece(i, s->P + 3 * i, s->M + 9 * i, s->size, s->size, s->inside, s->glow[i]);

        bool wide = aspect > 1;
        float u = b - D->drop, away = (9.6f - 2.75f * smooth1(0, JOIN, b) + 1.55f * smooth1(-4, -1.5f, u) - 2.0f * smooth1(-1, -.2f, u)
            + .45f * smooth1(0, 1, u) + 1.7f * smooth1(5.9f, 6.6f, u) - 1.7f * smooth1(7.5f, 9, u) - (wide ? 0 : .45f * smooth1(31, 31.8f, b))) / K[LENS];
        float yaw = yaw_at(b, .385f), dark = u < 0 ? 1 - .75f * smooth1(-.4f, -.05f, u) : 1;
        Pad pad; float* ahead = (float*)&pad, to = ahead + 3, eye = ahead + 6, wires = tint + whole(K[WIRES] * 3) * 3;      // ICE and GOLD, or two after them
        looks(b, ahead);
        to[0] = to[2] = 0; to[1] = wide ? -.25f : -.05f;
        for (int i = 0; i < 3; i++) eye[i] = to[i] - away * ahead[i];
        Cam cam = camera(eye, to, .06f * sin1(b * 1.2f), (wide ? 28 : 24) * K[LENS]);
        Look look = stage_look();
        look.trace = 0;
        // The light goes round with the camera, high up on the left: whatever side is seen can be read.
        look.light[0] = .681f * sin1(yaw); look.light[1] = .732f; look.light[2] = .681f * cos1(yaw);
        look.reach = 4.8f; look.near = away - 2.6f; look.far = away + 3.1f; look.floor = -2.55f; look.roof = 5.4f; look.field = K[FIELD]; look.mirror = .75f; look.amb = .17f; look.head = .3f; look.gloss = .45f;
        look.shine = .55f + .9f * s->tick + (u >= 0 && u < 4 ? 1.6f * exp1(-3 * u) : 0);
        float r = 26 * max1(0, u - 6);                          // the room changes its colour from its middle outwards, while the cube is apart
        look.reached = r * r;
        for (int i = 0; i < 3; i++) { look.line[i] = wires[i] * .7f * dark; look.line2[i] = wires[3 + i] * .7f; look.sky[i] *= dark; look.foot[i] *= dark; }
        stage_show(&cam, &look);
    }
}
