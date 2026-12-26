// SceneTower.cs - a tower of slabs, each as wide as its part of the sound, in two colours that wind round each other.
// scene_tower.c of the C version.
//
//   bar 0     one tower; every snare wrings it the other way, and with every stroke light runs from its middle to both ends
//   bar 4     it is three, and they plait
//   bar 6.5   the camera goes over the top and falls down between them, faster and faster
//   bar 7.9   dark, for whatever comes next
//
// What a slab is: a flat box, turned round the upright axis a little further than the one below it.
using System.Runtime.CompilerServices;
using static Demo;
using static SceneKnot;

[SkipLocalsInit]
static unsafe class SceneTower
{
    public const int BARS = 8;
    const int SLABS = 48, MOST = 104, HEARD = 24;                   // slabs of the standing tower; most at a time while falling; parts of the sound from the middle to the ends
    const float PITCH = .165f, SPLIT = 4, FALL = 6.5f, DARKER = 7.9f;

    // How much of every level goes into the width of a slab, in hundredths, at six heights from the middle (the bass) to the
    // ends (melody and snare).      low mid high kick snare lead always
    static byte* share { [MethodImpl(INLINE)] get => Table<byte>([
                                     110, 0, 5, 5, 0, 0, 2,
                                     57, 10, 4, 22, 0, 5, 3,
                                     13, 32, 10, 18, 10, 5, 5,
                                     2, 38, 2, 12, 15, 24, 6,
                                     0, 8, 2, 17, 39, 49, 6,
                                     0, 3, 19, 2, 47, 49, 5]); }

    static float noise1(float x, float y)                           // noise() of vec.h
    {
        float i = floor1(x), j = floor1(y), u = smooth1(0, 1, x - i);
        return mix1(mix1(hash1(i, j), hash1(i + 1, j), u), mix1(hash1(i, j + 1), hash1(i + 1, j + 1), u), smooth1(0, 1, y - j));
    }
    // How loud each part of the sound is. No two parts are equally loud: hills and valleys that wander.
    [MethodImpl(INLINE)] static void loud(float* part, Beat* q, float b)
    {
        Beat x = *q;
        float calm = 1 - .9f * smooth1(FALL - .4f, FALL, b);        // falling, a slab that jumps with every stroke would be a flash of the whole picture
        x.kick *= calm; x.snare *= calm; x.all = 1;
        for (int i = 0; i < HEARD; i++)
        {
            float at = i * (5f / (HEARD - 1)), sum = 0;
            int k = whole(min1(at, 4));
            byte* s = share + k * 7;
            for (int j = 0; j < 7; j++) sum += (&x.low)[j] * mix1(s[j], s[j + 7], at - k);
            sum *= .0025f + .016f * noise1(i * .45f + 7, b * 1.6f + 3);
            part[i] = min1(sum * (.32f + .75f * sum), 1.15f);       // what is quiet becomes thin, what is loud stays wide
        }
    }
    static float at_height(float* part, float y)                    // the parts lie from the middle to the ends, and then back again
    {
        float v = y * (1 / 7.8f);
        v = v - floor1(v + .5f); v = max1(v, -v) * (2 * (HEARD - 2));
        int i = whole(v);
        return mix1(part[i], part[i + 1], v - i);
    }

