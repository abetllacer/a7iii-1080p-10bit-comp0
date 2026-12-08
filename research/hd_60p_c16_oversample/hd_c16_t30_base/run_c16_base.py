#!/usr/bin/env python3
"""RAM-only launcher for hd_c16_t30_base (BASELINE): c16 at stock 29.97p timing, stock FE records (NTSC)."""
import hashlib
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
K2_DIR = ROOT / "windows/tools/camera_tests/K2_open_gate"

LIBS = {
    "dump": ("libJit_c16_base_dump.so", "a7e462a75a293b721c9ea74ceb1607c32f7db86f6d75e5279e7aeea56436183b", False,
             "read-only: LIRO header, G+0x3c, 9 NTSC contexts, and all 4 block states"),
    "test2": ("libJit_c16_base_apply.so", "07c37f5ebcfbd1222fa9119b9bd81b3a85a09f0da62e60f35855618d9215fdfb", True,
              "BASELINE: c16 at stock 29.97p (pipe1 + APS-C 60p->c16 + K2 guard/DFELOG), FE records stock + K2 diag"),
    "putback": ("libJit_c16_base_putback.so", "d719af4608d7c234e0cde46d3e98a48acba87dcd5efc9f04460527932dc8ab9c", True,
                "restore all 4 stock 4.04 blocks in RAM"),
}

for name, sha, _w, _d in LIBS.values():
    actual = hashlib.sha256((HERE / name).read_bytes()).hexdigest()
    if actual != sha:
        raise SystemExit(f"Refusing to run: {name} SHA-256 mismatch ({actual} != {sha})")

sys.path.insert(0, str(K2_DIR))
import m3og  # noqa: E402

m3og.HELPER = HERE
m3og.TEST = "C16_BASE"
m3og.STEPS = {step: v for step, v in LIBS.items()}
m3og.PINNED = {v[1] for v in LIBS.values()}

if __name__ == "__main__":
    sys.argv = [sys.argv[0]] + ["test2" if a == "apply" else a for a in sys.argv[1:]]
    m3og.main()
