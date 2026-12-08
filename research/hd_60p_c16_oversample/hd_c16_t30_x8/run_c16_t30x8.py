#!/usr/bin/env python3
"""RAM-only launcher for hd_c16_t30_x8 (v4: right-stripe x aligned to 8) (DIAGNOSTIC): c16 at stock 29.97p timing + R1f FE records (NTSC)."""
import hashlib
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
K2_DIR = ROOT / "windows/tools/camera_tests/K2_open_gate"

LIBS = {
    "dump": ("libJit_c16_t30x8_dump.so", "9bf8ba9a904320f86deab1e292fd3d45f57d4cead311b9cd8b915056ed10a97b", False,
             "read-only: LIRO header, G+0x3c, 9 NTSC contexts, and all 135 block states"),
    "test2": ("libJit_c16_t30x8_apply.so", "d5f68d4ed4e7c0806e3ea0aeb3f7a9b9d5ffee01aeaf774b14df98598b5db371", True,
              "DIAGNOSTIC: c16 at stock 29.97p (pipe1 + APS-C 60p->c16 + K2 guard/DFELOG) + R1f v4 FE records (x 872) (131 runs) + K2 diag"),
    "putback": ("libJit_c16_t30x8_putback.so", "7077bb9209b122965fa6a32aa5dda384601baddbbaf3b7fe818ab92a6a6c488a", True,
                "restore all 135 stock 4.04 blocks in RAM"),
}

for name, sha, _w, _d in LIBS.values():
    actual = hashlib.sha256((HERE / name).read_bytes()).hexdigest()
    if actual != sha:
        raise SystemExit(f"Refusing to run: {name} SHA-256 mismatch ({actual} != {sha})")

sys.path.insert(0, str(K2_DIR))
import m3og  # noqa: E402

m3og.HELPER = HERE
m3og.TEST = "C16_T30X8"
m3og.STEPS = {step: v for step, v in LIBS.items()}
m3og.PINNED = {v[1] for v in LIBS.values()}

if __name__ == "__main__":
    sys.argv = [sys.argv[0]] + ["test2" if a == "apply" else a for a in sys.argv[1:]]
    m3og.main()
