#!/usr/bin/env python3
"""RAM-only launcher for hd_c16_t30_h6281lf (BISECT, H only at 6281 + lead-in group flags only (v5b): 2492x2160): c16 at stock 29.97p timing + one-axis R1f FE records (NTSC)."""
import hashlib
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
K2_DIR = ROOT / "windows/tools/camera_tests/K2_open_gate"

LIBS = {
    "dump": ("libJit_c16_t30h6281lf_dump.so", "4781bb0dd622e03e76445058ac3ecbf531ec6d65f609ad949ff16f11b913cb87", False,
             "read-only: LIRO header, G+0x3c, 9 NTSC contexts, and all 126 block states"),
    "test2": ("libJit_c16_t30h6281lf_apply.so", "f0a34bcb9d5ce2914964932b1b29a4030df70407fa6142fdebda86750844e6d7", True,
              "DIAGNOSTIC: c16 at stock 29.97p (pipe1 + APS-C 60p->c16 + K2 guard/DFELOG) + R1f FE records, H only at 6281 + lead-in group flags only (v5b): 2492x2160 + K2 diag"),
    "putback": ("libJit_c16_t30h6281lf_putback.so", "8d7abf88fac7d46e1d449c2a0a44fa332066e81afce3a9a5ce9a05a4538739f2", True,
                "restore all 126 stock 4.04 blocks in RAM"),
}

for name, sha, _w, _d in LIBS.values():
    actual = hashlib.sha256((HERE / name).read_bytes()).hexdigest()
    if actual != sha:
        raise SystemExit(f"Refusing to run: {name} SHA-256 mismatch ({actual} != {sha})")

sys.path.insert(0, str(K2_DIR))
import m3og  # noqa: E402

m3og.HELPER = HERE
m3og.TEST = "C16_T30H6281LF"
m3og.STEPS = {step: v for step, v in LIBS.items()}
m3og.PINNED = {v[1] for v in LIBS.values()}

if __name__ == "__main__":
    sys.argv = [sys.argv[0]] + ["test2" if a == "apply" else a for a in sys.argv[1:]]
    m3og.main()
