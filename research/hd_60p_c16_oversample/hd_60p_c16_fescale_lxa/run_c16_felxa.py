#!/usr/bin/env python3
"""RAM-only launcher for hd_60p_c16_fescale_lxa (v6: v4 + lead-in x = -4 + stripes 1024/1024) (route R1f): v4 c16 59.94p + FE pre-scale records (NTSC)."""
import hashlib
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
K2_DIR = ROOT / "windows/tools/camera_tests/K2_open_gate"

LIBS = {
    "dump": ("libJit_c16_felxa_dump.so", "45f9beefe2a331de96d17f3e79b910f71d0c79183d6f12a91d82e94ce052c45e", False,
             "read-only: LIRO header, G+0x3c, 9 NTSC contexts, and all 162 block states"),
    "test2": ("libJit_c16_felxa_apply.so", "19d4d8088350396cc96de3fb92a4c4e4e61b4a4e1abfc182d307c05efdd83157", True,
              "R1f: v4 c16 59.94p (24 blocks) + FE pre-scale 1.984 in both c16 stripe records (131 runs, v3: v1 + crop windows + right-stripe x) + K2 diag"),
    "putback": ("libJit_c16_felxa_putback.so", "5ff8707daad49375e9946afbad596b48e3de42691ab437569752d075d2155274", True,
                "restore all 162 stock 4.04 blocks in RAM"),
}

for name, sha, _w, _d in LIBS.values():
    actual = hashlib.sha256((HERE / name).read_bytes()).hexdigest()
    if actual != sha:
        raise SystemExit(f"Refusing to run: {name} SHA-256 mismatch ({actual} != {sha})")

sys.path.insert(0, str(K2_DIR))
import m3og  # noqa: E402

m3og.HELPER = HERE
m3og.TEST = "C16_FELXA"
m3og.STEPS = {step: v for step, v in LIBS.items()}
m3og.PINNED = {v[1] for v in LIBS.values()}

if __name__ == "__main__":
    sys.argv = [sys.argv[0]] + ["test2" if a == "apply" else a for a in sys.argv[1:]]
    m3og.main()
