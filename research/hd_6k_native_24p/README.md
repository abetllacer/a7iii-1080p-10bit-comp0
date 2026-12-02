# Sony A7 III (`ILCE-7M3` fw `4.04`): 6K-oversampled 1080p 24p in the native HD file (RAM-only)

**Date:** 2026-12-03 · **Patch:** [`patch/`](patch/) (25 RAM blocks) · **Status:** ✅ verified on camera, **24p only**

This patch makes **XAVC S HD 24p 50M** read the **full-width sensor**, the same readout as stock 4K 24p, and scale it to 1920×1080. It records **H.264 High 4:2:2 with 10-bit coding** at about 100–110 Mb/s, in a **normal 1920×1080 HD file**. Unlike [`T3`](../hd_6k_oversample_t3/), there is no 3840×2160 container and no green padding.

> **Separate from T3.** This is its own mod with its own patch, in its own folder. It does not replace or include [`T3`](../hd_6k_oversample_t3/), which stays unchanged in its own folder. Apply only one of the two at a time.

![Bottle cap at 300 %: stock HD 24p (left) vs oversampled 24p (right)](Stock_vs_Oversampled_24p_cap_3x.png)

![Label at 200 %: stock HD 24p (left) vs oversampled 24p (right)](Stock_vs_Oversampled_24p_label_2x.png)

*Same tripod scene, frame at 2 s, aligned, no sharpening or grading. The cap's ridges are resolved only in the oversampled clip.*

---

## What you get

| | Stock XAVC S HD 24p 50M | **This patch** (same menu setting) |
|---|---|---|
| Sensor readout | line-skipped (soft detail, moiré) | **full width, oversampled** (sensor mode `0x1f`, as stock 4K 24p) |
| Stream | High, `yuvj420p` (4:2:0 8-bit) | **High 4:2:2, `yuv422p10le`** (10-bit coding) |
| Bitrate (measured) | about 50 Mb/s | **about 101–112 Mb/s** (set to 194 Mb/s, VBR) |
| File | 1920×1080, `AVC_1920_1080_HP@L41` | **1920×1080**, `AVC_1920_1080_HP@L41` (native HD container) |
| Frame rate / GOP | 23.976p | 23.976p, I-frame every 12 (I B B P) |
| Audio | LPCM 48 kHz 16-bit 2 ch | unchanged |

**Measured on camera** (same tripod scene, 0 decode errors):

| Test | Clip pair | Gradient energy (edge detail) | Other |
|---|---|---|---|
| 2026-12-02 | stock vs patched | label **+45 %**, cap + droplets **×3.1** | high-frequency share ×4.5 (cap); temporal noise equal or lower |
| 2026-12-03 | stock vs patched | **+60 %** (centre region) | high-frequency share 0.0022 vs 0.0016 |

## Honest limitations

- **Not true 10-bit.** The image reaching the encoder is 8-bit. The stream is only coded in 10 bits. See the [main README](../../README.md).
- **24p only.** Use this patch only with **XAVC S HD 24p 50M**. Other HD frame rates are not covered here (see the [main README](../../README.md) for what is blocked or still in research). While the patch is in RAM, they are not guaranteed to behave like stock, so pull the battery before using them.
- **4:2:2 chroma detail is not yet proven.** The frame buffer is 4:2:2, and one measurement suggests real vertical chroma detail, but a colour-edge test is still pending.
- **Bitrate confound.** The patched clips also run at about twice stock's bitrate, which helps compression.
- **"6K" is inferred**, from the sensor mode (identical to 4K 24p) and the measured sharpness gain. The readout width was not measured directly.
- **No Spica stage.** The patched path (pipeline 1) skips the stock noise-reduction and detail stage. Measured noise was equal or lower here.

## How it works (25 RAM blocks, `patch/m3pipe1_422.c`)

