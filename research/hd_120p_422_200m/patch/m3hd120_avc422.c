/*
 * m3hd120_avc422.c: RAM-only XAVC S HD 120p 100M (1920x1080, mode id 0x18) H.264 High 4:2:2 10-bit
 *                   encoder profile at a 200 Mbps target, for ILCE-7M3 4.04. EXPERIMENT.
 *                   comp stays 1; no YC / VFX / AIC / sensor blocks. Encoder rows only.
 *
 * Five blocks: avc_start (6 B), bitrate (4 B), cpb1 (1 B), cpb2 (1 B), create_ch (6 B).
 * Bytes 4-5 of avc_start / create_ch: 120p stock is 01 07 (24-60p are 05 07). Every proven 4:2:2
 * patch clears bit 0 of both (05 07 -> 04 06), so this variant writes 00 06 (hypothesis, variant A).
 *
 * MODE=0 dump    : read-only, pwrite64 is not compiled in
 * MODE=1 apply   (K2 step name "test2"): stock -> target, each block read back, rollback on any failure
 * MODE=2 putback : target -> stock, each block read back
 */
#ifndef MODE
#error "build with -DMODE=0 (dump), 1 (apply) or 2 (putback)"
#endif
#if MODE == 0
#define STEP "dump"
#elif MODE == 1
#define STEP "test2"   /* the K2 transport names the write step "test2" (launcher maps apply -> test2) */
#elif MODE == 2
#define STEP "putback"
#else
#error "MODE must be 0, 1 or 2"
#endif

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

#define NR_read     3
#define NR_write    4
#define NR_open     5
#define NR_close    6
#define NR_fsync    118
#define NR_pread64  180
#define NR_pwrite64 181
#define NR_getpid   20
#define NR_geteuid32 201

#define PHYS_DELTA  0x60000000u
#define AVCAM_PHYS  0x035c6000u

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

static int sys_open(const char *p, int flags, int mode)
{
    return (int)sc3(NR_open, (long)p, flags, mode);
}

static void sys_close(int fd)
{
    sc3(NR_close, fd, 0, 0);
}

static int sys_pread64(int fd, void *buf, u32 n, u64 off)
{
    u32 lo = (u32)(off & 0xffffffffu);
    u32 hi = (u32)(off >> 32);
    return (int)sc6(NR_pread64, fd, (long)buf, (long)n, 0, (long)lo, (long)hi);
}

#if MODE != 0
static int sys_pwrite64(int fd, const void *buf, u32 n, u64 off)
{
    u32 lo = (u32)(off & 0xffffffffu);
    u32 hi = (u32)(off >> 32);
    return (int)sc6(NR_pwrite64, fd, (long)buf, (long)n, 0, (long)lo, (long)hi);
}

#endif

static int out_fd = -1;
static char obuf[4096];
static u32 olen = 0;
static u32 out_total = 0;

static void flush(void)
{
    if (out_fd >= 0 && olen > 0) {
        sc3(NR_write, out_fd, (long)obuf, (long)olen);
        out_total += olen;
        olen = 0;
    }
}

static void pc(char c)
{
    if (olen >= sizeof(obuf)) flush();
    obuf[olen++] = c;
}

static void ps(const char *s)
{
    while (*s) pc(*s++);
}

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
    for (u32 i = 0; i < n; i++) {
        pc(h[b[i] >> 4]);
        pc(h[b[i] & 0xfu]);
    }
}

