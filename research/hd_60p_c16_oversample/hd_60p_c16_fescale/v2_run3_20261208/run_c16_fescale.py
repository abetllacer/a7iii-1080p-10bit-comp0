#!/usr/bin/env python3
"""RAM-only launcher for hd_60p_c16_fescale (route R1f): v4 c16 59.94p + FE pre-scale records (NTSC)."""
import hashlib
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
K2_DIR = ROOT / "windows/tools/camera_tests/K2_open_gate"

LIBS = {
    "dump": ("libJit_c16_fescale_dump.so", "0d8dc1bbd59fe357ea00d0cbff214b63c0c836e7530802e4254d454a32a6207e", False,
             "read-only: LIRO header, G+0x3c, 9 NTSC contexts, and all 165 block states"),
    "test2": ("libJit_c16_fescale_apply.so", "2092f838a970994f21722e0621b1e3f24ca2da21601d115c1965b2f6a71ec4e2", True,
              "R1f: v4 c16 59.94p (24 blocks) + FE pre-scale 1.984 in both c16 stripe records (141 runs, v2 layout: crop windows, R x, resized flags) + K2 diag"),
    "putback": ("libJit_c16_fescale_putback.so", "77899aca478968633d0254cbb8c5fc36bdc8cc9a5a6ce97aa69b8dad99e84433", True,
                "restore all 165 stock 4.04 blocks in RAM"),
}

for name, sha, _w, _d in LIBS.values():
    actual = hashlib.sha256((HERE / name).read_bytes()).hexdigest()
    if actual != sha:
        raise SystemExit(f"Refusing to run: {name} SHA-256 mismatch ({actual} != {sha})")

sys.path.insert(0, str(K2_DIR))
import m3og  # noqa: E402

m3og.HELPER = HERE
m3og.TEST = "C16_FESCALE"
m3og.STEPS = {step: v for step, v in LIBS.items()}
m3og.PINNED = {v[1] for v in LIBS.values()}

if __name__ == "__main__":
    sys.argv = [sys.argv[0]] + ["test2" if a == "apply" else a for a in sys.argv[1:]]
    m3og.main()
