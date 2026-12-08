# hd_c16_t30_base — baseline for the A/B snapshot (RAM only)

c16 APS-C readout at **stock 29.97p**, with **stock FE records**: the 4 rows of the 2026-12-03 probe
(`pipe1_flag_getter_ret1`, `s35_60p_mode_id_c16`, `k2_guard_noforce`, `k2_dfe_log_en`) with dump/putback safety.
The same 4 rows as `hd_c16_fescale_t30`, minus its 131 R1f record runs. Expected picture: clean (as with the probe).

- apply: `DONE: 0x00000008 bytes written in 0x00000004 blocks`; putback restores all 4 stock.
- SHA pins (`run_c16_base.py`): dump `a7e462a7…183b`, apply `07c37f5e…fdfb`, putback `d719af46…ab9c`.
- Offline: `../../tools/re_venv/bin/python verify_and_emu.py` (8 tests).
- Steps: `./run_c16_base.sh dump|apply|putback|k2dump --firmware-shown 4.04` (`--dry-run` to preview).
- `ab_diff.py <baseline_dump> <t30_dump>`: word diff of every `mem_*.bin` + camlog summary.
