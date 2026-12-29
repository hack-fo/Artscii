// SceneTower.cs - a tower of slabs, each as wide as its part of the sound, in two colours that wind round each other.
// scene_tower.c of the C version.
//
//   bar 0     one tower; every snare wrings it the other way, and with every stroke light runs from its middle to both ends
//   bar 4     it is three, and they plait (a song: two to five, from bar 1 to 4 on)
//   bar 6.5   the camera goes over the top and falls down between them, faster and faster
//   bar 7.9   dark, for whatever comes next
//
// What a slab is: a flat box, turned round the upright axis a little further than the one below it.
//
// Every song has a tower of its own, see frame(): slabs thick or thin, each a board or two boards crossed; how many bellies and waists;
// straight or a corkscrew; how far it is wrung, how it turns; two to five strands, and when it splits; the colours; the way of the camera.
// In a song the snare wrings it tighter or looser, never the other way: straight strands beside each other would be no tower.
using System.Runtime.CompilerServices;
using static Demo;
using static SceneKnot;

[SkipLocalsInit]
static unsafe class SceneTower
{
    public const int BARS = 8;
    const int SLABS = 48, MOST = 104, HEARD = 24;                   // slabs of the standing tower; most at a time while falling; parts of the sound from the middle to the ends
    const float PITCH = .165f, FALL = 6.5f, DARKER = 7.9f;
    const int WRING = 0, BEADS = 1, GAP = 2, WIDE = 3, SNAKE = 4, FLAT = 5, PLANKS = 6, MANY = 7, INK = 8, TURN = 9, WAVE = 10, SPLIT = 11, ROLL = 12, HIGH = 13, KINDS = 14;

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
    [MethodImpl(ONCE)] static void loud(float* part, Beat* q, float b)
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
    [MethodImpl(INLINE)] static float at_height(float* part, float y)                    // the parts lie from the middle to the ends, and then back again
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
        Pad numbers; float* own = (float*)&numbers;
        // What is different in every song, from .. to in parts of 32. All of it 0: the tower of the own track.
        // The first five go by what is heard, in the order of OWN_BASS .., then luck of the song, from SPLIT on luck of the act.
        wishes(own, Table<sbyte>([
            50, 58, 0,  24, 56, 0,  10, 24, 0,  -6, 10, 0,  -9, 16, 0,      // wrung harder; how many bellies; slabs further apart and thicker; strands further out; how far the one tower goes round the axis
            16, 24, 0,  0, 63, 0,  -31, 95, 0,  -63, 95, 0,  -80, 25, 0,  -11, -2, 0,       // narrower boards; a second one across; 2 to 5 strands; colours; turning; the wave in it
            -31, 95, 0,  -8, 8, 0,  -40, -10, 0]),              // splits 0 to 3 bars earlier; camera leans; how high it goes, or down
            KINDS, 1 / 32f, FLAT, OWN_LUCK + 16 - FLAT, SPLIT, OWN_ACT + 16 - FLAT);
        int many = whole(3 + own[MANY]), more = many > 3 ? many - 3 : many < 3 ? 1 : 0;
        if (more != 0) for (int i = GAP; i <= PLANKS; i++) own[i] *= .3f;   // two, four or five strands are thin, with a simple outline
        int planks = whole(own[PLANKS]), split = whole(4 - own[SPLIT]);     // planks: 1: there is a second one across the first
        float pitch = PITCH * (1 + own[GAP]), flat = (1 - own[FLAT]) / (1 + .6f * planks);
        stage_begin(cols, rows, aspect);
        Look l = look(Table<short>([TRACE, 0, RAYS, 2000, REACH, 4600, DARK, 70, GLOSS, 600, HEAD, 420, FLOOR, -3950, ROOF, 4300, -1]));     // no black columns beside what is higher than the picture; the gaps between the slabs are narrower than a sample of light

        // Two colours and no more, or strands and stripes run into each other.   Right left top foot front back
        Pad colours; float* paint = (float*)&colours;
        byte* how = Table<byte>([10, 10, 8, 4, 9, 9,  10, 10, 9, 9, 10, 10]);
        for (int j = 0; j < 12; j++)
        {
            float* c = (j % 6 > 3 && planks == 0) != j > 5 ? own[INK] < 0 ? PINK : VIOLET : tint + (6 + whole(own[INK])) % 6 * 3;
            for (int k = 0; k < 3; k++) paint[3 * j + k] = c[k] * how[j] * .1f;
        }
        for (int k = 0; k < 3; k++) l.line[k] = paint[k] * .7f;

