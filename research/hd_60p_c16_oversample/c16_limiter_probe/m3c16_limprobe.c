/*
 * m3c16_limprobe.c: READ-ONLY probe of the ISP rate-limiter object for ILCE-7M3 4.04 (c16 0x820a diagnosis).
 *
 * The limiter set-up 0x6377e764 works on an object whose +4 holds the ISP MMIO base (0xf3xxxxxx),
 * +0x80/+0x88 two doubles, +0xa4 a flag byte (1 = limiter on), +0xa5 a byte, +0xa8 the limiter value
 * (0x80..0xff clamped, or 0x100 when off). The object is only reached through C++ pointers, so it is found
 * by content in physical 0x02e68000..0x048c6000 (the av-cam reservation), 64 KiB pread64 chunks.
 * v3 prints every CamCore pipeline object (vptr 0x646b8f00..0x646b9600, pipe id +0x68, limiter-off flag +0x71, error base +0x74)
 * and follows its +4 to the ISP limiter object (+0xa4 flag, +0xa8 value: 0x100 = off, 0xff = clamped), strict matches,
 * the clock global 0x641f735c, and slot 24's DRV_H / der / VdNum so each dump records the patch state.
 *
 * /dev/mem is opened O_RDONLY and pwrite64 is not compiled in. Nothing is written anywhere
 * except the usual result file.
 */
#if defined(MODE_APPLY) || defined(LEVEL) || defined(POOL)
#error "m3c16_limprobe is read-only"
#endif
#define MODE 0
#define STEP "dump"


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

static const u8 LIROHDR[16] = {
    0x0a, 0x00, 0x00, 0xea, 0x4f, 0x52, 0x49, 0x4c,
    0x04, 0x00, 0x00, 0x00, 0x44, 0x60, 0x5c, 0x63
};

static void pbytes(const u8 *b, u32 n)
{
    static const char h[] = "0123456789abcdef";
    for (u32 i = 0; i < n; i++) {
        pc(h[b[i] >> 4]);
        pc(h[b[i] & 0xfu]);
    }
}

#define SCAN_LO   0x02e68000u
#define SCAN_HI   0x048c6000u
#define CHUNK     0x10000u
#define TAIL      0x100u
#define MAX_HITS  16
#define MAX_REFS  24
#define VT_LO      0x646b8f00u   /* pipeline classes: vtables 0x646b9000..0x646b9520 (Setup -> 0x6377b27c) */
#define VT_HI      0x646b9600u
#define RAM_VA_LO  0x62e68000u
#define RAM_VA_HI  0x648c6000u
#define CLK_GLOBAL 0x641f735cu
#define G3C_VA     0x6433ccacu
#define CODE_LO    0x035c6000u   /* av-cam text: skip, instruction words look like 0xf3xxxxxx */
#define CODE_HI    0x03f00000u

static u8 scan_buf[CHUNK + TAIL];
static u32 refs[MAX_REFS];

static u32 rd32(const u8 *p) { return (u32)p[0] | ((u32)p[1] << 8) | ((u32)p[2] << 16) | ((u32)p[3] << 24); }

static int read_u32(u32 phys, u32 *v)
{
    u8 b[4];
    if (pread_all(phys, b, 4) < 0) return -1;
    *v = rd32(b);
    return 0;
}

static void field(const char *name, u32 va)
{
    u32 v;
    ps(" "); ps(name); ps("=");
    if (read_u32(va - PHYS_DELTA, &v) < 0) ps("UNREAD");
    else px(v);
}

static int isp_base(u32 v) { return (v & 0xff00000fu) == 0xf3000000u; }   /* real bases are 16-byte aligned */

/* a double that is 0 or in [1/64, 64): high word exponent check */
static int sane_double(const u8 *p)
{
    u32 lo = rd32(p), hi = rd32(p + 4);
    if (lo == 0 && hi == 0) return 1;
    u32 e = (hi >> 20) & 0x7ff;
    return (hi >> 31) == 0 && e >= 0x3f9 && e <= 0x405;
}

/* pipeline object: vptr in the class vtable range, pipe id +0x68 <= 0x1b, error base +0x74 0 or 0x8000 */
static int is_outer(const u8 *p)
{
    u32 vt = rd32(p), e = rd32(p + 0x74);
    return vt >= VT_LO && vt < VT_HI && rd32(p + 0x68) <= 0x1bu && (e == 0 || e == 0x8000u) && p[0x71] <= 1;
}

static int strict(const u8 *p)
{
    if (!isp_base(rd32(p + 4))) return 0;
    if (p[0xa4] > 1 || p[0xa5] > 1) return 0;
    u32 v = rd32(p + 0xa8);
    if (v < 0x80 || v > 0x100) return 0;
    return sane_double(p + 0x80) && sane_double(p + 0x88);
}

