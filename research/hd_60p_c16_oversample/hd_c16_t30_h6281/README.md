# hd_c16_t30_h6281 — horizontal-only FE resize at the 6K ratio (bisect, RAM only)

Same as `hd_c16_t30_honly`, but the horizontal ratio is **6281 (1.53×)**, exactly what stock 6K 24p uses, instead of 8128 (1.98×).
Right-stripe x is aligned to 8 (1128). Output 2488×2160 (stripes 1344 / 1336). Records: `r1f_fe_gen.py --ratio 6281 --axis h --x-align 8`.

- Clean → horizontal FE resize works at 1.53×; 1.98× is beyond what the H resizer accepts. 59.94p then needs a ratio ≥ ~6372 (limiter 96 %).
- Frozen → horizontal resize is broken at any ratio: a horizontal field is still wrong.
- apply: `DONE: 0x000000ea bytes written in 0x00000077 blocks`; putback restores all 119.
- Steps: `./run_c16_t30h6281.sh dump|apply|putback|k2dump --firmware-shown 4.04`. Offline: `verify_and_emu.py` (8 tests).
