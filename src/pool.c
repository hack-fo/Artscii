// pool.c - par_for(): a job, cut into numbered pieces, taken by all cores. Two jobs at a time: the picture, and what can wait for it.
//
// Everything about a job hangs on one 64-bit ticket: upper half = number of pieces, lower half = next piece. Taking a piece is
// a single atomic add, so a thread that wakes up late can never mix up two jobs: it reads count and number
// together, and as long as it holds a valid piece the job cannot end and `fn` cannot change.
#include "app.h"
#include <immintrin.h>

#define ADD(p, v) __atomic_fetch_add(p, v, __ATOMIC_SEQ_CST)
#define GET(p)    __atomic_load_n(p, __ATOMIC_SEQ_CST)
#define SET(p, v) __atomic_store_n(p, v, __ATOMIC_SEQ_CST)

// each number that changes on a cache line of its own, otherwise the cores keep taking the line away from each other
typedef struct {
    void (*fn)(void *, int); void *ctx;
    _Alignas(64) int64_t ticket;
    _Alignas(64) volatile int open;             // pieces not finished yet
    _Alignas(64) int busy;
} Job;
static Job jobs[2];                             // of par_for(), of spare_for()
static _Alignas(64) volatile int round;         // counts the jobs; the sleepers sleep on it
static _Alignas(64) int asleep;

static int piece(Job *j) {
    int64_t t = GET(&j->ticket);
    if ((int)t >= (int)(t >> 32)) return 0;     // nothing left. Only a look, or the ticket would be full after some days
    t = ADD(&j->ticket, 1);
    int i = (int)t, n = (int)(t >> 32);
    if (i >= n) return 0;
    j->fn(j->ctx, i);
    if (ADD(&j->open, -1) == 1) sys_wake(&j->open);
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
        while (piece(jobs) || piece(jobs + 1)) ;        // after every piece the picture is asked first
        if (soon(&round, seen)) continue;
        ADD(&asleep, 1);
        sys_sleep_on(&round, seen);
        ADD(&asleep, -1);
    }
}

void pool_init(int n) {
    while (--n > 0) sys_thread(worker, 0);
}

static void share(Job *j, int n, void (*fn)(void *, int), void *ctx) {
    if (n <= 0) return;
    // a piece that calls par_for() itself, or a second thread at the same time: do it alone
    if (n == 1 || __atomic_exchange_n(&j->busy, 1, __ATOMIC_SEQ_CST)) {
        for (int i = 0; i < n; i++) fn(ctx, i);
        return;
    }
    j->fn = fn;
    j->ctx = ctx;
    SET(&j->open, n);
    SET(&j->ticket, (int64_t)n << 32);
    ADD(&round, 1);
    if (GET(&asleep)) sys_wake(&round);
    while (piece(j)) ;
    for (int left; (left = GET(&j->open)) != 0; )
        if (!soon(&j->open, left)) sys_sleep_on(&j->open, left);
    SET(&j->busy, 0);
}
void par_for(int n, void (*fn)(void *, int), void *ctx) { share(jobs, n, fn, ctx); }
void spare_for(int n, void (*fn)(void *, int), void *ctx) { share(jobs + 1, n, fn, ctx); }

void fast_floats(void) { _mm_setcsr(_mm_getcsr() | 0x8040); }   // flush to zero, denormals are zero
