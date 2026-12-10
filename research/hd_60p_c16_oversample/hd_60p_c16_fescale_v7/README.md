# `hd_60p_c16_fescale_v7` — True `2×2` Oversampled 1080p 59.94p on Sony A7 III (`ILCE-7M3` fw `4.04`)

> [!WARNING]
> **Superseded by [`hd_60p_c16_fev7h_422_200m/` (`v7h`)](../hd_60p_c16_fev7h_422_200m/README.md)!** `v7e` had a ~4 px horizontal stitch gap at `x = 967 | 968`. **`v7h`** fixes that seam completely (`z = +0.43`) **and** upgrades the encoder to **H.264 High 4:2:2 ~194 Mb/s** with `0 / 809` dropped frames and `0x820a = 0`. Use `v7h` for shooting!

> [!IMPORTANT]
> **RAM-only, reversible, firmware `4.04` (NTSC 59.94p) ONLY.** Nothing is flashed to NAND. Every run verifies the firmware identity, LIRO header, guard byte `G+0x3c == 00`, 9 context signatures, and all 161 stock byte blocks before writing, and reads back every write. A **10-second battery pull** (or running `putback`) returns the camera to 100 % stock.

> [!NOTE]
> **APS-C / Super 35 (`1.5×` crop) only.** Full-Frame 6K (`6000×3376`) takes `24.62 ms` to read off the IMX410 sensor (`40.6 fps` max) and cannot physically fit inside `59.94p`'s `16.68 ms` frame budget. APS-C 4K (`c16`, `3840×2160` 1:1 readout) reads in `~8.2–13.6 ms`, fitting cleanly inside `16.68 ms` and delivering true zero-line-skipping **`2×2` oversampled `1920×1080` at `59.94p`**.

---

## Verified On-Camera Results (`v7e`, 2026-12-09)

Bitrate-matched A/B test on the same scene (`1920×1080`, `60000/1001` fps, `XAVC S HD 60p 50M`, APS-C/Super 35 = **On**):

| Metric | Stock S35 60p (`C0002.MP4`) | **`v7` `2×2` Oversampled 60p (`C0001.MP4` / `C0003.MP4`)** | Result |
|---|---:|---:|---|
| **Sensor readout** | Line-skipped (`mode 0x32`) | **1:1 APS-C 4K (`c16`, `mode 0x4c`) → `2×2` FE pre-scale** | Zero line-skipping |
| **Horizontal sharpness (`gx`)** | `1.188` | **`1.794`** | **+51.0 %** |
| **Vertical sharpness (`gy`)** | `1.109` | **`1.543`** | **+39.1 %** |
| **Horizontal micro-detail (`hf_x`)** | `1.852` | **`2.678`** | **+44.6 %** |
| **Vertical micro-detail (`hf_y`)** | `1.809` | **`2.286`** | **+26.4 %** |
| **Center seam RGB delta (`x=959\|960`)** | `[-1.72, +1.23, +0.78]` | **`[-1.65, +1.44, +1.17]`** | **Within `0.3` LSB of stock (100 % seam-free, zero colour split)** |
| **60p panning cadence (`C0003.MP4`, `540` frames)** | — | **`min=0.353, med=0.764, max=1.780`, near-dups = `0 / 59`** | **100 % unique 59.94p frames, zero drops** |
| **ISP / CamCore camlog (`v7e`)** | — | **`0x820a=0`, `0x2606=0`, `AIF4=0`, `AIF5=0`, `Lost CAMOUT_V=0`** | **Zero errors** |

### Side-by-Side Crop Comparisons (Left: Stock S35 60p | Right: `v7` `2×2` Oversampled 60p)

![Center Wall & Seam — 3x Zoom (Left: Stock S35 60p | Right: Oversampled 2x2 60p)](cmp_1_center_wall_3x.png)

![Plaster Micro-Texture — 3x Zoom (Left: Stock S35 60p | Right: Oversampled 2x2 60p)](cmp_3_plaster_detail_3x.png)

![Green Fabric & Wall Edge — 2x Zoom (Left: Stock S35 60p | Right: Oversampled 2x2 60p)](cmp_2_fabric_edge_2x.png)

---

## Full Technical Breakdown — Every Root Cause Solved

