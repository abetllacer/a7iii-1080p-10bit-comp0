#!/usr/bin/env python3
"""RAM-only launcher for hd_60p_c16_fescale_x8 (v4: right-stripe x aligned to 8) (route R1f): v4 c16 59.94p + FE pre-scale records (NTSC)."""
import hashlib
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
K2_DIR = ROOT / "windows/tools/camera_tests/K2_open_gate"

LIBS = {
    "dump": ("libJit_c16_fex8_dump.so", "9854613e94a332168d8d7035623a5760fc8b533ca56d0489ad3f8dfa10cea3c6", False,
             "read-only: LIRO header, G+0x3c, 9 NTSC contexts, and all 155 block states"),
    "test2": ("libJit_c16_fex8_apply.so", "9ab3365aa5f89bf9253ac963534b8476250b2693d9979713392dafe354411194", True,
              "R1f: v4 c16 59.94p (24 blocks) + FE pre-scale 1.984 in both c16 stripe records (131 runs, v3: v1 + crop windows + right-stripe x) + K2 diag"),
    "putback": ("libJit_c16_fex8_putback.so", "a41ff7360c34d04bc6c1db4f685e52a0ba6961cc31cda66a257e96a7a4915fd3", True,
                "restore all 155 stock 4.04 blocks in RAM"),
}

for name, sha, _w, _d in LIBS.values():
    actual = hashlib.sha256((HERE / name).read_bytes()).hexdigest()
    if actual != sha:
        raise SystemExit(f"Refusing to run: {name} SHA-256 mismatch ({actual} != {sha})")

sys.path.insert(0, str(K2_DIR))
import m3og  # noqa: E402

m3og.HELPER = HERE
m3og.TEST = "C16_FEX8"
m3og.STEPS = {step: v for step, v in LIBS.items()}
m3og.PINNED = {v[1] for v in LIBS.values()}

if __name__ == "__main__":
    sys.argv = [sys.argv[0]] + ["test2" if a == "apply" else a for a in sys.argv[1:]]
    m3og.main()