    public static void frame(Beat* q, int cols, int rows, float aspect)
    {
        float b = q->k * BARS, song = b + 72;                       // the swinging of the camera counts the bars of the song it was made for
        Drums* d = stage_drums(q, BARS);
        bool deep = b >= FALL - .3f;
        float kick = hit(&d->kick, b, 8), any = since(&d->both, b), stroke = hit(&d->both, b, 7), side = side_of(d, b, .18f);
        stage_begin(cols, rows, aspect);

        // ---- the camera: round the tower, up and down again, and at the end over the top and down
        float up = smooth1(2, 3.6f, b) * (1 - smooth1(4, 5, b)), away = 5.4f - .3f * up, eye = 9;
        Pad pad; float* p = (float*)&pad, half = p + 3, R = p + 9, rgb = R + 9, part = rgb + 18;
        p[0] = p[2] = 0; p[1] = .6f * up;
        Cam cam = orbit(d, b, *(Ride*)Table<float>([.60f, .13f, .16f, .18f]), .3f + .28f * b, -.18f + .85f * up + .25f * sin1(b * 1.3f) * (1 - up), away, p, 26, .10f * sin1(song * 2));
        Look l;
        if (deep)
        {
            l = look(Table<short>([TRACE, 0, RAYS, 2000, LINE, 112, LINE + 1, 560, LINE + 2, 875, REACH, 9000, NEAR, 800, DARK, 20, GLOSS, 300, HALO, 2500, NEAREST, 50, OPEN, 1000, -1]));
            float u = max1(0, b - FALL), k = lin1(b, FALL - .3f, FALL), over = smooth1(FALL - .3f, FALL + .12f, b);
            eye = mix1(6.4f, 3.6f, k) - 2.2f * u - 3.6f * u * u;
            p[1] = eye;
            p[3] = .04f * sin1(song * 5); p[4] = -1; p[5] = .04f * cos1(song * 4);
            p[6] = sin1(song * .8f); p[7] = 0; p[8] = cos1(song * .8f);
            Cam down = seat(p, p + 3, p + 6, 44 * (1 - .05f * hit(&d->kick, b, 10)));
            cam = between(&cam, &down, over);
            cam.p[1] += 13 * over * (1 - over);                     // high over the top: straight on it would go through the slabs
            l.power = 1.05f * (1 - lin1(b, FALL - .3f, FALL - .2f)); l.mid[1] = eye - 5;
            l.far = mix1(9, 5.5f, lin1(b, FALL, FALL + .3f)); l.head = mix1(.42f, .75f, k);
        }
        else
        {
            l = look(Table<short>([TRACE, 0, RAYS, 2000, LINE, 112, LINE + 1, 560, LINE + 2, 875, REACH, 4600, DARK, 70, GLOSS, 600, HEAD, 420, FLOOR, -3950, ROOF, 4300, -1]));
            l.near = away - 2; l.far = away + 2.6f; l.shine = .45f + .8f * hit(&d->both, b, 8);
        }
        if (b > DARKER && q->all < .1f) l.expo = 0;

        // ---- the slabs
        loud(part, q, b);
        // Falling, the tower is endless; only what lies below the eye is made.
        int n = SLABS;
        float end = (SLABS - 1) * .5f * PITCH, y0 = -end;
        if (deep) { n = MOST; end = 99; y0 = 4 - (MOST - 1 + whole(max1(0, (4 - eye) / PITCH - 3))) * PITCH; }

        float late = smooth1(5.6f, 6.2f, b), z = max1(0, b - 6), turn = 1.1f * b + 1.7f * z * z;
        float wring = side * (.62f + .10f * hit(&d->kick, b, 5.3f)) * (1 - late) + .62f * late;
        float g = b > SPLIT ? over1((b - SPLIT) / .30f, 1.2f) : 0, open = smooth1(FALL - .4f, FALL + .3f, b);           // one becomes three; they make room
        float grown = min1(g, 1), outward = (1.02f + .62f * open) * g * (1 + .22f * kick * (1 - open)), slim = 1 - .40f * grown;
        for (int i = 0; i < n; i++)
        {
            float y = y0 + i * PITCH, wide = 0;
            for (int j = -2; j <= 2; j++) wide += at_height(part, max1(-end, min1(end, y + j * PITCH))) * .2f;
            float a = turn + y * wring + .35f * sin1(y * 1.1f - b * PI), w = (.50f + .95f * min1(wide, 1.1f)) * slim;
            float run = (deep ? 4 - y - 1.2f - 16 * any : max1(y, -y) - 9 * any) * 2;
            float glow = .5f * (1 - open) * max1(wide - .55f, 0) + .25f * stroke * exp1(-run * run) + .05f * up + .08f * wide * open * lin1(eye - y, .6f, 4);
            turn3(R, 0, 1, 0, a);
            for (int k = 0; k < 3; k++)
            {
                float f = a * .9f + k * (TAU / 3) + y * .55f;
                p[0] = outward * sin1(f); p[1] = y; p[2] = outward * cos1(f);
                half[0] = half[2] = k != 0 ? w * grown : w; half[1] = .066f;        // the second and third grow out of the first
                // What comes close to the eye fills the picture. It gets darker there, or every slab that flies past in the fall would be a flash.
                float dx = p[0] - cam.p[0], dy = y - cam.p[1], dz = p[2] - cam.p[2];
                float light = mix1(.33f, 1, smooth1(.5f, 2.6f, sqrt1(dx * dx + dy * dy + dz * dz)));
                byte* c = Table<byte>([                                     // right left top foot front back: ICE and VIOLET, times 162.25
                    26, 130, 203, 26, 130, 203, 21, 104, 162, 10, 52, 81, 73, 38, 197, 73, 38, 197,
                    81, 42, 219, 81, 42, 219, 73, 38, 197, 73, 38, 197, 26, 130, 203, 26, 130, 203]) + (k == 1 ? 18 : 0);
                for (int j = 0; j < 18; j++) rgb[j] = c[j] * light * (1 / 162.25f);
                stage_box(p, half, R, rgb, glow);
                if (g <= 0) break;
            }
        }
        stage_show(&cam, &l);
    }
}
