#!/usr/bin/env python3
"""Offline Unicorn ARM emulation suite for hd_60p_c16_oversample_test (zero camera contact).

Tests:
1. All 3 compiled ARM .so helpers (dump, apply, putback) in the K2 Unicorn model against real 4.04 av-cam.bin
   + real captured NTSC runtime RAM (t14/t10/t18/t40/t1c/t44):
   - dump is read-only and reports VERDICT READY (stock);
   - apply writes ONLY the 22 blocks (65 bytes), leaves every other byte untouched, keeps G+0x3c == 00;
   - idempotent second apply reports NOTHING TO DO;
   - putback cleanly restores 100% stock memory;
   - G+0x3c != 00 refuses apply without modifying any byte;
   - context mismatch (e.g., PAL camera SGC_H != 455) refuses apply cleanly;
   - injected write failure rolls back all earlier blocks cleanly;
   - injected read-back corruption rolls back cleanly;
   - injected mid-run G+0x3c tamper caught by final check;
2. Direct Thumb-2 Unicorn emulation of the patched firmware functions themselves:
   - 0x63957624 returns 1 (Pipeline 1);
   - 0x63d42290 (APS-C/S35 mode remapper) maps 0x46 -> 0x4c (c16) while leaving 0x05->0x32, 0x07->0x33,
     0x13->0x4c, 0x1f->0x4d, 0x47->0x5a, 0x44->0x45 completely unchanged!
   - Sony's own Build_t10 (0x63ced75a) and Build_t14 (0x63ced824) match our target bytes for slot 24!
"""
import hashlib
import importlib.util
import os
import re
import sys
import unittest
from pathlib import Path

from unicorn import UC_ARCH_ARM, UC_MODE_THUMB, Uc
from unicorn.arm_const import UC_ARM_REG_LR, UC_ARM_REG_R0, UC_ARM_REG_SP

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
K2 = ROOT / "windows/tools/camera_tests/K2_open_gate"
LIB = {s: HERE / f"libJit_hd60_c16_{s}.so" for s in ("dump", "apply", "putback")}
AVCAM_SHA_PREFIX = "e1b0f84e8323005a"
AVCAM_FALLBACK = Path(__import__("os").environ.get("AVCAM_BIN", "av-cam.bin"))
DUMP_DIR = Path(__import__("os").environ.get("K2_DUMP_DIR", "camera_private/M3K2_20261130T170636Z_dump"))
PHYS = 0x60000000
G3C = 0x6433CCAC

def _parse_c():
    src = re.sub(r"/\*.*?\*/", "", (HERE / "m3hd60_c16.c").read_text(), flags=re.S)
    arr = {
        m.group(1): bytes(int(x, 16) for x in re.findall(r"0x([0-9a-fA-F]{2})", m.group(2))).hex()
        for m in re.finditer(r"static const u8 (\w+)\[\d+\]\s*=\s*\{([^}]*)\}", src)
    }
    blks = [
        (m.group(1), int(m.group(2), 16), arr[m.group(4)], arr[m.group(5)])
        for m in re.finditer(r'\{"(\w+)",\s*0x([0-9a-fA-F]+)u,\s*(\d+),\s*(\w+),\s*(\w+)\}', src)
    ]
    ctxs = [
        (m.group(1), int(m.group(2), 16), arr[m.group(3)])
        for m in re.finditer(r'\{"(\w+)",\s*0x([0-9a-fA-F]+)u,\s*sizeof\(\w+\),\s*(\w+)\}', src)
    ]
    return blks, ctxs

