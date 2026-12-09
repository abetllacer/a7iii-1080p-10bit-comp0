#!/usr/bin/env python3
"""Offline checks for hd_c16_fescale_t30 (DIAGNOSTIC: R1f FE records at stock c16 29.97p timing). Runs the real ARM helpers in the K2 libJit emulator,
then runs the firmware's own FE lookup / stripe merge in Unicorn on the patched memory. No camera."""
import importlib.util
import json
import re
import struct
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
K2 = ROOT / "windows/tools/camera_tests/K2_open_gate"
AVCAM = Path(__import__("os").environ.get("AVCAM_BIN", "av-cam.bin"))
DUMP_DIR = Path(__import__("os").environ.get("K2_DUMP_DIR", "camera_private/M3K2_20261130T170636Z_dump"))
TRACE = HERE.parent / "isp_stripe_trace"
V4_SRC = HERE.parent / "hd_60p_c16_50m_control" / "m3hd60_c16_50m.c"
PHYS = 0x60000000
G3C = 0x6433CCAC
FORBIDDEN = [(0x635D6106, 4), (0x63957D66, 4), (0x63957FE2, 4), (G3C, 1)]
REC_L, REC_R, REC = 0x63E0F718, 0x63E10198, 0x540


def parse_blocks(path):
    src = re.sub(r"/\*.*?\*/", "", path.read_text(), flags=re.S)
    arr = {m.group(1): bytes(int(x, 16) for x in re.findall(r"0x([0-9a-fA-F]{2})", m.group(2))).hex()
           for m in re.finditer(r"static const u8 (\w+)\[\d+\]\s*=\s*\{([^}]*)\}", src)}
    return [(m.group(1), int(m.group(2), 16), int(m.group(3)), arr[m.group(4)], arr[m.group(5)])
            for m in re.finditer(r'\{"(\w+)",\s*0x([0-9a-fA-F]+)u,\s*(\d+),\s*(\w+),\s*(\w+)\}', src)]


BLOCKS = parse_blocks(HERE / "m3c16_t30h6281lxtr.c")
V4 = parse_blocks(V4_SRC)
FEJ = json.loads((TRACE / "r1f_fe_6281_h_lead_x.json").read_text())
sys.path.insert(0, str(HERE))
from pfr_blocks import PFR_BLOCKS  # noqa: E402
FEJ["blocks"] = sorted(FEJ["blocks"] + PFR_BLOCKS, key=lambda b: int(b["va"], 16))
import lead_blocks  # noqa: E402
FEJ["blocks"] = lead_blocks.apply(FEJ["blocks"])

spec = importlib.util.spec_from_file_location("open_gate_emulator", K2 / "helper" / "emu_m3og.py")
emu = importlib.util.module_from_spec(spec)
spec.loader.exec_module(emu)

sys.path.insert(0, str(HERE))
sys.path.insert(0, str(TRACE))
import run_c16_t30h6281lxtr  # noqa: E402
import r1f_fe_gen as G  # noqa: E402
m3og = run_c16_t30h6281lxtr.m3og
LIB = {s: HERE / f"libJit_c16_t30h6281lxtr_{s}.so" for s in ("dump", "apply", "putback")}


class Cam(emu.Camera):
    def __init__(self):
        img = AVCAM.read_bytes()
        self.mem = bytearray(emu.AV_PHYS - emu.MEM_BASE) + bytearray(img) + bytearray(emu.AV_END - emu.AV_PHYS - len(img))
        self.mem_base = emu.MEM_BASE
        self.files, self.dirs, self.devmem, self.created, self.writes, self.fail_write_at = \
            {}, {"/tmp_network": [], "/tmp/jiritsu": []}, True, {}, [], None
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


