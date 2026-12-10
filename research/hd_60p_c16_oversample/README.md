# Oversampled 1080p 60p (APS-C 4K → 1080p) — **✅ UNLOCKED & VERIFIED ON CAMERA (`v7h` + High 4:2:2 194 Mb/s)**

> [!TIP]
> **Working now (2026-12-10)!** [`hd_60p_c16_fev7h_422_200m/`](hd_60p_c16_fev7h_422_200m/README.md) records **true `2×2` oversampled `1920×1080` at `59.94p` in H.264 High 4:2:2 (`yuv422p10le`, `173 Mb/s` measured, `194 Mb/s` cap)** from the APS-C 4K 1:1 sensor readout (`c16`) with **zero centre seam** (`z = +0.43` at `x=967|968`), **zero ISP/AIF/CamCore errors**, **`0 / 809` dropped frames**, and **`+51.0 %` H / `+39.1 %` V sharpness** over stock S35 60p. RAM-only, reversible, ILCE-7M3 firmware `4.04`, **NTSC (59.94p) only**. **[Full writeup & step-by-step camera guide →](hd_60p_c16_fev7h_422_200m/README.md)**

![Center Wall & Seam — 3x Zoom (Left: Stock S35 60p | Right: v7 2x2 Oversampled 60p)](hd_60p_c16_fescale_v7/cmp_1_center_wall_3x.png)

## The goal

**XAVC S HD 59.94p, 1920×1080, from a true `2×2` oversampled readout (`3840×2160 → 1920×1080`)** — with High 4:2:2 200 Mb/s as the next step on top.

- **Stock 1080p 60p** on the A7 III comes from a line-skipped sensor readout, so it's soft. Full-Frame 6K (`6000×3376`) takes `24.62 ms` to read (`40.6 fps` max) and is physically too slow for 60p.
- **Working route (`R1f` v7e):** the sensor's **APS-C 4K mode (`c16`)** reads a `3840×2160` area **1:1** (no skipping) in `~8.2–13.6 ms`. Shrunk `1.984×` in both axes inside the ISP front end (`CamArc` `8128/4096`), that gives a true **2×2-oversampled `1920×1080` at `59.94p`** (APS-C / Super 35 `1.5×` crop).
- **Encoder side:** `v7e` is verified at stock 50M (`C0001.MP4`, `C0003.MP4`); stacking High 4:2:2 200 Mb/s (`hd_120p_422_200m` rows) on top is the next step.

## Where it stands (2026-12-09) — ✅ Oversampled 1080p 59.94p WORKING

| # | Step | Status |
|---|---|---|
| 1 | Route APS-C 60p to the c16 sensor mode (`0x63d42274`: `32 20 → 4c 20`) | ✅ Verified (2026-12-03) |
| 2 | Run c16 at 59.94p (sensor + DFE timing, `DRV_H=528`, `VdNum=1`) | ✅ Verified (`+219` frames in lockstep) |
| 3 | ISP per-stripe rate limiter (`CamCore Start Error 0x820a`) | ✅ Passed by `2×` FE pre-scale (route **R1f**, `1024×1080` per stripe = `75 %` of budget) |
| 4 | Clean picture, zero colour split, zero AIF4/AIF5 stalls | ✅ **Solved (`v7b`/`v7e`)**: mapped all 265/265 FE MMIO regs (`0x646ee01c..0x646ee43c`), fixed `CamDcv1` (`+0x2c4..+0x2d0`), `CamArc` (`R[+0x210]=0x2600`), `CamDev1` stitch crop & window widths (`+0x468/+0x464/+0x47a..+0x482`), `Blk0600` (`+0x376`), `CamDev2` / `AIF5` `÷6` PFR (`+0x4e2..+0x528`, `+0x0d4=160`) |
| 5 | Clean live view at 59.94p | ✅ **Verified (`M3R1_20261209T115447Z_dump`)**: `mode61`, `0x820a=0`, `0x2606=0`, `AIF4=0`, `AIF5=0` |
| 6 | Press REC: c16 59.94p records cleanly | ✅ **Verified (`v7d`/`v7e`, `C0001.MP4` & `C0003.MP4`)**: 1-byte fix `0x63934dde: 4b → 4d` skips 4K REC override; **`+51 %` H / `+39 %` V sharpness**, **zero seam**, **`0 / 59` dropped frames**, **zero camlog errors** |
| 7 | Stack High 4:2:2 200 Mb/s encoder rows on top | ⬜ Next step (rows already proven separately) |

## What the camera runs showed

