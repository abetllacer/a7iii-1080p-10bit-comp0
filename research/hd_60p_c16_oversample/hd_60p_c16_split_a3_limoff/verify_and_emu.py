#!/usr/bin/env python3
"""Offline checks + Unicorn ARM emulation for the 15-block c16 split test A3 (split A + limiter off, NTSC).

Emulated camera = 4.04 av-cam.bin + stock NTSC runtime tables (M3K2_20261130T170636Z_dump).
"""
import importlib.util
import re
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
K2 = ROOT / "windows/tools/camera_tests/K2_open_gate"
AVCAM = Path(__import__("os").environ.get("AVCAM_BIN", "av-cam.bin"))
NTSC_DUMP = Path(__import__("os").environ.get("K2_DUMP_DIR", "camera_private/M3K2_20261130T170636Z_dump"))
PAL_DUMP = ROOT / "camera_private/ (not published) M3R1_20261203T061016Z_dump"
PHYS = 0x60000000
G3C = 0x6433CCAC
TABLES = [("t14", 0x64200000), ("t10", 0x64201608), ("t18", 0x641FECE8),
          ("t40", 0x641FF674), ("t1c", 0x6460BB60), ("t44", 0x6460B80A)]
FORBIDDEN = [(0x635D6106, 4), (0x63957D66, 4), (0x63957FE2, 4), (G3C, 1)]

src = re.sub(r"/\*.*?\*/", "", (HERE / "m3c16_split_a3.c").read_text(), flags=re.S)
arr = {m.group(1): bytes(int(x, 16) for x in re.findall(r"0x([0-9a-fA-F]{2})", m.group(2)))
       for m in re.finditer(r"static const u8 (\w+)\[\d+\]\s*=\s*\{([^}]*)\}", src)}
BLOCKS = [(m.group(1), int(m.group(2), 16), arr[m.group(4)], arr[m.group(5)])
          for m in re.finditer(r'\{"(\w+)",\s*0x([0-9a-fA-F]+)u,\s*(\d+),\s*(\w+),\s*(\w+)\}', src)]
assert len(BLOCKS) == 15 and sum(len(s) for _, _, s, _ in BLOCKS) == 37

spec = importlib.util.spec_from_file_location("open_gate_emulator", K2 / "helper" / "emu_m3og.py")
emu = importlib.util.module_from_spec(spec)
spec.loader.exec_module(emu)
sys.path.insert(0, str(HERE))
import run_c16_split_a3  # noqa: E402
m3og = run_c16_split_a3.m3og
LIB = {s: HERE / f"libJit_c16_split_a3_{s}.so" for s in ("dump", "apply", "putback")}


class Cam(emu.Camera):
    def __init__(self, dump=NTSC_DUMP):
        img = AVCAM.read_bytes()
        self.mem = bytearray(emu.AV_PHYS - emu.MEM_BASE) + bytearray(img) + bytearray(emu.AV_END - emu.AV_PHYS - len(img))
        self.mem_base = emu.MEM_BASE
        self.files, self.dirs, self.devmem, self.created, self.writes, self.fail_write_at = {}, {"/tmp_network": [], "/tmp/jiritsu": []}, True, {}, [], None
        for name, base in TABLES:
            self.set_va(base, (dump / f"mem_rt_{name}_0x{base:08x}.bin").read_bytes())

    def va(self, va, n): return self.rd(va - PHYS, n)

    def set_va(self, va, d):
        o = va - PHYS - self.mem_base
        self.mem[o:o + len(d)] = d


def run_step(step, cam):
    r = emu.Run(LIB[step], cam)
    r.go()
    assert r.bad is None, r.bad
    out = b"".join(bytes(v) for v in cam.created.values())
    cam.created.clear()
    return out.decode()


def u(cam, va, n): return int.from_bytes(cam.va(va, n), "little")


