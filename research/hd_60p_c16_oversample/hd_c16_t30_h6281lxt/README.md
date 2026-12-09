# hd_c16_t30_h6281lxt — run 17 + 6K-style post-resize lead-in (RAM only, 2026-12-09)

Run 17 (`hd_c16_t30_h6281lxp`) = run 14 + PFR fields scaled. Screen glitchy like run 14; AIF5 -3 size[208] + 0x2606 loop.
Comparing CamCore B with C found one non-size difference. Stock 6K→4K declares a 4-px lead-in in the post-resize stripe records (`+0x6c`/`+0x94`: total +4, L x 4, L margin +4). Runs 14/16 shift the FE input 4 px left (x = −4 group) but do not declare it. See `../HD_60P_OVERSAMPLE_ROUTES_2026-12-08.md` (2026-12-09).

This kit: L stripe only: L `+0x6c`/`+0x94` total 1384 → **1388**, `+0x70`/`+0x98` x 0 → **4**, `+0x78`/`+0xa0` margin 12 → **16** (6K L pattern). Override list: `lead_blocks.py` (VARIANT L).

- 132 blocks, 282 bytes; apply `DONE: 0x0000011a bytes written in 0x00000084 blocks`.
- Pins (`run_c16_t30h6281lxt.py`, dump / apply / putback): 94187b73… / 8ac33a9c… / 70fe384d…. Result folders: `C16_T30H6281LXT_*`.
- Offline: `../../tools/re_venv/bin/python verify_and_emu.py` → 8/8, including the firmware stripe merge on the patched records (2488×2160, stripes 1344/1336). Dry runs OK.
- Steps: `./run_c16_t30h6281lxt.sh dump|apply|putback --firmware-shown 4.04`. Use this kit's own putback.
