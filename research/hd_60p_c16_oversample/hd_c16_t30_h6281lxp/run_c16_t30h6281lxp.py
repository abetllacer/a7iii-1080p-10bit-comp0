#!/usr/bin/env python3
"""RAM-only launcher for hd_c16_t30_h6281lxp (BISECT, H only at 6281 + lead-in group x only (v5b): 2488x2160): c16 at stock 29.97p timing + one-axis R1f FE records (NTSC)."""
import hashlib
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
K2_DIR = ROOT / "windows/tools/camera_tests/K2_open_gate"

LIBS = {
    "dump": ("libJit_c16_t30h6281lxp_dump.so", "6e1f37d7871a3ad666eab4294c23626bd8fce07e529f487482dd13776e393b27", False,
             "read-only: LIRO header, G+0x3c, 9 NTSC contexts, and all 126 block states"),
    "test2": ("libJit_c16_t30h6281lxp_apply.so", "0ec0b44e94fcd8e57ef4f445089805a944a637e63a5f21e7e5bd32c9b89779ac", True,
              "DIAGNOSTIC: c16 at stock 29.97p (pipe1 + APS-C 60p->c16 + K2 guard/DFELOG) + R1f FE records, H only at 6281 + lead-in group x only (v5b): 2488x2160 + K2 diag"),
    "putback": ("libJit_c16_t30h6281lxp_putback.so", "7666386c49aa7315560f38d85097a5472258b11d937e9abefbcb8aede415562a", True,
                "restore all 126 stock 4.04 blocks in RAM"),
}

for name, sha, _w, _d in LIBS.values():
    actual = hashlib.sha256((HERE / name).read_bytes()).hexdigest()
    if actual != sha:
        raise SystemExit(f"Refusing to run: {name} SHA-256 mismatch ({actual} != {sha})")

sys.path.insert(0, str(K2_DIR))
import m3og  # noqa: E402

m3og.HELPER = HERE
m3og.TEST = "C16_T30H6281LX"
m3og.STEPS = {step: v for step, v in LIBS.items()}
m3og.PINNED = {v[1] for v in LIBS.values()}

if __name__ == "__main__":
    sys.argv = [sys.argv[0]] + ["test2" if a == "apply" else a for a in sys.argv[1:]]
    m3og.main()
