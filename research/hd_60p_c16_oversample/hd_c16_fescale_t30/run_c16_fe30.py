#!/usr/bin/env python3
"""RAM-only launcher for hd_c16_fescale_t30 (DIAGNOSTIC): c16 at stock 29.97p timing + R1f FE records (NTSC)."""
import hashlib
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
K2_DIR = ROOT / "windows/tools/camera_tests/K2_open_gate"

LIBS = {
    "dump": ("libJit_c16_fe30_dump.so", "d2304d52216960f80b71db24448bc4366423e78eb547887f860bb472b9056e00", False,
             "read-only: LIRO header, G+0x3c, 9 NTSC contexts, and all 135 block states"),
    "test2": ("libJit_c16_fe30_apply.so", "fbdba311cff40529a4f7cec863248639f6a99ae7214ab0e0862005847081c881", True,
              "DIAGNOSTIC: c16 at stock 29.97p (pipe1 + APS-C 60p->c16 + K2 guard/DFELOG) + R1f v3 FE records (131 runs) + K2 diag"),
    "putback": ("libJit_c16_fe30_putback.so", "bd7a05f9ce578881a21d1980717f19d0e390effdaf85f494e350519181943346", True,
                "restore all 135 stock 4.04 blocks in RAM"),
}

for name, sha, _w, _d in LIBS.values():
    actual = hashlib.sha256((HERE / name).read_bytes()).hexdigest()
    if actual != sha:
        raise SystemExit(f"Refusing to run: {name} SHA-256 mismatch ({actual} != {sha})")

sys.path.insert(0, str(K2_DIR))
import m3og  # noqa: E402

m3og.HELPER = HERE
m3og.TEST = "C16_FE30"
m3og.STEPS = {step: v for step, v in LIBS.items()}
m3og.PINNED = {v[1] for v in LIBS.values()}

if __name__ == "__main__":
    sys.argv = [sys.argv[0]] + ["test2" if a == "apply" else a for a in sys.argv[1:]]
    m3og.main()
