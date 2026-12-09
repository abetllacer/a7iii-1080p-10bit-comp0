#!/usr/bin/env python3
"""RAM-only launcher for hd_c16_t30_h6281xf (BISECT, H only at 6281 + lead-in x + flags_0x31c/0x320/0x31e (v5c): 2488x2160): c16 at stock 29.97p timing + one-axis R1f FE records (NTSC)."""
import hashlib
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
K2_DIR = ROOT / "windows/tools/camera_tests/K2_open_gate"

LIBS = {
    "dump": ("libJit_c16_t30h6281xf_dump.so", "18f0a6ca67ed92b5784734573aa40fffa38d19959511975dcec438c698709e3b", False,
             "read-only: LIRO header, G+0x3c, 9 NTSC contexts, and all 129 block states"),
    "test2": ("libJit_c16_t30h6281xf_apply.so", "621a077f0aeae202084ebb8de3d313cdcaa8cb2c5ab0e59c350eb0ca69ff869e", True,
              "DIAGNOSTIC: c16 at stock 29.97p (pipe1 + APS-C 60p->c16 + K2 guard/DFELOG) + R1f FE records, H only at 6281 + lead-in x + flags_0x31c/0x320/0x31e (v5c): 2488x2160 + K2 diag"),
    "putback": ("libJit_c16_t30h6281xf_putback.so", "7465e53e0112bb36c31c2dd68659d37f2c101821d1c525b6a24a86b2b7915ceb", True,
                "restore all 129 stock 4.04 blocks in RAM"),
}

for name, sha, _w, _d in LIBS.values():
    actual = hashlib.sha256((HERE / name).read_bytes()).hexdigest()
    if actual != sha:
        raise SystemExit(f"Refusing to run: {name} SHA-256 mismatch ({actual} != {sha})")

sys.path.insert(0, str(K2_DIR))
import m3og  # noqa: E402

m3og.HELPER = HERE
m3og.TEST = "C16_T30H6281XF"
m3og.STEPS = {step: v for step, v in LIBS.items()}
m3og.PINNED = {v[1] for v in LIBS.values()}

if __name__ == "__main__":
    sys.argv = [sys.argv[0]] + ["test2" if a == "apply" else a for a in sys.argv[1:]]
    m3og.main()
