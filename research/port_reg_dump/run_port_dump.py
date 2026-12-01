#!/usr/bin/env python3
"""READ-ONLY launcher: one in-session snapshot of the port shadow tables, McAvcYcData and the per-unit port records.
Usage: sudo <python> run_port_dump.py snap --go --firmware-shown 4.04   (or --dry-run)"""
import hashlib
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
K2_DIR = ROOT / "windows/tools/camera_tests/K2_open_gate"

SNAP_PATH = HERE / "libJit_port_dump_snap.so"
SNAP_SHA = "6f90115c9dd948d14cda1ac0e156c984a2edcd535d6c5263b5b76a4693f6ec55"

for p, expected in [(SNAP_PATH, SNAP_SHA)]:
    actual = hashlib.sha256(p.read_bytes()).hexdigest()
    if actual != expected:
        raise SystemExit(f"Refusing to run: {p.name} SHA-256 mismatch ({actual} != {expected})")

sys.path.insert(0, str(K2_DIR))
import m3og  # noqa: E402

m3og.HELPER = HERE
m3og.TEST = "PORT_DUMP"
m3og.STEPS = {
    "dump": (SNAP_PATH.name, SNAP_SHA, False, "read-only: port shadow tables, McAvcYcData, per-unit port records"),
}
m3og.PINNED = {SNAP_SHA}

if __name__ == "__main__":
    sys.argv = [sys.argv[0]] + [{"snap": "dump"}.get(a, a) for a in sys.argv[1:]]
    m3og.main()
