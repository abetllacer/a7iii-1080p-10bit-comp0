/*
 * m3hd60_c16_probe.c: 4-block (8-byte) stock-timing isolation probe for APS-C 60p -> c16 (0x4c).
 * Target: Sony ILCE-7M3 firmware 4.04 ONLY (NTSC).
 *
 * Patches ONLY:
 *   1. pipe1_flag_getter_ret1 @ 0x63957624 (4B) -> Pipeline 1 ON
 *   2. s35_60p_mode_id_c16    @ 0x63d42274 (2B) -> 0x32 -> 0x4c (c16)
 *   3. k2_guard_noforce       @ 0x6433cd5e (1B) -> 0x00 -> 0x40 (no forced restart)
 *   4. k2_dfe_log_en          @ 0x6404d242 (1B) -> 0x00 -> 0x0f (DFE camlog)
 *
 * Leaves ALL c16 timing/DFE tables 100% STOCK (29.97p: SGC_V=2640, VdNum=2, DRV_H=880, OutSGC=818, TrsSub=2639).
 * Purpose: bisect whether CamCore Start Error 0x820a is caused by 59.94p timing overclock vs 0x4c-in-60p pipeline setup.
 *
 * RAM-only, G+0x3c read-only (refuses unless 00).
 */

typedef unsigned char u8;
typedef unsigned short u16;
typedef unsigned int u32;
typedef unsigned long long u64;

#define O_RDONLY 0
#define O_WRONLY 1
#define O_RDWR   2
#define O_CREAT  64
#define O_EXCL   128
#define EEXIST   17

#define NR_read      3
#define NR_write     4
#define NR_open      5
#define NR_close     6
#define NR_fsync     118
#define NR_pread64   180
#define NR_pwrite64  181
#define NR_getpid    20
#define NR_geteuid32 201

#define PHYS_DELTA   0x60000000u
#define AVCAM_PHYS   0x035c6000u
#define G3C_VA       0x6433ccacu

static inline long sc3(long n, long a, long b, long c)
{
    register long r7 __asm__("r7") = n;
    register long r0 __asm__("r0") = a;
    register long r1 __asm__("r1") = b;
    register long r2 __asm__("r2") = c;
    __asm__ volatile("svc #0" : "+r"(r0) : "r"(r1), "r"(r2), "r"(r7) : "memory");
    return r0;
}

static inline long sc6(long n, long a, long b, long c, long d, long e, long f)
{
    register long r7 __asm__("r7") = n;
    register long r0 __asm__("r0") = a;
    register long r1 __asm__("r1") = b;
    register long r2 __asm__("r2") = c;
    register long r3 __asm__("r3") = d;
    register long r4 __asm__("r4") = e;
    register long r5 __asm__("r5") = f;
    __asm__ volatile("svc #0"
                     : "+r"(r0)
                     : "r"(r1), "r"(r2), "r"(r3), "r"(r4), "r"(r5), "r"(r7)
                     : "memory");
    return r0;
}

static int sys_open(const char *p, int flags, int mode) { return (int)sc3(NR_open, (long)p, flags, mode); }
static void sys_close(int fd) { sc3(NR_close, fd, 0, 0); }
static int sys_pread64(int fd, void *buf, u32 n, u64 off)
{
    return (int)sc6(NR_pread64, fd, (long)buf, (long)n, 0, (long)(u32)(off & 0xffffffffu), (long)(u32)(off >> 32));
}
static int sys_pwrite64(int fd, const void *buf, u32 n, u64 off)
{
    return (int)sc6(NR_pwrite64, fd, (long)buf, (long)n, 0, (long)(u32)(off & 0xffffffffu), (long)(u32)(off >> 32));
}

static int out_fd = -1;
static char obuf[4096];
static u32 olen = 0, out_total = 0;

