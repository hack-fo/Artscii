// Scenes.cs - what there is to see. For now a test pattern: a ring with a twisted square section, found by walking
// along every ray until something is near ("ray marching"), eight rays at a time. The scenes of the C version follow.
static unsafe partial class Demo
{
    static void scenes()
    {
        scene_count = 1;
        scene_list = (Scene*)mem(sizeof(Scene) * scene_count);
        scene_list[0].name = Text("twisted ring"u8);
        scene_list[0].bars = 16;
        scene_list[0].frame = &ring_frame;
        scene_list[0].rows = &ring_rows;
    }

    // everything that is the same for the whole picture
    struct Ring { public float m0, m1, m2, m3, m4, m5, m6, m7, m8, twist, thick, pulse, fx, fy, open; }
    static Ring ring;

    static void ring_frame(Beat* b, int cols, int rows, float aspect)
    {
        float turn = b->bar * .42f, tip = .95f + .30f * sin1(b->bar * .37f);
        float c = cos1(turn), s = sin1(turn), d = cos1(tip), e = sin1(tip);
        ring.m0 = c; ring.m1 = s * e; ring.m2 = s * d;                  // turn around the upright, then tip
        ring.m3 = 0; ring.m4 = d; ring.m5 = -e;
        ring.m6 = -s; ring.m7 = c * e; ring.m8 = c * d;
        ring.twist = b->bar * .9f;
        ring.thick = .36f + .05f * b->kick;
        ring.pulse = b->beat;
        ring.open = .35f + .65f * b->kick;
        float small = aspect < 1 ? 1 : 1 / aspect;                      // the ring fills the short side of the picture
        ring.fx = small * .62f * (aspect < 1 ? 1 : aspect * aspect);
        ring.fy = ring.fx / aspect;
    }

    static f8 ring_far(v3 p, out f8 u, out f8 v, out f8 a)
    {
        a = vatan2(p.z, p.x);
        f8 q = vsqrt(mad(p.x, p.x, p.z * p.z)) - F(1), w = mad(a, F(1.5f), F(ring.twist));
        f8 s = vsin(w), c = vcos(w);
        u = mad(q, c, p.y * s); v = mad(p.y, c, -(q * s));
        f8 du = vabs(u) - F(ring.thick - .05f), dv = vabs(v) - F(ring.thick - .05f);
        f8 ou = vmax(du, f8.Zero), ov = vmax(dv, f8.Zero);
        return vsqrt(mad(ou, ou, ov * ov)) + vmin(vmax(du, dv), f8.Zero) - F(.05f);
    }

    static void ring_rows(Beat* b, Field* f, int y0, int y1)
    {
        int n = f->row_len;
        v3 o = V1(ring.m2 * -3.1f, ring.m5 * -3.1f, ring.m8 * -3.1f);
        for (int y = y0; y < y1; y++)
        {
            f8 sy = F((1 - 2 * (y + .5f) / f->h) * ring.fy);
            for (int x = 0; x < f->w; x += 8)
            {
                f8 sx = steps8(((x + .5f) * 2 / f->w - 1) * ring.fx, 2 * ring.fx / f->w);
                v3 d = unit3(V(mad(sx, F(ring.m0), mad(sy, F(ring.m1), F(ring.m2))), mad(sx, F(ring.m3), mad(sy, F(ring.m4), F(ring.m5))), mad(sx, F(ring.m6), mad(sy, F(ring.m7), F(ring.m8)))));
                f8 t = F(1.2f), close = F(9), hit = f8.Zero, u, v, a;
                for (int i = 0; i < 40; i++)
                {
                    f8 far = ring_far(along(o, d, t), out _, out _, out _);
                    close = vmin(close, far);
                    hit = lt(far, F(.004f));
                    f8 done = either(hit, gt(t, F(5.2f)));
                    if (any(done) == 255) break;
                    t += but(far * .62f, done);                         // the twist bends space: careful steps
                }
                v3 p = along(o, d, t);
                f8 e0 = ring_far(p, out u, out v, out a);
                f8 ex = ring_far(V(p.x + F(.01f), p.y, p.z), out _, out _, out _) - e0;
                f8 ey = ring_far(V(p.x, p.y + F(.01f), p.z), out _, out _, out _) - e0;
                f8 ez = ring_far(V(p.x, p.y, p.z + F(.01f)), out _, out _, out _) - e0;
                v3 nor = unit3(V(ex, ey, ez));

                f8 facing = clamp01(-dot3(nor, d)), rim = F(1) - facing;
                rim *= rim;
                // glowing seams along the four edges, rungs across, and a pulse of light that runs round on every beat
                f8 seam = smooth(F(ring.thick * .74f), F(ring.thick * .92f), vmin(vabs(u), vabs(v)));
                f8 rung = smooth(F(.80f), F(.95f), vsin(a * 12f));
                f8 run = vfract(a * (1 / TAU) - F(ring.pulse));
                run = run * run; run *= run;
                f8 key = clamp01(mad(nor.y, F(.7f), mad(nor.x, F(.3f), F(.25f))));
                f8 k = facing * .10f + key * .22f + rung * .35f;
                f8 R = mad(seam, F(1.9f * ring.open), k * .95f) + rim * .18f + run * .55f;
                f8 G = mad(seam, F(.22f * ring.open), k * .16f) + rim * .55f + run * .10f;
                f8 B = mad(seam, F(1.5f * ring.open), k * 1.25f) + rim * .75f + run * .75f;
                // what misses the ring sees a halo close to it, and nothing else: black stays black
                f8 halo = vexp(close * -7f) * (.10f + .16f * b->kick);
                store(f->r + y * n + x, sel(hit, R, halo * .75f));
                store(f->g + y * n + x, sel(hit, G, halo * .10f));
                store(f->b + y * n + x, sel(hit, B, halo));
                store(f->z + y * n + x, keep(hit, t));
            }
        }
    }
}
