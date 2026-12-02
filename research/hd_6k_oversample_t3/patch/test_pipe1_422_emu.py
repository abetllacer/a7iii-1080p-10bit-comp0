#!/usr/bin/env python3
"""Offline ARM emulation only. Does not connect to or communicate with a camera.

Runs the built T3 helpers (T1 getter patch + 4K 24p 100M avc422 rows) in the K2 Unicorn model against physical memory that
holds the real ILCE-7M3 4.04 av-cam.bin, and judges each report with the launcher's own parser. Covers success, the
G+0x3c guard (never written), injected write / read-back / undo failures and a G+0x3c change caught by the final check.

Needs unicorn, capstone and pyelftools, and the 4.04 av-cam.bin (set A7III_AVCAM), or the tests are skipped.
"""
import hashlib
import importlib.util
import os
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
K2 = ROOT / 'experiments/a7iii-sensor-timing-tested/windows/tools/camera_tests/K2_open_gate'
LIB = {s: HERE / ('libJit_pipe1_422_%s.so' % s) for s in ('apply', 'putback')}
AVCAM_SHA_PREFIX = 'e1b0f84e8323005a'
PHYS = 0x60000000
GETTER, STOCK, TARGET = 0x63957624, bytes.fromhex('014b7b44'), bytes.fromhex('01207047')
G3C = 0x6433ccac
BLOCKS = [
    ('pipe1_flag_getter_ret1', GETTER, '014b7b44', '01207047'),
    ('avc_start_4k_24p_100m', 0x63e34209, '643301000507', '7a3302010406'),
    ('create_ch_4k_24p_100m', 0x63e38a94, '000101030507', '010201030406'),
]

spec = importlib.util.spec_from_file_location('open_gate_emulator', K2 / 'helper' / 'emu_m3og.py')
emu = importlib.util.module_from_spec(spec)
spec.loader.exec_module(emu)

sys.path.insert(0, str(HERE))
import run_pipe1_422  # noqa: E402  (checks the SHA-256 pins and sets m3og.STEPS)
m3og = run_pipe1_422.m3og


def find_avcam():
    for c in (os.environ.get('A7III_AVCAM', ''), str(emu.AVCAM)):
        if c and Path(c).is_file() and hashlib.sha256(Path(c).read_bytes()).hexdigest().startswith(AVCAM_SHA_PREFIX):
            return Path(c)
    return None


AVCAM = find_avcam()


class MemCamera(emu.Camera):
    """Model camera with write fault injection. plan maps the n-th /dev/mem write (0-based, counting every attempt) to
    'fail' (the write returns -EFAULT and changes nothing) or 'corrupt' (the write lands with its first byte flipped, so
    its read-back differs). after maps the n-th write to a callable run after it lands (a change by someone else)."""

    def __init__(self):
        img = AVCAM.read_bytes()
        self.mem = bytearray(emu.AV_PHYS - emu.MEM_BASE) + bytearray(img) + bytearray(emu.AV_END - emu.AV_PHYS - len(img))
        self.mem_base = emu.MEM_BASE
        self.files = {}
        self.dirs = {'/tmp_network': [], '/tmp/jiritsu': []}
        self.devmem = True
        self.created = {}
        self.writes = []
        self.fail_write_at = None
        self.plan, self.after, self.n = {}, {}, 0

    def wr(self, phys, data):
        k, self.n = self.n, self.n + 1
        what = self.plan.get(k)
        if what == 'fail':
            return False
        if what == 'corrupt':
            data = bytes([data[0] ^ 0xff]) + data[1:]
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
    data = b''.join(bytes(v) for v in cam.created.values())
    cam.created.clear()
    return data


def judged(data, step):
    """What the launcher concludes: (parsed facts, exit status)."""
    k2step = 'test2' if step == 'apply' else step
    facts = m3og.parse_result(data, k2step)
    return facts, m3og.final_status(k2step, {'k2': {'result': facts}})



