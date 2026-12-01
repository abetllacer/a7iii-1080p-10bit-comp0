/*
 * m3enc_if2.c: RAM-only, encoder-only InputFormat 2 (10-bit compressed YC) probe for ILCE-7M3 4.04.
 *              Two 4-byte code patches in sfmc_enc_codec_video; the YC producer stays stock.
 *              Expected: garbled clip or encoder error (8-bit AIC data read as 10-bit compressed).
 *
 * MODE_APPLY=1 -> apply patches in RAM via /dev/mem
 * MODE_APPLY=0 -> putback (restore stock 4.04 bytes in RAM)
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

static int sys_pwrite64(int fd, const void *buf, u32 n, u64 off)
{
    u32 lo = (u32)(off & 0xffffffffu);
    u32 hi = (u32)(off >> 32);
    return (int)sc6(NR_pwrite64, fd, (long)buf, (long)n, 0, (long)lo, (long)hi);
}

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

struct block {
    const char *name;
    u32 va;
    u32 len;
    const u8 *stock;
    const u8 *target;
};

static const u8 LIROHDR[16] = {
    0x0a, 0x00, 0x00, 0xea, 0x4f, 0x52, 0x49, 0x4c,
    0x04, 0x00, 0x00, 0x00, 0x44, 0x60, 0x5c, 0x63
};

/* Encoder-only InputFormat 2 test. Producer untouched (stock 8-bit AIC, comp 1, stock pool).
 * sfmc_enc_codec_video (0x636898d0):
 *   0x63689904 ldrb.w r3,[r1,#0x2f]  -> movs r3,#3; nop   (input_image_compress = 3)
 *   0x63689918 ldrb.w r3,[r1,#0x36]  -> movs r3,#1; nop   (input_image_bit_depth = 1)
 * create_imola_enc_start_param then selects InputFormat 2 (compress 3 requires depth 1).
 * Neither instruction is inside an IT block; the following cmp/cbz do not depend on prior flags. */
static const u8 CMP_STOCK[4]   = { 0x91, 0xf8, 0x2f, 0x30 };
static const u8 CMP_TARGET[4]  = { 0x03, 0x23, 0x00, 0xbf };
static const u8 DEP_STOCK[4]   = { 0x91, 0xf8, 0x36, 0x30 };
static const u8 DEP_TARGET[4]  = { 0x01, 0x23, 0x00, 0xbf };
/* read-only context, never written: chroma constant and the yc row comp cells */
#define N_BLOCKS 2
static const struct block BLK[N_BLOCKS] = {
    {"enc_compress_eq3", 0x63689904u, 4, CMP_STOCK, CMP_TARGET},
    {"enc_depth_eq1",    0x63689918u, 4, DEP_STOCK, DEP_TARGET},
};

enum { ST_UNREAD = 0, ST_STOCK = 1, ST_TARGET = 2, ST_OTHER = 3 };

static void read_blocks(int st[N_BLOCKS], u8 cur[N_BLOCKS][8])
{
    for (int i = 0; i < N_BLOCKS; i++) {
        if (pread_all(BLK[i].va - PHYS_DELTA, cur[i], BLK[i].len) < 0) {
            st[i] = ST_UNREAD;
        } else if (mem_eq(cur[i], BLK[i].stock, BLK[i].len)) {
            st[i] = ST_STOCK;
        } else if (mem_eq(cur[i], BLK[i].target, BLK[i].len)) {
            st[i] = ST_TARGET;
        } else {
            st[i] = ST_OTHER;
        }
        ps("  "); ps(BLK[i].name); ps(" @ "); px(BLK[i].va); ps(" = ");
        if (st[i] == ST_UNREAD) ps("UNREAD");
        else {
            pbytes(cur[i], BLK[i].len);
            if (st[i] == ST_STOCK) ps(" (STOCK)");
            else if (st[i] == ST_TARGET) ps(" (TARGET)");
            else ps(" (OTHER)");
        }
        nl();
    }
}

__attribute__((constructor, used)) static void m3enc_if2_main(void)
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

    ps("m3og m3enc_if2 level ");
#if MODE_APPLY
    ps("test2");
