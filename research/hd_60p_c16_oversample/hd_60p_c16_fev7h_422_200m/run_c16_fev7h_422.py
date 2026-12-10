#!/usr/bin/env python3
"""RAM-only launcher for hd_60p_c16_fev7h_422_200m:
True 2x2 oversampled APS-C 1080p 59.94p (v7h: zero center seam, 1.0000 square pixels, 0x820a=0)
+ HD 60p 50M encoder rows -> H.264 High 4:2:2 10-bit-coded, 194 Mb/s cap (Level 4.2).
Target: Sony ILCE-7M3 firmware 4.04 ONLY (NTSC 59.94p)."""
import hashlib
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
K2_DIR = ROOT / "windows/tools/camera_tests/K2_open_gate"

LIBS = {
    "dump": ("libJit_c16_fev7h_422_dump.so", "97f6467fa2af112b50d952cd34054d565f688a0b86458a7caf3e5323bc557210", False,
             "read-only: LIRO header, G+0x3c, 11 NTSC contexts, and all 175 block states"),
    "test2": ("libJit_c16_fev7h_422_apply.so", "a25e4368fa2993a8be63ff1e98c166cba4dd30400753631871b740fe2ac2d588", True,
              "v7h zero-seam 2x2 oversampled c16 1080p 59.94p (170 blocks) + High 4:2:2 194M encoder rows (5 blocks); 175 blocks, 640 bytes"),
    "putback": ("libJit_c16_fev7h_422_putback.so", "8b9a2fec0321e519df1b19c75056dad762b760c2100005ef91d7f96038be9384", True,
                "restore all 175 stock 4.04 blocks in RAM"),
}

for name, sha, _w, _d in LIBS.values():
    actual = hashlib.sha256((HERE / name).read_bytes()).hexdigest()
    if actual != sha:
        raise SystemExit(f"Refusing to run: {name} SHA-256 mismatch ({actual} != {sha})")

sys.path.insert(0, str(K2_DIR))
import m3og  # noqa: E402

m3og.HELPER = HERE
m3og.TEST = "C16_FEV7H_422"
m3og.STEPS = {step: v for step, v in LIBS.items()}
m3og.PINNED = {v[1] for v in LIBS.values()}

if __name__ == "__main__":
    sys.argv = [sys.argv[0]] + ["test2" if a == "apply" else a for a in sys.argv[1:]]
    m3og.main()
