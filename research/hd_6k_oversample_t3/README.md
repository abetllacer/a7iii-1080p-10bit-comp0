# Sony A7 III (`ILCE-7M3` fw `4.04`) — 6K-Oversampled 1080p @ ~94 Mbps (`High 4:2:2`, RAM-Only `T3`)

**Date:** 2026-12-02  
**Patch:** [`patch/`](patch/) (`T3`)  
**Persistence:** RAM-only (10 s battery pull or `putback` restores stock; `G+0x3c` never written)

![Stock 1080p vs. Patched T3 Sharpness Comparison](T3_vs_Stock_1080p_Crop_Comparison.png)

---

## Summary

By hijacking **`XAVC S 4K 24p 100M`** in RAM:
1. **`0x63957624`** (`pipe1_flag_getter_ret1`: `014b7b44` → `01207047`) forces **Pipeline 1 (RCV only)**, which reads the **full-width 6K sensor** and downsamples internally to **`1920×1080`** (no crop, ~2% FOV difference vs. native HD).
2. **`0x63e34209`** (`avc_start_4k_24p_100m`: `643301000507` → `7a3302010406`) and **`0x63e38a94`** (`create_ch_4k_24p_100m`: `000101030507` → `010201030406`) switch the encoder to **`H.264 High 4:2:2` (`yuv422p10le`, 10-bit-coded)** at ~**94–100 Mb/s**.

---

## Verified On-Camera Stream Comparison (`C0001` vs. `C0003`)

Both clips were shot on the same tripod scene (2026-12-02):

| Metric | `C0001` (Stock HD `24p 50M`) | `C0003` (`T3` Patched `4K 24p 100M` mode) |
| :--- | :--- | :--- |
| **Sensor Readout** | Line-skipped / binned HD | Full-frame **6K** |
| **Stream Resolution** | `1920×1080` | `1920×1080` |
| **Profile / Pixel Format** | `High` (`yuvj420p`, 8-bit 4:2:0) | `High 4:2:2` (`yuv422p10le`, 10-bit-coded) |
| **Frame Rate** | `23.976p` (`24000/1001`) | `23.976p` (`24000/1001`) |
| **Bitrate** | `49.4 Mb/s` | `94.0 Mb/s` |
| **Decode Errors (`ffmpeg`)** | `0` | `0` |
| **XML Sidecar Tag** | `1920×1080` (`AVC_1920_1080_HP@L41`) | `3840×2160` (`AVC_3840_2160_HP@L51`)* |

*\*Note: If a player/NLE reads the `3840×2160` container/XML tag and places the `1920×1080` video in the top-left corner, remux losslessly with `ffmpeg -i C0003.MP4 -c copy -map 0:v -map 0:a C0003_1080p.mp4`.*

---

## Quantitative Sharpness & Noise Test (`C0001` vs. `C0003`)

Measured on 16 consecutive luma frames (`frames 30–45`, decoded as `gray16le` normalized `[0, 1]`) across three regions of the same tripod shot:

| Region | Gradient Energy (`×10⁻⁴`) | Laplacian Variance (`×10⁻⁴`) | Temporal Noise (`%`) |
| :--- | :--- | :--- | :--- |
| **In-focus Bottle Label** (`y:380..580, x:880..1080`) | `5.4377 → 8.7581` (**+61.1%**) | `6.3329 → 19.1310` (**+202.1% / 3.02×**) | `0.162 → 0.187` (`+15.3%`) |
| **Out-of-focus Fan Mesh** (`y:400..700, x:1450..1830`) | `0.5803 → 0.6624` (**+14.1%**) | `0.6966 → 0.9310` (**+33.7%**) | `0.243 → 0.206` (`-15.1%`) |
| **Flat Wall (Control)** (`y:100..300, x:450..700`) | `0.0397 → 0.0395` (**-0.5%**) | `0.2917 → 0.2826` (**-3.1%**) | `0.109 → 0.119` (`+9.6%`) |

### Reading the numbers
* **Real optical detail gain, not artificial sharpening or noise:** On the flat wall control region, Gradient Energy (`-0.5%`) and Laplacian Variance (`-3.1%`) are essentially unchanged, whereas on the in-focus label text, Laplacian Variance jumps **+202.1% (3.02×)** and Gradient Energy jumps **+61.1%**.
* **Slight grain increase (`+9.6%` to `+15.3%`):** Expected because Pipeline 1 bypasses Spica's in-camera noise reduction.

---

## Honest Limitations

1. **8-bit source inside a 10-bit stream (not genuine 10-bit):** Static analysis of `av-cam.bin` (`4.04`) in `10BIT_FORMAT_SEARCH_2026-12-02.md` confirmed there is **no 10-bit YC producer path** in `RCV`/`Spica`/`VFX`/`SyncYCOut`. `T3` encodes 8-bit YC data into a 10-bit `High 4:2:2` H.264 stream (reduces encoder banding/macroblocking, but does not add genuine 10-bit sensor dynamic range).
2. **Real 4:2:2 chroma unconfirmed:** `T3` keeps `comp = 1` (AIC-compressed YC), so whether the chroma plane carries true 4:2:2 detail or upsampled 4:2:0 is not yet established.
3. **24p full-frame only:** `4K 30p` on the A7 III uses a `~1.2×` (`5056×2830`) sensor crop (`455×2640` cycle) due to IMX410 readout timing limits.

---

## How to Run & Restore

1. Pull battery for **10 s**, reinsert, turn **ON**.
2. Set **File Format:** `XAVC S 4K`, **Record Setting:** `24p 100M`, **Proxy:** `Off`, **USB:** `Mass Storage`.
3. Power switch **OFF 3 s → ON**, dial **`M`**, plug in USB, and run:
   ```bash
   cd research/hd_6k_oversample_t3/patch
   ./run_pipe1_422.sh apply --firmware-shown 4.04
   ```
4. Unplug USB, power switch **OFF 5 s → ON**, dial **Movie**, and record.
5. **Restore stock:** Pull battery for **10 s** (or run `./run_pipe1_422.sh putback --firmware-shown 4.04` in `M` mode).
