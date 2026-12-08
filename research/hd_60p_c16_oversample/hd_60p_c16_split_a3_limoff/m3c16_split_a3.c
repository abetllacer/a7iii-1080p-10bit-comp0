/*
 * m3c16_split_a3.c (hd_60p_c16_split_a3_limoff v1): split test A + ISP rate limiter forced OFF. NTSC only.
 *
 * A3 = split A (13 blocks below) + 2 code blocks that pass "limiter off" into the ISP limiter setup 0x6377e764:
 *   0x63cca8f4 / 0x63ccb22a  eor r3, r3, #1 (r3 = !outer[+0x71]) -> movs r3, #0 ; nop
 * With r3 = 0, 0x6377e764 takes its stock limiter-off path (the one pipes 0,9,10,22..27 use, mask 0x6377b3f4):
 * 0x63cd1d44 writes ISP +0x470 = 0 (limiter disabled) and obj+0xa8 = 0x100. outer[+0x71] itself is NOT changed,
 * so the other +0x71 users (0x63cc9eb6 retry, 0x63ccb5ae 4/6 parameter) stay stock.
 * 0x820a = outer[+0x74] (0x8000) | 0x20a, raised at 0x63cca7ac only when ISP +0x47c bit 0 (limiter status) is set.
 * Question answered: with the limiter disabled, does split A still raise 0x820a?
 * The code blocks need the RTOS I-cache reload (power switch OFF 5 s / ON) like every code patch.
 *
 * Clean: 4-block probe (pipe1 + 0x63d42274 0x32->0x4c, all timing stock) -> clean APS-C 60p live view.
 * Fails with 0x820a: v4 (59.94p) and PAL 50p, which ALSO change (a) frame timing (VdNum 2->1, t18/t40/t1c/t44
 * periods) and (b) DFE line timing (DRV_H, TrsSGC0, OutSGC).
 * This kit = probe + (b) only. Frame timing stays stock 29.97p (VdNum 2), so recording is expected to freeze
 * (as with the probe); only live view and the camlog matter.
 *   clean live view  -> line timing is fine, the frame-rate change trips 0x820a
 *   0x820a again     -> the DFE line-timing change itself trips 0x820a
 *
 * DRV_H 880 -> 528 (timing_rom_ntsc + t14), der round(24*528/455) = 28, TrsSGC0 527/327, OutSGC 528/512.
 * 15 blocks, 37 bytes, RAM-only, G+0x3c read-only (refuses unless 00).
 * MODE=0 -> dump (read-only), MODE=1 -> apply (K2 step "test2"), MODE=2 -> putback.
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

#ifndef MODE
#define MODE 0
#endif

#if MODE == 0
#define STEP "dump"
#elif MODE == 1
#define STEP "test2"
#define WANT ST_TARGET
#elif MODE == 2
#define STEP "putback"
#define WANT ST_STOCK
#else
#error "MODE must be 0 (dump), 1 (apply), or 2 (putback)"
#endif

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

static const u8 S35_60P_CTX[4]     = { 0x18, 0xbb, 0x04, 0x2b }; /* 0x63d4222a: cbnz r0, 0x63d42274; cmp r3,#4 */
static const u8 SLOT24_ROMNTSC_CTX[8] = { 0xc7, 0x01, 0x00, 0x00, 0x50, 0x0a, 0x00, 0x00 }; /* 455, 2640 */
static const u8 SLOT24_T14_CTX[16] = {
    0x4c, 0x00, 0x00, 0x00, 0x03, 0x00, 0x00, 0x00, 0xc7, 0x01, 0x00, 0x00, 0x50, 0x0a, 0x00, 0x00
}; /* mode 0x4c, SGC 455 x 2640: runtime table is NTSC and stock */
static const u8 SLOT24_T10_VD_CTX[2] = { 0x02, 0x00 }; /* VdNum stays 2: frame timing untouched */
static const u8 C16_TRS_CTX[6]     = { 0x20, 0x15, 0x0a, 0xfc, 0xaa, 0x08 };
static const u8 C16_OUTSGC_CTX[6]  = { 0x20, 0x7c, 0x0a, 0xfc, 0xa1, 0x08 };
static const u8 C16_TRSSUB_CTX[8]  = { 0x20, 0xb5, 0x0a, 0xfc, 0x4f, 0x0a, 0xc6, 0x01 }; /* stock, not patched */
static const u8 ENC60P_CTX[6]      = { 0x64, 0x2a, 0x01, 0x00, 0x05, 0x07 }; /* Imola 60p 50M row stays stock */