static int mem_eq(const u8 *a, const u8 *b, u32 n)
{
    for (u32 i = 0; i < n; i++) {
        if (a[i] != b[i]) return 0;
    }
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

#if MODE != 0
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

#endif

struct block {
    const char *name;
    u32 va;
    u32 len;
    const u8 *stock;
    const u8 *target;
};

/* read-only identity checks: bytes around the blocks that must equal the 4.04 file */
struct ctx {
    const char *name;
    u32 va;
    u32 len;
    const u8 *want;
};

static const u8 LIROHDR[16] = {
    0x0a, 0x00, 0x00, 0xea, 0x4f, 0x52, 0x49, 0x4c,
    0x04, 0x00, 0x00, 0x00, 0x44, 0x60, 0x5c, 0x63
};

/* avc row @ 0x63e342ac: type 4, 1920x1080, fps code 6 (120p), class 0x0b (100M), mode id 0x18 */
static const u8 ROW_CTX[0x1c] = {
    0x04, 0x00, 0x00, 0x00, 0x80, 0x07, 0x38, 0x04, 0xff, 0xff, 0xff, 0xff, 0x06, 0x00, 0x00, 0x00,
    0x00, 0x00, 0x00, 0x00, 0x0b, 0x00, 0x00, 0x00, 0x18, 0x00, 0x00, 0x00
};
/* create_ch row: class 0x0b, mode id 0x18, 1920x1080 (the 16 bytes before the 6-byte block) */
static const u8 CH_CTX[0x10] = {
    0x00, 0x00, 0x00, 0x00, 0x0b, 0x00, 0x00, 0x00, 0x18, 0x00, 0x00, 0x00, 0x80, 0x07, 0x38, 0x04
};

static const u8 AVC_STOCK[6]  = { 0x64, 0x33, 0x01, 0x00, 0x01, 0x07 }; /* High, L5.1, 4:2:0, 8-bit */
static const u8 AVC_TARGET[6] = { 0x7a, 0x33, 0x02, 0x01, 0x00, 0x06 }; /* High 4:2:2, L5.1, 4:2:2, 10-bit */
static const u8 BR_STOCK[4]   = { 0x68, 0x20, 0x17, 0x00 };             /* 1515624 x 64 = 97 Mbps */
static const u8 BR_TARGET[4]  = { 0x08, 0xaf, 0x2f, 0x00 };             /* 3125000 x 64 = 200 Mbps */
static const u8 CPB1_STOCK[1] = { 0x07 };
static const u8 CPB1_TARGET[1]= { 0x08 };                               /* same value as the proven 194M rows */
static const u8 CPB2_STOCK[1] = { 0x05 };
static const u8 CPB2_TARGET[1]= { 0x06 };
static const u8 CH_STOCK[6]   = { 0x00, 0x01, 0x01, 0x02, 0x01, 0x07 };
static const u8 CH_TARGET[6]  = { 0x01, 0x02, 0x01, 0x02, 0x00, 0x06 };

#define N_CTX 2
static const struct ctx CTX[N_CTX] = {
    {"avc_row_hd_120p_100m", 0x63e342acu, sizeof(ROW_CTX), ROW_CTX},
    {"create_ch_hd_120p_ctx", 0x63e38ad4u, sizeof(CH_CTX),  CH_CTX},
};

#define N_BLOCKS 5
static const struct block BLK[N_BLOCKS] = {
    {"avc_start_hd_120p_100m", 0x63e342d1u, 6, AVC_STOCK,  AVC_TARGET},
    {"avc_bitrate_hd_120p",    0x63e342e4u, 4, BR_STOCK,   BR_TARGET},
    {"avc_cpb1_hd_120p",       0x63e342e8u, 1, CPB1_STOCK, CPB1_TARGET},
    {"avc_cpb2_hd_120p",       0x63e342f0u, 1, CPB2_STOCK, CPB2_TARGET},
    {"create_ch_hd_120p_100m", 0x63e38ae4u, 6, CH_STOCK,   CH_TARGET},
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
        ps(st[i] == ST_STOCK ? "  STOCK" : st[i] == ST_TARGET ? "  avc422" : "  OTHER");
        nl();
    }
}

static void verdict(const int st[N_BLOCKS])
{
    int s = 0, t = 0;
    for (int i = 0; i < N_BLOCKS; i++) {
        if (st[i] == ST_STOCK) s++;
        else if (st[i] == ST_TARGET) t++;
    }
    if (s == N_BLOCKS) ps("VERDICT READY (stock)\n");
    else if (t == N_BLOCKS) ps("VERDICT READY (avc422 applied)\n");
    else if (s + t == N_BLOCKS) ps("VERDICT MIXED (some blocks stock, some avc422)\n");
    else ps("VERDICT NOT READY (unexpected bytes)\n");
}

