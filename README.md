# Sony A7 III (`ILCE-7M3` fw `4.04`) — Video Research & RAM-Only Mods

Open research repository documenting **RAM-only** video experiments, working mods, and verified hardware/firmware limits on the Sony A7 III (`ILCE-7M3`, firmware `4.04`).

> [!CAUTION]
> **Not true 10-bit.** The High 4:2:2 mods (`hd_comp0`, `T3`, `hd_6k_native_24p`, `hd_120p_422_200m`) record **H.264 High 4:2:2 10-bit-coded (`yuv422p10le`)**, **but the image reaching the encoder is still 8-bit** (256 levels). Static analysis of `av-cam.bin` (`4.04`) confirmed no 10-bit YC producer path exists in the firmware. [Why →](RESEARCH_LOG.md#2026-12-02-6k-oversampled-1080p-t3-10-bit-yc-producer-search--4k-limits)

> [!IMPORTANT]
> **RAM-only, firmware `4.04` only.** Nothing is flashed. A 10 s battery pull returns the camera to 100 % stock. Every run checks the firmware identity and the exact stock bytes before writing, and refuses if anything differs. Use at your own risk.

> [!TIP]
> **🎉 NEW (2026-12-09): True `2×2` Oversampled 1080p 59.94p (`hd_60p_c16_fescale_v7`) UNLOCKED & VERIFIED ON CAMERA!** Using the sensor's **APS-C / Super 35 4K 1:1 readout (`c16`, `3840×2160`)** at `59.94p` with `2×2` ISP front-end pre-scaling to `1920×1080`, it records standard `1920×1080` `59.94p` XAVC S HD with **`+51.0 %` H / `+39.1 %` V sharpness** vs stock S35 60p, **zero colour split / zero seam**, **zero ISP/AIF/CamCore errors**, and **`0 / 59` dropped frames**. **[Full writeup, comparison images & how to apply to your A7 III →](research/hd_60p_c16_oversample/hd_60p_c16_fescale_v7/README.md)**

---

## Index of Researches, Mods & Experiments

### ✅ Working Mods (Verified on Camera)

| Mod / Experiment | Location | What it does | Modes | Source Precision |
| :--- | :--- | :--- | :--- | :--- |
| **`hd_60p_c16_fescale_v7`** *(new 2026-12-09)* | [`research/hd_60p_c16_oversample/hd_60p_c16_fescale_v7/`](research/hd_60p_c16_oversample/hd_60p_c16_fescale_v7/README.md) | **True `2×2` oversampled 1080p 59.94p (APS-C / Super 35).** Reads 1:1 `3840×2160` (`c16`) at `59.94p` and downscales `2×2` in the ISP front end to native `1920×1080`. **`+51 %` H / `+39 %` V sharpness** vs stock S35 60p, zero colour split, zero errors, `0 / 59` dropped frames. | `1920×1080` **59.94p** (via `HD 60p 50M`, **APS-C = On**, NTSC) | 8-bit |
| **`hd_comp0`** | [`patch/`](patch/) | **Uncompressed 4:2:2 → 10-bit-coded H.264.** Bypasses lossy AIC compression before the encoder (`comp=0`, pool `0x2d9`) with real 4:2:2 chroma. | `1920×1080` **24p / 25p / 30p / 60p @ 50M** | 8-bit |
| **`T3` (`hd_6k_oversample_t3`)** | [`research/hd_6k_oversample_t3/`](research/hd_6k_oversample_t3/) | **6K-oversampled 1080p @ ~94 Mbps `High 4:2:2`.** Forces Pipeline 1 (RCV) in `4K 24p 100M` mode for full-frame 6K readout downsampled to 1080p (`3.02×` Laplacian sharpness vs. stock HD). | `1920×1080` **24p @ ~94–100M** (via `4K 24p 100M` mode) | 8-bit |
| **`hd_6k_native_24p`** *(new 2026-12-03)* | [`research/hd_6k_native_24p/`](research/hd_6k_native_24p/) | **6K-oversampled 1080p in the normal HD file.** `XAVC S HD 24p 50M` reads the full-width sensor (mode `0x1f`, as 4K 24p) and records High 4:2:2 at about 100–110 Mb/s in a real 1920×1080 container (no 3840×2160 padding, unlike T3). **+45 % to +60 %** edge detail vs stock HD. | `1920×1080` **24p only** (via `HD 24p 50M`) | 8-bit |
| **`hd_120p_422_200m`** *(new 2026-12-03)* | [`research/hd_120p_422_200m/`](research/hd_120p_422_200m/) | **1080p 120p slow motion in High 4:2:2 at 200 Mb/s.** `XAVC S HD 120p 100M` records H.264 High 4:2:2 10-bit-coded at **199.8 Mb/s** (2× stock), 0 dropped frames. **Real 4:2:2 colour proven with a chroma chart** (+45–75 % vertical colour contrast vs stock 4:2:0). Same sharpness as stock (line-skipped readout). Can still be improved (uncompressed path, more rates). | `1920×1080` **120p only** (via `HD 120p 100M`) | 8-bit |

> [!NOTE]
> **`T3` and `hd_6k_native_24p` are two separate mods, kept in two separate folders.** They are not merged and do not share a patch. Each folder has its own writeup, its own RAM patch and its own launcher. Apply **one** of them at a time (pull the battery for 10 s between them).
>
> | | `T3` — [`research/hd_6k_oversample_t3/`](research/hd_6k_oversample_t3/) | `hd_6k_native_24p` — [`research/hd_6k_native_24p/`](research/hd_6k_native_24p/) |
> | :--- | :--- | :--- |
> | Record setting | XAVC S **4K** 24p 100M | XAVC S **HD** 24p 50M |
> | Sensor readout | full width (mode `0x1f`) | the same full width (mode `0x1f`) |
> | File | 3840×2160 container, needs an `ffmpeg` remux | real 1920×1080 HD file |
> | Frame before the encoder | AIC-compressed (`comp=1`) | uncompressed packed 4:2:2 (`comp=0`) |
> | Bitrate | ~94–100 Mb/s | ~100–112 Mb/s |
> | Patch size | 3 blocks | 25 blocks |
>
> **T3 green-picture fix:** T3 files are labelled 3840×2160 but hold a 1920×1080 picture. Finder, QuickTime and some editors fill the empty area with **green** (or show the picture small in the top-left corner). The footage is fine. Remux it losslessly (no re-encode, takes seconds) and it plays as a normal 1080p file:
>
> ```bash
> ffmpeg -i C0003.MP4 -c copy -map 0:v -map 0:a C0003_1080p.mp4
> ```
>
> `hd_6k_native_24p` doesn't need this: its files are real 1920×1080 straight off the card.
>
> Both are 24p only and both have an 8-bit source. Their sharpness figures come from different scenes, so they are **not** directly comparable; a same-scene test is still open.

![Full Frame Side-by-Side: Stock S35 1080p 60p vs. Oversampled 2x2 1080p 60p (hd_60p_c16_fescale_v7)](research/hd_60p_c16_oversample/hd_60p_c16_fescale_v7/cmp_full_side_by_side.png)

![Stock S35 1080p 60p vs. Oversampled 2x2 1080p 60p (hd_60p_c16_fescale_v7), Center Wall at 300 %](research/hd_60p_c16_oversample/hd_60p_c16_fescale_v7/cmp_1_center_wall_3x.png)

![Stock 1080p vs. Patched T3 Sharpness Comparison](research/hd_6k_oversample_t3/T3_vs_Stock_1080p_Crop_Comparison.png)

![Stock HD 24p vs. oversampled 24p (hd_6k_native_24p), bottle cap at 300 %](research/hd_6k_native_24p/Stock_vs_Oversampled_24p_cap_3x.png)

![Stock 120p (4:2:0) vs. hd_120p_422_200m (4:2:2), equal-brightness colour stripes at 300 %](research/hd_120p_422_200m/Stock_vs_120p422_chroma_chart_3x.png)

### ❌ Investigated & Blocked (Firmware / Hardware Limits)

| Experiment | Verdict | Why | Details |
| :--- | :--- | :--- | :--- |
| **Genuine 10-bit YC producer** | ❌ **Blocked** | Encoder supports 10-bit `InputFormat` (`1`, `2`, `5`), but `RCV` / `Spica` / `VFX` / `SyncYCOut` only ever output 8-bit YC (`comp=1` or 8-bit `comp=0`). | [RESEARCH_LOG.md](RESEARCH_LOG.md#2026-12-02-6k-oversampled-1080p-t3-10-bit-yc-producer-search--4k-limits) |
| **Real 10/12-bit HDMI output** | ❌ **Blocked** (offline) | HDMI shows the same 8-bit YC frames as the encoder. The Linux HDMI driver (`hdmi.ko`) has no bit-depth or input-width setting and clips to 8-bit codes 1–254. The DFE (LEO) program is a 2 KB DMA-list controller. HDMI 4:2:2's 12-bit transport would carry only 8 bits of data. | [research/hdmi_10bit_feasibility/](research/hdmi_10bit_feasibility/README.md) |
| **4K `comp=0` uncompressed** | ❌ **Blocked** | `3840×2160` uncompressed 4:2:2 needs `16.59 MB`/frame (exceeds movie pools), and `rc_aic` re-enables AIC every frame. | [RESEARCH_LOG.md](RESEARCH_LOG.md#research-log-what-we-tried) |
| **4K 50p / 60p (FF or crop)** | ❌ **Blocked** | BIONZ X encoder sits at its ~250 Mpx/s ceiling (Level 5.1) in 4K30 and 1080p120; no 4K60 drive, encoder row, or Level 5.2 exists. | [RESEARCH_LOG.md](RESEARCH_LOG.md#2026-12-02-6k-oversampled-1080p-t3-10-bit-yc-producer-search--4k-limits) |
| **Full-width (no-crop) 30p, 4K or HD** | ❌ **Blocked** | IMX410 full-width 6K readout (`7.3 µs`/line) exceeds 30p's `33.37 ms` frame budget (`1.2×` `5056×2830` crop used instead; `+15%` speedup in `test 21` lost sync). **Confirmed on camera 2026-12-03:** forcing the full-width mode (`0x89`) into HD 30p makes the camera restart, which erases the patch. | [RESEARCH_LOG.md](RESEARCH_LOG.md#2026-12-03-6k-oversampled-1080p-in-the-native-hd-file) |
| **Oversampled 1080p 60p (full frame)** | ❌ **Blocked** (FF) — ✅ **APS-C / Super 35 working!** | Full-Frame 6K (`6000×3376`) readout takes `24.62 ms` (`40.6 fps` max) and cannot physically fit inside `59.94p`'s `16.68 ms` budget. **APS-C / Super 35 `2×2` oversampled 1080p 59.94p (`c16`) IS now working and verified on camera!** | [hd_60p_c16_fescale_v7](research/hd_60p_c16_oversample/hd_60p_c16_fescale_v7/README.md) |
| **Oversampled 1080p 120p** | ❌ **Blocked** (offline) | 120p uses the line-skipped drive (selector `0x63937ebc` → mode `0x46`/`0x47`, column 17). Dense readouts need ≥2160 rows at ~7.3–12 µs/row = 16–26 ms per frame; a 120p frame is 8.3 ms. | [research/hd_120p_422_200m/](research/hd_120p_422_200m/README.md#can-it-be-oversampled-no) |
| **Stock APS-C / Super 35 HD as a sharper crop route** | ❌ **Dead end** *(stock)* | Measured 2026-12-03: stock APS-C HD (1.56× crop) shrunk to full-frame scale has the **same** detail as full-frame HD, because stock APS-C HD still uses line-skipped readout. *(Fixed by `hd_60p_c16_fescale_v7`, which switches APS-C 60p to the 1:1 `3840×2160` `c16` readout.)* | [RESEARCH_LOG.md](RESEARCH_LOG.md#2026-12-03-6k-oversampled-1080p-in-the-native-hd-file) |

### 🔬 Next in Research (not published yet)

| Item | Status | What is missing |
| :--- | :--- | :--- |
| **Stacking High 4:2:2 200 Mb/s onto Oversampled 1080p 60p** | Oversampled 1080p 59.94p (`hd_60p_c16_fescale_v7`) is already **unlocked & working** at stock 50M. [Guide →](research/hd_60p_c16_oversample/hd_60p_c16_fescale_v7/README.md) | Combining `hd_60p_c16_fescale_v7` with the proven High 4:2:2 200 Mb/s encoder rows. |
| **Oversampled 30p with a 1.2× crop** | Records clean High 4:2:2 at about 100 Mb/s from the 1.2× crop readout (mode `0x13`, as stock 4K 30p). | The crop narrows the view; more research is needed before publishing. |
| **60p High 4:2:2 at about 150 Mb/s** | Records clean 59.94p High 4:2:2 at 150 Mb/s. **Not oversampled** (same detail as stock); only colour and compression improve. | Comparison against `hd_comp0` 60p; publishing decision. |
| **25p oversampled** | Not tested on camera (needs PAL mode). | Camera test. |
| **Real 4:2:2 chroma detail (24p / 60p mods)** | **Proven for `hd_120p_422_200m`** with the [chroma chart](research/chroma_chart/). The 24p/60p mods' buffers are 4:2:2 and one measurement suggests real vertical chroma detail. | The same chart test on `hd_comp0` and `hd_6k_native_24p`. |
| **Uncompressed (comp 0) 120p** | One clean take (202.5 Mb/s, 1320/1320 frames); a second take with the identical patch came out scrambled. | Find which camera state decides the 120p frame layout; must be reliable before publishing. |

All findings, failed routes, and evidence: **[RESEARCH_LOG.md](RESEARCH_LOG.md)**.

---

## Quick Start: `hd_comp0` (1080p Uncompressed 4:2:2, 24p–60p)

*(Looking for a different working mod? See **[Oversampled 1080p 60p (`hd_60p_c16_fescale_v7`)](research/hd_60p_c16_oversample/hd_60p_c16_fescale_v7/README.md)**, **[6K-oversampled 1080p 24p (`hd_6k_native_24p`)](research/hd_6k_native_24p/README.md)**, **[1080p 120p High 4:2:2 200 Mb/s (`hd_120p_422_200m`)](research/hd_120p_422_200m/README.md)**, or the older **[`T3` 4K-container mod](research/hd_6k_oversample_t3/README.md)**.)*

### 1. Prepare the camera (once)
1. Menu:
   - **File Format** `XAVC S HD`
   - **Record Setting** `24p`, `25p`, `30p` or `60p` **50M**
   - **Proxy Recording** `Off`
   - **USB Connection** `Mass Storage`
2. Power switch **OFF 3 s → ON**, so the settings stick.
3. Mode dial on **M**. Then connect USB.

### 2. Install and apply

**macOS** (Python 3.9+):
```bash
cd macos && chmod +x *.command && ./setup.command
```
```bash
./apply_10bit_1080p.command
```
Enter your macOS password (so `libusb` can reach the camera), then type `YES`. Optional, no camera needed: `./dry_run.command`.

**Windows** (Windows 10/11, Python 3.10+, [Zadig](https://zadig.akeo.ie/)):
1. Run `windows\setup.cmd`.
2. Run `windows\apply_10bit_1080p.cmd` and type `YES`.
3. **First run only:** when the camera switches to service mode (`054C:0336`), bind **`libusb-win32`** to it in Zadig (Options → List All Devices). Leave Mass Storage (`054C:0C02`) alone.

**It must end with `RESULT: SUCCESS`.** If it says `RESULT: FAILED`, stop: see [If it fails](#if-it-fails).

### 3. Activate: power cycle, not battery pull
Unplug USB. Turn the power switch **OFF for 5 s, then ON**. **Don't pull the battery:** that erases the patch.
*(The patch is written from the camera's Linux side; this power cycle makes the separate real-time core reload the patched code.)*

### 4. Record and check
Dial to **Movie**, record a clip, then:
```bash
ffprobe -v error -select_streams v:0 -show_entries stream=profile,pix_fmt,width,height -of default=nw=1 C0001.MP4
```
Expect `profile=High 4:2:2`, `pix_fmt=yuv422p10le`, `1920`×`1080`, and a clean picture.

### 5. Back to stock
Pull the battery for **10 s**, or run `macos/putback_stock.command` / `windows\putback_stock.cmd`.

---

## If it fails

| Message | What to do |
|---|---|
| `RESULT: FAILED` + `NOT DONE: … nothing written` | Nothing changed. Check the camera is on **4.04**, the menu settings are as above and the dial is on **M**. Then retry. |
| `RESULT: FAILED` + `NOT DONE: … every change undone and read back` | The camera is back to how it was before the run. Retry once. If it repeats, open an issue with the output. |
| `!! UNDO INCOMPLETE` | **Pull the battery for 10 s.** That restores stock. |
| Green / garbled clip, freeze | Pull the battery for 10 s and report what happened. |

Each run saves its full report in a session folder (path printed at the end). [What every line means →](RESEARCH_LOG.md#reading-the-result)

## Is it safe? What gets written?
- The patch is written to the camera's **RAM only**.
- To run code at all, Sony's service loader temporarily puts the helper file on the camera's service work partition. The launcher deletes it in the same session and confirms it's gone. A file left by an interrupted run is never loaded on its own, and the next run cleans it up.
- Details: [How one run works](RESEARCH_LOG.md#how-one-run-works-and-what-is-written-outside-ram) · [What `hd_comp0` changes](RESEARCH_LOG.md#what-hd_comp0-changes-patchm3hd_comp0c-24-ram-blocks)

---

## Repository

| Path | Contents |
|---|---|
| `patch/` | `hd_comp0` patch source, build script, SHA-256-pinned helpers, launcher |
| `research/hd_6k_oversample_t3/` | **6K-oversampled 1080p (`T3`)** writeup, sharpness comparison, and RAM-only patch |
| `research/hd_6k_native_24p/` | **6K-oversampled 1080p 24p in the native HD file**: writeup, comparison photos, RAM-only patch |
| `research/hd_120p_422_200m/` | **1080p 120p High 4:2:2 at 200 Mb/s**: writeup, benefits, chart proof, comparison photos, RAM-only patch |
| `research/hd_60p_c16_oversample/` | **✅ UNLOCKED & WORKING (`v7e`):** true `2×2` oversampled 1080p 59.94p from APS-C 4K (`c16`) readout — full writeup, side-by-side comparisons, and RAM-only kit (`hd_60p_c16_fescale_v7/`) |
| `research/chroma_chart/` | Equal-brightness colour-stripe chart and analyzer that tells real 4:2:2 from upscaled 4:2:0 |
| `macos/`, `windows/` | Set-up and one-click scripts, USB service runner |
| `research/` | Research tools, static traces, and evidence ([overview](RESEARCH_LOG.md#research-tools-for-proof-and-reproduction)) |
| [`RESEARCH_LOG.md`](RESEARCH_LOG.md) | Full findings, failed routes, next steps, technical reference |

## Credits
Built on **[ArcaneLantern/a7iii-open-gate-test](https://github.com/ArcaneLantern/a7iii-open-gate-test)** (USB service-mode loader, RAM-only runner, `libJit` toolchain) and **[sony-pmca-re](https://github.com/ma1co/sony-pmca-re)**. Thanks to the author of the 2026-11-30 static trace and to everyone reviewing the code.

## Help wanted
Have an A7 III on 4.04? Test against stock and open an Issue with your **original clips**, recording settings, picture profile and `ffprobe` output. Corrections are just as welcome as results.