        // ---- the camera: round the tower, up and down again, and at the end over the top and down
        float up = smooth1(2, 3.6f, b) * (1 - smooth1(4, 5, b)), away = 5.4f - .3f * up, eye = 9;
        Pad pad; float* p = (float*)&pad, half = p + 3, R = p + 9, rgb = R + 9, part = rgb + 18;
        p[0] = p[2] = 0; p[1] = .6f * up;
        Cam cam = orbit(d, b, *(Ride*)Table<float>([.60f, .13f, .16f, .18f]), .3f + .28f * b, -.18f + .85f * (1 + own[HIGH]) * up + .25f * sin1(b * 1.3f) * (1 - up), away, p, 26, own[ROLL] + .10f * sin1(song * 2));
        if (deep)
        {
            float u = max1(0, b - FALL), k = lin1(b, FALL - .3f, FALL), over = smooth1(FALL - .3f, FALL + .12f, b);
            eye = mix1(6.4f, 3.6f, k) - 2.2f * u - 3.6f * u * u;
            p[1] = eye;
            p[3] = .04f * sin1(song * 5); p[4] = -1; p[5] = .04f * cos1(song * 4);
            p[6] = sin1(song * .8f); p[7] = 0; p[8] = cos1(song * .8f);
            Cam down = seat(p, p + 3, p + 6, 44 * (1 - .05f * hit(&d->kick, b, 10)));
            cam = between(&cam, &down, over);
            cam.p[1] += 13 * over * (1 - over);                     // high over the top: straight on it would go through the slabs
            l.power = 1.05f * (1 - lin1(b, FALL - .3f, FALL - .2f)); l.reach = 9; l.mid[1] = eye - 5; l.floor = -99;
            l.near = .8f; l.far = mix1(9, 5.5f, lin1(b, FALL, FALL + .3f)); l.dark = .02f; l.gloss = .3f; l.head = mix1(.42f, .75f, k); l.halo = 2.5f; l.nearest = .05f; l.open = 1;
        }
        else { l.near = away - 2; l.far = away + 2.6f; l.shine = .45f + .8f * hit(&d->both, b, 8); }
        if (b > DARKER && q->all < .1f) l.expo = 0;

        // ---- the slabs
        loud(part, q, b);
        // Falling, the tower is endless; only what lies below the eye is made. Standing, it begins on the floor: with slabs further apart it is taller, and
        // its upper end lies outside the picture, where loose ends of strands would look like fingers.
        int n = SLABS;
        float y0 = (SLABS - 1) * -.5f * PITCH, step = pitch, low = y0, top = y0 + (SLABS - 1) * pitch;
        if (deep) { n = whole(MOST * PITCH / pitch + .5f); low = -99; top = 99; step = -pitch; y0 = 4 - (b > FALL + .12f ? floor1(max1(0, (4 - eye) / pitch - 3)) : 0) * pitch; }

        float late = smooth1(5.6f, 6.2f, b), z = max1(0, b - 6), turn = (1.1f + own[TURN]) * b + 1.7f * z * z;
        // `plait`: how far the strands go round each other. One tower gives them its own wring when it splits: (1 - g) below
        float wring = side * (.62f + .10f * hit(&d->kick, b, 5.3f)) * (1 - late) + .62f * late, plait = mix1(.9f * wring + .55f, 1.7f, own[WRING] * .33f * (1 - late));
        float g = b > split ? over1((b - split) / .30f, 1.2f) : 0, open = smooth1(FALL - .4f, FALL + .3f, b);           // one becomes many; they make room
        float grown = min1(g, 1), outward = (1.02f + own[WIDE] + .1f * more + .62f * open) * g * (1 + .22f * kick * (1 - open)) + max1(0, own[SNAKE] * (1 - g)), slim = 1 - (.40f + .12f * more) * grown;
        // A song: while the camera goes over the top, the strands end in one tip; loose ends would look like fingers. Then the tip opens
        float tip = min1(own[WRING], 1) * smooth1(FALL - .3f, FALL - .2f, b) * (1 - smooth1(FALL - .14f, FALL, b));
        for (int i = 0; i < n; i++)
        {
            float y = y0 + i * step, wide = 0;
            for (int j = -2; j <= 2; j++) wide += at_height(part, max1(low, min1(top, y + j * step)) * (1 + own[BEADS])) * .2f;
            float s = turn + (.35f + own[WAVE]) * sin1(y * 1.1f - b * PI), a = s + y * (wring + own[WRING] * (1 - g)), w = (.50f + .95f * min1(wide, 1.1f)) * slim * (1.5f - .5f * flat);
            float run = (deep ? 4 - y - 1.2f - 16 * any : max1(y, -y) - 9 * any) * 2, reach = outward * (1 - tip * (1 - smooth1(0, 2.2f, 4 - y)));
            float glow = .5f * (1 - open) * max1(wide - .55f, 0) + .25f * stroke * exp1(-run * run) + .05f * up + .08f * wide * open * lin1(eye - y, .6f, 4);
            for (int k = 0; k < (g > 0 ? many : 1); k++) for (int m = 0; m <= planks; m++)
                {
                    float f = s * .9f + k * (TAU / many) + y * plait, v = k != 0 ? w * grown : w;       // the others grow out of the first
                    turn3(R, 0, 1, 0, a + m * PI / 2);
                    p[0] = reach * sin1(f); p[1] = y; p[2] = reach * cos1(f);
                    half[0] = v; half[1] = pitch * (.066f / PITCH) * (1 - .02f * m); half[2] = v * flat;
                    // What comes close to the eye fills the picture. It gets darker there, or every slab that flies past in the fall would be a flash.
                    float dx = p[0] - cam.p[0], dy = y - cam.p[1], dz = p[2] - cam.p[2];
                    float light = deep ? mix1(.33f, 1, smooth1(.5f, 2.6f, sqrt1(dx * dx + dy * dy + dz * dz))) : 1;
                    for (int j = 0; j < 18; j++) rgb[j] = paint[((k + m) & 1) * 18 + j] * light;
                    stage_box(p, half, R, rgb, glow);
                }
        }
        stage_show(&cam, &l);
    }
}
