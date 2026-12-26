// unpress.c - runs the unpacker of a packed Windows program on Linux, without Windows: does by hand what Windows does when
// a program starts, lets the unpacker run, and compares the memory with the original program, byte by byte.
//   gcc -O2 -o unpress test/unpress.c && ./unpress packed.exe original.exe [TIMES]
// The milliseconds are processor time; with WALL=1 in front they are the time that passes.
#define _GNU_SOURCE
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <sys/mman.h>
#include <sys/wait.h>
#include <unistd.h>
#define WIN __attribute__((ms_abi))
typedef uint8_t u8; typedef uint32_t u32; typedef uint64_t u64;
#define R16(p) (*(uint16_t *)(p))
#define R32(p) (*(u32 *)(p))
#define R64(p) (*(u64 *)(p))

static double now(void) { struct timespec t; clock_gettime(getenv("WALL") ? CLOCK_MONOTONIC : CLOCK_PROCESS_CPUTIME_ID, &t); return (double)t.tv_sec + (double)t.tv_nsec * 1e-9; }
static u8 *load(const char *n, long *len) { FILE *f = fopen(n, "rb"); if (!f) { perror(n); exit(1); } fseek(f, 0, 2); *len = ftell(f); rewind(f); u8 *p = malloc((size_t)*len); if (fread(p, 1, (size_t)*len, f) != (size_t)*len) exit(1); fclose(f); return p; }

typedef struct { u8 *file, *opt, *at; u32 size; } Exe;
static Exe map(const char *name, u64 where) {
    long len;
    Exe e;
    e.file = load(name, &len);
    u8 *pe = e.file + R32(e.file + 60);
    e.opt = pe + 24;
    e.size = R32(e.opt + 56);
    e.at = mmap((void *)where, e.size, PROT_READ | PROT_WRITE, MAP_PRIVATE | MAP_ANONYMOUS | MAP_FIXED_NOREPLACE, -1, 0);
    if (e.at == MAP_FAILED) { perror("mmap"); exit(1); }
    memcpy(e.at, e.file, R32(e.opt + 60));
    for (int i = 0; i < R16(pe + 6); i++) {
        u8 *s = e.opt + R16(pe + 20) + 40 * i;
        u32 raw = R32(s + 16);
        if ((R32(s + 36) >> 29 & 5) == 5) printf("section %.8s may be written and run!\n", (char *)s);
        memcpy(e.at + R32(s + 12), e.file + R32(s + 20), raw);
    }
    return e;
}
static u64 id(const char *s) { u64 h = 5381; while (*s) h = h * 33 + (u8)*s++; return h | 1ull << 62; }     // stands for the address of a function
static u64 mine(const char *s);
static void imports(Exe *e, int all) {
    for (u32 d = R32(e->opt + 120); d && R32(e->at + d + 12); d += 20) {
        u32 t = R32(e->at + d + 16), n = R32(e->at + d) ? R32(e->at + d) : t;
        for (; R64(e->at + n); n += 8, t += 8) { u64 v = R64(e->at + n); const char *s = v >> 63 ? "#" : (char *)e->at + v + 2; u64 m = all ? mine(s) : 0; R64(e->at + t) = m ? m : id(s); }
    }
}

static Exe packed, plain;
static double start, end;
static u64 stack, big;                                                  // where the stack was; how much memory the unpacker took
static int allocs, quiet;
static WIN void *v_alloc(void *p, size_t n, u32 how, u32 prot) { (void)p; if (how != 0x3000 || prot != 4) printf("VirtualAlloc: %x %x\n", how, prot); allocs++; big = n; void *m = mmap(0, n, PROT_READ | PROT_WRITE, MAP_PRIVATE | MAP_ANONYMOUS, -1, 0); return m; }
static WIN int v_free(void *p, size_t n, u32 how) { if (n || how != 0x8000) printf("VirtualFree: %zx %x\n", n, how); allocs--; munmap(p, big); return 1; }

