# Sony A7 III (`ILCE-7M3` fw `4.04`) — 1080p `comp=0` & 10-bit `High 4:2:2` Research — full log

> This is the complete research log and detailed reference (formerly the README). For the short overview and run steps, see [README.md](README.md).

> [!CAUTION]
> **This is still research.** It is not a finished "true 10-bit" hack. The working patch records **H.264 High 4:2:2 10-bit-coded** video, **but the encoder input is still 8-bit**. Everything below separates what is proven, what failed, and what is still open. Expect changes, dead ends and corrections.

> [!IMPORTANT]
> **The patch is RAM-only.** No firmware is flashed and the patch never touches persistent settings. To run, Sony's service loader temporarily writes the helper to the service work partition (`/tmp/jiritsu/libJit.so`). It is deleted and confirmed gone in the same session; see [How one run works](#how-one-run-works-and-what-is-written-outside-ram).
> Pull the battery for ~10 s (or run `putback`) and the camera is 100 % stock `4.04` again. The power switch OFF/ON keeps a patch active until the battery is removed.

> [!WARNING]
> **ILCE-7M3 firmware `4.04` only.** Every helper checks `DeviceInfo.xml`, the `LIRO` header and the exact stock bytes before writing, and refuses if anything differs. Use at your own risk.

---

## Status at a glance (2026-12-01)

| | Status |
|---|---|
| **Working** | `hd_comp0` patch: 1920×1080 `H.264 High 4:2:2`, `yuv422p10le`, 24p/25p/30p/60p 50M, uncompressed 4:2:2 YC buffer (`comp=0`, pool `0x2d9`). Real 4:2:2 chroma and 10-bit *coding* precision. |
| **Proven limit** | The encoder is told the input is **8-bit** (InputFormat 6). Chroma is hard-wired to 0 at `0x63689922`. No extra tonal levels come from the sensor/ISP. |
| **Proven** | The H.264 codec **can** take 10-bit input (InputFormats 1, 2 and 5). The codec firmware has a 10-bit fetch mode, and InputFormat 2 ran live without errors. |
| **Failed** | Forcing InputFormat 2 (10-bit compressed) at the encoder: the clip records cleanly but the **picture is garbage**. The camera's 8-bit AIC frames are not that format. |
| **Ruled out (unsafe)** | Setting the YC mode-table compress byte to 2 or 3: a producer set-up tests `comp == 1` exactly, which risks a DMA overrun. |
| **Not supported by evidence** | "Route B" via `pin_param_table` (`0x6461ad7e = 03`): live stock values show that table does not set the encoder input format. |
| **Missing** | A **10-bit producer**. Nothing found in `av-cam` writes 10-bit YC samples, and the meaning of port modes other than 4 and 6 is unknown. |
| **4K** | `comp=0` at 4K needs 16.59 MB per frame, more than any stock movie pool. Still memory-bound. |

