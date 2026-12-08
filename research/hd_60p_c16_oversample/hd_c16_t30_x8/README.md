# hd_c16_t30_x8 — R1f v4 records at stock 29.97p (RAM only)

Same as `hd_c16_fescale_t30` (c16 at stock 29.97p + 4 probe rows + R1f records, both axes), but with the **v4 records**:
the right-stripe output x is rounded down to a multiple of 8 (**872**, half-value field 436) instead of the odd 875.
Merged output is then exactly **1920×1080**. Records: `isp_stripe_trace/r1f_fe_gen.py --ratio 8128 --x-align 8` → `r1f_fe_8128_x8.json`.

- apply: `DONE: 0x000001de bytes written in 0x00000087 blocks`; putback restores all 135.
- Steps: `./run_c16_t30x8.sh dump|apply|putback|k2dump --firmware-shown 4.04`. Offline: `verify_and_emu.py` (8 tests).
- Why: the axis bisect (runs 9/10) showed the horizontal resize stalls AIF5 (busy) / CAMOUT_V, and the only H field
  that breaks the stock pattern is the odd x 875 (every stock x is a multiple of 8).
