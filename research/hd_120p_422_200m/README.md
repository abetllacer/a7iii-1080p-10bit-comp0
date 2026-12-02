# Sony A7 III (`ILCE-7M3` fw `4.04`): 1080p 120p High 4:2:2 10-bit at 200 Mb/s (RAM-only)

**Date:** 2026-12-03 · **Patch:** [`patch/`](patch/) (5 RAM blocks, 18 bytes) · **Status:** ✅ verified on camera, **HD 120p 100M only** · real 4:2:2 colour **proven with a chroma chart**

This patch changes only the encoder settings of **XAVC S HD 120p 100M**:
- from **High 4:2:0 8-bit at about 100 Mb/s**
- to **H.264 High 4:2:2 with 10-bit coding at 200 Mb/s**.

The picture pipeline and sensor readout stay stock, so slow motion gets **twice the bitrate and real 4:2:2 colour**, but no extra sharpness.

> **Separate mod, own folder.** It is independent of [`hd_comp0`](../../patch/), [`T3`](../hd_6k_oversample_t3/) and [`hd_6k_native_24p`](../hd_6k_native_24p/). Apply only one mod at a time, and pull the battery for 10 s between mods.

![Equal-brightness colour stripes at 300 %: stock 120p (top) vs this patch (bottom)](Stock_vs_120p422_chroma_chart_3x.png)

*Chroma chart, horizontal magenta/green stripes of equal brightness, so only the colour changes. The patched clip keeps the stripes' colour apart where stock 4:2:0 blends them.*

![Sky wallpaper at 300 %, contrast stretched the same way: stock 120p (left) vs this patch (right)](Stock_vs_120p422_sky_3x_contrast.png)

*Finer, smoother grain. Stock shows coarser, blotchier noise with orange/red chroma speckles.*

![Bottle label at 300 %: stock 120p (left) vs this patch (right)](Stock_vs_120p422_label_3x.png)

*Same detail. 120p uses a line-skipped sensor readout, in stock and in this patch.*

> **Why still frames for a slow-motion mod?** These are tripod shots of a still scene, on purpose:
> - **Colour resolution (chart):** 4:2:2 vs 4:2:0 is a property of every single frame, with or without motion. A still target is the fair way to measure it.
> - **Sharpness (label):** a still frame shows the patch adds no detail. Motion blur would hide that.
> - **Noise (sky):** sensor grain changes every frame even in a still scene, so the encoder still has work to do. This is where the bitrate gain already shows.
>
> **What they don't show:** a still scene is the easiest case for stock 100 Mb/s, because each frame is almost the same as the last. The doubled bitrate helps most when the picture changes a lot between frames (water, leaves, confetti, fast movement), which is the main use of 120p.
>
> **Still to do:** a same-action motion test, stock vs this patch, comparing blocking, smeared detail and colour bleeding in mid-motion frames. Until then, "fewer compression artefacts in motion" is expected but not shown here.

---

## What you get

| | Stock XAVC S HD 120p 100M | **This patch** (same menu setting) |
|---|---|---|
| Stream | High, `yuvj420p` (4:2:0, 8-bit) | **High 4:2:2, `yuv422p10le`** (10-bit coding) |
| Bitrate (measured) | 100.3 Mb/s | **199.8 Mb/s** (target 200, filled) |
| Frame rate | 119.88p | 119.88p, **0 dropped / duplicated frames** (2340 frames) |
| File | 1920×1080, `AVC_1920_1080_HP@L51` | 1920×1080, `AVC_1920_1080_HP@L51` (same container) |
| Vertical colour resolution | 4:2:0 (halved) | **4:2:2 (full), proven on a chart** |
| Sensor readout / sharpness | line-skipped | unchanged (same detail) |

### Benefits over stock 120p 100M

1. **Real 4:2:2 colour.**
   - On an equal-brightness colour-stripe chart, the patch keeps **45–75 % more vertical colour contrast** than stock at the 2–5 px stripes.
   - When its colour is squeezed to 4:2:0 in software, it drops **exactly** to stock's level. So the extra detail is colour that 4:2:0 cannot hold.
   - This means cleaner colour edges (red/blue on black, skin against background) and more room for keying and grading.
2. **Twice the bitrate** (200 vs 100 Mb/s): fewer compression artefacts in motion. Slow motion shows every frame long, which makes artefacts more visible.
3. **Finer, smoother noise.** Stock's blotchy chroma speckles mostly go away (see the sky image).
4. **10-bit coding.** Gradients are stored with 4× finer steps, so they hold up better in grading and re-encoding. The source is still 8-bit; see the limitations.

