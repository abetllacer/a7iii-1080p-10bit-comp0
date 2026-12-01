# Sony A7 III (`ILCE-7M3` fw `4.04`) — True 1080p 10-bit 4:2:2 (`comp=0`) Research

> [!IMPORTANT]
> **RAM-only patch — nothing is permanently modified or flashed.**  
> Your camera goes **100% back to stock firmware `4.04` as soon as you pull the battery for ~10 seconds** (or run `putback`). Turning the power switch **OFF/ON** with the battery left in keeps the patch active until the battery is removed.

A **RAM-only** patch that enables **true, uncompressed-pipeline `1920×1080` 10-bit 4:2:2 (`H.264 High 4:2:2`, `yuv422p10le`)** internal recording on the **Sony A7 III (`ILCE-7M3`, firmware `4.04`)** at **`24p / 25p / 30p / 60p 50M`**.

- **Zero flash writes:** Everything runs in camera RAM over USB (`libJit`). Pulling the battery for ~10 seconds (or running `putback`) restores 100% stock firmware `4.04`.
- **Survives power-switch OFF/ON:** Turning the camera's power switch **OFF** (with the battery left in) suspends the body and **keeps the 10-bit patch active** when you switch it back **ON**.

> [!WARNING]
> **ILCE-7M3 firmware `4.04` only.** The launcher verifies `DeviceInfo.xml`, `LIRO` headers, and exact stock bytes before patching and refuses to write if anything does not match. Use at your own risk.

---

## Credits & Upstream Framework

