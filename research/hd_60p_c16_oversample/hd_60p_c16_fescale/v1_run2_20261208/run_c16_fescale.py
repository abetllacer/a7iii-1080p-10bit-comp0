#!/usr/bin/env python3
"""RAM-only launcher for hd_60p_c16_fescale (route R1f): v4 c16 59.94p + FE pre-scale records (NTSC)."""
import hashlib
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
K2_DIR = ROOT / "windows/tools/camera_tests/K2_open_gate"

LIBS = {
    "dump": ("libJit_c16_fescale_dump.so", "429502a0cc77a49309d655e05942f56c7712762242b86f34af50a6a6b8b924bb", False,
             "read-only: LIRO header, G+0x3c, 9 NTSC contexts, and all 149 block states"),
    "test2": ("libJit_c16_fescale_apply.so", "7dbce463f8c3305a74544fe01c0e0b17e300b413a77bcb8be0f56971655beb57", True,
              "R1f: v4 c16 59.94p (24 blocks) + FE pre-scale 1.984 in both c16 stripe records (125 runs) + K2 diag"),
    "putback": ("libJit_c16_fescale_putback.so", "687d489b67478553a857df0b972b2bd1752a201923126548aa531f67eeec7d53", True,
                "restore all 149 stock 4.04 blocks in RAM"),
}

for name, sha, _w, _d in LIBS.values():
    actual = hashlib.sha256((HERE / name).read_bytes()).hexdigest()
    if actual != sha:
        raise SystemExit(f"Refusing to run: {name} SHA-256 mismatch ({actual} != {sha})")

sys.path.insert(0, str(K2_DIR))
import m3og  # noqa: E402

m3og.HELPER = HERE
m3og.TEST = "C16_FESCALE"
m3og.STEPS = {step: v for step, v in LIBS.items()}
m3og.PINNED = {v[1] for v in LIBS.values()}

if __name__ == "__main__":
    sys.argv = [sys.argv[0]] + ["test2" if a == "apply" else a for a in sys.argv[1:]]
    m3og.main()