#define N_CTX 8
static const struct ctx CTX[N_CTX] = {
    {"s35_60p_cbnz_74",     0x63d4222au, sizeof(S35_60P_CTX),        S35_60P_CTX},
    {"slot24_rom_ntsc_sgc", 0x63e21198u, sizeof(SLOT24_ROMNTSC_CTX), SLOT24_ROMNTSC_CTX},
    {"slot24_t14_ntsc_hdr", 0x64200b40u, sizeof(SLOT24_T14_CTX),     SLOT24_T14_CTX},
    {"t10_24_vdnum_stock",  0x64201aa0u, sizeof(SLOT24_T10_VD_CTX),  SLOT24_T10_VD_CTX},
    {"c16_dfe_trs_reg20",   0x63e1ed8cu, sizeof(C16_TRS_CTX),        C16_TRS_CTX},
    {"c16_dfe_outsgc_20",   0x63e17330u, sizeof(C16_OUTSGC_CTX),     C16_OUTSGC_CTX},
    {"c16_dfe_trssub_20",   0x63e179acu, sizeof(C16_TRSSUB_CTX),     C16_TRSSUB_CTX},
    {"imola_60p_50m_row",   0x63e34461u, sizeof(ENC60P_CTX),         ENC60P_CTX},
};

static const u8 GET_STOCK[4]     = { 0x01, 0x4b, 0x7b, 0x44 };
static const u8 GET_TARGET[4]    = { 0x01, 0x20, 0x70, 0x47 };
static const u8 S35_60P_STOCK[2] = { 0x32, 0x20 }; /* 0x63d42274: movs r0, #0x32 (S35 HD 60p) */
static const u8 S35_60P_TARGET[2]= { 0x4c, 0x20 }; /* 0x63d42274: movs r0, #0x4c (c16 APS-C 4K 1:1) */
static const u8 DRVH_STOCK[4]    = { 0x70, 0x03, 0x00, 0x00 }; /* 880 */
static const u8 DRVH_TARGET[4]   = { 0x10, 0x02, 0x00, 0x00 }; /* 528 */
static const u8 DER_STOCK[1]     = { 0x2e }; /* round(24*880/455) = 46 */
static const u8 DER_TARGET[1]    = { 0x1c }; /* round(24*528/455) = 28 */
static const u8 TRSH_STOCK[2]    = { 0x6f, 0x03 }; /* 879 */
static const u8 TRSH_TARGET[2]   = { 0x0f, 0x02 }; /* 527 */
static const u8 TRST_STOCK[2]    = { 0xa7, 0x02 }; /* 679 */
static const u8 TRST_TARGET[2]   = { 0x47, 0x01 }; /* 327 */
static const u8 OUTH_STOCK[2]    = { 0x32, 0x03 }; /* 818 */
static const u8 OUTH_TARGET[2]   = { 0x10, 0x02 }; /* 528 */
static const u8 OUTH16_STOCK[2]  = { 0x22, 0x03 }; /* 802 */
static const u8 OUTH16_TARGET[2] = { 0x00, 0x02 }; /* 512 */
static const u8 LIMFLAG_STOCK[4]  = { 0x83, 0xf0, 0x01, 0x03 }; /* eor r3, r3, #1 */
static const u8 LIMFLAG_TARGET[4] = { 0x00, 0x23, 0x00, 0xbf }; /* movs r3, #0 ; nop  -> limiter off */
static const u8 GUARD_STOCK[1]   = { 0x00 }; /* 0x6433cd5e: stock refresh-loop forced restart ON */
static const u8 GUARD_TARGET[1]  = { 0x40 }; /* 0x6433cd5e: K2 GUARD_NOFORCE (no forced restart) */
static const u8 DFELOG_STOCK[1]  = { 0x00 }; /* 0x6404d242: stock DFE status print OFF */
static const u8 DFELOG_TARGET[1] = { 0x0f }; /* 0x6404d242: K2 DFELOG_BITS (camlog DFE counters) */