Runs 1–21 were **live view only** (no REC); `v7d` and `v7e` verified full on-camera recording (`C0001.MP4`, `C0003.MP4`). Every run ended with `putback` and a `dump` showing `VERDICT READY (stock)`.

| When | Kit | Result | What it told us |
|---|---|---|---|
| 12-03 | `hd_60p_c16_oversample_test` (v1) | false positive | The selector it patched was 120p S35, not 60p (caught by a 50M control clip) |
| 12-03 | 4-block probe (`hd_60p_c16_50m_control/m3hd60_c16_probe.c`) | clean (29.97p) | The c16 route into APS-C 60p works |
| 12-03 | `hd_60p_c16_50m_control` v4 (59.94p) | `0x820a` | Sensor + DFE do 59.94p; the ISP refuses |
| 12-03 | `hd_50p_c16_50m_control` (PAL 50p) | `0x820a` | Not the total pixel rate (lower than stock 6K 24p) |
| 12-03 | `hd_60p_c16_split_line`, `_split_a2` | `0x820a` | The line period alone trips it; the DFE→ISP line rate (OutSGC) is not the trigger |
| 12-03 | `hd_60p_c16_split_a3_limoff` | split picture | Limiter forced off → pipeline runs, picture torn |
| 12-08 run 2 | `hd_60p_c16_fescale` v1 (R1f) | no `0x820a`; picture split, laggy; AIF4/AIF5 "busy" (`-3`) | **Limiter passed** by the FE pre-scale; new failure downstream |
| 12-08 run 3 | R1f v2 (6K "resized" flags copied) | frozen, `0x820a` back | Those flags are not wanted → v3 |
| 12-08 run 4 | R1f v3 | split (as run 2) | Crop windows are not the cause |
| 12-08 run 5 | `hd_c16_fescale_t30` (R1f records at stock 29.97p) | frozen, `Lost CAMOUT_V` | Not a time-per-frame problem |
| 12-08 run 6 | R1f v3, snapshot taken in Movie mode | split | The CamCore layout block is exactly as designed (1923×1080 from 1032 + 1024 stripes) |
| 12-08 runs 7/8 | `hd_c16_t30_base` vs `hd_c16_fescale_t30` (A/B) | base clean / R1f frozen | Only the FE records differ; with them the CAMOUT_V event (0x17) never fires |
| 12-08 runs 9/10 | `hd_c16_t30_honly` / `hd_c16_t30_vonly` | **H-only frozen** (AIF5 busy) / **V-only clean** | The **horizontal** FE shrink is what breaks it |
| 12-08 run 11 | `hd_c16_t30_x8` (v4, right-stripe x 872) | frozen | The odd x (875) was not the bug |
| 12-08 run 12 | `hd_c16_t30_h6281` (H-only at the 6K ratio 6281/4096) | frozen | Not the ratio |
| 12-08 run 13 | `hd_c16_t30_h6281l` (+ full 6K-style lead-in) | stall gone, **`0x820a`** back | The lead-in matters; part of it trips the limiter |
| 12-08 run 14 | `hd_c16_t30_h6281lx` (+ lead-in **x = −4 only**) | **first moving H-resized picture**, glitchy; AIF5 -3 size[320] + `0x2606` | x = −4 lets the H-resized stripes flow |
| 12-08 run 15 | `hd_c16_t30_h6281lf` (+ lead-in flags/margins only) | frozen, `0x820a` | The flags group trips the limiter |
| 12-08 run 16 | `hd_60p_c16_fescale_lx` (59.94p, both axes + x = −4) | moving, split/glitchy; AIF4 size[2064] + AIF5 | Same picture class at 59.94p |
| 12-09 | `camcore_dump` A/B/C (stock APS-C HD 60p / stock FF 4K 24p / run-14 kit) | read-only | AIF5 = W2, the per-stripe **PFR** write-back; its size = FE record `+0xd4` (never patched: 320) |
| 12-09 run 17 | `hd_c16_t30_h6281lxp` (run 14 + PFR fields scaled: 320→208, 360→232, R x 280→184) | glitchy, AIF5 -3 **size[208]** | `+0xd4` sets W2's size, but the width was not the cause |
| 12-09 runs 18/19 | `hd_c16_t30_h6281lxt` / `lxtr` (+ 6K-style post-resize lead-in: L total 1388, x 4, margin 16; lxtr also R +4) | glitchy, unchanged | Reached CamCore exactly like 6K; not the cause |
| 12-09 runs 20/21 | `hd_c16_t30_h6281lxtrw` / `lxtrwc` (+ `CamDev1` window widths `+0x47a/+0x47e/+0x482`, `+0x376`) | **AIF5/0x2606 cleared**, unified moving image with L/R colour split | Narrowed colour split to unpatched right-stripe ISP MMIO blocks |
| 12-09 v7b | `hd_60p_c16_fescale_v7` (`8128×8128` @ 59.94p + all 4 v7 MMIO fixes: `CamDcv1`, `CamArc +0x210`, `CamDev1`, `CamDev2` `÷6`) | **CLEAN 59.94p live view**, `mode61`, **0 errors**; hung on REC | All ISP/colour-split bugs solved; REC hang traced to hardcoded 4K list at `0x63934dde` |
| 12-09 v7d | `hd_60p_c16_fescale_v7` (+ 1-byte REC fix `0x63934dde: 4b → 4d`, stock `0x63957624`) | **FIRST RECORDING (`C0001.MP4`)**: **`+51 %` H / `+39 %` V sharpness**, zero seam/colour split, `0x820a=0`, `AIF4=0`; occasional `AIF5 size[168]` refresh | True `2×2` oversampled 1080p 59.94p recording unlocked! |
| 12-09 **v7e** | **`hd_60p_c16_fescale_v7`** (`+0x0d4`: `168 → 160`) | **✅ 100 % CLEAN RECORDING (`C0003.MP4`, `540` frames)**: **`0 / 59` dropped frames**, **`0x820a=0`, `0x2606=0`, `AIF4=0`, `AIF5=0`** | **Production-ready 59.94p `2×2` oversampled 1080p!** |

