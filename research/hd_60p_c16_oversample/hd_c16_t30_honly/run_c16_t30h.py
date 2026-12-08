#!/usr/bin/env python3
"""RAM-only launcher for hd_c16_t30_honly (BISECT, H only: 1923x2160): c16 at stock 29.97p timing + one-axis R1f FE records (NTSC)."""
import hashlib
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
K2_DIR = ROOT / "windows/tools/camera_tests/K2_open_gate"

LIBS = {
    "dump": ("libJit_c16_t30h_dump.so", "62b0544728aa7a0798100ffa9c3b3c888028c8c1216999be02ed8359f6e4cd66", False,
             "read-only: LIRO header, G+0x3c, 9 NTSC contexts, and all 119 block states"),
    "test2": ("libJit_c16_t30h_apply.so", "c15ee3691fed741caf3b2dd19bec2722804e6f62dc8765a7075e323a928aca57", True,
              "DIAGNOSTIC: c16 at stock 29.97p (pipe1 + APS-C 60p->c16 + K2 guard/DFELOG) + R1f FE records, H only: 1923x2160 + K2 diag"),
    "putback": ("libJit_c16_t30h_putback.so", "bd41504d17175d89ccd4472b1cfb343d18156f622abef7a4feab07a6d037be9a", True,
                "restore all 119 stock 4.04 blocks in RAM"),
}

for name, sha, _w, _d in LIBS.values():
    actual = hashlib.sha256((HERE / name).read_bytes()).hexdigest()
    if actual != sha:
        raise SystemExit(f"Refusing to run: {name} SHA-256 mismatch ({actual} != {sha})")

sys.path.insert(0, str(K2_DIR))
import m3og  # noqa: E402

m3og.HELPER = HERE
m3og.TEST = "C16_T30H"
m3og.STEPS = {step: v for step, v in LIBS.items()}
m3og.PINNED = {v[1] for v in LIBS.values()}

if __name__ == "__main__":
    sys.argv = [sys.argv[0]] + ["test2" if a == "apply" else a for a in sys.argv[1:]]
    m3og.main()
