#!/usr/bin/env python3
"""RAM-only launcher for hd_60p_c16_fescale (route R1f): v4 c16 59.94p + FE pre-scale records (NTSC)."""
import hashlib
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
K2_DIR = ROOT / "windows/tools/camera_tests/K2_open_gate"

LIBS = {
    "dump": ("libJit_c16_fescale_dump.so", "653e88f5f24c1f2ce2e37443b0874024909ee494a0cb66e9082a237467a070b5", False,
             "read-only: LIRO header, G+0x3c, 9 NTSC contexts, and all 155 block states"),
    "test2": ("libJit_c16_fescale_apply.so", "f1c0e7919d254c5cf39ec7c7fbafd440fe04dea13a176ca30bf37adc528d39b0", True,
              "R1f: v4 c16 59.94p (24 blocks) + FE pre-scale 1.984 in both c16 stripe records (131 runs, v3: v1 + crop windows + right-stripe x) + K2 diag"),
    "putback": ("libJit_c16_fescale_putback.so", "e76ecbf46560c4e66785fdce3fe43c8336b2b4ea707d708fccc2387191548649", True,
                "restore all 155 stock 4.04 blocks in RAM"),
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