#define N_BLOCKS 15
static const struct block BLK[N_BLOCKS] = {
    {"pipe1_flag_getter_ret1",  0x63957624u, 4, GET_STOCK,     GET_TARGET},
    {"s35_60p_mode_id_c16",     0x63d42274u, 2, S35_60P_STOCK, S35_60P_TARGET},
    {"timing_rom_ntsc_24_drvh", 0x63e211a4u, 4, DRVH_STOCK,    DRVH_TARGET},
    {"t14_24_drvh",             0x64200ba8u, 4, DRVH_STOCK,    DRVH_TARGET},
    {"t10_24_der",              0x64201aacu, 1, DER_STOCK,     DER_TARGET},
    {"c16_dfe_trs_h",           0x63e1ed92u, 2, TRSH_STOCK,    TRSH_TARGET},
    {"c16_dfe_trs_trig",        0x63e1ed98u, 2, TRST_STOCK,    TRST_TARGET},
    {"c16_outsgc_20_h",         0x63e17336u, 2, OUTH_STOCK,    OUTH_TARGET},
    {"c16_outsgc_24_h",         0x63e1733cu, 2, OUTH_STOCK,    OUTH_TARGET},
    {"c16_outsgc_28_h",         0x63e17346u, 2, OUTH_STOCK,    OUTH_TARGET},
    {"c16_outsgc_2c_h",         0x63e1734eu, 2, OUTH16_STOCK,  OUTH16_TARGET},
    {"lim_off_cca8ca",          0x63cca8f4u, 4, LIMFLAG_STOCK, LIMFLAG_TARGET},
    {"lim_off_ccb1ba",          0x63ccb22au, 4, LIMFLAG_STOCK, LIMFLAG_TARGET},
    {"k2_guard_noforce",        0x6433cd5eu, 1, GUARD_STOCK,   GUARD_TARGET},
    {"k2_dfe_log_en",           0x6404d242u, 1, DFELOG_STOCK,  DFELOG_TARGET},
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
    for (int i = 0; i < N_BLOCKS; i++) {
        if (st[i] == ST_STOCK) s++;
        else if (st[i] == ST_TARGET) t++;
    }
    if (s == N_BLOCKS) ps("VERDICT READY (stock)\n");
    else if (t == N_BLOCKS) ps("VERDICT READY (c16_split_a3 applied)\n");
    else if (s + t == N_BLOCKS) ps("VERDICT MIXED (some blocks stock, some target)\n");
    else ps("VERDICT NOT READY (unexpected bytes)\n");
}

__attribute__((constructor, used)) static void m3c16_split_a3_main(void)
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

    ps("m3og m3c16_split_a3 level " STEP " for ILCE-7M3 4.04\n");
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

    u8 g3c = 0xff;
    if (pread_all(G3C_VA - PHYS_DELTA, &g3c, 1) < 0) {
        ps("!! cannot read G+0x3c\nVERDICT NOT READY (G+0x3c unread)\n");
#if MODE != 0
        ps("NOT DONE: cannot read G+0x3c\n");
#endif
        goto close_mem;
    }
    ps("g3c va "); px(G3C_VA); ps(" now "); pbytes(&g3c, 1); nl();

    for (int i = 0; i < N_CTX; i++) {
        int ok = pread_all(CTX[i].va - PHYS_DELTA, buf, CTX[i].len) == 0 && mem_eq(buf, CTX[i].want, CTX[i].len);
        ps("context "); ps(CTX[i].name); ps(" va "); px(CTX[i].va);
        ps(ok ? " SAME as expected\n" : " DIFFERS from expected\n");
        if (!ok) {
            ps("!! context mismatch (camera must be NTSC ILCE-7M3 4.04, stock frame timing)\nVERDICT NOT READY (context)\n");
#if MODE != 0
            ps("NOT DONE: context mismatch\n");
#endif
            goto close_mem;
        }
    }

    int st[N_BLOCKS];
    read_blocks(st);
    verdict(st);

#if MODE != 0
    if (g3c != 0x00) {
        ps("NOT DONE: G+0x3c is not 00 (refusing to write)\n");
        goto close_mem;
    }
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
                written[i] = 1;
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
        ps("after:\n");
        read_blocks(st);
        int all_want = 1;
        for (int i = 0; i < N_BLOCKS; i++) {
            if (st[i] != WANT) all_want = 0;
        }
        u8 g3c_after = 0xff;
        int g3c_ok = pread_all(G3C_VA - PHYS_DELTA, &g3c_after, 1) == 0 && g3c_after == 0x00;
        verdict(st);
        if (!all_want || !g3c_ok) {
            ps("NOT DONE: final read-back or G+0x3c check failed (pull the battery for 10 s)\n");
        } else if (nw == 0) {
            ps("NOTHING TO DO (already in target state, G+0x3c still 00)\n");
        } else {
            ps("DONE: "); px((u32)nbytes); ps(" bytes written in "); px((u32)nw);
            ps(" blocks, each read back; final read-back OK, G+0x3c still 00\n");
        }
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