### What it costs

- **Twice the file size** (about 25 MB/s). Use a **V60 / V90** card.
- **Heavier to edit.** H.264 4:2:2 10-bit at 120p is hard to decode; many laptops need proxies.
- Not every player opens H.264 High 4:2:2 (QuickTime on older macOS, some phones). DaVinci Resolve, Premiere, Final Cut and ffmpeg/VLC open it.

## Chroma chart test (2026-12-03)

Method and tools: [`../chroma_chart/`](../chroma_chart/). Same tripod, same focus, same settings, 10 frames averaged.

Top half of the chart: colour contrast across horizontal stripes (vertical colour resolution), U+V, normalised to the 12 px column.

| Stripe size | 2 px | 3 px | 4 px | 5 px | 6 px | 8 px |
|---|---|---|---|---|---|---|
| Stock 4:2:0 | 0.29 | 0.20 | 0.22 | 0.37 | 0.48 | 0.64 |
| **This patch** | **0.42** | **0.31** | **0.38** | **0.49** | **0.57** | **0.70** |
| This patch, colour squeezed to 4:2:0 (control) | 0.29 | 0.18 | 0.22 | 0.40 | 0.49 | 0.66 |

**Controls:**
- Luma is identical between the clips (same focus and framing).
- The bottom half of the chart (vertical stripes: horizontal colour resolution, which both formats halve) is identical: 0.05 / 0.17 / 0.39 / 0.95 at 4 / 5 / 6 / 8 px for both.

## Honest limitations

- **Not true 10-bit.** The image reaching the encoder is 8-bit; the stream is only coded in 10 bits. See the [main README](../../README.md).
- **No extra sharpness.** 120p reads a line-skipped sensor in stock and here. Oversampled 120p is impossible (see "Can it be oversampled?").
- **120p 100M only.** 120p 60M, 100p (PAL) and the other rates stay stock.
- **Colour comes through the camera's internal compressed frame (AIC).** It is real 4:2:2 per the chart, but it still passes through Sony's light internal compression before the encoder. The uncompressed route is listed under "What can still be improved".
- **Bitrate confound.** Some of the cleaner look is from the doubled bitrate, not from 4:2:2 alone.
- **Bytes 4–5 of the encoder row** (`01 07` → `00 06`) follow the rule of every proven 4:2:2 patch, but their meaning is not decoded. It works with no dropped frames.

## What can still be improved

This is a working mod, not the ceiling. Open routes:

1. **Uncompressed (comp 0) 120p.** Feed the encoder the uncompressed 4:2:2 frame instead of the AIC-compressed one, as [`hd_comp0`](../../patch/) does at 24p–60p. A private 23-block kit does this.
   - **First take:** clean, 202.5 Mb/s, 1320/1320 frames. About 500 MB/s of uncompressed frames passed with no drops, and label detail was slightly higher (+7–9 %).
   - **Second take,** with the identical patch: **scrambled.** The encoder read the frame in a different layout from the one the camera wrote.
   - **Not published until it is reliable.** The next step is to find which camera state decides the 120p frame layout.
2. **More frame rates:** add 120p 60M and the 100p (PAL) rows. These are the same kind of encoder-row patch, not tested yet.
3. **Bitrate:** 200 Mb/s is not the limit for High 4:2:2 at Level 5.1 (about 960 Mb/s). Higher values are untested and limited by card speed and encoder load.
4. **Sharper 120p** would need a new 1:1 (no line skipping) sensor crop mode with about 1080 rows. In theory it could fit the 8.3 ms frame time, but no such mode exists in 4.04. Building one means writing new sensor register lists: high risk, out of scope for now.

### Can it be oversampled? No

- 120p uses the line-skipped sensor drive (selector `0x63937ebc` → mode `0x46`/`0x47`, drive column 17), the same readout as stock HD 24/30/60p.
- The dense readouts (full width `0x1f`/`0x89`, 1.2× crop `0x13`, 4K crop `0x4c`/`0x4d`) take about 7.3–12 µs per row. Oversampling needs at least 2160 rows, so about 16–26 ms per frame, at most about 40–60 fps.
- A 120p frame is **8.3 ms**. On camera, a dense mode already fails at 30p (the camera restarts) and froze the camera at 60p.

## How it works (5 RAM blocks, `patch/m3hd120_avc422.c`)

Row context: 1920×1080, fps code 6, class `0x0b`, mode id `0x18`.