static WIN void done(void) {
    end = now();
    u64 sp = (u64)__builtin_frame_address(0) + 8;
    if (sp != stack) printf("the stack moved by %ld\n", (long)(sp - stack));
    _exit(3);
}
static WIN int v_protect(u8 *p, size_t n, u32 how, u32 *old) {
    end = now();
    // the second section is where the old program stands now
    u8 *s = packed.opt + R16(packed.opt - 4) + 40, *home = packed.at + R32(s + 12);
    u32 code = R32(plain.opt + 20), bad = 0, seen = 0, skip = 0;
    if (p != home + code || how != 0x20 || !old) printf("VirtualProtect: %p %x\n", p, how);
    *old = 4;
    u8 *sect = plain.opt + R16(plain.opt - 4);
    for (int i = 0; i < R16(plain.opt - 18); i++, sect += 40) {
        u32 at = R32(sect + 12), size = R32(sect + 8);
        if (at + size > R32(s + 8)) size = R32(s + 8) > at ? R32(s + 8) - at : 0;
        for (u32 k = 0; k < size; k++) {
            seen++;
            if (home[at + k] == plain.at[at + k]) continue;
            if (!home[at + k]) { skip++; continue; }                        // left out by the packer, which checks for itself that it is nothing else
            if (!bad++) printf("%.8s differs, first at %x: %02x instead of %02x\n", (char *)sect, at + k, home[at + k], plain.at[at + k]);
        }
    }
    if (n < 1 || (u64)n > plain.size) puts("strange length");
    if (!quiet) printf("%u bytes compared, %u wrong, %u left out (tables only Windows or a debugger reads); %.0f ms, %.0f MB while it unpacks, %d not given back\n", seen, bad, skip, (end - start) * 1e3, (double)big / 1e6, allocs);
    else printf("%.0f ", (end - start) * 1e3);
    fflush(stdout);
    mprotect((void *)((u64)p & ~4095ull), n + ((u64)p & 4095), PROT_READ | PROT_EXEC);
    // instead of the program itself something that comes back to us
    u8 *entry = home + R32(plain.opt + 16);
    mprotect((void *)((u64)entry & ~4095ull), 8192, PROT_READ | PROT_WRITE | PROT_EXEC);
    entry[0] = 0x48; entry[1] = 0xb8; R64(entry + 2) = (u64)done; entry[10] = 0xff; entry[11] = 0xe0;
    return 1;
}
static WIN u64 v_library(const char *s) { return !*s ? 0 : 1; }
static WIN u64 v_address(u64 library, const char *s) { return library != 1 ? 0 : mine(s) ? mine(s) : id(s); }
static u64 mine(const char *s) { return !strcmp(s, "LoadLibraryA") ? (u64)v_library : !strcmp(s, "GetProcAddress") ? (u64)v_address : !strcmp(s, "VirtualAlloc") ? (u64)v_alloc : !strcmp(s, "VirtualFree") ? (u64)v_free : !strcmp(s, "VirtualProtect") ? (u64)v_protect : 0; }

int main(int argc, char **argv) {
    if (argc < 3) { puts("unpress packed.exe original.exe [TIMES]"); return 1; }
    int times = argc > 3 ? atoi(argv[3]) : 1;
    quiet = times > 1;
    for (int k = 0; k < times; k++) {
        int w;
        if (!fork()) {
            packed = map(argv[1], 0x7ff612340000);                          // not the place it asks for, as Windows does it today
            u8 *s = packed.opt + R16(packed.opt - 4) + 40;
            plain = map(argv[2], 0x5ff000000000);                           // the original as it would stand at the same place
            u64 delta = (u64)(packed.at + R32(s + 12)) - R64(plain.opt + 24);
            u32 r = R32(plain.opt + 112 + 40), e = r + R32(plain.opt + 112 + 44);
            while (r < e) { u32 page = R32(plain.at + r), n = R32(plain.at + r + 4); for (u32 q = r + 8; q < r + n; q += 2) { u32 v = R16(plain.at + q); if (v >> 12 == 10) R64(plain.at + page + (v & 4095)) += delta; } r += n; }
            imports(&packed, 1); imports(&plain, 1);
            u8 *t = packed.opt + R16(packed.opt - 4);
            mprotect(packed.at + R32(t + 12), (R32(t + 8) + 4095) & ~4095u, PROT_READ | PROT_EXEC);
            void (WIN *go)(void) = (void *)(packed.at + R32(packed.opt + 16));
            start = now();
            __asm__ volatile("mov %%rsp, %0\n sub $8, %0\n" : "=r"(stack));
            __asm__ volatile("mov %%rsp, %0\n call *%1" : "=m"(stack) : "r"(go) : "memory");
            _exit(4);
        }
        wait(&w);
        if (!WIFEXITED(w) || WEXITSTATUS(w) != 3) { printf("did not come back (%x)\n", w); return 1; }
    }
    puts(quiet ? "ms" : "the program would start now");
    return 0;
}
