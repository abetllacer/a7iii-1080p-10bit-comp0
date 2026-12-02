#!/usr/bin/env python3
"""Offline verification tests for hd_pipe1_422_test."""
import shutil
import subprocess
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
VENV_PY = ROOT / "research/tools/.venv/bin/python"
PYTHON = str(VENV_PY) if VENV_PY.is_file() else sys.executable


class Pipe1422Tests(unittest.TestCase):
    def test_binaries_exist_and_dry_run(self):
        for name in ("libJit_pipe1_422_apply.so", "libJit_pipe1_422_putback.so"):
            p = HERE / name
            self.assertTrue(p.is_file(), f"missing {p}")
            self.assertGreater(p.stat().st_size, 1000)

        for step in ("apply", "putback"):
            res = subprocess.run(
                [str(PYTHON), str(HERE / "run_pipe1_422.py"), step, "--dry-run"],
                cwd=str(HERE),
                capture_output=True,
                text=True,
            )
            self.assertEqual(res.returncode, 0, f"{step} --dry-run failed: {res.stderr}\n{res.stdout}")

    def test_patch_logic(self):
        py = ROOT / "research/tools/re_venv/bin/python"
        res = subprocess.run([str(py), str(HERE / "verify_patch.py")], capture_output=True, text=True)
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertIn("VERIFY PASS", res.stdout)

    def test_pinned_hashes_match(self):
        import hashlib, re
        src = (HERE / "run_pipe1_422.py").read_text()
        for name, var in (("libJit_pipe1_422_apply.so", "APPLY_SHA"), ("libJit_pipe1_422_putback.so", "PUTBACK_SHA")):
            pinned = re.search(var + r' = "([0-9a-f]{64})"', src).group(1)
            self.assertEqual(hashlib.sha256((HERE / name).read_bytes()).hexdigest(), pinned)

    def test_never_writes_g3c(self):
        src = (HERE / "m3pipe1_422.c").read_text()
        self.assertNotIn("pwrite_all(G3C_VA", src)
        self.assertIn("G+0x3c is not 00", src)
        blk = src[src.index("static const struct block BLK"):src.index("};", src.index("static const struct block BLK"))]
        self.assertEqual(blk.count("0x"), 3, "exactly three patch blocks")


if __name__ == "__main__":
    unittest.main()
