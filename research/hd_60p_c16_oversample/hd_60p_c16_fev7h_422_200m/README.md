# Sony A7 III (`ILCE-7M3` FW `4.04`) — True `2×2` Oversampled 1080p 59.94p + High 4:2:2 ~194 Mb/s (`v7h`)

> [!IMPORTANT]
> **RAM-only, firmware `4.04` only, NTSC (`59.94p`) only.** Nothing is flashed to camera storage. A **10-second battery pull** (or running `putback`) returns the camera to 100 % stock. Every run verifies firmware identity, `G+0x3c == 00`, 11 context anchors, and exact stock bytes before writing. Use at your own risk.

> [!TIP]
> **Supersedes `v7e` (`hd_60p_c16_fescale_v7`).** `v7h` fixes the ~4 px horizontal stitch gap found at `x = 967 | 968` in `v7e` **and** upgrades the `HD 60p 50M` encoder rows to **H.264 High 4:2:2 10-bit-coded (`yuv422p10le`, up to `194 Mb/s` VBR)** — while keeping `1.0000` square pixels, **`0 / 809` dropped frames**, and **zero ISP/CamCore errors**.

---

## Verified On-Camera Results (`C0009.MP4`, FW `4.04`, NTSC)

| Metric | Stock APS-C 1080p 60p | `v7e` (`50M` / `4:2:2`) | **`v7h` (`hd_60p_c16_fev7h_422_200m`)** |
| :--- | :---: | :---: | :---: |
| **Sensor readout** | Line-skipped `1920×1080` (`c18`) | 1:1 `3840×2160` (`c16`) | **1:1 `3840×2160` (`c16`) → `2×2` FE pre-scale** |
| **Stream / Bitrate** | `High` `4:2:0` `~47 Mb/s` | `50M` / `~179 Mb/s` | **`High 4:2:2` `yuv422p10le`, `1920×1080`, `59.94p`, `173.0 Mb/s`** |
| **Sharpness vs stock S35 60p** | Baseline | `+51.0 %` H / `+39.1 %` V | **`+51.0 %` H / `+39.1 %` V** (identical `8128×8128` FE scaler) |
| **59.94p Cadence** | Smooth | `0` drops | **`0 / 809` near-duplicates (`810 / 810` unique frames, `min=0.242`)** |
| **Center Seam (`x=967\|968`)** | Clean | ❌ `z = +12.76` (~4 px gap) | **✅ `z = +0.43` (`ratio 1.040`, 100 % gone; `x=959\|960` `z = +0.50`)** |
| **Camlog Errors** | `0` | `0` | **`0x820a = 0`, `Lost CAMOUT_V = 0`, `AIF4 = 0`, `AIF5 = 0`** |
| **Pixel Aspect** | `1.0000` | `1.0000` | **`1.0000` (exact square pixels)** |

*(Note: As with all A7 III High 4:2:2 mods, the H.264 stream is 10-bit-coded `yuv422p10le` at ~170–194 Mb/s, while the upstream ISP YC source remains 8-bit.)*

---

## How `v7h` Fixed the `v7e` 4-px Center Seam Without Tripping `0x820a`

1. In `v7e` (`ratio 8128×8128`, `ee = 872`, `R margin = 36`), the right-stripe resizer started at `floor4(872 × 8128 / 4096) = 1728`, while `c16`'s stock input split was `1736` — leaving an `8` sensor-px (`4.03` output-px) horizontal gap at `x = 967 | 968` (`z = +12.76`).
2. Trying to fix it on the post-`CamArc` side (`v7f` `ee=876 / R margin=32`, `v7g` `ratio=8084 / ee=880 / R margin=28`) fixed the seam on camera but tripped `CamCore Start Error 0x820a` (~18 fps lag).
3. Auditing `av-cam.bin` (`4.04`) across stock 6K, 5K, and `c16` revealed the exact **pre-`CamArc` right-stripe crop window** (`R[+0x19e..+0x1ce]` and `R[+0x0ec]`):
   - `CamIn` (`R[+0x13a]=415`) splits R at `ea = 1664` (`416 × 4`).
   - Pre-`CamArc` crop `R[+0x19e/+0x1a6/+0x1ae] = 6` quads (`24` px) shifts R to `ec = 1664 + 24 = 1688` → effective input split `1688 + 48 = 1736`.
