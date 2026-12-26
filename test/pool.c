// pool.c - does src/pool.c do every piece of every job exactly once? Hundreds of thousands of short jobs, some of
// them calling par_for() again from inside, and a second thread that calls spare_for(), now and then par_for(), at the same
// time. Then: what does it cost?
//   gcc -O2 -Isrc -o /tmp/pool test/pool.c src/pool.c -pthread && /tmp/pool          (Linux)
#define _GNU_SOURCE
#include "app.h"
#include <linux/futex.h>
#include <pthread.h>
#include <stdio.h>
#include <sys/syscall.h>
#include <time.h>
#include <unistd.h>

void sys_sleep_on(volatile int *p, int seen) { syscall(SYS_futex, p, FUTEX_WAIT_PRIVATE, seen, 0, 0, 0); }
void sys_wake(volatile int *p) { syscall(SYS_futex, p, FUTEX_WAKE_PRIVATE, 1 << 30, 0, 0, 0); }
static void (*body)(void *);
static void *begin(void *p) { body(p); return 0; }
void sys_thread(void (*fn)(void *), void *arg) { pthread_t t; body = fn; pthread_create(&t, 0, begin, arg); }
static double secs(clockid_t c) { struct timespec t; clock_gettime(c, &t); return (double)t.tv_sec + (double)t.tv_nsec * 1e-9; }
double now(void) { return secs(CLOCK_MONOTONIC); }

static int hit[2][5000];
static long bad, jobs[2];
static void one(void *c, int i) { __atomic_fetch_add((int *)c + i, 1, __ATOMIC_RELAXED); }
static void three(void *c, int i) { par_for(3, one, (int *)c + 3 * i); }
static void nothing(void *c, int i) { (void)c; (void)i; }

static void *many(void *who) {
    int me = who != 0;
    unsigned r = 1u + (unsigned)me;
    for (double end = now() + 5; now() < end; jobs[me]++) {
        r = r * 1103515245 + 12345;
        int inside = (r >> 28) % 4 == 0, n = 1 + (int)((r >> 16) % ((r >> 12) % 10 ? 12 : 1600));
        (me && r >> 30 ? spare_for : par_for)(n, inside ? three : one, hit[me]);
        for (int i = 0; i < n * (inside ? 3 : 1); i++) { bad += hit[me][i] != 1; hit[me][i] = 0; }
    }
    return 0;
}

int main(void) {
    pthread_t t;
    pool_init(4);
    pthread_create(&t, 0, many, hit);
    many(0);
    pthread_join(t, 0);
    printf("%ld and %ld jobs, pieces not done exactly once: %ld\n", jobs[0], jobs[1], bad);
    double row = 1, pause = 1, a;
    for (int i = 0; i < 20000; i++) { a = now(); par_for(4, nothing, 0); a = now() - a; if (a < row) row = a; }
    for (int i = 0; i < 200; i++) { usleep(3000); a = now(); par_for(4, nothing, 0); a = now() - a; if (a < pause) pause = a; }
    double used = secs(CLOCK_PROCESS_CPUTIME_ID);
    sleep(1);
    printf("an empty job takes %.1f microseconds, %.1f after a pause; a second of doing nothing %.0f\n", row * 1e6, pause * 1e6, (secs(CLOCK_PROCESS_CPUTIME_ID) - used) * 1e6);
    return bad != 0;
}