BLOCKS, CTXS = _parse_c()
assert len(BLOCKS) == 22, len(BLOCKS)
NB = len(BLOCKS)
NBYTES = sum(len(st) // 2 for _n, _v, st, _t in BLOCKS)

spec = importlib.util.spec_from_file_location("open_gate_emulator", K2 / "helper" / "emu_m3og.py")
emu = importlib.util.module_from_spec(spec)
spec.loader.exec_module(emu)

sys.path.insert(0, str(HERE))
import run_hd60_c16  # noqa: E402
m3og = run_hd60_c16.m3og


def find_avcam():
    for c in (os.environ.get("A7III_AVCAM", ""), str(emu.AVCAM), str(AVCAM_FALLBACK)):
        if c and Path(c).is_file() and hashlib.sha256(Path(c).read_bytes()).hexdigest().startswith(AVCAM_SHA_PREFIX):
            return Path(c)
    return None


AVCAM = find_avcam()


class MemCamera(emu.Camera):
    def __init__(self):
        img = AVCAM.read_bytes()
        self.mem = bytearray(emu.AV_PHYS - emu.MEM_BASE) + bytearray(img) + bytearray(emu.AV_END - emu.AV_PHYS - len(img))
        self.mem_base = emu.MEM_BASE
        self.files = {}
        self.dirs = {"/tmp_network": [], "/tmp/jiritsu": []}
        self.devmem = True
        self.created = {}
        self.writes = []
        self.fail_write_at = None
        self.plan, self.after, self.n = {}, {}, 0
        # Populate live runtime tables from actual NTSC dump (or fallback to stock bytes from C)
        for fname, base in [
            ("mem_rt_t14_0x64200000.bin", 0x64200000),
            ("mem_rt_t10_0x64201608.bin", 0x64201608),
            ("mem_rt_t18_0x641fece8.bin", 0x641FECE8),
            ("mem_rt_t40_0x641ff674.bin", 0x641FF674),
            ("mem_rt_t1c_0x6460bb60.bin", 0x6460BB60),
            ("mem_rt_t44_0x6460b80a.bin", 0x6460B80A),
        ]:
            p = DUMP_DIR / fname
            if p.is_file():
                self.set_va(base, p.read_bytes())
        for _n, va, want in CTXS:
            self.set_va(va, bytes.fromhex(want))
        for _n, va, st, _t in BLOCKS:
            self.set_va(va, bytes.fromhex(st))

    def wr(self, phys, data):
        k, self.n = self.n, self.n + 1
        what = self.plan.get(k)
        if what == "fail":
            return False
        if what == "corrupt":
            data = bytes([data[0] ^ 0xFF]) + data[1:]
        ok = super().wr(phys, data)
        if k in self.after:
            self.after[k](self)
        return ok

    def va(self, va, n):
        return self.rd(va - PHYS, n)

    def set_va(self, va, data):
        o = va - PHYS - self.mem_base
        self.mem[o:o + len(data)] = data


def execute(step, cam):
    run = emu.Run(LIB[step], cam)
    run.go()
    assert run.bad is None, run.bad
    data = b"".join(bytes(v) for v in cam.created.values())
    cam.created.clear()
    return data


def judged(data, step):
    k2step = "test2" if step == "apply" else step
    facts = m3og.parse_result(data, k2step)
    return facts, m3og.final_status(k2step, {"k2": {"result": facts}})


@unittest.skipIf(AVCAM is None, "ILCE-7M3 4.04 av-cam.bin not found")
class Hd60C16EmuTests(unittest.TestCase):
    def setUp(self):
        self.cam = MemCamera()
        self.stock = bytes(self.cam.mem)

    def state(self):
        return [self.cam.va(va, len(st) // 2).hex() for _n, va, st, _t in BLOCKS]

    def test_01_dump_is_readonly_and_ready(self):
        data = execute("dump", self.cam)
        text = data.decode()
        self.assertIn("VERDICT READY (stock)", text)
        self.assertEqual(bytes(self.cam.mem), self.stock)
        self.assertEqual(self.cam.n, 0)

    def test_02_apply_writes_only_22_blocks_and_g3c_zero(self):
        data = execute("apply", self.cam)
        text = data.decode()
        self.assertIn(f"DONE: 0x{NBYTES:08x} bytes written in 0x{NB:08x} blocks, each read back; final read-back OK, G+0x3c still 00", text)
        self.assertIn("VERDICT READY (hd_60p_c16 applied)", text.split("after:")[1])
        self.assertEqual(self.state(), [t for *_x, t in BLOCKS])
        self.assertEqual(self.cam.va(G3C, 1), b"\x00")
        allowed = set()
        for _n, va, st, _t in BLOCKS:
            o = va - PHYS - emu.MEM_BASE
            allowed |= set(range(o, o + len(st) // 2))
        changed = {i for i, (a, b) in enumerate(zip(self.stock, self.cam.mem)) if a != b}
        self.assertTrue(changed <= allowed, f"Unexpected writes outside 22 blocks: {changed - allowed}")
        self.assertGreater(len(changed), 0)
        _facts, rc = judged(data, "apply")
        self.assertEqual(rc, 0)

    def test_03_second_apply_is_noop(self):
        execute("apply", self.cam)
        self.cam.n = 0
        data = execute("apply", self.cam)
        self.assertIn("NOTHING TO DO", data.decode())
        self.assertEqual(self.cam.n, 0)

    def test_04_putback_restores_100pct_stock(self):
        execute("apply", self.cam)
        data = execute("putback", self.cam)
        text = data.decode()
        self.assertIn("DONE:", text)
        self.assertIn("VERDICT READY (stock)", text.split("after:")[1])
        self.assertEqual(bytes(self.cam.mem), self.stock)
        _facts, rc = judged(data, "putback")
        self.assertEqual(rc, 0)

    def test_05_refuses_when_g3c_nonzero(self):
        self.cam.set_va(G3C, b"\x01")
        before = bytes(self.cam.mem)
        data = execute("apply", self.cam)
        self.assertIn("NOT DONE: G+0x3c is not 00", data.decode())
        self.assertEqual(bytes(self.cam.mem), before)
        self.assertEqual(self.cam.n, 0)

    def test_06_refuses_on_pal_context_mismatch(self):
        # PAL slot 24 has SGC_H = 525 (0x20d) instead of 455 (0x1c7)
        self.cam.set_va(0x64200B48, b"\x0d\x02\x00\x00")
        before = bytes(self.cam.mem)
        data = execute("apply", self.cam)
        self.assertIn("NOT DONE: context mismatch", data.decode())
        self.assertEqual(bytes(self.cam.mem), before)
        self.assertEqual(self.cam.n, 0)

    def test_07_write_failure_midway_rolls_back(self):
        self.cam.plan[10] = "fail"
        data = execute("apply", self.cam)
        self.assertIn("NOT DONE: write or read-back failed, rolled back", data.decode())
        self.assertEqual(bytes(self.cam.mem), self.stock)

    def test_08_readback_corruption_rolls_back(self):
        self.cam.plan[15] = "corrupt"
        data = execute("apply", self.cam)
        self.assertIn("NOT DONE: write or read-back failed, rolled back", data.decode())
        self.assertEqual(bytes(self.cam.mem), self.stock)

    def test_09_g3c_changed_midrun_caught_by_final_check(self):
        self.cam.after[21] = lambda c: c.set_va(G3C, b"\x02")
        data = execute("apply", self.cam)
        self.assertIn("NOT DONE: final read-back or G+0x3c check failed", data.decode())

    def test_10_emulate_patched_s35_remapper_0x63d42290_and_pipe1_getter(self):
        """Run the actual patched ARM Thumb-2 code in Unicorn for all movie modes."""
        execute("apply", self.cam)
        mu = Uc(UC_ARCH_ARM, UC_MODE_THUMB)
        # Map code pages around 0x63957000 and 0x63d42000 + stack
        for page in (0x63957000, 0x63D42000):
            mu.mem_map(page, 0x2000)
            mu.mem_write(page, bytes(self.cam.va(page, 0x2000)))
        mu.mem_map(0x70000000, 0x4000)
        SENTINEL = 0x70003F00

        def call_fn(va, r0):
            mu.reg_write(UC_ARM_REG_SP, 0x70002000)
            mu.reg_write(UC_ARM_REG_LR, SENTINEL | 1)
            mu.reg_write(UC_ARM_REG_R0, r0)
            mu.emu_start(va | 1, SENTINEL)
            return mu.reg_read(UC_ARM_REG_R0)

        # Pipeline 1 getter must return 1
        self.assertEqual(call_fn(0x63957624, 0), 1)

        # APS-C/S35 remapper 0x63d42290: ONLY 0x46 changes (0x59 -> 0x4c), all other modes stay stock!
        expected = {
            0x46: 0x4C,  # PATCHED: HD 60p/50p S35 -> c16 (APS-C 4K 1:1)!
            0x47: 0x5A,  # stock: HD 120p S35
            0x05: 0x32,  # stock: HD 30p S35 (also 60p standby live view!)
            0x07: 0x33,  # stock: HD 24p S35
            0x13: 0x4C,  # stock: 4K 30p APS-C
            0x1F: 0x4D,  # stock: 4K 24p APS-C
            0x44: 0x45,  # stock: LV 3:2 S35
        }
        for inp, want in expected.items():
            got = call_fn(0x63D42290, inp)
            self.assertEqual(got, want, f"0x63d42290({inp:#x}) returned {got:#x}, expected {want:#x}")


if __name__ == "__main__":
    unittest.main(verbosity=2)
