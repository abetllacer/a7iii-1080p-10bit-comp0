# HDMI 10/12-bit output: offline feasibility (ILCE-7M3 4.04, 2026-12-03)

**Question (from a reader):** Could HDMI give real 10-bit or 12-bit 4:2:2, for example 4K 24p to an Atomos Ninja V? Several routes were suggested:
- the DFE (LEO) → SoC interface;
- other HDMI source buffers and DMA routes;
- the 4K HDMI-only mode;
- the HDMI transmitter's input precision.

**Method:** read-only static analysis of the 4.04 firmware partitions. No camera run.

## Verdict

**Not feasible with a RAM patch.** There are four reasons.
1. HDMI shows the same 8-bit YC frames that the encoder gets.
2. The transmitter driver has no bit-depth setting at all, and its clip range is 8-bit.
3. The DFE does not produce YC.
4. Even the camera's own playback of our 10-bit-coded files decodes to 8-bit YC.

The only place with more than 8 bits is the RAW domain before the YC conversion, and no YC output above 8-bit has been found in that hardware (see [RESEARCH_LOG 2026-12-02](../../RESEARCH_LOG.md#2026-12-02-6k-oversampled-1080p-t3-10-bit-yc-producer-search--4k-limits)).

## Double-check (2026-12-03)

Every claim was re-checked against the binaries. Three corrections were made:
- `101A_5_4` is the aspect ratio, not the colour format;
- the LEO tag is in `dfe_dat.bin`, not `lif_app.bin`;
- the missing deep-colour code does not by itself rule out 12-bit 4:2:2.

The verdict is unchanged. It rests on the 8-bit YC source and the 8-bit TX clip.

## Findings

### 1. The HDMI transmitter driver (`nflasha15/kmod/hdmi.ko`, unstripped)

- **The TX is driven from Linux, not from `av-cam.bin`.**
  - Driver: `kmod/hdmi.ko` (238 KB, symbols present). Build path `Network-HDMI-RSRC_171H/driver/hdmi/`.
  - User side: `lib/libInfraHdmi.so`, plus the scenario modules `AVBB_SCN_START_HDMI*.so`.
- **No deep-colour support anywhere.**
  - No string or symbol for deep colour, 30/36/48-bit, bpc, colour depth, or the GCP colour-depth field.
  - EDID parsing reads only `YCbCr 4:2:2` / `4:4:4` support and the colorimetry flags (xvYCC, BT.2020). It never reads the sink's DC_30 / DC_36 flags.
- **What `hdmi_core_set_reso` can choose:** a 5-field request:
  - resolution (0–5);
  - two fields that index the frame-rate "cells" tables (0–1, 0–4);
  - two 0–2 fields, where 0 means "take the value from the EDID". These are probably colour format and quantisation range; that reading is not confirmed.

  None of the five fields is a bit depth.
- **What the per-resolution tables write:** the 17 `HDMI_RESO_*_Cells` tables (`QFHD_24/25/30`, `4K_24`, `1080P_24…60`, …) contain **timing registers only** (`0x1000–0x100D`: H/V totals, sync, blanking).
- **AVI InfoFrame registers `0x1019–0x101B`:**
  - `0x101A` has exactly the field layout of AVI byte 2: `7_6` colorimetry (written by `task_xvycc`), `5_4` picture aspect ratio, `3_0` active format. A default table at `.data 0x7124` writes `3_0` = 8, the standard "same as picture" code.
  - `0x101B` matches AVI byte 3: `7` IT content, `6_4` extended colorimetry, `3_2` quantisation, `1_0` scaling.
  - `task_reso` writes `101A_5_4` = 1 or 2, which is **4:3 / 16:9 aspect ratio, not the colour format**. An earlier draft of this note got that wrong.
  - `0x1019` is probably AVI byte 1. A default table writes `1019_5_4` = 2 and `1019_6` = 1. Which bits hold Y (the colour format) is not decoded.
  - **The InfoFrame has no bit-depth field anyway.** HDMI signals deep colour in the GCP packet and only for RGB / 4:4:4. 4:2:2 always travels as 12 bits per component.
- **The output clip is 8-bit.** `hdmi_core_set_csc_range_clip` is the only writer of `0x411A–0x411D`; it is called through a command table at `.data 0x48b4`. It writes `00 FE` and `00 01`, a clip to codes 254 and 1, which matches HDMI's reserved 8-bit codes 0/255.
  - A 12-bit datapath would need limits like `0xFEF` / `0x010`. With the values written here, a 12-bit picture would be crushed to almost black.
  - No other clip values exist in the driver.
  - Caveat: what these registers mean is inferred from the function name and the values; there is no TX datasheet.
- **Why the reader's 4:2:2 point doesn't help:** they are right that HDMI 4:2:2 always travels as 12 bits per component at the 8-bit TMDS clock. A 10/12-bit 4:2:2 signal would need no deep-colour setting, PLL change or GCP, so the missing deep-colour code alone does **not** rule it out.
  - What rules it out is upstream: the lower bits only carry data if the TX's input bus and its source carry them.
  - This driver never configures an input bit width. Its clip is 8-bit.
  - Its source (section 2) is 8-bit YC.
- **Deep-colour search:** I grepped every firmware partition for deep colour, DC_30/36, 30/36-bit, Y444 and bpc. The only hits were noise: Bluetooth `BPCS` strings in `bsa_server`, and random bytes in `av-cam.bin`.

### 2. Where the HDMI picture comes from (`av-cam.bin`, partly inferred)

- **The display pipeline feeds HDMI.** The `VDF` display framework does the line-out (`VdfDisplayCmdSetLineOutPin`, `SetLineOut(hdmi, sdi)`, `Lineout ON Vph updateYuv…`).
- **It reads YC memory pins.** Examples: `Already free 3840 Mem. Pin`, `1920 Trim Mem. Pin`, `share yc-mem type … handle`.
- **Those pins come from the same YC producers** (Spica / VFX / SyncYCOut) as the recording path. This is inferred from the shared YC-memory pin design; the HDMI line-out pin has not been traced call by call. The earlier producer trace and 10-bit format search ([RESEARCH_LOG 2026-12-02](../../RESEARCH_LOG.md#2026-12-02-6k-oversampled-1080p-t3-10-bit-yc-producer-search--4k-limits)) showed these producers output 8-bit YC only.
- **OSD:** the overlay is mixed through `VfxRgba8888ToYuv422Processor`, an 8-bit RGBA → YUV422 path.
- **4K HDMI-only mode** (`PIN_HDMI_VIDEO_FORMAT_QFHD`, `hdmi_core_notify_qfhd_24/25/30_mode`) changes the resolution and timing, not the source format. It reads the same 3840-wide 8-bit YC pin.
- **The `220_422_10BIT` / `220_422_8BIT` / `145_422_8BIT` strings** (`0x8f9b97`) sit in a table next to `XAVC_LONG`, `DVCAM_DIF`, `MPEG2_HD422`, `PRO_RES_422*`, `QT150M`. The neighbouring entries are `SR_SQ_444`, `SR_SQ_422`, `SR_LITE_422` (HDCAM SR), `PRO_RES_4444` and `PRO_RES_422HQ`. So they are pro-camcorder **codec profile names** from Sony's shared codebase, not HDMI or YC formats.

### 3. The DFE (LEO)

- **The DFE firmware is tiny.** `nflasha3/dfe_app.bin` is **1,956 bytes**: ARM/Thumb code whose only messages are `DFE:CPU/MPR PADDING ERR`, `LIST CREATE ERR` and `XDMAC STATUS/XDDCC ERR`.
- `dfe_dat.bin` (64 KB) is mostly data and carries the build tag `20170619_00_1986_LEO`.
- `lif_app.bin` is a separate UART/DMAC link program (`bl_uart_init`, `uart_open`), not image code.
- **So the loaded DFE program looks like a DMA-list / padding controller, not a YC converter.** Most of the LEO's image processing is presumably fixed hardware, configured from `dfe_dat.bin`.
  - This firmware never shows YC being produced on the DFE side, and YC conversion is in the SoC producers (earlier producer trace).
  - Caveat: the LEO's internal hardware is not documented. That RAW-only reading is an inference from the firmware, not proof.
- **Higher-precision data does exist upstream, but only as RAW.** Bringing it to HDMI would need a new RAW → 10-bit YC hardware stage. None has been found.

### 4. Playback of our 10-bit-coded clips

- The 10-bit format search ([RESEARCH_LOG 2026-12-02](../../RESEARCH_LOG.md#2026-12-02-6k-oversampled-1080p-t3-10-bit-yc-producer-search--4k-limits)) showed the playback decoder maps `bit_depth = 1` to the same 8-bit AIC YC format (`[r4+0x4d] = 3`) as 8-bit.
- So **HDMI playback** of a `yuv422p10le` clip also goes out as 8-bit.

## Answers to the reader's four points

| Suggested route | Result |
|---|---|
| DFE → SoC interface before 8-bit YC | The DFE only handles RAW (DMA lists). The YC quantisation is in the SoC's YC producers, which only output 8-bit. |
| Other HDMI source buffers / DMA / pixel formats | HDMI reads the same YC memory pins as the preview and the encoder. No 10-bit YC pin format exists. |
| 4K HDMI-only mode | It changes only timing and resolution; the source is the same 8-bit 3840 YC pin. |
| TX input precision / packing | The driver has no input-width or depth setting and clips to 8-bit codes (1–254). The 12-bit 4:2:2 transport is there, but its lower bits get no data. |

## What could still be tested (low value, user's choice)

- **Sink-side check:** record HDMI on a Ninja V and count the levels with [`research/scripts/analyze_clip_levels.py`](../scripts/analyze_clip_levels.py). This only confirms 8-bit (multiples of 4 in 10-bit). It doesn't need a patch, so it's a safe check but no route to a gain.
- **Changing the AVI colour-space field** (4:2:2 vs 4:4:4) would only relabel 8-bit data. It needs `/dev/mem` writes to the Linux-side TX and is not worth the risk.
