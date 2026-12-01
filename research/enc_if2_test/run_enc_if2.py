#!/usr/bin/env python3
"""RAM-only RESEARCH launcher: encoder-only InputFormat 2 probe (expected result: garbage picture).
Usage: sudo <python> run_enc_if2.py {apply|putback} --go --firmware-shown 4.04   (or --dry-run)"""
import hashlib
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
K2_DIR = ROOT / "windows/tools/camera_tests/K2_open_gate"

APPLY_PATH = HERE / "libJit_enc_if2_apply.so"
APPLY_SHA = "5aa39df8070adbef1337e30564ed8461459d0fa9a4aebebcd7291e11b98987db"
PUTBACK_PATH = HERE / "libJit_enc_if2_putback.so"
PUTBACK_SHA = "fdcf6490a459630d0007a6a2c5b1298673e4876511c44ef66c087d93e91cf2d6"

for p, expected in [(APPLY_PATH, APPLY_SHA), (PUTBACK_PATH, PUTBACK_SHA)]:
    actual = hashlib.sha256(p.read_bytes()).hexdigest()
    if actual != expected:
        raise SystemExit(f"Refusing to run: {p.name} SHA-256 mismatch ({actual} != {expected})")

sys.path.insert(0, str(K2_DIR))
import m3og  # noqa: E402

m3og.HELPER = HERE
m3og.TEST = "ENC_IF2"
m3og.STEPS = {
    "test2": (APPLY_PATH.name, APPLY_SHA, True, "encoder-only InputFormat 2: compress=3, depth=1 code patches in sfmc_enc_codec_video (RAM-only)"),
    "putback": (PUTBACK_PATH.name, PUTBACK_SHA, True, "restore the two stock sfmc_enc_codec_video instructions in RAM"),
}
m3og.PINNED = {APPLY_SHA, PUTBACK_SHA}

if __name__ == "__main__":
    sys.argv = [sys.argv[0]] + [{"apply": "test2"}.get(a, a) for a in sys.argv[1:]]
    m3og.main()
