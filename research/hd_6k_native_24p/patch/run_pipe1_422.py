#!/usr/bin/env python3
"""RAM-only launcher for hd_6k_native_if4: HD 24p container + 6K mode_id + comp 0 + encoder chroma 1 (InputFormat 4)."""
import hashlib
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
K2_DIR = ROOT / "windows/tools/camera_tests/K2_open_gate"

APPLY_PATH = HERE / "libJit_pipe1_422_apply.so"
APPLY_SHA = "28fd835ff10ce9e4dbf8e3839e249e9e765d74979aa95433bb704d5c65eeaffe"

PUTBACK_PATH = HERE / "libJit_pipe1_422_putback.so"
PUTBACK_SHA = "6df87916eb9c80ef93c40177071e3ce0e20ad204ecc0ce60acf75018c40ddae3"

for p, expected in [(APPLY_PATH, APPLY_SHA), (PUTBACK_PATH, PUTBACK_SHA)]:
    actual = hashlib.sha256(p.read_bytes()).hexdigest()
    if actual != expected:
        raise SystemExit(f"Refusing to run: {p.name} SHA-256 mismatch ({actual} != {expected})")

sys.path.insert(0, str(K2_DIR))
import m3og  # noqa: E402

m3og.HELPER = HERE
m3og.TEST = "HD6K_IF4"
m3og.STEPS = {
    "test2": (
        APPLY_PATH.name,
        APPLY_SHA,
        True,
        "hd_6k_native_if4: 25 blocks = hd_6k_native (pipe1, mode_id 0x1f in HD 24p, comp 0, HD rows High 4:2:2 194M) "
        "+ encoder chroma 1 at 0x63689922 (RAM-only; G+0x3c never written)",
    ),
    "putback": (
        PUTBACK_PATH.name,
        PUTBACK_SHA,
        True,
        "restore all 25 blocks to stock in RAM",
    ),
}
m3og.PINNED = {APPLY_SHA, PUTBACK_SHA}
# T1 helpers (current and earlier builds): recognised only to delete a leftover libJit.so; never sent.
m3og.CLEANUP_OK = {
    # hd_6k_native_test (24 blocks) apply / putback
    "c1eed9da2670cd3dd7e752e9deecdd12eecfa07e5788aecc3ac155bbef20ecd7",
    "d970bdfd76b92d27ca775a5f47ebb2a6baa0a41154ce61bba9df1c7bb0a532e3",
    "23615acb834aa8d4aa8bbd5a9683e6e4b17e11e1bdea22ca8b1db10eb6f2781d",
    "a26c88a4ff763d0ab222ddc6c18d6e31b06a1b7f04e3b27e234e9c7668880fbb",
    "ed490e6e1fc28774132b8b8d9c3ded3a6524c4ce3755407970323fff1855000e",
    "9e44af41cd4c077574100702829396bbd63c62a32cbe244e00b33778a7700737",
}

if __name__ == "__main__":
    sys.argv = [sys.argv[0]] + ["test2" if a == "apply" else a for a in sys.argv[1:]]
    m3og.main()
