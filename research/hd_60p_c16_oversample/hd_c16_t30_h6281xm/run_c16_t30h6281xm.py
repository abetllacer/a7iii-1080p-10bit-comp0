#!/usr/bin/env python3
"""RAM-only launcher for hd_c16_t30_h6281xm (BISECT, H only at 6281 + lead-in x + margins_0x05c/0x070/0x098 (v5c): 2492x2160): c16 at stock 29.97p timing + one-axis R1f FE records (NTSC)."""
import hashlib
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
K2_DIR = ROOT / "windows/tools/camera_tests/K2_open_gate"

LIBS = {
    "dump": ("libJit_c16_t30h6281xm_dump.so", "d768028b7b93ff68b2c25d672b17207fc14f892e8f4ee4ef83565c5903146389", False,
             "read-only: LIRO header, G+0x3c, 9 NTSC contexts, and all 130 block states"),
    "test2": ("libJit_c16_t30h6281xm_apply.so", "9386ad6d999d4cff5066efc47ba6334f39d1933d0d56c5943137d32dd44d2050", True,
              "DIAGNOSTIC: c16 at stock 29.97p (pipe1 + APS-C 60p->c16 + K2 guard/DFELOG) + R1f FE records, H only at 6281 + lead-in x + margins_0x05c/0x070/0x098 (v5c): 2492x2160 + K2 diag"),
    "putback": ("libJit_c16_t30h6281xm_putback.so", "fefdafd12f4265d649a6fd266346a5a62e7986809980afc0405151eb703a5929", True,
                "restore all 130 stock 4.04 blocks in RAM"),
}

for name, sha, _w, _d in LIBS.values():
    actual = hashlib.sha256((HERE / name).read_bytes()).hexdigest()
    if actual != sha:
        raise SystemExit(f"Refusing to run: {name} SHA-256 mismatch ({actual} != {sha})")

sys.path.insert(0, str(K2_DIR))
import m3og  # noqa: E402

m3og.HELPER = HERE
m3og.TEST = "C16_T30H6281XM"
m3og.STEPS = {step: v for step, v in LIBS.items()}
m3og.PINNED = {v[1] for v in LIBS.values()}

if __name__ == "__main__":
    sys.argv = [sys.argv[0]] + ["test2" if a == "apply" else a for a in sys.argv[1:]]
    m3og.main()
