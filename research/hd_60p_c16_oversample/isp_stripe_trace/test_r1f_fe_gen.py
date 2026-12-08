#!/usr/bin/env python3
"""Offline tests for r1f_fe_gen.py: Unicorn runs the firmware's own FE lookup (0x637872c4)
and stripe merge (0x63cc9974) on an image with the generated c16 records. No camera."""
import os
import struct
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import r1f_fe_gen as G  # noqa: E402
from unicorn import Uc, UC_ARCH_ARM, UC_MODE_THUMB  # noqa: E402
from unicorn.arm_const import UC_ARM_REG_SP, UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, \
    UC_ARM_REG_R3, UC_ARM_REG_LR  # noqa: E402

B, DATA = G.B, G.DATA
STK, STOP = 0x65f00000, 0x65e00000
FORBIDDEN = (0x6433ccac, 0x635d6106, 0x63957d66, 0x63957fe2)


def machine(records=None):
    mu = Uc(UC_ARCH_ARM, UC_MODE_THUMB)
    base = B & ~0xfff
    mu.mem_map(base, 0x66000000 - base)
    mu.mem_write(B, DATA)
    mu.mem_write(STOP, b"\x00\xbf" * 8)
    for va, words in (records or {}).items():
        mu.mem_write(va, struct.pack("<%dH" % len(words), *words))
    return mu


def lookup(mu, mode, sub):
    arg = STK - 0x1000
    mu.mem_write(arg, struct.pack("<IIIBBxx", mode, 0, sub, 0, 0))
    mu.reg_write(UC_ARM_REG_SP, STK)
    mu.reg_write(UC_ARM_REG_R0, arg)
    mu.reg_write(UC_ARM_REG_LR, STOP | 1)
    mu.emu_start(0x637872c4 | 1, STOP, count=2000)
    return mu.reg_read(UC_ARM_REG_R0)


def merge(mu, mode):
    """0x63cc9974(mode, dual=1, 0, 0, &total, &s0, &s1) -> (rc, total, s0, s1)."""
    out = STK - 0x2000
    mu.mem_write(out, b"\x00" * 0x40)
    sp = STK - 0x100
    mu.mem_write(sp, struct.pack("<III", out, out + 8, out + 16))
    mu.reg_write(UC_ARM_REG_SP, sp)
    for r, v in ((UC_ARM_REG_R0, mode), (UC_ARM_REG_R1, 1), (UC_ARM_REG_R2, 0), (UC_ARM_REG_R3, 0)):
        mu.reg_write(r, v)
    mu.reg_write(UC_ARM_REG_LR, STOP | 1)
    mu.emu_start(0x63cc9974 | 1, STOP, count=5000)
    v = struct.unpack("<6I", bytes(mu.mem_read(out, 24)))
    return mu.reg_read(UC_ARM_REG_R0), v[0:2], v[2:4], v[4:6]