| Block | VA | Stock | Patched |
|---|---|---|---|
| `avc_start_hd_120p_100m` | `0x63e342d1` | `64 33 01 00 01 07` (High, L5.1, 4:2:0, 8-bit) | `7a 33 02 01 00 06` (High 4:2:2, L5.1, 4:2:2, 10-bit) |
| `avc_bitrate_hd_120p` | `0x63e342e4` | `68 20 17 00` (1515624 × 64 ≈ 97 Mb/s) | `08 af 2f 00` (3125000 × 64 = **200 Mb/s**) |
| `avc_cpb1_hd_120p` | `0x63e342e8` | `07` | `08` |
| `avc_cpb2_hd_120p` | `0x63e342f0` | `05` | `06` |
| `create_ch_hd_120p_100m` | `0x63e38ae4` | `00 01 01 02 01 07` | `01 02 01 02 00 06` |

**Safety:**
- No picture-pipeline, sensor or `rc_aic` block.
- `G+0x3c` (`0x6433ccac`) is never written; `0x635d6106` / `0x63957d66` / `0x63957fe2` are never touched.
- Each block is checked against its row context and exact stock bytes, read back, and undone on failure.

| Helper | SHA-256 |
|---|---|
| `libJit_hd120_avc422_dump.so` (read-only) | `5b3d55fe80e724d775058dcef18932794022641fac3e46fac667d4462ca14a63` |
| `libJit_hd120_avc422_apply.so` | `e3b12a3617fcf4893cee881d1cedea1fa818d52ce7498583495c2bfeb64163d3` |
| `libJit_hd120_avc422_putback.so` | `4a3efb998986be08d77cf9fd41107a7651cfd8236513d73f67305b12eb316747` |

**Offline checks:**
- In the private research workspace, a Unicorn suite passed 17/17. It ran against the real 4.04 `av-cam.bin`, which is Sony's firmware and not distributed here. It checks:
  - dump is read-only;
  - apply writes exactly these 5 blocks;
  - putback restores every byte;
  - a wrong context, unexpected bytes or a wrong LIRO header are refused;
  - a failed write rolls back.
- `./run_hd120_avc422.sh apply --dry-run` passes in this repo.
- Rebuild with `patch/build.sh` (needs `ziglang`). The SHA pins in `run_hd120_avc422.py` must match.

## How to run

Set up the USB runner first with `macos/setup.command` or `windows\setup.cmd` (see the [main README](../../README.md)). **You need:** a V60/V90 card and the camera in **NTSC** mode (120p exists only in NTSC).

1. **Start stock:** pull the battery for **10 s**, put it back, turn **ON**.
2. Menu:
   - **File Format** `XAVC S HD`
   - **Record Setting** `120p 100M`
   - **Proxy Recording** `Off`
   - **USB Connection** `Mass Storage`
3. Dial **M**, plug in USB, wait for the USB screen, then run:
   ```bash
   cd research/hd_120p_422_200m/patch
   ./run_hd120_avc422.sh apply --firmware-shown 4.04
   ```
   It must end with `DONE: 0x00000012 bytes written in 0x00000005 blocks, each read back` and `VERDICT READY (avc422 applied)`.
4. Unplug USB. Power switch **OFF 5 s → ON**. **Don't pull the battery:** that erases the patch.
5. Dial **Movie**. Record at **HD 120p 100M** in normal movie mode. S&Q (slow & quick) mode was not tested.
6. **Check** the clip:
   ```bash
   ffprobe -v error -select_streams v:0 -show_entries stream=profile,pix_fmt,width,height,r_frame_rate,bit_rate -of default=nw=1 C0001.MP4
   ```
   Expect `High 4:2:2`, `yuv422p10le`, 1920×1080, `120000/1001`, about 200 Mb/s.
7. **Back to stock:** pull the battery for **10 s**, or run `./run_hd120_avc422.sh putback --firmware-shown 4.04` in **M**.

| Problem | What to do |
|---|---|
| `nothing written` / `VERDICT NOT READY` | Check firmware 4.04, NTSC, `120p 100M` and dial **M**, then retry. |
| The clip is still `yuvj420p` at 100 Mb/s | The power cycle didn't reload the patched rows, or the battery was pulled. Re-apply and use the power switch only. |
| Recording stops with a card error | The card is too slow for 200 Mb/s. Use a V60/V90 card. |
| Freeze or error | Pull the battery for 10 s. Report it in an Issue with the apply output. |
