# hd_c16_fescale_t30: DIAGNOSTIC (R1f records at stock c16 29.97p), NTSC, live view only

**Question:** runs 2 and 4 (R1f v1/v3 at 59.94p) gave no `0x820a`, but a split, slightly laggy live view and a loop of
`AIF4/AIF5 pbl_aif_set_func error[-3]` + `CamCore ParamSetError 0x2606`. Error -3 = the AIF channel is still busy with the
previous frame's upload (`0x639d90f4`, HW status bit 0; a wrong size would be -8). Is that because

- **the R1f FE records are wrong**, or
- **the ISP does not finish a frame within 16.7 ms** at 59.94p?

This kit applies the same R1f v3 FE records but leaves c16 at its **stock 29.97p timing** (as the 4-block probe of 2026-12-03,
which gave a clean live view). Only the frame time changes.

## Patch: 135 blocks / 478 bytes, RAM-only
- From v4: `pipe1_flag_getter_ret1` (`0x63957624`), APS-C 60p → c16 (`0x63d42274` `32 20` → `4c 20`), K2 guard `0x6433cd5e = 0x40`, DFELOG `0x6404d242 = 0x0f`.
- **No** v4 timing blocks (VdNum, DRV_H, der, SGC/period, TrsSGC0, OutSGC, TrsSGC_sub all stay stock).
- R1f v3 FE records (`../isp_stripe_trace/r1f_fe_8128.json`, 131 runs / 470 B).
- Same safety as the R1f kit: G+0x3c read-only (refuses unless 00), stock check before every write, read-back, rollback.

SHA-256: dump `d2304d52…6e00`, apply `fbdba311…c881`, putback `bd7a05f9…3346`. Offline: `verify_and_emu.py` 8/8.

## Camera procedure
Same as `../hd_60p_c16_fescale/README.md` (Parts A–I), with `./run_c16_fe30.sh` instead of `./run_c16_fescale.sh`.
- apply from stock: `DONE: 0x000001de bytes written in 0x00000087 blocks`; second apply after the power cycle: 1 byte (DFELOG).
- putback: `DONE: 0x000001de bytes written in 0x00000087 blocks`.
- **Live view only. Don't press REC**: the 60p encoder gets 29.97p frames and freezes (seen with the probe).

## Reading the result
- **One clean picture, no AIF/ParamSet loop:** the records are right; the 59.94p problem is ISP time per frame. Next: find what takes the time (e.g. the vertical 2× resize still reads 2176 lines per stripe) or relieve it.
- **Same split + AIF loop:** the records are wrong. Next: the fields still stock (`+0x0d4/+0x0dc`, `+0x4d6`) and the users of AIF4 (2064 B, IIB) / AIF5 (320 B, DDR double-buffer).
- **0x820a:** unexpected (limiter has even more room at 29.97p): stop, putback.

## Run 5 (2026-12-08 10:14–10:20): frozen, no ISP output frames
- Clean sequence: dump READY (stock) → apply 0x1de/0x87 → power cycle → apply 1 B → Movie dial → k2dump `M3R1_20261208T101838Z_dump` → putback 0x1de/0x87 → dump READY (stock).
- User: live view frozen (like run 3).
- camlog after boot: `mode61,syncMode1,H455,V2640,VdNum2` (stock c16 29.97p timing, as designed), then **`Lost CAMOUT_V` ×174** (`camoutv` stays 6 vfc behind `now`, repeating). **No 0x820a, no AIF -3, no ParamSetError.**
- The 4-block probe (same timing, stock FE records) gave a clean live view on 2026-12-03. So with the R1f records the ISP output (CAMOUT) never delivers a frame at 29.97p, even with twice the time per frame. **This points at the records/downstream layout, not at time per frame.**
- Likely next suspect: units after the FE (CamCore layout → YC/resize to 1920×1080) still configured for the c16 4K layout (3840×2160, 2×2080), waiting for pixels the 1923-wide stripes never deliver. At 59.94p part of it ran (split picture); at 29.97p in the 60p slot nothing completes.
