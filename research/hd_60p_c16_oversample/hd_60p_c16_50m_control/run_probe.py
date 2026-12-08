#!/usr/bin/env python3
"""RAM-only launcher for 4-block (8B) stock-timing c16 isolation probe."""
import hashlib
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
K2_DIR = ROOT / "windows/tools/camera_tests/K2_open_gate"

SHA = "49a5dab210d931abf7da2f5e83993fe03ad5bf8646210a8b40a54bd315cd34ba"
LIB = HERE / "libJit_hd60_c16_probe.so"
actual = hashlib.sha256(LIB.read_bytes()).hexdigest()
if actual != SHA:
    raise SystemExit(f"SHA mismatch: {actual} != {SHA}")

sys.path.insert(0, str(K2_DIR))
import m3og  # noqa: E402

m3og.HELPER = HERE
m3og.TEST = "HD60_C16_PROBE"
m3og.STEPS = {
    "test2": ("libJit_hd60_c16_probe.so", SHA, True,
              "4-block stock-timing c16 probe (pipe1 + 0x32->0x4c + K2 diag, ZERO timing edits)"),
}
m3og.PINNED = {SHA}

if __name__ == "__main__":
    sys.argv = [sys.argv[0], "test2"] + sys.argv[1:]
    m3og.main()