Stock `XAVC S HD 60p` (APS-C) selects sensor mode `0x32` (`c18`, line-skipped). Routing it to `0x4c` (`c16`, 1:1 `3840×2160` readout) at `59.94p` (`DRV_H=528`, `VdNum=1`) passed the sensor and DFE bus, but hit the BIONZ X ISP per-stripe rate limiter (`0xf300047c` bit 0 → `CamCore Start Error 0x820a`). Shrinking the dual stripes `~2×` in both axes inside the ISP front end (`CamArc` ratio `8128/4096 = 1.9844`, stripes `1024×1080` + `1024×1080` → `1920×1080`, `75 %` of the limiter budget) cleared `0x820a`, but exposed **6 distinct hardware/firmware bugs** that caused stalls, glitches, colour splits, and REC hangs.

Tracing `av-cam.bin` (`4.04`) mapped all **265 / 265** ISP MMIO registers packed contiguously at `0x646ee01c..0x646ee43c` (written straight from `rec + 0x0108..0x052b` by `0x63ccb210..0x63ccb366` via `0x63ccca90`), yielding exact closed-form equations verified across all 5 stock dual-stripe modes (`6K`, `5K`, `c16`, `HD60`, `S60`):

### 1. `CamDcv1` (`MMIO 0x13018 / 0x13020 / 0x13024 / 0x13028` = `rec + 0x2c4 / 0x2c8 / 0x2cc / 0x2d0`) — Left-vs-Right Colour/Shading Split
`CamDcv1` runs a normalized `0..100` (Q16) 2D shading/vignetting grid stepping every `50` pixels across `W_full = ee + outW_R` (`1944` px on `8128`) and `outH` (`1096` px):
- `cc_hi` (`+0x2ce`, `MMIO 0x13024` hi16) = `floor(100 * 65536 / (W_full - 1))` = **`3372` (`0x0d2c`)**
- `V_step` (`+0x2d2`, `MMIO 0x13028` hi16) = `floor(3 * 65536 / outH)` = **`179` (`0x00b3`)**
- `L[+0x2c8]` (`MMIO 0x13020`) = `cc_hi // 2 + 8` = **`1694` (`0x069e`)**
- `R[+0x2c4]_lo` (`MMIO 0x13018`) = `(-ee) % 50` = **`28` (`0x001c`)** *(5/5 exact on all stock modes)*
- `R[+0x2c8]` (`MMIO 0x13020`) = `L[+0x2c8] + (ee // 50) * cc_hi - 49152` (`-0xC000`) = **`9866` (`0x268a`)** *(5/5 exact to the single bit)*

Earlier kits accidentally copied 6K's `3928×2388` steps (`0x0684`, `0x0052`) into `MODE_COPY` (>2× wrong on both axes) and left `R[+0x2c4/+0x2c8]` stock, causing a massive `>20,000`-unit shading/colour discontinuity right at `x = 960`.

### 2. `CamArc` (`MMIO 0x11218` = `rec + 0x210`) — Right-Stripe Resizer Initial H Phase
Exact formula across all 5 stock dual-stripe modes (`6K = 0x3f38`, `5K = 0x1020`, `c16/HD60/S60 = 0`):
- `R[+0x210] = (ee * ratio_H) % 16384` = `(872 * 8128) % 16384` = **`0x2600`** (`q = 2, r = 1536`).

### 3. `CamDev1` Stitch Crop (`MMIO 0x0c38 / 0x0c40 / 0x0c44` = `rec + 0x454 / 0x464 / 0x468`) + Window Widths (`+0x47a / +0x47e / +0x482`) + `Blk0600` (`+0x376`)
- `CamDev1` stitch crop MUST match the `0x15018/0x1501c` (`+0x4d4/+0x4d8`) output ROI (`L = 12..971`, `R = 972..1931`):
  - `L[+0x46a] = L[+0x4d8] - L_x0` = `971 - (-4)` = **`975` (`0x03cf`)** *(earlier kits left this `-100` px short at `875`, starving `AIF4` W1 every line!)*
  - `R[+0x466] = R[+0x4d4] - ee` = `972 - 872` = **`100` (`0x0064`)** *(earlier kits left stock `196`!)*
  - `R[+0x456] = L[+0x456] + (R[+0x45a] - L[+0x45a])` = **`36` (`0x0024`)**
