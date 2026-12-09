#!/usr/bin/env python3
"""RAM-only launcher for hd_c16_t30_h6281xw (BISECT, H only at 6281 + lead-in x + +0x498_out+4 (v5c): 2488x2160): c16 at stock 29.97p timing + one-axis R1f FE records (NTSC)."""
import hashlib
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
K2_DIR = ROOT / "windows/tools/camera_tests/K2_open_gate"

LIBS = {
    "dump": ("libJit_c16_t30h6281xw_dump.so", "60c25d181d7edaa1259e27bb6080a62fd583e857819d77ea2728598c174fcee2", False,
             "read-only: LIRO header, G+0x3c, 9 NTSC contexts, and all 126 block states"),
    "test2": ("libJit_c16_t30h6281xw_apply.so", "acf80338c28cc34f0ccbb419c4051a65704584409f720a908342f857efe59e6b", True,
              "DIAGNOSTIC: c16 at stock 29.97p (pipe1 + APS-C 60p->c16 + K2 guard/DFELOG) + R1f FE records, H only at 6281 + lead-in x + +0x498_out+4 (v5c): 2488x2160 + K2 diag"),
    "putback": ("libJit_c16_t30h6281xw_putback.so", "0b0fbdd522f3ee545904d9b972d08c54f4e1b636cf3bd6410881a7d14d1cf4d0", True,
                "restore all 126 stock 4.04 blocks in RAM"),
}

for name, sha, _w, _d in LIBS.values():
    actual = hashlib.sha256((HERE / name).read_bytes()).hexdigest()
    if actual != sha:
        raise SystemExit(f"Refusing to run: {name} SHA-256 mismatch ({actual} != {sha})")

sys.path.insert(0, str(K2_DIR))
import m3og  # noqa: E402

m3og.HELPER = HERE
m3og.TEST = "C16_T30H6281XW"
m3og.STEPS = {step: v for step, v in LIBS.items()}
m3og.PINNED = {v[1] for v in LIBS.values()}

if __name__ == "__main__":
    sys.argv = [sys.argv[0]] + ["test2" if a == "apply" else a for a in sys.argv[1:]]
    m3og.main()
