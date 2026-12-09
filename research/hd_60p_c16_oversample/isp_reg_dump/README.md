# isp_reg_dump — read-only snapshot of the ISP PFR and AIF W1/W2 registers (2026-12-09)

`../camcore_dump/` (CamCore RAM dump) plus the **first MMIO read in this project**: 22 32-bit registers, each read twice.
Why: the PFR unit's mode and companion settings are written straight to ISP hardware by `0x6377da58` (setters
`0x63ccdd52…ddbe` through `[obj+4]` = the ISP base), so no RAM dump can show them. See `../HD_60P_OVERSAMPLE_ROUTES_2026-12-08.md`.

| registers | why |
|---|---|
| `0xf3000c04/c10/c30/c34/c68/c6c/ce0` | PFR unit bank 0: mode `<<16`, the status the firmware reads (`+0xc10`), companion settings |
| `0xf3100c04 …` same | PFR unit bank 1 |
| `0xf3002400/40c/420/424` | AIF W1 (AIF4): control (bit 0 busy), `+0xc`, address, size |
| `0xf3002480/48c/4a0/4a4` | AIF W2 (AIF5): the same |

Only registers the firmware itself reads or writes. There are no FIFO/data ports and no unknown offsets.

**Safety design**
- Gate: the live CamCore objects must show these bases right now (CamAif W2 vtable + `0xf3000000` + ch 5; CamNrMov bank 0/1 vtables + `0xf3000000`/`0xf3100000`), and the firmware identity check must pass. Otherwise nothing is mapped.
- `/dev/mem` `O_RDONLY|O_SYNC`; `mmap2` one 4 KiB page per base with `PROT_READ`, `MAP_SHARED`; unmapped afterwards. No store can reach a mapped page.
- Everything else is the camera-tested read-only dump (no pwrite in the binary; the build refuses any write level).
- Remaining risk: this assumes the RTOS address `0xf3xxxxxx` is also the physical address Linux sees. If the ISP block is clock-gated while USB service mode runs, an access could hang the bus. Recovery is the power switch (battery out if it doesn't respond). Everything is in RAM only, so a restart returns to stock.

- `libJit_isp_reg_dump.so` **33,844 B, `07e76ca4…`**, pinned in `run_isp_reg_dump.py` (result folders `ISP_REG_DUMP_*`).
- Offline: `../../tools/re_venv/bin/python test_isp_reg_dump.py` → 13/13. The register pages are modelled read-only in Unicorn. Tests: exact 22 values in both passes, exactly the 3 pages mapped then unmapped, gate refusal, mmap failure, identity mismatch, plus the CamCore/diagnostic tests. Dry run OK.
- Camera: `./run_dump.sh --firmware-shown 4.04`.
