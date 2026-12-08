#!/usr/bin/env python3
"""Offline unit tests for run_hd60_c16.py (no camera contact)."""
import hashlib
import subprocess
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import run_hd60_c16  # noqa: E402


class LauncherTests(unittest.TestCase):
    def test_pinned_shas_match_files(self):
        self.assertEqual(set(run_hd60_c16.LIBS), {"dump", "test2", "putback"})
        for step, (fname, sha, _w, _d) in run_hd60_c16.LIBS.items():
            actual = hashlib.sha256((HERE / fname).read_bytes()).hexdigest()
            self.assertEqual(actual, sha, f"SHA mismatch on {step} ({fname})")

    def test_dry_run_all_steps(self):
        venv_py = HERE.parents[2] / "research/tools/.venv/bin/python"
        py = str(venv_py) if venv_py.is_file() else sys.executable
        for step, k2step in (("dump", "dump"), ("apply", "test2"), ("putback", "putback")):
            r = subprocess.run(
                [py, "-I", "-B", str(HERE / "run_hd60_c16.py"), step, "--dry-run"],
                capture_output=True, text=True,
            )
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            self.assertIn("simulated camera", r.stdout.lower())
            self.assertIn(run_hd60_c16.LIBS[k2step][1], r.stdout)

    def test_shell_wrapper_dry_run(self):
        for step in ("dump", "apply", "putback"):
            r = subprocess.run(
                ["bash", str(HERE / "run_hd60_c16.sh"), step, "--dry-run"],
                capture_output=True, text=True,
            )
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_parser_accepts_done_report(self):
        sample = (
            b"m3og m3hd60_c16 level test2 for ILCE-7M3 4.04\n"
            b"lirohdr phys 0x035c6000 SAME as the 4.04 file\n"
            b"VERDICT READY (stock)\n"
            b"after:\n"
            b"VERDICT READY (hd_60p_c16 applied)\n"
            b"DONE: 0x00000045 bytes written in 0x00000016 blocks, each read back; final read-back OK, G+0x3c still 00\n"
            b"== done, bytes before this line: 0x00000100\n"
        )
        facts = run_hd60_c16.m3og.parse_result(sample, "test2")
        self.assertEqual(run_hd60_c16.m3og.final_status("test2", {"k2": {"result": facts}}), 0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
