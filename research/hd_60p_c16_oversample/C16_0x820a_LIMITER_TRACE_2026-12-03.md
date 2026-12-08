# c16 `CamCore Start Error 0x820a`: rate-limiter trace (offline, 2026-12-03)

Context: split tests A and A2 showed that changing the sensor drive `DRV_H` (880→528, der 46→28) and/or the DFE transfer `TrsSGC0` is enough to trip 0x820a, with stock frame timing and stock OutSGC. This note traces the check behind the error.

## The check
- `0x63cca7a2` → `0x63cd1d08`: reads ISP MMIO `+0x47c` bit 0 (`0x63cd1cae`); set → `0x820a`. Cleared by writing 0 (`0x63cd1d1a`).
- Same block: `+0x470` limiter enable, `+0x474` limiter value (1/256 units), `+0x478`, `+0x47c` status. Set up by `0x6377e764`.

## Limiter formula (`0x6377e764`)
- `L = MMIO[+0x42c] bits 16..29`. `+0x42c` has getters only (`0x63cd1c14`, `0x63cd1c1e`), no setter → a hardware-computed size readback.
- `T = cfg[+0x98] / clk_MHz`. `clk_MHz` = global `0x641f735c` (GOT `0x647538b4 + 0x5d20`), written at `0x63780450` from `cfg[+0x34]` (u16), which that code compares with 24 / 54 / 72 → a clock in MHz. So **`T` is a time in µs and `cfg[+0x98]` is a period in clock ticks.**
- Flag `r7 != 0` (from `!obj[+0x71]`): `val = ceil(1.2 · 256 · L / (192·T − 64))`, clamped to `[0x80, 0xff]`, limiter ON. Else: `ceil(256·L/(192·T − 40))`, capped at 0xff, limiter OFF.
- Second use (`0x6377eb24`): `192 · (cfg[+0x98] + cfg[+0xa0 if <0]) / clk_MHz` (×2 if flag) → MMIO `+0x360` hi.
- Reading: `192·T` = ISP cycles available per period (192 MHz?), `L` = pixels or lines in it, `val/256` = required duty. The clamp at 0xff means the limiter can't allow more than ~1.0. **If the period shrinks while L stays the same, the required duty exceeds the clamp and `+0x47c` bit 0 latches → 0x820a.** This fits "DRV_H lower → fails at both 528 and 628".

## Where `cfg` comes from (unfinished)
- Callers: `0x63cca8ca` (from `0x63ccc938`) and `0x63ccb1ba` (from `0x6377c36a`, `0x6377cdf2`, `0x63ccb6fe`, `0x63ccc362`, `0x63ccc452`, `0x63ccc9ec`). `cfg` is passed down from higher CamCore code.
- `0x63d4341e` is a field-by-field copy constructor of a struct with this exact layout (`+0x98` u32, `+0x9c` u32, `+0xa0..+0xa4` bytes), right next to the c16 mode selector `0x63d42274`. So the config is built in the sensor-mode code.
- The timing tables are reached only through the IMX410 driver-parameter object (constructor `0x637b2dc0`, table pointers at `obj+0x3b0`); the GOT holds t14 (`+0x494c`) and t18 (`+0x5c18`) only for that constructor. Whatever turns `DRV_H` into `cfg[+0x98]` goes through that object's methods.
- The dumped CamCore state (`0x640e0998`, 15.6 KB) holds no DRV_H-scaled field and no limiter result, so the limiter object lives elsewhere.

## What would fix it (hypothesis)
Keep the limiter's required duty ≤ 0xff at the shorter line period: either the ISP input (`L`) is smaller for c16→1080p than the firmware assumes, or `cfg[+0x98]` must keep the stock period while the sensor runs faster. Both need the real numbers first.

## Next
1. Find the IMX410-driver method that returns `DRV_H`/`der` and follow it to the store of `cfg[+0x98]` (offline).
2. Or a read-only RAM probe that finds the limiter object by content and prints `cfg[+0x98]`, `cfg[+0x34]`, `obj[+0x70/+0x71/+0xa8]` in stock c16 vs split A. Reading the ISP MMIO directly is **not** planned (possible read side effects).

## Trace pass 2 (same day): where DRV_H becomes the limiter period, still open

Tried, no link found yet:
- **t14 readers:** the only GOT user of t14 (`+0x494c`) is the IMX410 param constructor `0x637b2dc0`. No code found that indexes `t14` with stride 0x78 and loads `+0x68` (scanned the `mov #0x78; mul` and `rsb …lsl #4; lsl #3` forms). DRV_H is read through a pointer to the entry, so a pattern scan can't find it.
- **`[DrvSgc0Start]` logger** `0x637a35bc` (caller `0x637a4738`): prints SGC H/V from the DFE driver's own struct (`+0x38/+0x3c`), not DRV_H.
- **`+0x98` writers near the mode selector** (`0x63d411f6`, `0x63d43264`): other struct types (constant tables / pointer setup). The copy constructor `0x63d4341e` (one caller, `0x63d43948`) only copies.
- **Limiter object** (`r4` in `0x6377e764`): `[obj+4]` = ISP MMIO base (`0x63ccce08`). Init `0x63780418` sets `+0x10..+0x1c = 1`, `+0x20 = 5`, `+0x24/+0x28 = 1`; that signature is not in any dumped RAM block, and no `0xf30xxxxx` pointer is in the dumps either. The object lives in RAM we have never dumped.
- **Divisor global** `0x641f735c` is set at `0x63780450` from `[cfg2+0x34]` (u16, compared with 0x18/0x36/0x48 = 24/54/72) → confirmed clock MHz.

Working assumption (unproven): `cfg[+0x98]` = line period in 72 MHz ticks, i.e. DRV_H itself. Then the limiter passes only while `1.2·L ≤ 192·DRV_H/72 − 64`:
- DRV_H 880 → L ≤ 1902; 628 → L ≤ 1342; 528 → L ≤ 1120.
- If L ≈ 1920 (output width) stock c16 would already be at the edge; if L ≈ 1080–1300, 628 would pass. Neither fits all results cleanly, so the assumption or L is wrong. The real values are needed.

Recommended next: a **read-only** RAM probe (same pattern as `4k_ctx_probe`) that scans RTOS RAM for the limiter object by content (`[+4]` = ISP base, `+0xa4` flag byte, `+0xa8` value in 0x80..0x100) and prints it in stock c16 30p and in split A. That gives `+0xa8` (the clamped value) directly. Static tracing could continue, but each layer so far has been a C++ object indirection.

## Probe
Built as `c16_limiter_probe/` (read-only). See handoff §15.