This project is built on top of **[ArcaneLantern/a7iii-open-gate-test](https://github.com/ArcaneLantern/a7iii-open-gate-test)** (`CT1_usb_first_contact`, `K2_open_gate` USB/Jiritsu RAM-only runner, and `libJit` toolchain) and **[sony-pmca-re](https://github.com/ma1co/sony-pmca-re)** (`a82f5ba`). Full credit to **ArcaneLantern** for the safe USB service-mode loader and verification harness.

---

## Quick Start: Installation & Usage

### Camera Preparation (One-Time)
1. Set your camera menu to:
   - **File Format:** `XAVC S HD`
   - **Record Setting:** `24p 50M`, `25p 50M`, `30p 50M`, or `60p 50M`
   - **Proxy Recording:** `Off`
   - **USB Connection:** `Mass Storage`
2. Turn the camera power switch **OFF for 3s → ON** so those settings are saved across battery pulls.
3. Put the mode dial on **M (Stills)** before connecting USB.

---

### macOS

**Requirements:** macOS with Python **3.9+** (`python3` via python.org or Xcode Command Line Tools — no Homebrew needed).

1. **Install dependencies** (creates `macos/.venv` from `macos/requirements.txt`):
   ```bash
   cd macos
   chmod +x *.command
   ./setup.command
   ```
   *(Packages installed: `pyusb==1.3.1`, `pycryptodomex==3.24.2`, `libusb-package==1.0.30.1`.)*
2. **Optional dry-run** (no camera needed):
   ```bash
   ./dry_run.command
   ```
3. **Apply the 1080p 10-bit patch:**
   - Connect the camera via USB (dial on **M (Stills)**).
   - Run `./apply_10bit_1080p.command` (enter your macOS `sudo` password so macOS lets `libusb` claim the camera, then type `YES`).
4. **Reload the RTOS cache (CRITICAL — do NOT pull the battery):**
   - **Unplug USB.**
   - Turn the camera **power switch OFF for 5 seconds**, then **ON**.
   - *Why this matters:* `libJit` writes the patch from the camera's Linux core, while `av-cam.bin` (`SyncAICSetter`) runs on a separate **RTOS core** (`0x035c6000`). The 5-second power-switch OFF/ON suspends and resumes the body, flushing the RTOS L1 instruction cache so it loads the patched 10-bit code from RAM cleanly. Pulling the battery would wipe RAM back to stock.
   - Switch the dial to **Movie** and record a short test clip.
5. **Verify your recorded test clip:**
   - Check the `.MP4` in `ffprobe`, MediaInfo, or your NLE (DaVinci Resolve Studio / Premiere / Final Cut):
     ```bash
     ffprobe -v error -select_streams v:0 -show_entries stream=codec_name,profile,pix_fmt,bits_per_raw_sample,width,height,r_frame_rate -of default=noprint_wrappers=1 C0001.MP4
     ```
     Expected: `profile=High 4:2:2`, `pix_fmt=yuv422p10le`, `bits_per_raw_sample=10`, `1920x1080`, and a clean image with no green stripes.
6. **Restore stock 4.04:**
   - Either **pull the battery for 10 seconds**, or run `./putback_stock.command`.

---

### Windows

**Requirements:** Windows 10/11 with Python **3.10+** (installed from python.org with the `py` launcher) and **[Zadig](https://zadig.akeo.ie/)** (one-time driver setup).

1. **Install dependencies** (creates `windows\.venv` from `windows\requirements.txt`):
   - Double-click `windows\setup.cmd` (or run it in Command Prompt).
   *(Packages installed: `pyusb==1.3.1`, `pycryptodomex==3.24.2`.)*
2. **One-time USB driver setup (Zadig):**
   - When the script first switches the camera to Sony Service Mode (`USB 054C:0336`), Windows needs the **`libusb-win32`** driver bound to `054C:0336` via **Zadig** (`Options → List All Devices` → select the Sony `054C:0336` device → install `libusb-win32`). Leave Mass Storage (`054C:0C02`) on its default Windows driver.
3. **Apply the 1080p 10-bit patch:**
   - Connect the camera via USB (dial on **M (Stills)**).
   - Double-click `windows\apply_10bit_1080p.cmd` and type `YES`.
4. **Reload the RTOS cache (CRITICAL — do NOT pull the battery):**
   - **Unplug USB.**
   - Turn the camera **power switch OFF for 5 seconds**, then **ON**.
   - *Why this matters:* `libJit` writes the patch from the camera's Linux core, while `av-cam.bin` (`SyncAICSetter`) runs on a separate **RTOS core** (`0x035c6000`). The 5-second power-switch OFF/ON flushes the RTOS L1 instruction cache so it loads the patched 10-bit code from RAM cleanly. Pulling the battery would wipe RAM back to stock.
   - Switch the dial to **Movie** and record a short test clip.
5. **Verify your recorded test clip:**
   - Check the `.MP4` in `ffprobe`, MediaInfo, or your NLE (`profile=High 4:2:2`, `pix_fmt=yuv422p10le`, `bits_per_raw_sample=10`, `1920x1080`, clean image with no green stripes).
6. **Restore stock 4.04:**
   - Either **pull the battery for 10 seconds**, or double-click `windows\putback_stock.cmd`.

---

## How True 10-bit Was Enabled (`comp=0` Pipeline)

On stock A7 III firmware `4.04`, the internal movie pipeline runs in **AIC-compressed 8-bit 4:2:0** (`comp=1`, `1.000 B/px`) inside a `2.07 MB` frame pool (`0x295`). Simply flipping the H.264 encoder to 10-bit (`avc422`) is not enough because the upstream image buffer is still 8-bit 4:2:0.

`patch/m3hd_comp0.c` applies **24 targeted RAM patches**:
1. **Reassigns 1080p frame buffers (`yc_mode_table` at `0x6433a2ec`):** Switches 1080p modes (`b0`, `f8`, `11c`) from pool `0x295` (`2.07 MB` slots) to 4K's pool **`0x2d9`** (`8.29 MB` slots) and sets **`comp = 0`** (uncompressed `YC` buffer).
2. **Switches `VFX` transfer to `mode=6` (`0x63958fa6`, `0x639590c0`):** Updates `vfx_src_fmt` and `vfx_dst_fmt` from `0x04` to `0x06`.
3. **Disables AIC compression in `Sequence_Movie` & `SyncAICSetter`:** Bypasses AIC enable flags (`0x63957c5e`, `0x63957cd6`) and patches **all 6 `SyncAICSetter` ports** (`0`, `4`, `9`, `0xd`, `0xa`, `0xb` at `0x639313fa–0x6393152c`) to uncompressed mode `6`.
4. **Enables `H.264 High 4:2:2` 10-bit (`50M` profiles):** Patches `avc_start` and `create_ch` for **`60p`, `30p`, `25p`, and `24p` 50M** to `High 4:2:2` 10-bit.
5. **RTOS cache reload:** Because `libJit` writes RAM from the Linux core while `av-cam.bin` runs on the separate RTOS core (`0x035c6000`), the **5-second power switch OFF → ON** step flushes the RTOS L1 instruction cache so `SyncAICSetter` executes the patched code cleanly.

---

## Verification & Open Technical Questions

Live camera recordings (`ffprobe`: `H.264 High 4:2:2`, `yuv422p10le`, `bits_per_raw_sample=10`) show all four 10-bit LSB residues (`Y mod 4`) populated across smooth gradients and S-Log3 scenes:
- **`24p 50M` (smooth wall, S-Log3 / PP8):** `Y mod 4 = [73758, 74412, 74013, 74046]`
- **`60p 50M` (S-Log3 / PP8):** `Y mod 4 = [587686, 520559, 457113, 508242]`

> [!IMPORTANT]
> **Latest Static Firmware Trace Finding (`av-cam.bin`, `create_imola_enc_start_param` @ `0x639f12bc`):**
> `sfmc_enc_codec_video` (`0x636898d0`) **hardwires `input_image_chroma = 0`** at `0x63689922` (`00 23 e3 61`), and reads `input_image_compress` (`0x6461ad7e`) and `input_image_bit_depth` (`0x6461b006 + class*4`) from the boot-built `pin_param_table` (`0x6461ad46`).  
> With `compress = 0` and `chroma = 0`, `create_imola_enc_start_param` always selects **`InputFormat = 6`**, where **`input_image_bit_depth` is ignored and the encoder reads the input buffer as 8-bit**.
>
> **Next steps under active test:**
> 1. **Dump `pin_param_table` (`0x6461ad46`)** in-session after recording to read the stock `compress` byte, mode→class map, and `depth` curve.
> 2. **Test `InputFormat = 2` (`compress = 3`, `depth = 1`):** Compressed 10-bit YC (the firmware's own `compress == 3` branch *requires* `depth == 1`, needs no code patch, and could potentially work at both 1080p and 4K).
> 3. **Test `InputFormat = 5` (`compress = 0`, `chroma = 1`, `depth = 1`):** Uncompressed 10-bit 4:2:2 on `hd_comp0` by patching `0x63689922` (`00 23 e3 61` → `01 23 e3 61`) alongside `pin_param_table`.
> 4. **Live `YC` DRAM snapshot & `100 Mbps` / 6K-oversampled `1080p` experiments.**

> [!NOTE]
> **Caveat on `mode=6` packing and `Y mod 4`:** Lossy H.264 10-bit encoding (`High 4:2:2`) can populate all four `Y mod 4` bins even from an 8-bit source, and we have not yet dumped a live `YC` DRAM buffer in `mode=6` to confirm its exact pixel packing.

---

## Why This Differs From Stock 8-bit and `avc422`

| Mode | Upstream `YC` Buffer | Encoder Output | Notes |
| :--- | :--- | :--- | :--- |
| **Stock 8-bit** | `comp=1` (AIC 8-bit 4:2:0) | `High` (`yuv420p`, 8-bit) | 256 levels/ch, 4:2:0 chroma — prone to banding in S-Log2/S-Log3 skies and walls. |
| **`avc422` only (`comp=1`)** | `comp=1` (AIC 8-bit 4:2:0) | `High 4:2:2` (`yuv422p10le`, 10-bit) | Encoder writes 10-bit 4:2:2, **but the upstream `YC` buffer is still AIC-compressed 8-bit 4:2:0.** |
| **This Patch (`comp=0`)** | **`comp=0` (`mode=6`, pool `0x2d9`)** | **`High 4:2:2` (`yuv422p10le`, 10-bit)** | Eliminates upstream AIC compression and feeds uncompressed `mode=6` (`comp=0`) `4:2:2` into the 10-bit `High 4:2:2` encoder. |

---

## Why It Is Limited to 1080p (and Not 4K)

From the camera's `DmmConfig.bin` memory pool table:
- **1080p `comp=0`** (`4.15 MB` at `2.0 B/px`, `5.18 MB` at `2.5 B/px`, or `8.29 MB` at `4.0 B/px`) fits inside stock 4K pool **`0x2d9`** (`6` slots of **`8.29 MB`** / `8,294,400` bytes).
- **4K (`3840×2160`) `comp=0`** requires **`16.59 MB`/frame** even at `2.0 B/px` (`20.74 MB` at `2.5 B/px`) — **`2×+` larger than the largest stock movie pool slot** in `DmmConfig.bin`.

### Ongoing 4K Research — Is True 4K 10-bit (`comp=0`) Possible?

4K true 10-bit is **not solved yet** and faces two major hurdles on ILCE-7M3:
1. **The `16.59 MB`/frame pool wall (`comp=0`):** No stock movie pool in `DmmConfig.bin` has `16.59 MB` slots. Running 4K uncompressed (`comp=0`) would require either re-partitioning/resizing a RAM pool cleanly without starving the ISP/encoder, or finding a **10-bit compressed AIC mode (`comp=1`)** instead of `comp=0` (unproven).
2. **Remaining 4K AIC hardware units:** Even after patching all 37 `apl_mov_set_aic` calls, `rc_vmc`, `spica_comp`, and flipping `Spica` ports `0x33..0x38` to `mode=6`, live 4K `comp=0` tests still output **64-px vertical green AIC stripes**, and bank-0 ports `0x2b`/`0x2c` (plus banks `1..3`) remain in `mode=4`.

*(Note: **4K `avc422`** — encoding the stock 8-bit 4:2:0 `comp=1` buffer into a clean `3840×2160` `H.264 High 4:2:2` 10-bit `96.7 Mb/s` bitstream — **does** work on live hardware at `24p 100M`, though it is not true 10-bit from the ISP like this 1080p `comp=0` patch.)*

---

## Research Status, Further Testing & Community Contributions

This repository is an **active research release**. Everything here is RAM-only and safe to test on `ILCE-7M3` fw `4.04`, and **community testing, feedback, and independent verification are strongly encouraged!**

### Open Questions We Are Testing Next
1. **Exact DRAM pixel packing of `mode=6` (`fmt=7`):**
   - Disassembly of `av-cam.bin` confirms `0x63946614` computes the 64-px-aligned pixel width (`1920`) and `0x639d92c8` writes `mode=6, fmt=7, en0=0` to the AIC port MMIO register, while the byte-level packing happens in hardware.
   - Because `yc_mem_handles` (`0x6435664c`) are already freed (`0xffff`) once switched to `M`/USB mode, confirming whether `mode=6` writes **10-bit 4:2:2** (`2.5 B/px` = `5.18 MB`, or padded `8.29 MB`) vs. **8-bit 4:2:2** (`2.0 B/px` = `4.15 MB`) requires a **delayed Movie-state DRAM snapshot** taken while recording is active.
2. **Upstream 10-bit precision vs. H.264 10-bit encoder quantization:**
   - Patching *only* the `50M` `High 4:2:2` encoder profiles (`comp=1`, stock `YC`/`VFX`/`SyncAICSetter`) produces green AIC glitches in 1080p, proving the encoder genuinely reads the uncompressed `mode=6` buffer rather than stock `comp=1` 4:2:0.
   - Still, `Y mod 4` occupancy alone is not sufficient proof of upstream 10-bit precision, so we welcome independent shadow-push, grading, and bitstream analysis on `comp=0` clips.

### How You Can Help Test & Share Feedback
- **Test on your A7 III (fw `4.04`):** Try `24p`, `25p`, `30p`, and `60p` (`50M`), especially in **S-Log2 / S-Log3** on smooth gradients, skies, and underexposed shadows (`-1` to `-2 EV`).
- **Compare against stock 8-bit:** Shoot a locked-off A/B pair (stock 8-bit `High` vs. `comp=0` `High 4:2:2`), push shadows/contrast in your NLE, and check for banding and chroma edge quality.
- **Open an Issue or Discussion:** Share your original camera `.MP4` clips (with exact recording mode, shutter, aperture, ISO, and Picture Profile), `ffprobe` / MediaInfo / NLE results, or ideas for `mode=6` DRAM capture and 4K research!

---

## Repository Contents

- `patch/m3hd_comp0.c` — C source for the 24-block RAM patch (`apply` & `putback`)
- `patch/build.sh` — Optional ARM cross-compile script (`arm-linux-gnueabi-gcc`)
- `patch/libJit_hd_comp0_apply.so` / `libJit_hd_comp0_putback.so` — Prebuilt, SHA-256-verified camera helpers
- `patch/run_hd_comp0.py` — SHA-256-checked launcher
- `windows/` — `setup.cmd`, `requirements.txt`, one-click `.cmd` launchers, and minimal `CT1` / `K2` / `sony-pmca-re` USB runner
- `macos/` — `setup.command`, `requirements.txt`, and one-click `.command` launchers
