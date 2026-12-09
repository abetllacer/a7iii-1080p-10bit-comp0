#!/usr/bin/env python3
"""RAM-only launcher for hd_60p_c16_fescale_lx (v5x: v4 + left-stripe lead-in x = -4) (route R1f): v4 c16 59.94p + FE pre-scale records (NTSC)."""
import hashlib
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
K2_DIR = ROOT / "windows/tools/camera_tests/K2_open_gate"

LIBS = {
    "dump": ("libJit_c16_felx_dump.so", "e524f6f2b70457f2b105d47bf35e56db40339489bc1d7a3b948663d3a051e909", False,
             "read-only: LIRO header, G+0x3c, 9 NTSC contexts, and all 162 block states"),
    "test2": ("libJit_c16_felx_apply.so", "e746fedd311b08af8261d6ec66601e4728e047fe3005242a4d1f8a706867277d", True,
              "R1f: v4 c16 59.94p (24 blocks) + FE pre-scale 1.984 in both c16 stripe records (131 runs, v3: v1 + crop windows + right-stripe x) + K2 diag"),
    "putback": ("libJit_c16_felx_putback.so", "66bb4b59db8be5f29f70c9c4d47e493676cd967fc91e71aeae402328bfe2cf7a", True,
                "restore all 162 stock 4.04 blocks in RAM"),
}

for name, sha, _w, _d in LIBS.values():
    actual = hashlib.sha256((HERE / name).read_bytes()).hexdigest()
    if actual != sha:
        raise SystemExit(f"Refusing to run: {name} SHA-256 mismatch ({actual} != {sha})")

sys.path.insert(0, str(K2_DIR))
import m3og  # noqa: E402

m3og.HELPER = HERE
m3og.TEST = "C16_FELX"
m3og.STEPS = {step: v for step, v in LIBS.items()}
m3og.PINNED = {v[1] for v in LIBS.values()}

if __name__ == "__main__":
    sys.argv = [sys.argv[0]] + ["test2" if a == "apply" else a for a in sys.argv[1:]]
    m3og.main()
