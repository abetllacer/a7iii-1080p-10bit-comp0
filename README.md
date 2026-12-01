# Sony A7 III (`ILCE-7M3` fw `4.04`) — 1080p `comp=0` & 10-bit `High 4:2:2` Research

> [!IMPORTANT]
> **RAM-only patch — nothing is permanently modified or flashed.**  
> Your camera goes **100% back to stock firmware `4.04` as soon as you pull the battery for ~10 seconds** (or run `putback`). Turning the power switch **OFF/ON** with the battery left in keeps the patch active until the battery is removed.

> [!NOTE]
> **Current Research Status (Honest Summary):**  
> This patch successfully records clean **`1920×1080` `H.264 High 4:2:2` 10-bit-coded (`yuv422p10le`)** video at **`24p / 25p / 30p / 60p 50M`** with upstream AIC compression disabled (`comp=0`, pool `0x2d9`, `mode=6`).  
> **However, static tracing of `av-cam.bin` (`create_imola_enc_start_param` @ `0x639f12bc` and `sfmc_enc_codec_video` @ `0x636898d0`) shows this build does NOT yet feed true 10-bit input into the encoder:** `sfmc_enc_codec_video` hardwires `input_image_chroma = 0` at `0x63689922`, so `compress = 0` currently lands on **`InputFormat = 6`**, where `input_image_bit_depth` is ignored and the encoder reads the input buffer as **8-bit**.  
> See **[Next Steps Toward True 10-bit](#next-steps-toward-true-10-bit-inputformat-2--5)** below for the newly identified `InputFormat = 2` and `InputFormat = 5` paths.

> [!WARNING]
> **ILCE-7M3 firmware `4.04` only.** The launcher verifies `DeviceInfo.xml`, `LIRO` headers, and exact stock bytes before patching and refuses to write if anything does not match. Use at your own risk.

---

## Credits & Upstream Framework

This project is built on top of **[ArcaneLantern/a7iii-open-gate-test](https://github.com/ArcaneLantern/a7iii-open-gate-test)** (`CT1_usb_first_contact`, `K2_open_gate` USB/Jiritsu RAM-only runner, and `libJit` toolchain) and **[sony-pmca-re](https://github.com/ma1co/sony-pmca-re)** (`a82f5ba`). Full credit to **ArcaneLantern** for the safe USB service-mode loader, firmware tracing, and verification harness.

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
3. **Apply the RAM patch:**
   - Connect the camera via USB (dial on **M (Stills)**).
   - Run `./apply_10bit_1080p.command` (enter your macOS `sudo` password so macOS lets `libusb` claim the camera, then type `YES`).
4. **Reload the RTOS cache (CRITICAL — do NOT pull the battery):**
   - **Unplug USB.**
   - Turn the camera **power switch OFF for 5 seconds**, then **ON**.
   - *Why this matters:* `libJit` writes the patch from the camera's Linux core, while `av-cam.bin` (`SyncAICSetter`) runs on a separate **RTOS core** (`0x035c6000`). The 5-second power-switch OFF/ON suspends and resumes the body, flushing the RTOS L1 instruction cache so it loads the patched code from RAM cleanly. Pulling the battery wipes RAM back to stock.
   - Switch the dial to **Movie** and record a short test clip.
5. **Verify your recorded test clip:**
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
3. **Apply the RAM patch:**
   - Connect the camera via USB (dial on **M (Stills)**).
   - Double-click `windows\apply_10bit_1080p.cmd` and type `YES`.
4. **Reload the RTOS cache (CRITICAL — do NOT pull the battery):**
   - **Unplug USB.**
   - Turn the camera **power switch OFF for 5 seconds**, then **ON**.
   - Switch the dial to **Movie** and record a short test clip.
5. **Verify your recorded test clip:**
   - Check the `.MP4` in `ffprobe`, MediaInfo, or your NLE (`profile=High 4:2:2`, `pix_fmt=yuv422p10le`, `bits_per_raw_sample=10`, `1920x1080`, clean image).
6. **Restore stock 4.04:**
   - Either **pull the battery for 10 seconds**, or double-click `windows\putback_stock.cmd`.

---

## What This Patch Actually Changes (`m3hd_comp0.c`)

`patch/m3hd_comp0.c` applies **24 targeted RAM patches**:
1. **Reassigns 1080p frame buffers (`yc_mode_table` at `0x6433a2ec`):** Switches 1080p modes (`b0`, `f8`, `11c`) from pool `0x295` (`2.07 MB` slots) to 4K's pool **`0x2d9`** (`8.29 MB` slots) and sets **`comp = 0`**.
2. **Switches `VFX` transfer (`0x63958fa6`, `0x639590c0`):** Updates `vfx_src_fmt` and `vfx_dst_fmt` from `0x04` to `0x06`.
3. **Configures `Sequence_Movie` & `SyncAICSetter` (`0x639313fa–0x6393152c`):** Adjusts `Sequence_Movie` flags (`0x63957c5e`, `0x63957cd6`) and switches **all 6 `SyncAICSetter` ports** (`0`, `4`, `9`, `0xd`, `0xa`, `0xb`) to `mode = 6` (bandwidth/arbitration for the uncompressed buffer).
4. **Enables `H.264 High 4:2:2` 10-bit output (`50M` profiles):** Patches `avc_start` and `create_ch` for **`60p`, `30p`, `25p`, and `24p` 50M** to `7a 29/2a 02 01 04 06` (`High 4:2:2`, 10-bit output coding). *(Note: Stock `av-cam.bin` also contains 23 untouched native `High 4:2:2` 10-bit rows, ids `115–137` and `255–256`, which differ in bitrate/CPB/ES-buffer fields as well.)*

---

## Why `hd_comp0` Currently Encodes From 8-bit Input (`InputFormat = 6`)

Static disassembly of `av-cam.bin` shows:
- `create_imola_enc_start_param` (`0x639f12bc`) chooses `start_param[0x50]` (`InputFormat`) from `(input_image_compress, input_image_chroma, input_image_bit_depth)`:
  - `compress == 0`: if `chroma == 1`, `fmt = 4 + depth` (**`5` = 10-bit uncompressed**); if `chroma == 0`, **`fmt = 6`** (and `depth` is **not read**).
  - `compress == 1`: `fmt = 3` (8-bit compressed).
  - `compress == 2`: `fmt = depth`.
  - **`compress == 3`**: **`fmt = 2`** (and **requires `depth == 1`** — the firmware's own 10-bit compressed YC branch).
- `sfmc_enc_codec_video` (`0x636898d0`) **hardwires `chroma = 0`** at `0x63689922` (`00 23 e3 61`), and reads `compress` (`0x6461ad7e`, `TBL+0x38`) and `depth` (`0x6461b006 + class*4`) from the boot-built **`pin_param_table` (`0x6461ad46`)**, not from `yc_mode_table`.
- Therefore, `hd_comp0` currently produces **10-bit-coded `High 4:2:2` (`yuv422p10le`)** output (where `Y mod 4` bins are populated by lossy H.264 10-bit coding), **not** verified 10-bit upstream sensor/ISP input.

---

## Next Steps Toward True 10-bit Input (`InputFormat = 2` & `5`)

1. **Dump `pin_param_table` (`0x6461ad46`) in-session:** Read `yc_mode_table` (`0x6433a2ec`), `mov_mode_info` (`0x64356f70`), and `pin_param_table` (`0x6461ad46`) after a stock recording to get the exact stock `compress` byte (`0x6461ad7e`), mode→class map (`0x6461ad56..64`), and `depth` curve (`0x6461b006 + class*4`).
2. **Test `InputFormat = 2` (`compress = 3`, `depth = 1`):** Set `0x6461ad7e = 0x03` and `0x6461b006 + class*4 = 0x01`. Because `compress == 3` requires `depth == 1` and keeps the compressed buffer size unchanged, this needs no `0x2d9` pool or `0x63689922` code patch — and if it works, it could potentially apply to **both 1080p and 4K**.
3. **Test `InputFormat = 5` (`compress = 0`, `chroma = 1`, `depth = 1`):** Keep `hd_comp0`'s `0x2d9` pool and `SyncAICSetter` setup, set `0x6461ad7e = 0x00` + `depth = 1`, and patch `0x63689922` (`00 23 e3 61` → `01 23 e3 61`, `movs r3, #1`) so `chroma = 1`.
4. **Live `YC` DRAM snapshot & `100 Mbps` / 6K-oversampled `1080p` experiments:** Capture a delayed Movie-state `0x2d9` DRAM snapshot while recording to inspect `mode=6` pixel packing, and explore `100 Mbps` (`br_cls = 0x0b`) / 6K-downsampled `1080p` if 4K `comp=0` remains memory-bound (`16.59 MB`/frame vs `0x2d9`'s `8.29 MB` slots).

---

## Repository Contents

- `patch/m3hd_comp0.c` — C source for the 24-block RAM patch (`apply` & `putback`)
- `patch/build.sh` — Optional ARM cross-compile script (`ziglang`)
- `patch/libJit_hd_comp0_apply.so` / `libJit_hd_comp0_putback.so` — Prebuilt, SHA-256-verified camera helpers
- `patch/run_hd_comp0.py` — SHA-256-checked launcher
- `windows/` — `setup.cmd`, `requirements.txt`, one-click `.cmd` launchers, and minimal `CT1` / `K2` / `sony-pmca-re` USB runner
- `macos/` — `setup.command`, `requirements.txt`, and one-click `.command` launchers

## Community Testing & Contributions

This is an **active, open research repository**. If you have an **A7 III (`ILCE-7M3` fw `4.04`)**, please test, compare against stock 8-bit, and open an Issue or Discussion with your original `.MP4` clips, `ffprobe` / grading results, and technical feedback!
