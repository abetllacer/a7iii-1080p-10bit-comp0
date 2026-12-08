# research/ — tools and evidence (still research)

Everything here supports the "Research log" in the [main README](../README.md). It is for **proof and reproduction**, not for everyday use.

- **`hd_60p_c16_oversample/`**: the **current goal** (oversampled 1080p 60p from the APS-C 4K `c16` readout). It has the route reports, the FE stripe-record generator, all RAM-only research kits and the camera-run log. Not working yet; see its [README](hd_60p_c16_oversample/README.md).
- **`port_reg_dump/`**: a **read-only** snapshot helper (`m3port_dump.c`, pinned `libJit_port_dump_snap.so`, launcher `run_port_dump.py`) and the offline decoder `decode_ports.py`. Run it with the dial already on the mode you want to inspect; it is one in-session snapshot.
- **`enc_if2_test/`**: the encoder-only **InputFormat 2** probe (`m3enc_if2.c`, pinned apply/putback helpers, `run_enc_if2.py`) and `verify_patch.py` (offline; needs your own `av-cam.bin` via `AVCAM_BIN`).
  - It was tested on 2026-12-01. **Result: garbage picture** (see `evidence/clip/`).
  - It writes 2 RAM code blocks. Return to stock with a 10 s battery pull or `putback`.
- **`tools/inputfmt_trace/`**: the capstone helpers used for the static findings (`avdis.py` disassembler, `sweep.py`, `xref.py`, `portmap.py`, `comp_audit.py`, `comp_readers.py`, `portmodes.py`). Set `AVCAM_BIN` (and `SWEEP_TXT` for the sweep-based scripts).
- **`scripts/analyze_clip_levels.py`**: clip level analysis.
- **`evidence/`**
  - `dumps/`: raw `m3og_result.txt` files from the camera (stock pre-check, `pin_param_table`, ctx probe, port dumps, the InputFormat 2 apply log).
  - `decoded/`: `decode_ports.py` output.
  - `static/`: disassembly excerpts from `av-cam.bin` 4.04 and the audit/verification output.
  - `clip/`: the InputFormat 2 test clip analysis and one frame.

No Sony firmware binaries are included. Service-mode transcripts, HASP data and device manifests are deliberately left out.
