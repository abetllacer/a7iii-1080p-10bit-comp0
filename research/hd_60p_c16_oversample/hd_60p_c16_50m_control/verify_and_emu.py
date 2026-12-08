#!/usr/bin/env python3
"""Offline verification + Unicorn ARM emulation for 17-block 50M control kit."""
import importlib.util
import re
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
K2 = ROOT / "windows/tools/camera_tests/K2_open_gate"
AVCAM = Path(__import__("os").environ.get("AVCAM_BIN", "av-cam.bin"))
DUMP_DIR = Path(__import__("os").environ.get("K2_DUMP_DIR", "camera_private/M3K2_20261130T170636Z_dump"))
PHYS = 0x60000000
G3C = 0x6433CCAC

src = re.sub(r"/\*.*?\*/", "", (HERE / "m3hd60_c16_50m.c").read_text(), flags=re.S)
arr = {m.group(1): bytes(int(x, 16) for x in re.findall(r"0x([0-9a-fA-F]{2})", m.group(2))).hex()
       for m in re.finditer(r"static const u8 (\w+)\[\d+\]\s*=\s*\{([^}]*)\}", src)}
BLOCKS = [(m.group(1), int(m.group(2), 16), arr[m.group(4)], arr[m.group(5)])
          for m in re.finditer(r'\{"(\w+)",\s*0x([0-9a-fA-F]+)u,\s*(\d+),\s*(\w+),\s*(\w+)\}', src)]
