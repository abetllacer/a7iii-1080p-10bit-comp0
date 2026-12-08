#!/usr/bin/env python3
"""RAM-only launcher for the 13-block c16 split test A (probe + DFE line timing, NTSC, frame timing stock)."""
import hashlib
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
K2_DIR = ROOT / "windows/tools/camera_tests/K2_open_gate"

LIBS = {
    "dump": ("libJit_c16_split_line_dump.so", "3bd4ed406d91ec5ef6c95545f095505370c3bb306298cacba8977701b55d4655", False,
             "read-only: LIRO header, G+0x3c, 8 NTSC contexts, and all 13 block states"),
    "test2": ("libJit_c16_split_line_apply.so", "8cb721e7a4e66fdb6a6abe47abe61e48245edf6d899139cae8f983aaf0212b4c", True,
              "split test A: c16 probe + DFE line timing only (DRV_H=528, TrsSGC0, OutSGC=528), frame timing stock + K2 diag"),
    "putback": ("libJit_c16_split_line_putback.so", "44d2429c399647a194da4c3551131ec4ce98c1a4deb644d12ebd7d07763a1d6e", True,
                "restore all 13 stock 4.04 blocks in RAM"),
}

for name, sha, _w, _d in LIBS.values():
    actual = hashlib.sha256((HERE / name).read_bytes()).hexdigest()
    if actual != sha:
        raise SystemExit(f"Refusing to run: {name} SHA-256 mismatch ({actual} != {sha})")

sys.path.insert(0, str(K2_DIR))
import m3og  # noqa: E402

m3og.HELPER = HERE
m3og.TEST = "C16_SPLIT_LINE"
m3og.STEPS = {step: v for step, v in LIBS.items()}
m3og.PINNED = {v[1] for v in LIBS.values()}

if __name__ == "__main__":
    sys.argv = [sys.argv[0]] + ["test2" if a == "apply" else a for a in sys.argv[1:]]
    m3og.main()
