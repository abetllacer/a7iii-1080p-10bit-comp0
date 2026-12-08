#!/usr/bin/env python3
"""Offline ARM emulation only. Does not connect to or communicate with a camera.

Runs libJit_c16_limprobe.so in the K2 Unicorn model (real 4.04 av-cam.bin) with planted limiter-like objects,
and checks it finds them, prints the right fields, and never writes or opens /dev/mem writable.
"""
import hashlib
import importlib.util
import struct
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
HELPER = ROOT / 'windows/tools/camera_tests/K2_open_gate/helper'
LIB = HERE / 'libJit_c16_limprobe.so'
ALLOWED = {3, 4, 5, 6, 20, 118, 180, 201}

spec = importlib.util.spec_from_file_location('open_gate_emulator', HELPER / 'emu_m3og.py')
emu = importlib.util.module_from_spec(spec)
spec.loader.exec_module(emu)
spec2 = importlib.util.spec_from_file_location('t3', HERE.parent / '4k_comp0_test' / 'test_4k_comp0.py')
t3 = importlib.util.module_from_spec(spec2)
spec2.loader.exec_module(t3)

PHYS = 0x60000000
OBJ = 0x04400000


def plant(cam, phys=OBJ, base=0xf3000000, flag=1, a5=0, value=0xff, d80=1.0, d88=0.5):
    def put(off, data):
        assert cam.wr(phys + off, data)
    put(4, struct.pack('<I', base))
    put(0x70, struct.pack('<II', 0x111, 0x222))
    put(0x80, struct.pack('<dd', d80, d88))
    put(0xa4, bytes([flag, a5]))
    put(0xa8, struct.pack('<I', value))


def execute(cam):
    run = emu.Run(LIB, cam)
    orig = run.sys
    opened = []

    def spy(n, a):
        if n == 5:
            opened.append((run.cstr(a[0]), a[1]))
        assert n in ALLOWED, 'syscall %d' % n
        return orig(n, a)

    run.sys = spy
    run.go()
    assert run.bad is None, run.bad
    assert not cam.writes
    for path, flags in opened:
        if path == '/dev/mem':
            assert flags & 3 == 0, '/dev/mem opened writable'
    return b''.join(bytes(v) for v in cam.created.values()).decode('utf-8', 'replace')


@unittest.skipIf(t3.AVCAM is None, 'ILCE-7M3 4.04 av-cam.bin not found (set A7III_AVCAM)')
class TestProbe(unittest.TestCase):
    def test_finds_planted_limiter(self):
        cam = t3.MemCamera()
        plant(cam)
        text = execute(cam)
        self.assertIn('m3og m3c16_limprobe level dump for ILCE-7M3 4.04', text)
        self.assertIn('LIMITER candidate va 0x64400000 base 0xf3000000 flag 0x00000001 a5 0x00000000 value 0x000000ff v70 0x00000111 v74 0x00000222', text)
        self.assertIn('candidates 0x00000001', text)
        self.assertIn('VERDICT READ-ONLY DUMP COMPLETE', text)

    def test_limiter_off_value_0x100(self):
        cam = t3.MemCamera()
        plant(cam, flag=0, value=0x100, d80=0.0, d88=0.0)
        self.assertIn('flag 0x00000000 a5 0x00000000 value 0x00000100', execute(cam))

    def test_rejects_non_matching(self):
        cam = t3.MemCamera()
        plant(cam, phys=0x04410000, value=0x7f)        # value below clamp
        plant(cam, phys=0x04420000, flag=2)            # flag not 0/1
        plant(cam, phys=0x04430000, base=0xe0000000)   # not an ISP base
        plant(cam, phys=0x04440000, d80=1e30)          # nonsense double
        self.assertIn('candidates 0x00000000', execute(cam))

    def test_outer_pipeline_and_limiter(self):
        cam = t3.MemCamera()
        lim = 0x04470000
        plant(cam, phys=lim, base=0xf3120000, flag=1, value=0xff)
        outer = 0x04450000
        assert cam.wr(outer, struct.pack('<I', 0x646b9030))
        assert cam.wr(outer + 4, struct.pack('<I', lim + PHYS))
        assert cam.wr(outer + 0x68, struct.pack('<II', 0x0b, 1))
        assert cam.wr(outer + 0x70, bytes([1, 0]))
        assert cam.wr(outer + 0x74, struct.pack('<I', 0x8000))
        assert cam.wr(outer + 0x8c, struct.pack('<I', 0x64460000))
        bad = 0x04480000                                   # pipe id out of range -> ignored
        assert cam.wr(bad, struct.pack('<I', 0x646b9030))
        assert cam.wr(bad + 0x68, struct.pack('<I', 0x40))
        text = execute(cam)
        self.assertIn('OUTER va 0x64450000 vt 0x646b9030 pipe 0x0000000b o6c 0x00000001 o70 0x00000001 o71 0x00000000 err 0x00008000 lim 0x64470000 o8c 0x64460000', text)
        self.assertIn('LIM va 0x64470000 base 0xf3120000 a4 0x00000001 a5 0x00000000 a8 0x000000ff', text)
        self.assertNotIn('OUTER va 0x64480000', text)
        self.assertIn('outers 0x00000001', text)

    def test_prints_state(self):
        cam = t3.MemCamera()
        cam.set_va(0x641f735c, struct.pack('<I', 72))
        text = execute(cam)
        self.assertIn('clk_mhz=0x00000048', text)
        self.assertIn('g3c=', text)
        self.assertIn('t14_24_drvh=', text)

    def test_liro_mismatch_stops(self):
        cam = t3.MemCamera()
        cam.set_va(0x635c6008, b'\x05')
        self.assertIn('VERDICT NOT READY (firmware identity)', execute(cam))


class TestBuild(unittest.TestCase):
    def test_binary_audit(self):
        a = emu.audit(LIB)
        self.assertFalse(a['needed'] or a['undefined'] or a['fp_simd'])
        self.assertLessEqual(a['syscalls'], ALLOWED)
        self.assertNotIn(181, a['r7_immediates'])

    def test_launcher_pin(self):
        src = (HERE / 'run_c16_limprobe.py').read_text()
        self.assertIn(hashlib.sha256(LIB.read_bytes()).hexdigest(), src)
        self.assertIn('False,', src)


if __name__ == '__main__':
    unittest.main(verbosity=2)