assert len(BLOCKS) == 24 and sum(len(s)//2 for _, _, s, _ in BLOCKS) == 59

spec = importlib.util.spec_from_file_location("open_gate_emulator", K2 / "helper" / "emu_m3og.py")
emu = importlib.util.module_from_spec(spec)
spec.loader.exec_module(emu)

sys.path.insert(0, str(HERE))
import run_hd60_c16_50m  # noqa: E402
m3og = run_hd60_c16_50m.m3og
LIB = {s: HERE / f"libJit_hd60_c16_50m_{s}.so" for s in ("dump", "apply", "putback")}


class Cam(emu.Camera):
    def __init__(self):
        img = AVCAM.read_bytes()
        self.mem = bytearray(emu.AV_PHYS - emu.MEM_BASE) + bytearray(img) + bytearray(emu.AV_END - emu.AV_PHYS - len(img))
        self.mem_base = emu.MEM_BASE
        self.files, self.dirs, self.devmem, self.created, self.writes, self.fail_write_at = {}, {"/tmp_network": [], "/tmp/jiritsu": []}, True, {}, [], None
        for fname, base in [
            ("mem_rt_t14_0x64200000.bin", 0x64200000), ("mem_rt_t10_0x64201608.bin", 0x64201608),
            ("mem_rt_t18_0x641fece8.bin", 0x641FECE8), ("mem_rt_t40_0x641ff674.bin", 0x641FF674),
            ("mem_rt_t1c_0x6460bb60.bin", 0x6460BB60), ("mem_rt_t44_0x6460b80a.bin", 0x6460B80A),
        ]:
            self.set_va(base, (DUMP_DIR / fname).read_bytes())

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
    return out


class ControlTests(unittest.TestCase):
    def test_dump_apply_putback_and_encoder_rows_untouched(self):
        cam = Cam()
        stock = bytes(cam.mem)
        enc_stock = cam.va(0x63E34461, 6)
        self.assertIn("VERDICT READY (stock)", run_step("dump", cam).decode())
        self.assertEqual(bytes(cam.mem), stock)
        out = run_step("apply", cam)
        text = out.decode()
        self.assertIn("DONE: 0x0000003b bytes written in 0x00000018 blocks, each read back; final read-back OK, G+0x3c still 00", text)
        # Verify SGC_V stayed STOCK 2640 while VdNum changed 2 -> 1!
        self.assertEqual(int.from_bytes(cam.va(0x63E2119C, 4), "little"), 2640)        # timing_rom SGC_V stays stock 2640
        self.assertEqual(int.from_bytes(cam.va(0x64200B4C, 4), "little"), 2640)        # t14[24] SGC_V stays stock 2640
        self.assertEqual(int.from_bytes(cam.va(0x63E206AA, 2), "little"), 1)           # t10_rom[24] VdNum = 1
        self.assertEqual(int.from_bytes(cam.va(0x64201AA0, 2), "little"), 1)           # t10[24] VdNum = 1
        # Verify exact 32-bit OutSGC + TrsSGC_sub register values + K2 telemetry flags after apply:
        self.assertEqual(int.from_bytes(cam.va(0x63E17334, 4), "little"), 0x021008A1)  # OutSGC 0xfc0a7c20 = (528, 2209)
        self.assertEqual(int.from_bytes(cam.va(0x63E1733C, 4), "little"), 0x00000210)  # OutSGC 0xfc0a7c24 = 528
        self.assertEqual(int.from_bytes(cam.va(0x63E17344, 4), "little"), 0x02100000)  # OutSGC 0xfc0a7c28 = 528<<16
        self.assertEqual(int.from_bytes(cam.va(0x63E1734C, 4), "little"), 0x02000010)  # OutSGC 0xfc0a7c2c = (512<<16)|16
        self.assertEqual(int.from_bytes(cam.va(0x63E179B0, 4), "little"), 0x01C608AA)  # TrsSGC_sub 0xfc0ab520 = (454, 2218)
        self.assertEqual(cam.va(0x6433CD5E, 1), b"\x40")  # K2 GUARD_NOFORCE
        self.assertEqual(cam.va(0x6404D242, 1), b"\x0f")  # K2 DFELOG_BITS
        self.assertEqual(cam.va(0x63E34461, 6), enc_stock)  # Imola 50M row 100% untouched!
        self.assertEqual(cam.va(G3C, 1), b"\x00")
        self.assertEqual(m3og.final_status("test2", {"k2": {"result": m3og.parse_result(out, "test2")}}), 0)

        # Emulate actual patched 0x63d42224 (APS-C 60p selector) + 0x63d42290 (S35 remapper) in Unicorn!
        from unicorn import UC_ARCH_ARM, UC_MODE_THUMB, Uc
        from unicorn.arm_const import UC_ARM_REG_LR, UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3, UC_ARM_REG_SP
        mu = Uc(UC_ARCH_ARM, UC_MODE_THUMB)
        mu.mem_map(0x63D42000, 0x2000)
        mu.mem_write(0x63D42000, bytes(cam.va(0x63D42000, 0x2000)))
        mu.mem_map(0x70000000, 0x4000)
        SENT = 0x70003F00

        def call_63d42224(apsc, r2=1, r3=0, sp0=0):
            mu.reg_write(UC_ARM_REG_SP, 0x70002000)
            mu.mem_write(0x70002000, sp0.to_bytes(4, "little"))
            mu.reg_write(UC_ARM_REG_LR, SENT | 1)
            mu.reg_write(UC_ARM_REG_R0, apsc)
            mu.reg_write(UC_ARM_REG_R1, 0)
            mu.reg_write(UC_ARM_REG_R2, r2)
            mu.reg_write(UC_ARM_REG_R3, r3)
            mu.emu_start(0x63D42224 | 1, SENT)
            return mu.reg_read(UC_ARM_REG_R0)

        def call_63d42290(mid):
            mu.reg_write(UC_ARM_REG_SP, 0x70002000)
            mu.reg_write(UC_ARM_REG_LR, SENT | 1)
            mu.reg_write(UC_ARM_REG_R0, mid)
            mu.emu_start(0x63D42290 | 1, SENT)
            return mu.reg_read(UC_ARM_REG_R0)

        self.assertEqual(call_63d42224(1), 0x4C)  # APS-C = On + 60p -> c16 (0x4c)!
        self.assertEqual(call_63d42224(0), 0x05)  # APS-C = Off + 60p -> stock FF 60p (0x05)!
        self.assertEqual(call_63d42290(0x4C), 0x4C)  # no double-remap on 0x4c!
        self.assertEqual(call_63d42290(0x46), 0x59)  # 120p S35 restored to stock!

        out2 = run_step("putback", cam)
        self.assertEqual(bytes(cam.mem), stock)
        self.assertEqual(m3og.final_status("putback", {"k2": {"result": m3og.parse_result(out2, "putback")}}), 0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
