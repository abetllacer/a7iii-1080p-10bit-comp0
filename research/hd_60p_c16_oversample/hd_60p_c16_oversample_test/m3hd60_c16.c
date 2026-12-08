/*
 * m3hd60_c16.c (hd_60p_c16_oversample_test): RAM-only APS-C 4K (c16, 3840x2160 1:1 12-bit) -> 1080p 59.94p High 4:2:2 194M.
 * Target: Sony ILCE-7M3 firmware 4.04 ONLY (NTSC 59.94p).
 *
 * Architecture (22 blocks, 65 bytes total, comp=1 stock YC):
 *   1. Pipeline 1 (0x63957624): forces RCV 1920x1080 downscale for 4K-readout modes (T1 proven).
 *   2. APS-C/S35 60p mode remap (0x63d42352): inside 0x63d42290 (1 caller: 0x639332c2), remaps 0x46 -> 0x4c (c16)
 *      instead of 0x59 (c18 line-skipped). Fires ONLY when APS-C/Super 35mm = On AND XAVC S HD 60p is recording.
 *      Full-Frame HD 60p (APS-C = Off), standby live-view (0x32), 24p, 30p, 120p, APS-C 4K 24p (0x4d), and stills
 *      remain 100% stock.
 *   3. Slot 24 (0x4c, c16) timing (15 blocks): halves SGC_V (2640 -> 1320, 59.940 Hz) and tightens DFE dfe_trs H
 *      (880 -> 528, 16.265 ms < 16.683 ms, 40 blanking clocks over 488 active clocks/line; r1524 679 -> 327) across
 *      timing_rom_ntsc, live RAM t14/t10/t18/t40/t1c/t44, and c16_dfe_trs (0x63e1ed74). Sensor readout is already
 *      13.65 ms (73.3 fps capable) and c16 sub-SGC 0xfc0ab520 is already 455x2640 @ 72 MHz = 16.683 ms in stock ROM.
 *      Zero sensor reglist or geometry changes.
 *   4. HD 60p 50M Imola encoder rows (5 blocks, byte-identical to hd_6k_native_v3_test): High 4:2:2, L4.2, 194 Mb/s.
 *
 * Safety:
 *   - G+0x3c (0x6433ccac, flash-persisted) is ONLY read: apply refuses unless 0x00 and re-checks before DONE.
 *   - Never touches 0x635d6106 / 0x63957d66 / 0x63957fe2.
 *   - Verifies LIRO header + 5 read-only context anchors + stock/target state of every block before any write.
 *   - Per-block read-back, full rollback on failure, final all-block gate before DONE.
 *   - MODE=0 -> dump (read-only), MODE=1 -> apply (K2 step "test2"), MODE=2 -> putback.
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

/* Read-only identity anchors verifying 4.04 layout + NTSC slot 24 */
static const u8 S35_MAP_CTX[6]     = { 0x46, 0x28, 0x30, 0xd0, 0x47, 0x28 }; /* 0x63d422ec: cmp r0,#0x46; beq 0x63d42352 */
static const u8 SLOT24_ROM_CTX[4]  = { 0xc7, 0x01, 0x00, 0x00 };             /* 0x63e21198: SGC_H = 455 */
static const u8 SLOT24_T14_CTX[12] = {
    0x4c, 0x00, 0x00, 0x00, 0x03, 0x00, 0x00, 0x00, 0xc7, 0x01, 0x00, 0x00   /* 0x64200b40: mid=0x4c, cls=3, SGC_H=455 (NTSC) */
};
static const u8 C16_TRS_CTX[6]     = { 0x20, 0x15, 0x0a, 0xfc, 0xaa, 0x08 }; /* 0x63e1ed8c: reg 0xfc0a1520, V=2218 */
static const u8 HD60_AVC_CTX[28]   = {
    0x04, 0x00, 0x00, 0x00, 0x80, 0x07, 0x38, 0x04, 0xff, 0xff, 0xff, 0xff, 0x00, 0x00, 0x00, 0x00,
    0x00, 0x00, 0x00, 0x00, 0x0d, 0x00, 0x00, 0x00, 0x1c, 0x00, 0x00, 0x00
};
static const u8 HD60_CH_CTX[16]    = {
    0x00, 0x00, 0x00, 0x00, 0x0d, 0x00, 0x00, 0x00, 0x1c, 0x00, 0x00, 0x00, 0x80, 0x07, 0x38, 0x04
};