1. **`0x63957624`** `01 4b 7b 44` → `01 20 70 47`: the pipeline-1 flag getter returns 1 (producer pipeline 1, RCV scaling).
2. **`0x63937d84`** `07 20` → `1f 20`: the HD 24p sensor-mode selector returns `0x1f` (full-width readout) in place of `7` (line-skipped).
3. **Uncompressed producer:**
   - yc rows (`0x6433a38c`, `0x6433a3ac..0x6433a41c`): comp 0, pool `0x2d9`;
   - VFX formats (`0x63958fa6`, `0x639590c0`);
   - AIC / SAIC port blocks (as in [`hd_comp0`](../../patch/)).
4. **HD 24p 50M encoder rows:**
   - `0x63e345f1` avc_start → High 4:2:2 10-bit coding;
   - `0x63e34604` bitrate → 194M;
   - `0x63e34608` / `0x63e34610` cpb;
   - `0x63e38c24` create_ch.
5. **`0x63689922`** `00 23 e3 61` → `01 23 e3 61`: encoder chroma flag 1, which selects **InputFormat 4**.
   - On this path the producer writes **packed 4:2:2 (`U Y V Y`)**. With the stock InputFormat 6 (planar), the picture is scrambled. InputFormat 4 reads the packed layout correctly (verified on camera).

**Safety:**
- `G+0x3c` (`0x6433ccac`) is only read.
- `0x635d6106` / `0x63957d66` / `0x63957fe2` are never touched.
- Each block is checked against its exact stock bytes, read back, and undone on failure.

| Helper | SHA-256 |
|---|---|
| `libJit_pipe1_422_apply.so` | `28fd835ff10ce9e4dbf8e3839e249e9e765d74979aa95433bb704d5c65eeaffe` |
| `libJit_pipe1_422_putback.so` | `6df87916eb9c80ef93c40177071e3ce0e20ad204ecc0ce60acf75018c40ddae3` |

**Offline checks:**
- `patch/test_pipe1_422.py` passes 4/4;
- `AVCAM_BIN=<av-cam.bin 4.04> python3 patch/verify_patch.py` passes (Sony's firmware is not distributed here);
- `apply --dry-run` passes;
- the K2 Unicorn emulator suite passed 10/10 in the private research workspace.

## How to run

Set up the USB runner first with `macos/setup.command` or `windows\setup.cmd` (see the [main README](../../README.md)).

1. **Start stock:** pull the battery for **10 s**, put it back, turn **ON**.
2. Menu:
   - **File Format** `XAVC S HD`
   - **Record Setting** `24p 50M`
   - **Proxy Recording** `Off`
   - **USB Connection** `Mass Storage`

   Then power switch **OFF 3 s → ON**.
3. Dial **M**, plug in USB, wait for the USB screen, then run:
   ```bash
   cd research/hd_6k_native_24p/patch
   ./run_pipe1_422.sh apply --firmware-shown 4.04
   ```
   It must end with `RESULT: SUCCESS` and `DONE: 0x00000076 bytes written in 0x00000019 blocks … G+0x3c still 00`.
4. Unplug USB. Power switch **OFF 5 s → ON**. **Don't pull the battery:** that erases the patch.
5. Dial **Movie**. Record at **HD 24p 50M**.
6. **Check** the clip:
   ```bash
   ffprobe -v error -select_streams v:0 -show_entries stream=profile,pix_fmt,width,height,r_frame_rate -of default=nw=1 C0001.MP4
   ```
   Expect `High 4:2:2`, `yuv422p10le`, 1920×1080, `24000/1001`, and a clean picture.
7. **Back to stock:** pull the battery for **10 s**, or run `./run_pipe1_422.sh putback --firmware-shown 4.04` in **M**.

| Problem | What to do |
|---|---|
| `RESULT: FAILED` with `nothing written` | Check firmware 4.04, the menu settings and dial **M**, then retry. |
| Green, checkered or scrambled clip | Pull the battery for 10 s. Report it with the apply output. |
| Camera restarts (for example a "Running on NTSC" screen) | The restart erased the patch. Re-apply. Don't switch away from HD 24p while patched. |
