# Oversampled 1080p 60p (APS-C 4K → 1080p), 4:2:2 200 Mb/s — current goal, **in research**

> [!WARNING]
> **Not working yet. Nothing here records a usable clip.** These are RAM-only research kits that were run on one camera in live view, to find out why the picture breaks. Don't use them as a mod. ILCE-7M3 firmware `4.04`, **NTSC (59.94p) only**.

## The goal

**XAVC S HD 59.94p, 1920×1080, H.264 High 4:2:2 10-bit-coded at about 200 Mb/s, from an oversampled readout.**

- **Stock 1080p 60p** on the A7 III comes from a line-skipped sensor readout, so it's soft. In the [main README](../../README.md) this was marked *blocked*, because the full-frame 6K readout is too slow for 60p.
- **New route:** the sensor's **APS-C 4K mode (`c16`)** reads a 3840×2160 area **1:1** (no skipping). Shrunk 2:1 in both directions, that gives a true **2×2-oversampled 1920×1080**, at the cost of the APS-C crop (1.5×).
- **Encoder side:** already proven on this camera. High 4:2:2 recorded at 150 Mb/s at 60p, and at 200 Mb/s at 120p ([`hd_120p_422_200m`](../hd_120p_422_200m/)). The open problem is getting a clean c16 picture at 60p into the encoder.

## Where it stands (2026-12-08)

| # | Step | Status |
|---|---|---|
| 1 | Route APS-C 60p to the c16 sensor mode (`0x63d42274`: `32 20 → 4c 20`) and pipeline 1 | ✅ Clean live view at c16's stock 29.97p (4-block probe, 2026-12-03) |
| 2 | Run c16 at 59.94p (sensor + DFE timing) | ✅ Sensor and DFE stream 3840×2160 at 59.94p (`hd_60p_c16_50m_control` v4: +219 frames in lockstep) |
| 3 | ISP per-stripe rate limiter (`CamCore Start Error 0x820a`) | ✅ Passed by shrinking each stripe ~2× in the front end (FE): route **R1f** (`hd_60p_c16_fescale`) |
| 4 | Clean picture from the shrunk stripes | 🔶 **Current step.** The horizontal shrink stalls the stripe pipeline; the vertical shrink works. Fix candidate (v4) built, not run yet |
| 5 | Clean picture at 59.94p | ⬜ Kit built (`hd_60p_c16_fescale_x8`), waits for step 4 |
| 6 | Press REC: c16 59.94p records | ⬜ |
| 7 | 60p High 4:2:2 200 Mb/s encoder rows on top | ⬜ (rows proven separately; not combined yet) |

## What the camera runs showed

All runs are **live view only** (no REC). Every run ended with `putback` and a `dump` showing `VERDICT READY (stock)`.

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

**Prime suspect now:** the right stripe's output x position. R1f set it to **875 (odd)**; every stock value is a multiple of 8 (1736; half-value field 868). **v4** rounds it down to **872** (and 436), which also makes the merged picture exactly **1920×1080**. The full reasoning is in [`HD_60P_OVERSAMPLE_ROUTES_2026-12-08.md`](HD_60P_OVERSAMPLE_ROUTES_2026-12-08.md) §9.

## Next runs

1. `hd_c16_t30_x8`: v4 records at stock 29.97p. Clean → the odd x was the bug.
2. `hd_60p_c16_fescale_x8`: v4 at 59.94p.
3. If both are clean: REC at 59.94p, then add the 4:2:2 200 Mb/s encoder rows.

## Folder map

| Folder / file | What it is |
|---|---|
| [`HD_60P_OVERSAMPLE_ROUTES_2026-12-08.md`](HD_60P_OVERSAMPLE_ROUTES_2026-12-08.md) | **Main report**: every route, the budget model, the stripe trace, and runs 1–10 (§9) |
| [`HD_60P_OVERSAMPLE_FEASIBILITY_2026-12-03.md`](HD_60P_OVERSAMPLE_FEASIBILITY_2026-12-03.md) | First feasibility study: why c16 is the candidate |
| [`HD_60P_C16_HANDOFF_2026-12-03.md`](HD_60P_C16_HANDOFF_2026-12-03.md) | 12-03 log: v1–v4, PAL 50p, split tests, limiter-off test |
| [`C16_0x820a_LIMITER_TRACE_2026-12-03.md`](C16_0x820a_LIMITER_TRACE_2026-12-03.md) | Static trace of the `0x820a` ISP rate limiter |
| `IMX410_REGLIST_MATRIX_2026-12-08.txt` | Sensor register table decoded from `av-cam.bin` 4.04 |
| `isp_stripe_trace/` | FE stripe records: Unicorn lookups, field diffs, and the **R1f record generator** `r1f_fe_gen.py` (`--ratio`, `--axis h/v`, `--x-align 8`) + tests |
| `hd_60p_c16_fescale/` | R1f at 59.94p (v3; v1/v2 kept in subfolders) |
| `hd_60p_c16_fescale_x8/` | R1f **v4** at 59.94p (next) |
| `hd_c16_fescale_t30/` | R1f v3 records at stock 29.97p (diagnostic) |
| `hd_c16_t30_base/` | Same, with stock records (A/B baseline) + `ab_diff.py` (compares two k2dump snapshots) and the run 7/8 diff |
| `hd_c16_t30_honly/`, `hd_c16_t30_vonly/` | Axis bisect kits |
| `hd_c16_t30_x8/` | R1f **v4** at stock 29.97p (next) |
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