__attribute__((constructor, used)) static void m3hd120_main(void)
{
    static const char *const paths[2] = {
        "/tmp_network/m3og_result.txt",
        "/tmp/jiritsu/m3og_result.txt"
    };
    for (int i = 0; i < 2 && out_fd < 0; i++) {
        int fd = sys_open(paths[i], O_WRONLY | O_CREAT | O_EXCL, 0644);
        if (fd == -EEXIST) return;
        if (fd >= 0) out_fd = fd;
    }
    if (out_fd < 0) return;

    ps("m3og m3hd120_avc422 level " STEP " for ILCE-7M3 4.04\n");
    ps("euid "); px((u32)sc3(NR_geteuid32, 0, 0, 0));
    ps(" pid "); px((u32)sc3(NR_getpid, 0, 0, 0)); nl();

#if MODE == 0
    mem_fd = sys_open("/dev/mem", O_RDONLY, 0);
#else
    mem_fd = sys_open("/dev/mem", O_RDWR, 0);
#endif
    if (mem_fd < 0) {
        ps("!! no /dev/mem "); px((u32)mem_fd); nl();
        ps("VERDICT NOT READY (no /dev/mem)\n");
#if MODE != 0
        ps("NOT DONE: no /dev/mem\n");
#endif
        goto done;
    }

    u8 buf[0x20];
    if (pread_all(AVCAM_PHYS, buf, 16) < 0 || !mem_eq(buf, LIROHDR, 16)) {
        ps("!! LIRO header mismatch\nVERDICT NOT READY (firmware identity)\n");
#if MODE != 0
        ps("NOT DONE: firmware identity mismatch\n");
#endif
        goto close_mem;
    }
    ps("lirohdr phys "); px(AVCAM_PHYS); ps(" SAME as the 4.04 file\n");

    for (int i = 0; i < N_CTX; i++) {
        int ok = pread_all(CTX[i].va - PHYS_DELTA, buf, CTX[i].len) == 0 && mem_eq(buf, CTX[i].want, CTX[i].len);
        ps("context "); ps(CTX[i].name); ps(" va "); px(CTX[i].va);
        ps(ok ? " SAME as the 4.04 file\n" : " DIFFERS from the 4.04 file\n");
        if (!ok) {
            ps("!! row context is not HD 120p 100M\nVERDICT NOT READY (row context)\n");
#if MODE != 0
            ps("NOT DONE: row context mismatch\n");
#endif
            goto close_mem;
        }
    }

    int st[N_BLOCKS];
    read_blocks(st);
    verdict(st);

#if MODE != 0
    for (int i = 0; i < N_BLOCKS; i++) {
        if (st[i] != ST_STOCK && st[i] != ST_TARGET) {
            ps("NOT DONE: unexpected bytes in "); ps(BLK[i].name); nl();
            goto close_mem;
        }
    }
    {
        int written[N_BLOCKS];
        int nw = 0, nbytes = 0, fail = 0;
        for (int i = 0; i < N_BLOCKS; i++) {
            written[i] = 0;
#if MODE == 1
            const int from = ST_STOCK; const u8 *to = BLK[i].target;
#else
            const int from = ST_TARGET; const u8 *to = BLK[i].stock;
#endif
            if (st[i] != from) continue;
            u8 rb[8];
            if (pwrite_all(BLK[i].va - PHYS_DELTA, to, BLK[i].len) < 0 ||
                pread_all(BLK[i].va - PHYS_DELTA, rb, BLK[i].len) < 0 || !mem_eq(rb, to, BLK[i].len)) {
                written[i] = 1;   /* may be partly written: roll it back too */
                fail = 1;
                break;
            }
            written[i] = 1; nw++; nbytes += (int)BLK[i].len;
        }
        if (fail) {
            int undo_ok = 1;
            for (int i = 0; i < N_BLOCKS; i++) {
                if (!written[i]) continue;
#if MODE == 1
                const u8 *back = BLK[i].stock;
#else
                const u8 *back = BLK[i].target;
#endif
                u8 rb[8];
                if (pwrite_all(BLK[i].va - PHYS_DELTA, back, BLK[i].len) < 0 ||
                    pread_all(BLK[i].va - PHYS_DELTA, rb, BLK[i].len) < 0 || !mem_eq(rb, back, BLK[i].len))
                    undo_ok = 0;
            }
            ps(undo_ok ? "NOT DONE: write or read-back failed, rolled back\n"
                       : "!! UNDO INCOMPLETE: pull the battery for 10 s\n");
            goto close_mem;
        }
        if (nw == 0) ps("NOTHING TO DO\n");
        else {
            ps("DONE: "); px((u32)nbytes); ps(" bytes written in "); px((u32)nw); ps(" blocks, each read back\n");
        }
        ps("after:\n");
        read_blocks(st);
        verdict(st);
    }
#endif

close_mem:
    sys_close(mem_fd);
done:
    ps("== done, bytes before this line: ");
    px(out_total + olen);
    nl();
    flush();
    sc3(NR_fsync, out_fd, 0, 0);
    sys_close(out_fd);
}
