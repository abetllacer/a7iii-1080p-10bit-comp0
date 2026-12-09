#!/usr/bin/env python3
"""RAM-only launcher for hd_c16_t30_h6281lxt (BISECT, H only at 6281 + lead-in group x only (v5b): 2488x2160): c16 at stock 29.97p timing + one-axis R1f FE records (NTSC)."""
import hashlib
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
K2_DIR = ROOT / "windows/tools/camera_tests/K2_open_gate"

LIBS = {
    "dump": ("libJit_c16_t30h6281lxt_dump.so", "94187b735af487c2b861854e48c82bee268e2654788d474928ada98d26be50a9", False,
             "read-only: LIRO header, G+0x3c, 9 NTSC contexts, and all 126 block states"),
    "test2": ("libJit_c16_t30h6281lxt_apply.so", "8ac33a9cd96c8e6065e540e0be69cb5cd28607d8d3a88524a303b9ab79bba2f5", True,
              "DIAGNOSTIC: c16 at stock 29.97p (pipe1 + APS-C 60p->c16 + K2 guard/DFELOG) + R1f FE records, H only at 6281 + lead-in group x only (v5b): 2488x2160 + K2 diag"),
    "putback": ("libJit_c16_t30h6281lxt_putback.so", "70fe384dc35f3ce3873f05151df8d96deb783449a4abc651303d8e2568d0a2f5", True,
                "restore all 126 stock 4.04 blocks in RAM"),
}

for name, sha, _w, _d in LIBS.values():
    actual = hashlib.sha256((HERE / name).read_bytes()).hexdigest()
    if actual != sha:
        raise SystemExit(f"Refusing to run: {name} SHA-256 mismatch ({actual} != {sha})")

sys.path.insert(0, str(K2_DIR))
import m3og  # noqa: E402

m3og.HELPER = HERE
m3og.TEST = "C16_T30H6281LXT"
m3og.STEPS = {step: v for step, v in LIBS.items()}
m3og.PINNED = {v[1] for v in LIBS.values()}

if __name__ == "__main__":
    sys.argv = [sys.argv[0]] + ["test2" if a == "apply" else a for a in sys.argv[1:]]
    m3og.main()
