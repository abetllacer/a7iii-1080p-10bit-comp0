#!/usr/bin/env python3
"""RAM-only launcher for the 15-block c16 split test A3 (split A + ISP rate limiter off, NTSC)."""
import hashlib
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
K2_DIR = ROOT / "windows/tools/camera_tests/K2_open_gate"

LIBS = {
    "dump": ("libJit_c16_split_a3_dump.so", "6d9c163cf1644e68a0606c20f1ac575e77a38dc2ec96694fc89ea25b9faf842e", False,
             "read-only: LIRO header, G+0x3c, 8 NTSC contexts, and all 15 block states"),
    "test2": ("libJit_c16_split_a3_apply.so", "a4baa3960b6db250b908b75398673b82194635279394b3975ec5558dcfca06e7", True,
              "split test A: c16 probe + DFE line timing only (DRV_H=528, TrsSGC0, OutSGC=528), frame timing stock + K2 diag"),
    "putback": ("libJit_c16_split_a3_putback.so", "33d7e64241aa70612885062559182e29b0b20e98760e2650fb5e10fda269a2cf", True,
                "restore all 15 stock 4.04 blocks in RAM"),
}

for name, sha, _w, _d in LIBS.values():
    actual = hashlib.sha256((HERE / name).read_bytes()).hexdigest()
    if actual != sha:
        raise SystemExit(f"Refusing to run: {name} SHA-256 mismatch ({actual} != {sha})")

sys.path.insert(0, str(K2_DIR))
import m3og  # noqa: E402

m3og.HELPER = HERE
m3og.TEST = "C16_SPLIT_A3"
m3og.STEPS = {step: v for step, v in LIBS.items()}
m3og.PINNED = {v[1] for v in LIBS.values()}

if __name__ == "__main__":
    sys.argv = [sys.argv[0]] + ["test2" if a == "apply" else a for a in sys.argv[1:]]
    m3og.main()
