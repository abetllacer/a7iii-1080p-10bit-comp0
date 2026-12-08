# hd_50p_c16_50m_control — PAL 50p c16 (4K 1:1 → 1080p) control, stock 50M encoder

RAM-only, 23 blocks / 57 bytes. ILCE-7M3 4.04, **PAL only** (refuses on NTSC). The encoder stays stock 50p 50M 4:2:0, so a detail gain can only come from the c16 readout.

## Where every value comes from
Live PAL dump `M3R1_20261203T061016Z_dump` (camera in PAL, APS-C 50p 50M):
- Stock PAL 50p slots 18 (`0x05`) and 21 (`0x32`) run `SGC 525 × 2740` with **VdNum 1**. Slot 24 (c16 25p) has the same SGC with VdNum 2. So 50p = VdNum 2 → 1; SGC_V stays 2740.
- t18/t40 `+0x10` 2739→1369, `+0x18` pair 2740→1370, period `+0x24` 40→20 ms; t1c/t44 period `0x2800→0x1400`. All are byte-equal to slot 21 (test 02 checks this).
- `der = round(24·DRV_H/525)` holds for all stock PAL slots (18, 21, 24, 27) → 628 gives 29.
- DRV_H 880→628 (rom_pal `0x63e2160c` + t14 `0x64200ba8`), TrsSGC0 627/427, OutSGC 628/612.
- TrsSGC_sub left stock: 455×2640 = 16.68 ms already fits the 20 ms frame.
- Plus pipe1 getter, `0x63d42274` 0x32→0x4c, K2 GUARD_NOFORCE and DFELOG.

## Safety
LIRO header + 8 PAL contexts (incl. Imola 50p 50M row `0x63e344c5`) must match; G+0x3c must be 00; any block not stock/target → refuse; write failure → roll back. Forbidden addresses never touched (test 03).

## Commands
```
./run_hd50_c16_50m.sh {dump|apply|putback} --firmware-shown 4.04     # --dry-run to simulate
../../tools/re_venv/bin/python verify_and_emu.py                      # 10 Unicorn tests
```
SHA-256: dump `5f4c3db7…7600`, apply `ae72739f…cfba`, putback `d4426880…2d73`.

## Not touched (candidates if 0x820a returns)
t18 `+0x32` (5120 vs 2480 in slot 21), t40 `+0x32` (2328 vs 1234), t1c/t44 `+0x2/+0x4` readout-time fields. They differ between modes, not between frame rates, so they're left stock.
