# hd_c16_t30_h6281xf — H-only 6281 + lead-in x = −4 + flags (v5c bisect, RAM only)

Run 14 (`hd_c16_t30_h6281lx`, x = −4 only): live but glitchy, AIF5 -3 + ParamSetError 0x2606 still in the log, no 0x820a.
Run 15 (`hd_c16_t30_h6281lf`, margins/flags + `+0x498` out+4 only): frozen, 0x820a.
This kit = run 14 + **L +0x31c = 1, L +0x320 = 3, R +0x31e = 1** (from 6K). Records: `r1f_fe_gen.py --ratio 6281 --axis h --x-align 8 --lead-in-only x --keep-flags 0x31c,0x320,0x31e`.
- apply / putback: `DONE: 0x000000fd bytes written in 0x00000081 blocks`; 129 blocks. 8 offline tests, dry runs OK.
- Pins: dump `18f0a6ca…`, apply `621a077f…`, putback `7465e53e…`
