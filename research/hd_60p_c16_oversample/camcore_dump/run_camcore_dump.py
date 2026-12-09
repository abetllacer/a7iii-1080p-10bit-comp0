#!/usr/bin/env python3
"""Read-only launcher for libJit_camcore_dump.so using the K2 USB transport.

Never modifies camera memory or Kit 3 files. Only permits the pinned read-only
`libJit_camcore_dump.so` helper.
"""
import hashlib
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
K2_DIR = ROOT / "windows/tools/camera_tests/K2_open_gate"
LIB_PATH = HERE / "libJit_camcore_dump.so"
LIB_SHA = "1d6a2d8052c6c29aa880db4d792111c5a39f3d3747aa02735463572f6e1625e1"

actual_sha = hashlib.sha256(LIB_PATH.read_bytes()).hexdigest()
if actual_sha != LIB_SHA:
    raise SystemExit(f"Refusing to run: {LIB_PATH.name} SHA-256 mismatch ({actual_sha} != {LIB_SHA})")

sys.path.insert(0, str(K2_DIR))
import m3og  # noqa: E402

m3og.HELPER = HERE
m3og.TEST = "CAMCORE_DUMP"
m3og.STEPS = {
    "dump": (
        LIB_PATH.name,
        LIB_SHA,
        False,
        "read-only CamCore object dump (AIF5/PFR trace) plus the YC tables",
    ),
}
m3og.PINNED = {LIB_SHA}

if __name__ == "__main__":
    m3og.main()