#else
    ps("putback");
#endif
    ps(" for ILCE-7M3 4.04\n");
    ps("euid "); px((u32)sc3(NR_geteuid32, 0, 0, 0));
    ps(" pid "); px((u32)sc3(NR_getpid, 0, 0, 0)); nl();

    mem_fd = sys_open("/dev/mem", O_RDWR, 0);
    if (mem_fd < 0) {
        ps("!! /dev/mem open failed "); px((u32)mem_fd); nl();
        ps("Outcome: NOT DONE (no /dev/mem)\n");
        goto done;
    }

    u8 hdr[16];
    if (pread_all(AVCAM_PHYS, hdr, 16) < 0 || !mem_eq(hdr, LIROHDR, 16)) {
        ps("!! LIRO header mismatch\n");
        ps("Outcome: NOT DONE (firmware identity mismatch)\n");
        goto close_mem;
    }
    ps("LIRO header matches ILCE-7M3 4.04\n");

    int st[N_BLOCKS];
    u8 cur[N_BLOCKS][8];
    ps("before:\n");
    read_blocks(st, cur);

    for (int i = 0; i < N_BLOCKS; i++) {
        if (st[i] != ST_STOCK && st[i] != ST_TARGET) {
            ps("Outcome: NOT DONE (unexpected bytes in ");
            ps(BLK[i].name);
            ps(")\n");
            goto close_mem;
        }
    }

    int written[N_BLOCKS];
    for (int i = 0; i < N_BLOCKS; i++) written[i] = 0;

    int fail = 0, fail_at = -1;
    for (int i = 0; i < N_BLOCKS; i++) {
#if MODE_APPLY
        if (st[i] == ST_STOCK) {
            if (pwrite_all(BLK[i].va - PHYS_DELTA, BLK[i].target, BLK[i].len) < 0) {
                fail = 1; fail_at = i; break;
            }
            u8 rb[8];
            if (pread_all(BLK[i].va - PHYS_DELTA, rb, BLK[i].len) < 0 ||
                !mem_eq(rb, BLK[i].target, BLK[i].len)) {
                fail = 1; fail_at = i; break;
            }
            written[i] = 1;
        }
#else
        if (st[i] == ST_TARGET) {
            if (pwrite_all(BLK[i].va - PHYS_DELTA, BLK[i].stock, BLK[i].len) < 0) {
                fail = 1; fail_at = i; break;
            }
            u8 rb[8];
            if (pread_all(BLK[i].va - PHYS_DELTA, rb, BLK[i].len) < 0 ||
                !mem_eq(rb, BLK[i].stock, BLK[i].len)) {
                fail = 1; fail_at = i; break;
            }
            written[i] = 1;
        }
#endif
    }

    if (fail) {
        for (int i = 0; i < N_BLOCKS; i++) {
            if (written[i] || (i == fail_at)) {
#if MODE_APPLY
                pwrite_all(BLK[i].va - PHYS_DELTA, BLK[i].stock, BLK[i].len);
#else
                pwrite_all(BLK[i].va - PHYS_DELTA, BLK[i].target, BLK[i].len);
#endif
            }
        }
        ps("Outcome: NOT DONE (write/readback failed, rolled back)\n");
        goto close_mem;
    }

    ps("after:\n");
    read_blocks(st, cur);
    {
        static const u32 ctx_va[4] = { 0x63689920u, 0x64356e58u + 0x2fu, 0x64356e58u + 0x36u, 0x6433a3b0u };
        static const char *const ctx_nm[4] = { "chroma_insn(00 23 e3 61)", "McAvcYcData0+0x2f(comp)",
                                               "McAvcYcData0+0x36(depth)", "yc_row_1080_comp" };
        for (int i = 0; i < 4; i++) {
            u8 b[4];
            ps("  ctx "); ps(ctx_nm[i]); ps(" @ "); px(ctx_va[i]); ps(" = ");
            if (pread_all(ctx_va[i] - PHYS_DELTA, b, 4) < 0) ps("UNREAD"); else pbytes(b, 4);
            nl();
        }
    }
    ps("Outcome: DONE\n");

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