def merge_on(cam):
    """Unicorn: firmware lookup 0x637872c4 + stripe merge 0x63cc9974 on the camera model's memory."""
    from unicorn import Uc, UC_ARCH_ARM, UC_MODE_THUMB
    from unicorn.arm_const import UC_ARM_REG_SP, UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3, UC_ARM_REG_LR
    lo = emu.AV_PHYS + PHYS
    size = emu.AV_END - emu.AV_PHYS
    mu = Uc(UC_ARCH_ARM, UC_MODE_THUMB)
    mu.mem_map(lo & ~0xfff, (size + 0xfff) & ~0xfff)
    mu.mem_write(lo, cam.va(lo, size))
    mu.mem_map(0x70000000, 0x10000)
    stop, out, sp = 0x7000f000, 0x70008000, 0x70004000
    mu.mem_write(stop, b"\x00\xbf" * 8)
    mu.mem_write(sp, struct.pack("<III", out, out + 8, out + 16))
    mu.reg_write(UC_ARM_REG_SP, sp)
    for r, v in ((UC_ARM_REG_R0, 0x4c), (UC_ARM_REG_R1, 1), (UC_ARM_REG_R2, 0), (UC_ARM_REG_R3, 0)):
        mu.reg_write(r, v)
    mu.reg_write(UC_ARM_REG_LR, stop | 1)
    mu.emu_start(0x63CC9974 | 1, stop, count=5000)
    v = struct.unpack("<6I", bytes(mu.mem_read(out, 24)))
    return mu.reg_read(UC_ARM_REG_R0), v[0:2], v[2:4], v[4:6]