static void flush(void)
{
    if (out_fd >= 0 && olen > 0) {
        sc3(NR_write, out_fd, (long)obuf, (long)olen);
        out_total += olen;
        olen = 0;
    }
}
static void pc(char c) { if (olen >= sizeof(obuf)) flush(); obuf[olen++] = c; }
static void ps(const char *s) { while (*s) pc(*s++); }
static void nl(void) { pc('\n'); }
static void px(u32 v)
{
    static const char h[] = "0123456789abcdef";
    ps("0x");
    for (int i = 28; i >= 0; i -= 4) pc(h[(v >> i) & 0xfu]);
}
static void pbytes(const u8 *b, u32 n)
{
    static const char h[] = "0123456789abcdef";
    for (u32 i = 0; i < n; i++) { pc(h[b[i] >> 4]); pc(h[b[i] & 0xfu]); }
}
static int mem_eq(const u8 *a, const u8 *b, u32 n)
{
    for (u32 i = 0; i < n; i++) if (a[i] != b[i]) return 0;
    return 1;
}

static int mem_fd = -1;
static int pread_all(u32 phys, u8 *buf, u32 n)
{
    u32 got = 0;
    while (got < n) {
        int r = sys_pread64(mem_fd, buf + got, n - got, (u64)phys + got);
        if (r <= 0) return -1;
        got += (u32)r;
    }
    return 0;
}
static int pwrite_all(u32 phys, const u8 *buf, u32 n)
{
    u32 put = 0;
    while (put < n) {
        int r = sys_pwrite64(mem_fd, buf + put, n - put, (u64)phys + put);
        if (r <= 0) return -1;
        put += (u32)r;
    }
    return 0;
}

struct block { const char *name; u32 va; u32 len; const u8 *stock; const u8 *target; };

static const u8 LIROHDR[16] = {
    0x0a, 0x00, 0x00, 0xea, 0x4f, 0x52, 0x49, 0x4c,
    0x04, 0x00, 0x00, 0x00, 0x44, 0x60, 0x5c, 0x63
};
static const u8 S35_60P_CTX[4]   = { 0x18, 0xbb, 0x04, 0x2b };
static const u8 GET_STOCK[4]     = { 0x01, 0x4b, 0x7b, 0x44 };
static const u8 GET_TARGET[4]    = { 0x01, 0x20, 0x70, 0x47 };
static const u8 S35_60P_STOCK[2] = { 0x32, 0x20 };
static const u8 S35_60P_TARGET[2]= { 0x4c, 0x20 };
static const u8 GUARD_STOCK[1]   = { 0x00 };
static const u8 GUARD_TARGET[1]  = { 0x40 };
static const u8 DFELOG_STOCK[1]  = { 0x00 };
static const u8 DFELOG_TARGET[1] = { 0x0f };

#define N_BLOCKS 4
static const struct block BLK[N_BLOCKS] = {
    {"pipe1_flag_getter_ret1", 0x63957624u, 4, GET_STOCK,     GET_TARGET},
    {"s35_60p_mode_id_c16",    0x63d42274u, 2, S35_60P_STOCK, S35_60P_TARGET},
    {"k2_guard_noforce",       0x6433cd5eu, 1, GUARD_STOCK,   GUARD_TARGET},
    {"k2_dfe_log_en",          0x6404d242u, 1, DFELOG_STOCK,  DFELOG_TARGET},
};

enum { ST_UNREAD = 0, ST_STOCK = 1, ST_TARGET = 2, ST_OTHER = 3 };

static void read_blocks(int st[N_BLOCKS])
{
    u8 cur[8];
    for (int i = 0; i < N_BLOCKS; i++) {
        if (pread_all(BLK[i].va - PHYS_DELTA, cur, BLK[i].len) < 0) st[i] = ST_UNREAD;
        else if (mem_eq(cur, BLK[i].stock, BLK[i].len)) st[i] = ST_STOCK;
        else if (mem_eq(cur, BLK[i].target, BLK[i].len)) st[i] = ST_TARGET;
        else st[i] = ST_OTHER;
        ps("block "); ps(BLK[i].name); ps(" va "); px(BLK[i].va); ps(" now ");
        if (st[i] == ST_UNREAD) ps("UNREAD");
        else pbytes(cur, BLK[i].len);
        ps(st[i] == ST_STOCK ? "  STOCK" : st[i] == ST_TARGET ? "  TARGET" : "  OTHER");
        nl();
    }
}

static void verdict(const int st[N_BLOCKS])
{
    int s = 0, t = 0;
    for (int i = 0; i < N_BLOCKS; i++) { if (st[i] == ST_STOCK) s++; else if (st[i] == ST_TARGET) t++; }
    if (s == N_BLOCKS) ps("VERDICT READY (stock)\n");
    else if (t == N_BLOCKS) ps("VERDICT READY (c16_stock_probe applied)\n");
    else if (s + t == N_BLOCKS) ps("VERDICT MIXED (some blocks stock, some target)\n");
    else ps("VERDICT NOT READY (unexpected bytes)\n");
}

