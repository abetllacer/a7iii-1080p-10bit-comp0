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

Sessions (`camera_private/` (not published)):
- A `CAMCORE_DUMP_20261209T025615Z` = stock APS-C HD 60p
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