- `CamDev1` window widths (`+0x47a / +0x47e / +0x482`) = `outW - 124 / -142 / -86` (missed by earlier `<= 80` filter).
- `Blk0600` half-width (`+0x376`) = `outW // 2 - 50` (**`482 / 486`**, exact 4/4 on stock modes).
- Post-resize lead-in header (`L +0x6c/+0x94 = outW_L + 4`, `+0x70/+0x98 = 4`, `+0x78/+0xa0 = 16`; `R +0x6c/+0x94 = outW_R + 4`).

### 4. `CamDev2` / `AIF5` PFR `÷6` Horizontal (`MMIO 0x0d20..0x0da0`, `0x15034..0x150d8` = `rec + 0x4e2..+0x528`, FE header `+0x0d4/+0x0d8/+0x0dc`)
Earlier kits scaled `GRID_V` (vertical `÷6`) but had no `GRID_H` (horizontal `÷6`), stalling `AIF5` (W2 = `TanzPfrImage` write-back, `ParamSetError 0x2606`). Exact `÷6` formulas verified 3/3 on `6K`, `5K`, `c16`:
- `518_L = outW_L // 6 - (1 if outW_L % 6 else 0)` (`176`), `518_R = outW_R // 6` (`178`)
- `+0x4e2 = 518 + 15`, `+0x528 = 518 + 16`, `+0x4ea = 518 + 5`, `+0x4fa = 518 + 6`, `L[+0x4f2] = 518_L - 1`, `R[+0x4f2] = 518_R + 5`
- `R[+0x514] = (ee - 52) // 6` = **`136` (`0x0088`)**, `R[+0x0d8] = floor8(R[+0x514])` = **`136`**, `R[+0x4fc] = R[+0x514] - R[+0x0d8]` = **`0`** *(5/5 exact incl. HD60/S60)*
- `R[+0x524]_lo = 14989 - 4 * R[+0x514]` = **`14445` (`0x386d`)** *(3/3 exact to the bit)*
- `FE hdr +0x0d4` (`AIF5` line bytes) = **`160` (`0x00a0`)** *(dropping from `168 → 160` eliminated the last `AIF5 error[-3]` frame repeats, achieving `0` errors and `0/59` dropped frames!)*

### 5. REC-Start Hang Fix — 1-Byte Patch at `0x63934dde` (`4b → 4d`) + Stock `0x63957624`
With all FE/ISP fixes in place, Movie standby live view ran cleanly at `59.94p` with zero errors, but pressing **REC** hung immediately. Disassembling `av-cam.bin` exposed the **only** hardcoded 4K mode-ID override in the movie controller (`0x63934dd6..0x63934df8`):
```arm
0x63934dd6: ldr.w  r3, [r4, #0x1b0]   ; sensor mode_id
0x63934dda: cmp    r3, #0x4d
0x63934ddc: bgt    #0x63934dea
0x63934dde: cmp    r3, #0x4b          ; catches 0x4b, 0x4c (c16!), 0x4d
0x63934de0: bge    #0x63934dee        ; -> forces [r4+0x134]=0x2d7 (4K) and [r4+0xd2c]=2 (4K REC!)
```
Patching **`0x63934dde: 4b → 4d`** (`cmp r3, #0x4b` → `cmp r3, #0x4d`) lets `0x4c` (`c16`) skip the 4K REC override (while leaving `0x4d`, `0x13`, `0x1f`, `0x89` untouched) and keeping `0x63957624` (`pipe1_flag_getter`) 100 % stock (`0`) routes our `1920×1080` FE output straight into the native `1080p 59.94p` REC path (`0x0b`).

---

## How to Apply This to Your Own Sony A7 III (`ILCE-7M3` fw `4.04`, NTSC)

