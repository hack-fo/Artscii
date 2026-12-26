// pool.c - par_for(): one job at a time, cut into numbered pieces, taken by all cores.
//
// Everything hangs on one 64-bit ticket: upper half = number of pieces, lower half = next piece. Taking a piece is
// a single atomic add, so a thread that wakes up late can never mix up two jobs: it reads count and number
// together, and as long as it holds a valid piece the job cannot end and `job` cannot change.
#include "app.h"
#include <immintrin.h>

#define ADD(p, v) __atomic_fetch_add(p, v, __ATOMIC_SEQ_CST)
#define GET(p)    __atomic_load_n(p, __ATOMIC_SEQ_CST)
#define SET(p, v) __atomic_store_n(p, v, __ATOMIC_SEQ_CST)

static struct { void (*fn)(void *, int); void *ctx; } job;
// each on a cache line of its own, otherwise the cores keep taking the line away from each other
static _Alignas(64) int64_t ticket;
static _Alignas(64) volatile int open;          // pieces not finished yet
static _Alignas(64) volatile int round;         // counts the jobs; the sleepers sleep on it
static _Alignas(64) int asleep, busy;

static int piece(void) {
    int64_t t = ADD(&ticket, 1);
    int i = (int)t, n = (int)(t >> 32);
    if (i >= n) return 0;
    job.fn(job.ctx, i);
    if (ADD(&open, -1) == 1) sys_wake(&open);
    return 1;
}

// A picture is a handful of jobs right after each other. Falling asleep in between costs more than the wait, so a
// thread looks around for about 20 microseconds first. Between two pictures everybody really sleeps.
static int soon(volatile int *p, int old) {
    unsigned long long end = __rdtsc() + 50000;
    do {
        if (GET(p) != old) return 1;
        _mm_pause();
    } while (__rdtsc() < end);
    return 0;
}

static void worker(void *unused) {
    (void)unused;
    fast_floats();
    for (;;) {
        int seen = GET(&round);
        while (piece()) ;
        if (soon(&round, seen)) continue;
        ADD(&asleep, 1);
        sys_sleep_on(&round, seen);
        ADD(&asleep, -1);
    }
}

void pool_init(int n) {
    while (--n > 0) sys_thread(worker, 0);
}

void par_for(int n, void (*fn)(void *, int), void *ctx) {
    if (n <= 0) return;
    // a piece that calls par_for() itself, or a second thread at the same time: do it alone
    if (n == 1 || __atomic_exchange_n(&busy, 1, __ATOMIC_SEQ_CST)) {
        for (int i = 0; i < n; i++) fn(ctx, i);
        return;
    }
    job.fn = fn;
    job.ctx = ctx;
    SET(&open, n);
    SET(&ticket, (int64_t)n << 32);
    ADD(&round, 1);
    if (GET(&asleep)) sys_wake(&round);
    while (piece()) ;
    for (int left; (left = GET(&open)) != 0; )
        if (!soon(&open, left)) sys_sleep_on(&open, left);
    SET(&busy, 0);
}

void fast_floats(void) { _mm_setcsr(_mm_getcsr() | 0x8040); }   // flush to zero, denormals are zero