class FescaleKit(unittest.TestCase):
    def test_source_layout(self):
        keep = ("pipe1_flag_getter_ret1", "s35_60p_mode_id_c16", "k2_guard_noforce", "k2_dfe_log_en")
        self.assertEqual(len(BLOCKS), 4 + len(FEJ["blocks"]))
        self.assertEqual(BLOCKS[:4], [b for b in V4 if b[0] in keep], "first 4 blocks = v4 minus every timing block")
        self.assertFalse(any(b[0].startswith(("t1", "t4", "timing", "c16_dfe", "c16_outsgc", "c16_trssub")) for b in BLOCKS))
        for (name, va, n, s, t), b in zip(BLOCKS[4:], FEJ["blocks"]):
            self.assertEqual((va, s, t), (int(b["va"], 16), b["stock"], b["new"]), name)
            self.assertEqual(n, len(t) // 2)
            self.assertTrue(REC_L <= va and va + n <= REC_L + REC or REC_R <= va and va + n <= REC_R + REC, name)

    def test_stock_bytes_match_firmware_and_no_forbidden(self):
        cam = Cam()  # firmware image + runtime tables from a real stock camera dump
        for name, va, n, s, t in BLOCKS:
            for fa, fl in FORBIDDEN:
                self.assertFalse(va < fa + fl and fa < va + n, name)
            self.assertEqual(cam.va(va, n).hex(), s, name)
        spans = sorted((va, va + n) for _, va, n, _, _ in BLOCKS)
        for (a0, a1), (b0, _b1) in zip(spans, spans[1:]):
            self.assertLessEqual(a1, b0, "blocks overlap")

    def test_dump_apply_check_merge_putback(self):
        cam = Cam()
        stock = bytes(cam.mem)
        enc = cam.va(0x63E34461, 6)
        self.assertIn("VERDICT READY (stock)", run_step("dump", cam).decode())
        self.assertEqual(bytes(cam.mem), stock)
        rc, tot, s0, s1 = merge_on(cam)
        self.assertEqual((rc, tot, s0, s1), (0, (3840, 2160), (2080, 2160), (2080, 2160)))

        out = run_step("apply", cam)
        text = out.decode()
        nbytes = sum(n for _, _, n, _, _ in BLOCKS)
        self.assertIn(f"DONE: 0x{nbytes:08x} bytes written in 0x{len(BLOCKS):08x} blocks, each read back; "
                      "final read-back OK, G+0x3c still 00", text)
        self.assertIn("VERDICT READY (hd_c16_t30_h6281lxtr applied)", text)
        exp = {}
        for side, rec in (("L", REC_L), ("R", REC_R)):
            e = list(G.u16s(rec))
            for f in FEJ["records"][side]["fields"]:
                e[int(f["off"], 16) // 2] = f["new"]
            exp[side] = e
        pfr = {"L": (208, 360, 0, 0, 232, 360), "R": (208, 360, 184, 0, 232, 360)}   # +0xd4..+0xdf (pfr_blocks.py)
        for side in ("L", "R"):
            exp[side][0xd4 // 2:0xe0 // 2] = list(pfr[side])
        for va, val in lead_blocks.fields().items():
            side = "L" if va < REC_R else "R"
            exp[side][(va - (REC_L if side == "L" else REC_R)) // 2] = val
        for side, rec in (("L", REC_L), ("R", REC_R)):
            got = struct.unpack("<%dH" % (REC // 2), cam.va(rec, REC))
            self.assertEqual(list(got), exp[side], side)
        self.assertEqual(int.from_bytes(cam.va(0x63E206AA, 2), "little"), 2)     # VdNum stays stock 2 (29.97p)
        self.assertEqual(cam.va(0x63E211A4, 4), bytes.fromhex("70030000"))       # DRV_H stays stock 880
        self.assertEqual(cam.va(0x63E1ED92, 2), bytes.fromhex("6f03"))           # TrsSGC0 stays stock
        self.assertEqual(cam.va(0x63D42274, 2), b"\x4c\x20")                     # APS-C 60p -> c16
        self.assertEqual(cam.va(0x63E34461, 6), enc)                             # encoder rows untouched (50M control)
        self.assertEqual(cam.va(G3C, 1), b"\x00")
        self.assertEqual(m3og.final_status("test2", {"k2": {"result": m3og.parse_result(out, "test2")}}), 0)

        rc, tot, s0, s1 = merge_on(cam)
        self.assertEqual(rc, 0)
        self.assertEqual(tot, (2488, 2160))
        self.assertEqual((s0, s1), ((1344, 2160), (1336, 2160)))

        again = run_step("apply", cam).decode()
        self.assertIn("NOTHING TO DO", again)

        out2 = run_step("putback", cam)
        self.assertEqual(bytes(cam.mem), stock)
        self.assertEqual(m3og.final_status("putback", {"k2": {"result": m3og.parse_result(out2, "putback")}}), 0)

    def test_write_failure_rolls_back(self):
        for at in (0, 30, 100, len(BLOCKS) - 1):
            cam = Cam()
            stock = bytes(cam.mem)
            cam.fail_write_at = at
            text = run_step("apply", cam).decode()
            self.assertIn("NOT DONE: write or read-back failed, rolled back", text, at)
            self.assertEqual(bytes(cam.mem), stock, at)

    def test_refuses_when_g3c_not_zero(self):
        cam = Cam()
        cam.set_va(G3C, b"\x01")
        before = bytes(cam.mem)
        text = run_step("apply", cam).decode()
        self.assertIn("NOT DONE: G+0x3c is not 00", text)
        self.assertEqual(bytes(cam.mem), before)

    def test_refuses_on_foreign_bytes_in_fe_record(self):
        cam = Cam()
        name, va, n, s, t = BLOCKS[60]
        cam.set_va(va, bytes(b ^ 0x5A for b in cam.va(va, n)))
        before = bytes(cam.mem)
        text = run_step("apply", cam).decode()
        self.assertIn("NOT DONE: unexpected bytes in " + name, text)
        self.assertEqual(bytes(cam.mem), before)
        self.assertEqual(cam.writes, [])

    def test_refuses_on_fe_header_context_mismatch(self):
        cam = Cam()
        cam.set_va(REC_R, b"\x00\x00")
        text = run_step("apply", cam).decode()
        self.assertIn("context c16_fe_rec_R_hdr", text)
        self.assertIn("NOT DONE: context mismatch", text)
        self.assertEqual(cam.writes, [])

    def test_dump_is_read_only(self):
        cam = Cam()
        run_step("dump", cam)
        self.assertEqual(cam.writes, [])


if __name__ == "__main__":
    unittest.main(verbosity=2)
