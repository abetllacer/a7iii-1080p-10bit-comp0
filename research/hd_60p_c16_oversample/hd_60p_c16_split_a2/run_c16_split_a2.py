#!/usr/bin/env python3
"""RAM-only launcher for the 9-block c16 split test A2 (probe + DRV_H + TrsSGC0, NTSC, OutSGC and frame timing stock)."""
import hashlib
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
K2_DIR = ROOT / "windows/tools/camera_tests/K2_open_gate"

LIBS = {
    "dump": ("libJit_c16_split_a2_dump.so", "c91e60197e85e77f6d2584af1ea206a06aef014c1363ba2425286dbe2c789cd5", False,
             "read-only: LIRO header, G+0x3c, 8 NTSC contexts, and all 9 block states"),
    "test2": ("libJit_c16_split_a2_apply.so", "64b93b70e15386180e7481478c0992e331b83db426848896de96dce9ce590ccd", True,
              "split test A2: c16 probe + DRV_H=528 + TrsSGC0 only (OutSGC and frame timing stock) + K2 diag"),
    "putback": ("libJit_c16_split_a2_putback.so", "56a33ed3767073a0e6d84d0f211e0d6211ed428ad011744c1dc10c7a6baf4c45", True,
                "restore all 9 stock 4.04 blocks in RAM"),
}

for name, sha, _w, _d in LIBS.values():
    actual = hashlib.sha256((HERE / name).read_bytes()).hexdigest()
    if actual != sha:
        raise SystemExit(f"Refusing to run: {name} SHA-256 mismatch ({actual} != {sha})")

sys.path.insert(0, str(K2_DIR))
import m3og  # noqa: E402

m3og.HELPER = HERE
m3og.TEST = "C16_SPLIT_A2"
m3og.STEPS = {step: v for step, v in LIBS.items()}
m3og.PINNED = {v[1] for v in LIBS.values()}

if __name__ == "__main__":
    sys.argv = [sys.argv[0]] + ["test2" if a == "apply" else a for a in sys.argv[1:]]
    m3og.main()