static void hexdump(const u8 *p, u32 n, u32 va)
{
    for (u32 i = 0; i < n; i += 0x20) {
        ps("    "); px(va + i); ps(" ");
        pbytes(p + i, 0x20); nl();
    }
}

__attribute__((constructor, used)) static void m3c16_limprobe_main(void)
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

    ps("m3og m3c16_limprobe level dump for ILCE-7M3 4.04\n");
    ps("euid "); px((u32)sc3(NR_geteuid32, 0, 0, 0));
    ps(" pid "); px((u32)sc3(NR_getpid, 0, 0, 0)); nl();
    ps("read-only: ISP rate-limiter object probe, no writes\n");

    mem_fd = sys_open("/dev/mem", O_RDONLY, 0);
    if (mem_fd < 0) {
        ps("!! no /dev/mem "); px((u32)mem_fd); nl();
        ps("VERDICT NOT READY (no /dev/mem)\n");
        goto done;
    }
    {
        u8 hdr[16];
        if (pread_all(AVCAM_PHYS, hdr, 16) < 0 || !mem_eq(hdr, LIROHDR, 16)) {
            ps("!! LIRO header mismatch\nVERDICT NOT READY (firmware identity)\n");
            goto close_mem;
        }
    }
    ps("lirohdr phys "); px(AVCAM_PHYS); ps(" SAME as the 4.04 file\n");

    ps("state");
    field("g3c", G3C_VA); field("clk_mhz", CLK_GLOBAL);
    field("t14_24_hdr0", 0x64200b40u); field("t14_24_sgch", 0x64200b48u); field("t14_24_sgcv", 0x64200b4cu);
    field("t14_24_drvh", 0x64200ba8u); field("t10_24_vd", 0x64201aa0u); field("t10_24_der", 0x64201aacu);
    field("guard", 0x6433cd5cu); nl();


    {
        int hits = 0, nref = 0;
        u32 unread = 0;
        for (u32 base = SCAN_LO; base < SCAN_HI; base += CHUNK) {
            u32 n = CHUNK + TAIL;
            if (base + n > SCAN_HI) n = SCAN_HI - base;
            if (pread_all(base, scan_buf, n) < 0) { unread++; continue; }
            for (u32 off = 0; off + 0xc0 <= n && off < CHUNK; off += 4) {
                const u8 *p = scan_buf + off;
                if (is_outer(p) && nref < MAX_REFS) refs[nref++] = base + off + PHYS_DELTA;
                if (!isp_base(rd32(p + 4))) continue;
                if (base + off >= CODE_LO && base + off < CODE_HI) continue;
                u32 va = base + off + PHYS_DELTA;
                if (hits < MAX_HITS && strict(p)) {
                    hits++;
                    ps("LIMITER candidate va "); px(va); ps(" base "); px(rd32(p + 4));
                    ps(" flag "); px(p[0xa4]); ps(" a5 "); px(p[0xa5]); ps(" value "); px(rd32(p + 0xa8));
                    ps(" v70 "); px(rd32(p + 0x70)); ps(" v74 "); px(rd32(p + 0x74)); nl();
                    hexdump(p, 0xc0, va);
                }
            }
        }


        for (int i = 0; i < nref; i++) {
            u8 ob[0xa0], lb[0xc0];
            u32 o = refs[i];
            if (pread_all(o - PHYS_DELTA, ob, 0xa0) < 0) { ps("OUTER "); px(o); ps(" UNREAD\n"); continue; }
            u32 lim = rd32(ob + 4);
            ps("OUTER va "); px(o); ps(" vt "); px(rd32(ob)); ps(" pipe "); px(rd32(ob + 0x68));
            ps(" o6c "); px(rd32(ob + 0x6c)); ps(" o70 "); px(ob[0x70]); ps(" o71 "); px(ob[0x71]);
            ps(" err "); px(rd32(ob + 0x74)); ps(" lim "); px(lim); ps(" o8c "); px(rd32(ob + 0x8c)); nl();
            if (lim >= RAM_VA_LO && lim + 0xc0 <= RAM_VA_HI && (lim & 3) == 0 && pread_all(lim - PHYS_DELTA, lb, 0xc0) == 0) {
                ps("  LIM va "); px(lim); ps(" base "); px(rd32(lb + 4)); ps(" a4 "); px(lb[0xa4]); ps(" a5 "); px(lb[0xa5]);
                ps(" a8 "); px(rd32(lb + 0xa8)); ps(" b0 "); px(lb[0xb0]);
                ps(" d80 "); pbytes(lb + 0x80, 8); ps(" d88 "); pbytes(lb + 0x88, 8); nl();
                hexdump(lb, 0xc0, lim);
            }
        }
        ps("scan phys "); px(SCAN_LO); ps(".."); px(SCAN_HI); ps(" chunks unreadable "); px(unread);
        ps(" outers "); px((u32)nref); ps(" candidates "); px((u32)hits); nl();
    }
    ps("VERDICT READ-ONLY DUMP COMPLETE\n");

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
