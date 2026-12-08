#!/usr/bin/env python3
"""Read-only launcher for libJit_c16_limprobe.so (ISP rate-limiter object probe) using the K2 USB transport.

The helper opens /dev/mem O_RDONLY (pwrite64 is not compiled in), scans the av-cam reservation for the ISP rate-limiter
object by content and prints its fields into the usual result file.
"""
import hashlib
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
K2_DIR = ROOT / "windows/tools/camera_tests/K2_open_gate"
LIB_PATH = HERE / "libJit_c16_limprobe.so"
LIB_SHA = "2e3fb66ad0923701a16236fa8334adb1c75bc0d4880784a893bc0ba04667184c"

actual_sha = hashlib.sha256(LIB_PATH.read_bytes()).hexdigest()
if actual_sha != LIB_SHA:
    raise SystemExit(f"Refusing to run: {LIB_PATH.name} SHA-256 mismatch ({actual_sha} != {LIB_SHA})")

sys.path.insert(0, str(K2_DIR))
import m3og  # noqa: E402

m3og.HELPER = HERE
m3og.TEST = "C16_LIMPROBE"
m3og.STEPS = {
    "dump": (
        LIB_PATH.name,
        LIB_SHA,
        False,
        "read-only: find the ISP rate-limiter object and print its value, flag and state (/dev/mem O_RDONLY, no writes)",
    ),
}
m3og.PINNED = {LIB_SHA}

if __name__ == "__main__":
    m3og.main()
