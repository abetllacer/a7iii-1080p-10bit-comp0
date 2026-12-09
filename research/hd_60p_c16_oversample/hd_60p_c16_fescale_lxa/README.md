# hd_60p_c16_fescale_lxa — 59.94p, both axes 8128, lead-in x = −4, stripes 1024/1024 (v6, RAM only)

= `hd_60p_c16_fescale_lx` (run 16: brief stripe, then split + glitchy) with the left stripe (`+0x0d0`) cut from **1032 to 1024 px**.
Why: `AIF4 pbl_aif_set_func error[-3] size[2064]` (2064 = 2 × 1032) appears in every 59.94p both-axis run (2, 4, 6, 16) and in no other run; the 1024-px right stripe (2048 B) never errors, and the 29.97p H-only runs (L 1344 = 2688 B, a multiple of 64) have no AIF4 error.
Records: `r1f_fe_gen.py --ratio 8128 --x-align 8 --lead-in-only x --d0-align 32` (L FE out 1072 → 1064). Merge still exactly 1920×1080, split now 960 | 960; limiter 75 %.
- Expected if right: no AIF4 errors; the left half stops glitching. AIF5 size[320] + ParamSetError 0x2606 may remain (separate H-resize issue).
- apply / putback: `DONE: 0x00000221 bytes written in 0x000000a2 blocks`; 162 blocks (37 differ from lx). 8 offline tests, dry runs OK, no forbidden address.
- Steps: `./run_c16_felxa.sh dump|apply|putback|k2dump --firmware-shown 4.04`.
- Pins: dump `45f9beef…`, apply `19d4d808…`, putback `5ff8707d…`
