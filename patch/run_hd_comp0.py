#!/usr/bin/env python3
"""RAM-only launcher for Sony A7 III (ILCE-7M3 fw 4.04) 1080p comp=0 10-bit 4:2:2."""
import hashlib
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
K2_DIR = ROOT / "windows/tools/camera_tests/K2_open_gate"

APPLY_PATH = HERE / "libJit_hd_comp0_apply.so"
APPLY_SHA = "a58587d996a2808f560397406e29ce2b71cd7a6a96ab9fdb84ad9952eec81506"

PUTBACK_PATH = HERE / "libJit_hd_comp0_putback.so"
PUTBACK_SHA = "3e38cdadeb7a01543e2c738a0ba2ee3bfdd36c9df5830a96fa411d9fd3bb2b77"

for p, expected in [(APPLY_PATH, APPLY_SHA), (PUTBACK_PATH, PUTBACK_SHA)]:
    actual = hashlib.sha256(p.read_bytes()).hexdigest()
    if actual != expected:
        raise SystemExit(f"Refusing to run: {p.name} SHA-256 mismatch ({actual} != {expected})")

sys.path.insert(0, str(K2_DIR))
import m3og  # noqa: E402

m3og.HELPER = HERE
m3og.TEST = "HD_COMP0"
m3og.STEPS = {
    "test2": (
        APPLY_PATH.name,
        APPLY_SHA,
        True,
        "1080p comp=0 + pool 0x2d9 + 50M avc422 (RAM-only)",
    ),
    "putback": (
        PUTBACK_PATH.name,
        PUTBACK_SHA,
        True,
        "restore stock 4.04 1080p YC mode table and 50M avc profiles in RAM",
    ),
}
m3og.PINNED = {APPLY_SHA, PUTBACK_SHA}

if __name__ == "__main__":
    sys.argv = [sys.argv[0]] + ["test2" if a == "apply" else a for a in sys.argv[1:]]
    m3og.main()