4. **`v7h` (`r1f_fe_v7h.py`)** keeps **100 % of `v7e`'s post-`CamArc` FE records byte-for-byte** (preserving `0x820a = 0` and `1.0000` square pixels) and shifts **only** R's pre-`CamArc` crop window by **`-2` quads (`-8` sensor px)**:
   - `R[+0x0ec]`: `1688 → 1680`
   - `R[+0x19e, +0x1a6, +0x1ae]`: `6 → 4` (safely above stock 6K's `2` and 5K's `0`)
   - `R[+0x1a2, +0x1aa, +0x1b2, +0x1ce]`: `549 → 547` (width `544` quads = `2176` px unchanged)
   - `R[+0x1b6, +0x1ba]`: `68..549 → 66..547` (inner width `482` quads = `1928` px unchanged)
   - Effective input split: **`1680 + 48 = 1728 == floor4(872 × 8128 / 4096)`** → **`0.000` px seam residual**.

---

## How to Apply to Your Sony A7 III (FW `4.04`, NTSC)

### Prerequisites
- **Camera:** Sony A7 III (`ILCE-7M3`) on **firmware `4.04`**, **NTSC** mode, **V60 or V90 SD card** recommended (sustained ~170–194 Mb/s).
- **Computer:** macOS or Windows with repo USB environment already set up (`macos/setup.command` or `windows\setup.cmd` + Zadig `libusb-win32` bound to `054C:0336`).

### Step 1 — Prepare the Camera (Once)
1. In the camera menu:
   - **File Format:** `XAVC S HD`
   - **Record Setting:** `60p 50M` (NTSC)
   - **APS-C / Super 35mm:** `On` *(required — `Off` stays stock full-frame 60p)*
   - **Proxy Recording:** `Off`
   - **USB Connection:** `Mass Storage`
2. Power switch **OFF 3 s → ON** so settings stick.
3. Turn the mode dial to **M** and connect USB.

### Step 2 — Dump (Read-Only Check) & Apply

**macOS:**
```bash
cd research/hd_60p_c16_oversample/hd_60p_c16_fev7h_422_200m
chmod +x run_c16_fev7h_422.sh
./run_c16_fev7h_422.sh dump --firmware-shown 4.04
./run_c16_fev7h_422.sh apply --firmware-shown 4.04
```

**Windows (from repo root):**
```cmd
python research\hd_60p_c16_oversample\hd_60p_c16_fev7h_422_200m\run_c16_fev7h_422.py dump --go --firmware-shown 4.04
python research\hd_60p_c16_oversample\hd_60p_c16_fev7h_422_200m\run_c16_fev7h_422.py apply --go --firmware-shown 4.04
```

- `dump` must report `VERDICT READY (stock)`.
- `apply` must end with `RESULT: SUCCESS` (`175` blocks / `640` bytes).

### Step 3 — Activate (Power Switch Only — Do NOT Pull Battery)
1. Unplug USB.
2. Turn the power switch **OFF for 5 seconds, then ON**.
3. Turn the mode dial to **Movie**, confirm **XAVC S HD `60p 50M`** and **APS-C / Super 35mm = On**, and record!

### Step 4 — Verify Your Clip
```bash
ffprobe -v error -select_streams v:0 -show_entries stream=profile,pix_fmt,width,height,r_frame_rate,bit_rate -of default=nw=1 C0001.MP4
```
Expect `profile=High 4:2:2`, `pix_fmt=yuv422p10le`, `1920×1080`, `60000/1001`, `~170–194 Mb/s`, crisp `2×2` oversampled detail, zero center seam, and smooth 59.94p motion.

### Step 5 — Restore Stock
Pull the battery for **10 seconds**, or run:
```bash
./run_c16_fev7h_422.sh putback --firmware-shown 4.04
```

---

## Pinned SHA-256 Checksums (`175` blocks / `640` bytes)
- `libJit_c16_fev7h_422_dump.so`:    `97f6467fa2af112b50d952cd34054d565f688a0b86458a7caf3e5323bc557210`
- `libJit_c16_fev7h_422_apply.so`:   `a25e4368fa2993a8be63ff1e98c166cba4dd30400753631871b740fe2ac2d588`
- `libJit_c16_fev7h_422_putback.so`: `8b9a2fec0321e519df1b19c75056dad762b760c2100005ef91d7f96038be9384`
