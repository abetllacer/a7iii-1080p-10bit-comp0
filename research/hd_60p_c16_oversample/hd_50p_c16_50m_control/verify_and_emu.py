#!/usr/bin/env python3
"""Offline checks + Unicorn ARM emulation for the 23-block PAL 50p c16 50M control kit.

The emulated camera is the 4.04 av-cam.bin image plus the live PAL runtime tables from
M3R1_20261203T061016Z_dump (camera in PAL, APS-C 50p 50M, stock timing).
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
PRIV = ROOT / "experiments/a7iii-sensor-timing-tested/windows/camera_private"
PAL_DUMP = PRIV / "M3R1_20261203T061016Z_dump"
NTSC_DUMP = PRIV / "M3R1_20261203T051826Z_dump"
PHYS = 0x60000000
G3C = 0x6433CCAC
TABLES = [("t14", 0x64200000), ("t10", 0x64201608), ("t18", 0x641FECE8),
          ("t40", 0x641FF674), ("t1c", 0x6460BB60), ("t44", 0x6460B80A)]

src = re.sub(r"/\*.*?\*/", "", (HERE / "m3hd50_c16_50m.c").read_text(), flags=re.S)
arr = {m.group(1): bytes(int(x, 16) for x in re.findall(r"0x([0-9a-fA-F]{2})", m.group(2)))
       for m in re.finditer(r"static const u8 (\w+)\[\d+\]\s*=\s*\{([^}]*)\}", src)}
BLOCKS = [(m.group(1), int(m.group(2), 16), arr[m.group(4)], arr[m.group(5)])
          for m in re.finditer(r'\{"(\w+)",\s*0x([0-9a-fA-F]+)u,\s*(\d+),\s*(\w+),\s*(\w+)\}', src)]
assert len(BLOCKS) == 23 and sum(len(s) for _, _, s, _ in BLOCKS) == 57, (len(BLOCKS), sum(len(s) for _, _, s, _ in BLOCKS))
FORBIDDEN = [(0x635D6106, 0x635D610A), (0x63957D66, 0x63957D6A), (0x63957FE2, 0x63957FE6), (G3C, G3C + 1)]

spec = importlib.util.spec_from_file_location("open_gate_emulator", K2 / "helper" / "emu_m3og.py")
emu = importlib.util.module_from_spec(spec)
spec.loader.exec_module(emu)

sys.path.insert(0, str(HERE))
import run_hd50_c16_50m  # noqa: E402
m3og = run_hd50_c16_50m.m3og
LIB = {s: HERE / f"libJit_hd50_c16_50m_{s}.so" for s in ("dump", "apply", "putback")}


class Cam(emu.Camera):
    def __init__(self, dump=PAL_DUMP):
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


def changed(a, b):
    return [i for i in range(len(a)) if a[i] != b[i]]


def u(cam, va, n): return int.from_bytes(cam.va(va, n), "little")


class PalControlTests(unittest.TestCase):
    def test_01_stock_bytes_match_live_pal_dump_and_firmware(self):
        cam = Cam()
        for name, va, stock, _t in BLOCKS:
            self.assertEqual(cam.va(va, len(stock)), stock, name)

    def test_02_targets_match_stock_pal_50p_slots(self):
        # Slot 24 timing targets must equal what stock PAL 50p (slot 21, mode 0x32) already uses.
        cam = Cam()
        s21 = lambda base, st, off, n: cam.va(base + 21 * st + off, n)  # noqa: E731
        tgt = {n: t for n, _v, _s, t in BLOCKS}
        self.assertEqual(tgt["t18_24_sgcv_m1"], s21(0x641FECE8, 0x34, 0x10, 2))
        self.assertEqual(tgt["t18_24_sgcv_pair"], s21(0x641FECE8, 0x34, 0x18, 4))
        self.assertEqual(tgt["t18_24_period"], s21(0x641FECE8, 0x34, 0x24, 4))
        self.assertEqual(tgt["t40_24_sgcv_m1"], s21(0x641FF674, 0x34, 0x10, 2))
        self.assertEqual(tgt["t40_24_sgcv_pair"], s21(0x641FF674, 0x34, 0x18, 4))
        self.assertEqual(tgt["t40_24_period"], s21(0x641FF674, 0x34, 0x24, 4))
        self.assertEqual(tgt["t1c_24_period"], s21(0x6460BB60, 0x12, 0x00, 2))
        self.assertEqual(tgt["t44_24_period"], s21(0x6460B80A, 0x12, 0x00, 2))
        self.assertEqual(tgt["t10_24_vdnum"], s21(0x64201608, 0x30, 0x18, 2))
        # der = round(24 * DRV_H / SGC_H) holds for every stock PAL slot with SGC_H 525.
        for s in (18, 21, 24, 27):
            drvh = u(cam, 0x64200000 + s * 0x78 + 0x68, 2)
            self.assertEqual(cam.va(0x64201608 + s * 0x30 + 0x24, 1)[0], round(24 * drvh / 525), s)
        self.assertEqual(round(24 * 628 / 525), tgt["t10_24_der"][0])
        # DFE timing fits the 20.000 ms PAL 50p frame.
        self.assertLess(628 * 2218 / 72e3, 20.0)   # TrsSGC0
        self.assertLess(628 * 2209 / 72e3, 20.0)   # OutSGC
        self.assertLess(455 * 2640 / 72e3, 20.0)   # TrsSGC_sub, left stock

    def test_03_dump_apply_putback(self):
        cam = Cam()
        stock = bytes(cam.mem)
        enc = (cam.va(0x63E344C5, 6), cam.va(0x63E38BAC, 6))
        self.assertIn("VERDICT READY (stock)", run_step("dump", cam))
        self.assertEqual(bytes(cam.mem), stock)
        text = run_step("apply", cam)
        self.assertIn("DONE: 0x00000039 bytes written in 0x00000017 blocks, each read back; final read-back OK, G+0x3c still 00", text)
        self.assertIn("VERDICT READY (hd_50p_c16_50m applied)", text)
        # Only the 57 block bytes changed.
        allowed = set()
        for _n, va, s, _t in BLOCKS:
            allowed |= {va - PHYS - cam.mem_base + i for i in range(len(s))}
        diff = set(changed(stock, cam.mem))
        self.assertTrue(diff <= allowed, sorted(hex(x) for x in diff - allowed)[:8])
        for lo, hi in FORBIDDEN:
            self.assertEqual(cam.va(lo, hi - lo), stock[lo - PHYS - cam.mem_base:hi - PHYS - cam.mem_base])
        self.assertEqual(cam.va(G3C, 1), b"\x00")
        self.assertEqual(u(cam, 0x63E21604, 4), 2740)      # rom_pal SGC_V stays 2740
        self.assertEqual(u(cam, 0x64200B4C, 4), 2740)      # t14 SGC_V stays 2740
        self.assertEqual(u(cam, 0x63E2160C, 4), 628)
        self.assertEqual(u(cam, 0x64200BA8, 4), 628)
        self.assertEqual(u(cam, 0x63E17334, 4), (628 << 16) | 0x8A1)    # OutSGC 0xfc0a7c20 = (628, 2209)
        self.assertEqual(u(cam, 0x63E1734C, 4), (612 << 16) | 16)       # OutSGC 0xfc0a7c2c
        self.assertEqual(u(cam, 0x63E179B0, 4), 0x01C60A4F)             # TrsSGC_sub untouched
        self.assertEqual((cam.va(0x63E344C5, 6), cam.va(0x63E38BAC, 6)), enc)  # 50p 50M encoder rows stock
        out = run_step("putback", cam)
        self.assertIn("DONE: 0x00000039 bytes written in 0x00000017 blocks", out)
        self.assertEqual(bytes(cam.mem), stock)

    def test_04_current_camera_state_guard_left_at_0x40(self):
        # The PAL dump showed 0x6433cd5e = 0x40 left over from the probe; apply must still work (MIXED).
        cam = Cam()
        cam.set_va(0x6433CD5E, b"\x40")
        self.assertIn("VERDICT MIXED", run_step("dump", cam))
        text = run_step("apply", cam)
        self.assertIn("DONE: 0x00000038 bytes written in 0x00000016 blocks", text)
        self.assertIn("DONE: 0x00000039 bytes written in 0x00000017 blocks", run_step("putback", cam))
        self.assertEqual(cam.va(0x6433CD5E, 1), b"\x00")

    def test_05_probe_leftovers_also_accepted(self):
        cam = Cam()
        cam.set_va(0x63957624, bytes.fromhex("01207047"))
        cam.set_va(0x63D42274, bytes.fromhex("4c20"))
        cam.set_va(0x6433CD5E, b"\x40")
        self.assertIn("VERDICT MIXED", run_step("dump", cam))
        self.assertIn("DONE: 0x00000032 bytes written in 0x00000014 blocks", run_step("apply", cam))

    def test_06_refuses_on_ntsc(self):
        cam = Cam(NTSC_DUMP)
        before = bytes(cam.mem)
        text = run_step("apply", cam)
        self.assertIn("DIFFERS from expected", text)
        self.assertIn("NOT DONE: context mismatch", text)
        self.assertEqual(bytes(cam.mem), before)

    def test_07_refuses_when_g3c_not_zero(self):
        cam = Cam()
        cam.set_va(G3C, b"\x01")
        before = bytes(cam.mem)
        self.assertIn("NOT DONE: G+0x3c is not 00", run_step("apply", cam))
        self.assertEqual(bytes(cam.mem), before)

    def test_08_refuses_unexpected_bytes(self):
        cam = Cam()
        cam.set_va(0x64200BA8, (540).to_bytes(4, "little"))
        before = bytes(cam.mem)
        self.assertIn("NOT DONE: unexpected bytes in t14_24_drvh", run_step("apply", cam))
        self.assertEqual(bytes(cam.mem), before)

    def test_09_write_failure_rolls_back(self):
        cam = Cam()
        before = bytes(cam.mem)
        cam.fail_write_at = 5
        text = run_step("apply", cam)
        self.assertIn("rolled back", text)
        self.assertEqual(bytes(cam.mem), before)

    def test_10_selector_emulation(self):
        cam = Cam()
        run_step("apply", cam)
        from unicorn import UC_ARCH_ARM, UC_MODE_THUMB, Uc
        from unicorn.arm_const import UC_ARM_REG_LR, UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3, UC_ARM_REG_SP
        mu = Uc(UC_ARCH_ARM, UC_MODE_THUMB)
        mu.mem_map(0x63D42000, 0x2000)
        mu.mem_write(0x63D42000, bytes(cam.va(0x63D42000, 0x2000)))
        mu.mem_map(0x63957000, 0x1000)
        mu.mem_write(0x63957000, bytes(cam.va(0x63957000, 0x1000)))
        mu.mem_map(0x70000000, 0x4000)
        SENT = 0x70003F00

        def call(fn, r0, r2=1, r3=0):
            mu.reg_write(UC_ARM_REG_SP, 0x70002000)
            mu.mem_write(0x70002000, b"\0" * 4)
            mu.reg_write(UC_ARM_REG_LR, SENT | 1)
            for r, v in ((UC_ARM_REG_R0, r0), (UC_ARM_REG_R1, 0), (UC_ARM_REG_R2, r2), (UC_ARM_REG_R3, r3)):
                mu.reg_write(r, v)
            mu.emu_start(fn | 1, SENT)
            return mu.reg_read(UC_ARM_REG_R0)

        self.assertEqual(call(0x63D42224, 1), 0x4C)   # APS-C On, 60p/50p -> c16
        self.assertEqual(call(0x63D42224, 0), 0x05)   # APS-C Off -> stock FF
        self.assertEqual(call(0x63D42290, 0x4C), 0x4C)
        self.assertEqual(call(0x63957624, 0), 1)      # pipeline-1 flag getter returns 1


if __name__ == "__main__":
    unittest.main(verbosity=2)