#define N_CTX 6
static const struct ctx CTX[N_CTX] = {
    {"s35_map_cmp_46",      0x63d422ecu, sizeof(S35_MAP_CTX),    S35_MAP_CTX},
    {"slot24_rom_sgch",     0x63e21198u, sizeof(SLOT24_ROM_CTX), SLOT24_ROM_CTX},
    {"slot24_t14_ntsc_hdr", 0x64200b40u, sizeof(SLOT24_T14_CTX), SLOT24_T14_CTX},
    {"c16_dfe_trs_reg20",   0x63e1ed8cu, sizeof(C16_TRS_CTX),    C16_TRS_CTX},
    {"avc_row_hd_60p_50m",  0x63e3443cu, sizeof(HD60_AVC_CTX),   HD60_AVC_CTX},
    {"create_ch_hd_60p",    0x63e38b74u, sizeof(HD60_CH_CTX),    HD60_CH_CTX},
};

/* Patch payloads */
static const u8 GET_STOCK[4]     = { 0x01, 0x4b, 0x7b, 0x44 }; /* 0x63957624: ldr r3,[pc,#4]; add r3,pc */
static const u8 GET_TARGET[4]    = { 0x01, 0x20, 0x70, 0x47 }; /* 0x63957624: movs r0,#1; bx lr */

static const u8 S35_60P_STOCK[2] = { 0x59, 0x20 };             /* 0x63d42352: movs r0, #0x59 (c18 S35 HD 60p) */
static const u8 S35_60P_TARGET[2]= { 0x4c, 0x20 };             /* 0x63d42352: movs r0, #0x4c (c16 APS-C 4K 1:1) */

static const u8 SGCV_STOCK[4]    = { 0x50, 0x0a, 0x00, 0x00 }; /* 2640 (29.970 Hz) */
static const u8 SGCV_TARGET[4]   = { 0x28, 0x05, 0x00, 0x00 }; /* 1320 (59.940 Hz) */

static const u8 DRVH_STOCK[4]    = { 0x70, 0x03, 0x00, 0x00 }; /* 880 (27.109 ms) */
static const u8 DRVH_TARGET[4]   = { 0x10, 0x02, 0x00, 0x00 }; /* 528 (16.265 ms, 40 blanking clks) */

static const u8 DER_STOCK[1]     = { 0x2e };                   /* round(24 * 880 / 455) = 46 */
static const u8 DER_TARGET[1]    = { 0x1c };                   /* round(24 * 528 / 455) = 28 */

static const u8 SGCVM1_STOCK[2]  = { 0x4f, 0x0a };             /* 2639 */
static const u8 SGCVM1_TARGET[2] = { 0x27, 0x05 };             /* 1319 */

static const u8 SGCVPR_STOCK[4]  = { 0x50, 0x0a, 0x50, 0x0a }; /* 2640, 2640 */
static const u8 SGCVPR_TARGET[4] = { 0x28, 0x05, 0x28, 0x05 }; /* 1320, 1320 */

static const u8 PERUS_STOCK[4]   = { 0xab, 0x56, 0x82, 0x00 }; /* 8541867 (33.367 ms in 1/256 us) */
static const u8 PERUS_TARGET[4]  = { 0x56, 0x2b, 0x41, 0x00 }; /* 4270934 (16.683 ms in 1/256 us) */

static const u8 PERMS_STOCK[2]   = { 0x5e, 0x21 };             /* 8542 (33.37 ms in 1/256 ms) */
static const u8 PERMS_TARGET[2]  = { 0xaf, 0x10 };             /* 4271 (16.68 ms in 1/256 ms) */

static const u8 TRSH_STOCK[2]    = { 0x6f, 0x03 };             /* H-1 = 879 */
static const u8 TRSH_TARGET[2]   = { 0x0f, 0x02 };             /* H-1 = 527 */

static const u8 TRST_STOCK[2]    = { 0xa7, 0x02 };             /* H-201 = 679 */
static const u8 TRST_TARGET[2]   = { 0x47, 0x01 };             /* H-201 = 327 */

