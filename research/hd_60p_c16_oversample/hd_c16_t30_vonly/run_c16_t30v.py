#!/usr/bin/env python3
"""RAM-only launcher for hd_c16_t30_vonly (BISECT, V only: 3840x1080): c16 at stock 29.97p timing + one-axis R1f FE records (NTSC)."""
import hashlib
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
K2_DIR = ROOT / "windows/tools/camera_tests/K2_open_gate"

LIBS = {
    "dump": ("libJit_c16_t30v_dump.so", "696a21d7a9302f895ccfa9e3cdbac8728c165bff4f59565845962dbd3c71905d", False,
             "read-only: LIRO header, G+0x3c, 9 NTSC contexts, and all 144 block states"),
    "test2": ("libJit_c16_t30v_apply.so", "b886fde7ad4fb1475f13194d61cde7287434354b479dc949b64c230d2b91e2b3", True,
              "DIAGNOSTIC: c16 at stock 29.97p (pipe1 + APS-C 60p->c16 + K2 guard/DFELOG) + R1f FE records, V only: 3840x1080 + K2 diag"),
    "putback": ("libJit_c16_t30v_putback.so", "82099a8fb9002a922a559447995cf3acd47d6699374ca238e5e0ef07b2fba5dd", True,
                "restore all 144 stock 4.04 blocks in RAM"),
}

for name, sha, _w, _d in LIBS.values():
    actual = hashlib.sha256((HERE / name).read_bytes()).hexdigest()
    if actual != sha:
        raise SystemExit(f"Refusing to run: {name} SHA-256 mismatch ({actual} != {sha})")

sys.path.insert(0, str(K2_DIR))
import m3og  # noqa: E402

m3og.HELPER = HERE
m3og.TEST = "C16_T30V"
m3og.STEPS = {step: v for step, v in LIBS.items()}
m3og.PINNED = {v[1] for v in LIBS.values()}

if __name__ == "__main__":
    sys.argv = [sys.argv[0]] + ["test2" if a == "apply" else a for a in sys.argv[1:]]
    m3og.main()
