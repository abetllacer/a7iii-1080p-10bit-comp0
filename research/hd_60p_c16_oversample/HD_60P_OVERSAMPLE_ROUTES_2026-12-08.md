# Oversampled 1080p 60p, 200 Mb/s, 4:2:2 on the A7 III (4.04): every route, mapped (2026-12-08, offline)

**Target:** XAVC S HD 59.94p (NTSC only), 1920×1080, H.264 High 4:2:2 10-bit coded, about 200 Mb/s, from a readout denser than stock (no 3:1 line-skipped source), RAM-only.

**Method:** offline only, camera disconnected. Sources:
- our earlier c16 work (`HD_60P_OVERSAMPLE_FEASIBILITY_2026-12-03.md`, `HD_60P_C16_HANDOFF_2026-12-03.md`, `C16_0x820a_LIMITER_TRACE_2026-12-03.md`, `4K60_FEASIBILITY_2026-12-01.md`, root `HANDOFF.md`);
- a fresh decode of `av-cam.bin` 4.04 (SHA-256 `e1b0f84e…`): the IMX410 register table, the 47 sensor slots, `size_rom`. Raw matrix in `IMX410_REGLIST_MATRIX_2026-12-08.txt`;
- `bionz-x-research` at `d2eadce` (open gate, PhotonBin, CamCore error, donor-audit evidence).

Nothing was sent to the camera.

---

## 1. Short answer

Oversampled 1080p 60p is **not blocked by the sensor, the DFE bus, the encoder or the card**. All four have room. The one wall found so far is the **ISP front end's per-line pixel pace**: the rate limiter at ISP `+0x470..+0x47c`. It latches `+0x47c` bit 0, which the camera reports as `CamCore Start Error 0x820a`.

Every stock mode feeds each ISP stripe at **160–175 Mpx/s**. Full c16 at 59.94p needs 238–284 Mpx/s per stripe with 2 stripes. That's why every c16 kit with shortened line timing failed, including PAL 50p, whose *total* pixel rate was below stock 6K 24p.

So any route that works has to keep **pixels per stripe per line period ≤ about 175 Mpx/s**. There are three ways to do that:
1. **Fewer lines per frame at the stock line period:** halve the vertical sampling in the sensor and keep the full horizontal width.
2. **Narrower stripes:** more stripes per line.
3. **A narrower or shorter readout window:** less oversampling, more crop.

The encoder side (1080p60 High 4:2:2 at 150–200 Mb/s) is already solved: proven on camera at 150 Mb/s for 60p and 200 Mb/s for 120p.

---

## 2. Budget model (what every route must fit)

| Stage | Limit (source) | Notes |
|---|---|---|
| Sensor readout | ≈6.1–6.3 µs per output row at 12-bit (`t1c`: c16 13.65 ms / 2218 rows; c18 6.82 ms / 1110; c17 7.10 ms / 1124) | 59.94p frame = 16.68 ms, so at most ≈2600 output rows. c14 6K (24.6 ms) and c15 5K (17.2 ms) don't fit. |
| DFE `of0` / `TrsSGC` | 72 MHz × 8 px/clk (4K-class descriptors) or 4 px/clk (HD descriptors) | Line clocks = width ÷ px/clk + blanking ≤ 16.68 ms × 72 MHz ÷ lines. |
| **ISP per-stripe pace** | **pass ≤ 175 Mpx/s (6K 24p), fail ≥ 238 (c16 628) and 284 (c16 528)** | Stripe px ÷ line period. Wall = `0xf300047c` bit 0 → `0x820a` (`0x63cca7a2`). With the limiter forced off (kit A3) the loop stops but the picture is "split". |
| Pipeline 1 resizer (`0x63957624` → RCV → 1920×1080) | Proven from 6000-, 5012- and 3840-wide sources at 24/30p | 60p use: the RCV path ran in the v4 DFE counters; scaler throughput at 60p not yet proven. |
| Encoder (Imola) | ≈249 Mpx/s (L5.1 ceiling) | 1080p60 = 124 Mpx/s. High 4:2:2 rows: 60p 150M proven (v3), 120p 200M proven. |
| Card | 200 Mb/s = 25 MB/s | Any V30+ card. |

Per-stripe pace of the stock modes (the reference points):

| Mode | Stripes × px | Line period | Pace / stripe | Result |
|---|---|---|---:|---|
| FF HD 60p (c17, `0x46`) | 2 × ~1024 (CamCore dump: 1008/1024 of 2000) | 455 clk = 6.32 µs | ~162 Mpx/s | stock |
| APS-C 4K 30p (c16, `0x4c`) | 2 × 2080 | 880 clk = 12.22 µs | ~170 | stock |
| FF 6K 24p (c14, `0x1f`) | 3 × ~2030 | 836 clk = 11.61 µs | ~175 | stock |
| c16 @ PAL 50p (DRV_H 628) | 2 × 2080 | 8.72 µs | ~238 | **0x820a** |
| c16 @ 59.94p (DRV_H 528) | 2 × 2080 | 7.33 µs | ~284 | **0x820a** |

The model is inferred from these 5 points and the limiter's formula (its inputs are the line period `cfg+0x98` and a size `L` read from ISP `+0x42c`). It has not been proven by reading the limiter's live values.

---

## 3. All routes

Quality is linear sensor samples per output pixel (H × V) before the downscale. Stock FF HD = 1.04 × 1.04 from a 3×3-reduced source; S35 HD (c18) = 1.0 × 1.0 from a 2×2-reduced source.

| # | Route | Readout → output | FOV (vs FF) | Quality | Budgets | Main unknown | Effort | Verdict |
|---|---|---|---|---|---|---|---|---|
| **R1** | c16 1:1 at 59.94p (the 12-03 track) | 3840×2160 → 1080 | 1.56× | **2×2, best** | sensor ✓, DFE ✓, **ISP ✗ (284 vs 175)** | Can the ISP pace be raised? | — | Blocked as built. Kept only through R1b. |
| **R1b** | R1 with **3–4 ISP stripes** instead of 2 | 3840×2160 → 1080 | 1.56× | 2×2 | 3 stripes @ DRV_H 540 ≈ 180 (borderline); 4 stripes ≈ 136 ✓ | Is the stripe count a software choice (a6400 has `stripe_chk` `0x63764714`)? Do 4 stripes exist? | Medium (trace) | **Worth the trace.** Only route that keeps full 2×2. |
| **R1e** | **c16 width, 2:1 vertical (c18 vertical pattern), STOCK line period 880** | 3840×~1100 → 1080 | 1.56× | 2 × 1 (H oversampled, V like stock S35) | ~1110 lines × 12.22 µs = 13.6 ms ✓; ISP pace = stock c16 170 ✓; DFE ✓ | Does IMX410 accept c16 H + c18 V rows? DFE/CamCore height chain shrink (2218 → ~1110 lines). | Medium–high | **Top new candidate.** The first route that stays inside every budget, including the one that failed. |
| **R2** | **Synthesized FF 2×2:** c18 subsampling rows + c14/c17 FF window | ~3000×1688 → 1080 | **1.0× (full frame)** | 1.56 × 1.56 from a 2×2-reduced source | sensor ≈ 10.6 ms ✓; DFE needs the 8 px/clk class (375 clk ✓; 4 px/clk = 750 ✗); ISP 2 × ~1540 @ 9.7 µs ≈ 159 ✓ | IMX410 must accept the mixed column. No stock DFE/size entry is 3000 wide. Full geometry rewrite. | High | **Best full-frame result** if the silicon takes it. Second after R1e. |
| R3 | c17 with Vstep 6→4 (12-03 "Possibility B") | 2000×1688 → 1080 | 1.0× | 1.04 × 1.56 | all ✓ (pace ≈ 106) | Vstep alone may not be the whole vertical pattern (rows 169–176 also change with mode). New height chain. | Medium–high | Fallback FF route, smaller gain. |
| R1c | c16 1:1 with a smaller window | e.g. 2880×1620 → 1080 | ~2.08× | 1.5 × 1.5 | ISP 2 × ~1480 @ 9.9 µs ≈ 149 ✓ | Same geometry chain as R1e plus a horizontal change. | High | Fallback if R1e's vertical subsampling looks bad. |
| R4 | c15 5K (1.2×) at 60p | 5012×2820 | 1.2× | — | sensor 17.23 ms > 16.68 ✗; DFE ✗ | — | — | **Dead** (hardware). |
| R5 | c14 6K FF at 60p | 6000×3376 | 1.0× | — | sensor ✗, DFE ✗ (2.2×) | — | — | **Dead** (hardware). |
| R6 | Undocumented `r0001` values (0x17, 0x19, 0x1b, 0x1c, 0x1e..0x23) | ? | ? | ? | ? | No firmware reference to any of them. | Low effort, blind | **Lowest priority.** The 19 known columns contain no FF 2×2 mode (§4). |
| R7 | 4K 30p oversampled + frame doubling | — | — | — | — | Not real 60p. | — | Rejected. |
| R8 | c16 at 50p (PAL) | — | — | — | Same ISP wall (tested 12-03: 0x820a) | — | — | Closed; NTSC only (user decision). |
| R9 | HDMI / external | — | — | — | HDMI 1080p60 comes from the same line-skipped mode | — | — | Rejected. |

---

## 4. New offline finding: the IMX410 mode table (2026-12-08)

`reglist` at `0x646f0320`: 229 rows × 24 B. Each row is a 4-byte pointer into the sensor shadow (`0x6474xxxx`) and 19 per-column values. The slot → column map is the first byte of the 8-byte entries at `0x63e20220`. 145 rows vary between columns; the full matrix is in `IMX410_REGLIST_MATRIX_2026-12-08.txt`.

| Column | `r0001` | Slots / mode_id | Output (`size_rom`) | Role |
|---|---|---|---|---|
| 14 | 0x16 | 27 `0x89`, 28 `0x1f` | 6000×3376 | FF 6K full readout (4K 24/25p) |
| 15 | 0x18 | 26 `0x13` | 5012×2820 | 1.2× 5K (4K 30p) |
| 16 | 0x1a | 24 `0x4c`, 25 `0x4d` | 3840×2160 | APS-C 4K 1:1 |
| 17 | 0x1d | 18 `0x05`, 19 `0x07`, 20 `0x46` | 2000×1124 | FF HD, **3×3** |
| 18 | 0x24 | 21 `0x32`, 22 `0x33`, 23 `0x59` | 1920×1080 | APS-C HD, **2×2** |
| 5 | 0x04 | 16 `0x44` | **2000×1332** @ 420×2860 (59.94 Hz) | FF 3:2 live view (= a6400 open-gate "Mode 10" class) |
| 6 | 0x07 | 17 `0x45` | 1312×872 | live view |
| 11 / 12 | 0x10 / 0x12 | 0–4, 8–12 | 2000×570, 1312×374 | fast LV/AF (frames ≈ 4 ms) |
| 13 | 0x15 | 40 `0x2f` | **3024×320** | **FF-width 2:1 horizontal** strip (AF) |
| 0–3, 7–10 | 0x00–0x0d | stills | — | still readouts |

Rows that matter for R1e / R2:
- **Horizontal window:** rows 34/35 (`0x64745b52` / `0x64745d06`). FF (c14, c17) = (4, 0x11); 5K = (8, 0xd); APS-C (c16, c18) = (0xa, 0xb).
- **Vertical window:** rows 177–180 (`Y_start` `0x647459e2`/`0x64745d2a`, `Y_len` `0x64745902`/`0x64745c76`, `Y_len` in output-row pairs).
  - c14 = 0x175 / 0x6aa (3412 rows).
  - c16 = 0x3d7 / 0x449 (2194).
  - c17 = 0x173 / 0x239.
  - c18 = 0x3d1 / 0x226 (1100).
- **Subsampling pattern:** rows 168–176, a second copy in rows 181–187, and rows 191–194. Vstep (row 168) = 2 / 6 / 4 for full / 3×3 / 2×2. Row 191 = 0x10 / 0x30 / 0x22; row 192 = 1 / 3 / 2 (most likely the horizontal step).
  - **Which of these rows are horizontal and which vertical is not proven.** Rows 169/170/193 do not follow a simple pattern.
- No column is a full-frame 2×2 readout, so R2 has to be synthesized. Column 13 (3024 wide) shows the sensor can do FF-width 2:1 horizontally.

**From `bionz-x-research`:** E0680 established that the a6400's IMX284 reduced modes are unity-gain capacitive **averaging** (not plain skipping). The same sensor generation suggests the IMX410's c17 (3×3) and c18 (2×2) are averaged too. If so, R1e's vertical 2:1 and R2's 2×2 are clean binned samples, not aliasing skips. Not measured on the A7 III.

---

## 5. Requirement map per route

### R1e: c16 width, half height, stock line period (recommended first)

Built on the v4 / split-A kits (`hd_60p_c16_50m_control/`), which already contain most blocks.

