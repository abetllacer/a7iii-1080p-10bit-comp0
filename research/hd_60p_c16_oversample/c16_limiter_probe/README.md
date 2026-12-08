# c16 ISP rate-limiter probe (read-only, NTSC)

Finds the ISP rate-limiter object in RAM by its shape and prints what it holds,
so the stock c16 state can be compared with the split-A (0x820a) state.
Background: `../C16_0x820a_LIMITER_TRACE_2026-12-03.md`.

## What it reads
- **v2 (2026-12-03):** reads the static limiter object at **VA `0x640ca388`** directly
  (GOT `0x6475a40c` → container `0x640c92c8`, +`0x10c0`; ctor `0x63780418` sets base `0xf3120000`).
  Prints `FIXED limiter …` with flag `+0xa4`, value `+0xa8`, doubles `+0x80/+0x88` and 0x100 bytes.
- Finds every RAM word equal to `0x640ca388` (the outer object's `+4`; `0x63cca8ca`/`0x63ccb1ba`
  call `0x6377e764(outer[+4], outer[+0x8c], …)`), prints `outer[+0x71]` and follows `outer[+0x8c]`
  to the cfg: `c34` = clock MHz, `c98` = period in ticks (`T = c98 / clk`).
- Scans phys `0x02e68000..0x048c6000` (skips av-cam code `0x035c6000..0x03f00000`).
- Strict match: `[+4]` is an ISP MMIO base (`0xf3xxxxx0`), flags `+0xa4`/`+0xa5` ≤ 1,
  value `+0xa8` in `0x80..0x100`, sane doubles at `+0x80`/`+0x88`.
- Prints a `state` line (G+0x3c, clock global `0x641f735c`, t14[24] SGC/DRV_H,
  t10[24] VdNum/der, guard word) and each `LIMITER candidate` with a 0xc0-byte hexdump.

## Safety
- `/dev/mem` opened `O_RDONLY`; no pwrite in the binary (tested); MODE 0 only (`#error` otherwise).
- Launcher pins the `.so` SHA-256 `8fd9e46bd7669e7b2d93a93d4b080a1706bfcb9e65f33d98a3380e15c5b01c35`.
- Writes nothing, so no putback is needed for the probe itself.

## Use
```bash
./run_c16_limprobe.sh --dry-run
./run_c16_limprobe.sh --firmware-shown 4.04
```
Offline tests: `../../tools/re_venv/bin/python test_c16_limprobe.py -v` (9 tests).

## Reading the result
- `a4` = limiter flag, `a8` = duty value. Off → `a8 = 0x100`. Clamped → `a8 = 0xff`.
- If split A shows `a8 = 0xff` (flag on) while stock c16 shows a lower value, the clamp
  hypothesis holds. If both match, the 0x820a trigger is elsewhere.
- v1 (SHA `a637e167…`) found 0 candidates on camera: its content scan missed the static object. v2 reads it by address.
- Zero candidates means the object is outside the scan range or its shape differs;
  check the `obj va` loose lines.
