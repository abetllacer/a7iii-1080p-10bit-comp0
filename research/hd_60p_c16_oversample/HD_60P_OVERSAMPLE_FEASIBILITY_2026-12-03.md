# Feasibility: Oversampled 1080p 60p (and 50p) on Sony A7 III (2026-12-03)

**Question:** Can we get a true oversampled (zero-line-skipping) `1080p 60p` (or `50p`) mode on the Sony A7 III (`ILCE-7M3` fw `4.04`, IMX410 + BIONZ X DFE) — either full-frame 6K, cropped 4K/5K, or modified vertical binning?

**Short answer:**
- **Full-frame 6K (`6000 × 3376`, `c14`) @ `60p`:** **Physically impossible** — blocked by **two independent hard walls** (IMX410 sensor readout AND BIONZ X DFE `of0`/`trs` bus are ~1.5×–2.2× too slow).
- **APS-C 4K 1:1 (`3840 × 2160`, `c16`, `mode_id 0x4c`) → `1080p 60p` / `50p`:** **FEASIBLE IN HARDWARE — HIGHEST-VALUE UNTESTED CANDIDATE.**
  - Stock `c16` already reads `3840 × 2160` 1:1 (12-bit ADC, zero line-skipping = **4× oversampled 1080p**) in **`13.65 ms` (`73.3 fps` max)** — `3.03 ms` faster than a `59.94p` frame (`16.68 ms`) with **zero sensor register changes**.
  - Its DFE `of0` output bus (`8 px/clk @ 72 MHz`) is only artificially throttled to `27.11 ms` (`H = 880`) in stock 30p firmware; tightening `dfe_trs` to `H = 528` (`59.94p`) or `H = 628` (`50p`) fits inside the frame budget, and total pixel throughput (`518.5 Mpix/s` @ `59.94p`) is **lower than stock 4K 25p PAL (`520.8 Mpix/s`)**.
  - Unlike 4K 60p (which hits the `Imola` encoder's ~`249 Mpix/s` Level 5.1 ceiling; see [`4K60_FEASIBILITY_2026-12-01.md`](4K60_FEASIBILITY_2026-12-01.md)), outputting **`1920 × 1080 60p`** uses only `124.4 Mpix/s` at the encoder — half of the proven `1080p 120p 200M High 4:2:2` rate.

> **Why earlier Test B missed this:** Test B in [`HD_6K_NATIVE_RESEARCH_LOG_2026-12-03.md`](HD_6K_NATIVE_RESEARCH_LOG_2026-12-03.md) concluded *"there is no crop route to a sharper 60p"* because it only tested **stock APS-C HD (`c18`, `mode_id 0x59`)**, which is `1920 × 1080` 2:1 line-skipped. It never tested **`c16` (`mode_id 0x4c`, `3840 × 2160` 1:1 APS-C 4K)** sped up to `50p`/`60p` and downscaled to `1080p` via Pipeline 1.

---

## 1. Sources Verified (Static + Live Camera RAM)

All numbers below come directly from:
1. **`av-cam.bin` (ILCE-7M3 fw `4.04`, base `0x635c6000`):**
   - IMX410 19-column register table (`reglist` @ `0x646f0320`, 229 regs × 24B), `r0001` (`0x64745c0e`), `Vstep` (`0x647458be`), `Y_start` (`0x647459e2`/`0x64745d2a`), `Y_len` (`0x64745902`/`0x64745c76`).
   - 47-slot `ImagerDrvParam_IMX410` tables: `mode_id` (`0x63e20978`, u32), `timing_rom_ntsc` (`0x63e20f58`, stride `0x18`), `timing_rom_pal` (`0x63e213c0`, stride `0x18`), `size_rom` (`0x63e21840`, stride `0x4c`).
   - DFE descriptors: `c14_24p` (`0x646eeed0`), `c14_25p` (`0x646ef4e8`), `c15_30p` (`0x646efc18`), `c16_4K_APSC` (`0x646ef5b0`), `c17_HDFF_30p` (`0x646ef95c`), `c17_HDFF_60p` (`0x646efdd0`).
2. **Live A7 III runtime RAM dump (`M3K2_20261130T170636Z_dump`):**
   - `mem_rt_t1c_0x6460bb60.bin` (exact per-mode sensor readout time in `1/256 ms`).
   - `mem_rt_t14_0x64200000.bin` and `mem_rt_t10_0x64201608.bin`.
3. **Public IMX410CQK specs (sanity cross-check):**
   - 14-bit `6072×4056` max `19.2 fps` (`52.1 ms`); 12-bit max `39.3–40.6 fps` (`24.6–25.5 ms`).
   - Other IMX410 cameras in APS-C 4K 60p: Panasonic S5 = `14.24 ms`, Nikon Z6 II = `14.4 ms`.

---

## 2. Measured Hardware Budgets Across All IMX410 Video Modes

Frame budgets: **`59.94p = 16.68 ms`**, **`50.00p = 20.00 ms`**, **`29.97p = 33.37 ms`**, **`23.976p = 41.71 ms`**.

| Mode / Col | `mode_id` (slot) | Sensor Active (`r0001`, ADC) | Live Sensor Readout (`t1c`) | Max Sensor FPS | DFE `of0` Width (`px/clk`) | Stock `dfe_trs` (`H × V @ 72 MHz`) | Absolute DFE Floor (`0` blanking) | Fits `59.94p` (`16.68 ms`)? |
|---|---|---|---:|---:|---|---:|---:|:---:|
| **`c14` FF 6K** | `0x1f` (slot 28) | `6000 × 3376` (`0x16`, 10-bit) | **`24.62 ms`** (`6302/256`) | `40.6 fps` | `760` clk (`8 px/clk`) | `836 × 3436 = 39.90 ms` (NTSC)<br>`823 × 3436 = 39.28 ms` (PAL) | **`36.27 ms`** | **NO** (sensor +48%, DFE +117%) |
| **`c15` 1.2× 5K** | `0x13` (slot 26) | `5012 × 2820` (`0x18`, 10-bit) | **`17.23 ms`** (`4412/256`) | `58.0 fps` | `632` clk (`8 px/clk`) | `800 × 2854 = 31.71 ms` | **`25.05 ms`** | **NO** (sensor +0.55 ms, DFE +50%) |
| **`c16` APS-C 4K** ⭐ | **`0x4c` (slot 24)** | **`3840 × 2160` 1:1 (`0x1a`, 12-bit)** | **`13.65 ms`** (`3494/256`) | **`73.3 fps`** | **`488` clk (`8 px/clk`)** | `880 × 2218 = 27.11 ms` (throttled!) | **`15.03 ms`** | **YES (`16.27 ms` @ `H=528`)** |
| **`c17` HD FF** | `0x05`/`0x07`/`0x46` (slots 18–20) | `2000 × 1124` (`0x1d`, 12-bit, `Vstep=06` 3:1 skip) | `7.10 ms` (`1818/256`) | `140.8 fps` | `500` clk (`4 px/clk`) | `trs = 0` at 60p (`0x646efdd0`) | `~8 ms` | Stock 60p/120p (line-skipped) |
| **`c18` HD S35** | `0x32`/`0x33`/`0x59` (slots 21–23) | `1920 × 1080` (`0x24`, 12-bit, `Vstep=04` 2:1 skip) | `6.82 ms` (`1747/256`) | `146.5 fps` | `480` clk (`4 px/clk`) | `trs = 0` at 60p | `~7.5 ms` | Stock S35 60p (line-skipped) |

### Why Full-Frame 6K (`c14`) @ `60p` Cannot Be Fixed by Software
1. **Sensor readout wall:** `c14` takes **`24.62 ms`** (`7.292 µs/row`) in live RAM. Even at the IMX410CQK silicon datasheet floor (~`6.16 µs/row`), `3376` rows takes **`20.8 ms`** (`48 fps` max).
2. **DFE `of0` output bus wall:** `dfe_trs` runs at `72 MHz` and transfers at most **`8 px/clk` (`576 Mpix/s` peak)**. Moving `6080 × 3436` (`760 × 3436` clocks) takes **`36.27 ms` minimum** with zero blanking — which is why the A7 III cannot even do full-frame 6K at `30p` (`33.37 ms`), and why `60p` (`1,214 Mpix/s`) exceeds the DFE bus by **2.1×**.

---

## 3. All Viable Possibilities to Test (Ranked by Feasibility)

### Possibility A (PRIMARY): `c16` (`3840 × 2160` 1:1 APS-C 4K, 12-bit) → `1080p 60p` & `50p` ⭐

**What it gives:**
- True **4× pixel oversampling** (`3840 × 2160` 1:1 → `1920 × 1080`, clean 2×2 native integer downscale, **zero line-skipping**).
- **12-bit sensor ADC** (`r60 = 0x36`, vs `10-bit` in `c14`/`c15`), single-channel `rcv0` (`0x63e1c620`: `0xfc0a1244 = 0x020a08f1` → `4176 × 2289`), `img0` (`0x63e1ca88`: `0xfc0a1434 = 0x03cf08af` → `3904 × 2223`).
- `High 4:2:2` `150–194 Mb/s` via Pipeline 1 (`RCV` → `1920 × 1080`) + `IF4`.
- Tradeoff: **`1.56×` APS-C / Super 35 crop**.

**Exact stock vs target numbers for `slot 24` (`mode_id = 0x4c`, `c16`):**
- **Stock `timing_rom_ntsc` (`0x63e20f58 + 24*0x18`):** `SGC = 455 × 2640` (`29.970 Hz`), `DRV = 880 × 1109`.
- **Stock `timing_rom_pal` (`0x63e213c0 + 24*0x18`):** `SGC = 525 × 2740` (`25.026 Hz`), `DRV = 880 × 1109`.
- **Compare stock HD 60p/50p (`slot 20`, `mode_id = 0x46`):**
  - NTSC `59.94p`: `SGC = 455 × 1320` (**exact half** of `2640`!).
  - PAL `50.00p`: `SGC = 525 × 1370` (**exact half** of `2740`!).
- **Stock `c16` `dfe_trs` (`0x63e1ed74`, referenced by `0x646ef5b0 + 0x4c`):**
  - `0xfc0a1520 = 0x036f08aa` → `H = 0x36f + 1 = 880` clocks/line, `V = 0x8aa = 2218` lines (`27.11 ms`).
  - `0xfc0a1524 = 0x02a7 = 679` (`H - 201`).
- **Target `dfe_trs` timing:**
  - **`50p` PAL (safe first bring-up, `20.00 ms` budget):** `H = 628` (`488` active + **`140` blanking clocks**, `r1524 = 427`) → **`19.35 ms`**, ISP load **`432.6 Mpix/s`** (17% below stock 4K 25p PAL!).
  - **`59.94p` NTSC (`16.68 ms` budget):** `H = 528` (`488` active + **`40` blanking clocks**, `r1524 = 327`) → **`16.27 ms`**, ISP load **`518.5 Mpix/s`** (**still below stock 4K 25p PAL's `520.8 Mpix/s`**!).
  - **Optional fallback if `H_blank = 40` is too tight for `59.94p`:** trim `~40` OB/margin lines (`V: 2218 → 2178`) to raise `H` to `540` (`H_blank = 52`, `16.34 ms`), OR test `trs = 0` bypass (like `c17_HDFF_60p` `0x646efdd0` where `trs = 0` streams direct without DFE retiming, since sensor readout is already `13.65 ms`!).
- **`Sequence_Movie` (`0x63934dd6`):** already recognizes `0x4c` as a 4K-readout mode (`[r4+0xd2c] = 2`, same class as `0x1f` and `0x13`).

**Key unknowns to audit offline and test on camera:**
1. **Minimum `dfe_trs` `H_blank` (or `trs = 0` direct streaming):** Stock `c14` PAL uses `H_blank = 63` (`823 - 760`). Testing `50p` (`H_blank = 140`) or `trs = 0` vs `59.94p` (`H_blank = 40`) will immediately isolate whether `H_blank` has a hardware floor.
2. **Runtime `ImagerDrvParam` consistency (`t14`, `t10`, `t1c`):** Changing `slot 24` `SGC` (`2640 → 1320`) and `DRV_H` (`880 → 528`) must stay consistent across `timing_rom`, live RAM `t14` (`0x64200000 + 24*0x78`), `t10` (`0x64201608`, exposure/shutter derived byte), `t1c` (`0x6460bb60`), and `dfe_trs` (`0x63e1ed74`).
3. **Pipeline 1 (`RCV` + `IF4`) 4K→1080p downscaler at `60p`:** Proven at `24p` (`486 Mpix/s` active) and `30p` (`424 Mpix/s` active); `c16 @ 59.94p` is `497 Mpix/s` active — right at the proven envelope, needs live camera verification.
4. **Clean 60p-only mode-selector routing (`0x63937cbc` / `0x63937ebc`):** Must route **only** the HD `60p` (or `50p`) rate code to `0x4c` without touching 24p/30p/120p or stills (avoiding the shared-selector freeze seen in `hd_6k_native_2430_test` v1).

---

### Possibility B (FULL-FRAME): `c17` with Modified Vertical Step (`Vstep 0x06 → 0x04`, `2000 × 1688` FF @ `60p`)

- **Idea:** Stock full-frame HD 60p (`c17`, `r0001 = 0x1d`) does `3:1` vertical skipping (`Vstep = 0x06`, `2000 × 1124`, `7.10 ms`). Changing `Vstep` from `0x06` (`3:1`) to `0x04` (`2:1`) would read `2000 × 1688` across the **full-frame width** (+50% vertical sampling, noticeably reduced aliasing/stair-stepping).
- **Hardware budget:** Sensor ~`10.8 ms` (`< 16.68 ms`), DFE ~`13.4 ms` (`< 16.68 ms`). Fits `59.94p` in theory.
- **Difficulty / Risk (HIGH):**
  - Requires IMX410 silicon to honor `Vstep = 0x04` when `r0001 = 0x1d` (unverified — `r0001` may hard-lock internal vertical skipping or timing).
  - Requires rewriting the entire DFE height chain (`rcv0`, `lnk0`, `img0`, `of0`, `mux0`) + `size_rom` + mode-init scaler/validity checks (same K2 open-gate complexity class that hit `0x63935730`).
  - Horizontal resolution remains `2000 px` (unlike `c16`'s true `3840 × 2160` 1:1).

---

### Possibility C (FULL-FRAME `50p` PAL ONLY): `c14` with `Vstep 0x02 → 0x04` (`6000 × 1688` FF @ `50p`)

- **Idea:** Half-vertical-rate full-frame 6K (`6000 × 1688` instead of `6000 × 3376`).
- **Hardware budget:** Sensor ~`12.4 ms`, **DFE minimum `760 × 1720 / 72 MHz = 18.16 ms`**.
- **Verdict:** **Cannot fit `59.94p` (`16.68 ms`)** because `18.16 ms > 16.68 ms`. Only theoretically fits **`50p` PAL (`20.00 ms`)**, and still requires K2-level DFE height rewrite + unverified `Vstep = 0x04` on `r0001 = 0x16`. Lower priority than Possibility A.

---

### Possibility D (SPECULATIVE PROBE): Undocumented IMX410 `r0001` Modes (`0x17, 0x19, 0x1b, 0x1c, 0x1e..0x23`)

- **Observation:** The IMX410 register table's `r0001` (`0x64745c0e`) mode selector has unused numeric gaps (`0x17`, `0x19`, `0x1b`, `0x1c`, `0x1e..0x23`) between the documented modes (`0x16` = 6K, `0x18` = 5K, `0x1a` = 4K APS-C, `0x1d` = HD FF, `0x24` = HD S35).
- **Theory:** If IMX410 silicon contains an undocumented `2×2` full-frame binned readout (`3000 × 1688`), it would run at ~`11 ms` sensor / ~`9.1 ms` DFE — fitting full-frame `60p` easily.
- **Verdict:** Purely speculative; zero references in `av-cam.bin`. Only worth exploring after Possibility A is tested.

---

## 4. Planned Test Sequence (Offline First, Zero Hardware Risk)

1. **Offline Firmware Audit for Possibility A (`c16` @ `50p` / `60p`):**
   - Trace all readers of `slot 24` (`0x4c`), `dfe_trs` (`0x63e1ed74`), `0x646ef5b0`, `t14`/`t10`/`t1c`, and `Sequence_Movie` (`0x63934dd6`) + `0x63d42224`.
   - Trace the exact `60p` (and `50p`) rate-code branch in `0x63937cbc` / `0x63937ebc` (verify every caller and every rate code to prevent shared-selector freezes).
   - Check whether `c16` with `trs = 0` (direct streaming like `c17_HDFF_60p`) or patched `dfe_trs` (`H = 628` for `50p`, `H = 528` for `59.94p`) is cleaner and safer.
2. **Offline Verification:**
   - Build a RAM-only prototype kit (hardened m3og helper: stock/target check, read-back, final all-block gate, undo on failure; `G+0x3c` read-only; never touch `0x635d6106`/`0x63957d66`/`0x63957fe2`).
   - Run static `verify_patch.py`, unit tests, and Unicorn emulation on every patched code path.
3. **Camera Bring-Up (Staged):**
   - **Stage 1 (`c16` @ `50p` or `59.94p`):** Verify live view + clean `1920 × 1080` recording, frame cadence (zero dropped/duplicated frames), and decode errors = `0`.
   - **Stage 2 (Sharpness & Chroma Measurement):** Compare `c16 → 1080p 60p` against stock `1080p 60p` (and `v3` line-skipped `60p`) on a tripod detail target + chroma chart (`research/tenbit/chroma_chart/`).
   - **Stage 3 (Fallback if `c16` hits a hard ISP/downscaler limit):** Evaluate Possibility B (`c17` `Vstep = 0x04`) or Possibility D (`r0001` probe).

---

## 5. Deep `av-cam.bin` Trace Results for Possibility A (`c16` @ `60p` / `50p`, 2026-12-03)

Full ARM Thumb-2 disassembly (`llvm-objdump`) and live RAM cross-checks completed. Every address and formula below is directly verified in `av-cam.bin` (`4.04`) and `M3K2_20261130T170636Z_dump`.

### 5.1 Surgical Mode Routing: `APS-C/Super 35mm = On` + `XAVC S HD 60p/50p` Only!

Traced the complete movie mode-selection call graph:
- **Main movie REC dispatcher (`0x63933b1c`):**
  - `rate == 2` (`25p/30p`) → `0x63937d90` (3 callers)
  - `rate == 3` (`24p`) → `0x63937cbc` (3 callers)
  - `rate == 4` (`60p/50p`) or `5` (`120p/100p`) → **`0x63937ebc`** (**ONLY 1 caller: `0x63933b62`**)
    - Inside `0x63937ebc`: `rate == 4` returns `0x46` (`0x63937edc`, `0x63937ef0`, `0x63937f0e`); `rate == 5` returns `0x47` (`0x63937f06`).
- **APS-C / Super 35mm remapper (`0x63933290` → `0x63d42290`):**
  - `0x63933290` (called by REC `0x63933c62` and standby `0x63933556`/`0x639335aa`/`0x639335d4`) checks `r0 == 0x46` at `0x639332b4` (setting `[r4+0x19] = 1` **before** remapping), then if `APS-C/Super 35mm == On` (`[sp+#0x48] != 0`) calls **`0x63d42290`** (**ONLY 1 caller: `0x639332c2`**):
    - `0x05 → 0x32` (`0x63d42336`), `0x07 → 0x33` (`0x63d422ba`)
    - `0x13 → 0x4c` (`0x63d4234e`), `0x1f → 0x4d` (`0x63d422dc`)
    - **`0x46 → 0x59` (`0x63d42352`: `59 20` = `movs r0, #0x59`)**
    - `0x47 → 0x5a` (`0x63d422f4`)
- **Why patching `0x63d42352` (`59 20` → `4c 20`, 2 bytes!) is ideal:**
  1. **Zero collateral damage:** fires **exclusively** for `APS-C/Super 35mm = On` + `XAVC S HD 60p/50p` during movie recording.
  2. **Built-in menu toggle:** `APS-C/Super 35mm = Off` keeps Full-Frame HD 60p (`0x46`) 100% stock; `APS-C/Super 35mm = On` engages `0x4c` (`c16` 4K APS-C 1:1 → 1080p 60p).
  3. **Live-view standby stays stock & safe:** standby (`0x63933d72 → 0x63d42224`) returns `0x05` (not `0x46`), which maps to stock S35 HD `0x32` until REC is pressed.
  4. **Camera framing, IBIS focal length, and AF area** already match `c16`'s exact `1.56×` APS-C sensor window when `APS-C/Super 35mm = On`.
  5. **24p (`0x07`/`0x1f`), 30p (`0x05`/`0x13`), 120p (`0x47`/`0x5a`), APS-C 4K 24p (`0x4d`), and stills** are completely untouched.

### 5.2 Proof of 100% Slave-Sync IMX410 Sensor Operation (Zero Sensor / Geometry Patches!)

- `slot 24` (`0x4c`, APS-C 4K 29.97p/25p) and `slot 25` (`0x4d`, APS-C 4K 23.976p) share the **exact same `c16` column in `reglist` (`0x646f0320`)** and the **exact same DFE descriptor (`0x646ef5b0`)**.
- All 26 differing rows between `c16` and `c17` in `reglist` are sensor readout geometry/ADC/Vstep — **zero frame-rate registers exist in `reglist`**. The IMX410 runs in slave sync (`XVS`/`XHS` driven directly by `DrvSgc0` from `SGC_H × SGC_V`).
- Because `c16` keeps its native `3840 × 2160` geometry unchanged, **zero edits** are needed to `reglist`, `fe_rec` (`0x63e0f718`/`0x63e10198`), `dfe_rcv0`, `dfe_lnk0`, `dfe_img0`, `dfe_of0`, `dfe_mux0`, `size_rom`, or `dfe_drv` — completely bypassing K2's height/scaler validity stops (`0x63935730`).

### 5.3 Exact Disassembled Formulas for All 6 Runtime Timing Tables (`0x637b4a90` → `0x637b5b14`)

`ImagerDrvParam_Init` (`0x637b2dd0`) passes all ROM and RAM tables to `0x637b4a2c`; per-slot updates run `0x637b4a90` → `0x637b5b14`, which calls four exact builders:
1. **`0x63ced75a` (`t10`, base `0x64201608`, stride `0x30`):**
   - `t10[slot]+0x25 = 0x18` (`24`)
   - **`t10[slot]+0x24 = round(24.0f * DRV_H / SGC_H)`** (verified exact across all slots: `slot 24` `880/455*24 = 46 = 0x2e`; `slot 26` `800/440*24 = 44 = 0x2c`; `slot 28` K2 `707/525*24 = 32 = 0x20`; `slot 20` `455/455*24 = 24 = 0x18`).
2. **`0x63ced824` (`t14`, base `0x64200000`, stride `0x78`):**
   - `+0x08 = SGC_H`, `+0x0c = SGC_V`, `+0x68 = DRV_H` (or `SGC_H` if `DRV_H == 0`), `+0x6c = DRV_V` (or `SGC_V` if `DRV_H == 0`).
3. **`0x635ca230` (`t18` base `0x641fece8`, `t40` base `0x641ff674`, stride `0x34`):**
   - For 4K readout slots (`VdNum = 1`, `r5[+1] = 1`, unlike HD slots where `r5[+1] = 2`):
     - `+0x10` (`u16`) = `SGC_V - 1`
     - `+0x18`, `+0x1a` (`u16, u16`) = `SGC_V`, `SGC_V`
     - `+0x24` (`u32`) = frame period in `1/256 µs` (`0x008256ab` at `29.97p` → `0x00412b56` at `59.94p`, exact match to `slot 18`!).
4. **`0x635ca440` (`t1c` base `0x6460bb60`, `t44` base `0x6460b80a`, stride `0x12`):**
   - `+0x00` (`u16`) = frame period in `1/256 ms` (`8542` at `29.97p` → `4271` at `59.94p`).
   - `+0x04` (`ro_a`) and `+0x0e` (`ro_b`) stay **`3494` (`13.65 ms`)** — sensor readout time does not change.

### 5.4 Complete `dfe_trs` Comparison (`0x63e1ed74`, 35 register pairs)

All 35 registers in `c16_dfe_trs` (`0x63e1ed74`) are **byte-identical** to `c14_24p` (`0x63e19cc8`), `c14_25p` (`0x63e16d68`), and `c17_30p` (`0x63e1c230`) except for three values:
- `[3]` (`0x63e1ed74 + 0x1c`, reg `0xfc0a1520`): `((H - 1) << 16) | V` — stock `0x036f08aa` (`H = 880`, `V = 2218`).
- `[4]` (`0x63e1ed74 + 0x24`, reg `0xfc0a1524`): horizontal trigger `H - 201` — stock `0x000002a7` (`679`). **Note:** K2 `test21` left `0xfc0a1524 = 635` because `635 < 707`, but for `c16` (`H = 528` or `628`) stock `679 > H`, so `0xfc0a1524` **must** be lowered to `H - 201` (`327 = 0x147` for `59.94p`, `427 = 0x1ab` for `50p`).
- `[18]` (`0x63e1ed74 + 0x94`, reg `0xfc0a1564`): `V << 16` — stock `0x08aa0000` (unchanged).

### 5.5 Candidate Minimal First-Bring-Up Patch Map (`c16` @ `59.94p` NTSC, `comp=1` Stock YC!)

Starting Stage 1 with **`comp=1` (stock YC compression, proven real 4:2:2 in `hd_120p_422_200m` with zero `comp=0` non-determinism)** eliminates all `VFX`/`AIC`/`SAIC`/`IF4` variables on the first bring-up:

| # | Block | VA | Len | Stock (`29.97p`) | Target (`59.94p`, `H=528`) | Notes |
|---|---|---|---:|---|---|---|
| 1 | `pipe1_flag_getter_ret1` | `0x63957624` | 4 | `01 4b 7b 44` | `01 20 70 47` | Proven T1 (`RCV` → `1920×1080`) |
| 2 | `s35_60p_mode_id_c16` | `0x63d42352` | 2 | `59 20` | `4c 20` | `APS-C = On` + HD 60p/50p → `0x4c` (`c16`) ONLY |
| 3 | `timing_rom_ntsc_24_sgcv` | `0x63e2119c` | 4 | `50 0a 00 00` (`2640`) | `28 05 00 00` (`1320`) | `SGC_V`: `29.97p → 59.94p` |
| 4 | `timing_rom_ntsc_24_drvh` | `0x63e211a4` | 4 | `70 03 00 00` (`880`) | `10 02 00 00` (`528`) | `DRV_H`: `27.11 ms → 16.27 ms` |
| 5 | `t14_24_sgcv` | `0x64200b4c` | 4 | `50 0a 00 00` (`2640`) | `28 05 00 00` (`1320`) | Live RAM `t14[24]+0x0c` |
| 6 | `t14_24_drvh` | `0x64200ba8` | 4 | `70 03 00 00` (`880`) | `10 02 00 00` (`528`) | Live RAM `t14[24]+0x68` |
| 7 | `t10_24_der` | `0x64201aac` | 1 | `2e` (`46`) | `1c` (`28`) | `round(24 * 528 / 455) = 28` |
| 8 | `t18_24_sgcv_m1` | `0x641ff1d8` | 2 | `4f 0a` (`2639`) | `27 05` (`1319`) | Live RAM `t18[24]+0x10` |
| 9 | `t18_24_sgcv_pair` | `0x641ff1e0` | 4 | `50 0a 50 0a` | `28 05 28 05` | Live RAM `t18[24]+0x18..+0x1a` |
| 10 | `t18_24_period` | `0x641ff1ec` | 4 | `ab 56 82 00` | `56 2b 41 00` | `16.683 ms` (`1/256 µs`) |
| 11 | `t40_24_sgcv_m1` | `0x641ffb64` | 2 | `4f 0a` (`2639`) | `27 05` (`1319`) | Live RAM `t40[24]+0x10` |
| 12 | `t40_24_sgcv_pair` | `0x641ffb6c` | 4 | `50 0a 50 0a` | `28 05 28 05` | Live RAM `t40[24]+0x18..+0x1a` |
| 13 | `t40_24_period` | `0x641ffb78` | 4 | `ab 56 82 00` | `56 2b 41 00` | `16.683 ms` (`1/256 µs`) |
| 14 | `t1c_24_period` | `0x6460bd10` | 2 | `5e 21` (`8542`) | `af 10` (`4271`) | `16.68 ms` (`1/256 ms`); `ro_a`/`ro_b` stay `3494` |
| 15 | `t44_24_period` | `0x6460b9ba` | 2 | `5e 21` (`8542`) | `af 10` (`4271`) | Live RAM `t44[24]+0x00` |
| 16 | `c16_dfe_trs_h` | `0x63e1ed92` | 2 | `6f 03` (`879`) | `0f 02` (`527`) | `0xfc0a1520` hi-16 = `H - 1` |
| 17 | `c16_dfe_trs_trig` | `0x63e1ed98` | 2 | `a7 02` (`679`) | `47 01` (`327`) | `0xfc0a1524` = `H - 201` |
| 18–22 | `hd_60p_50m_avc422` (optional in Stage 1, or keep stock 50M first!) | `0x63e34461` / `474` / `478` / `480` / `0x63e38b84` | — | stock L4.2 4:2:0 50M | High 4:2:2 L4.2 194M | Already verified on camera in `v3`! |

*(For **PAL `50p`** variant: `SGC_V = 1370` (`0x55a`), `DRV_H = 628` (`0x274`), `t10_der = 29` (`0x1d`), `dfe_trs H-1 = 627` (`0x273`), `r1524 = 427` (`0x1ab`), `avc_start = 0x63e344c5`, `create_ch = 0x63e38bac`.)*

### 5.6 Remaining Minor Checks Before Building the Kit
1. **`c16` sub-SGC (`0x646ef5b0 + 0x54` → `0x63e17994`, reg `0xfc0ab520`):** Verified `0xfc0ab520 = 0x01c60a4f` (`454, 2639` → `455 × 2640`) and `0xfc0ab564 = 0x08aa0000` (`2218`). At `72 MHz`, `455` clks/line = `6.3194 µs/row` (exact IMX410 `c16` row time!), `455 × 2218 / 72 MHz = 14.016 ms`, and `455 × 2640 / 72 MHz = 16.6833 ms` (**exact `59.940 Hz` lock already built into stock ROM!**). Zero edits needed to `0x63e17994`.
2. **`of0` (`0xfc0ad620`) and `of1` (`0xfc0af620`):** `of0 = 488 × 2218`, `of1 = 492 × 2210`; both are strictly below `H = 528` (`40` and `36` blanking clocks respectively).
3. **`0x63954176` / `0x63d43b78` and `[r4+0x305]`:** Checked callers — `0x639543d0` is an HFR mode-change detector and `[r4+0x305]` is an optional feature enable; neither blocks 60p.

---

## 6. Stage 1 Kit Built & Verified Offline: `hd_60p_c16_oversample_test` (2026-12-03)

- **Location:** `research/tenbit/hd_60p_c16_oversample_test/` (**not pushed to GitHub; not yet run on camera**).
- **Design:** `22` blocks (`69` bytes), RAM-only, `comp = 1` (stock YC compression, proven real 4:2:2), `G+0x3c` read-only guard, 6 identity context anchors (including NTSC `slot 24` check), full rollback on failure.
- **Pinned SHA-256:**
  - `libJit_hd60_c16_dump.so`:    `52d5b3ad7daddde9c46ae5e9369de8070c37c83e1b63ccf139e89bc5795fb125`
  - `libJit_hd60_c16_apply.so`:   `3dd263ddf8adf7762dffc2894ded58e2cc959c97af1fabd48f434313d401e7ca`
  - `libJit_hd60_c16_putback.so`: `a18ca03e6ea8e39f14404049e2df955acaba1d775f2ad865960c94eb81bb1c42`
- **Offline verification (all PASS):**
  - `verify_patch.py`: **PASS** (`22/22` blocks verified against `av-cam.bin` + live NTSC `M3K2` RAM dump, `6/6` context anchors OK, T1 PASS, Capstone disassembly OK, timing math invariants OK, `0` forbidden hits).
  - `test_hd60_c16.py`: **4/4 OK** (SHA pins, dry-run, wrapper dry-run, parser).
  - `test_hd60_c16_emu.py`: **10/10 OK** (Unicorn ARM emulation of `dump`/`apply`/`putback`, strict write-isolation check, `G+0x3c` guard refusal, PAL context refusal, write/read-back fault injection + rollback, mid-run `G+0x3c` catch, plus direct Thumb-2 emulation of patched `0x63d42290` & `0x63957624`).
  - `run_hd60_c16.sh {dump,apply,putback} --dry-run`: **PASS**.
- **Fallback variants ready if `H = 528` (`40` blanking clocks) hits DFE sync errors on camera:**
  - **Variant B:** `c16` with `trs = 0` (`0x646ef5fc = 0`, `DRV_H = 455`, `DRV_V = 1320`, `t14[25] = 9`, direct streaming like `c17_HDFF_60p`).
  - **Variant C:** `c16` @ `50p` PAL (`SGC = 525 × 1370`, `DRV_H = 628`, `140` blanking clocks, `avc_start 0x63e344c5`, `create_ch 0x63e38bac`).

---

## 7. FIRST & SECOND CAMERA RUNS — FALSE POSITIVE CAUGHT BY 50M CONTROL! (2026-12-03)

**CRITICAL CORRECTION (caught by the `50M` bitrate-matched control test in `clips_compare/scene8_c16_60p_proof/`):**
- **v1 (`0x63d42352: 0x59 → 0x4c`) NEVER actually switched `60p` to `c16`!**
- **Proof on locked WD Black HDD label (`y=120..520, x=740..1120`, exact same `1/125` manual exposure):**
  - `C0001` (Stock APS-C 60p `50.6M`): `meanY = 138.46`, **`grad = 64.40`, `lap = 79.21`**
  - `C0002` (Stock APS-C 4K 24p `98.0M`, downscaled to 1080p): `meanY = 137.95`, **`grad = 167.01`, `lap = 357.81`** (true `c16` optical ceiling!)
  - `C0003` (v1 17-block `50.6M` Take 1): `meanY = 139.15`, **`grad = 65.04`, `lap = 81.50`** (**identical to stock `C0001`!**)
  - `C0004` (v1 17-block `50.9M` Take 2): `meanY = 138.41`, **`grad = 65.59`, `lap = 81.81`** (**identical to stock `C0001`!**)
  - `C0005` (v1 22-block `182.0M High 4:2:2`, `59.059 s`, `3540` frames, `0` decode errors): `grad = 49.25` (also soft; slight focus/position nudge on battery pull).
  - `C0006` (`24p 50M`): clean (`300` frames, `0` errors). **`120p` failed to record** while v1 was active!
- **Root cause proven by `0x63933b22` `tbb` + `0x63d42224` disassembly:**
  - `rate_code = 4` (`0x63937ebc` → `0x46` → `0x63d42352` → `0x59`) is **`120p` (`119.88 Hz`, `t1c = 8.34 ms`)** — NOT `60p`! That's why patching `0x63d42352` broke `120p` (trying to run `13.65 ms` `c16` at `120p`) and left `60p` completely untouched on stock `c18`! (The Scene 7 `+25%` laptop-screen difference was purely the `175M 4:2:2` vs `50M 4:2:0` bitrate confound.)
  - **`rate_code = 0 / 1` (`60p / 50p`)** goes to **`0x63933b68` → `0x63d42224(r0 = APS-C_flag)`**:
    - `APS-C = Off` (`r0 == 0`) → `0x63d4228c: movs r0, #0x05` (`slot 18`, `t1c = 16.68 ms` = `59.94 Hz`)
    - **`APS-C = On` (`r0 != 0`) → `0x63d42274: movs r0, #0x32`** (`slot 21`, `t1c = 16.68 ms` = `59.94 Hz`)!
- **True v2 target site:** **`0x63d42274` (`32 20` → `4c 20`)** instead of `0x63d42352`! Restores `120p` (`0x59`) to 100% stock, keeps `APS-C = Off` FF 60p (`0x05`) 100% stock, and routes `APS-C = On` 60p (`0x32`) to `c16` (`0x4c`)!

---

## 8. THIRD CAMERA RUN (v2) — LIVE `c16` ENGAGED + `OutSGC` / `TrsSGC_sub` ROOT CAUSE → v3 (2026-12-03)

- **Camera Run 3 (`hd_60p_c16_50m_control` v2, 17 blocks @ `0x63d42274`):**
  - Switching `APS-C/Super 35mm` from `Off` (Full-Frame `0x05`) to `On` (`0x4c` = `c16`) immediately engaged `c16` live in Movie Standby, produced a **glitchy live view**, and **crashed the camera** (proving `0x63d42274` is indeed the real APS-C `60p` selector!).
- **Exact root cause found by auditing ALL 6 movie DFE descriptors in `av-cam.bin` (`4.04`):**
  - `c16` (`0x646ef5b0`, `3904×2219`) is the **ONLY** movie DFE descriptor in the entire firmware with three extra sub-blocks (`of1` @ `+0x30`, `OutSGC` @ `+0x34`, `TrsSGC_sub` @ `+0x54`; `c14`/`c15`/`c17`/`c18` all have `0` in those slots!):
    1. **`OutSGC` (`0x63e17320`, `0xfc0a7c20/24/28/2c`)** — **MISSED IN v2! Guaranteed frame overrun!**
       - Stock `H = 818` (`0x0332`), `V = 2209` (`0x08a1`) → **`818 × 2209 / 72 MHz = 25.10 ms > 16.683 ms`** (+8.42 ms overrun on EVERY 59.94p frame → `OutSGC: Last frame is not started.` @ `0x63efe1cf`!).
       - **v3 fix (4 blocks):** `0x63e17336`, `0x63e1733c`, `0x63e17346` (`818 → 528` = `0x0210`), `0x63e1734e` (`802 → 512` = `0x0200`) → **`528 × 2209 / 72 MHz = 16.20 ms < 16.683 ms`** (`528 > 492` of `of1`, matching `TrsSGC0` and `l54`'s `528`).
    2. **`TrsSGC_sub` (`0x63e17994`, `0xfc0ab520`)** — **0.000 ms margin at 59.94p!**
       - Stock `H = 454` (`455`), `V = 2639` (`2640`) → `455 × 2640 / 72 MHz = 16.6833 ms` (0.000 ms margin vs `16.6833 ms` `XVS`), while active height `0xfc0ab564` is already `2218` (same as `TrsSGC0`).
       - **v3 fix (1 block):** `0x63e179b0` (`2639 [0x0a4f] → 2218 [0x08aa]`) → **`455 × 2218 / 72 MHz = 14.02 ms < 16.683 ms`** (`2.67 ms` margin).
    3. All other `c16` DFE tables (`rcv0`, `lnk0`, `img0`, `of0`, `of1`, `mux0`, `TrsSGC0`, `l54`) audited and confirmed within `16.68 ms`.
- **v3 Built & Offline-Verified (`hd_60p_c16_50m_control/`, 22 blocks, 61 bytes, 6 context checks):**
  - `libJit_hd60_c16_50m_dump.so`:    `bac06f32878df5559def1acfc9f8bf32334180a8ee2b72e431baa173acf960e4`
  - `libJit_hd60_c16_50m_apply.so`:   `74e7769e5fcc32ffa2852fe4d044078359c23729c9d60bf04d2d11457d1a4519`
  - `libJit_hd60_c16_50m_putback.so`: `f6bf28ec8bb19ed5f66c533194f29dc53d718e49fcfcc2ebcedb448917cf1f91`
  - `verify_and_emu.py`: **PASS (`0.089 s`)** — `dump` / `apply` / `putback`, `G+0x3c == 00`, Imola 50M rows untouched, exact 32-bit `OutSGC` + `TrsSGC_sub` register verification, and Unicorn Thumb-2 emulation of `0x63d42224(1) → 0x4c`, `0x63d42224(0) → 0x05`, `0x63d42290(0x46) → 0x59`.





