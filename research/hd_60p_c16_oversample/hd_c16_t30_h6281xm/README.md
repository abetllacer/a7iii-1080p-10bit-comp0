# hd_c16_t30_h6281xm — H-only 6281 + lead-in x = −4 + left margins (v5c bisect, RAM only)

Run 14 (`hd_c16_t30_h6281lx`, x = −4 only): live but glitchy, AIF5 -3 + ParamSetError 0x2606 still in the log, no 0x820a.
Run 15 (`hd_c16_t30_h6281lf`, margins/flags + `+0x498` out+4 only): frozen, 0x820a.
This kit = run 14 + **L +0x05c = 8, +0x070 = 4, +0x098 = 4** (from 6K). Records: `r1f_fe_gen.py --ratio 6281 --axis h --x-align 8 --lead-in-only x --keep-flags 0x05c,0x070,0x098`.
- apply / putback: `DONE: 0x000000fe bytes written in 0x00000082 blocks`; 130 blocks. 8 offline tests, dry runs OK.
- Pins: dump `d768028b…`, apply `9386ad6d…`, putback `fefdafd1…`