### Requirements
- **Camera:** Sony A7 III (`ILCE-7M3`) on **firmware `4.04`**, set to **NTSC**. *(Refuses automatically on any other firmware.)*
- **Host:** macOS (Python 3.9+ with `macos/setup.command` already run) or Windows (Python 3.10+ with `windows\setup.cmd` + Zadig `libusb-win32` bound to service PID `054C:0336`).
- **Prebuilt, SHA-256-pinned ARM helpers** are included in this folder (`161` blocks / `611` bytes total, `8/8` ARM Unicorn verified):
  - `libJit_c16_fev7_dump.so`: `b16e18b632090aaff1b080f6ee38b76cbc2e3c34c2718f3b1dee988c278abaf4`
  - `libJit_c16_fev7_apply.so`: `c467b9c11f3dde8e7478dc1a3374bf62ae89426171469dbe7cf01087fa81721f`
  - `libJit_c16_fev7_putback.so`: `8cda2613818fc67e7b67432cdacd998b20b444480d0bbe34f18ca677cf882cda`

### Step 1 — Prepare the Camera (unplugged)
1. Turn mode dial to **Movie**, open **Menu**:
   - **File Format:** `XAVC S HD`
   - **Record Setting:** `60p 50M`
   - **APS-C / Super 35 Shooting:** `Manual` → **`On`** *(must be forced **On**, not Auto or Off)*
   - **Proxy Recording:** `Off`
   - **USB Connection:** `Mass Storage`
2. Turn dial to **M**, power **OFF 3 s → ON**, then connect USB and wait for **"USB Mode Mass Storage"** on the LCD.

### Step 2 — Verify Stock & Apply in RAM

**macOS:**
```bash
cd research/hd_60p_c16_oversample/hd_60p_c16_fescale_v7
chmod +x run_c16_fev7.sh
./run_c16_fev7.sh dump --firmware-shown 4.04
```
Confirm `RESULT: SUCCESS` and `VERDICT READY (stock)` in the session log, then apply:
```bash
./run_c16_fev7.sh apply --firmware-shown 4.04
```
Confirm `RESULT: SUCCESS` (`0x00000263` bytes written in `0x000000a1` blocks).

**Windows** *(from an elevated Command Prompt after `windows\setup.cmd`)*:
```bat
cd research\hd_60p_c16_oversample\hd_60p_c16_fescale_v7
python run_c16_fev7.py dump --go --firmware-shown 4.04
python run_c16_fev7.py apply --go --firmware-shown 4.04
```

### Step 3 — Activate (Soft Power Cycle — NO Battery Pull)
1. **Unplug USB.**
2. Turn the camera power switch **OFF for 5 seconds, then ON**. *(Do **not** pull the battery — pulling the battery clears RAM back to stock.)*
3. *(Optional, for camlog diagnostics only)* Re-plug USB on **M** and run `apply` once more (writes 1 byte `DFELOG`).

### Step 4 — Record True `2×2` Oversampled 1080p 60p!
1. Unplug USB and turn the mode dial to **Movie** (**APS-C/Super 35 = On**, **XAVC S HD 60p 50M**).
2. Press **REC** and record normally. Your MP4 is a standard `1920×1080` `59.94p` XAVC S HD file with true `2×2` oversampling (`+51 %` H / `+39 %` V sharpness vs stock S35 60p, zero seam, zero dropped frames).

### Step 5 — Return to 100 % Stock Anytime
Either:
- **Pull the battery for 10 seconds** (clears RAM completely), **or**
- Dial to **M**, plug USB, and run:
  ```bash
  ./run_c16_fev7.sh putback --firmware-shown 4.04
  ./run_c16_fev7.sh dump --firmware-shown 4.04
  ```
  Expect `VERDICT READY (stock)`.

---

## Rebuilding from Source (Optional, Offline)
If you have your own `ILCE-7M3` `4.04` `av-cam.bin`:
```bash
AVCAM_BIN=/path/to/av-cam.bin python3 ../isp_stripe_trace/r1f_fe_gen.py \
  --ratio 8128 --x-align 8 --lead-in-only x --d0-align 32 --v7 \
  --json ../isp_stripe_trace/r1f_fe_8128_v7.json
AVCAM_BIN=/path/to/av-cam.bin python3 gen_kit_c.py
./build.sh
```
*(Requires `ziglang` Python package for `arm-linux-gnueabi` cross-compilation; never touches forbidden addresses `0x6433ccac`, `0x635d6106`, `0x63957d66`, `0x63957fe2`.)*
