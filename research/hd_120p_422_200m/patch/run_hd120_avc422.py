#!/usr/bin/env python3
"""RAM-only launcher for the XAVC S HD 120p 100M -> High 4:2:2 10-bit, 200 Mbps encoder-row EXPERIMENT.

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
    "dump": ("libJit_hd120_avc422_dump.so", "5b3d55fe80e724d775058dcef18932794022641fac3e46fac667d4462ca14a63", False,
             "read-only: LIRO header, HD 120p 100M row contexts, the five 120p encoder blocks"),
    "test2": ("libJit_hd120_avc422_apply.so", "e3b12a3617fcf4893cee881d1cedea1fa818d52ce7498583495c2bfeb64163d3", True,
              "HD 120p 100M rows -> High 4:2:2 10-bit, 200 Mbps target (5 blocks, 18 bytes, RAM-only)"),
    "putback": ("libJit_hd120_avc422_putback.so", "4a3efb998986be08d77cf9fd41107a7651cfd8236513d73f67305b12eb316747", True,
                "restore the stock 4.04 HD 120p 100M encoder rows in RAM"),
}

for name, sha, _w, _d in LIBS.values():
    actual = hashlib.sha256((HERE / name).read_bytes()).hexdigest()
    if actual != sha:
        raise SystemExit(f"Refusing to run: {name} SHA-256 mismatch ({actual} != {sha})")

sys.path.insert(0, str(K2_DIR))
import m3og  # noqa: E402

m3og.HELPER = HERE
m3og.TEST = "HD120_AVC422"
m3og.STEPS = {step: v for step, v in LIBS.items()}
m3og.PINNED = {v[1] for v in LIBS.values()}

if __name__ == "__main__":
    # K2 only accepts the step names dump / test2 / putback
    sys.argv = [sys.argv[0]] + ["test2" if a == "apply" else a for a in sys.argv[1:]]
    m3og.main()
