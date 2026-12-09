#!/usr/bin/env python3
"""Read-only launcher for libJit_isp_reg_dump.so using the K2 USB transport.

Never modifies camera memory or Kit 3 files. Only permits the pinned read-only
`libJit_isp_reg_dump.so` helper.
"""
import hashlib
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
K2_DIR = ROOT / "windows/tools/camera_tests/K2_open_gate"
LIB_PATH = HERE / "libJit_isp_reg_dump.so"
LIB_SHA = "07e76ca4735760443cda50504b1ad580accff4413fb4968dfc3f4502e1773636"

actual_sha = hashlib.sha256(LIB_PATH.read_bytes()).hexdigest()
if actual_sha != LIB_SHA:
    raise SystemExit(f"Refusing to run: {LIB_PATH.name} SHA-256 mismatch ({actual_sha} != {LIB_SHA})")

sys.path.insert(0, str(K2_DIR))
import m3og  # noqa: E402

m3og.HELPER = HERE
m3og.TEST = "ISP_REG_DUMP"
m3og.STEPS = {
    "dump": (
        LIB_PATH.name,
        LIB_SHA,
        False,
        "read-only CamCore dump + 22 ISP PFR / AIF W1-W2 registers (mmap PROT_READ)",
    ),
}
m3og.PINNED = {LIB_SHA}

if __name__ == "__main__":
    m3og.main()
