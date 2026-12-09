# hd_c16_t30_h6281lf — H-only 6281 + lead-in group **flags** only (v5b bisect, RAM only)

The other half of the run 13 split: only the margin/flag fields L `+0x05c` (12→8), `+0x070/+0x098` = 4, `+0x31c` 1, `+0x320` 3, R `+0x31e` 1, and `+0x498` = out_w + 4 (both sides). The x = −4 fields stay at c16 stock (0).
Records: `r1f_fe_gen.py --ratio 6281 --axis h --x-align 8 --lead-in-only flags`. Output 2492×2160.
- apply / putback: `DONE: 0x000000f1 bytes written in 0x0000007e blocks`; 126 blocks. 8 offline tests, dry runs OK.
- Pins: dump `4781bb0d…`, apply `f0a34bcb…`, putback `8d7abf88…`, 
