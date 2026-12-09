# hd_c16_t30_h6281lx — H-only 6281 + lead-in group **x** only (v5b bisect, RAM only)

Run 13 (`hd_c16_t30_h6281l`, full lead-in) cured the AIF5 busy / ParamSetError 0x2606 stall but brought `CamCore Start Error 0x820a` at 29.97p.
This kit keeps only the left-stripe **x = −4** fields: L `+0x354`, `+0x3b4`, `+0x3b6`, `+0x49c..+0x4ac` (from 6K). Margin/flag fields and `+0x498` stay as in run 12.
Records: `r1f_fe_gen.py --ratio 6281 --axis h --x-align 8 --lead-in-only x`. Output 2488×2160.
- apply / putback: `DONE: 0x000000fa bytes written in 0x0000007e blocks`; 126 blocks. 8 offline tests, dry runs OK.
- Pins: dump `409bfd8a…`, apply `5efe93dc…`, putback `aad2f27b…`, 
