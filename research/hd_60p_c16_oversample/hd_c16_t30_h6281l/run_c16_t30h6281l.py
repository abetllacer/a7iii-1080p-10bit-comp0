#!/usr/bin/env python3
"""RAM-only launcher for hd_c16_t30_h6281l (BISECT, H only at 6281 + left-stripe lead-in (v5): 2492x2160): c16 at stock 29.97p timing + one-axis R1f FE records (NTSC)."""
import hashlib
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
K2_DIR = ROOT / "windows/tools/camera_tests/K2_open_gate"

LIBS = {
    "dump": ("libJit_c16_t30h6281l_dump.so", "1e4d076b46e7c26f335148872fdc0c92a5b07d57d55bdc5f4a93f2c1128ba467", False,
             "read-only: LIRO header, G+0x3c, 9 NTSC contexts, and all 133 block states"),
    "test2": ("libJit_c16_t30h6281l_apply.so", "5c7d1cdb4d8815958b6c8ef495508fa31c1c71a2b6e29b5b41f807170b5a93fe", True,
              "DIAGNOSTIC: c16 at stock 29.97p (pipe1 + APS-C 60p->c16 + K2 guard/DFELOG) + R1f FE records, H only at 6281 + left-stripe lead-in (v5): 2492x2160 + K2 diag"),
    "putback": ("libJit_c16_t30h6281l_putback.so", "7afaef5267014b1e599eaebbe22b1bdb63467b751555a31474a91e6edbc19f70", True,
                "restore all 133 stock 4.04 blocks in RAM"),
}

for name, sha, _w, _d in LIBS.values():
    actual = hashlib.sha256((HERE / name).read_bytes()).hexdigest()
    if actual != sha:
        raise SystemExit(f"Refusing to run: {name} SHA-256 mismatch ({actual} != {sha})")

sys.path.insert(0, str(K2_DIR))
import m3og  # noqa: E402

m3og.HELPER = HERE
m3og.TEST = "C16_T30H6281L"
m3og.STEPS = {step: v for step, v in LIBS.items()}
m3og.PINNED = {v[1] for v in LIBS.values()}

if __name__ == "__main__":
    sys.argv = [sys.argv[0]] + ["test2" if a == "apply" else a for a in sys.argv[1:]]
    m3og.main()
