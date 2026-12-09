#!/usr/bin/env python3
"""RAM-only launcher for hd_c16_t30_h6281lxtr (BISECT, H only at 6281 + lead-in group x only (v5b): 2488x2160): c16 at stock 29.97p timing + one-axis R1f FE records (NTSC)."""
import hashlib
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
K2_DIR = ROOT / "windows/tools/camera_tests/K2_open_gate"

LIBS = {
    "dump": ("libJit_c16_t30h6281lxtr_dump.so", "e70de950960bc4e5ea1a68cac5895b4ac7c2b4d179b88ee5896785bd806d0dba", False,
             "read-only: LIRO header, G+0x3c, 9 NTSC contexts, and all 126 block states"),
    "test2": ("libJit_c16_t30h6281lxtr_apply.so", "2709b4fae0b9c867bfb6c471b212abe47bcbf1c448129efe7d61241599c2693a", True,
              "DIAGNOSTIC: c16 at stock 29.97p (pipe1 + APS-C 60p->c16 + K2 guard/DFELOG) + R1f FE records, H only at 6281 + lead-in group x only (v5b): 2488x2160 + K2 diag"),
    "putback": ("libJit_c16_t30h6281lxtr_putback.so", "fb5167cd0adcdb75cec28175f5380cc73f359692335fa1a19fa82267a8810ab5", True,
                "restore all 126 stock 4.04 blocks in RAM"),
}

for name, sha, _w, _d in LIBS.values():
    actual = hashlib.sha256((HERE / name).read_bytes()).hexdigest()
    if actual != sha:
        raise SystemExit(f"Refusing to run: {name} SHA-256 mismatch ({actual} != {sha})")

sys.path.insert(0, str(K2_DIR))
import m3og  # noqa: E402

m3og.HELPER = HERE
m3og.TEST = "C16_T30H6281LXTR"
m3og.STEPS = {step: v for step, v in LIBS.items()}
m3og.PINNED = {v[1] for v in LIBS.values()}

if __name__ == "__main__":
    sys.argv = [sys.argv[0]] + ["test2" if a == "apply" else a for a in sys.argv[1:]]
    m3og.main()