__attribute__((constructor, used)) static void m3hd60_c16_probe_main(void)
{
    static const char *const paths[2] = { "/tmp_network/m3og_result.txt", "/tmp/jiritsu/m3og_result.txt" };
    for (int i = 0; i < 2 && out_fd < 0; i++) {
        int fd = sys_open(paths[i], O_WRONLY | O_CREAT | O_EXCL, 0644);
        if (fd == -EEXIST) return;
        if (fd >= 0) out_fd = fd;
    }
    if (out_fd < 0) return;

    ps("m3og m3hd60_c16_probe level test2 for ILCE-7M3 4.04\n");
    ps("euid "); px((u32)sc3(NR_geteuid32, 0, 0, 0));
    ps(" pid "); px((u32)sc3(NR_getpid, 0, 0, 0)); nl();

    mem_fd = sys_open("/dev/mem", O_RDWR, 0);
    if (mem_fd < 0) { ps("!! no /dev/mem\nVERDICT NOT READY (no /dev/mem)\nNOT DONE: no /dev/mem\n"); goto done; }

    u8 buf[16];
    if (pread_all(AVCAM_PHYS, buf, 16) < 0 || !mem_eq(buf, LIROHDR, 16)) {
        ps("!! LIRO mismatch\nVERDICT NOT READY\nNOT DONE: LIRO mismatch\n"); goto close_mem;
    }
    u8 g3c = 0xff;
    if (pread_all(G3C_VA - PHYS_DELTA, &g3c, 1) < 0 || g3c != 0x00) {
        ps("!! G+0x3c not 00\nVERDICT NOT READY\nNOT DONE: G+0x3c\n"); goto close_mem;
    }
    ps("g3c va "); px(G3C_VA); ps(" now "); pbytes(&g3c, 1); nl();

    if (pread_all(0x63d4222au - PHYS_DELTA, buf, 4) < 0 || !mem_eq(buf, S35_60P_CTX, 4)) {
        ps("!! ctx mismatch\nVERDICT NOT READY\nNOT DONE: ctx mismatch\n"); goto close_mem;
    }

    int st[N_BLOCKS];
    read_blocks(st);
    verdict(st);

    for (int i = 0; i < N_BLOCKS; i++) {
        if (st[i] != ST_STOCK && st[i] != ST_TARGET) {
            ps("NOT DONE: unexpected bytes\n"); goto close_mem;
        }
    }
    int nw = 0, nbytes = 0, fail = 0;
    for (int i = 0; i < N_BLOCKS; i++) {
        if (st[i] != ST_STOCK) continue;
        u8 rb[8];
        if (pwrite_all(BLK[i].va - PHYS_DELTA, BLK[i].target, BLK[i].len) < 0 ||
            pread_all(BLK[i].va - PHYS_DELTA, rb, BLK[i].len) < 0 || !mem_eq(rb, BLK[i].target, BLK[i].len)) {
            fail = 1; break;
        }
        nw++; nbytes += (int)BLK[i].len;
    }
    if (fail) { ps("NOT DONE: write failed (pull battery 10 s)\n"); goto close_mem; }
    ps("after:\n");
    read_blocks(st);
    verdict(st);
    u8 g3c_after = 0xff;
    int ok = pread_all(G3C_VA - PHYS_DELTA, &g3c_after, 1) == 0 && g3c_after == 0x00;
    for (int i = 0; i < N_BLOCKS; i++) if (st[i] != ST_TARGET) ok = 0;
    if (!ok) ps("NOT DONE: final check failed\n");
    else if (nw == 0) ps("NOTHING TO DO (already applied, G+0x3c still 00)\n");
    else { ps("DONE: "); px((u32)nbytes); ps(" bytes written in "); px((u32)nw); ps(" blocks, each read back; final read-back OK, G+0x3c still 00\n"); }

close_mem:
    sys_close(mem_fd);
done:
    ps("== done, bytes before this line: "); px(out_total + olen); nl();
    flush();
    sc3(NR_fsync, out_fd, 0, 0);
    sys_close(out_fd);
}
