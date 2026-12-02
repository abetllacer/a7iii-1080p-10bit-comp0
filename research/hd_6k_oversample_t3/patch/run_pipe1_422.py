#!/usr/bin/env python3
"""RAM-only launcher for T3: pipeline 1 (T1 getter patch) + 4K 24p 100M encoder rows -> High 4:2:2 10-bit coding."""
import hashlib
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
K2_DIR = ROOT / "windows/tools/camera_tests/K2_open_gate"

APPLY_PATH = HERE / "libJit_pipe1_422_apply.so"
APPLY_SHA = "ec97b5fd15de88c4f120905e4c3d20982936c1fac00cc95b9b26f0f335049586"

PUTBACK_PATH = HERE / "libJit_pipe1_422_putback.so"
PUTBACK_SHA = "b80e1375df8ee894d59b2316c87a95ef98839c3c77b9e0ba9bbe73f689e0533b"

for p, expected in [(APPLY_PATH, APPLY_SHA), (PUTBACK_PATH, PUTBACK_SHA)]:
    actual = hashlib.sha256(p.read_bytes()).hexdigest()
    if actual != expected:
        raise SystemExit(f"Refusing to run: {p.name} SHA-256 mismatch ({actual} != {expected})")

sys.path.insert(0, str(K2_DIR))
import m3og  # noqa: E402

m3og.HELPER = HERE
m3og.TEST = "PIPE1_422"
m3og.STEPS = {
    "test2": (
        APPLY_PATH.name,
        APPLY_SHA,
        True,
        "T3: pipeline 1 (getter 0x63957624 -> 1) + 4K 24p 100M encoder rows -> High 4:2:2 10-bit coding "
        "(RAM-only; G+0x3c never written)",
    ),
    "putback": (
        PUTBACK_PATH.name,
        PUTBACK_SHA,
        True,
        "restore the stock getter and the stock 4K 24p 100M encoder rows in RAM",
    ),
}
m3og.PINNED = {APPLY_SHA, PUTBACK_SHA}
# T1 helpers (current and earlier builds): recognised only to delete a leftover libJit.so; never sent.
m3og.CLEANUP_OK = {
    "23615acb834aa8d4aa8bbd5a9683e6e4b17e11e1bdea22ca8b1db10eb6f2781d",
    "a26c88a4ff763d0ab222ddc6c18d6e31b06a1b7f04e3b27e234e9c7668880fbb",
    "ed490e6e1fc28774132b8b8d9c3ded3a6524c4ce3755407970323fff1855000e",
    "9e44af41cd4c077574100702829396bbd63c62a32cbe244e00b33778a7700737",
}

if __name__ == "__main__":
    sys.argv = [sys.argv[0]] + ["test2" if a == "apply" else a for a in sys.argv[1:]]
    m3og.main()