@unittest.skipIf(AVCAM is None, 'ILCE-7M3 4.04 av-cam.bin not found (set A7III_AVCAM)')
class Pipe1422Emu(unittest.TestCase):
    def setUp(self):
        self.cam = MemCamera()
        self.stock = bytes(self.cam.mem)

    def state(self, cam=None):
        cam = cam or self.cam
        return [cam.va(va, len(st) // 2).hex() for _n, va, st, _t in BLOCKS]

    def test_model_holds_stock_and_g3c_zero(self):
        self.assertEqual(self.state(), [st for *_x, st, _t in BLOCKS])
        self.assertEqual(self.cam.va(G3C, 1), b'\x00')

    def test_apply_done_only_the_three_blocks_change(self):
        data = execute('apply', self.cam)
        text = data.decode()
        self.assertTrue(text.startswith('m3og m3pipe1_422 level test2 for ILCE-7M3 4.04\n'))
        self.assertIn('DONE: 0x00000010 bytes written in 0x00000003 blocks, each read back; final read-back OK, G+0x3c still 00', text)
        self.assertIn('VERDICT READY (pipe1 + avc422 applied)', text.split('after:')[1])
        self.assertEqual(self.state(), [t for *_x, t in BLOCKS])
        allowed = set()
        for _n, va, st, _t in BLOCKS:
            o = va - PHYS - emu.MEM_BASE
            allowed |= set(range(o, o + len(st) // 2))
        self.assertTrue({i for i, (a, b) in enumerate(zip(self.stock, self.cam.mem)) if a != b} <= allowed)
        facts, status = judged(data, 'apply')
        self.assertEqual((facts['header_ok'], facts['complete'], facts['outcome'], status), (True, True, 'DONE', 0))

    def test_apply_over_t1_completes_it(self):
        self.cam.set_va(GETTER, TARGET)              # T1 already applied
        data = execute('apply', self.cam)
        self.assertIn('VERDICT MIXED', data.decode().split('after:')[0])
        self.assertIn('bytes written in 0x00000002 blocks', data.decode())
        self.assertEqual(self.state(), [t for *_x, t in BLOCKS])
        self.assertEqual(judged(data, 'apply')[1], 0)

    def test_apply_twice_nothing_to_do(self):
        execute('apply', self.cam)
        n = self.cam.n
        data = execute('apply', self.cam)
        self.assertIn('NOTHING TO DO', data.decode())
        self.assertEqual(self.cam.n, n)
        self.assertEqual(judged(data, 'apply')[1], 0)

    def test_putback_restores_every_byte(self):
        execute('apply', self.cam)
        data = execute('putback', self.cam)
        self.assertIn('DONE: 0x00000010 bytes written in 0x00000003 blocks', data.decode())
        self.assertEqual(bytes(self.cam.mem), self.stock)
        self.assertEqual(judged(data, 'putback')[1], 0)

    def test_g3c_nonzero_refused_and_never_written(self):
        self.cam.set_va(G3C, b'\x01')
        data = execute('apply', self.cam)
        self.assertIn('NOT DONE: G+0x3c is not 00', data.decode())
        self.assertEqual(self.cam.n, 0)
        self.assertEqual(judged(data, 'apply')[1], 1)

    def test_failures_roll_back_to_stock(self):
        for k in (0, 1, 2):
            for what in ('fail', 'corrupt'):
                cam = MemCamera()
                cam.plan = {k: what}
                data = execute('apply', cam)
                self.assertIn('NOT DONE: write or read-back failed; every change undone and read back', data.decode(), (k, what))
                self.assertEqual(bytes(cam.mem), self.stock, (k, what))
                self.assertEqual(judged(data, 'apply')[1], 1)

    def test_undo_fail_is_undo_incomplete(self):
        self.cam.plan = {2: 'fail', 3: 'fail'}       # third write fails; the undo of block 0 fails
        data = execute('apply', self.cam)
        self.assertIn('!! UNDO INCOMPLETE', data.decode())
        self.assertEqual(judged(data, 'apply')[0]['outcome'], 'UNDO INCOMPLETE')

    def test_final_check_catches_g3c_change(self):
        self.cam.after = {2: lambda cam: cam.set_va(G3C, b'\x01')}
        data = execute('apply', self.cam)
        self.assertIn('!! final read-back: G+0x3c is not 00', data.decode())
        self.assertEqual(self.state(), [st for *_x, st, _t in BLOCKS])
        self.assertEqual(self.cam.n, 6)              # 3 writes + 3 undos; G+0x3c never written
        self.assertEqual(judged(data, 'apply')[1], 1)

    def test_liro_mismatch_refused(self):
        self.cam.set_va(0x635c6000 + 8, b'\x05')
        for step in LIB:
            self.assertEqual(judged(execute(step, self.cam), step)[1], 1)
        self.assertEqual(self.cam.n, 0)


if __name__ == '__main__':
    unittest.main()
