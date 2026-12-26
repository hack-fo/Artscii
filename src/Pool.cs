// Pool.cs - par_for(): one job at a time, cut into numbered pieces, taken by all cores.
//
// Everything hangs on one 64-bit ticket: upper half = number of pieces, lower half = next piece. Taking a piece is
// a single atomic add, so a thread that wakes up late can never mix up two jobs: it reads count and number
// together, and as long as it holds a valid piece the job cannot end and `job` cannot change.
// (.NET has Parallel.For for this. It creates objects for every call and takes longer to get going: README, "Threads".
// To compare: dotnet publish -p:Full=true -p:Parallel=true, then --bench.)
using System.Runtime.InteropServices;
using System.Runtime.Intrinsics.X86;
using System.Threading;

static unsafe partial class Demo
{
    // Each group on a cache line of its own, otherwise the cores keep taking the line away from each other.
    [StructLayout(LayoutKind.Explicit, Size = 320)]
    struct PoolState
    {
        [FieldOffset(64)] public long ticket;
        [FieldOffset(128)] public int open;                 // pieces not finished yet
        [FieldOffset(192)] public int round;                // counts the jobs; the sleepers sleep on it
        [FieldOffset(256)] public int asleep;
        [FieldOffset(260)] public int busy;
        [FieldOffset(264)] public delegate*<void*, int, void> fn;
        [FieldOffset(272)] public void* ctx;
    }
    static PoolState pool;

    static bool Piece()
    {
        long t = Interlocked.Add(ref pool.ticket, 1) - 1;
        int i = (int)t, n = (int)(t >> 32);
        if (i >= n) return false;
        pool.fn(pool.ctx, i);
        if (Interlocked.Add(ref pool.open, -1) == 0) sys_wake(ref pool.open);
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
            while (Piece()) ;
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
#else
    static void pool_init(int n) { while (--n > 0) sys_thread(&Worker, null); }

    public static void par_for(int n, delegate*<void*, int, void> fn, void* ctx)
    {
        if (n <= 0) return;
        // a piece that calls par_for() itself, or a second thread at the same time: do it alone
        if (n == 1 || Interlocked.Exchange(ref pool.busy, 1) != 0)
        {
            for (int i = 0; i < n; i++) fn(ctx, i);
            return;
        }
        pool.fn = fn;
        pool.ctx = ctx;
        Interlocked.Exchange(ref pool.open, n);
        Interlocked.Exchange(ref pool.ticket, (long)n << 32);
        Interlocked.Add(ref pool.round, 1);
        if (Volatile.Read(ref pool.asleep) != 0) sys_wake(ref pool.round);
        while (Piece()) ;
        for (int left; (left = Volatile.Read(ref pool.open)) != 0;)
            if (!Soon(ref pool.open, left)) sys_sleep_on(ref pool.open, left);
        Interlocked.Exchange(ref pool.busy, 0);
    }
#endif
}