class R1fGen(unittest.TestCase):
    RATIO = 8128

    @classmethod
    def setUpClass(cls):
        cls.res = G.build(cls.RATIO, cls.RATIO)
        cls.recs = {G.C16[s]: cls.res[s]["new"] for s in "LR"}

    def test_stock_lookup_and_merge(self):
        mu = machine()
        self.assertEqual(lookup(mu, 0x4c, 0x0a), G.C16["L"])
        self.assertEqual(lookup(mu, 0x4c, 0x19), G.C16["R"])
        rc, tot, s0, s1 = merge(mu, 0x4c)
        self.assertEqual((rc, tot, s0, s1), (0, (3840, 2160), (2080, 2160), (2080, 2160)))

    def test_stock_6k_merge(self):
        rc, tot, s0, s1 = merge(machine(), 0x1f)
        self.assertEqual(rc, 0)
        self.assertEqual(s0, (1968, 2376))
        self.assertGreaterEqual(tot[0], 3840)

    def test_patched_merge_gives_hd(self):
        mu = machine(self.recs)
        rc, tot, s0, s1 = merge(mu, 0x4c)
        self.assertEqual(rc, 0)
        self.assertGreaterEqual(tot[0], 1920)
        self.assertLess(tot[0], 1940)
        self.assertEqual(tot[1], 1080)
        self.assertEqual(s0[1], 1080)
        self.assertEqual(s1[1], 1080)
        self.assertEqual(tot[0], G.total_width(self.res["L"]["new"], self.res["R"]["new"]))

    def test_limiter_budget(self):
        T = 528 / 72.0
        for s in "LR":
            w = self.res[s]["new"][0xd0 // 2]
            self.assertLessEqual(w, (192 * T - 64) / 1.2, "must pass the strict limiter branch too")

    def test_ratio_rule_reproduces_6k_and_5k(self):
        for recs, (rh, rv) in ((G.K6, (6281, 5818)), (G.K5, (5238, 4858))):
            for s in "LR":
                w = G.u16s(recs[s])
                self.assertEqual(w[0x20c // 2], rh)
                self.assertEqual(w[0x20e // 2], rv)
                self.assertEqual(w[0x050 // 2], G.floor_to(w[0x028 // 2] * 4096 / rh, 8))
                self.assertEqual(w[0x052 // 2], G.floor_to(w[0x02a // 2] * 4096 / rv, 4))

    def test_offset_rule_holds_6k_to_5k(self):
        """Each post-resize field keeps the same offset to out size in 6K and 5K."""
        cls = G.classify()
        bad = []
        for s in "LR":
            k6, k5 = G.u16s(G.K6[s]), G.u16s(G.K5[s])
            for o, (ax, half) in cls.items():
                if ax == "?" or k6[o // 2] == 0:
                    continue
                ref = G.OUT_W if ax == "H" else G.OUT_H
                d6 = k6[o // 2] - (k6[ref // 2] // (2 if half else 1))
                d5 = k5[o // 2] - (k5[ref // 2] // (2 if half else 1))
                if abs(d6 - d5) > 8:
                    bad.append((s, hex(o), d6, d5))
        self.assertLessEqual(len(bad), 6, bad)

    def test_only_record_bytes_change(self):
        for s in "LR":
            va = G.C16[s]
            for v, sh, nh in G.blocks(va, self.res[s]["stock"], self.res[s]["new"]):
                self.assertGreaterEqual(v, va)
                self.assertLessEqual(v + len(nh) // 2, va + G.REC)
                for f in FORBIDDEN:
                    self.assertFalse(v <= f < v + len(nh) // 2)
                self.assertEqual(bytes.fromhex(sh), DATA[v - B:v - B + len(sh) // 2], "stock bytes must match image")

    def test_grid_rule_exact_on_stock(self):
        """cropH/6 + offset reproduces the 6K and 5K grid fields from c16's offsets."""
        for s in "LR":
            c = G.u16s(G.C16[s])
            for recs in (G.K6, G.K5):
                k = G.u16s(recs[s])
                for o in G.GRID_V:
                    off = c[o // 2] - c[0x062 // 2] // 6
                    self.assertEqual(k[o // 2], k[0x062 // 2] // 6 + off, (s, hex(o)))
            n = self.res[s]["new"]
            self.assertEqual(n[0x0d6 // 2], 1080 // 6)

    def test_input_side_untouched(self):
        for s in "LR":
            st, nw = self.res[s]["stock"], self.res[s]["new"]
            for o in range(0, 0x050, 2):
                self.assertEqual(st[o // 2], nw[o // 2], hex(o))
            for o in (0x0ea, 0x0ec, 0x03c, 0x080, 0x088):
                self.assertEqual(st[o // 2], nw[o // 2], hex(o))

    def test_layout_rules_exact_on_stock(self):
        """v2: crop starts/ends, R x copies and +0x498 reproduce c16, 6K and 5K."""
        for name, recs, plus in (("c16", G.C16, 0), ("6K", G.K6, 4), ("5K", G.K5, 4)):
            L, R = G.u16s(recs["L"]), G.u16s(recs["R"])
            a, _b, _c, d = G.crop_windows(L, R)
            self.assertEqual((a, d), (L[G.CROP_A // 2], R[G.CROP_B // 2]), name)
            self.assertEqual(d - a + 1, G.total_width(L, R), name)
            for o in G.X_OFF_R_MORE:
                self.assertEqual(R[o // 2], R[0x0ee // 2], (name, hex(o)))
            for side, rec in (("L", L), ("R", R)):
                self.assertEqual(rec[G.OUT_PLUS // 2], rec[0x050 // 2] + plus, (name, side))
        for side in "LR":
            for o in G.RESIZED_COPY[side]:
                k6, k5, c = (G.u16s(r[side])[o // 2] for r in (G.K6, G.K5, G.C16))
                self.assertTrue(k6 == k5 != c, (side, hex(o)))

    def test_patched_crop_inside_valid_pixels(self):
        L, R = self.res["L"]["new"], self.res["R"]["new"]
        a, b, c, d = G.crop_windows(L, R)
        self.assertEqual((L[G.CROP_A // 2], L[G.CROP_B // 2], R[G.CROP_A // 2], R[G.CROP_B // 2]), (a, b, c, d))
        r0 = R[0x0ee // 2] + R[0x0a0 // 2] - R[0x098 // 2]
        l_end = a + L[0x0d0 // 2]
        self.assertTrue(a < r0 < c - 32 and c + 32 < l_end, (a, r0, c, l_end))  # split inside the overlap, margins
        self.assertEqual(b + 1, c)
        self.assertEqual(d - a + 1, G.total_width(L, R))
        self.assertGreaterEqual(d - a + 1, 1920)
        for o in G.X_OFF_R_MORE:
            self.assertEqual(R[o // 2], R[0x0ee // 2])


if __name__ == "__main__":
    unittest.main()
