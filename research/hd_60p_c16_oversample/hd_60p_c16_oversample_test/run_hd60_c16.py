#!/usr/bin/env python3
"""RAM-only launcher for APS-C 4K (c16, 3840x2160 1:1 12-bit) -> 1080p 59.94p High 4:2:2 194M EXPERIMENT.

Steps: dump (read-only), apply, putback. Each library is pinned by SHA-256 and uploaded by the
K2 USB service transport, which also reads back and deletes the result file.
"""
import hashlib
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
K2_DIR = ROOT / "windows/tools/camera_tests/K2_open_gate"

LIBS = {
    "dump": ("libJit_hd60_c16_dump.so", "52d5b3ad7daddde9c46ae5e9369de8070c37c83e1b63ccf139e89bc5795fb125", False,
             "read-only: LIRO header, G+0x3c, 6 identity contexts, and all 22 block states"),
    "test2": ("libJit_hd60_c16_apply.so", "3dd263ddf8adf7762dffc2894ded58e2cc959c97af1fabd48f434313d401e7ca", True,
              "APS-C 4K (c16) -> 1080p 59.94p High 4:2:2 194M (22 blocks, 69 bytes, RAM-only, comp=1)"),
    "putback": ("libJit_hd60_c16_putback.so", "a18ca03e6ea8e39f14404049e2df955acaba1d775f2ad865960c94eb81bb1c42", True,
                "restore all 22 stock 4.04 blocks in RAM"),
}

for name, sha, _w, _d in LIBS.values():
    actual = hashlib.sha256((HERE / name).read_bytes()).hexdigest()
    if actual != sha:
        raise SystemExit(f"Refusing to run: {name} SHA-256 mismatch ({actual} != {sha})")

sys.path.insert(0, str(K2_DIR))
import m3og  # noqa: E402

m3og.HELPER = HERE
m3og.TEST = "HD60_C16"
m3og.STEPS = {step: v for step, v in LIBS.items()}
m3og.PINNED = {v[1] for v in LIBS.values()}

if __name__ == "__main__":
    sys.argv = [sys.argv[0]] + ["test2" if a == "apply" else a for a in sys.argv[1:]]
    m3og.main()