## What 12-09 established

- **AIF5 = AIF channel W2**, the per-stripe **PFR** write-back (`CamCore::TanzPfrImage`), read back by R1. `ParamSetError 0x2606` is the same event: W2's error base is `0x2600`, and `-3` means the channel is still busy when re-armed.
- **CamCore is a static object at `0x640c92c8`.** Six `CamAif` objects at `+0x6c4..+0x7b4`, then CamNrMov `+0x3d0`, CamNrStl `+0x444`, CamSigMov `+0x4b8`, Rdc R0/W0/W1. A read-only dump of it (`camcore_dump/`) works on the camera.
- **W2's size comes straight from the FE stripe record** (`+0xd4` PFR out w×h, `+0xd8` R x start, `+0xdc` PFR w×h with margin). The firmware copies these halfwords without arithmetic (`0x637765d4`). Run 17 proved it: W2 then armed at 208.
- **All RAM-side geometry now matches the stock 6K→4K pattern** apart from sizes (PFR fields, post-resize lead-in, resize ratios). The glitches and the W2 stall did not change.
- **The PFR unit's mode is a hardware write.** `0x6377da58` picks mode 0–4 from runtime flags and writes it to `0xf3000c04` (+ `c30/c34/c68/ce0`) through the object's ISP base. No RAM dump can show it.
- Baseline: stock c16 without resize (run 7) is clean with **no** AIF lines, so W2/PFR work with c16's own geometry (2080 → 320, ÷6.5; 6K→4K uses 1968 → 328, ÷6.0).

Full reasoning: [`HD_60P_OVERSAMPLE_ROUTES_2026-12-08.md`](HD_60P_OVERSAMPLE_ROUTES_2026-12-08.md) (§9 and the 2026-12-09 sections).

## Next step (paused here)

`isp_reg_dump/` is built and offline-tested (13/13) but **not run**. It is the project's first hardware-register read: 22 firmware-used registers (PFR banks 0/1, AIF W1/W2), `mmap2` `PROT_READ` behind a live-base gate. Plan: stock FF 4K 24p first, then `hd_c16_t30_base` (clean c16), then `hd_c16_t30_h6281lxtr`. If the PFR mode differs between clean c16 and the kit, that is the fix target. If not, the cause is in the per-frame register lists and this route stays paused.

Built but not run: `hd_60p_c16_fescale_lxa` (run 16 + left stripe 1024), `hd_c16_t30_h6281xw/xf/xm` (lead-in x + one flag subset each).

## Folder map

