#!/usr/bin/env python3
"""RAM-only launcher for 24-block v4 50M control (APS-C 4K c16 -> 1080p 59.94p: SGC_V=2640, VdNum=1, OutSGC=528)."""
import hashlib
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
K2_DIR = ROOT / "windows/tools/camera_tests/K2_open_gate"

LIBS = {
    "dump": ("libJit_hd60_c16_50m_dump.so", "2354005d064eea3b5428375829cba9a7e38fe80074f7d2345ae6d57e4bc7467c", False,
             "read-only: LIRO header, G+0x3c, 7 contexts, and all 24 block states (v4: SGC_V=2640, VdNum=1)"),
    "test2": ("libJit_hd60_c16_50m_apply.so", "deb3b7d45df385f5b32fd1454817c116ffc04cacdd683c9868331508bc34ac07", True,
              "v4 APS-C 4K (c16) -> 1080p 59.94p 50M control (SGC_V=2640, VdNum=1, OutSGC=528, TrsSub=2218 + K2 diag)"),
    "putback": ("libJit_hd60_c16_50m_putback.so", "783c0310c152251e07f97adc1b8ac309333a5477f1ef5ad609537b799802cd4a", True,
                "restore all 24 stock 4.04 blocks in RAM"),
}

for name, sha, _w, _d in LIBS.values():
    actual = hashlib.sha256((HERE / name).read_bytes()).hexdigest()
    if actual != sha:
        raise SystemExit(f"Refusing to run: {name} SHA-256 mismatch ({actual} != {sha})")

sys.path.insert(0, str(K2_DIR))
import m3og  # noqa: E402

m3og.HELPER = HERE
m3og.TEST = "HD60_C16_50M"
m3og.STEPS = {step: v for step, v in LIBS.items()}
m3og.PINNED = {v[1] for v in LIBS.values()}

if __name__ == "__main__":
    sys.argv = [sys.argv[0]] + ["test2" if a == "apply" else a for a in sys.argv[1:]]
    m3og.main()
