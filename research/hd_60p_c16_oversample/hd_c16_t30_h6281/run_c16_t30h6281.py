#!/usr/bin/env python3
"""RAM-only launcher for hd_c16_t30_h6281 (BISECT, H only at the 6K ratio 6281: 2488x2160): c16 at stock 29.97p timing + one-axis R1f FE records (NTSC)."""
import hashlib
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
K2_DIR = ROOT / "windows/tools/camera_tests/K2_open_gate"

LIBS = {
    "dump": ("libJit_c16_t30h6281_dump.so", "378d102bbaaef5b6694cf66ea5bebeb811ff446af62d889f8ec38fc203845440", False,
             "read-only: LIRO header, G+0x3c, 9 NTSC contexts, and all 119 block states"),
    "test2": ("libJit_c16_t30h6281_apply.so", "cc9a2b6f063324847ac7a9f2e640ac556741f373d229e96cb75699f689c27ef8", True,
              "DIAGNOSTIC: c16 at stock 29.97p (pipe1 + APS-C 60p->c16 + K2 guard/DFELOG) + R1f FE records, H only at the 6K ratio 6281: 2488x2160 + K2 diag"),
    "putback": ("libJit_c16_t30h6281_putback.so", "c6ad79af791141a68cc7271041bf26e7a3017322ce88e1c036bda7141bc90b29", True,
                "restore all 119 stock 4.04 blocks in RAM"),
}

for name, sha, _w, _d in LIBS.values():
    actual = hashlib.sha256((HERE / name).read_bytes()).hexdigest()
    if actual != sha:
        raise SystemExit(f"Refusing to run: {name} SHA-256 mismatch ({actual} != {sha})")

sys.path.insert(0, str(K2_DIR))
import m3og  # noqa: E402

m3og.HELPER = HERE
m3og.TEST = "C16_T30H6281"
m3og.STEPS = {step: v for step, v in LIBS.items()}
m3og.PINNED = {v[1] for v in LIBS.values()}

if __name__ == "__main__":
    sys.argv = [sys.argv[0]] + ["test2" if a == "apply" else a for a in sys.argv[1:]]
    m3og.main()
