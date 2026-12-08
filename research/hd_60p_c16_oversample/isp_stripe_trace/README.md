# ISP stripe trace and R1f FE-record generator (2026-12-08, offline)

Context: `../HD_60P_OVERSAMPLE_ROUTES_2026-12-08.md` §9. Nothing here talks to a camera.

## Files
| File | What |
|---|---|
| `fe_emu.py` → `fe_lookup_all_modes.txt` | Unicorn: FE record lookup `0x637872c4` for all 47 sensor slots (single vs dual stripe, per-stripe sizes). |
| `fe_diff.py` → `fe_record_diff.txt` | Field-by-field diff of the FE records (c16, 6K, 5K, HD). |
| `fe_post.py` → `fe_post_resize_fields.txt` | Fields that track the post-resize size. |
| **`r1f_fe_gen.py`** | Generates the two c16 FE records (`0x63e0f718` L, `0x63e10198` R) with an FE pre-scale. |
| `test_r1f_fe_gen.py` | 9 offline tests (Unicorn runs the firmware's own lookup and stripe merge `0x63cc9974`). |
| `r1f_fe_8128.json` | **Recommended variant**: ratio 1.984 → 1923×1080 out of the FE, stripe width 1032/1024. |
| `r1f_fe_8192.json` | Exact 2.0 → 1908×1072 (short of 1920×1080; needs an upscale downstream). |
| `r1f_fe_6554.json` | Fallback 1.6 → 2389×1340; passes only the normal limiter branch (94 %). |

Run with the RE venv:
```bash
../../tools/re_venv/bin/python test_r1f_fe_gen.py -v
```
```bash
../../tools/re_venv/bin/python r1f_fe_gen.py --ratio 8128 --json r1f_fe_8128.json
```

## Generator rules (each checked against stock 6K and 5K)
- **Ratio** `+0x20c` (H) and `+0x20e` (V), 4.12 fixed point.
  - Out size: `+0x050 = floor8(in_w·4096/rH)` and `+0x052 = floor4(in_h·4096/rV)`. This reproduces 6K and 5K exactly.
- **93 post-resize size fields:** stock value + (new out − stock out), per axis; 5 fields use half of that shift.
  - The offset to the out size matches between 6K and 5K, except the crop margins (`+0x60/+0x62/+0xd0…`, 6K −48/−12 vs 5K −40/−8). For those, c16's own margins are kept.
- **Statistics grid (9 fields):** `cropH/6 + offset`. Exact for c16, 6K and 5K.
- **Resizer mode fields** (`+0x23e…+0x2d2`, 10 fields): copied from the 6K record of the same side.
- **`+0x258`:** `1.5 × +0x03c`.
- **Right-stripe output x** (`+0xee/+0xf0/+0x354`, `+0x3b4` = half): stock 1736 scaled by 1/r.
- **Never touched:** the input/sensor side (`+0x000…+0x04f`, `+0x03c`, `+0x080`, `+0x088`, `+0x0ea/+0x0ec`).

Result for ratio 8128:
- 125 byte runs, 454 bytes, all inside the two records. The stock bytes match the image, and the RAM dump of the records matches the image byte for byte.
- No forbidden address is touched.

## Left stock, needs review (`REVIEW` in the generator)
These differ between c16 and the resized records, but their meaning is unknown:
- `+0xd4`, `+0xdc`: grid width?
- `+0x4d4`, `+0x4d8`: about total/2 and total.
- `+0x5c`, `+0x70`, `+0x98`: left margins; `+0x98` enters the total width.
- Flags `+0x31c`, `+0x320`, `+0x31e`.
- `+0x3b6`, `+0x49c…`: small negative offsets present in 6K and HD60 L records.

These are the first suspects if the picture is shifted or the stripes don't line up.

## What this does not cover yet
- The rest of the kit: the v4 timing blocks, `0x63d42274`, pipeline choice and RCV input (the FE now gives about 1920×1080), the 60p 4:2:2 200M encoder rows, and guards.
- Whether the FE resizer accepts ratios above 1.53. Stock goes up to 1.53; this needs 1.98. Only a camera run can answer that.
- Other consumers of the record beyond `0x63cc9974`, `0x6377979c` and `0x6377ce50`. Some of the record is a register image that is copied as a block.
