# hd_c16_t30_h6281l — H-only at 6281 + left-stripe lead-in (v5, RAM only)

Same as `hd_c16_t30_h6281` (run 12, frozen), plus the left-stripe **lead-in** that every two-stripe FE mode except c16 has
(6K, 5K and the unresized HD60/S60 records): left stripe x = −4 (`+0x354`, `+0x49c..+0x4ac` = 16380; `+0x3b4` = 32766),
`+0x070/+0x098` = 4, `+0x05c` 12→8, flags `+0x31c/+0x320/+0x3b6`, R `+0x31e` = 1, and `+0x498` = out_w + 4. All values are copied from the 6K record.
Records: `r1f_fe_gen.py --ratio 6281 --axis h --x-align 8 --lead-in` → `r1f_fe_6281_h_lead.json`. Output 2492×2160 (L crop starts at 8).

- Clean → the H stall was the missing lead-in (the H filter needs pixels left of x 0). Next: both axes at 29.97p with the lead-in, then 59.94p.
- Frozen → the lead-in is not it; next is tracing `ParamSetError 0x2606` (`0x6377b7a0`).
- apply / putback: `DONE: 0x00000101 bytes written in 0x00000085 blocks`; 133 blocks.
- Steps: `./run_c16_t30h6281l.sh dump|apply|putback|k2dump --firmware-shown 4.04`. Offline: `verify_and_emu.py` (8 tests).
- Pins: dump `1e4d076b…a467`, apply `5c7d1cdb…93fe`, putback `7afaef52…9f70`.