Details, evidence and tools are under [`research/`](research/). The [research log](#research-log-what-we-tried) below summarises them.

---

## Credits & upstream framework

Built on **[ArcaneLantern/a7iii-open-gate-test](https://github.com/ArcaneLantern/a7iii-open-gate-test)** (`CT1_usb_first_contact`, the `K2_open_gate` USB/Jiritsu RAM-only runner, and the `libJit` toolchain) and **[sony-pmca-re](https://github.com/ma1co/sony-pmca-re)** (`a82f5ba`). Full credit to **ArcaneLantern** for the safe USB service-mode loader, firmware tracing and verification harness. Thanks as well to the author of the 2026-11-30 static trace whose InputFormat map drove much of the work below.

---

## Quick start: the working `hd_comp0` patch

### Camera preparation (one-time)
1. Set the camera menu:
   - **File Format:** `XAVC S HD`
   - **Record Setting:** `24p 50M`, `25p 50M`, `30p 50M` or `60p 50M`
   - **Proxy Recording:** `Off`
   - **USB Connection:** `Mass Storage`
2. Turn the power switch **OFF for 3 s → ON** so those settings survive battery pulls.
3. Put the mode dial on **M (Stills)** before connecting USB.

### macOS

**Requirements:** macOS with Python **3.9+** (`python3` from python.org or the Xcode Command Line Tools; no Homebrew needed).

1. **Install dependencies.** This creates `macos/.venv` from `macos/requirements.txt` (`pyusb==1.3.1`, `pycryptodomex==3.24.2`, `libusb-package==1.0.30.1`):
   ```bash
   cd macos
   chmod +x *.command
   ./setup.command
   ```
2. **Optional dry run** (no camera needed): `./dry_run.command`
3. **Apply:** connect the camera (dial on **M**), run `./apply_10bit_1080p.command`, enter your macOS password (so `libusb` can claim the camera), and type `YES`.
   - It must end with **`RESULT: SUCCESS`**. Only then does it print the power-cycle steps. On `RESULT: FAILED` it says so and stops; see [Reading the result](#reading-the-result).
4. **Reload the RTOS cache. Do NOT pull the battery.** Unplug USB, turn the **power switch OFF for 5 s, then ON**.
   - `libJit` patches RAM from the Linux core, but `av-cam.bin` runs on a separate RTOS core. The suspend/resume makes it reload the patched code. A battery pull wipes the patch.
5. Dial to **Movie** and record a test clip, then verify it:
   ```bash
   ffprobe -v error -select_streams v:0 -show_entries stream=codec_name,profile,pix_fmt,bits_per_raw_sample,width,height,r_frame_rate -of default=noprint_wrappers=1 C0001.MP4
   ```
   You should see `profile=High 4:2:2`, `pix_fmt=yuv422p10le`, `bits_per_raw_sample=10`, `1920x1080`, and a clean image.
6. **Restore stock:** pull the battery for 10 s, or run `./putback_stock.command`.

### Windows

**Requirements:** Windows 10/11, Python **3.10+** from python.org (with the `py` launcher), and **[Zadig](https://zadig.akeo.ie/)** for the one-time driver set-up.

1. **Install dependencies:** run `windows\setup.cmd` (`pyusb==1.3.1`, `pycryptodomex==3.24.2`).
2. **One-time driver set-up (Zadig):** when the script first switches the camera to service mode (`USB 054C:0336`), bind **`libusb-win32`** to `054C:0336` in Zadig (Options → List All Devices). Leave Mass Storage (`054C:0C02`) on its default driver.
3. **Apply:** connect the camera (dial on **M**), run `windows\apply_10bit_1080p.cmd`, and type `YES`.
   - It must end with **`RESULT: SUCCESS`**. The power-cycle steps are printed only then.
4. **Reload the RTOS cache:** unplug USB, power switch **OFF 5 s → ON** (do not pull the battery). Dial **Movie** and record a test clip.
5. **Verify** the clip in `ffprobe`, MediaInfo or your NLE (same expectations as macOS).
6. **Restore stock:** pull the battery for 10 s, or run `windows\putback_stock.cmd`.

### What `hd_comp0` changes (`patch/m3hd_comp0.c`, 24 RAM blocks)
1. **1080p YC buffers** (`yc_mode_table`, `0x6433a2ec`): 1080p rows `b0`/`f8`/`11c` move from pool `0x295` (2.07 MB slots) to pool **`0x2d9`** (8.29 MB slots), and **`comp = 0`** (uncompressed 8-bit 4:2:2, 2 B/px).
2. **VFX transfer** (`0x63958fa6`, `0x639590c0`): `vfx_src_fmt`/`vfx_dst_fmt` `0x04 → 0x06`.
3. **Sequence_Movie flags** (`0x63957c5e`, `0x63957cd6`) and **all 6 `SyncAICSetter` ports** (`0`, `4`, `9`, `0xd`, `0xa`, `0xb`) set to mode 6. This is memory-arbiter bandwidth for the larger buffer.
4. **Encoder rows** (`avc_start` / `create_ch`, 60p/30p/25p/24p 50M) set to `High 4:2:2` 10-bit coding. These are byte copies of the firmware's own native 10-bit rows 135–137. Native rows also differ in their bitrate/CPB fields, which `hd_comp0` leaves at their 8-bit values.

### How one run works, and what is written outside RAM
The patch itself is only ever written to RAM through `/dev/mem`. To run code on the camera, the launcher uses Sony's service loader, and that writes **one temporary file outside RAM**:

1. The camera switches to service mode, and the launcher reads `DeviceInfo.xml`. If it isn't the `4.04` file, nothing else is sent.
2. The launcher mounts the service work area at `/tmp/jiritsu`.
3. It checks for leftovers from an earlier run:
   - **`/tmp/jiritsu/libJit.so`**: if it is one of this kit's helpers (current or earlier release, matched by SHA-256), it is deleted first. If it is anything else, the run stops and leaves it alone.
   - **An old result file:** it is saved to your PC, then deleted.
4. The pinned helper is written to **`/tmp/jiritsu/libJit.so`** on the service work partition, which is how the camera loads it. The camera loads it once.
5. The helper:
   - checks the `LIRO` header;
   - reads all 24 blocks and requires each one to be exactly stock or exactly target;
   - writes, then reads back;
   - writes its report to `/tmp_network/m3og_result.txt` (a RAM tmpfs), or to `/tmp/jiritsu` if that is missing.
6. The launcher deletes `libJit.so` and then **confirms it is gone**. Next it reads and deletes the result file. Finally it always unmounts the work area and ends the service session.

**If a run is interrupted** (cable pulled, PC crash), `libJit.so` may stay on the work partition.
- The camera does **not** load it again on its own. It only runs when the service loader is told to load it.
- The next run of this kit finds it and deletes it before doing anything else (step 3).
- The RAM patch state is shown in that run's `before:` block list. If the camera's state is unclear, a 10 s battery pull returns RAM to stock.

### Reading the result
The helper's report starts with `m3og m3hd_comp0 level test2|putback for ILCE-7M3 4.04` and ends with `== done …`. It contains exactly one outcome line:

| Outcome line | Meaning | Launcher |
|---|---|---|
| `DONE: … each read back; final read-back of all 0x18 blocks OK` | Every changed block was read back. Then **all** 24 blocks were read back in the target (apply) or stock (put-back) state. | `RESULT: SUCCESS` |
| `NOTHING TO DO: …` | All blocks were already in the wanted state, so nothing was written. | `RESULT: SUCCESS` |
| `NOT DONE: … nothing written` | A refusal (firmware identity, unexpected bytes) before any write. | `RESULT: FAILED` |
| `NOT DONE: … every change undone and read back` | A write, read-back or the final check failed. Every block this run touched was put back to its earlier bytes, and each undo was read back. | `RESULT: FAILED` |
| `!! UNDO INCOMPLETE` | An undo write or its read-back failed. **Pull the battery for 10 s.** | `RESULT: FAILED` |

**Rollback rule:** a block is marked *before* its write, because a failed write may be partial. Rollback restores each marked block to its pre-run bytes and checks it by reading back.

The launcher exits non-zero unless all of these hold:
- the result was read;
- the header is right;
- the report is complete;
- the outcome is `DONE` or `NOTHING TO DO`.

The Windows/macOS scripts print the power-cycle and recording steps only on success.

**Offline checks** (research tree, Unicorn emulation of the built helpers against the real `4.04` `av-cam.bin`) cover:
- apply and put-back;
- repeat runs;
- a write failing at the first, second, 12th and last block;
- a read-back mismatch;
- a failed undo;
- a block changed by something else during the run (caught by the final read-back);
- refusals.

They also check that the launcher's parser gives the right exit status in each case.

---

## Research log: what we tried

All entries were tested on a real ILCE-7M3 4.04 unless marked *static*. Raw dumps, disassembly excerpts and clip analysis are in [`research/evidence/`](research/evidence/).

### 1. The encoder's input format (*static*, confirmed)
`create_imola_enc_start_param` (`0x639f12bc`) picks `InputFormat` from `(compress, chroma, depth)`:

| compress | chroma | depth | InputFormat |
|---|---|---|---|
| 0 | 1 | 0 / 1 | 4 / **5 (10-bit uncompressed)** |
| 0 | 0 | ignored | **6 (8-bit), where `hd_comp0` lands** |
| 1 | – | – | 3 (stock, 8-bit AIC compressed) |
| 2 | – | 0 / 1 | 0 / **1 (10-bit)** |
| 3 | – | must be 1 | **2 (10-bit compressed)** |

`sfmc_enc_codec_video` (`0x636898d0`) hard-wires chroma = 0 at `0x63689922` (`00 23 e3 61`, also confirmed live). Evidence: `static/dis_create_imola_enc_start_param.txt`, `static/dis_sfmc_enc_codec_video.txt`.

### 2. The codec can fetch 10-bit (*static*, `vcd_firmware.bin`, MIPS)
The frame-fetch set-up (`0x800c8480`) accepts depth 8/8 or 10/10. 10-bit sets fetch-config bit 20. Plane pitches come from the host and **bit depth never enters the size math**, so the 10-bit memory layout is fixed in hardware.

### 3. Where compress/depth come from (live, *corrects an earlier claim*)
The previous README said the encoder reads compress and depth from `pin_param_table` (`0x6461ad46`). A pin builder does copy `TBL+0x38` and a depth "curve" at `TBL+0x2c0`. But the **live stock values** are `TBL+0x38 = 00` and curve = `40` ×16. If those fed the encoder, a stock camera would be on InputFormat 6 (uncompressed), yet stock records AIC-compressed frames normally (InputFormat 3).
- So the encoder takes compress from **`McAvcYcData+0x2f`** (`0x64356e58 + 0x3c*pin`, filled from the YC mode-table row) and depth from **`McAvcYcData+0x36`**, which nothing in `av-cam` ever writes, so it stays 0.
- Evidence: `dumps/HD_PINDUMP_20261201T044400Z_dump.txt`, `static/dis_pin_builder.txt`.

### 4. Pitches are in pixels everywhere (*static*)
- The comp=0 producer stride, the decoder pitch (`roundup(w, 64)`) and the encoder's `input_image_info` are all in pixels.
- No software anywhere computes a 10-bit byte layout. The hardware decides it from the depth bit (codec) and the port mode (producer).

### 5. Port registers and live port modes (*static* + live, read-only)
- The port register written by `0x639d92c8` has: `[2:0]` mode, `[6:4]` fmt, `[7]` a flag, and `[15:8]` a burst size (always 128 live, not a stride). Known modes: **4 = AIC compressed, 6 = uncompressed 8-bit 4:2:2**.
- The encoder-feeding AIC ports are units `0x52–0x57` / `0x78–0x7d` (dispatcher `0x637760ec`).
- A read-only snapshot of the per-unit port records ([`research/port_reg_dump`](research/port_reg_dump/)) shows them on **mode 7** (most) and **mode 4**. Camera-wide modes in use: 0, 2, 4, 5, 6, 7.
- What 5 and 7 mean is unknown, and the records can't reveal bytes per pixel.
- Evidence: `decoded/PORT_DUMP_20261201T0551*`, `static/dis_port_layout_and_units.txt`, `static/shadow_table_port_map.txt`.

### 6. Failed: compress = 3 via the YC mode table (*static audit*, not run)
An audit of all 35 readers of the mode-table comp copy (`ctx+0x140`) found 23 safe `!= 0` tests. But the copy also reaches the producer set-up **`0x63938454`**, which tests **`comp == 1` exactly** (`0x63938498`, `0x63938534`). Any other value gets the uncompressed pitch while the buffer is sized as compressed, so this is a DMA-overrun risk. **Do not set the mode-table comp byte to 2 or 3.** Evidence: `static/comp_audit_ctx140.txt`, `static/dis_comp_eq1_consumer.txt`.

### 7. Failed: forcing InputFormat 2 at the encoder (live)
[`research/enc_if2_test`](research/enc_if2_test/) patches only `sfmc_enc_codec_video` (`0x63689904` → `movs r3,#3`, `0x63689918` → `movs r3,#1`). The producer stays stock.
- **Result:** the camera recorded normally (11 s, H.264 High, 50.9 Mb/s) and `ffmpeg` decodes it with **zero errors**, but the **picture is garbage**: full-frame green vertical stripes, with all 256 levels used in Y/U/V.
- **Meaning:** InputFormat 2 is a real codec mode, but the A7 III's 8-bit AIC frames are not it. "10-bit" at the encoder without a 10-bit producer can't work.
- Evidence: `clip/C0002_InputFormat2_frame.jpg`, `clip/C0002.*.txt`, `dumps/ENC_IF2_20261201T060434Z_test2.txt`.

### 8. Not run: InputFormat 5 (chroma = 1 + depth = 1 on `hd_comp0`)
It has the same producer problem: the only uncompressed producer writes 8-bit 4:2:2 (2 B/px), so the codec would misread it.

### 9. Practical notes
- A background "arm now, collect later" dump doesn't work on this body. After a service session USB only comes back after a restart, and the restart wipes `/tmp_network`. Use single in-session snapshots instead (set the dial first, then run).
- `yc_mode_table` is `.bss` and can be rebuilt on standby/USB transitions, so apply patches with the dial on **M**, right before recording.

---

## What's possible / what to do next

1. **Identify port modes 5 and 7** (*static*). Find the buffer-size code next to each place that sets them. A size of about 2.5 or 4 bytes per pixel would be the first real 10-bit producer lead. About 2.0 rules them out.
2. **Close the call chain into `sfmc_enc_codec_video`** (*static*, from `0x63c4724c` upward) to settle the `McAvcYcData` path conclusively.
3. **Recording-time port snapshot.** It needs a way to keep data across the restart, which isn't solved yet.
4. **Cleaner encoder rows.** Steer the row selector to the native 10-bit rows 135–137 instead of copying 6 bytes, so bitrate/CPB fields match. Doesn't change input depth, but is more correct.
5. **4K comp=0** stays blocked by pool size unless a larger pool or strip-based approach is found.

Contributions are very welcome, especially static analysis of points 1 and 2.

---

## Research tools (for proof and reproduction)

| Path | What | Writes to camera? |
|---|---|---|
| [`research/hd_6k_oversample_t3/`](research/hd_6k_oversample_t3/) | 6K-oversampled 1080p @ ~94 Mb/s `High 4:2:2` (`T3`) writeup, sharpness comparison, and RAM-only patch | **Yes**, 3 RAM blocks (`G+0x3c` never written) |
| [`research/port_reg_dump/`](research/port_reg_dump/) | One in-session snapshot of the port shadow tables, `McAvcYcData` and the per-unit port records, plus `decode_ports.py` | **No** (`/dev/mem` opened read-only) |
| [`research/enc_if2_test/`](research/enc_if2_test/) | Encoder-only InputFormat 2 probe (`apply`/`putback`), `verify_patch.py` | **Yes**, 2 RAM code blocks. **Expected result: garbage picture.** Research only. |
| [`research/tools/inputfmt_trace/`](research/tools/inputfmt_trace/) | capstone helpers used for the static findings. Set `AVCAM_BIN` to your own `av-cam.bin` (not included). | No (offline) |
| [`research/scripts/analyze_clip_levels.py`](research/scripts/analyze_clip_levels.py) | Clip level and step analysis (`ffmpeg`/`ffprobe`) | No (offline) |
| [`research/evidence/`](research/evidence/) | Raw dump results, decoded dumps, disassembly excerpts, clip analysis | – |

Run them with the venv from `macos/setup.command` (Windows: `windows\.venv\Scripts\python`):
```bash
sudo macos/.venv/bin/python -I -B research/port_reg_dump/run_port_dump.py snap --go --firmware-shown 4.04
```
```bash
python3 -I research/port_reg_dump/decode_ports.py <result>/m3og_result.txt
```
- Add `--dry-run` instead of `--go` to see exactly what would be sent, with no camera needed.
- The helpers rebuild byte-identically with `ziglang` 0.17.1 (`PYTHON=<python with ziglang> research/port_reg_dump/build.sh`).

---

## Repository contents

- `patch/`: the working `hd_comp0` patch (source, build script, SHA-256-pinned helpers, launcher).
- `macos/`, `windows/`: set-up scripts, one-click launchers, and the minimal `CT1`/`K2`/`sony-pmca-re` USB runner.
- `research/`: the research tools, evidence and static-analysis helpers described above.

## Community testing

This is an **open research repository**. If you have an A7 III on firmware 4.04, test it, compare against stock 8-bit, and open an Issue or Discussion with your original clips, `ffprobe`/grading results and findings. Corrections to anything above are just as welcome.


---

## 2026-12-02: 6K-oversampled 1080p (`T3`), 10-bit YC producer search & 4K limits

### 1. 6K-oversampled 1080p (`T3`, [`research/hd_6k_oversample_t3/`](research/hd_6k_oversample_t3/)) — Verified on camera
- **Mechanism (3 RAM blocks, `G+0x3c` never written):**
  - `0x63957624` (`pipe1_flag_getter_ret1`: `014b7b44` → `01207047`) forces **Pipeline 1 (RCV only)**, which reads the full-frame 6K sensor in `XAVC S 4K 24p 100M` mode and downsamples internally to `1920×1080`.
  - `0x63e34209` (`avc_start_4k_24p_100m`) and `0x63e38a94` (`create_ch_4k_24p_100m`) switch the encoder to `H.264 High 4:2:2` (`yuv422p10le`, 10-bit-coded).
- **Clip verification (`C0001` stock HD 50M vs. `C0003` `T3`, same tripod scene):**
  - `C0001`: `1920×1080`, `High` (`yuvj420p`), `49.4 Mb/s`, `0` decode errors.
  - `C0003`: `1920×1080`, `High 4:2:2` (`yuv422p10le`), `94.0 Mb/s`, `0` decode errors (XML sidecar still tags `3840×2160`; lossless `ffmpeg` remux fixes any top-left player/NLE placement).
- **Quantitative luma sharpness test (16 frames, `frames 30–45`):**
  - **In-focus Bottle Label:** Gradient Energy `+61.1%` (`5.4377 → 8.7581`), Laplacian Variance **`+202.1%` (`3.02×`, `6.3329 → 19.1310`)**, Temporal Noise `+15.3%`.
  - **Out-of-focus Fan Mesh:** Gradient Energy `+14.1%`, Laplacian Variance `+33.7%`.
  - **Flat Wall (Control):** Gradient Energy `-0.5%` (`0.0397 → 0.0395`), Laplacian Variance `-3.1%` (`0.2917 → 0.2826`), confirming the sharpness gain is real optical 6K oversampling rather than noise.
- **Note on encoder width/height (`1080wh` test):** Patching `0x63e341e8` and `0x63e38a90` from `3840×2160` (`000f7008`) to `1920×1080` (`80073804`) caused the 4K-mode row lookup to miss the patched `High 4:2:2` row and fall back to `High` 8-bit `4:2:0` (`76.2 Mb/s`), so `T3` keeps those lookup keys at `3840×2160`.

### 2. Offline search for a 10-bit YC producer (`av-cam.bin` `4.04`) — Blocked
- **Lead B (`create_imola_enc_start_param` @ `0x639f12bc–0x639f1536`):** Decoded all `(compress, chroma, depth)` branches. Only `InputFormat` `1`, `2`, `5` are 10-bit; codes `0, 1, 4..7, 0xe, 0x10..0x15` at `0x639f14c0–0x639f1536` are **`CodecType` / `EsFormat`** (`[r4+0x88]`/`[r4+0x89]`), not `InputFormat` (`[r4+0x50]`).
- **Lead A (`imola_dec_start_param` @ `0x639e8f8a–0x639e8fa8`):** Both `bit_depth = 0` (`0+3`) and `bit_depth = 1` (`1+2`) map to the same `[r4+0x4d] = 3` (AIC 8-bit).
- **Producer stages (`VFX`, `Spica`, `RCV`, `SyncYCOut`):** Only ever allocate/size `1 B/px` (`comp=1`) or `2 B/px` (`comp=0` 8-bit 4:2:2); no 10-bit YC producer path exists in `av-cam.bin` `4.04`.

### 3. 4K 50p/60p & 4K 30p no-crop feasibility — Blocked
- **4K 50p/60p:** BIONZ X encoder sits at its ~250 Mpx/s Level 5.1 ceiling in 4K30 (`248.8 Mpx/s`) and 1080p120 (`248.8 Mpx/s`); `av-cam.bin` has no 4K60 drive, encoder row, or Level 5.2.
- **4K 30p `1.2×` crop:** IMX410 full-width 6K readout (`6080` stride, `455×3300` cycle, `~7.3 µs`/line) is built for 24p (`41.71 ms`). `4K 30p` (`33.37 ms`) uses a `5056×2830` (`1.2×` crop, `455×2640` cycle, `~6.1 µs`/line) drive; all 19 sensor drive columns in `av-cam.bin` (`4.04`) contain no uncropped 4K 30p mode, and pushing full-width readout even `+15%` faster in Open Gate Kit 2 `test 21` caused `lost_sync_seen: 1` / `S-Ele Refresh!`.

---

## 2026-12-03: 6K-oversampled 1080p in the native HD file

**Published:** [`research/hd_6k_native_24p/`](research/hd_6k_native_24p/) (24p only).

### The problem with T3
T3 recorded oversampled 1080p, but in the **4K 24p record mode**. The MP4 container therefore said 3840×2160: green padding in players, and a remux was needed.

### Step 1: native HD container, scrambled picture
- **Change:** force the **HD 24p** sensor-mode selector (`0x63937d84`, `movs r0,#7`) to return the full-readout mode **`0x1f`**, keep the HD 24p container, and switch the HD 24p encoder rows to High 4:2:2.
- **Result:** a correct 1920×1080 file, but a green, checkered picture.
- **Diagnosis:**
  - the luma columns alternated between luma and chroma values;
  - rebuilding the frame as packed `U Y V Y` lines (3840 B each) gave a clean colour image.
- **So:** on this path the producer writes **packed 4:2:2**, and the encoder (InputFormat 6) expects planar input.

### Step 2: InputFormat 4 reads packed 4:2:2 (verified on camera)
**Patch:** `0x63689922` `00 23 e3 61` → `01 23 e3 61` (encoder chroma flag 1, which selects InputFormat 4). The picture is clean.

| Clip pair (same tripod scene) | Stream | Gradient energy vs stock HD 24p |
|---|---|---|
| 2026-12-02 | 1920×1080 High 4:2:2 `yuv422p10le`, 111.9 Mb/s | label +45 %, cap + droplets ×3.1 (high-frequency share ×4.5) |
| 2026-12-03 | 1920×1080 High 4:2:2, 105.7 Mb/s | +60 % (centre) |

- Temporal noise was equal or lower.
- 0 decode errors.

### Sensor-mode map (static, `av-cam.bin` 4.04)

The mode is chosen per frame-rate code at three call sites in `Sequence_Movie`. It maps to sensor drive columns via `0x63e20978` → `0x63e20220`:

| mode | Column | Readout |
|---|---|---|
| HD `7` / `5` / `0x46` (24p / 30p / 60p) | 17 | line-skipped |
| `0x1f`, `0x89` | 14 | full width (24p / 25p) |
| `0x13` | 15 | 1.2× crop (30p) |

The 60p selector has **no full-readout mode**.

### What did not work
- **Full-width 30p** (`0x89` forced into HD 30p): the **camera restarts** when HD 30p is selected, and the restart erases the patch. The full readout is too slow for a 30p frame; that is why stock 4K 30p is cropped 1.2×.
- **Oversampled 60p:** forcing the full readout into 60p **froze the camera**. There is no sensor mode for it.
- **APS-C / Super 35 HD:** shrunk to full-frame scale, it has the same detail as full-frame HD (gradient 92 vs 97). It is a crop of the same line-skipped data.
- **Mistake on the way:** a first 25p/30p build patched a selector shared with 60p at two of the three call sites, which froze 60p. Any mode patch must give the same answer at every call site.

### Still in research (not published)
- 30p oversampled from the 1.2× crop: works.
- 60p High 4:2:2 at 150 Mb/s: works, but is not oversampled.
- 25p: untested.
- Real 4:2:2 chroma detail: needs a colour-edge test.

---

## 2026-12-03: Real 10/12-bit HDMI output (offline feasibility)

A reader asked whether HDMI could carry real 10/12-bit 4:2:2, for example 4K 24p to an Atomos Ninja V, by bypassing the 8-bit YC producers. **Offline verdict: not feasible with a RAM patch.**
- HDMI reads the same 8-bit YC memory pins as the preview and the encoder.
- The HDMI driver has no bit-depth setting and clips to 8-bit codes.
- The DFE program does not produce YC.
- Playback of 10-bit-coded clips also decodes to 8-bit.

HDMI 4:2:2 does always travel as 12 bits, but the lower bits get no data. The full analysis, with register addresses and a double-check section: [research/hdmi_10bit_feasibility/](research/hdmi_10bit_feasibility/README.md).

## 2026-12-03: 1080p 120p High 4:2:2 at 200 Mb/s, and a real-4:2:2 chart test

**New mod: [`research/hd_120p_422_200m/`](research/hd_120p_422_200m/).** It patches 5 encoder blocks (18 bytes) of the XAVC S HD 120p 100M row:
- profile → High 4:2:2 10-bit coding;
- bitrate → 200 Mb/s;
- cpb and create_ch to match.

The picture pipeline and sensor stay stock.

**Camera result:** `yuv422p10le` at 119.88p, **199.8 Mb/s**, 2340 frames with no dropped or duplicated frames, 0 decode errors. The encoder handles 4:2:2 at its 1080p120 speed ceiling.

**Real 4:2:2, proven.** A new [chroma chart](research/chroma_chart/) uses equal-brightness magenta/green stripes, so only the colour changes.
- The patched clip keeps **45–75 % more vertical colour contrast** than stock at 2–5 px stripes.
- Squeezing its colour to 4:2:0 in software drops it exactly to stock.
- Luma and the horizontal-colour control match.
- An earlier row-pair ratio test had suggested this compressed-frame (AIC) path was upscaled 4:2:0. That test turned out not to separate 4:2:0 from 4:2:2 at all (stock 4:2:0 scored the same), and the chart disproves it.

**Oversampled 120p is impossible.** 120p uses the line-skipped drive (column 17). Dense readouts need 16–26 ms per frame, against 8.3 ms per frame at 120p.

**Still open (the mod can be improved):**
- **Uncompressed (comp 0) 120p:** 23 blocks. One clean take (202.5 Mb/s, about 500 MB/s of uncompressed frames, no drops); the second take with the identical patch was scrambled (frame-layout mismatch). Not published until reliable.
- 120p 60M and 100p rows.
- Higher bitrates.
- A 1:1 sensor crop mode for sharper 120p, which would need new sensor register lists.

---

## 2026-12-03 – 2026-12-09: Oversampled 1080p 60p from the APS-C 4K readout (`c16`) — in research (paused)

Everything (reports, kits, generator, run log) is in [`research/hd_60p_c16_oversample/`](research/hd_60p_c16_oversample/README.md). In short:

### 1. Why c16
Full-frame 6K is too slow for 60p (see 2026-12-03). The IMX410's **APS-C 4K mode `c16`** reads 3840×2160 **1:1**. Routing APS-C 60p to it (`0x63d42274`: `32 20 → 4c 20`) plus pipeline 1 gave a **clean live view** at c16's stock 29.97p. With v4 timing (`H455 V2640 VdNum1`, DRV_H 528), sensor and DFE **stream 3840×2160 at 59.94p**.

### 2. The ISP rate limiter (`CamCore Start Error 0x820a`)
At 59.94p the ISP refuses: `0x820a` = status bit 0 of `0xf300047c`.
- **Refit model:** the post-resize stripe width must be ≤ `192·T − 40` (T = line period in µs). Stock FF HD 60p sits at 99 %; c16 at DRV_H 528 needs 152 %.
- There are only ever **two ISP stripes**.
- **Route R1f:** rewrite c16's two front-end (FE) stripe records (`0x63e0f718` / `0x63e10198`) the way 6K→4K does it, with resize ratio 8128 (≈ 2.0). Each stripe is then 1032 / 1024 px wide and the merged size is ~1920×1080.
- **Result (2026-12-08):** `0x820a` is gone.

### 3. The picture breaks downstream (2026-12-08, runs 2–10)
**Symptoms:** split, laggy picture at 59.94p, with the AIF4/AIF5 parameter uploads returning `-3` (busy). At stock 29.97p the picture freezes with `Lost CAMOUT_V`.

**What we ruled out:**
- crop windows;
- time per frame;
- the CamCore layout (snapshot in Movie mode matched the design);
- any firmware-side size (the firmware's derived sizes match the records exactly).

**A/B against stock records:** CAMOUT_V (interrupt event 0x17, handler `0x6394d0d0`) never fires with R1f records.

**Axis bisect:** **horizontal-only resize freezes** (AIF5 busy) and **vertical-only resize is clean**. The only horizontal field that breaks the stock pattern is the right stripe's output x (**875, odd**; all stock values are multiples of 8). **v4** uses 872 (merged width exactly 1920). Not yet run.

### 4. Runs 11–16 (2026-12-08): the first moving H-resized picture
- Run 11, v4 (x 872): still frozen, so the odd x was not the bug. Run 12, H-only at the 6K ratio 6281: frozen.
- Run 13, + the full 6K-style left-stripe lead-in: the stall is gone but `0x820a` returns.
- Run 14, + lead-in **x = −4 only**: **first moving H-resized picture**, glitchy, with `AIF5 … error[-3] size[320]` + `ParamSetError 0x2606` once per frame. Run 15, lead-in flags only: frozen, `0x820a`.
- Run 16, 59.94p both axes + x = −4: moving, split/glitchy (AIF4 size[2064] + AIF5).

### 5. 2026-12-09: what the AIF5 loop is, and what it is not
- **Traced offline:** AIF5 is AIF channel **W2**, the per-stripe **PFR** write-back (`CamCore::TanzPfrImage`), read back by R1. `0x2606` is the same event (W2's error base `0x2600`; `-3` = still busy when re-armed).
- **Read-only CamCore dump** (`camcore_dump/`, static object `0x640c92c8`) taken in stock APS-C HD 60p, stock FF 4K 24p and under the run-14 kit. W2's size comes straight from the FE stripe record (`+0xd4`), which no kit had changed.
- Run 17 scaled the PFR fields (W2 then armed at **208**): still glitchy. Runs 18/19 added the 6K-style post-resize lead-in: reached CamCore exactly like 6K, still glitchy.
- So every RAM-side setting now follows the stock 6K→4K pattern apart from sizes, and none of them is the cause. The PFR unit's mode is written straight to ISP hardware (`0xf3000c04`) from runtime flags (`0x6377da58`), so no RAM dump can show it.

### 6. Paused here
- Built, offline-tested, not run: `isp_reg_dump/`, the first hardware-register read (22 firmware-used PFR / AIF W1–W2 registers, `PROT_READ` behind a live-base gate). It decides whether the PFR mode differs between clean c16 and the resize kits.
- After that: clean picture at 29.97p → 59.94p → REC → the 60p High 4:2:2 200 Mb/s encoder rows (already proven at 120p 200 Mb/s and 60p 150 Mb/s).