| Folder / file | What it is |
|---|---|
| [`HD_60P_OVERSAMPLE_ROUTES_2026-12-08.md`](HD_60P_OVERSAMPLE_ROUTES_2026-12-08.md) | **Main report**: every route, the budget model, the stripe trace, runs 1–16 (§9) and the 12-09 sections (AIF5/PFR trace, CamCore dumps, runs 17–19) |
| [`HD_60P_OVERSAMPLE_FEASIBILITY_2026-12-03.md`](HD_60P_OVERSAMPLE_FEASIBILITY_2026-12-03.md) | First feasibility study: why c16 is the candidate |
| [`HD_60P_C16_HANDOFF_2026-12-03.md`](HD_60P_C16_HANDOFF_2026-12-03.md) | 12-03 log: v1–v4, PAL 50p, split tests, limiter-off test |
| [`C16_0x820a_LIMITER_TRACE_2026-12-03.md`](C16_0x820a_LIMITER_TRACE_2026-12-03.md) | Static trace of the `0x820a` ISP rate limiter |
| `IMX410_REGLIST_MATRIX_2026-12-08.txt` | Sensor register table decoded from `av-cam.bin` 4.04 |
| `isp_stripe_trace/` | FE stripe records: Unicorn lookups, field diffs, and the **R1f record generator** `r1f_fe_gen.py` (`--ratio`, `--axis h/v`, `--x-align 8`) + tests |
| `hd_60p_c16_fescale/` | R1f at 59.94p (v3; v1/v2 kept in subfolders) |
| `hd_60p_c16_fescale_x8/` | R1f v4 at 59.94p |
| `hd_c16_fescale_t30/` | R1f v3 records at stock 29.97p (diagnostic) |
| `hd_c16_t30_base/` | Same, with stock records (A/B baseline) + `ab_diff.py` (compares two k2dump snapshots) and the run 7/8 diff |
| `hd_c16_t30_honly/`, `hd_c16_t30_vonly/` | Axis bisect kits |
| `hd_c16_t30_x8/` | R1f v4 at stock 29.97p (run 11) |
| `hd_c16_t30_h6281/`, `_h6281l/`, `_h6281lx/`, `_h6281lf/` | Runs 12–15: H-only at ratio 6281, lead-in bisect |
| `hd_c16_t30_h6281xw/`, `_xf/`, `_xm/` | Lead-in x + one flag subset each (built, not run) |
| `hd_60p_c16_fescale_lx/`, `_lxa/` | Run 16 (59.94p + x = −4); `lxa` = + left stripe 1024 (built, not run) |
| `hd_c16_t30_h6281lxp/` | Run 17: run 14 + PFR fields scaled (`pfr_blocks.py`) |
| `hd_c16_t30_h6281lxt/`, `_lxtr/` | Runs 18/19: + 6K-style post-resize lead-in (`lead_blocks.py`) |
| `camcore_dump/` | Read-only dump of the CamCore object `0x640c92c8` (+ the YC tables); camera-tested |
| `isp_reg_dump/` | Read-only snapshot of 22 PFR / AIF W1–W2 hardware registers (built, offline-tested, **not run**) |
| `hd_60p_c16_50m_control/` | v4 59.94p c16 control (50M encoder) + the 4-block probe; template for the kits above |
| `hd_50p_c16_50m_control/`, `hd_60p_c16_split_*`, `c16_limiter_probe/`, `hd_60p_c16_oversample_test/` | 12-03 attempts (records of what failed) |
| `../tools/` | `disasm.py`, `pic_scan.py`, `callers.py`, `pic_resolve.py`, `litrefs.py` (capstone helpers; set `AVCAM_BIN`) |

## Running a kit (research only)

Each kit has `run_<name>.sh {dump|apply|putback|k2dump} [--dry-run | --firmware-shown 4.04]`. It uses the K2 USB service transport in [`windows/tools/camera_tests/K2_open_gate/`](../../windows/tools/camera_tests/K2_open_gate/), and every helper `.so` is pinned by SHA-256. The order we use:

1. `dump`, with the dial on **M** → expect `VERDICT READY (stock)`.
2. `apply` → expect the `DONE:` line printed in the kit's README.
3. Unplug USB. Power switch **OFF 5 s → ON** (don't pull the battery).
4. `apply` again (rewrites one log byte).
5. Dial to **Movie**: look at live view, **no REC**.
6. `k2dump` with the dial still on **Movie** (read-only camlog + memory snapshot).
7. Dial to **M**, `putback`, then `dump` → `VERDICT READY (stock)`.

Every helper checks the firmware identity, the LIRO header, the guard byte `G+0x3c` and the exact stock bytes before it writes. It refuses if anything differs, and reads back every write. It never touches the addresses that broke 24p before (`0x635d6106`, `0x63957d66`, `0x63957fe2`), and `G+0x3c` (`0x6433ccac`) is read-only.

**Offline checks:**
- `test_r1f_fe_gen.py`, the `gen_kit_c.py` scripts and `../tools/*.py` need your own `av-cam.bin` 4.04 (`AVCAM_BIN=...`).
- The `verify_and_emu.py` files also need the K2 helper emulator (`emu_m3og.py`) and a private K2 dump. Neither is in this repo, so they document the checks we ran rather than run as-is.

No firmware, camera dumps, clips or service-mode transcripts are included.
