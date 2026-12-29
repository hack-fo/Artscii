// Pool.cs - par_for(): a job, cut into numbered pieces, taken by all cores. Two jobs at a time: the picture, and what can wait for it.
//
// Everything about a job hangs on one 64-bit ticket: upper half = number of pieces, lower half = next piece. Taking a piece is
// a single atomic add, so a thread that wakes up late can never mix up two jobs: it reads count and number
// together, and as long as it holds a valid piece the job cannot end and `fn` cannot change.
// (.NET has Parallel.For for this. It makes 10 KB of objects for every picture.
// To compare: dotnet publish -p:Full=true -p:Parallel=true, then --bench.)
using System.Runtime.CompilerServices;
using System.Runtime.InteropServices;
using System.Runtime.Intrinsics.X86;
using System.Threading;

static unsafe partial class Demo
{
    // Each number that changes on a cache line of its own, otherwise the cores keep taking the line away from each other.
    [StructLayout(LayoutKind.Explicit, Size = 256)]
    struct Pieces
    {
        [FieldOffset(0)] public delegate*<void*, int, void> fn;
        [FieldOffset(8)] public void* ctx;
        [FieldOffset(64)] public long ticket;
        [FieldOffset(128)] public int open;                 // pieces not finished yet
        [FieldOffset(192)] public int busy;
    }
    [StructLayout(LayoutKind.Explicit, Size = 768)]
    struct PoolState
    {
        [FieldOffset(64)] public Pieces now, later;         // of par_for(), of spare_for()
        [FieldOffset(576)] public int round;                // counts the jobs; the sleepers sleep on it
        [FieldOffset(640)] public int asleep;
    }
    static PoolState pool;

    static bool Piece(Pieces* j)
    {
        long t = j->ticket;
        if ((int)t >= (int)(t >> 32)) return false;         // nothing left. Only a look, or the ticket would be full after some days
        t = Interlocked.Add(ref j->ticket, 1) - 1;
        int i = (int)t, n = (int)(t >> 32);
        if (i >= n) return false;
        j->fn(j->ctx, i);
        if (Interlocked.Add(ref j->open, -1) == 0) sys_wake(ref j->open);
        return true;
    }

    // A picture is a handful of jobs right after each other. Falling asleep in between costs more than the wait, so a
    // thread looks around for some microseconds first. Between two pictures everybody really sleeps.
    static bool Soon(ref int p, int old)
    {
        for (int i = 0; i < 400; i++)
        {
            if (Volatile.Read(ref p) != old) return true;
            X86Base.Pause();
        }
        return false;
    }

    [UnmanagedCallersOnly]
    static uint Worker(void* unused)
    {
        fast_floats();
        for (; ; )
        {
            int seen = Volatile.Read(ref pool.round);
            while (Piece(at(ref pool.now)) || Piece(at(ref pool.later))) ;          // after every piece the picture is asked first
            if (Soon(ref pool.round, seen)) continue;
            Interlocked.Add(ref pool.asleep, 1);
            sys_sleep_on(ref pool.round, seen);
            Interlocked.Add(ref pool.asleep, -1);
        }
    }

#if PARALLEL
    static System.Threading.Tasks.ParallelOptions options;
    static void pool_init(int n) => options = new() { MaxDegreeOfParallelism = n };
    public static void par_for(int n, delegate*<void*, int, void> fn, void* ctx)
        => System.Threading.Tasks.Parallel.For(0, n, options, i => fn(ctx, i));
    public static void spare_for(int n, delegate*<void*, int, void> fn, void* ctx) => par_for(n, fn, ctx);
#else
    [MethodImpl(INLINE)] static void pool_init(int n) { while (--n > 0) sys_thread(&Worker, null); }

    static void share(Pieces* j, int n, delegate*<void*, int, void> fn, void* ctx)
    {
        if (n <= 0) return;
        // a piece that calls par_for() itself, or a second thread at the same time: do it alone
        if (n == 1 || Interlocked.Exchange(ref j->busy, 1) != 0)
        {
            for (int i = 0; i < n; i++) fn(ctx, i);
            return;
        }
        j->fn = fn;
        j->ctx = ctx;
        Interlocked.Exchange(ref j->open, n);
        Interlocked.Exchange(ref j->ticket, (long)n << 32);
        Interlocked.Add(ref pool.round, 1);
        if (Volatile.Read(ref pool.asleep) != 0) sys_wake(ref pool.round);
        while (Piece(j)) ;
        for (int left; (left = Volatile.Read(ref j->open)) != 0;)
            if (!Soon(ref j->open, left)) sys_sleep_on(ref j->open, left);
        Interlocked.Exchange(ref j->busy, 0);
    }
    public static void par_for(int n, delegate*<void*, int, void> fn, void* ctx) => share(at(ref pool.now), n, fn, ctx);
    public static void spare_for(int n, delegate*<void*, int, void> fn, void* ctx) => share(at(ref pool.later), n, fn, ctx);      // for work that can wait
#endif
}