class SplitLineTests(unittest.TestCase):
    def test_01_stock_bytes(self):
        cam = Cam()
        for name, va, stock, _t in BLOCKS:
            self.assertEqual(cam.va(va, len(stock)), stock, name)

    def test_02_values(self):
        cam = Cam()
        for s in (18, 21, 24):   # der = round(24*DRV_H/455) in stock NTSC
            drvh = u(cam, 0x64200000 + s * 0x78 + 0x68, 2)
            self.assertEqual(cam.va(0x64201608 + s * 0x30 + 0x24, 1)[0], round(24 * drvh / 455), s)
        self.assertEqual(round(24 * 528 / 455), 0x1C)
        self.assertLess(528 * 2218 / 72e3, 2 * 16.6833)   # DFE lines fit the stock 29.97p frame easily

    def test_03_dump_apply_putback_frame_timing_untouched(self):
        cam = Cam()
        stock = bytes(cam.mem)
        self.assertIn("VERDICT READY (stock)", run_step("dump", cam))
        self.assertEqual(bytes(cam.mem), stock)
        text = run_step("apply", cam)
        self.assertIn("DONE: 0x00000025 bytes written in 0x0000000f blocks, each read back; final read-back OK, G+0x3c still 00", text)
        allowed = set()
        for _n, va, s, _t in BLOCKS:
            allowed |= {va - PHYS - cam.mem_base + i for i in range(len(s))}
        diff = {i for i in range(len(stock)) if stock[i] != cam.mem[i]}
        self.assertTrue(diff <= allowed)
        for va, n in FORBIDDEN:
            o = va - PHYS - cam.mem_base
            self.assertEqual(bytes(cam.mem[o:o + n]), stock[o:o + n])
        # frame timing: all stock
        for va, n in [(0x63E206AA, 2), (0x64201AA0, 2), (0x641FF1D8, 2), (0x641FF1E0, 4), (0x641FF1EC, 4),
                      (0x641FFB64, 2), (0x641FFB6C, 4), (0x641FFB78, 4), (0x6460BD10, 2), (0x6460B9BA, 2), (0x63E179B0, 4)]:
            o = va - PHYS - cam.mem_base
            self.assertEqual(bytes(cam.mem[o:o + n]), stock[o:o + n], hex(va))
        self.assertEqual(u(cam, 0x64200BA8, 4), 528)
        self.assertEqual(u(cam, 0x63E17334, 4), (528 << 16) | 0x8A1)
        out = run_step("putback", cam)
        self.assertIn("DONE: 0x00000025 bytes written in 0x0000000f blocks", out)
        self.assertEqual(bytes(cam.mem), stock)

    def test_04_second_apply_after_power_cycle_only_relights_log(self):
        cam = Cam()
        run_step("apply", cam)
        cam.set_va(0x6404D242, b"\x00")    # the power cycle clears the DFE log byte
        self.assertIn("VERDICT MIXED", run_step("dump", cam))
        self.assertIn("DONE: 0x00000001 bytes written in 0x00000001 blocks", run_step("apply", cam))

    def test_05_guard_leftover_accepted(self):
        cam = Cam()
        cam.set_va(0x6433CD5E, b"\x40")
        self.assertIn("DONE: 0x00000024 bytes written in 0x0000000e blocks", run_step("apply", cam))

    def test_06_refuses_on_pal(self):
        cam = Cam(PAL_DUMP)
        before = bytes(cam.mem)
        self.assertIn("NOT DONE: context mismatch", run_step("apply", cam))
        self.assertEqual(bytes(cam.mem), before)

    def test_07_refuses_if_old_v4_frame_timing_left(self):
        cam = Cam()
        cam.set_va(0x64201AA0, b"\x01\x00")
        before = bytes(cam.mem)
        self.assertIn("NOT DONE: context mismatch", run_step("apply", cam))
        self.assertEqual(bytes(cam.mem), before)

    def test_08_refuses_g3c_and_rolls_back(self):
        cam = Cam()
        cam.set_va(G3C, b"\x01")
        before = bytes(cam.mem)
        self.assertIn("NOT DONE: G+0x3c is not 00", run_step("apply", cam))
        self.assertEqual(bytes(cam.mem), before)
        cam = Cam()
        before = bytes(cam.mem)
        cam.fail_write_at = 4
        self.assertIn("rolled back", run_step("apply", cam))
        self.assertEqual(bytes(cam.mem), before)

    def test_10_limiter_off_emulation(self):
        """Patched 0x63ccb220..0x63ccb22e gives r3 = 0 whatever outer[+0x71] is; 0x63cd1d44 with r2 = 0 disables the
        ISP limiter (+0x470 = 0, obj+0xa8 = 0x100); stock code gives r3 = 1 and enables it with the value."""
        from unicorn import UC_ARCH_ARM, UC_MODE_THUMB, Uc
        from unicorn.arm_const import UC_ARM_REG_LR, UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3, UC_ARM_REG_R4, UC_ARM_REG_SP
        import struct as st

        def flag_and_limiter(cam, o71, val):
            mu = Uc(UC_ARCH_ARM, UC_MODE_THUMB)
            for base, n in ((0x63CCA000, 0x2000), (0x63CCC000, 0x2000), (0x63CD1000, 0x1000)):
                mu.mem_map(base, n)
                mu.mem_write(base, bytes(cam.va(base, n)))
            mu.mem_map(0x70000000, 0x4000)
            mu.mem_map(0xF3120000, 0x1000)                       # fake ISP MMIO
            outer, lim = 0x70001000, 0x70001800
            mu.mem_write(outer + 0x71, bytes([o71]))
            mu.mem_write(lim + 4, st.pack("<I", 0xF3120000))
            mu.mem_write(0xF3120470, st.pack("<I", 0xAA))
            mu.reg_write(UC_ARM_REG_R4, outer)
            mu.emu_start(0x63CCB220 | 1, 0x63CCB22E)
            r3 = mu.reg_read(UC_ARM_REG_R3)
            mu.reg_write(UC_ARM_REG_SP, 0x70003000)
            mu.reg_write(UC_ARM_REG_LR, 0x70003F01)
            mu.reg_write(UC_ARM_REG_R0, lim)
            mu.reg_write(UC_ARM_REG_R1, val)
            mu.reg_write(UC_ARM_REG_R2, r3)
            mu.emu_start(0x63CD1D44 | 1, 0x70003F00)
            en = st.unpack("<I", mu.mem_read(0xF3120470, 4))[0]
            a8 = st.unpack("<I", mu.mem_read(lim + 0xA8, 4))[0]
            return r3, en, a8

        stock = Cam()
        self.assertEqual(flag_and_limiter(stock, 0, 0xFF), (1, 1, 0xFF))      # stock: limiter ON, clamped value
        cam = Cam()
        self.assertIn("DONE:", run_step("apply", cam))
        self.assertEqual(flag_and_limiter(cam, 0, 0xFF), (0, 0, 0x100))       # A3: limiter OFF
        self.assertEqual(flag_and_limiter(cam, 1, 0xFF), (0, 0, 0x100))
        self.assertEqual(cam.va(0x63CCA8F4, 4), bytes.fromhex("002300bf"))
        self.assertEqual(cam.va(0x6377B3F4, 4), stock.va(0x6377B3F4, 4))      # pipe mask untouched

    def test_09_selector_and_getter_emulation(self):
        cam = Cam()
        run_step("apply", cam)
        from unicorn import UC_ARCH_ARM, UC_MODE_THUMB, Uc
        from unicorn.arm_const import UC_ARM_REG_LR, UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3, UC_ARM_REG_SP
        mu = Uc(UC_ARCH_ARM, UC_MODE_THUMB)
        for base, n in ((0x63D42000, 0x2000), (0x63957000, 0x1000)):
            mu.mem_map(base, n)
            mu.mem_write(base, bytes(cam.va(base, n)))
        mu.mem_map(0x70000000, 0x4000)
        SENT = 0x70003F00

        def call(fn, r0):
            mu.reg_write(UC_ARM_REG_SP, 0x70002000)
            mu.mem_write(0x70002000, b"\0" * 4)
            mu.reg_write(UC_ARM_REG_LR, SENT | 1)
            for r, v in ((UC_ARM_REG_R0, r0), (UC_ARM_REG_R1, 0), (UC_ARM_REG_R2, 1), (UC_ARM_REG_R3, 0)):
                mu.reg_write(r, v)
            mu.emu_start(fn | 1, SENT)
            return mu.reg_read(UC_ARM_REG_R0)

        self.assertEqual(call(0x63D42224, 1), 0x4C)
        self.assertEqual(call(0x63D42224, 0), 0x05)
        self.assertEqual(call(0x63957624, 0), 1)


if __name__ == "__main__":
    unittest.main(verbosity=2)
