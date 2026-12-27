// SceneCube.cs - the cube with nine plates on every side: 27 solid cubes in a dark room of wire.
//
//   bar  0        the 27 whirl loose in the dark; every drum pulls them closer
//   bar  4  (2)   they click together. Every kick and snare snaps one layer round, and the snare bursts the cube a little
//   bar 12  (4)   its three layers spin against each other; in the last bar it is wound up to nothing
//   bar 16  (8)   it is back, and turns as a whole while the layers go on
//   bar 22 (14)   it flies apart and gathers again, and the room turns to gold
//   bar 25 (17)   every drum sets one layer right, the last ones as fast as they can
//   bar 30        every side has one colour. It opens once more, shuts at 31, and stands
//
// It comes back with the drop of the music. That is looked for at bar 16 and at bar 8 of the scene (the numbers in brackets).
//
// Only the places of the 27 are worked out here; light, shadows, room and mirror are those of the stage.
using System.Runtime.CompilerServices;
using static Demo;

[SkipLocalsInit]
static unsafe class SceneCube
{
    public const int BARS = 32;
    const int N = 27, HITS = 400;

    // Turns, one letter each: axis * 6 + layer * 2 + direction. The second list is read from its end, and its last turn solves the cube.
    // If the layer named here would be hidden at that moment, code() takes the one in front of it.
    const int MIX = 20, SOLVE = 17;
    static byte* mix { [MethodImpl(INLINE)] get => Text("mboaiflrblegeidldngr"u8); }
    static byte* solve { [MethodImpl(INLINE)] get => Text("qhaiakcnifmkolmbj"u8); }

    struct State { public float tick, inside, size; public fixed float glow[N], P[3 * N], M[9 * N]; }
    static State state;
    static State* S => at(ref state);

    // ------------------------------------------------------------------------------------------------ the drums
    // The whole scene is worked out from the time alone, so the drums are looked up in the music and kept: when, how hard, which,
    // and which of them turn a layer. music_at() is asked in steps of 5 ms, a few steps ahead with every picture.
    struct Heard
    {
        public double start; public float drop, length, speed, kick, snare, burst, at; public int steps, n, turns, second;
        public fixed float bar[HITS], force[HITS], turn[HITS]; public fixed bool bursts[HITS]; public fixed sbyte side[3 * HITS];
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

