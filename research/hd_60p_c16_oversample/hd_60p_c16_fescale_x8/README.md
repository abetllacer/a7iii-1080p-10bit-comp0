# hd_60p_c16_fescale_x8 — R1f v4 at 59.94p (RAM only)

`hd_60p_c16_fescale` (v4 control rows, c16 at 59.94p + R1f records) with the **v4 records** (right-stripe x 872, 1920×1080).
Run only after `hd_c16_t30_x8` gives a clean picture at 29.97p.

- apply: `DONE: 0x00000211 bytes written in 0x0000009b blocks`; putback restores all 155.
- Steps: `./run_c16_fex8.sh dump|apply|putback|k2dump --firmware-shown 4.04`. Offline: `verify_and_emu.py` (8 tests).
