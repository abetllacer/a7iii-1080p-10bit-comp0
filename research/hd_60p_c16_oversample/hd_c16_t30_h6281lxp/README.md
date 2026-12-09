# hd_c16_t30_h6281lxp — run 14 + PFR fields scaled (RAM only, 2026-12-09)

Run 14 (`hd_c16_t30_h6281lx`) gave the first moving H-resized picture, but it was glitchy, with an AIF5 (W2) -3 size[320] / ParamSetError 0x2606 loop.
CamCore dumps A/B/C (see `../HD_60P_OVERSAMPLE_ROUTES_2026-12-08.md`, 2026-12-09) show why:
- W2 is armed with the FE stripe record's PFR width `+0xd4`. The firmware copies these record fields without recalculating them (`0x637765d4`).
- Run 14 narrowed the stripes (`+0xd0` 2080 → 1344/1336) but left the PFR fields at the 2080-stripe values.

This kit = run 14's 126 blocks + 2 blocks (`pfr_blocks.py`) covering L/R record `+0xd4..+0xdf`:

| field | stock | new |
|---|---|---|
| L/R `+0xd4` PFR out w×h | 320×360 | **208×360** |
| R `+0xd8` PFR x start | 280 | **184** |
| L/R `+0xdc` PFR w×h with margin | 360×360 | **232×360** |

The new values are stock × 2488/3840 (the H resize), rounded to multiples of 8 (AIF alignment rule `0x639d9268`). Heights are unchanged (no V resize).
Stock check: in B, 6K→4K's own record (`0x63e0d798`) has PFR widths that sum to the resized width ÷ 6 (328 + 324 = 3912/6). Ours: 208 + 208 = 416 ≈ 2488/6.

- 128 blocks, 274 bytes; apply `DONE: 0x00000112 bytes written in 0x00000080 blocks`.
- Pins (`run_c16_t30h6281lxp.py`): dump `6e1f37d7…`, apply `0ec0b44e…`, putback `7666386c…`.
- Offline: `../../tools/re_venv/bin/python verify_and_emu.py` → 8/8. This includes the firmware's stripe merge in Unicorn on the patched records (rc 0, 2488×2160, stripes 1344/1336) and putback restoring memory byte-for-byte. Dry runs OK. The toolchain reproduces run 14's pinned apply exactly.
- Steps: `./run_c16_t30h6281lxp.sh dump|apply|putback|k2dump --firmware-shown 4.04` (`--dry-run` to preview). Use **this** kit's putback; run 14's refuses the PFR bytes.
- Expected: if the PFR mismatch was the cause, the AIF5 -3 / 0x2606 loop disappears and the live view is clean. If AIF5 still fails with size[208], the width rule is wrong. Then try 224/264/176 (÷6 of 1344) next.
