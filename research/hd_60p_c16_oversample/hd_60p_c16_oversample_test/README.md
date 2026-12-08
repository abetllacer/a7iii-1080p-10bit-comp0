# `hd_60p_c16_oversample_test` — APS-C 4K (`c16` 1:1 12-bit) → `1080p 59.94p` High 4:2:2 194M (RAM-only Experiment)

**Target:** Sony `ILCE-7M3` (A7 III), firmware **`4.04`**, **NTSC** (`59.94p`).
**Status:** **⚠️ SUPERSEDED (v1 FALSE POSITIVE on `0x63d42352`)** — The bitrate-matched WD Black HDD control (`clips_compare/scene8_c16_60p_proof/`) proved v1's `0x63d42352` (`0x46 → 0x59`) was **120p S35**, NOT 60p S35 (`C0003`/`C0004` at 50M matched stock `C0001` exactly; the `scene7` sharpness delta came from `175 Mb/s High 4:2:2` + scene motion, and `120p` failed to record). **Do NOT run v1.** Active development is in `../hd_60p_c16_50m_control/` (targeting true APS-C `60p` @ `0x63d42274`, v3 adding `OutSGC` + `TrsSGC_sub` timing fixes). This kit will only be rebuilt with the 194M `High 4:2:2` rows after `hd_60p_c16_50m_control` proves genuine `c16` oversampling on camera.

## What This Tests

Replaces APS-C/Super 35mm `XAVC S HD 60p 50M` (`c18`, `0x59`, `1920 × 1080` 2:1 line-skipped) with **`c16` (`0x4c`, `slot 24`, `3840 × 2160` 1:1 full-pixel 12-bit ADC = 4× oversampled 1080p)** downscaled to `1920 × 1080` via Pipeline 1 (`RCV`) and encoded in `High 4:2:2` `yuv422p10le` at `~150–194 Mb/s` (`comp = 1` stock YC, proven real 4:2:2).

- **Built-in menu toggle:**
  - `APS-C/Super 35mm = Off`: Full-Frame `XAVC S HD 60p` stays **100% stock (`0x46`)** (same sensor readout; upgraded to High 4:2:2 194M).
  - `APS-C/Super 35mm = On`: `XAVC S HD 60p` uses **`c16` (`0x4c`, `3840 × 2160` 1:1 12-bit → `1080p 59.94p`)** during movie recording!
  - Standby live-view stays stock S35 HD (`0x32`) until REC is pressed.
  - 24p, 30p, 120p, APS-C 4K 24p (`0x4d`), and stills are untouched.
- **Safety:**
  - RAM-only (`22` blocks, `69` bytes). A **10-second battery pull** restores 100% stock.
  - `G+0x3c` (`0x6433ccac`) is **only read** (refuses to write unless `0x00`; re-verified after apply).
  - Never touches `0x635d6106` / `0x63957d66` / `0x63957fe2`.

## Pinned Binaries (SHA-256)

- `libJit_hd60_c16_dump.so`:    `52d5b3ad7daddde9c46ae5e9369de8070c37c83e1b63ccf139e89bc5795fb125`
- `libJit_hd60_c16_apply.so`:   `3dd263ddf8adf7762dffc2894ded58e2cc959c97af1fabd48f434313d401e7ca`
- `libJit_hd60_c16_putback.so`: `a18ca03e6ea8e39f14404049e2df955acaba1d775f2ad865960c94eb81bb1c42`

## Camera Test Procedure (Safe Staged Bring-Up)

1. **Start 100% stock:** pull battery for `10 s`, reinsert, power ON. Confirm camera is in **NTSC** mode (`MENU > Setup 2 > NTSC/PAL Selector`).
2. **Shoot stock reference clip first (tripod, detailed target + red/blue edges):**
   - `File Format = XAVC S HD`, `Record Setting = 60p 50M`, `APS-C/Super 35mm = On`, `Proxy Recording = Off`.
   - Record `5–8 s` (this is the stock APS-C line-skipped 60p reference).
3. **Connect camera via USB (`USB Connection = Mass Storage`, dial = `M`):**
   - Run read-only `dump` first and confirm `VERDICT READY (stock)` and `g3c ... 00`:
     ```bash
     cd research/hd_60p_c16_oversample/hd_60p_c16_oversample_test
     ./run_hd60_c16.sh dump --firmware-shown 4.04
     ```
   - Apply the 22-block RAM patch:
     ```bash
     ./run_hd60_c16.sh apply --firmware-shown 4.04
     ```
     Expect `RESULT: SUCCESS` and `DONE: 0x00000045 bytes written in 0x00000016 blocks, each read back; final read-back OK, G+0x3c still 00`.
4. **Unplug USB. Power switch `OFF` for `5 s` → `ON` (NO battery pull!).**
   - Watch for any "Running on NTSC" notice (which indicates a reboot that cleared RAM).
5. **Test recording:**
   - Ensure `XAVC S HD`, `60p 50M`, **`APS-C/Super 35mm = On`**, `Proxy = Off`.
   - Record `5–8 s` of the exact same scene (plus wave hand briefly in frame to verify true 59.94p motion cadence).
   - *(Optional control)* Toggle `APS-C/Super 35mm = Off` and record `5 s` to confirm Full-Frame 60p still records cleanly (`High 4:2:2`).
6. **Restore stock:** pull battery for `10 s`.
7. **Analyze clips:** check `ffprobe` (`1920x1080`, `59.94 fps`, `High 4:2:2`, `yuv422p10le`, `0` decode errors), frame-to-frame cadence (no duplicated frames), and sharpness/gradient-energy gain vs the stock APS-C 60p reference clip!

## Fallbacks If `H = 528` (`40` Blanking Clocks) Triggers Sync Errors / Restart

If Stage 1 restarts or drops frames at `H = 528`:
1. **Variant B (`c16` `trs = 0` direct streaming):** zero `0x646ef5fc` (`dfe_trs` ptr), set `DRV_H = 455`, `DRV_V = 1320`, `t14[25] = 9` (mirrors `c17_HDFF_60p`).
2. **Variant C (`c16` @ `50p` PAL):** `SGC = 525 × 1370`, `DRV_H = 628` (`140` blanking clocks, `19.35 ms`), `avc_start 0x63e344c5`, `create_ch 0x63e38bac`.