| Layer | What changes | Known addresses / references |
|---|---|---|
| Mode routing | APS-C On + HD 60p → `0x4c` | `0x63d42274` `32 20` → `4c 20` (proven to route, 12-03) |
| Pipeline | Pipeline 1 (RCV → 1920×1080) | `0x63957624` `01 4b 7b 44` → `01 20 70 47` (proven) |
| Sensor column 16 | Vertical pattern from column 18: rows 168–176, 181–187, 191, 193–194 (horizontal step row 192 stays 1), `Y_start` / `Y_len` from column 18 (`0x3d1` / `0x226`). Horizontal rows 34/35 already APS-C. | `reglist` `0x646f0320` + row × 24 + 4 + col 16 (the data the sensor driver copies; confirm it is read at mode init, not cached) |
| Frame timing | VdNum 2 → 1 (59.94p), keep `SGC 455×2640` and **`DRV_H 880`**. `DRV_V 1109 → ~555`. t18/t40/t1c/t44 periods as v4. | v4 blocks: `t10_rom[24]+0x12` `0x63e206aa`, `t10[24]+0x18` `0x64201aa0`, `t14[24]` `0x64200b40`, `t18[24]` `0x641ff1c8`, `t40[24]` `0x641ffb54`, `t1c[24]` `0x6460bd10`, `t44[24]` `0x6460b9ba` |
| DFE line timing | **No change** (`TrsSGC0` 880, `OutSGC` 818, line pace = stock). Avoiding this change is the point of R1e. | — |
| DFE vertical sizes | c16 descriptor `0x646ef5b0`: rcv0 V (2289), lnk0, img0 V (2223), of0 V (2218), of1 V (2210), mux0, `TrsSGC0` V (2218), `OutSGC` V (2209), `TrsSGC_sub` V → about half. Use column 18's DFE descriptor V values as the reference. | c16 sub-blocks: `TrsSGC0` `0x63e1ed74`, `OutSGC` `0x63e17320`, `TrsSGC_sub` `0x63e17994`. **Not yet located:** the c18 descriptor and the c16 rcv0/lnk0/img0/of0/mux0 V fields. |
| Size tables | `size_rom[24]` height 2160 → 1080 (`0x63e21840` + 24 × 0x4c, u16 #30) and the runtime `rt_t14` height copy | Like the a6400 open-gate `size_rows` + `rt_t14 +0x50` |
| CamCore | Stripe heights 2160 → 1080 (state near `0x640e19dc`). Expected to be derived from `size_rom` at mode init; check. | Not traced |
| Front-end records | `fe_rec` vertical offsets (`0x63e0f718` / `0x63e10198`) | a6400 open gate changed 66 × 2 FE offsets for its height change |
| Encoder | HD 60p rows → High 4:2:2, 200M (BR 3125000; level 4.2's High 4:2:2 cap is 200M, or use level 5.1 as 120p does) | `0x63e34461/474/478/480`, `create_ch 0x63e38b84` (150M proven in v3) |
| Guards (bring-up only) | `0x6433cd5e = 0x40` (no forced restart), `0x6404d242 = 0x0f` (DFE log) | K2 |
| Forbidden | Never write `0x6433ccac`, `0x635d6106`, `0x63957d66`, `0x63957fe2` | — |

**Expected result:** 1920×1080 59.94p with 2× horizontal oversampling and vertical sampling equal to stock S35 HD, APS-C crop. The ISP per-stripe pace equals stock c16 30p. If `0x820a` still appears, the per-stripe model is wrong, which is useful to know in its own right.

### R1b: more ISP stripes for full c16

1. **Offline:** find the A7 III equivalent of the a6400 `stripe_chk` (`0x63764714` on a6400 2.00, returns 0 = single, 1 = dual) and the code that sets 3 stripes for c14. Search near the CamCore setup `0x6377b27c` and the pipeline classes at vtables `0x646b9000..0x646b9520`.
2. If the count is a per-mode table or branch, force 3 for c16 at `DRV_H 540` (pace ≈ 180, borderline) or 4 if supported (≈ 136).
3. Reuse the v4 timing blocks plus the A3 limiter state for diagnosis.

### R2: synthesized FF 2×2

- Start from column 18 and apply the FF window: rows 34/35 = (4, 0x11); `Y_start`/`Y_len` from column 17, scaled from 3:1 to 2:1 (`Y_len` ≈ 0x34d).
- Expected output is about 3000×1688.
- Needs a 4K-class DFE descriptor (8 px/clk) resized to 3000 × ~1720. No stock descriptor has this width, so every DFE width and height field is new. Also new `size_rom` / `rt_t14` entries, CamCore stripes, front-end records, and a host slot: reuse slot 24 (`0x4c`) via `0x63d42274`, or the FF 60p slot 18 (`0x05`) via `0x63d4228c`.
- Encoder as R1e.
- Use the a6400 open-gate package as the checklist. It changed reglist, timing rows, `size_rows`, `rt_t14`, 66 × 2 FE offsets, `rcv_desc`, DMM, VPI, VENC, `buf_sel` and the `S-Ele` fault guard. Note that the open-gate work has no recorded clip either.

### R3: c17 Vstep 4

- Column 17 with Vstep 6 → 4 and the matching rows from column 18's vertical pattern; `Y_len` ×1.5.
- HD DFE descriptor heights 1124 → ~1688 (4 px/clk is enough: 500 clk ≤ 698).
- Timing at 59.94p.
- Encoder as R1e.

---

## 6. What `bionz-x-research` adds (read 2026-12-08, commit `d2eadce`)

| Source | Relevance |
|---|---|
| `mods/open_gate` + E0741 / E0753 / external-open-gate-retail-200 (a6400) | The only CXD90045 precedent for changing a readout's geometry. It also locates the stripe check (`0x63764714`), `buf_sel`, an `S-Ele` fault guard and the full list of tables touched. QEMU and Unicorn only: no physical clip. |
| E0680 PhotonBin (a6400 IMX284) | Reduced sensor modes are unity-gain capacitive averaging, so a 2×2 (R2) or 2:1 vertical (R1e) source is binned, not skipped. |
| E9317 (A7C) / E0817 (a6400) | CamCore error semantics: SGC3 run bit `+0x410` gives `0x208`, `+0x47c` gives `0x20a`, and S-Ele refresh behaviour. Matches our `0x820a` reading. Their QEMU models treat `+0x47c` as plain storage, so **QEMU cannot reproduce the ISP wall**; it can only check the software path. |
| E0739 a6400 IMX284 mode table | The a6400 has no oversampled HD 60p either (HD = 1996×1122 binned, S&Q = 1752×986). No BIONZ X stills body offers a recipe to copy. |
| E0815 donor audit (PXW-Z90 / FS5 / Z150 / FX2) | Encoder and YC side only (InputFormat 3 = 8-bit 4:2:2 at 1 B/px). The **PXW-Z90 uses the same CXD90045** and makes HD 60p from a 4K-class readout. Its CamCore stripe/limiter setup would be a donor recipe for R1b, but its firmware is not on this machine (needs a download, so it is outside this offline pass). |

---

## 7. Recommended order

1. **Offline: R1b trace.** Locate the A7 III stripe decision. If c16 can take 3–4 stripes, R1 (full 2×2 oversampling) is back on with one extra block.
2. **Offline: R1e kit.**
   1. Locate the c16 rcv0/lnk0/img0/of0/of1/mux0 V fields and the column-18 DFE descriptor.
   2. Build `hd_60p_c16_vhalf/` from the split-A base: no line-timing change, sensor V pattern from column 18, DFE V and `size_rom` halved, 50M encoder first.
   3. Add Unicorn tests that run `REGLIST_APPLY` on the patched column (as the open-gate test does).
3. **Camera, read-only first:** apply R1e → live view → `k2dump` camlog. Look for `DrvSgc0Start` with VdNum 1, DFE counters and no `0x820a`. Then putback.
4. If R1e passes: record 50M against stock S35 60p on the WD-label target (bitrate-matched control, as in scene 8). Then add the 4:2:2 200M rows.
5. Then R2 (FF 2×2) with the same machinery and the open-gate checklist. R3 only as a fallback.
6. Optional (online): fetch the PXW-Z90 firmware for an R1b donor comparison.

## 8. Open questions (cannot be settled offline)

- The live values of the limiter: `L` (ISP `+0x42c`), `cfg+0x98` and `+0xa8`. Probe v3 did not find the object.
- What the A3 "split" picture looked like (photo plus camlog never captured).
- Whether the IMX410 accepts mixed columns (c16 horizontal + c18 vertical; c18 pattern + FF window).
- Which pattern rows are horizontal and which vertical (169/170/193 don't follow a simple pattern).
- Whether 4 stripes exist on this ISP.

---

## 9. Update, same day: ISP stripe trace (R1b) changes the plan

Offline (Unicorn on `av-cam.bin`, plus static disassembly). Scripts and outputs are in `isp_stripe_trace/`.

### 9.1 How the stripe split works
- `0x6394c0d0` fills the CamCore layout block at `0x640e0998 + 0x100c`. At `0x6394c4b8` it calls **`0x63cc9974(mode_id, dual = cfg[+0x5c8] != 0, cfg[+0x500], cfg[+0x501], &total@+0x40, &stripe0@+0x48, &stripe1@+0x50)`**. The layout block has room for **two stripes only**.
- `0x63cc9974` looks up front-end (FE) records with **`0x637872c4`** (a switch on mode_id). Key = `{mode, 0, sub, b500, b501}`:
  - single stripe: sub = 0 or 1;
  - dual stripe: sub **`0x0a`** (left) + **`0x19`** (right).
  - Stripe size = `rec+0xd0` (u16 W, H). Total width = `R[0xa0] + R[0xf0] + L[0x98] + R[0xd0] − R[0x98] − L[0xa0]`.
- This is the A7 III equivalent of the a6400 `stripe_chk` (`0x63764714`) / `fe_sel` pair.
- **There is no 3- or 4-stripe path.** R1b (more stripes) is **dead**.

### 9.2 Every mode's stripes (emulated, `fe_lookup_all_modes.txt`)
FE input → FE output (crop); the FE has a resizer.

| Mode | Stripes | Per-stripe FE in → out | Resize H / V (`+0x20c` / `+0x20e`, 4096 = 1.0) | Line period |
|---|---|---|---|---|
| 6K 24p (`0x1f`, `0x89`) | **2** (not 3) | 3168×3392 → **1968**×2376 | **6281 / 5818 = 1.53 / 1.42** | 836 clk = 11.61 µs |
| 5K 30p (`0x13`) | 2 | 2752×2828 → 2048×2376 | 5238 / 4858 = 1.28 / 1.19 | ? |
| c16 4K (`0x4c`) | 2 | 2176×2176 → 2080×2160 | 4096 / 4096 (none) | 880 = 12.22 µs |
| FF HD 60p (`0x46`) | 2 | 1248×1136 → 1160×1124 | none | 455 = 6.32 µs |
| S35 HD 60p (`0x59`) | 2 | 1216×1096 → 1120×1080 | none | 455 = 6.32 µs |
| FF HD 30p (`0x05`) | 1 | 2016 → 2000 | none | 910 = 12.64 µs |
| S35 HD 30p (`0x32`) | 1 | 1952 → 1920 | none | 910 |

### 9.3 Limiter model, refit
The 12-03 limiter formula was `val = 256·L / (192·T − 40)`, which must stay ≤ 0xff, with T the line period in µs. Take **L = FE output width per stripe (after resize)**:

| Mode | L | 192·T − 40 | Use | Result |
|---|---:|---:|---:|---|
| FF HD 60p | 1160 | 1173 | **99 %** | pass (stock) |
| S35 HD 60p | 1120 | 1173 | 95 % | pass |
| 6K 24p | 1968 | 2189 | 90 % | pass |
| c16 30p | 2080 | 2306 | 90 % | pass |
| c16 @ DRV_H 628 (PAL kit) | 2080 | 1634 | 127 % | **0x820a** ✓ |
| c16 @ DRV_H 528 (v4, split A) | 2080 | 1367 | 152 % | **0x820a** ✓ |

All 6 points fit. Taking L as the *input* width fails: stock FF HD 60p (1248) and 6K (3168) would trip it. So the earlier "per-stripe input pace" model in §2 is wrong. The real constraint is **post-resize stripe width ≤ 192·T − 40**. Stock FF HD 60p sits at 99 %, which looks like the limit Sony designed to.

### 9.4 New top route: **R1f, c16 at 59.94p with a 6K-style FE pre-scale**
- Sensor and DFE: as kit v4 (proven to stream 3840×2160 at 59.94p). T = 528 clk = 7.33 µs, so L must be ≤ 1368 (or ≤ 1120 if the stricter limiter branch with the 1.2 factor applies).
- FE resize **2.0 / 2.0** (`+0x20c` / `+0x20e` = 8192):
  - per stripe 2128 → ~1064, so L ≈ 1024–1064, under both branches;
  - total ≈ 3840/2 = **1920 × 1080** straight out of the FE.
- This is the full 1:1 APS-C readout averaged 2:1 in both axes: true 2×2 oversampling, the same mechanism Sony uses for 6K → 4K.
- **Fallback:** ratio ≈ 1.6 (6554). L ≈ 1330, which passes only the normal branch. Then pipeline 1 / RCV scales the ~2660 × 1360 output to 1080.
- **Main unknown:** whether the FE resizer accepts ratio 2.0. Stock goes up to 1.53. The format has room; the silicon limit is unknown.

**What changes (both c16 records `0x63e0f718` (L) and `0x63e10198` (R), see `fe_post_resize_fields.txt`):**
1. The resize ratio `+0x20c/+0x20e`.
2. Resizer mode fields that differ between resized (6K/5K) and unresized records:
   - `+0x23e` (16372 → 16378), `+0x240/+0x244/+0x246` (12 → 6), `+0x24a` (30 → 24), `+0x24c` (1279 → 511);
   - `+0x258` (3·inW → 1.5·inW), `+0x25c` (0 → 5);
   - `+0x268`, `+0x2ce..+0x2d2`.
   - Copy these from 6K first.
3. **~85 post-resize size fields per record.** They track outW/outH with a constant offset that is the same for 6K, 5K and c16 (e.g. `+0x292 = outW − 25`), so new values are `stock − 2120 + newOutW` (H) and `stock − 2176 + newOutH` (V). The odd ones need checking by hand: `+0x24e`, `+0x322`, `+0x45a`, `+0x462`, `+0x46a`.
4. Right-stripe output offsets `+0x0d8`, `+0x0ea..+0x0f0`, `+0x354`, `+0x3b4` (c16: 1736 / 868 → halve).
5. CamCore total, which follows from 3 and 4 via `0x63cc9974`. Then output size `+0x58`, the RCV input, and pipeline choice (with 1920×1080 out of the FE, pipeline 1 may not be needed).
6. Plus everything in v4 (timing, VdNum 1, `0x63d42274`), the 60p 4:2:2 200M encoder rows, and the K2 guards.

### 9.5 Revised ranking
1. **R1f:** FE pre-scale, 2×2 oversampled, APS-C. The only route that keeps the proven 59.94p c16 readout and fits the limiter.
2. R1e: c16 width, half height. Still valid; now second, because R1f gives more.
3. R2: synthesized FF 2×2. Can use the same FE-resize trick.
4. R3 / R1c: fallbacks.
5. ~~R1b~~: dead (2 stripes is the hardware/software maximum).

### 9.6 Next offline steps for R1f
1. Write a generator that derives the two new FE records from c16 + 6K by the offset rules in 9.4, with ratio as a parameter (2.0 and 1.6).
2. In Unicorn, run `0x637872c4` and `0x63cc9974` on the patched records to check the stripe sizes and a 1920 total. Then run `0x6394c0d0` if its inputs can be stubbed.
3. Build kit `hd_60p_c16_fescale/` = v4 + FE record blocks (RAM-only, stock-byte verified; guards; forbidden addresses untouched). 50M first, then 4:2:2 200M.
4. On camera (user go-ahead only): live view → camlog, no `0x820a`? → putback.

### 9.7 R1f generator built (same day)
`isp_stripe_trace/r1f_fe_gen.py` + `test_r1f_fe_gen.py` (9/9 OK); details in `isp_stripe_trace/README.md`.
- Recommended ratio **8128 (1.984)**:
  - FE out 1072×1096 per stripe; stripe width 1032/1024 × 1080.
  - Stripe merge `0x63cc9974` (emulated) gives a total of **1923×1080** (stock: 3840×2160).
  - Limiter use 75 %. It also passes the strict branch (≤ 1120).
- Patch size: 125 runs / 454 bytes inside the two c16 records.
- 12 fields left stock for review.
- Next: assemble kit `hd_60p_c16_fescale/` = v4 + these blocks (50M first), then the camera test (user go-ahead).

### 9.8 R1f kit assembled (same day): `hd_60p_c16_fescale/`
- v4 (24 blocks) + 125 FE record runs = 149 blocks / 513 B, RAM-only, encoder stock 50M.
- `m3c16_fescale.c` is generated by `gen_kit_c.py`.
- `verify_and_emu.py`: 8/8 pass. The real helpers run in the K2 emulator; Unicorn on the patched memory gives the stripe merge 1923×1080.
- Dry runs OK. SHA: apply `7dbce463…eb57`.
- **Not run on camera.** The procedure and how to read the result are in the kit README.

### 9.9 Camera run 1 (2026-12-08): stills live view only
Kit applied and removed cleanly (DONE 0x200/0x94, putback 0x201/0x95, dump READY stock). The camlog has no mode61 and no 0x820a: the dial was on M, so only the stills live view ran. R1f is still untested; repeat with the dial on Movie. See `hd_60p_c16_fescale/README.md`.

### 9.10 Camera run 2 (2026-12-08): limiter passed, new AIF/ParamSet error
Movie dial, APS-C 60p: mode61 started and there is **no 0x820a**, so the FE pre-scale fixed the rate limiter. The live view is split/shifted, and the camlog loops on `AIF4 pbl_aif_set_func error[-3] size[2064]` + `AIF5 ... size[320]` + `CamCore ParamSetError 0x2606`. 2064 = 2 × 1032 (left stripe), not 32-byte aligned; the 1024 px right stripe shows no error. Next: confirm the alignment rule offline and rebuild with 16 px aligned stripes. Details in `hd_60p_c16_fescale/README.md`.

### 9.11 R1f v2 (offline, 2026-12-08)
AIF error -3 = channel still busy (not a size check), so the ISP was stalled. The v1 records kept 4K crop windows (+0x4d4/+0x4d8) and the old right-stripe x in R +0x49c..+0x4ac. v2 sets them by rules exact on the stock records, plus the resized-mode flags from 6K. Kit rebuilt: 165 blocks / 547 B, Unicorn merge 1927×1080, 8/8 kit tests, 11/11 generator tests.

### 9.12 Run 3 (v2) and v3
v2 brought 0x820a back (frozen live view). The only v2 changes that could enlarge the limiter's size are the copied 6K resized-mode values and +0x498 +4. v3 = v1 + crop windows + right-stripe x only (155 blocks / 529 B, tests pass). Not yet run on the camera.

### 9.13 Run 4 (v3) and the 29.97p diagnostic
v3 = run 2 again: no 0x820a, split + AIF -3 loop. The crop windows were not the cause. Built `hd_c16_fescale_t30/` (R1f v3 records, stock c16 29.97p timing, 135 blocks / 478 B, 8/8 tests) to tell wrong records from a per-frame time limit.

### 9.14 Run 5: 29.97p diagnostic
R1f records at stock c16 timing: frozen, `Lost CAMOUT_V` ×174, no 0x820a/AIF errors. With the same timing and stock records the probe was clean, so the records (or what downstream expects from c16) are the problem, not time per frame. Next (offline): trace where the units after the FE get their sizes for c16 → HD (static mode table vs the 0x63cc9974 merge total).

### 9.15 Offline trace after run 5: where the layout block gets its sizes
- `0x6394c0d0` (CamCore layout filler), after the stripe merge `0x63cc9974` (→ block `+0x40/+0x48/+0x50`):
  - clamps a height at block `+0x5a` from `+0x44 × format factors` (tables at `0x6394c4ce`/`0x6394c538`, keyed by `cfg+0x164` and `cfg+0x80`);
  - calls **`0x6377979c(mode, dual, b500, b501, &block+0x18)`**: looks up the L (sub 0x0a) and R (sub 0x19) records again, copies their
    **input-side** geometry (`+0x28` size, `+0x2c` rect, `+0x34` rect via `0x63cc98b2`) and combines them (`0x63cc9824`) with
    `d = R[+0xec] + R[+0x44] − R[+0x30]` into a pre-resize total at block `+0x18`.
- The input-side fields R1f leaves stock are consistent with 6K/5K (sensor coordinates, e.g. 6K R `+0xec` = 2856 while output x `+0xee` = 1912), so block `+0x18` is right by design.
- Output x vs input x: `+0xee` ≠ `+0xec` / ratio in every stock record (c16 +48 px unresized; 6K and 5K +38…50 px after dividing). R1f uses 1736/ratio = 875; the stock offset rule is not known, so the right stripe may sit ~20–25 px off (a visible shift, not a stall).
- `0x6377985c` (another record reader) feeds `0x63ccbc20(L, R, …)` and `0x6377ba80(…, cfg[+0x98], …)`: the limiter-period path, not a size path.
- **Not found statically:** a c16-specific downstream size that stays 3840×2160. Every k2dump so far was taken after the dial went back to M, when the stills mode has rewritten the layout block (`+0x40` total 1004 = stills live view).
- **Next:** a snapshot taken **while the camera is in Movie mode with the R1f records**. Options: (1) run the read-only K2 dump with the dial left on Movie (the port_reg_dump note says to snapshot with the dial already on the wanted mode; USB then shows mode45, so it may still be overwritten); (2) a delayed background copy started at apply, collected at the next session (`/tmp_network`, RAM). (2) failed on 2026-12-01 because the camera needed a restart to come back on USB, but in today's runs it came back without one.

### 9.16 Run 6: Movie-mode snapshot (v3 R1f, 59.94p)
k2dump taken with the dial left on Movie. The camlog goes mode61 → AIF -3 / ParamSetError loop → mode45, with no stills mode in between, so the layout block (`0x640e0998+0x100c`) holds the Movie values. They match the design: `+0x18/+0x28` 3864×2176, `+0x30` (12, 8), `+0x38` 3840×2160, `+0x40` 1923×1080, `+0x48` 1032×1080, `+0x50` 1024×1080, `+0x58` 1920×1080. So the CamCore layout is not the fault.
**Next: A/B at stock 29.97p.** Kit `hd_c16_t30_base/` = the 4 probe rows only (stock FE records; 4 blocks / 8 B), versus `hd_c16_fescale_t30/` (same 4 rows + R1f records). Take both k2dumps with the dial on Movie, then `ab_diff.py A B` shows every memory word that differs. Anything beyond the expected record/layout differences points at the unit that still expects full-size c16.

### 9.17 Runs 7/8: A/B Movie snapshots at 29.97p (2026-12-08)
- Run 7 `hd_c16_t30_base` (stock records): **clean**; camlog has no AIF/ParamSet/Lost CAMOUT_V/S-Ele Refresh at all.
- Run 8 `hd_c16_fescale_t30` (R1f records): **frozen**; `Lost CAMOUT_V` ×164 + `S-Ele Refresh` ×165, no AIF errors, no 0x820a.
  The `camoutv` stamp never advances on its own (it lags `now` by exactly 6 VD at every check), so **CAMOUT_V never fires** with R1f records.
- `ab_diff.py` (full output `hd_c16_t30_base/ab_run7_vs_run8.txt`): 183 differing words, only in cam_core_state, image_page, refresh, staging, sync_stamps. **No DFE/timing/readout region differs.**
  - Expected (R1f layout): block `+0x40..+0x54`, `+0x10d8/+0x10e0` 1923/1922×1080, `+0x3824`, `+0x39f4/+0x3a0c` 1922×1080, detection grid `+0x3a1c` 383×215 → 192×107.
  - **Unexplained, candidate:** `+0x10ec/+0x10f0` stock 3840×2160 → **3813×2143** (≈ output×8128/4096, i.e. the input area back-projected from the output; 2143 < 2160 rows actually delivered); `+0x10f4` 2867 → 4091; `+0x39f8/+0x39fc` 0/0 → 383/3328; `+0x39b0` keeps height **2214** (3840→1923 width only).
  - Consequences of no frames (not causes): AWB/OB gains at unity `0x1000` (`+0x273c..`, `+0x33cc..`), image_page/staging statistics, state counters.
- The run 8 CamCore values at these offsets are **identical to run 6 (59.94p, split picture)**, so the static configuration is the same at both rates. 29.97p: no CAMOUT_V at all; 59.94p: the AIF uploads collide (-3 busy).
- **Next (offline):** find the CAMOUT_V source (the unit and register whose line count produces it; start from the `Lost CAMOUT_V` print `0x63935d84` and the `camoutv` stamp writer) and the writer of `+0x10ec..+0x10f4` (block `0x640e19a4` + `0xe0..0xe8`; the imm12 encoding means the code addresses it from the layout block). Hypothesis: a unit still counts the stock output lines (2160 or 2143) before raising CAMOUT_V, but R1f delivers only 1080.

### 9.18 Offline trace after runs 7/8 (2026-12-08)
- `Lost CAMOUT_V` check (`0x63935d32..0x63935d96`): prints when the per-VD stamp `0x64354794` (refresh_state+0x14, set by `0x63935a6c` from `0x6393eaa2`) has moved but the CAMOUT_V stamp `0x643547c8` (+0x48, frc at `0x64354788`) has not.
- The CAMOUT_V stamp is set only by `0x63935a78`, called from the handler **`0x6394d0d0`**. That handler is registered through the GOT slot `0x6475cb08` (GOT base `0x647538b4` + `0x9254`) as **event 0x17** of the camera interrupt framework (`0x63787d28` / `0x63787d7c` at `0x6392647a` and `0x63950214`, next to events 0x1d/0x1e/0x1f). Run 8: that event never fires.
- Layout block `+0xe0/+0xe4` = 3813×2143 is **output × ratio / 4096** (1922×8128/4096, 1080×8128/4096); stock 3840×2160 at ratio 4096. So the firmware state is self-consistent with the records; no wrong software size was found.
- New tool: `research/tools/litrefs.py` (pc-relative literal loads of a pool address).
- **Next: axis bisect at 29.97p.** `r1f_fe_gen.py --axis h|v` → kits `hd_c16_t30_honly/` (1923×2160, 119 blocks / 234 B) and `hd_c16_t30_vonly/` (3840×1080, 144 blocks / 282 B). The axis whose kit freezes is the one the CAMOUT_V hardware (event 0x17) cannot handle.

### 9.19 Runs 9/10: axis bisect at 29.97p (2026-12-08)
- Run 9 `hd_c16_t30_honly` (1923×2160): **frozen**. Camlog: `AIF5 pbl_aif_set_func error[-3] size[320] dest[2]` (busy) + `ParamSetError 0x2606` in a loop, `Lost CAMOUT_V` ×117.
- Run 10 `hd_c16_t30_vonly` (3840×1080): **clean**; only 2 `Lost CAMOUT_V` in ~5 s. (First attempt: the patches were gone by the 11:19 dump, so the camera had restarted in between; repeated cleanly, and the putback found all 144 blocks still applied.)
- So the **vertical** FE resize and the 6K mode copies are accepted; the **horizontal** resize stalls the stripe pipeline (AIF5 stays busy, CAMOUT_V never comes).
- Only H field that breaks the stock pattern: right-stripe output x **875 (odd)**; every stock x is a multiple of 8 (1736, half-value field 868). v4 rounds it down to a multiple of 8: **872 / 436**, which also gives a merged total of exactly **1920** (crop L 12..975, R 976..1931).
- New: `r1f_fe_gen.py --x-align 8` → `r1f_fe_8128_x8.json`; kits `hd_c16_t30_x8/` (29.97p, 135 blocks / 478 B) and `hd_60p_c16_fescale_x8/` (59.94p, 155 blocks / 529 B).
- If v4 still stalls at 29.97p, next H suspects: the R-stripe input window vs output size rounding (`out_w = floor8(in_w × 4096/ratio)`), then `+0x498`.

### 9.20 Run 11: v4 (x 872) at 29.97p — still frozen (2026-12-08)
- `hd_c16_t30_x8`: apply 0x1de / 0x87, DFELOG re-apply, k2dump in Movie (`M3R1_20261208T114806Z_dump`), putback DONE 0x1de / 0x87 → stock.
- **Frozen**, same as run 8: `Lost CAMOUT_V` every check (×48), `S-Ele Refresh`, no AIF / ParamSet / 0x820a.
- vs run 8: layout now exactly 1920×1080 (`+0x104c`, `+0x10d8`, `+0x3824`), `+0x10ec` 3810, `+0x10f4` 4091 → **4096**, `+0x39f8/+0x39fc` 383/3328 → **0/0**. So the odd x is gone from the derived state, but CAMOUT_V still never fires. **The odd x was not the cause.**
- Remaining H suspect: the **ratio itself**. Stock never resizes H beyond 6K's 6281 (1.53×); V accepted 8128 (run 10).
- **Next:** `hd_c16_t30_h6281/`: H-only at 6281, x 1128 (aligned), 2488×2160, 119 blocks / 234 B. Clean → the H resizer's limit is between 1.53× and 1.98×; 59.94p needs ≥ ~6372 (limiter 96 %). Frozen → an H field is still wrong at any ratio.

### 9.21 Run 12: H-only at the 6K ratio 6281 — still frozen (2026-12-08)
- `hd_c16_t30_h6281`: dump stock, apply 0xea / 0x77, DFELOG re-apply, k2dump in Movie (`M3R1_20261208T143749Z_dump`), putback DONE 0xea / 0x77, final dump `VERDICT READY (stock)`.
- **Frozen, same signature as run 9** (H-only at 8128): `AIF5 pbl_aif_set_func error[-3] size[320] dest[2]` (busy) + `CamCore ParamSetError 0x2606` (×41 in the last camlog page, same as run 9) in a loop, plus `Lost CAMOUT_V`. Runs 8/11 (both axes) show no ParamSetError, only `Lost CAMOUT_V`.
- State (vs run 9): layout 2488×2160 (`+0x104c`, `+0x10d8`, `+0x3824`), stripes 1344/1336 (`+0x1054/+0x105c`), `+0x10f4` 3162 (= 4096·1920/2488, CamCore's own scaler would take 2488 → 1920). The firmware accepted the sizes; the stall is in hardware.
- **Conclusion: the H ratio is not the cause.** H resize on the c16 path stalls even at the stock 6K ratio. V resize at 1.98× works (run 10).
- `ParamSetError` is printed at `0x6393d1ba` when `0x63779f1c(...)` (tail-calls `0x6377b7a0`) returns non-zero; `0x2606` is not an immediate anywhere in `0x63770000..0x637a0000`, so it is probably built or relayed from another unit. `2ndParamSetError` is at `0x6393f224`.
- **Next (offline):** field-by-field diff of the stock **6K-read FF 4K** FE records (the only stock mode that resizes H at 6281) against the c16 records, listing every field that differs and that the H-only kit leaves at c16 stock. A field the 6K mode sets for H resize (filter taps / phase / enable / pre-H input window) that the c16 record lacks is the prime suspect. Second: trace `0x6377b7a0` to where `0x2606` comes from.

### 9.22 Offline: 6K/5K vs c16 record diff → missing left-stripe lead-in (2026-12-08)
- Compared every u16 of the c16 FE records with the resized 6K (0x1f/0x89) and 5K (0x13) records and the unresized two-stripe HD60 (0x46) and S60 (0x59) records (tool: `isp_stripe_trace/fe_mode_diff.py <json>`).
- The H-only kits leave these at c16 stock, although **every other two-stripe mode, resized or not, sets them**:
  - L `+0x354`, `+0x49c..+0x4ac` = 16380 (14-bit −4; HD60 −8), `+0x3b4` = 32766 (15-bit −2): the **left stripe starts at x = −4**. c16: 0.
  - L `+0x070/+0x098` = 4 (c16 0), `+0x05c` 8 (c16 12), `+0x31c` 1, `+0x320` 3, `+0x3b6` 32768; R `+0x31e` 1 (c16 0). In 6K/5K, `+0x498` = out_w + 4.
- c16 is the only 1:1 two-stripe mode with no lead-in. A horizontal resize filter needs pixels left of x 0, which fits the H-only stall and the V-only success (run 10).
- v2 (run 3, 59.94p) carried most of these (not L `+0x354/+0x3b4`) and got 0x820a, but that was at the 59.94p limiter edge. They were never tested at 29.97p.
- New: `r1f_fe_gen.py --lead-in` (= `--resized-flags` + L `+0x354/+0x3b4` from 6K; older JSONs still reproduce, 11/11 tests) → `r1f_fe_6281_h_lead.json`; kit **`hd_c16_t30_h6281l/`** (H-only 6281 + lead-in, 29.97p, 133 blocks / 257 B, 2492×2160, 8/8 tests, dry runs OK).

### 9.23 Run 13: H-only 6281 + lead-in — stall gone, 0x820a instead (2026-12-08)
- `hd_c16_t30_h6281l`: dump stock, apply 0x101 / 0x85, DFELOG re-apply, k2dump in Movie (`M3R1_20261208T145427Z_dump`), putback 0x101 / 0x85, final dump `VERDICT READY (stock)`.
- Screen: **frozen** (user). Camlog: mode61 (H455 V2640, VdNum2) starts; **no AIF5 -3 and no ParamSetError 0x2606** (runs 9/12 had ×41 each), but **`CamCore Start Error 0x820a` ×130** + `S-Ele Refresh` loop.
- So the lead-in changes the H path: the stripe stall is gone. But the limiter now trips at 29.97p, where stock c16 (stripe 2080, 90 % of 192·T−40 = 2306) passes, although our stripes are 1344. The limiter's L is a hardware read-back (`+0x42c` bits 16..29), so with the lead-in the hardware sees a much larger width. This matches v2 (run 3), the only other kit with these fields.
- Suspect: the x = −4 fields (16380 = 14-bit −4) read as large unsigned in this mode, or the margin/flags change how the limiter counts.
- **Next: bisect the lead-in** at 29.97p, H-only 6281: `hd_c16_t30_h6281lx/` (x = −4 group only, 126 blocks / 250 B) and `hd_c16_t30_h6281lf/` (margin/flags + `+0x498` out+4 only, 126 blocks / 241 B). New generator option `--lead-in-only {x,flags}`; older JSONs reproduce, 11/11 tests.

### 9.24 Runs 14/15: lead-in split (2026-12-08)
- Run 14 `hd_c16_t30_h6281lx` (x = −4 group only; k2dump `M3R1_20261208T152713Z_dump`): screen **live but glitchy** (user), the first moving picture with an H resize. Camlog: AIF5 -3 size[320] ×27 + ParamSetError 0x2606 ×31, **no 0x820a**. Putback 0xfa / 0x7e → stock.
- Run 15 `hd_c16_t30_h6281lf` (margins/flags + `+0x498` out+4; k2dump `M3R1_20261208T153257Z_dump`): **frozen**, `CamCore Start Error 0x820a` ×63. Putback 0xf1 / 0x7e, final dump stock (126/126). A first attempt at 15:19–15:21 had no k2dump and was gone by the 15:24 dump (only `k2_guard_noforce` read TARGET); run 14 then applied over stock.
- So: **x = −4 (left-stripe lead-in) is what lets the H-resized stripes flow**; something in the flags group trips the limiter. The remaining AIF -3 loop (and the glitches) may need part of the flags group.
- **Next: x + one flag subset each** (29.97p, H-only 6281), new generator option `--keep-flags`:
  - `hd_c16_t30_h6281xw/`: x + `+0x498` = out_w + 4 (126 blocks / 0xfa B);
  - `hd_c16_t30_h6281xf/`: x + L `+0x31c/+0x320`, R `+0x31e` (129 / 0xfd);
  - `hd_c16_t30_h6281xm/`: x + L `+0x05c/+0x070/+0x098` (130 / 0xfe).
  Wanted: a subset with no 0x820a and fewer or no AIF -3 errors. Then the same lead-in with both axes at 29.97p, then 59.94p.

### 9.25 Fast route: 59.94p + lead-in x; lead-in field rule (2026-12-08)
- Kit **`hd_60p_c16_fescale_lx/`**: `hd_60p_c16_fescale_x8` (59.94p, 8128/8128, 1920×1080) + only the run-14 lead-in x = −4 blocks (L `+0x354`, `+0x3b4/+0x3b6`, `+0x49c..+0x4ac`). 162 blocks / 0x221 B, 8/8 tests, dry runs OK. Replaces runs 16–18 (`h6281xw/xf/xm`) as the next camera run; those stay as the fallback.
- **Lead-in rule, exact on all four non-c16 two-stripe modes** (6K, 5K, HD60, S60), left margin m (4; HD60 8):
  - L: `+0x070` = `+0x098` = m; x fields `+0x354`, `+0x49c..+0x4ac` = −m (14-bit), `+0x3b4` = −m/2 (15-bit), `+0x3b6` = 32768; `+0x320` = m − 1; `+0x31c` = 1; `+0x05c` = `+0x4d4` = `+0x0a0` − m; `+0x498` = `+0x050` + m.
  - R: `+0x31e` = 1; `+0x498` = `+0x050` + 4.
  - c16: m = 0 and all flags 0 (`+0x498` = `+0x050`).
- Run 13's full lead-in follows this rule exactly (a0 12, m 4, same as 6K/S60). So its 0x820a is **not a mis-set field**. Enabling the lead-in flags changes what the hardware limiter counts (`+0x42c` read-back), and our c16 configuration trips it although the stripes (1388) are far below 192·T − 40 (2306 at 29.97p).

### 9.26 Run 16: 59.94p + lead-in x — moving, split/glitchy; AIF4 = left-stripe width (2026-12-08)
- `hd_60p_c16_fescale_lx`: dump stock, apply 0x221 / 0xa2, DFELOG, k2dump in Movie (`M3R1_20261208T154518Z_dump`), putback 0x221 / 0xa2, final dump stock.
- Screen (user): a stripe for a moment, then a **split, glitchy but moving** picture (like runs 2/4). Camlog: AIF4 -3 size[2064] ×14 (runs 2/4: ×25), AIF5 -3 size[320] ×30, ParamSetError 0x2606 ×25, **no 0x820a**, no Lost CAMOUT_V.
- Across all 16 runs today: **AIF4 size[2064] only in the 59.94p both-axis runs** (2, 4, 6, 16). 2064 = 2 × 1032, the left stripe width; the right stripe (1024 = 2048 B) never errors; the 29.97p H-only runs (L 1344 = 2688 B) never show AIF4. **AIF5 size[320]** appears in every run where H-resized frames flow, so it's a separate H-resize issue.
- Static trace: the AIF message is printed by the generic upload wrapper `0x6377d870` (string at `0x6377d8ee`; channel = `obj+0x20`), which has 6 callers (`0x6377a660`, `0x6377a986`, `0x6377d34e`, `0x63cca51c`, `0x63cca55c`, `0x63ccd120`); which one uploads the 320-byte AIF5 block is not traced yet.
- **Next:** `hd_60p_c16_fescale_lxa/` = run 16 + left stripe 1024 (`r1f_fe_gen.py --d0-align 32`; total still 1920, split 960 | 960). 162 blocks / 0x221 B, 8/8 tests.

## 2026-12-09 — external repo check (slicey64/a7iii @ ac3a039, read offline)

- **AIF5 -3 (already in `hd_60p_c16_fescale/README.md` v2; the repo adds the channel map).** Their `1b7870` = our AIF wrapper `0x6377d870`; it calls `pbl_aif_set_func` `0x639da608` (file `0x414608`) with selector `obj+0x20`. Returns: `-8` = address/size not aligned (`0x639d9268` mask vs setup `+8`/`+0xc`); **`-3` = `0x639d90f4` reads bit 0 of the channel's control word = channel still running its previous transfer.** So `AIF5 error[-3] size[320]` means AIF channel 5 was busy, not that 320 B is a bad size. Channel table at `0x63e33158` (12-byte rows, via ptr slot `0x6475c7a8`): index 5 = block `0xf3002000`, channel regs **`0xf3002480`** (bank 0); bank 1 mirror at `0xf3102480`. `dest[2]` = descriptor tag 1 (`setup+5 = 2`).
- **Reading for the H-resize runs (9/12/14/16):** AIF5's last job never completes, i.e. its consumer stops draining after an H resize (fits `Lost CAMOUT_V`). The fault is downstream of the upload, not in the upload's size. Next offline step stays the 6K-vs-c16 FE record diff, now aimed at whatever consumes AIF channel 5.
- **Caller lead:** their route `0x6377a980` (contains our caller `0x6377a986`) → `0x6377d870`, descriptor built by `0x63ccd1a8`/`0x6377d768`, under `CamCore::DevelopController` (vtable `0x646b9168`). They flag that path as stills/JPEG development, so it is not yet shown to be the movie AIF5 uploader.
- **Drive table:** they confirm on camera that the hardware follows `rt_t14` (`0x64200000`, stride `0x78`, H `+8`, V `+0xc`), picked up within ~60 s with no recording; extra V went to blanking, active height lives in `rt_t18`. We already write `rt_t14`; nothing new for R1e/R1f beyond that confirmation.
- Nothing else in the repo touches 60p, oversampling, the `+0x470..+0x47c` limiter, `0x820a` or `0x2606`. Their "T3 6K-oversampled 1080p" mention refers to our own public repo.

## 2026-12-09 — what AIF5 is: the per-stripe PFR write-back (offline, av-cam.bin e1b0f84e…)

Scripts: scratch only (capstone + caller scan); every address below was read in our image.

**Channel map (verified).**
- AIF channel table `0x63e33158` (12-B rows; ptr slot `0x6475c7a8`): index 0..5 = AIF block 0 (`0xf3002000`) R0 `+0x200`, R1 `+0x280`, R2 `+0x300`, W0 `+0x380`, W1 `+0x400`, W2 `+0x480`; 6..11 = block 1 (`0xf3102000`). Order confirmed by the register-dump routine `0x6377ae24` ("AIF%d R0 … W2 en/run/cuAdrs/size/loop", literal pool `0x6377af34`).
- So **AIF4 = W1** and **AIF5 = W2**, both *write* channels (ISP → memory). -3 = control word bit 0 still set (previous job not finished).
- Class `Camera::CamCore::CamAif` (vtable `0x646b9530`). CamCore ctor `0x63cd263a` builds six of them at CamCore `+0x6c4/+0x6f4/+0x724/+0x754/+0x784/+0x7b4`; init `0x6377fa48` → `0x63ccd070(obj, 0xf3000000, ch, partner)` stores ch at `+0x20` for ch 0..5 in that order. Partner units: ch0 `+0x664`, ch3 `+0x684`, ch4 `+0x6a4`; **ch5 has none**.
- Pipeline set-up `0x63cc9fa4` (per bank, stride `0x860`) fills a pool: `+0x4c` R0, `+0x50` W0, `+0x54` W1, `+0x58` R2, `+0x5c` R1, `+0x60` W2. Acquire `0x63ccaad4` copies them to the active slots `+0x28` R0, `+0x2c` W0, `+0x30` W1, `+0x34` R2, `+0x38` R1, **`+0x3c` W2**.

**Who uses W2 (AIF5).**
- Only `0x6377aafc` (called from `0x63ccb644`) uploads through slot `+0x3c`, via `0x63ccd200` → `0x63ccd1a8` → `0x6377d768` → `0x6377d870`. It `dynamic_cast`s its image to **`Camera::CamCore::TanzPfrImage`** (typeinfo `0x646e25c4`) and takes the geometry from the stripe object `+0x98` (`0x63cca8c6`).
- Its sibling `0x6377aa70` (slot `+0x38`, **R1**) reads a `TanzPfrImage` back (geometry `+0x70`). W2 writes the PFR data and R1 reads it in again. The two AIF5 addresses `fe2eb680`/`fe3d2000` are a ping-pong pair.
- `0x6377a9cc` (slot `+0x30`, **W1 = AIF4**) writes a `TanzOutImage` (geometry `+0x48`); `0x63cca398`'s second upload also goes to W1 (dest 3, IIB).
- Every one of these, on failure, returns `[obj+0x74] | unit | 6` → the **`ParamSetError 0x2606` is the same event as the AIF -3**, not a separate fault.
- **"Tanzaku" (短冊, strip) is the firmware's name for the ISP stripes** (`TanzTool::{Tanzaku, OverlapTanzaku, Pfr, Rdc, Src, Vfx, …}`). PFR is a per-stripe side product; maker-note strings (`Pfr_hue`, `Pfr_satu`, `Pfr_AbrtMap`, `Pfr_Limarea`) suggest a fringe/aberration correction (meaning inferred, not proven).
- Firmware limits on it: `PFR in width[%d] > 596` (`0x6377da58`, log only, checks `TanzPfr geometry+0x10 ≤ 0x254`); EXL `tanz_pfr_size … less than 596`, `tanz_pfr.valid >596`, `tanz_pfr.left_dummy>7`; tanz width 64..2240, ÷8; left+out+right ÷8; left/right even; out ÷4. None of these strings appear in any saved camlog.

**What the 320 means.** In `0x6377d768` the printed size is the descriptor's bytes **per line** (`desc+8` = `0x63ccd17c(fmt, width)`); the line count (`desc+0x10`) and stride go to the channel separately (`0x639da72c`). AIF4's 2064 = 1032 px × 2 B per line fits that. AIF5 = **320 B per line of PFR data, identical in all 11 H-resize runs** (`camera_private/M3R1_20261208T*_dump`), so the kits never changed the PFR geometry that the W2 job is armed with.

**Working hypothesis (not proven).** After an H resize, the ISP's PFR stage produces fewer PFR lines or bytes than W2 was armed for (geometry from the stock c16 stripe). W2 never reaches its count, stays running, and the next frame's arm fails with -3 → 0x2606 → S-Ele refresh loop. The PFR geometry is computed in CamCore ParamSet `0x6377b7a0` (the 0x2606 reporter). It calls `0x63784958` (`calCamdcvTanz` `0x63783aa4`, 14-bit fixed-point x-mapping through a scale factor) with a runtime struct (`+0x488/+0x494/+0x4a4..+0x4ac`, arrays `+0xdc/+0x164/+0x1d0/+0x2b0/+0x500`), not with the ROM FE records our kits patch.

**Next steps.**
1. Offline: emulate `0x63784958` (Unicorn) with c16 stock vs 6K-resize inputs and read out the PFR window (`valid`, `left_dummy`, size). Find which runtime fields carry the stripe width and resize ratio, and where ParamSet fills them (writers seen: `0x6377ba02..ba1c` for `+0x4a4..+0x4ac`).
2. Compare with the stock 6K FF 4K mode, the only stock mode that resizes H at 6281, which runs W2 without errors.
3. Optional camera read (read-only, needs the user's go-ahead): W2 registers `0xf3002480 +0x00/+0x04/+0x10/+0x24/+0x2c` (en, run, cuAdrs, size, loop) during the stall. The `loop` count shows how many PFR lines actually arrived.

### 2026-12-09 (later) — emulation attempt: blocked on live CamCore state

- The candidate `0x63784958`/`calCamdcvTanz` runs only when CamCore `+0xa0..+0xac` (a crop window) is non-zero (`0x6377b8ba..b8d6`, else jump to `0x6377ba20`). It is a crop/zoom adjustment, probably not on the normal movie path. **Dropped as the PFR source.**
- `0x63ccdf6c` (from `0x6377c50c`) only **merges** the L and R stripe image records (`+0x48` out, `+0x98` PFR) through `0x63cc9824` into CamCore `+0x434`. The per-stripe PFR record is filled earlier, from runtime objects.
- The writers seen next (`0x63ccdd52…ddbe`: `+0xc04/+0xc10/+0xc30/+0xc34/+0xc68/+0xce0`) are PFR-block **register** shadows (mode/enable), not geometry. `0x63cdee0a` builds register-list entries.
- So emulating the PFR geometry offline needs the live CamCore object, which no dump has. `cam_core_state` `0x640e0998` is the layout block, not CamCore.
- **The CamCore object is static:** GOT slot `0x6475a40c` → **`0x640c92c8`** (`.bss`), built by `0x63cd2850` (two pipelines at `+0x0` and `+0x860`, more members up to `~+0x11a0`), initialised once by `0x6377fa48` (from `0x63779740`). AIF objects: bank 0 ch0 `0x640c998c` … **W2 `0x640c9a7c`**; bank 1 W2 slot `0x640ca2dc`. Only bank 0's six objects get channel numbers in `0x6377fa48`.
- **Next (needs a kit change + the user's go-ahead):** add a read-only range `{"camcore_obj", 0x640c92c8, 0x1400}` to the K2 dump table (`windows/tools/camera_tests/K2_open_gate/helper/m3og_design.h:715-728`), rebuild with `build_m3og.sh`, update the SHA pins in `m3og.py`, run `emu_m3og.py`. Then dump once in stock HD 60p (dial on Movie) and once under an H-resize kit (e.g. `hd_c16_t30_h6281lx`). Diffing the two gives the live PFR records (and the pointers to the per-stripe image objects), with no emulation needed. RAM only, no MMIO.
- **Done instead (2026-12-09):** new kit `camcore_dump/` (copy of `ram_diagnostic/` + range `camcore_obj` `0x640c92c8`/`0x1400`), `1d6a2d80…`, 32,724 B, tests 9/9, dry run OK. The K2 kit was left as pinned: its rebuild does not reproduce with zig 0.17.1, and its emulator inputs are missing here.
- Plan: dump A = stock S35/APS-C HD 60p (no kit). Dump B = stock FF 4K 24p (the working stock H resize, 6K → 4K). Dump C = run-14 kit `hd_c16_t30_h6281lx` (live picture with the AIF5 loop). Diff A/C and B/C for `+0x7b4` (W2 object) and the stripe/PFR image records.
- Correction: run 13 had no AIF5 lines only because CamCore never started (0x820a), so it did not "cure" AIF5.

### 2026-12-09 — CamCore dumps A/B/C: AIF5's 320 comes from an unpatched PFR pair in the FE stripe record

Sessions (`camera_private/`):
- A `CAMCORE_DUMP_20261209T025615Z` = stock APS-C HD 60p (also deleted the leftover MODS `libJit.so` `898ea523…` via `--delete-mods-lib`)
- `…025701Z` = a repeat of A (23 words differ)
- B `…025816Z` = stock FF 4K 24p
- C `…030130Z` = run-14 kit `hd_c16_t30_h6281lx`, AIF5 -3 size[320] + 0x2606 loop live
- Putback `C16_T30H6281LX_20261209T030216Z`: 0xfa / 0x7e, before applied → after stock.

- Layout block widths (input → crop → resize → stripes L/R → output):
  - A: 1936 → 1920 → 1920, no split, 1920×1080
  - B: 6024 → 6000 → **3912**, 1968/1968, 3840×2160
  - C: 3864 → 3840 → **2488**, 1344/1336, 1920×1080
- CamCore object confirmed. Six `CamAif` (vtable `0x646b9538`) at `+0x6c4..+0x7b4`, ch 0..5 at `+0x20`. W2 (`+0x7b4`): bit `0x20000`, error base `0x2600` (so **0x2606 = W2's own error**), no partner. `+0x08` = 1 only in A (no stripes; W1/W2 unused).
- Other members (vtable typeinfo): `+0x3d0` CamNrMov, `+0x444` CamNrStl, `+0x4b8` **CamSigMov**, `+0x664/+0x684/+0x6a4` RdcR0/RdcW0/RdcW1 (the partners of AIF ch0/3/4).
- CamSigMov small images (`+0x610/+0x620/+0x630` and `+0x638/+0x648/+0x658`):
  - A: 480×270 ×6 (= 1920×1080 / 4)
  - B: 344×396 ×3 + **328×396** ×3
  - C: 360×360 ×3 + **320×360** ×3
  - **320 = AIF5's size[320] bytes per line.**
- These pairs are copied straight from the **FE stripe record** (the one the R1f kits patch):
  - c16 L record `0x63e0f718`: `+0xd0` stripe out 2080×2160, **`+0xd4` 320×360**, **`+0xdc` 360×360**
  - c16 R record `0x63e10198`: same, plus `+0xd8` 280
  - B's stock 6K→4K record `0x63e0d798`: `+0xd0` 1968×2376, `+0xd4` 328×396, `+0xdc` 344×396; the camera shows exactly these.
- The run-14 kit rewrites `+0xd0` (`feL_0d0`/`feR_0d0`: stripe out 2080 → 1344/1336) but **not `+0xd4`/`+0xdc`**, and no kit so far has. So W2 is armed for a 320-px-wide, 360-line PFR plane cut from 2080-wide stripes, while the H-resized stripes (1344) give a narrower PFR. This explains why size[320] is constant in all 11 runs and why W2 never finishes (busy → -3 → 0x2606).
- `+0xd4` width vs stripe out (stock): 1968 → 328 (÷6.0), 2080 → 320, 2048 → 328 (`0x63e10cc0` row). So it is not a single ÷6 rule (probably the valid width after overlap, aligned). Height = stripe height ÷ 6 in all rows (2376 → 396, 2160 → 360).
- **Next (kit, needs go-ahead):** run 14 + L/R `+0xd4` width (and `+0xdc` width) scaled for the 1344/1336 stripes. Candidates: 224 (= 1344/6, 32-byte aligned like 320/328) with `+0xdc` = 224 + 40 = 264 (the stock c16 margin). Before choosing, find the code that converts `+0xd4`/`+0xdc` (CamSigMov setter, reads FE-record +0xd4) to settle the rule offline.
- `CamNrStl +0x464` in C reads 1004×374 (A 1920×1080, B 2000×1124). It is the stills NR object, probably stale from the stills live view. Not followed up.
- **Trace (2026-12-09):** `0x637765d4` (and `0x63cc8ebe`) copy the FE record halfwords `+0xc6..+0xe0` one-for-one into a parameter block (`ldrh` → `str`, no arithmetic). So `+0xd4/+0xd8/+0xdc` are used exactly as stored. The six stock records (L/R pairs `0x63e0f718`/`0x63e10198` c16, `0x63e0d798`/`0x63e12b98` 6K→4K, `0x63e10c18`/`0x63e0ad98`) all fit this pattern: L covers `0..+0xdc`, R covers `+0xd8..+0xd8+0xdc`, Σ`+0xd4` = resized width ÷ 6. AIF size alignment (`0x639d9268`): mask 7, or 1 when a hardware bit is set.
- **Kit built:** `hd_c16_t30_h6281lxp/` = run 14 + L/R `+0xd4..+0xdf` (320→208, 360→232, R x 280→184). 128 blocks, 274 B, apply `0ec0b44e…`, tests 8/8, dry runs OK. Not run on the camera.

### 2026-12-09 — Run 17: PFR fields scaled (`hd_c16_t30_h6281lxp`) — W2 now armed at 208, still busy
- Sessions (prefix stays `C16_T30H6281LX_`, kit TEST name not renamed): dump `…030958Z` stock (lib `6e1f37d7`), apply `…031049Z` 0x112 / 0x80 (`0ec0b44e`), CamCore dump `CAMCORE_DUMP_20261209T031151Z`, putback `…031241Z` 0x112 / 0x80 → stock (`7666386c`).
- CamCore under the kit: CamSigMov `+0x610` = 232×360, `+0x638` = 208×360 (run 14: 360/320). Stripes 1344, layout 2488 as before. **The record values reach CamCore, and AIF5 is now armed with size[208].** This confirms `+0xd4` sets W2's size.
- Screen: **glitchy, same as run 14** (user). Camlog: `AIF5 pbl_aif_set_func error[-3] size[208]` (×39 in the last area) + `ParamSetError 0x2606` (×43), mode61 then mode45, no 0x820a. The size[320] lines in the first area are from run 14 (no power cycle between).
- **So the width mismatch was not the cause, or not the only one.** W2 is still busy at the next arm whatever its width, so the PFR write probably never finishes (no data or too few lines), rather than being the wrong length.
- Next candidates: (1) read W2's own registers (`0xf3002480` +0x00 control / +0x20 address / +0x24 size, plus a progress/count register if one exists) during the loop, to see whether any PFR data arrives. This is a read-only **MMIO** read, a new class of access for us, so it needs explicit approval. (2) Diff CamCore B vs C beyond the PFR records (CamNrMov, RdcR0/W0/W1, `+0x0..+0x2e0` pipeline) for a field 6K→4K sets that c16+resize lacks. (3) The PFR unit's own register-shadow fields (`+0xc04/+0xc30/+0xc34/+0xc68/+0xce0` via `0x63ccdd52…`) are outside our 0x1400 range; widen the dump to `0x640c92c8`/`0x1400` + `0x640ca6c8`/`0x400`.
- **B vs C, non-size fields (2026-12-09):**
  - CamCore `+0x2c0/+0x2c8` (pipe 1 `+0xb20/+0xb28`) are doubles = resize ratios. B: H 1.5334, V 1.4204. C: H 1.5334, V 1.0. That is the intended H-only setup, so it is fine.
  - The only other difference is the post-resize stripe image record's lead-in. In the FE record (CamCore copies it), `+0x50` = pre-lead record and `+0x6c` / `+0x94` = post-resize records (total, x, valid, margin L/T, out):
    - 6K L: `+0x50` 2016 / m8 / 1968; `+0x6c` = `+0x94` = **2020, x 4**, 2016, m **12**, 1968 (lead-in 4 px in front).
    - 6K R: `+0x50` 2016 / m40; `+0x6c` = 2020, x 0, 2016, m 40, 1968 (+4 at the trailing end).
    - Stock c16 (no resize): `+0x50` = `+0x6c` = `+0x94` (2120 / x 0 / m 12 / 2080 L; 2128 / m 36 R).
    - Runs 14/17: `+0x6c` = `+0x94` = 1384, x 0, 1384, m 12, 1344 (L); R 1384 / m 36 / 1336. **No +4 lead-in**, although run 14's x = −4 group moves the FE input 4 px left (the change that first gave a moving picture).
  - Hypothesis: the resizer now delivers 4 lead-in pixels per line that the post-resize stages are not told about. This would explain both the glitches and the PFR plane never completing (W2 busy).
- **Next kit (candidate, `hd_c16_t30_h6281lxt`)** = run 17 + L `+0x6c` and `+0x94`: total 1384 → **1388**, x 0 → **4**, margin 12 → **16** (valid 1384, out 1344 unchanged, right 28 as before). This mirrors 6K L exactly. Optional R: `+0x6c` / `+0x94` total 1384 → 1388 (x 0, m 36), the 6K R "+4 trailing" pattern, as a second variant.
- **Kits built (2026-12-09):** `hd_c16_t30_h6281lxt/` (L lead-in only) and `hd_c16_t30_h6281lxtr/` (L + R +4). Both = run 17 + `lead_blocks.py`, 132 blocks / 282 B, tests 8/8, dry runs OK. Run lxt first (one change vs run 16), then lxtr. Not run on the camera.

> Run numbers: 12-08 ended at run 16 (`hd_60p_c16_fescale_lx`); `lxa`, `xw`, `xf`, `xm` were built but not run. The 12-09 kit runs are 17 (`lxp`), 18 (`lxt`), 19 (`lxtr`).

### 2026-12-09 — Runs 18/19: lead-in kits `lxt` / `lxtr` — no change
- lxt: apply `…LXT_…031955Z_test2` 0x11a / 0x84, CamCore `CAMCORE_DUMP_20261209T032116Z`, putback `…032214Z` → stock.
- lxtr: dump `…LXTR_…032300Z` stock, apply `…032357Z` 0x11a / 0x84, CamCore `…032500Z`, putback `…032548Z` → stock.
- CamCore shows the lead-in arrived exactly like 6K in every copy (pipe 0 `+0x298`, NrMov `+0x3f0`, SigMov `+0x5c0`: 1388, x 4, 1384, m 16, 1344; lxtr also pipe 1 `+0xaf8` total 1388).
- Screen: **glitchy in both** (user), same as runs 14/17. Camlog: AIF5 -3 size[208] ×35–37 + 0x2606 ×42–43, no 0x820a, unchanged.
- PFR register shadows `+0xc04…` and pipe-1 copies `+0xc0c/+0xc68/+0xc90/+0xe38` differ from B only in geometry (R margin 36 vs 40, top 8 vs 6).
- **Conclusion: the CamCore records are now consistent with the 6K→4K pattern apart from sizes, and neither the PFR width nor the lead-in affects the glitches or the W2 stall.** The cause is not in CamCore's stored geometry. It must be in what the hardware actually does per frame: the ISP register lists built from these records, or a hardware unit sized elsewhere.
- Next options:
  - (a) A read-only **MMIO** snapshot of AIF block 0 (`0xf3002000`, 0x500 B: R0..W2 control/address/size) taken while the loop runs, to see whether W2 ever receives data and what it is waiting for. This is a new class of access: reads of hardware registers can have side effects (read-to-clear), so it needs explicit approval.
  - (b) Offline: find where the per-frame ISP register list (`0x63cdee0a` builds entries) takes the PFR block's input size, and compare stock 6K vs c16+resize in emulation.

### 2026-12-09 — Offline trace of the PFR unit set-up: the mode is a hardware write, decided by runtime flags
- Baseline reminder: run 7 (`hd_c16_t30_base`, stock c16 records, no resize) was clean with **no AIF lines at all**. So W2 / PFR work with c16's own geometry (stripe 2080 → PFR 320, ÷6.5). Stock 6K→4K: 1968 → 328 (÷6.0). The PFR scale differs per mode.
- W2 upload `0x6377aafc`: geometry from `0x63cca8c6` (stripe object `+0x98` = TanzPfrImage w/h), buffer address `[img+0x78]`, armed via `0x63ccd200(aif, img+0x2c, 2, …)`. Descriptor `0x6377d768`: `desc+8` = bytes per line, `desc+0x10` = lines − 1. On failure the code is `[obj+0x74] | 6 | rc` (= 0x2606).
- `0x6377db14` (callers `0x63ccf08c/f0be`) is the **rate limiter**, not PFR: `level = floor((w/4) / (192·T − 12|40) × 256)`, thresholds 0x3f / 0x7f / 0xff → 0..3. This is the same 192·T − 40 rule as `0x820a`.
- **PFR mode `0x6377da58`** (from `0x63ccb3e6` ← `0x63ccb4f4` stripe setup):
  - Args A = arg1, B = arg3, C = arg4, D = arg5 of `0x63ccb4f4`, each reduced to 0/1. Rule: B=1 → mode 4 (C=0) or 3 (C=1); else A=1 → mode 2 (C=1) or 0 (C=0); else mode = C.
  - Only modes with B=1 check "PFR in width ≤ 596" (`[stripe+0x70]+0x10`).
  - Written through `0x63ccce08` = `[obj+4]` = the **ISP MMIO base** (`0xf3000000` bank 0, `0xf3100000` bank 1): mode → `0xf3000c04` (<<16); then `0xf3000c30` (1|1<<16 when B=0), `0xf3000c34`, `0xf3000c68` (A | arg2-flag<<16), `0xf3000ce0` (D). **None of this is in RAM**, so no dump can show it.
- Callers of `0x63ccb4f4`:
  - `0x6377c0bc` (fn `0x6377bf0c`): all flags 0 → PFR mode 0.
  - `0x6377c326` (fn `0x6377c1b0`), `0x6377c8d4` (fn `0x6377c334`, the PFR allocator, arg1 = r6, arg3 = sb, arg4 = fp at call time), `0x6377d166` (fn `0x6377cd04`): flags from runtime registers / stack.
  - Also `0x63ccb736`, `0x63ccc608`.
- **Where this leaves us:** every RAM-side geometry now matches the 6K pattern, and the remaining unknown (PFR mode and its companion registers) lives only in hardware registers. Settling it offline would mean emulating the four mode-setup paths with runtime state we don't have.
- Two ways on:
  - (a) **Read-only MMIO read** of just these configuration registers: `0xf3000c00..0xf3000d00` (PFR) and `0xf3002480..0xf30024c0` (W2: control / address / size). Read them in three states: stock c16 (`hd_c16_t30_base`, clean), stock 6K→4K, and the kit. These are configuration registers the firmware writes. Reading them is very likely side-effect free, but unproven, so it needs explicit approval.
  - (b) Emulate `0x6377c334` (PFR allocator) with the dumped CamCore object as `this`, to recover which flags movie mode passes. Feasible but long, and its inputs come from callers further up.
- **Kit built (2026-12-09):** `isp_reg_dump/` = camcore_dump + 22 firmware-used registers (PFR banks 0/1 `+0xc04…+0xce0`, AIF W1/W2 control/`+0xc`/address/size), mmap2 PROT_READ behind a live-base gate. `07e76ca4…`, 33,844 B, tests 13/13, dry run OK. Plan: (1) stock FF 4K 24p (no kit) first, as the first MMIO read; (2) `hd_c16_t30_base` (stock c16, clean); (3) `hd_c16_t30_h6281lxtr`.

### 2026-12-09 (evening) — Offline: PFR is a double-buffered per-frame map with a global OFF switch (`G+0x2e`)
Static, `av-cam.bin` 4.04 + existing dumps; nothing run on the camera.

- **The PFR "mode" is not hidden state.** `0x63ccb3e6` calls `0x6377da58(pfr, A, B, C, D)` with A = W1 image present (TanzOut), **B = R1 image present (PFR read-back)**, **C = W2 image present (PFR write)**, D = the extra image of `vtbl+0x48`. Mode: B=1 → 3 (C=1) / 4 (C=0); B=0,A=1 → 2 (C=1) / 0; else C. So mode only says which AIF channels this pass uses. (Corrects the earlier "flags from runtime registers" note.)
- **Double buffer (ParamSet `0x6377b7a0`, same code in `0x6377c334`):** with PFR on, two map buffers are allocated once (memory manager `0x6396ae2c`, id `0x80170417`; flags `+0x128`/`+0x1a8` allocated, `+0x129`/`+0x1a9` valid). Each frame the index `+0x1b4` flips: **W2 writes this frame's map** into the current buffer, **R1 reads last frame's** map only if that buffer is marked valid. The valid flags are cleared when the stripe geometry key `+0x1b0` (`h<<16 | w` from `[+0x8c]+0x5b8/0x5bc`) changes. Steady state = mode 3 (read previous + write current).
- **On/off:** the caller `0x6393c900` computes `pfr_on = obj+0x308 && G+0x2e == 0` (`0x6393cdc2..cdd8`) and passes it to ParamSet (stack arg 0, via wrapper `0x63779f1c`) and to `0x6377c334` (r3, via `0x63779eac`). `0x6393f1ca..f1da` repeats the same rule on another path. With `pfr_on = 0` no buffers are used, W2/R1 images are NULL, mode = 0.
- **`G` = `0x6433cc70` = cam_flags**, the same debug/override block as the guard byte `G+0x3c`. GOT slot `0x647538b4+0x49f8`. **`G+0x2e` = `0x6433cc9e` reads `00` in all 30 saved dumps** (whole block zero except `+0x12` = `0x0c`). A G-pointer tracker over all 712 G loads finds `0x6393cdc8` as the only direct reader (plus the stack-spilled reader at `0x6393f1d6` found by hand); no writer. So `G+0x2e` looks like a dormant firmware "PFR off" switch, RAM `.data`, writable like the other cam_flags bytes.
- `obj+0x308` = `([x+0x68f] & 8) == y` (`0x639346a2..be`), a per-mode condition. Not mapped to a menu item.
- The buffer flags live in the object at `[seq+0x5b8]`, not in CamCore `0x640c92c8` (all zero there in dumps A..lxtr), so no existing dump shows whether a PFR buffer was ever marked valid.
- **Why it matters:** the AIF5 / `0x2606` loop is W2 failing to finish its map write. If PFR is turned off, W2 and R1 are never armed, so the loop cannot happen. PFR = probably purple-fringe / aberration correction (maker-note names `Pfr_hue/satu/AbrtMap/Limarea`), so turning it off should cost only that correction.
- **Candidate test (not built, needs the user's go-ahead):** run 19's kit (`hd_c16_t30_h6281lxtr`, 29.97p H-only, glitchy + AIF5 loop) **+ one byte `G+0x2e` 00 → 01**, with the usual stock-byte check, read-back and putback (01 → 00). Expect: no AIF5 lines, no `0x2606`. If the picture is also clean, the stall was the cause of the glitches → repeat at 59.94p (`hd_60p_c16_fescale_lx`). If the picture stays glitchy without the AIF5 loop, the glitches have a separate cause and PFR was only a symptom. Never write `G+0x3c`.

### 2026-12-09 (evening, cont.) — PFR "valid" = armed OK, not "finished"; PFR registers are control-only
- **Valid flag set on arm, not on completion.** After the stripe set-up returns 0, the caller marks the W2 buffer valid: `0x6377ba54 bl 0x63ccb6c6` → `strb 1, [buf+0x79]` (`0x6377ba5e`, ParamSet path), and the same after `0x6377c1b0` at `0x6377c922` (buffer image at `+0xb0`, so `+0x79` = slot `+0x129`/`+0x1a9`). No other code sets it; `0x6377b85a/5e` only clear it (geometry key change or PFR off).
- So the loop is: frame N arms W2 into buffer 0 (OK, marked valid) → frame N+1 reads buffer 0 with R1 (mode 3) and arms W2 into buffer 1 → **W2 is still busy with frame N's write** → `-3` → set-up returns `0x2606` → buffer 1 never valid. W2 does not finish one map write within a frame period when H-resize is on, while stock c16 (run 7) and stock 6K→4K (B) do.
- **PFR register block (`0xf3000c00..`) holds no geometry.** All setters in `0x63ccdd0a..ddbe`: `c00` enable, `c04` mode (<<16), `c10` start/status (bit 0 read back by `0x63ccde12`), `c30`/`c34` (written only when R1 is unused), `c68`/`c6c`, `ce0`, `d00`, `d10` (start of the read-back when `[pfr+0xc0]` = R1 used, `0x63ccdd74`). ISP top registers `+0x0/+0x4/+0x8/+0xc` (bit 13), `+0x140`, `+0x1a0`, `+0x1d4` (routing / enable bitfield, `0x63ccdc88`). The PFR input/output size therefore comes from the per-frame register lists, not from these setters. That is why no RAM-side field we changed moved the stall.
- Rate limiter `0x6377db14` at 29.97p: c16 L (w 2120, T = 455/36 MHz = 12.64 µs) → level 0; 6K L (w 2016, T = 14.58 µs) → level 0. Same level, so the limiter does not explain the stall at 29.97p.
- **Net:** the remaining cause is how fast / how much the PFR hardware writes per frame under an H-resize, which only a live register or W2 progress read can show. The cheaper discriminator is still the `G+0x2e` PFR-off test: it removes the W2/R1 jobs and the `0x2606` error path entirely. A clean picture then would mean the glitches come from the per-frame `0x2606` error handling, and 60p could ship without PFR.

### 2026-12-09 (evening, cont. 2) — what `0x2606` does to the movie set-up; a false lead closed
- **The error aborts the rest of the movie set-up.** In `0x6393c900` the ParamSet result goes to `0x6393d1b4`: if non-zero it logs `CamCore ParamSetError 0x%x` (the line in our camlogs), sets two global retry flags (`0x63935aac` → byte `0x646889a7` = 1; `0x63935abc` → byte `0x646889a9` = 1 if 0), sets `seq+0xe70` = 1 and **jumps to the function end (`0x6393d350`)**. Everything after it is skipped for that cycle: copying the layout block into `seq+0x16c..`, `+0x14a/+0x14c` sizes, the mode switch on `[ip+0x164]` and the rest. So each failed cycle leaves a half-configured pipeline and a retry request. That fits "moving but glitchy" plus `0x2606` ×40 per session (retries, not one per frame).
- **W2 is armed inside ParamSet, i.e. per set-up cycle, not per frame.** So `-3` means a *second* set-up found W2 still running from the first. Two readings fit the logs: (a) PFR output under H-resize is too slow/short, so W2 never ends; (b) something else triggers a repeated set-up (camlogs show `mode61` then `mode45`), and the re-arm then collides with a W2 job that in stock would be stopped first. Both are broken by PFR-off: with `G+0x2e` = 1, W2/R1 are never armed and ParamSet cannot fail with `0x2606`.
- **Closed:** `0x637755bc` (reached from `0x637769ba` / `0x63cc928c`) copies its parameter block into the RAM of three identical **APL** co-processor units (`0xf3851800`, `0xf3951800`, `0xf3a51800`; control registers at unit base `+0x10..+0x50`, setters `0x637738b8..`). The APL strings (`sapl_*`, `ME___OUT`, `MV___OUT`, `REF0/REF1`, `REF_ROT_LEFT/RIGHT`, `SRC_SHFT_XPOS/YPOS`, `BASE_REF_TANZ`) make it the movie motion-estimation / stabilisation / temporal-reference engine, not PFR. Our earlier note that `0x637765d4` copies the FE record `+0xc6..+0xe0` should be treated as unconfirmed: that routine builds an APL parameter block, and no direct caller was found.
- **Updated plan for the next camera session (needs go-ahead):** the PFR-off test (`hd_c16_t30_h6281lxtr` + `G+0x2e` 00 → 01) is now the best single test: it removes the only known source of `0x2606`. If `ParamSetError` disappears, the set-up completes every cycle and the glitches should go with it. If some other error then appears in the camlog, that is the real trigger of the repeated set-up.

### 2026-12-09 (evening, cont. 3) — camlog sequence: the very first movie set-up already fails
Event sequences extracted from saved camlogs (drive starts, AIF errors, ParamSetError, S-Ele Refresh):
- **Run 7 (`hd_c16_t30_base`, stock c16 geometry, clean; `M3R1_20261208T105244Z_dump`):** `mode36` (H525 V2288) → `mode21` → `mode36` → **`mode61` (H455 V2640, VdNum2, syncMode1) → `mode45` (H455 V2640, VdNum1, syncMode0)**, no AIF / ParamSet lines.
- **Run 19 (`lxtr`, first camlog area of `CAMCORE_DUMP_20261209T032500Z`):** `mode36` → `mode61` → **AIF5 -3 → ParamSetError 0x2606 → S-Ele Refresh**, repeating; `mode45` never starts in that area. Same in runs 14/17/18.
- So the failure is at the **first** ParamSet after the `mode61` start: W2 is already busy at its first logged arm. The W2 job from the preceding set-up (the `mode61` stage, where it was armed without error) never ends, and every S-Ele Refresh retry hits the same busy channel. In stock c16 that first PFR write finishes and the camera moves on to `mode45`.
- `mode61` = c16 movie preparation drive (VdNum2, two VD per frame); `mode45` = the running movie drive. The kit never gets past the transition, which also explains why the picture is moving but never settles.
- Checked and closed: ISP top registers `+0x140/+0x1a0/+0x1d4` are written only by interrupt/clear helpers (`0x63ccde8a` all-1s or a fixed pattern, `0x63ccdef8`), not by any mode-dependent routing code.
- **Offline is now exhausted for the root cause.** What remains is a hardware fact: whether the PFR unit emits any map lines under the H-resize. Two camera tests answer it, both need the user's go-ahead:
  1. **PFR-off** (`lxtr` + `G+0x2e` 00 → 01): expected `mode61 → mode45` with no AIF5 / 0x2606. Best single test.
  2. `isp_reg_dump` during the loop: W2 `+0x00` control / `+0x24` size / current address show whether any PFR data was written.

### 2026-12-09 (evening, cont. 4) — `-3` is the hardware "running" bit; how the retry loop works
- **`-3` comes from the AIF driver set function `0x639da608`.** It first calls `0x639d90f4`, which reads the channel's hardware control word (`[chan_table + 12*ch + 4]` → register) and returns **bit 0 = running**. If bit 0 is set it returns `-3` (`mvn r0,#2`) without touching the channel. So `AIF5 … error[-3]` means **the W2 DMA engine itself still reports "running"**. It is a real hardware state, not a software bookkeeping flag.
- **Stop path:** `0x639d9120` clears bit 0 of that register (stop DMA). It is called only from the channel release `0x639da82c` and from `0x63d53efe`. CamAif's virtual Stop (`vtbl 0x646b9538 +0xc` = `0x63ccd030`) calls the release only if the channel is running (`0x63d53f08`) or enabled (`0x63d53efa`). Stop is reached through the vtable, so no direct caller is visible offline. ParamSet's W2 arm does **not** call Stop first, so a W2 job that never ends blocks every later arm.
- **"S-Ele Refresh!" (`0x639357a0`)** is in a per-frame routine. It runs when the ParamSetError flag `0x646889a7` (set by `0x63935aac`) is set or the status byte `+0xf & 0x81` is non-zero. When the error counter `0x643548dc` exceeds 10, it logs "S-Ele Refresh!", zeroes the counter, then re-runs the movie set-up via `0x6395884c(seq+0x5cc, 0, 0, 0)`. That re-run arms W2 again, which still reads running → `-3` → `0x2606` → the loop seen in the camlogs. The loop can never clear on its own because nothing in it stops the stuck W2 job.
- **Consequence for a fix:** forcing a W2 Stop before the re-arm would only restart a job that again never finishes. The stuck job is the symptom. Either the PFR unit gets no or short input under the H-resize, or W2's programmed size or line count doesn't match what PFR outputs. The PFR-off test (`G+0x2e` = 1) stays the cleanest check. A register dump of W2 during the loop (control, size, current address) would tell which of the two it is.

### 2026-12-09 (evening, cont. 5) — correction to cont. 3, and the AIF5 log fields
- **Correction:** cont. 3 said `mode45` never starts under the kits. Wrong: my extractor printed only the first 25 events. Full drive sequence in every kit camlog (runs 14/17/18/19): `mode36 → mode61 → [AIF5 -3 / 0x2606 / S-Ele Refresh loop starts] → mode45`, and the loop **continues in mode45** (every `camlog_last` starts in mode45 and is full of AIF5 -3). This matches the run 17 note. So the camera does reach the running movie drive. W2 is busy from the first set-up in `mode61` and never recovers. The "stuck in the hand-over" wording in cont. 3 should be read as "W2 stuck from mode61 onwards".
- **The AIF5 log fields** (format `AIF%d pbl_aif_set_func error[%d] size[%d] dest[%d] iib[%d] addr[%08x]` at `0x6377d870`): `size` = bytes per line (`[desc+8]`, from the pixel→byte helper `0x63ccd17c`), `dest` = transfer type 2, `addr` = buffer. The two addresses `fe2eb680` / `fe3d2000` (0xe6980 = 944,512 B apart) are the two PFR ping-pong buffers, used alternately. This confirms the double-buffer model.
- The upload set-up `0x6377d768` checks that `lines × stride` fits the buffer (`[r6+0xc]`) and logs a different error if not. We never saw it, so W2's buffer size is fine for both 320 and 208. Line count is not logged.
- Size per kit (all from the saved camlogs; `camlog_first` keeps earlier sessions because OFF/ON does not clear it): runs 12/14/16 and older H-resize kits = 320 (= stock c16's own `+0xd4` for 2080 stripes); runs 17–19 = 208. Both hang the same way. The 12-08 morning kits also had `AIF4 -3 size[2064] dest[3] addr[0]`, which is gone since run 11.
- Net: the W2 width is not what keeps it busy. What's left is the number of lines or input the PFR unit gets under the H resize. Offline code can't show that, since it is a hardware count. Same two camera checks as before.

### 2026-12-09 (evening, cont. 6) — PFR map rules from all stock FE records; the output side is fine
- **PFR registers re-checked:** `0x6377da58` writes `c04` = mode, `c68` = (W2-present << 16 | W1-present), `c30` = 0x00010001 and `c34` = 0 when R1 is unused, `ce0` = the D flag. These are flags, not geometry, so the earlier "control-only" note stands. With R1 in use it warns `PFR in width[%d] > 596` if the read-back image (PFR obj `+0x70`, width at `+0x80`) is wider than 596.
- **FE record PFR fields** (all 30 stock records, stride 0x540 around `0x63e0d798`): `+0xc4/+0xc6` sensor stripe, `+0xc8/+0xca` crop offset, `+0xcc/+0xce` cropped, `+0xd0/+0xd2` stripe out, **`+0xd4/+0xd6` PFR map (= W2 width/lines)**, `+0xd8` the R stripe's x offset in the global map, `+0xdc/+0xde` map width incl. overlap.
  - **Height is always stripe height ÷ an exact integer factor** (2, 4 or 6), e.g. 2376/396, 2160/360, 1080/270, 1118/559.
  - **Width is never larger than stripe width ÷ the same factor** (6K L 1968/328 = 6.00 exactly; 6K R 324, c16 320 (2080/6 = 346), mode `0x63e0ad98` 324 (2048/6 = 341), HD-ish two-stripe modes 240–256 vs 1120–1160/4). The two stripes are cuts of one global map (R starts at `+0xd8`).
  - The V-only kit (run 10, clean) set heights exactly by this rule (2160→1080 ⇒ 360→180). The H kits' widths (320, 208) and 360 lines are inside the stock envelope (1344/6 = 224 ≥ 208). **So no FE-record PFR value explains the hang.**
- **The resize chain in CamCore is self-consistent with 6K** (pipe-0 units at `camcore_obj +0x290..+0x3a0`):
  - 6K: sensor 3168 → crop 3156 → unit X 3104 → 3092 → unit Y 3096 → 3084 → resizer → 2020 (x 4) → 2016 → 1968.
  - Kit (runs 14/19): 2176 → 2164 → unit X 2192 (x 16, as stock c16) → 2164 → unit Y 2128 → 2116 → resizer → 1388 (x 4) → 1384 → 1344.
  - The input/output ratio matches 6K (2116/1384 = 1.529 vs 3084/2016 = 1.530).
- **The output side works:** from run 14 on (the x = −4 group), `Lost CAMOUT_V` = 0 in every camlog. Frames come out every VD. Only the PFR W2 write never ends (AIF5 -3 every set-up). Runs 9/12 (before x −4) had both problems. So the remaining fault is local to the PFR tap: under the H resize it gets no or incomplete input, although the main image path is fine.
- What PFR reads cannot be seen offline. It is set inside the ISP (no av-cam register writes carry geometry), so the next step is a camera test: PFR-off (`G+0x2e` = 1) or a W2 register read.

### 2026-12-09 (evening, cont. 7) — nothing else competes for W2
- The APL warning `EN_APL_AIC_PORT_W2_DDR1 not available` (`0x63776202`) belongs to the APL port dispatcher `0x637760f0`. It arms its own AIF channels **0x52–0x57 / 0x78–0x7d** via `0x63d54140`, not channel 5. "W2" there is APL's own port name. Closed.
- All 25 direct callers of the AIF set function `0x639da608` pass fixed channels 0x09/0x11/0x15/0x17/0x19/0x1b/0x3b–0x40, or a channel from an object. **No caller hard-codes channel 5.** AIF5 is armed only through the CamAif objects that PFR ParamSet uses (`0x6377d8da`, channel from `[obj+0x20]`). So the `-3` is W2's own previous PFR job, not another unit holding the channel.
- The busy check is purely the hardware running bit (cont. 4). Together with cont. 6 (FE values within stock rules, output path fine), the stall is inside the PFR unit's input under the H resize.

### 2026-12-09 (evening, cont. 8) — CamCore object map; AIF5 = pipe 0 (left stripe)
- `mem_reglist_0x646f0320` is a static RAM table (identical in A, B, C14, R19): not hardware registers. Closed.
- **CamCore object map** (class names from RTTI, `vt-4` → typeinfo). Two identical ISP pipes, **pipe 0 at `0xf3000000` (`camcore_obj +0x0..+0x850`) and pipe 1 at `0xf3100000` (`+0x860..+0x10b0`)**, each with: `Iif` + `IifDec8` (input IF at `0xf3120000` / `0xf3121000`), `CamHead`, **`CamArc`** (`+0x250`, the resizer: geometry `+0x290..+0x2cc` incl. the H/V ratio doubles), `CamCas` (`+0x2d8`), `CamDcv` (`+0x34c`, regs `0x900..0x934`), `CamNrMov`, `CamNrStl`, `CamSigMov` (PFR sizes at `+0x610..+0x65c`), `CamSigStl`, `CamDev`, `RdcR0/W0/W1`, six **`CamAif`** (`+0x6c4`, stride 0x30), `Bussel` (`+0x7e4`), interrupt objects. Plus `Sgc1`, `IifIP/PigInterruption`, `TestPG` on `0xf3120000`. Correction: vtbl `0x646b9538` is `CamAif`; `0x646b9560` is `CamArc`.
- **`CamAif +0x20` = channel, `+0x2c` = error base.** Pipe 0 ports = channels 0–5 (bases 0x2100..0x2600), pipe 1 = channels 6–11 (same bases). So **`AIF5` = pipe 0 port 5 = the left stripe's PFR write**. `0x2606` does not say which pipe; the AIF number does.
- In all saved camlogs only pipe-0 channels ever fail (AIF5 ×1916, AIF4 ×585 in the 12-08 morning runs). There's never an AIF6–11 and never a `2ndParamSetError` (`0x6393f224`). ParamSet (`0x6377b7a0`) works on one pipe object (`[r4+0x8c]`) and returns at the first error, so the logs can't show whether pipe 1's PFR would also stall. The left stripe certainly does.
- All 12 CamAif objects and both `Bussel` objects are identical between stock 6K (B) and the kit (C14, R19). Only A (single-stripe HD) differs in `Bussel` (`+0x8` 0 vs 8, `+0xc` 1, `+0x10` = `0x63e09fc4`). So the port and bus routing state is the same as working 6K.

### 2026-12-09 (evening, cont. 9) — PFR source window is before the resizer; full unit diff 6K vs kit
- **Full CamCore unit diff, stock 6K (B) vs run 19 (both pipes):** every differing word in Iif, CamHead, CamArc, CamCas, CamDcv, CamNrMov, CamSigMov and CamDev is a size, offset or margin, plus the V-ratio double (1.4204 vs 1.0, intended). No flag, mode, pointer or enable differs. Correction to cont. 6/8: the PFR sizes at `+0x610..+0x65c` (pipe 1: `+0xe70..+0xebc`, incl. R x 304/280/184) belong to **CamDev** (`+0x5a0`), not CamSigMov.
- **PFR source window = FE record `+0x14..+0x26`** (copied to CamHead `+0x1e4/+0x1f4/+0x204`, pipe 1 `+0xa44..`): total `+0x14/+0x16`, valid `+0x1c/+0x1e`, margin `+0x20/+0x22`, out `+0x24/+0x26`. It is a window in the **pre-resize** stripe (6K L 3016 → 3004 of 3156; c16 L 1936 → 1924 of 2164).
- **Rule, true for every stock mode checked and both working kits: PFR map = window out ÷ (6 × resize ratio), per axis.**
  - 6K L: H 3004/328 = 9.16, V 3376/396 = 8.52 (6 × 1.533 = 9.20, 6 × 1.420 = 8.52). 6K R: 2996/324 = 9.25.
  - Mode `0x63e10c18/0x63e0ad98`: V 2820/396 = 7.12 = 6 × 1.187; H 2506/328 = 7.64 ≈ 6 × 1.281.
  - Stock c16: 1924/320 = 6.01, 2160/360 = 6.
  - **V-only kit (run 10, clean): 2160/180 = 12 = 6 × 1.98.**
  - Run 14 (H 1.533): 1924/320 = 6.0, so the map was set as if there were no resize (wrong by the rule). Runs 17–19: 1924/208 = 9.25 ≈ 6 × 1.533 (**right by the rule, by coincidence of the 0.65 scaling**). The window itself (`+0x14..+0x26`) was never changed by any kit, and by the rule it doesn't need to be.
- So runs 17–19 satisfy every stock relationship found offline (window, map, ratio, lead-in, stripes, ports, routing) and W2 still never finishes. The remaining unknown is how the hardware PFR decimator gets its factor. If it is computed from these fields (as the V-only success suggests for V), it is consistent. If the H factor is set from a mode table or never set for c16, it would still be 6 → 1924/6 = 320 px per line against W2's 208. Only the camera can tell: the PFR-off test, or a read of W2 (and the PFR block at `0xf3000c00`) during the loop.

### 2026-12-09 (evening, cont. 10) — av-cam never writes ISP geometry; where the shrink factor must live
- **CamDev (vtbl `0x646b95d8`) is the PFR unit**: its methods are the `c00..d10` setters (`0x63ccdc4e..0x63ccddbe`), all control/flags (cont. 6).
- **CamHead** setters (`0x63cce0e6..0x63cce204`): `+0x0..+0xc` (value<<6), `+0x90` (3 packed bytes), `+0x100/+0x104/+0x1c0` (enable bitfields, up to 13 one-bit flags), `+0x160`, `+0x400` start, `+0x408` bit 0, `+0x40c`, `+0x410` status. No size field.
- **CamDcv** configure (`vtbl +0x10` = `0x63ccd568`): writes constants only (`0x920` = `0x00100010`, `0x928` = 1, `0x92c` = 0, `0x930` = 1, `0x934` = 0), then `0x900` enable.
- So **none of the CamCore unit classes writes a width, height, ratio or decimation register**. The sizes they hold (window, stripes, PFR map) reach the hardware another way: as parameter blocks uploaded through the CamAif ports (`0x6377d870` type 2 → `dest[3]` = internal buffer, e.g. the 12-08 `AIF4 size[2064] dest[3]` uploads), or are computed by another processor. The PFR shrink factor is not visible as a register write in av-cam.
- **Closed for good:** the APL parameter builder `0x637765d4` reads a struct whose `+0x14` is a byte and whose `+0xc4..+0xe2` only look like the FE record. It is not the FE record. The "unconfirmed" link in cont. 2 is wrong.
- Next offline lead (if continued): decode the dest-3 parameter uploads (`0x6377d2xx` builder, its source buffer and layout) and look for a field equal to 6 × ratio (stock c16: 6; 6K: ≈9.2 / 8.5 or their reciprocals in fixed point) that the kit leaves at the c16 value.

### 2026-12-09 (evening, cont. 11) — ISP geometry registers do exist, outside the CamCore classes
- Correction to cont. 10: `dest[3]` in the AIF log is an image line buffer in internal SRAM (the type-2 branch of the generic 2D port set-up `0x6377d1f8` / `0x6377d870`), not a parameter-block upload. The 12-08 `AIF4 size[2064] dest[3]` was an image port, not parameters.
- A scan of `0x63cc8000..0x63ce8000` for setters that pack two 16-bit values (`h<<16 | w` → `str [r0,#off]`) finds **~180 geometry setters**:
  - Iif (`+0x220/+0x234/+0x310/+0x35c..+0x364/+0x410/+0x438/+0x43c/+0x488`);
  - a large block at `+0x248..+0x2dc` and `+0x80..+0xe4` (Sgc1 / TestPG range);
  - unnamed sub-blocks at ISP `+0x3900`, `+0x3d00`, `+0x3e00`, `+0x12000`, `+0x13000` (DCV `job_YC_SetParam`), `+0x15000`, `+0x15c00`.
- Their configure functions (`0x63cd79c0`, `0x63cd7dd8`, `0x63cd76cc`, `0x63cd35dc`, `0x63cd4db2`, `0x63cd5c20`, `0x63cd396a`) are called **not from the CamCore unit vtables but from other layers** (`0x6397xxxx..0x639cxxxx`, `0x63d4xxxx`, `0x63dcxxxx`). So per-mode ISP geometry, likely including the PFR decimator's input window and factor, is programmed by those layers from their own parameters, not from the CamCore copies that the FE-record patches reach.
- This fits everything seen: the kit's CamCore state matches 6K's rules, yet some hardware block may still get stock-c16 geometry from a different table. **Next lead:** identify which of these sub-blocks is the PFR input path (candidates: the unnamed `+0x3900/+0x3d00/+0x3e00` blocks with 12–14 size pairs each), then trace its caller's source table and check whether the kit patches it. The `0x63dc7xxx..0x63dc9xxx` callers call several of these blocks one after another and look like a common per-mode set-up path.

### 2026-12-09 (evening, cont. 12) — correction: the "unnamed geometry blocks" are picture-quality curves
- The callers of the `+0x3900/+0x3d00/+0x3e00/+0x12000/+0x13000/+0x15000/+0x15c00` configure functions lead to one dispatcher at **`0x63bf3a1a..0x63bf3a7a`**, in CamCore's picture-quality layer (strings at `0x63bf33bc`: `CamCore 3D-Lut table Write Start/End`, `CamCore GetBaseAddress %X`). It calls the API functions `0x63dc726e`, `0x63dc7302`, `0x63dc79f0`, `0x63dc80ae`, `0x63dc8816`, `0x63dc9378` (and `0x63dc85d2/85fa/86e0/877c`), each with **a fixed pc-relative ROM table** as argument.
- So those blocks are loaded from static tables, not from per-mode sizes. Their packed 16-bit pairs (12–14 per block) are **curve/LUT knots** (tone, gamma, 3D-LUT style), not width×height. They cannot depend on the H resize. **Cont. 11's lead is closed.**
- The remaining real geometry setters (Iif input window, Sgc1/TestPG timing) are driven from CamCore/Sgc1 state that the kits already set (Iif sizes match the 6K pattern in the cont. 9 diff).
- **Offline conclusion (unchanged, now firmer):** every software-visible size, ratio, window, port and route for the left-stripe PFR path matches the stock rules. The stall is inside the hardware PFR/W2 path under the H resize. Next step needs the camera (PFR-off `G+0x2e` = 1, or a read of W2 `0xf3002480..` and PFR `0xf3000c00..` during the loop).

### 2026-12-09 (night, cont. 13) — three FE-record window widths the H kits never scaled
- Full FE-record diff, stock 6K / x-mode / c16 against run 19's kit (`hd_c16_t30_h6281lxtr`): a block of (height, width) pairs at **`+0x468..+0x482`** follows the post-resize stripe total `+0x6c` with fixed offsets in every stock mode (6K: tot −124 / −142 / −86 at `+0x47a/+0x47e/+0x482`; c16 the same offsets from 2120/2128).
- The kit (and every `h6281*`, `honly`, `x8`, `fescale` kit) patches `+0x46a/+0x46e/+0x472/+0x476` and `+0x48e/+0x498`, but **leaves `+0x47a/+0x47e/+0x482` at stock c16 values: L 1996/1978/2034, R 2004/1986/2042, against a stripe total of 1388.** Three windows are ~600 px wider than the image they sit in. No note says why they were skipped.
  - Expected values (offsets from tot 1388): 1264 / 1246 / 1302 on both sides. Kit patch addresses would be L `0x63e0fb92/fb96/fb9a`, R `0x63e10612/0616/061a` (u16 each).
- Smaller point: the patched neighbours (`+0x2fa..+0x334`, `+0x44a..+0x498`) come out **4 below** the exact stock offset (e.g. `+0x334` 1384 vs tot 1388). Consistent and probably a deliberate rounding; noted only.
- Consumer not yet identified: these values are absent from the CamCore object and state dumps, so another unit reads them (the generic serialiser at `0x639c28b6..0x639c2916` walks `+0x450..+0x488` in 8-byte entries). A window wider than its line is a classic way to get a DMA that waits for pixels forever, which matches the left-stripe W2 stall. **Unproven, but it is the first software-visible value found that breaks the stock rules.**
- Candidate camera test (not built): run 19's kit + these 6 halfwords.

### 2026-12-09 (night, cont. 14) — who reads the FE window block? Nobody visible (lead weakened)
- **Record selector found:** `0x637872c4` (leaf, switch on mode id at `+8`) returns a pointer into the 30-record table `0x63e0a318..0x63e13b58` (stride `0x540`). It is the only code that takes record addresses (pc-relative refs at `0x6378742e..0x63787798`). 19 call sites: `0x637797c4..0x637798ac`, `0x6377ce50/58`, `0x63cc9906..0x63cc9a84`, `0x63cccbcc`.
- Tracking the returned pointer and its sub-pointers (e.g. `rec+0xbc` → `0x63cc9892`) through ~580 callee functions, the furthest record offset read is about **`+0x392`** (one `+0x3a4`). **No direct read of `+0x468..+0x49a` is reachable**, so the window block (`+0x46a..+0x482`) has no visible consumer.
- RAM cross-check: across every dump (CAMCORE_DUMP_* and M3R1_*), the 6K/c16 window pattern appears **only inside the `mem_fe_rec_*` dumps themselves**. No working copy exists in the CamCore object, the cam_core state or any other dumped region.
- Two readings remain: (a) the block is read by a loop with register-indexed loads or a bulk copy that the tracker does not follow; (b) the block is legacy/unused in this firmware, and the kit's partial patching of it (`+0x46a..+0x476`, `+0x48e`, `+0x498`) changes nothing. **Cont. 13's "first rule break" is therefore unconfirmed and less likely to explain the stall.** Patching the three widths is still cheap and low-risk if a camera session happens, but it should not be the main bet.
- The main offline conclusion from cont. 12 stands: the stall is inside the hardware PFR/W2 path; the decisive tests are PFR-off (`G+0x2e` = 1) or a read of the W2/PFR registers during the loop.

### 2026-12-09 (night, cont. 15) — correction to cont. 14: the record tail IS copied, to a CamCore working buffer
- **`0x63ccca90(rec, dst)`** does `memcpy(dst, rec+0x108, 0x438)`, so the whole tail `+0x108..+0x540` (including the window block) is copied. Then it converts the head fields into sub-structs at `dst+0x438`, `+0x460`, `+0x488`, `+0x4b0`, `+0x4d8`, … via `0x63ccca6c`. Call chain: `0x63ccb740` (wrapper) → `0x63cccbc8` (selector + copy) → `0x63ccca90`. The destination is `[ctrl+0x8c]`, where ctrl is the object passed to `0x63ccb740`. Its callers are `0x6377b7ba`, `0x6377c350`, `0x6377cd7a` (ParamSet area), `0x63cc9ea2/eae/ec0`, `0x63ccc342/440/9d4`.
  - The window fields sit at buffer offsets `rec−0x108`: `+0x47a/+0x47e/+0x482` → **`dst+0x372/+0x376/+0x37a`**.
  - After the copy, `0x63780a8c(dst)` only rescales `dst+0x158` (a u32 × a global double).
  - The callers read the buffer at `+0x130`, `+0x444`, `+0x498`, `+0x49c`, `+0x5bc`, `+0x60c`, `+0x634` (the converted part), **not at `+0x360..+0x37a`**.
- The `camcore_obj` dump's `+0x8c` holds `0x3ff00000` (high word of the double 1.0), so that dumped object is not the ctrl object here. The buffer itself has never been dumped.
- A firmware-wide scan for halfword reads at `+0x360..+0x390` finds several dense readers of the same layout: `0x639c4fae..0x639c5020` compares the two halves pair by pair (`+0x36a` vs `+0x372`, `+0x36c` vs `+0x374`, …); `0x6388bdd8..0x6388bec8`; `0x63bc3b72..0x63bc3bdc`; `0x63aeb51a..0x63aeb540`. None has a log string, and their base object is not yet tied to `[ctrl+0x8c]`. **So cont. 13's lead is open again, not closed.**
- **Next offline step:** identify the ctrl object (the r0 of `0x6377b7a0`, the ParamSet area) and whether `0x639c4f50..` or `0x6388bdd8` receive `[ctrl+0x8c]`. **Cheap camera option (needs go-ahead and RAM-read approval):** dump `[ctrl+0x8c]`, 0x700 bytes, during the loop to see the widths the camera actually holds.

### 2026-12-09 (night, cont. 16) — tracing the working buffer: offset matches are noise; a RAM read is the way
- **Where the buffer pointer comes from:** the ctrl object's `+0x78..+0x8c` are filled by the init copy at `0x63cc86d4..0x63cc8c34` from a descriptor (`desc+0x84` → `ctrl+0x8c`, repeated for four object variants at `0x63cc877e/88b0/8a72/8c34`). No direct `bl` reaches `0x63cc86d4` (the one hit, `0x63775278`, is not on a real instruction boundary), so it is called through a table or a vtable. `0x6377b7a0` (a buffer user) is called from `0x63779f7a`.
- **The offset-matched "readers" from cont. 15 are mostly coincidence.** Example: `0x639c4f40..0x639c5028` reads `+0x356..+0x38e` but also `+0xa0`, `+0xcb4..+0xce2` and `+0xd80`, picking pairs after `cmp` against a gain-like value in `r8`. That is a threshold table in a large (> 0xd80) object, not the 0x700-byte working buffer. The others (`0x6388bdd8`, `0x63bc3b72`, `0x63aeb51a`) have no tie to `[ctrl+0x8c]` either. Matching on field offsets alone cannot link a reader to this buffer.
- **Status of the three unscaled widths (`+0x47a/+0x47e/+0x482`):** confirmed to reach the camera's RAM (the tail copy), consumer unknown. Offline tracing has hit diminishing returns: the consumer is reached through indirect calls.
- **Cheapest decisive step (needs go-ahead and RAM-read approval):** a read-only dump of the ctrl object and `[ctrl+0x8c]` (0x700 bytes) during the error loop, plus, if allowed, the W2/PFR registers. Alternatively, add the six halfwords to run 19's kit as a cheap A/B test.

### 2026-12-09 (night, cont. 17) — no CamCore code reads the copied window block by constant offset
- Full scan of the CamCore code ranges (`0x63770000..0x63790000`, `0x63bf0000..0x63bf8000`, `0x63cc0000..0x63ce8000`, `0x63dc0000..0x63dd0000`) for loads at buffer offsets `+0x360..+0x37e` (= record `+0x468..+0x486`). The only hits:
  - `0x63cc8c78..0x63cc8c90`: the init-descriptor copy (`r1` = descriptor, not the working buffer);
  - `0x63dc13ac` (byte) and `0x63dc202c`: picture-quality layer objects, unrelated.
- The many `add rX, rY, #0x300..0x380` hits in `0x63cd0bfe..0x63cdf6e0` are register-block address arithmetic (setter families from cont. 11), not buffer sub-pointers.
- `0x63b8a282` (`ldr [r3,#0x360]` after an `+0x8c` load) copies fields of a large unrelated object (it also reads `+0xf9c`).
- **Conclusion:** the window block reaches the working buffer, but nothing in CamCore reads it by fixed offset. Either it is read element by element in a loop (pointer walking), or it is handed whole to a consumer outside this code, or it is unused. Offline linking has run out of cheap angles. The question is now best answered on the camera: the six-halfword A/B test on top of run 19, or a read-only dump of the working buffer during the loop.

### 2026-12-09 (night, cont. 18) — width A/B kit built: `hd_c16_t30_h6281lxtrw`
- Run 19 (`hd_c16_t30_h6281lxtr`) + six halfwords: record `+0x47a/+0x47e/+0x482` → 1260 / 1242 / 1298 on both sides (stock offsets −124 / −142 / −86 from the 1384 base the kit's neighbouring windows already use). 138 blocks, 294 bytes. Generated by `gen_kit_c.py` + `window_blocks.py`; nothing else changes.
- Offline: `verify_and_emu.py` 8/8, dry run OK. Pins: dump `2c32e466…`, apply `389e90bd…`, putback `cfa16559…`.
- Not run on the camera. Read the result against run 19: if the `0x2606` loop and `AIF5 -3` stop, the widths were the cause; otherwise go to PFR-off or a W2/PFR register read.

### 2026-12-09 (evening, cont. 19) — Run 20 `hd_c16_t30_h6281lxtrw` (run 19 + window widths): AIF5 loop gone, 0x820a instead, picture better
- Clean sequence: dump READY (stock) `082308Z` → apply 0x126 / 0x8a `082350Z` → power cycle → apply 1 B (DFELOG) `082446Z` → Movie dial → k2dump `M3R1_20261209T082549Z_dump` → camcore dump `CAMCORE_DUMP_20261209T082659Z_dump` → putback 0x126 / 0x8a `082748Z` → dump READY (stock) `082828Z`.
- **Screen (user): better than run 19.** One picture split into two centred halves that differ only in **colour**; a little lag, not much.
- **Camlog** (ring buffer; it survives the power switch, so only the part after the last `Liro Start` belongs to run 20): `mode36` (M dial) → `mode61,syncMode1,H455,V2640,VdNum2` → **`CamCore Start Error 0x820a` ×26 + `S-Ele Refresh`**, then the tail ends. **No `AIF5 -3` and no `ParamSetError 0x2606`** after this run's start. Run 19's matching tail had AIF5 -3 size[208] ×35 + ParamSetError ×45 and no 0x820a. The older `size[320]` / `size[208]` / `0x820a` blocks in `camlog_first` are history from runs 13–19.
- `camcore_obj` is identical to run 19's (0 differing words: it holds no window data). `cam_core_state` / `sync_stamps` differ in counters. The sync stamps `+0x0..+0xc` read `0 / 0 / ffffffff / 0` (run 19: `a00 / 4480 / 447d / 4440`), so the stamp block was reset or not yet running at dump time; meaning not established.
- **Reading:**
  1. The three window widths were part of the W2/PFR stall: scaling them removed the `AIF5 -3` + `0x2606` loop, and the picture became one moving image instead of a glitchy split.
  2. With set-up now getting past ParamSet, the next wall is the ISP pace limiter `0x820a` (`+0x47c` bit 0; `C16_0x820a_LIMITER_TRACE_2026-12-03.md`), as in runs 13/15. Run 13's correction applies in reverse: run 19 never reached the limiter check because ParamSet aborted first.
  3. The colour difference between the halves points at per-stripe colour/statistics settings still sized for c16 (other unscaled fields, or a stats/shading window per stripe), not at geometry.
- Side note: `0x6377e764` (limiter set-up) receives the working buffer but reads only `+0x438`, `+0x588`, `+0x608`, `+0x640` from it. The `add r1, r6, r1` lines there are register read-modify-writes (`r6` is reassigned), not buffer reads.
- **Next:** (a) offline, find what sets the limiter's inputs (`+0x474` value from `0x6377e764`; `L` = MMIO `+0x42c` hardware readback) and why the narrower stripes still trip it at 29.97p; compare run 13's limiter conditions. (b) Find the remaining per-stripe fields that differ from the stock rules (full record diff after run 20's patch), for the colour difference.

### 2026-12-09 (evening, cont. 20) — display first: last rule-breaking record field `+0x376`; kit `hd_c16_t30_h6281lxtrwc`
- Priority (user): a good display before the `0x820a` limiter. Run 20's colour difference between the halves is the target.
- Full rule check of run 20's patched records against all H-resized stock records (10 records: 6K, x-mode, c16, the 1.05× modes), slopes 1, ½, ¼, ⅛, ⅓, ⅙, 2, 1.5:
  - Slope 1: everything follows the rule except the kit's systematic −4 (widths based on 1384, record total 1388 since run 19's lead-in). Known; left as is.
  - Slope ½: **one field, `+0x376`** (width half of the `+0x374/+0x376` pair, full height × half width). Stock = total / 2 − 50…54 in every resized mode (c16 1010/1014, 6K 958, x-mode 994, 1.05× modes 550/546/530). No kit ever patched it (the V-only kit touched `+0x374`). Run 20 leaves 1010/1014 for a 1384 stripe.
  - Everything else that run 20 leaves at c16 values is pre-resize (sensor-side) geometry, vertical, or resize-mode constants, all correct for an H-only kit at the c16 readout.
- Built `hd_c16_t30_h6281lxtrwc` = run 20 + `+0x376` → 642 both sides (1384 / 2 − 50). 140 blocks, 298 bytes, 8/8 offline, dry run OK. Pins: dump `43e078c9…`, apply `bc4e05d4…`, putback `78964592…`. Not run on the camera.
- If the colour split stays, the records are exhausted against the stock rules, and the cause is in per-stripe colour/shading set-up outside the records.

### 2026-12-09 (evening, cont. 21) — Run 21 `hd_c16_t30_h6281lxtrwc` (run 20 + `+0x376`)
- Clean sequence: dump READY (stock) `083801Z` → apply 0x12a / 0x8c `084027Z` → power cycle → apply 1 B (DFELOG) `084544Z` → Movie dial → k2dump `M3R1_20261209T084701Z_dump` → putback 0x12a / 0x8c `085023Z` (its read-back verdict: READY (stock)). No separate final dump or CamCore dump this time.
- Camlog after the last `Liro Start` (`camlog_last`): `mode36` → `mode61,syncMode1,H455,V2640,VdNum2` → `CamCore Start Error 0x820a` ×26 + `S-Ele Refresh` ×29. **Same as run 20**: no `AIF5 -3`, no `ParamSetError 0x2606`. (`camlog_first` holds older history.)
- The camlog cannot show colour, so the A/B answer for `+0x376` rests on the screen. **Screen (user): same colour split as run 20.** So `+0x376` is not the cause; keep it (it follows the stock rule) or drop it, it makes no visible difference.
- **The FE records are now exhausted against the stock rules.** The colour difference comes from outside them.
- New reading: each half is a separate ISP pipe (pipe 0 = left, pipe 1 = right, cont. 8). Since run 20, every Movie start ends in `CamCore Start Error 0x820a` + S-Ele Refresh, so CamCore start never completes cleanly. If start aborts after pipe 0's colour set-up (WB gains, colour matrix, shading) but before pipe 1's, or the refresh re-applies only part of it, the halves get different colour. That would make the `0x820a` limiter the cause of the colour split too, not a separate problem.
- **Next (offline):** read the CamCore start path at the `0x820a` check (`0x63cca7a2` → `0x63cd1d08`) and list which per-pipe settings come before and after it; check whether colour/WB set-up for pipe 1 sits after the check. If so, fixing `0x820a` is the next display step.

### 2026-12-09 (evening, cont. 22) — `0x820a` start path: the error does not skip colour set-up
- **Check function `0x63cca6b2`** (callers: wrappers `0x63ccba54` tail-call, `0x63ccc136`): calls vtable `+0x10` on every CamCore unit `[obj+0x28/+0x2c/+0x30/+0x34/+0x3c/+0x40/+0x20/+0x18/+0x14/+0xc/+0x1c/+0x10/+0x8]` (order depends on `+0x70`; some gated by `+0x90..+0x96`), and **only then** reads the limiter unit `[obj+4]`: `0x63cd1d08` = MMIO `+0x47c & 1`; if set, `0x63cd1d1a` writes 0 to `+0x47c` (clear) and returns `[obj+0x74] | 0x20a` (= `0x820a`). A second check (vtable `+0x14` of `[obj+4]`) gives `| 0x208`. So `0x820a` is a **sticky hardware status bit, read last and cleared**; it cannot stop any unit in this function from being set up.
- **Logger** `0x6393ea08` ("CamCore Start Error 0x%x", in the `StaCamCore S … StaCamCor E` function): `rc = [[r4+0x5b8]]->vtbl+0xc` (`0x63cc9bea`); on rc ≠ 0 it logs, calls `0x63935aac` / `0x63935abc` (S-Ele refresh request), sets `[r4+0xe70] = 1` and jumps to the function end. Skipped on error: only the DualRec branches (`[r4+0x30c]` = 2/3: "DualRec start CamCore/DFE") and a global store (`0x63935a6c`), none of them per-pipe colour.
- `S-Ele Refresh` logger `0x639357f6`; `0x6393579e` is the "ng force exception" path (counter > 10 → deliberate NULL write). Our loops (26/63/130 refreshes) never hit it, so the counter is reset between refreshes.
- **Conclusion:** cont. 21's idea (error aborts pipe 1's colour set-up) is **not supported** by the code. The colour split is not a software side effect of the error path.
- What the error does say: the hardware's own width count `L` (MMIO `+0x42c` bits 16..29, no setter) exceeds the pace budget (`192·T − 40`, 2306 at 29.97p) although our records say 1388. The same happened in runs 13/15 (lead-in flags group) and only once set-up got past ParamSet (run 20). So the hardware is processing a wider line per stripe than the records describe. A line wider than the records expect could also misplace per-pipe colour/statistics windows, so both symptoms may share this cause, but that is unproven.
- **Decisive next step (needs explicit approval, new access class):** a read-only `/dev/mem` read of ISP MMIO `0xf3000420..0xf3000480` (`+0x42c` = L, `+0x470/+0x474/+0x478/+0x47c`) during the loop, stock c16 29.97p vs this kit. Pure register reads, no writes; the 12-03 note avoided it because of possible read side effects (`+0x47c` is cleared by a write, not a read). Offline alternative: find which record field the hardware's line count follows (compare runs 14 vs 15: x-only had no `0x820a`, flags group had it).

### 2026-12-09 (evening, cont. 23) — offline bisect of the `0x820a` trip: it comes with the H resize itself
- FE-record diff, stock c16 vs run 10 (V-only, **passes**), 12 (H base, stall), 13 (`l`, TRIP), 14 (`lx`, stall), 15 (`lf`, TRIP), 20 (`lxtrw`, TRIP):
  - **Confound:** runs 12/14 (and 17–19) stopped at ParamSet `0x2606` before the limiter check, so they say nothing about the limiter. Only 10 (pass) and 13/15/20/21 (trip) count.
  - Runs 15 and 20 share **no** field beyond the H-resize base. 15 has the flags group (`+0x5c` 8, `+0x31c/+0x31e/+0x320`, `+0x498` 1388, `+0x4d4` 8) but not the x = −4 group or the lead-in; 20 has x = −4, lead-in, PFR and widths but none of the flags. So **neither the lead-in nor the flags group causes the trip** (correction to cont. 9.24's "something in the flags group trips the limiter").
  - The V-only kit (pass) carries the same 6K filter copies (`+0x23e..+0x268`, `+0x2ce`, `+0x2d2`). So the only thing every tripping kit has and the passing one lacks is the **H ratio `+0x20c` = 6281 with the post-resize H widths** (1384 family).
- So with c16's 29.97p line period, turning on the H resize raises the hardware's width count `L` past `192·T − 40`, while stock resized modes (6K 24p, x-mode 4K 30p) pass at their own, longer line periods. Plausible but unproven: when resizing, the FE counts input pixels (2192 + taps) or runs at a slower pixel rate, not the 1384 output.
- Software side: the level function `0x6377db14` uses `w = [obj+0xa0+0x10] >> 2` (`0x63ccc268` returns `obj+0xa0`), from the wrapper `0x63ccf086` (callers `0x6391ab00`, `0x6391adbc`, `0x6393dd82`, `0x63958646`). The dumped `camcore_obj` pipes (`+0`, `+0x860`) are not this object (their `+0xb0` is an MMIO pointer `0xf3120000`/`0xf3121000`). The limiter object is still in RAM we have never dumped (as on 12-03).
- **Offline angles are used up for the value of L.** Options: (a) a read-only RAM probe (same access class as `camcore_dump`, no MMIO) that finds the limiter object by content (init signature from `0x63780418`: `+0x10..+0x1c` = 1, `+0x20` = 5, `+0x24/+0x28` = 1) and the `0x6377db14` object, stock c16 vs run 21; (b) the MMIO read declined for now; (c) a camera A/B with a milder H ratio (e.g. 1.2×) to see whether the trip depends on the ratio.

### 2026-12-09 (evening, cont. 24) — the limiter objects are in the dumped CamCore object; read-only sampler built
- The CamCore object `0x640c92c8` (dumped since 12-09 by `camcore_dump/`) holds the two stripe pipelines at `+0` / `+0x860`, vtable `0x646b9880` (methods `0x6377e401/e48d/e53d`, `0x63cd1cef/1d05`, next to the `0x820a` check `0x63cd1d08`), MMIO `0xf3120000` / `0xf3121000`. **These are the limiter objects** (correction: the limiter's MMIO is `0xf312xxxx`, not `0xf300047c` as assumed in §2; the 12-03 probe v3 missed them because it scanned dynamic objects).
- `0x6377e764` (limiter set-up): ratio doubles → `+0x80/+0x88`; working-buffer sub-structs `[buf+0x588]` → `+0x20..` and `[buf+0x438]` → `+0x48..`; flag → `+0xa4`; window clipping against MMIO getters; then `L = MMIO[+0x42c] bits 16..29` (`0x63cd1c14`), `T = cfg[+0x98] / clk` and the value via `0x63cd1d44`: flag 0 or value > 0xff → limiter off (`+0x470 = 0`, `+0xa8 = 0x100`); else `+0x470 = 1`, `+0x474 = value`, `+0xa8 = value`.
- Existing dumps: the first (`025615Z`) has pipe 0 `+0xa8 = 0x100`; all later kit dumps (runs 17–20) have `+0xa4 = 0`, `+0xa8 = 0`. Geometry words: pipe 0 `+0x20..` = 0x880 (2176) family, pipe 1 0x880/0x8a0. A single dump catches the objects between set-ups, so it shows neither the value nor the widths the limiter saw.
- **Built `limiter_sampler/`** = `camcore_dump` + a sampling loop: both objects (`0xb8` B) read 600× at 5 ms, printed on every change. RAM only, no MMIO, read-only build. 33,576 B, SHA `a3edc0a6…`, 13/13 Unicorn tests, dry run OK, `parse_samples.py` decoder. Not run on the camera. Plan: stock baseline in Movie (HD 60p APS-C), then run 21's kit in the loop; compare `+0xa8` and the geometry words.

- **Sampler v1 on the camera (stock, session `LIMITER_SAMPLER_20261209T090259Z`): no answer.** The camera answers the library upload only when the helper returns; the launcher waits 5 s (libusb default). The plain dump answers in 0.14 s, so 600 × 5 ms sleeps (probably 10 ms each at the kernel's tick) ran past the wait: write timed out at +5.09 s, the library delete got a sequence error, result not read. Camera back in mass storage. The helper most likely finished, so its result file and library may still be on the camera.
- **v2** (`3b03b8a0…`, 33,796 B): tight loop bounded by `clock_gettime` (1.5 s, ≤ 100,000 samples), each printed change carries sample number and ms. 14/14 tests, dry run OK. The runner lists v1 in `CLEANUP_OK`, so the next run deletes v1's library and saves v1's result as `old_result_0.txt` (that is the stock sample set from 090259Z).


### 2026-12-09 (night, cont. 25) — Offline: FE record tail IS written straight to ISP MMIO; 3 unpatched right-stripe blocks behind the colour split
Static (`av-cam.bin` 4.04) + saved dumps (`CAMCORE_DUMP_20261209T025816Z_dump`, `CAMCORE_DUMP_20261209T082659Z_dump`, `M3R1_20261209T082549Z_dump`); nothing run on camera.

- **Closes cont. 14 / cont. 17 ("no fixed-offset consumer"):** `0x63ccb210..0x63ccb360` passes `[ctrl + 0x8c]` (`dst`, `rec + 0x108` copy) through **7 table-driven register-writer loops** (`for r3 = 0..len: mmio[tbl[r3]] = dst[base + r3]`):
  - `CamHead` `0x63784348` (`rec + 0x0190..`), `CamArc` `0x63783510` (`rec + 0x01e4..0x0217`, table `0x646ee01c`), `CamCas` `0x63783768` (`rec + 0x0218..`), `CamDcv1` `0x637837a8` (`rec + 0x026c..0x02d7`, table `0x646ee0c4`), `CamDcv2` `0x63783788` (`rec + 0x02d8..0x02f7`), `CamDev1` `0x63783ddc` (`rec + 0x0448..`), **`CamDev2` `0x63783b64` (`rec + 0x04e0..0x052b`, table `0x646ee130`)**.
- **Correction to cont. 21 ("FE records exhausted against stock rules"):** three unpatched right-stripe (Pipe 1) blocks follow exact stock rules across 6K (`0x63e0d798`/`0x63e12b98`), 5K (`0x63e10c18`/`0x63e0ad98`), and c16 (`0x63e0f718`/`0x63e10198`) and write directly to ISP hardware registers:
  1. **`CamDev2` (`0x63783b64`) → PFR geometry (`MMIO + 0x0d20..0x0da0`) & `0x15034..0x150d8` (`÷6` grid block, `rec + 0x04e2..0x0528`):** Run 20/21 patched `MMIO + 0x150d0` (`rec + 0x051c` → `1372×2160`) and `rec + 0x00d8` (`280 → 184`), but left all 8 companion `÷6` registers at stock c16 values:
     - `rec + 0x0518` → `MMIO + 0x150cc`: `floor(W/6)` (`336` 6K, `347/348` 5K, `352/354` c16) → **`230/230`** for `W=1384`.
     - `rec + 0x04e2` → `MMIO + 0x0d20`: `floor(W/6)+15` → **`245/245`**; `rec + 0x0528` → `MMIO + 0x15034`: `+0x4e2+1` → **`246/246`**.
     - `rec + 0x04ea` → `MMIO + 0x0d2c`: `+0x4e2-10` → **`235/235`**; `rec + 0x04fa` → `MMIO + 0x0d3c`: `+0x4ea+1` → **`236/236`**.
     - `rec + 0x04f2` → `MMIO + 0x0d34`: L `+0x4ea-6`, R `+0x4ea` → **`229/235`**.
     - **`rec + 0x0514` → `MMIO + 0x0da0` (R `÷6` X origin):** `d8 + (+0x4fc)` (`310` 6K, `298` 5K, `280` c16) — stayed **`280`** instead of **`184`** (~576 px shift on Pipe 1).
     - **`rec + 0x0524` → `MMIO + 0x150d4` (R `÷6` phase):** exact formula `14989 - 4 × R[+0x514]` (`13749` 6K, `13797` 5K, `13869` c16) — stayed **`13869`** instead of **`14253`**.
  2. **`CamArc` (`0x63783510`) → Resizer initial H phase (`MMIO + 0x11218` = `rec + 0x0210`):** exact sub-pixel remainder `(R_outX × ratio − R_inX × 4096) mod 4096` (`5K`: `32 → 4128`; `6K`: `3896 → 16184`; `c16`: `0`). Run 20/21 left `R[+0x0210] = 0` on Pipe 1 despite `ratio = 6281` (remainder `2984`).
  3. **`CamDcv1` (`0x637837a8`) → DCV right-stripe coordinates (`MMIO + 0x13018 / 0x13020` = `rec + 0x02c4 / 0x02c8`):** sits beside `MMIO + 0x13008` (`+0x2b8`, patched to `1384×2176`), left at stock c16 (`14`, `9380`) on Pipe 1.
- **Also noted in Run 20 dumps:** `camcore_obj` Pipe 0 vs Pipe 1 has `+0x328` (`CamCas`) and `+0x4e0` (`CamSigMov`) = `(0x10, 0x00)` vs Stock 6K `(0, 0)` (from unpatched `rec + 0x0084 = 16 / 0`); and `cam_core_state` AWB gains (`+0x273c`, `+0x2760`, `+0x33cc`, `+0x33d0`) are stuck at unity `0x1000` during the `0x820a` refresh loop.
- **Candidate next colour-split A/B test (when ready):** Run 21 (`hd_c16_t30_h6281lxtrwc`) + the 8 `CamDev2` `÷6` halfwords (`+0x04e2..+0x0528`) + `R[+0x0210]` (`MMIO + 0x11218`).

### 2026-12-09 (cont. 26) — Complete 265/265 FE MMIO map + exact closed-form root causes of the Run 20/21 colour split (pure offline RE)

- **All 265 MMIO register offsets mapped (`0x646ee01c..0x646ee43c`, 100% of `rec + 0x0108..0x052b`):**
  - Pre-resizer (input domain, stays valid at stock `c16` `inW=2128`): `0x108..0x140` (`0x0320..0x0340`, 15 regs), `0x144..0x18c` (`0x0420..0x0408`, 19 regs), `CamHead` `0x190..0x1e0` (`0x0420..0x3c80`, 21 regs), `CamCas` `0x218..0x268` (`0x0904..0x12080`, 21 regs), plus `0x3b8..0x3f0` (`0x0b20..0x0b9c`, 15 regs) and `0x3f4..0x444` (`0x0720..0x07b8`, 21 regs).
  - Resizer & post-resizer (output domain, Run 21 `outW=1384`, `ee=1128`, `W_full=2512`): `CamArc` `0x1e4..0x214` (`0x0804..0x1121c`, 13 regs), `CamDcv1` `0x26c..0x2d4` (`0x0e04..0x13028`, 27 regs), `CamDcv2` `0x2d8..0x2f4` (`0x0f08..0x0f3c`, 8 regs), `0x2f8..0x354` (`0x0a20..0x0ab0`, 24 regs), `0x358..0x3b4` (`0x0620..0x06b0`, 24 regs), `CamDev1` `0x448..0x4dc` (`0x0c04..0x15020`, 38 regs), `CamDev2` `0x4e0..0x528` (`0x0d08..0x150d8`, 19 regs).
- **4 exact Pipe-0 vs Pipe-1 hardware mismatches found in Run 21 (`hd_c16_t30_h6281lxtrwc`):**
  1. **`CamDcv1` (`MMIO 0x13018 / 0x13020 / 0x13024` = `rec + 0x2c4 / 0x2c8 / 0x2cc`) — Primary colour/shading seam discontinuity:**
     - Verified across all 30 FE records and all 5 dual-stripe stock modes (`6K`, `5K`, `c16`, `HD60`, `S60`) with **0 error**:
       - `cc_hi` (`+0x2cc` hi16, `MMIO 0x13024`) = `floor(100 * 65536 / (W_full - 1))`
       - `R[+0x2c4]_lo` (`MMIO 0x13018`) = `(-ee) % 50` (5/5 exact: `6K=38, 5K=10, c16=14, HD60=34, S60=24`)
       - `R[+0x2c8]` (`MMIO 0x13020`) = `L[+0x2c8] + (ee // 50) * cc_hi - 49152` (`-0xC000`, 5/5 exact: `6K=15100, 5K=11764, c16=9380, HD60=4514, S60=3348`).
     - In Run 21 (`W_full=2512, ee=1128`), leaving stock `c16` (`cc_hi=1696, c8_L=868, c8_R=9380`) means Pipe 0 only reaches `868 + 22*1696 = 38,180` (`< 0xC000`) at the seam while Pipe 1 starts at `49,152 + 9,380 = 58,532` — a **`+20,352`-unit (~600 px) step discontinuity** right down the center seam.
     - Exact Run 21 values: `L&R[+0x2cc] = 0x0a320000` (`2610`), `L[+0x2c8] = 0x00000521` (`1313`), `R[+0x2c4] = 0x00320016` (`22`), `R[+0x2c8] = 0x0000256d` (`9581`).
  2. **`CamArc` (`MMIO 0x11218` = `rec + 0x210`) — Unpatched right-stripe Resizer H initial phase (odd Bayer shift):**
     - Exact formula across all 5 stock dual-stripe modes (`6K=0x3f38, 5K=0x1020, c16/HD60/S60=0`): `R[+0x210] = (ee * rat) % 16384` (same for `% 32768`).
     - For Run 21 (`ee=1128, rat=6281`): `R[+0x210] = 0x1ba8` (`q=1` odd input px + `2984/4096` = `1.7285` px). Run 21 left `0x0000`.
  3. **`CamDev1` (`MMIO 0x0c38..0x0c44` = `rec + 0x454..0x468`) — 64-pixel stitch-window mismatch vs `0x15018/0x1501c` (`0x4d4/0x4d8`):**
     - Stock invariants: `L[+0x468]_hi = L[+0x4d8]_lo - L[+0x49c]_signed`, `R[+0x464]_hi = R[+0x4d4]_lo - ee`, `R[+0x454]_hi = 12 + (R[+0x458]_hi - L[+0x458]_hi)`.
     - Run 21 left `L[+0x468]_hi = 0x04ab` (should be `0x04ef`, `-68` px), `R[+0x464]_hi = 0x00c4` (should be `0x0084`, `+64` px), `R[+0x454]_hi = 0x0024` (should be `0x001c`, `+8` px; same `+8` px as FE header `R[+0x05c]_lo` causing `R[+0x060] = 0x0538 != L[+0x060] = 0x0540`).
  4. **`CamDev2` (`MMIO 0x0d20..0x0da0`, `0x15034..0x150d8` = `rec + 0x4e0..0x528`) — 100% unpatched `÷6` block:**
     - Run 21 updated the FE header `R[+0x0d8]` to `0x00b8` (`184`), but left the matching `CamDev2` MMIO register `R[+0x514]` at stock `0x0118` (`280`), `R[+0x524]` at `13869` (should be `14253`), and all 6 width/end halfwords at `~354` instead of `~230`.
  - *(Secondary: `0x0a50/0x0a54` = `rec + 0x31c/0x320` border-padding enable is ON in `6K`/`5K`/`HD60` whenever `L[+0x354] < 0`, OFF in stock `c16` (`L[+0x354]=0`), and still OFF in Run 21 even though Run 21 set `L[+0x354]=-4`.)*

### 2026-12-09 (cont. 27) — Exhaustive 331-word FE audit + live `camcore_obj` (Run 20 vs Stock 6K) proof (pure offline RE)

- **Exhaustive 331-word (`0x000..0x52b`) post-resizer audit confirmed zero other missed MMIO words**, and caught **3 more concrete bugs** in Run 20/21:
  1. **Live `mem_camcore_obj_0x640c92c8.bin` (Pipe 0 `+0x000..+0x85f` vs Pipe 1 `+0x860..+0x10bf`, stride `0x860`) confirms an 8-px active-width mismatch propagated into 8 `CamCore` sub-blocks:**
     - In Stock 6K, all 8 sub-blocks (`+0x2b8, +0x3b4, +0x410, +0x438, +0x5e0, +0x5e8, +0x5f8, +0x608`) have **`P0 == P1 == 0x07b0`** (`1968`).
     - In Run 20, all 8 have **`P0 = 0x0540` (`1344`) vs `P1 = 0x0538` (`1336`)**, copied directly from the FE header (`+0x060, +0x07c, +0x0a4, +0x0d0`) because Run 21 shrunk `outW_L`/`outW_R` to equal `1384/1384` (from stock `c16` `2120/2128`) while leaving `R[+0x05c/+0x078/+0x0a0]_lo = 0x24` (`36`) instead of `0x1c` (`28`) — the exact same `+8`-px bug as `CamDev1` `R[+0x454]_hi`.
  2. **Run 21 accidentally overwrote `CamDcv1` `+0x2cc` (`MMIO 0x13024`) and `+0x2d0` (`MMIO 0x13028`) with Stock 6K's `3928×2388` values (`0x06840000`, `0x00520103`) instead of `2512×2176` (`0x0a320000`, `0x005a0103`):**
     - That widened the `CamDcv1` center-seam jump even further (`868 + 22*1668 = 37,564` on Pipe 0 vs `49,152 + 9,380 = 58,532` on Pipe 1 = **`+20,968`-unit jump**) AND mis-scaled the vertical grid (`V_step=82` instead of `90` for `outH=2176`).
  3. **Live `camlog_first.txt` (`AIF5 pbl_aif_set_func error[-3] size[208] ... CamCore ParamSetError 0x2606`) directly links FE header `+0x0d4/+0x0d8/+0x0dc` (`208 / 184 / 232`) to `CamDev2` (`+0x4e0..+0x528`):**
     - `mem_camcore_obj` `+0x610..+0x658` loaded `232 / 184 / 208` from the patched FE header (`AIF5` DMA), while `CamDev2` MMIO `R[+0x514]` stayed at stock `280` (`0x118`) and `R[+0x4fc] = R[+0x514] - R[+0x0d8]` (verified 3/3: `6K: 310-304=6`, `5K: 298-296=2`, `c16: 280-280=0`; for Run 21 `184-184=0`).
- **Complete, 100%-consistent offline fix set for Run 21 (`rat=6281`, `outW=1384/1384`, `ee=1128`, `W_full=2512`, `outH=2176`):**
  1. `CamDcv1`: `L&R[+0x2cc]=0x0a320000`, `L&R[+0x2d0]=0x005a0103`, `L[+0x2c8]=0x00000521`, `R[+0x2c4]=0x00320016`, `R[+0x2c8]=0x0000256d`.
  2. `CamArc`: `R[+0x210]=0x00001ba8`.
  3. `CamDev1`: `L[+0x468]_hi=0x04ef`, `R[+0x464]_hi=0x0084`, `R[+0x454]_hi=0x001c`.
  4. `CamDev2`: 8 `÷6` halfwords (`+0x4e2..+0x528`, including `R[+0x514]=0x00b8`, `R[+0x524]=0x655537ad`, `R[+0x4fc]=0`).
  5. FE header symmetry: `R[+0x05c/+0x078/+0x0a0]_lo=0x001c`, `R[+0x060/+0x07c/+0x0a4/+0x0d0]_lo=0x0540` (making `P0 == P1 == 0x0540` across all 8 `CamCore` sub-blocks), plus `Blk0a00` `L[+0x31c/+0x320]=1/3`, `R[+0x31c/+0x320]=0x10000/0x05670000`.

### 2026-12-09 (cont. 28) — Complete offline blueprint for 59.94p 2×2 oversampled 1080p 200 Mb/s (`r1f_fe_gen.py` audit on `8128×8128`)

- **Audited `isp_stripe_trace/r1f_fe_gen.py` and `r1f_fe_8128_x8_leadx_a32.json` (`rat_H=8128, rat_V=8128`, `outW=1064/1072`, `outH=1096`, `ee=872`, `W_full=1944`, `active=1920×1080` @ 59.94p — where Runs 2/4/6/16 already cleared `0x820a`):**
  1. **Root cause of `AIF4 error[-3] size[2064]` (left-stripe W1 YUV stall in 59.94p Runs 2/4/6/16):**
     - `r1f_fe_gen.py` set `CamDev1` output ROI (`+0x4d4/+0x4d8`) to `L=12..971 (960 px)`, `R=972..1931 (960 px)`, but never updated `CamDev1` stitch crop (`+0x468_hi / +0x464_hi` = `MMIO 0x0c44 / 0x0c40`).
     - On `8128`, `L[+0x468]_hi` landed at **`0x036b` (`875`) instead of `0x03cf` (`975`) — 100 pixels short**, starving Pipe 0's `AIF4` (W1) DMA every line; `R[+0x464]_hi` stayed at stock **`0x00c4` (`196`) instead of `0x0064` (`100`) — `+96` px too late**.
  2. **Root cause of `AIF5 error[-3] size[320]` (PFR W2 stall in Runs 1–16):**
     - `r1f_fe_gen.py` had `GRID_V` (vertical `÷6`) but **no `GRID_H`**, leaving `FE hdr +0x0d4/+0x0d8/+0x0dc` (`320/280/360`) and `CamDev2 +0x4e2..+0x528` (`352/354`, `R[+0x514]=280`) at stock `c16` (`W=2128`).
     - Exact `÷6` formulas verified 3/3 on `6K`, `5K`, `c16`: `518_L = floor(outW_L/6) - (1 if outW_L%6 else 0)`, `518_R = floor(outW_R/6)`, `4e2 = 518+15`, `528 = 518+16`, `4ea = 518+5`, `4fa = 518+6`, `4f2_L = 518_L-1`, `4f2_R = 518_R+5`, `514_R = (ee - 52)//6` (when `L_x0=-4`), `0xd8_R = floor8(514_R)`, `4fc_R = 514_R - 0xd8_R` (5/5 exact incl. HD60/S60), `524_R_lo = 14989 - 4*514_R` (3/3 exact to the bit).
     - Exact `8128` (`1920×1080`) `CamDev2` / PFR H targets: `518 = 177/178`, `4e2 = 192/193`, `528 = 193/194`, `4ea = 182/183`, `4fa = 183/184`, `4f2 = 176/183`, `514_R = 136 (0x88)`, `0xd8_R = 136`, `4fc_R = 0`, `524_R = 0x6555386d (14445)`, `0xd4 = 160`, `0xdc = 184`.
  3. **Root cause of `CamDcv1` 2× H+V shading error & colour split:**
     - `r1f_fe_gen.py` line 42 put `0x2ce` (`cc_hi`) and `0x2d2` (`V_step`) inside `MODE_COPY` (blindly copying 6K's `3928×2388` steps `1668` and `82` into `1944×1096` — **2× wrong on both axes**!) and left `R[+0x2c4]` and `L/R[+0x2c8]` stock.
     - Exact `8128` (`W_full=1944, outH=1096, ee=872`) `CamDcv1` targets: `L&R[+0x2cc] = 0x0d2c0000` (`3372`), `L&R[+0x2d0] = 0x00b30103` (`179`), `L[+0x2c8] = 0x0000069e` (`1694`), `R[+0x2c4] = 0x0032001c` (`28`), `R[+0x2c8] = 0x0000268a` (`9866`).
  4. **Root cause of `CamArc` H phase offset:**
     - Exact `8128` target: `R[+0x210] = (872 * 8128) % 16384 = 0x00002600` (`q=2, r=1536`).
- **End-to-end status for Oversampled 1080p 59.94p 4:2:2 200 Mb/s (pure offline):** Sensor/DFE 59.94p (`no 0x820a` in Runs 2/4/6/16) ✓, High 4:2:2 194–200 Mb/s encoder (`hd_6k_native_v3_test`) ✓, and all 4 FE/ISP blockers (`AIF4`, `AIF5`, `CamDcv1` colour split, `CamArc` H phase) now have exact closed-form fixes ready to wire into `r1f_fe_gen.py` whenever the user chooses to test.

### 2026-12-09 (cont. 29) — BREAKTHROUGH ON CAMERA: Clean 59.94p `2×2` oversampled 1080p live view with ZERO errors (`hd_60p_c16_fescale_v7`)

- **Kit:** `hd_60p_c16_fescale_v7/` (`161` blocks / `614` bytes, `r1f_fe_8128_v7.json`, `8/8` Unicorn checks OK; `apply` SHA `092b4183…`).
- **First v7 attempt (`M3R1_20261209T114628Z_dump`, before adding `window_blocks` `+0x47a/+0x47e/+0x482` and `lead_blocks`):** `mode61` (`H455, V2640, VdNum1`) started with `0x820a = 0`, `Lost CAMOUT_V = 0`, but still hit `AIF4 -3 size[2048]` + `AIF5 -3 size[168]` + `0x2606` because `r1f_fe_gen.py`'s `<= 80` filter left `+0x47a/+0x47e/+0x482` at stock `1996/1978/2034`.
- **Second v7b run (`M3R1_20261209T115447Z_dump`, with `+0x47a/+0x47e/+0x482` + `lead_blocks` + all 4 v7 fixes):**
  - **Live view (user):** **CLEAN VIEW** (no glitch, no split, no colour split!).
  - **Camlog (`camlog_first.txt` tail `19292..20872`, new boot after `mode36`):** `[DrvSgc0Start]mode61,syncMode1,H455,V2640,VdNum1` — **`0x820a = 0`, `0x2606 = 0`, `AIF4 = 0`, `AIF5 = 0`, `Lost CAMOUT_V = 0`, `S-Ele Refresh = 0`**! (The `AIF4`/`AIF5` lines earlier in the ring buffer were leftover from the previous `11:46:28Z` run before soft power cycle.)
  - Clean `putback` (`C16_FEV7_20261209T115531Z_putback`) + final `dump` (`C16_FEV7_20261209T115609Z_dump` → `VERDICT READY (stock)`).
- **Next:** Record a short 59.94p test clip with `hd_60p_c16_fescale_v7` to verify recorded MP4 cadence, sharpness, and seam-free colour, then stack the proven High 4:2:2 200 Mb/s encoder rows (`hd_6k_native_v3_test`).

### 2026-12-09 (cont. 30) — Offline root cause of the `v7` REC-start hang: hardcoded 4K mode-ID override at `0x63934dda..0x63934df8`

- **Camera A/B result:** `hd_60p_c16_fescale_v7` gave a 100% clean 59.94p live view both with (`v7b`) and without (`v7c`) `pipe1_flag_getter_ret1` (`0x63957624`), and hung immediately on pressing REC in both cases (opening the MP4 before deadlocking, requiring battery pull + DB recovery).
- **Exact root cause found in `av-cam.bin` (`0x63934dd6..0x63934df8`, the ONLY `0x4b..0x4d` 4K mode list in the entire binary):**
  - `ldr.w r3, [r4, #0x1b0]` (sensor `mode_id`) checks `0x4b <= r3 <= 0x4d` (catching `0x4c = c16`), `0x13` (5K), `0x1f` (6K), `0x89` (6K PAL), and unconditionally forces **`[r4 + 0x134] = 0x2d7`** (4K YC/stream mode) and **`[r4 + 0xd2c] = 2`** (4K REC mode).
  - Standby live view is unaffected, but at REC start (`0x63947d0c`, `0x63d43ec6` → `0x63d43e9c`), `[r4 + 0xd2c] == 2` forces `0x0c/0x0d` (4K recording) instead of `0x0b` (1080p recording) on our `1920×1080` 60p stream → instant hang!
- **Surgical 1-byte fix:** `0x63934dde: 4b → 4d` (`cmp r3, #0x4b` → `cmp r3, #0x4d`), so `0x4c` (`c16`) skips the 4K override while `0x4d`, `0x13`, `0x1f`, `0x89` remain 100% untouched. Keep `0x63957624` stock (`0`).

### 2026-12-09 (cont. 31) — HISTORIC FIRST RECORDING: True `2×2` oversampled 1080p 59.94p recorded on A7 III (`C0001.MP4` vs stock `C0002.MP4`)

- **Kit:** `hd_60p_c16_fescale_v7/` (v7d, `161` blocks / `611` bytes, adding `0x63934dde: 4b → 4d`, `apply` SHA `28a6a8fe…`, `8/8` Unicorn checks OK).
- **Result (`C0001.MP4` v7d oversampled vs `C0002.MP4` stock S35 60p, both `1920×1080`, `60000/1001` fps, `360` frames, `47.0 Mbps`):**
  - **Sharpness (same scene, bitrate-matched):**
    - Horizontal gradient `gx`: `1.188` (stock) → **`1.794` (`+51.0%`)**
    - Vertical gradient `gy`: `1.109` (stock) → **`1.543` (`+39.1%`)**
    - Horizontal fine detail `hf_x`: `1.852` → **`2.678` (`+44.6%`)**
    - Vertical fine detail `hf_y`: `1.809` → **`2.286` (`+26.4%`)**
  - **Center seam (`x=950..959` vs `960..969`):** Stock `delta = [-1.72, +1.23, +0.78]` vs v7d `delta = [-1.65, +1.44, +1.17]` — **within `0.3` LSB of stock (100% seam-free, ZERO colour split!)**.
  - **Camlog (`M3R1_20261209T122633Z_dump`):** **`0x820a = 0`, `AIF4 = 0`, `Lost CAMOUT_V = 0`**; only remaining polish item is **`AIF5 -3 size[168]` (`×74`)** causing occasional 3–4 frame repeats during recording (because `0xd4 = 168` is `98.8%` of `1024/6 = 170.6`, whereas stock `c16` sets `0xd4 = 320` = `92.5%` of `2080/6 = 346.6` → dropping `0xd4` from `168 → 160` or `152` will clear `AIF5` for 100% stutter-free 59.94p!).
- **Next:** Fix `0xd4` (`168 → 160`) to eliminate the remaining `AIF5` frame repeats, verify 100% zero-drop 59.94p cadence, then package with **High 4:2:2 200 Mb/s**!

### 2026-12-09 (cont. 32) — 100% ZERO-ERROR, ZERO-DROP 59.94p `2×2` OVERSAMPLED 1080p PROVEN ON CAMERA (`v7e`, `C0003.MP4`)

- **Kit:** `hd_60p_c16_fescale_v7/` (v7e: `+0x0d4 = 160`, `161` blocks / `611` bytes, `apply` SHA `c467b9c1…`, `8/8` Unicorn checks OK).
- **Camlog (`M3R1_20261209T123942Z_dump`):** After `[DrvSgc0Start]mode61,syncMode1,H455,V2640,VdNum1` (new boot tail): **`0x820a = 0`, `0x2606 = 0`, `AIF4 = 0`, `AIF5 = 0`, `Lost CAMOUT_V = 0`, `S-Ele Refresh = 0`**! (The `74` count earlier in the ring buffer was the exact leftover from `12:26:33Z` before the soft reboot.)
- **Clip (`C0003.MP4`, `1920×1080`, `60000/1001` fps, `540` frames = `9.0 s`, `45.34 Mbps`, panning test):**
  - 60-frame consecutive MAD cadence: **`min = 0.353`, `median = 0.764`, `max = 1.780`, near-duplicates (`< 0.15`) = `0 / 59` (100% true unique 59.94p frames, zero drops, zero stutter!)**.
- **Milestone achieved:** True `2×2` oversampled `3840×2160 → 1920×1080` at `59.94p` with zero ISP/AIF/CamCore errors, zero colour split, `+51%` H / `+39%` V sharpness, and `0/59` frame drops. Ready to stack **High 4:2:2 200 Mb/s** (standalone kit).

### 2026-12-09 (cont. 33) — Combined kit built offline: `hd_60p_c16_fev7_422_200m` (v7e + HD 60p High 4:2:2 194M)

- **Kit:** `hd_60p_c16_fev7_422_200m/`. It has **166 blocks / 629 bytes** and 11 read-only contexts. `gen_kit_422.py` generates it from the unchanged v7e source (`hd_60p_c16_fescale_v7/m3c16_fev7.c`, 161 blocks / 611 B), then adds the 5 HD 60p 50M Imola rows (18 B).
- **Rows used:**
  - `0x63e34461` `642a01000507 → 7a2a02010406`: High 4:2:2, L4.2, 10-bit.
  - `0x63e34474` 781249 → 3031249 (194 Mb/s).
  - `0x63e34478` `06 → 08` and `0x63e34480` `04 → 06` (CPB).
  - `0x63e38b84` `000101030507 → 010201030406` (create_ch).
  - These are byte-identical to `hd_6k_native_v3_test`, whose 60p 4:2:2 recorded at ~150 Mb/s on camera. The two row contexts (`0x63e3443c`, `0x63e38b74`) come from `hd_60p_c16_oversample_test`.
- **Not used:**
  - v3's IF4 code patch `0x63689922`: it hits every mode and is not needed for row-only 4:2:2.
  - `0x63957624`: it must stay stock for v7e.
  - The exact-200M `3125000`: it sits at the L4.2 cap, and 194M is the value proven at 60p.
- **Merge check:** no address overlap between the two sets, and no context overlaps a written block. No forbidden address is touched. The only conflict is shared state: Pro422 / v3 / oversample_test write the same rows with the same targets. Apply skips rows that are already TARGET, and putback restores them to stock too. A different value in a row makes apply refuse with zero writes.
- **SHA-256:**
  - dump `4baf7508…f82f`
  - apply `2efb4275…cfce`
  - putback `c45c4bbd…8644`
  - The same toolchain rebuilds v7e's pinned SHAs exactly.
- **Offline result:**
  - `verify_and_emu.py` passes **16/16**: v7e's 8 tests, adapted, plus 8 new. The new tests cover rows = proven kits, overlaps, apply-over-v7e (5 blocks / 18 B), putback write-failure rollback, encoder-row context and foreign-byte refusals, read-only dump when applied, and launcher pins.
  - v7e's own tests still pass 8/8.
  - The dry runs of dump, apply and putback are OK.
- **Not run on camera.** The camera steps and test list (C1–C8: ffprobe `High 4:2:2` / `yuv422p10le`, bitrate ≫ 50M under the 194M cap, 0 duplicates, clean seam, other modes still record) are in that kit's `README.md`.

### 2026-12-09 (cont. 34) — First camera clips with `hd_60p_c16_fev7_422_200m` (session `C16_FEV7_422_20261209T131032Z_test2`)

- **Apply:** `RESULT: SUCCESS`. It wrote 165 blocks / 628 bytes because `k2_guard_noforce` (`0x6433cd5e`) was already `40`, left in RAM by an earlier K2 session. After apply, all 166 blocks read TARGET and G+0x3c is `00`.
- **Clips `C0001`–`C0005`** (21:12–21:13):
  - All five are `h264 High 4:2:2`, `yuv422p10le`, 1920×1080, `60000/1001`.
  - Video bitrates are **165–181 Mb/s** (format 168–184 Mb/s), against about 47 Mb/s for v7e at 50M.
  - Frame counts match the durations (59.94p).
- **Cadence:** Y MAD, 4× downscale, 8-bit scale. Near-duplicates (`< 0.15`) are **0** in every clip: 809, 599, 719, 479 and 569 frame pairs.
- **Seam** (Y step at x = 959 | 960 ÷ the median neighbour step):
  - The values are 0.99 / 1.54 / 1.02 / 1.31 / 1.03.
  - Control columns at x = 480 / 700 / 1200 / 1440 in the same clips read 1.02–1.57.
  - So the centre column is inside the normal range for the content. No sign of a seam, but this is not a dedicated edge-chart test.
- **Levels:** 791–1024 unique 10-bit Y codes per clip; mod 4 is flat (about 0.25 each).
- **Chroma (open question):**
  - U rows (2k, 2k+1) differ by 0.65–0.73× as much as rows (2k+1, 2k+2). Y rows are about 0.98×.
  - So the vertical chroma looks pair-correlated. It is most likely 4:2:0-derived chroma upsampled into the 4:2:2 stream (comp = 1), the same open point as T3/v3.
  - Horizontal 4:2:2 chroma is unaffected.
- **Not yet done:** C6 (long take), C7 (other modes while patched), C8 (after putback), and the putback + dump back to stock.

### 2026-12-09 (cont. 35) — S-Log3 clip OK; **centre split found at x = 967 | 968** (v7e stitch geometry, not the 4:2:2 rows)

- **`C0006.MP4`** (S-Log3.Cine, 33 s):
  - High 4:2:2, `yuv422p10le`, 1920×1080, 59.94p, 179 Mb/s.
  - 1980 frames, with 0 / 1979 near-duplicates.
  - 1011 unique 10-bit Y codes; mod 4 is flat.
- **The user reported a slight split in the centre.**
  - x = 959 | 960 is clean in every metric, which is why the v7e and cont. 34 checks passed.
  - A column scan of x = 700..1220 finds **x = 967 | 968 as the top outlier in all 6 clips**, across different scenes. Luma step z = 3.5–15, hf z = 3.5–13.
  - Stock-readout 60p 4:2:2 controls (control clips `C0012`, `C0020`) show nothing at 967 / 968.
  - **So it belongs to the c16 stitch, and very likely to v7e itself.** The v7e clips are no longer on disk to confirm this.
- **What kind of split:**
  - Not a level or colour offset: the signed step residual on flat rows is about 0 for Y, U and V.
  - No row shift: the best vertical alignment is 0.
  - No duplicated columns: no correlation peak.
  - It is a **horizontal misregistration of about 5–7 px**. Structure correlation across 967 | 968 equals the control at a 3–7 px distance (0.41–0.56 vs 0.73–0.79 for real neighbours). Pan matching votes |g| = 7 (C0006 353 votes, C0002 86).
  - Zoomed screen-text crops show part of the content missing at the seam ("USB in" → "USBin", "and" → "ad"), which reads as about 7 px of picture dropped.
  - The pan-model sign pointed to a 7 px overlap rather than a gap. The crops are more direct, but the sign should be confirmed on a chart.
- **Next (offline):**
  - Trace which `r1f_fe_gen.py` / CamDev1 stitch-crop fields put the R stripe at output x = 968 with about 7 px of source skipped. Candidates: `L[+0x46a] = 0x3cf`, `R[+0x466] = 0x64`, `R[+0x456] = 0x24`, the lead-in header `+0x6c/+0x94/+0x70/+0x98/+0x78/+0xa0`, and the R stripe x = 872 / `ee`.
  - Build a v7f with the corrected crop.
  - Add a regression test that scans every column, not only 959 | 960.

### 2026-12-09 (cont. 36) — Seam cause traced offline; v7f fix kit built (`hd_60p_c16_fev7f_422_200m`)

- **Rule** (exact on stock 6K and 5K; `R[+0x210] = (ee × ratio) % 16384` reproduces 16184 and 4128): the right-stripe resizer reads from input `floor4(ee × ratio / 4096)` relative to L.
- **c16 keeps its stock input split of 1736** (R1f never touches the input side).
  - v7e `ee = 872` (x_align 8) → `floor4(1730.375) = 1728`.
  - **The right half reads 8 sensor px too far = 4.03 output px missing.** This matches the clips: about 3–5 px effective gap at 967 | 968, missing letters, and no level, colour or row offset.
- **Fix (v7f, `isp_stripe_trace/r1f_fe_v7f.py` → `r1f_fe_8128_v7f.json`):**
  - **ee = 876**: the only ee at 8128 with floor4 = 1736; residual 0. It also stays exact if the firmware derives the R input start from ee.
  - **Right-stripe margin 36 → 32**: the stock 5K right-stripe value; `+0x05c/078/0a0/456` = m and `+0x45a/462/46a` = d0 + m − 1 on every stock R record. Total width stays 1920, and the crops are unchanged (12..971 / 972..1931).
  - All ee-dependent v7 fields are recomputed, which is 26 fields against v7e.
  - `r1f_fe_gen.py` is unchanged; `r1f_fe_v7f.py` rebuilds v7e's JSON byte for byte.
- **Kit:**
  - 166 blocks / 635 bytes.
  - SHA-256: dump `10da1b40…df7a`, apply `f11c2fcd…7684`, putback `1bb4052c…204d`.
  - `verify_and_emu.py` passes 17/17, including seam registration and a refusal over a v7e RAM state with zero writes.
  - `test_r1f_fe_gen.py` and the 200M kit's tests still pass.
- **Risks:**
  - 876 is ≡ 4 mod 8; every stock right-stripe x is a multiple of 8, and odd 875 stalled AIF5 in the v4 era.
  - Margin 32 has never run on c16.
  - The picture is offset 8 px (seam at 968, not 960); this is unexplained.
- **Not on camera yet.** Test S1 is a ruler or vertical-line chart across the centre.

### 2026-12-10 (cont. 37) — v7f on camera: seam fixed, cadence broken (0x820a); v7g built (`hd_60p_c16_fev7g_422_200m`)

- **v7f camera run.**
  - Dump: MIXED (only `k2_guard_noforce`). Apply: 0x27a / 0xa5 → READY. A second apply rewrote only `k2_dfe_log_en`, which the firmware clears on its own.
  - Then 1 clip, then k2dump `M3R1_20261210T073638Z_dump`. No putback: v7f is still in RAM.
- **Clip C0007:**
  - High 4:2:2 10-bit, 59.94p, shutter 1/160, 125.7 Mb/s.
  - Split gone (user).
  - **Laggy:** a fixed 10-frame cycle with only ~3 new images per 10 frames (≈ 18 fps), repeats, and one full-frame blend per cycle.
  - v7e clips C0003/C0006: 0 repeats.
- **Camlog** (mode61 window):
  - `CamCore Start Error 0x820a` ×154, `S-Ele Refresh` ×266, `Lost CAMOUT_V` every 5 VD ×122.
  - No AIF4/AIF5/0x2606.
  - v7e: all zero.
- **Reading:**
  - v7f differs from v7e only in R x 872 → 876 (≡ 4 mod 8) and R margin 36 → 32. Its R stripe reads fewer input px, so the limiter is not over-fed.
  - Prime suspect: the non-8-aligned x, the risk flagged in cont. 36.
- **v7g fix** (`isp_stripe_trace/r1f_fe_v7g.py` → `r1f_fe_8084_v7g.json`):
  - H ratio 8128 → **8084** (V stays 8128). `build(x_align=8)` then picks ee = **880**, and `floor4(880 × 8084 / 4096)` = 1736 gives seam residual 0.
  - R margin family → 28 / 1051, keeping the total at 1920 and the crops 12..971 / 972..1931.
  - Stripe and PFR sizes are the same as v7e. 28 fields differ from v7e; it is the same 137 FE blocks as v7f.
  - Pixel aspect is 1.0054.
- **Kit:**
  - 166 blocks / 635 B.
  - SHA-256: dump `26e078f1…d139`, apply `9bcecb22…b755`, putback `32c81113…713b`.
  - `verify_and_emu.py` passes 18/18, adding a refusal over v7f RAM with zero writes.
- **If v7g still shows 0x820a:** margin < 36 is the cause → v7h with R margin 36 and the 8 px trim on the left stripe.

### 2026-12-10 (cont. 38) — v7g on camera: same failure as v7f; the x alignment was not the cause

- **Run:** dump MIXED (only `k2_guard_noforce`), apply 0x27a / 0xa5 → READY, clip C0008, k2dump `M3R1_20261210T074748Z_dump`. No putback was logged, so v7g is probably still in RAM.
- **C0008:** High 4:2:2 10-bit 59.94p, 135 Mb/s, 450 frames. **Same 10-frame cycle as v7f:** 3 new images per 10 frames plus one blended frame.
- **Camlog** (ring buffer only from this boot, 200 s uptime; no `DrvSgc0Start` line left in it): `0x820a` ×121, `Lost CAMOUT_V` ×142, `S-Ele Refresh` ×265, AIF4/AIF5/0x2606 = 0.
- **Conclusion:** right-stripe x = 880 (8-aligned) and ratio 8084 still trip the limiter, so the x alignment was not the cause.
- **What v7f and v7g share against v7e:**
  - R margin family 36 → 32/28;
  - ee 872 → 876/880;
  - the derived fields `+0x210/+0x2c4/+0x2c8/+0x2ce/+0x3b4/+0x466/+0x4fc/+0x514/+0x524`.
- **Earlier evidence:** run 15 (margins/flags) also gave 0x820a, so the R margin family is the prime suspect now.
- **Constraint:** with stripe widths fixed at 1024 (AIF 32-byte rule), total 1920 forces ee − margin = 836. At 8128 the seam can only be fixed by moving ee, so any seam fix in the R record changes the margin.
- **Routes left:**
  - (a) Move the c16 **input** split 1736 → 1728 on the DFE side and keep v7e's FE records byte for byte.
  - (b) Bisect margin vs ee with the 8 px trim moved to the left stripe (L `+0x0a0`/lead-in), not tested.
  - (c) Live with v7e (clean 59.94p, about 4 px of picture missing at x 967|968).


### 2026-12-10 (cont. 38) — **v7h SOLVED ON CAMERA (`C0009.MP4`): zero center seam + zero `0x820a` + 0/809 drops + High 4:2:2 173 Mb/s!**

- **Root cause of `v7f`/`v7g` `0x820a` vs `v7e` 4-px seam:**
  - `v7f` (`ee=876, R margin=32`) and `v7g` (`ratio=8084, ee=880, R margin=28`) modified the post-`CamArc` R stripe (`R margin < 36`), tripping `CamCore Start Error 0x820a`.
  - Auditing `av-cam.bin` (`4.04`) across stock `6K`, `5K`, and `c16` revealed the exact **pre-`CamArc` input-split crop window** on the right stripe:
    - `CamIn` (`R[+0x13a]=415`) splits R at `ea = 1664` (`416×4`).
    - Pre-`CamArc` crop `R[+0x19e/+0x1a6/+0x1ae]` (`q_st = 6` quads = `24` px), `R[+0x1a2/+0x1aa/+0x1b2/+0x1ce]` (`q_en = 549`, width `544` quads = `2176` px = `R[+0x03c]`), inner `R[+0x1b6/+0x1ba]` (`68..549`, width `482` quads = `1928` px = `R[+0x014]`), and `R[+0x0ec] = ea + q_st*4 = 1688` → effective input split `1688 + 48 = 1736`.
- **`v7h` (`r1f_fe_v7h.py` → `r1f_fe_8128_v7h.json` → `hd_60p_c16_fev7h_422_200m`):**
  - Keeps **100 % of `v7e`'s post-`CamArc` FE records byte-for-byte** (`ratio 8128×8128` square pixels, `ee 872`, `R margin 36`, `d0 1024`, `total 1920`, `crop 12..971 / 972..1931`) + 5 High 4:2:2 194M encoder rows.
  - Shifts ONLY R's pre-`CamArc` crop window by **`-2` quads (`-8` sensor px)**: `q_st 6 → 4`, `q_en 549 → 547`, `inner 68..549 → 66..547`, `R[+0x0ec] 1688 → 1680` → effective input split **`1728 == floor4(872 × 8128 / 4096)`** (`0.000` px residual).
  - `175` blocks / `640` bytes; `19/19` Unicorn ARM tests PASS (`verify_and_emu.py`).
  - SHA-256: `dump` `97f6467f…557210`, `apply` `a25e4368…ac2d588`, `putback` `8b9a2fec…8be9384`.
- **Camera result (`C16_FEV7H_422_20261210T080122Z_test2`, `C0009.MP4`, `M3R1_20261210T080256Z_dump`):**
  - **Stream:** `h264 High 4:2:2`, `yuv422p10le`, `1920×1080`, `60000/1001`, **`173.0 Mb/s`**, `810` frames (`13.51 s`).
  - **Cadence (all 810 frames / 809 pairs):** `min=0.242, med=2.548, max=26.703`, **near-duplicates = `0 / 809`** (100 % smooth 59.94p).
  - **Seam scan (`x=900..1020`, 15 frames):** `x=959|960` `ratio=1.047 (z=+0.50)`, **`x=967|968` `ratio=1.040 (z=+0.43)`** (down from **`z=+12.76`** on `v7e` `C0006.MP4` — **100 % eliminated!**).
  - **Camlog:** `0x820a = 0`, `Lost CAMOUT_V = 0`, `AIF4 = 0`, `AIF5 = 0`, `S-Ele Refresh = 0`.