    static void hit_at(float b, float force, bool snare)        // a snare bursts the cube, but not again at once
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
        looks(b, a); whole(b, R);
        for (int i = 0; i < 3; i++)                             // which end of this axis looks at the eye: 0 neither, 1 a little, 2 straight
        {
            float near = -a[0] * R[i] - a[1] * R[3 + i] - a[2] * R[6 + i], far = near < 0 ? -near : near;
            int side = far > .7f ? 2 : far > .2f ? 1 : 0;
            d->side[3 * n + i] = (sbyte)(near < 0 ? -side : side);
        }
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
        if (d->speed == 0 || off > .05 || off < -.05 || length != d->length)
        {
            d->start = start; d->speed = speed; d->length = length;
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

    // ------------------------------------------------------------------------------------------------ the 27
    static void turn_by(float* R, float* P, float* M)           // the cube and the place where it is
    {
        Pad pad; float* t = (float*)&pad;
        mul3v(t, R, P); mul33(t + 3, R, M);
        for (int i = 0; i < 3; i++) P[i] = t[i];
        for (int i = 0; i < 9; i++) M[i] = t[3 + i];
    }
    [MethodImpl(ONCE)] static void turn_alone(float* R, int i)                     // the cube on its place
    {
        Pad pad = default; float* none = (float*)&pad;
        turn_by(R, none, S->M + 9 * i);
    }
    // One layer round by part * 90 degrees.
    static void layer(int code, float part, float glow)
    {
        State* S_ = S;
        int axis = code / 6, u = (axis + 1) % 3, v = (axis + 2) % 3, no = code / 2 % 3 - 1;
        float c = part == 1 ? 0 : cos1(part * (PI / 2)), s = (part == 1 ? 1 : sin1(part * (PI / 2))) * ((code & 1) != 0 ? 1 : -1);
        for (int i = 0; i < N; i++)
        {
            float* P = S_->P + 3 * i, A = S_->M + 9 * i + 3 * u, B = S_->M + 9 * i + 3 * v;
            if (Tone.whole(P[axis] + 1.5f) - 1 != no) continue;
            float t = c * P[u] - s * P[v]; P[v] = s * P[u] + c * P[v]; P[u] = t;
            for (int k = 0; k < 3; k++) { t = c * A[k] - s * B[k]; B[k] = s * A[k] + c * B[k]; A[k] = t; }
            S_->glow[i] = glow;
        }
    }
    static int code(int n)                                      // of turn number n
    {
        Heard* d = D;
        int c = (n < d->second ? mix[n % MIX] : solve[SOLVE - 1 - (d->turns - 1 - n) % SOLVE]) - 'a', layer = c / 2 % 3 - 1, side = d->side[3 * n + c / 6];
        if (layer * side < 0) return c - layer * 4;             // it would be at the back: the opposite one
        return layer == 0 && side / 2 != 0 ? c + side : c;      // the middle one, hidden behind the first: the first
    }
    [MethodImpl(INLINE)] static void turned(float b)                                 // every turn up to now
    {
        State* s = S;
        Heard* d = D;
        for (int i = 0; i < N; i++)
        {
            float* P = s->P + 3 * i;
            P[0] = i / 9 - 1; P[1] = i / 3 % 3 - 1; P[2] = i % 3 - 1;
            for (int j = 0; j < 9; j++) s->M[9 * i + j] = j % 4 == 0 ? 1 : 0;
            s->glow[i] = 0;
        }
        bool early = b < d->drop;
        int from = early ? 0 : d->second, to = early ? d->second : d->turns, n = from;
        while (n < to && d->turn[n] <= b) n++;                  // n: the next one
        if (n > from) n--; else if (early) return;
        if (early) for (int i = 0; i < n; i++) layer(code(i), 1, 0);
        else for (int i = to; i-- > n;) layer(code(i) ^ 1, 1, 0);       // backwards from the solved cube
        float t = n < to ? b - d->turn[n] : -1;
        if (t >= 0) layer(code(n), over1(t / .115f, 1.4f), .55f * exp1(-9 * t));
    }

    static void tumble(float* R, int i, float a) => turn3(R, hash1(i, 3) - .5f, hash1(i, 4) - .5f, hash1(i, 5) - .49f, a);

    // Loose: each on its own way round the middle. g = 1: all the way out there, 0: in its place. `home`: when they will be back
    // there, so that nobody has to go round once too often. solid: whoever comes too close is pushed away, 1 fully, 0 not at all.
    static void whirl(float g, float t, float home, float wide, float solid)
    {
        if (g <= 0) return;
        Pad pad; float* high = (float*)&pad, R = high + N, all = S->P, d = R;
        for (int i = 0; i < N; i++)
        {
            float* P = all + 3 * i;
            float r = 2.1f + 1.9f * hash1(i, 1), pace = (1.9f - .35f * r) * 1.7f;
            float r0 = sqrt1(P[0] * P[0] + P[2] * P[2]), a0 = r0 > 0 ? atan1(P[0], P[2]) : 0, a = i * 2.39996f + pace * home;
            a += pace * (t - home) - floor1((a - a0) / TAU + .5f) * TAU;
            r = mix1(r0, r * wide, g); a = mix1(a0, a, g); high[i] = hash1(i, 2) - .5f;
            P[0] = r * sin1(a); P[1] = mix1(P[1], high[i] * 4.6f * wide, g); P[2] = r * cos1(a);
            tumble(R, i, g * (hash1(i, 6) * TAU + t * (1.5f + 3 * hash1(i, 7))));
            turn_alone(R, i);
        }
        // In the whole cube they stand 1 apart, tumbling they need more. Two that would meet pass one over the other (lift).
        float room = 1 + .6f * solid, lift = .2f * solid;
        for (int n = 0; n < 6 * N; n++) for (int i = n % N, j = 0; j < i; j++)
            {
                float* P = all + 3 * i, Q = all + 3 * j;
                d[0] = P[0] - Q[0]; d[1] = P[1] - Q[1] + (high[i] > high[j] ? lift : -lift); d[2] = P[2] - Q[2];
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

    static void whole(float b, float* R)                        // how the cube stands
    {
        if (b < D->drop) turn3(R, .3f, 1, .15f, .35f * sin1((b - JOIN) * PI / 2));
        else turn3(R, .35f, 1, .1f, 1.023f * (b - 16) + 2.6f * ramp(b, 29.85f, 30.15f) - 3.623f * ramp(b, 30.9f, 31.6f));
    }

    [MethodImpl(INLINE)] static void move(float b)
    {
        State* s = S;
        float join = JOIN, spin = SPIN, drop = D->drop, apart = APART;
        Pad pad; float* R = (float*)&pad;
        float e = 0, all = 0;                                   // e: opened this far; all: own light of all of them
        turned(b);
        s->size = .5f; s->inside = .1f; s->tick = rings(b, 2, 8);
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
            e = .26f * rings(b, 1, 6.5f) + .10f * rings(b, 0, 9);
        }
        else if (b < drop)
        {
            float u = b - spin, x = u * 4, no = min1(floor1(x), 12), wound = max1(0, u - 3);
            e = 1 - min1(1, wound / .75f); e = 1 - e * e;
            x -= no;                                            // on every beat they jump a little further apart
            float beats = no + ease1(x / .48f), beat = no < 12 ? exp1(-1.75f * x) : 0;
            float wide = 1 + (.045f * beats + .26f * beat) * (1 - e), lift = 1 + .085f * beats * (1 - e), left = 1 - smooth1(3.70f, 3.97f, u);
            for (int i = 0; i < N; i++)
            {
                float* P = s->P + 3 * i;
                float w = (.9f * u + .75f * u * u + 9 * wound * wound) * (TAU * .16f);
                turn3(R, 0, 1, 0, P[1] * P[1] < .5f ? -w : w);
                P[0] *= wide; P[1] *= lift; P[2] *= wide;
                turn_by(R, P, s->M + 9 * i);
                for (int k = 0; k < 3; k++) P[k] *= (1 - .55f * e) * left;
                if (e > 0) { tumble(R, i, e * 7 * (1 + hash1(i, 7))); turn_alone(R, i); }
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
            else if (b < 30) e = .24f * rings(b, 1, 6.5f) + .08f * rings(b, 0, 9);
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
        whole(b, R);
        for (int i = 0; i < N; i++)
        {
            float* P = s->P + 3 * i;
            for (int k = 0; k < 3; k++) P[k] *= 1 + e;
            if (b >= join && !(b >= spin && b < drop)) turn_by(R, P, s->M + 9 * i);
            s->glow[i] += all;
        }
    }

    // ------------------------------------------------------------------------------------------------ once per picture
    [MethodImpl(INLINE)] static float yaw_at(float b) => .785f + .272f * (b - BARS);
    static void looks(float b, float* ahead)
    {
        float yaw = yaw_at(b), pitch = .34f + .16f * sin1((b - 2) * .7f), c = -cos1(pitch);
        ahead[0] = sin1(yaw) * c; ahead[1] = -sin1(pitch); ahead[2] = cos1(yaw) * c;
    }

    public static void frame(Beat* q, int cols, int rows, float aspect)
    {
        State* s = S;
        float b = q->k * BARS;
        listen(q, b);
        move(b);
        stage_begin(cols, rows, aspect);
        for (int i = 0; i < N; i++)
        {
            int outer = 0;
            for (int k = 0, n = i; k < 3; k++, n /= 3) outer |= (n % 3 == 2 ? 1 : n % 3 == 0 ? 2 : 0) << (4 - 2 * k);
            stage_cube(s->P + 3 * i, s->size, s->M + 9 * i, outer, s->inside, s->glow[i]);
        }

        bool wide = aspect > 1;
        float u = b - D->drop, away = 9.6f - 2.75f * smooth1(0, JOIN, b) + 1.55f * smooth1(-4, -1.5f, u) - 2.0f * smooth1(-1, -.2f, u)
            + .45f * smooth1(0, 1, u) + 1.7f * smooth1(5.9f, 6.6f, u) - 1.7f * smooth1(7.5f, 9, u) - (wide ? 0 : .45f * smooth1(31, 31.8f, b));
        float yaw = yaw_at(b), dark = u < 0 ? 1 - .75f * smooth1(-.4f, -.05f, u) : 1;
        Pad pad; float* ahead = (float*)&pad, to = ahead + 3, eye = ahead + 6;
        looks(b, ahead);
        to[0] = to[2] = 0; to[1] = wide ? -.25f : -.05f;
        for (int i = 0; i < 3; i++) eye[i] = to[i] - away * ahead[i];
        Cam cam = camera(eye, to, .06f * sin1(b * 1.2f), wide ? 28 : 24);
        Look look = stage_look();
        look.trace = 0;
        // The light goes round with the camera, high up on the left: whatever side is seen can be read.
        look.light[0] = .681f * sin1(yaw - .4f); look.light[1] = .732f; look.light[2] = .681f * cos1(yaw - .4f);
        look.reach = 4.8f; look.near = away - 2.6f; look.far = away + 3.1f; look.floor = -2.55f; look.roof = 5.4f; look.mirror = .75f; look.amb = .17f; look.head = .3f; look.gloss = .45f;
        look.shine = .55f + .9f * s->tick + (u >= 0 && u < 4 ? 1.6f * exp1(-3 * u) : 0);
        float r = 26 * max1(0, u - 6);                          // the room turns to gold from its middle outwards, while the cube is apart
        look.reached = r * r;
        for (int i = 0; i < 3; i++) { look.line[i] = ICE[i] * .7f * dark; look.line2[i] = GOLD[i] * .7f; look.sky[i] *= dark; look.foot[i] *= dark; }
        stage_show(&cam, &look);
    }
}
