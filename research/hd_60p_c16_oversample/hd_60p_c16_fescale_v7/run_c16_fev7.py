#!/usr/bin/env python3
"""RAM-only launcher for hd_60p_c16_fescale_v7 (v7: 59.94p 2x2 oversampled 1080p + all 4+1 FE/ISP fixes) (route R1f): v4 c16 59.94p + FE pre-scale records (NTSC)."""
import hashlib
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
K2_DIR = ROOT / "windows/tools/camera_tests/K2_open_gate"

LIBS = {
    "dump": ("libJit_c16_fev7_dump.so", "b16e18b632090aaff1b080f6ee38b76cbc2e3c34c2718f3b1dee988c278abaf4", False,
             "read-only: LIRO header, G+0x3c, 9 NTSC contexts, and all 161 block states"),
    "test2": ("libJit_c16_fev7_apply.so", "c467b9c11f3dde8e7478dc1a3374bf62ae89426171469dbe7cf01087fa81721f", True,
              "R1f v7e: 0x63934dde 4b->4d + PFR 0xd4=160 + v4[1:] c16 59.94p + FE pre-scale 8128x8128 (137 blocks) + K2 diag"),
    "putback": ("libJit_c16_fev7_putback.so", "8cda2613818fc67e7b67432cdacd998b20b444480d0bbe34f18ca677cf882cda", True,
                "restore all 161 stock 4.04 blocks in RAM"),
}

for name, sha, _w, _d in LIBS.values():
    actual = hashlib.sha256((HERE / name).read_bytes()).hexdigest()
    if actual != sha:
        raise SystemExit(f"Refusing to run: {name} SHA-256 mismatch ({actual} != {sha})")

sys.path.insert(0, str(K2_DIR))
import m3og  # noqa: E402

m3og.HELPER = HERE
m3og.TEST = "C16_FEV7"
m3og.STEPS = {step: v for step, v in LIBS.items()}
m3og.PINNED = {v[1] for v in LIBS.values()}

if __name__ == "__main__":
    sys.argv = [sys.argv[0]] + ["test2" if a == "apply" else a for a in sys.argv[1:]]
    m3og.main()
