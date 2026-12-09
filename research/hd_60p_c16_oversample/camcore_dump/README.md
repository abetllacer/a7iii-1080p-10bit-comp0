# camcore_dump — read-only CamCore object dump (AIF5 / PFR trace, 2026-12-09)

A copy of `../ram_diagnostic/` (itself the camera-tested open-gate helper, compiled at the dump level only) with one extra
read-only range:

| name | VA | length | why |
|---|---|---|---|
| `camcore_obj` | `0x640c92c8` | `0x1400` | Static CamCore object (GOT slot `0x6475a40c`, ctor `0x63cd2850`): pipelines at `+0`/`+0x860`, CamAif objects `+0x6c4..+0x7b4` (**W2 = AIF5 at `+0x7b4`**), merged stripe image `+0x434`. See `../HD_60P_OVERSAMPLE_ROUTES_2026-12-08.md` (2026-12-09 sections). |

It is read only only when the LIRO header and both code-identity ranges match, like the YC tables. RAM only, no MMIO.
The helper never writes camera memory (no pwrite in the binary; the build refuses any write level). As with every
K2-transport run, the launcher uploads the helper to `/tmp/jiritsu/libJit.so` and the result to `/tmp_network`, then deletes both.

- `libJit_camcore_dump.so`: **32,724 B, SHA-256 `1d6a2d8052c6c29aa880db4d792111c5a39f3d3747aa02735463572f6e1625e1`**
  (zig 0.17.1 from `research/tools/re_venv`; pinned in `run_camcore_dump.py`).
- Offline: `../../tools/re_venv/bin/python test_camcore_dump.py` → 9/9. This runs the ARM binary in the open-gate Unicorn model with
  the verified 4.04 image (env `AVCAM_BIN`). It covers: exact CamCore read with camera memory unchanged, no read on an
  identity mismatch, plus the 7 original diagnostic tests (audit: no imports, no FP/SIMD, no pwrite, ≤ 65,520 B).
- Dry run: `./run_dump.sh --dry-run` (no camera). Camera: `./run_dump.sh --firmware-shown 4.04` (sudo).
- Note: the pinned `K2_open_gate` libraries were left untouched. That kit's build does not reproduce here (zig 0.17.1 vs 0.13.0), and its
  emulator inputs are not on this Mac.
