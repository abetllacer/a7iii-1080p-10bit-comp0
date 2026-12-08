#!/usr/bin/env python3
"""RAM-only launcher for the 23-block PAL 50p c16 50M control (APS-C 4K c16 -> 1080p 50.00p, stock 50M encoder)."""
import hashlib
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
K2_DIR = ROOT / "windows/tools/camera_tests/K2_open_gate"

LIBS = {
    "dump": ("libJit_hd50_c16_50m_dump.so", "5f4c3db7a2ff5724d5044117166b20b0bae214908211b8058440b4afa48c7600", False,
             "read-only: LIRO header, G+0x3c, 8 PAL contexts, and all 23 block states"),
    "test2": ("libJit_hd50_c16_50m_apply.so", "ae72739f5b7c01b749d00f276017af63afccbc79c990b78bf7137bdae5c4cfba", True,
              "PAL APS-C 4K (c16) -> 1080p 50.00p 50M control (VdNum=1, DRV_H=628, OutSGC=628 + K2 diag)"),
    "putback": ("libJit_hd50_c16_50m_putback.so", "d4426880ec170f822df09570175a9e658b576d383acfdc4c72959b2d6a5b2d73", True,
                "restore all 23 stock 4.04 blocks in RAM"),
}

for name, sha, _w, _d in LIBS.values():
    actual = hashlib.sha256((HERE / name).read_bytes()).hexdigest()
    if actual != sha:
        raise SystemExit(f"Refusing to run: {name} SHA-256 mismatch ({actual} != {sha})")

sys.path.insert(0, str(K2_DIR))
import m3og  # noqa: E402

m3og.HELPER = HERE
m3og.TEST = "HD50_C16_50M"
m3og.STEPS = {step: v for step, v in LIBS.items()}
m3og.PINNED = {v[1] for v in LIBS.values()}

if __name__ == "__main__":
    sys.argv = [sys.argv[0]] + ["test2" if a == "apply" else a for a in sys.argv[1:]]
    m3og.main()