/* Proven HD 60p 50M -> High 4:2:2 L4.2 194 Mb/s rows (identical to hd_6k_native_v3_test) */
static const u8 AVC42_STOCK[6]   = { 0x64, 0x2a, 0x01, 0x00, 0x05, 0x07 };
static const u8 AVC42_TARGET[6]  = { 0x7a, 0x2a, 0x02, 0x01, 0x04, 0x06 };
static const u8 BR_STOCK[4]      = { 0xc1, 0xeb, 0x0b, 0x00 }; /* 781249 (~50 Mbps) */
static const u8 BR_TARGET[4]     = { 0xd1, 0x40, 0x2e, 0x00 }; /* 3031249 (~194 Mbps) */
static const u8 CPB1_STOCK[1]    = { 0x06 };
static const u8 CPB1_TARGET[1]   = { 0x08 };
static const u8 CPB2_STOCK[1]    = { 0x04 };
static const u8 CPB2_TARGET[1]   = { 0x06 };
static const u8 CH_STOCK[6]      = { 0x00, 0x01, 0x01, 0x03, 0x05, 0x07 };
static const u8 CH_TARGET[6]     = { 0x01, 0x02, 0x01, 0x03, 0x04, 0x06 };

#define N_BLOCKS 22
static const struct block BLK[N_BLOCKS] = {
    {"pipe1_flag_getter_ret1",  0x63957624u, 4, GET_STOCK,    GET_TARGET},
    {"s35_60p_mode_id_c16",     0x63d42352u, 2, S35_60P_STOCK,S35_60P_TARGET},
    {"timing_rom_ntsc_24_sgcv", 0x63e2119cu, 4, SGCV_STOCK,   SGCV_TARGET},
    {"timing_rom_ntsc_24_drvh", 0x63e211a4u, 4, DRVH_STOCK,   DRVH_TARGET},
    {"t14_24_sgcv",             0x64200b4cu, 4, SGCV_STOCK,   SGCV_TARGET},
    {"t14_24_drvh",             0x64200ba8u, 4, DRVH_STOCK,   DRVH_TARGET},
    {"t10_24_der",              0x64201aacu, 1, DER_STOCK,    DER_TARGET},
    {"t18_24_sgcv_m1",          0x641ff1d8u, 2, SGCVM1_STOCK, SGCVM1_TARGET},
    {"t18_24_sgcv_pair",        0x641ff1e0u, 4, SGCVPR_STOCK, SGCVPR_TARGET},
    {"t18_24_period",           0x641ff1ecu, 4, PERUS_STOCK,  PERUS_TARGET},
    {"t40_24_sgcv_m1",          0x641ffb64u, 2, SGCVM1_STOCK, SGCVM1_TARGET},
    {"t40_24_sgcv_pair",        0x641ffb6cu, 4, SGCVPR_STOCK, SGCVPR_TARGET},
    {"t40_24_period",           0x641ffb78u, 4, PERUS_STOCK,  PERUS_TARGET},
    {"t1c_24_period",           0x6460bd10u, 2, PERMS_STOCK,  PERMS_TARGET},
    {"t44_24_period",           0x6460b9bau, 2, PERMS_STOCK,  PERMS_TARGET},
    {"c16_dfe_trs_h",           0x63e1ed92u, 2, TRSH_STOCK,   TRSH_TARGET},
    {"c16_dfe_trs_trig",        0x63e1ed98u, 2, TRST_STOCK,   TRST_TARGET},
    {"avc_start_hd_60p_50m",    0x63e34461u, 6, AVC42_STOCK,  AVC42_TARGET},
    {"avc_bitrate_hd_60p",      0x63e34474u, 4, BR_STOCK,     BR_TARGET},
    {"avc_cpb1_hd_60p",         0x63e34478u, 1, CPB1_STOCK,   CPB1_TARGET},
    {"avc_cpb2_hd_60p",         0x63e34480u, 1, CPB2_STOCK,   CPB2_TARGET},
    {"create_ch_hd_60p_50m",    0x63e38b84u, 6, CH_STOCK,     CH_TARGET},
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
    else if (t == N_BLOCKS) ps("VERDICT READY (hd_60p_c16 applied)\n");
    else if (s + t == N_BLOCKS) ps("VERDICT MIXED (some blocks stock, some target)\n");
    else ps("VERDICT NOT READY (unexpected bytes)\n");
}

__attribute__((constructor, used)) static void m3hd60_c16_main(void)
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

    ps("m3og m3hd60_c16 level " STEP " for ILCE-7M3 4.04\n");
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

    /* Read-only G+0x3c check (flash-persisted override byte: must be 00, NEVER written) */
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
            ps("!! context mismatch (camera must be NTSC ILCE-7M3 4.04)\nVERDICT NOT READY (context)\n");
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
