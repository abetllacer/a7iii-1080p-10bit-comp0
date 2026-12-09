# hd_60p_c16_fescale_lx — 59.94p, both axes 8128, + left-stripe lead-in x = −4 (v5x, RAM only)

Fast route after run 14: the 59.94p R1f kit `hd_60p_c16_fescale_x8` (v4: c16 at 59.94p, FE resize 8128/8128, right x aligned to 8, output 1920×1080)
plus **only** the lead-in x = −4 fields that made the H-resized stripes flow in run 14: L `+0x354`, `+0x3b4/+0x3b6`, `+0x49c..+0x4ac` (7 extra blocks, 16 bytes).
No margin/flag fields (they trip 0x820a, runs 13/15).
Records: `r1f_fe_gen.py --ratio 8128 --x-align 8 --lead-in-only x` → `r1f_fe_8128_x8_leadx.json` (limiter 75 %, merge 1920×1080).

- Clean → the readout side of the goal is done: next REC, then the 200M High 4:2:2 rows.
- Live but glitchy → same state as run 14, at the target settings; then try the flag subsets on top.
- Frozen / 0x820a → 59.94p- or both-axes-specific; back to the 29.97p bisect.
- apply / putback: `DONE: 0x00000221 bytes written in 0x000000a2 blocks`; 162 blocks. 8 offline tests (Unicorn merge 1920×1080), dry runs OK, no forbidden address.
- Steps: `./run_c16_felx.sh dump|apply|putback|k2dump --firmware-shown 4.04`.
- Pins: dump `e524f6f2…`, apply `e746fedd…`, putback `66bb4b59…`
