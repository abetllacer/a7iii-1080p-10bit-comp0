#!/usr/bin/env python3
"""Offline ARM emulation only. Does not connect to or communicate with a camera."""
import hashlib
import importlib.util
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
WORK = ROOT.parent
HELPER = ROOT / 'windows/tools/camera_tests/K2_open_gate/helper'
FIRMWARE = Path(__import__("os").environ.get("AVCAM_BIN", "av-cam.bin"))
LIB = HERE / 'libJit_camcore_dump.so'
CAMCORE_VA, CAMCORE_LEN = 0x640c92c8, 0x1400
SHA = 'e1b0f84e8323005a34b43de6dd0083fca712d2c654f0d9716512e0a54631bbe7'
TABLE_OFFSET = 0x86e054
TABLE_LEN = 148 * 100 + 4
spec = importlib.util.spec_from_file_location('open_gate_emulator', HELPER / 'emu_m3og.py')
emu = importlib.util.module_from_spec(spec)
spec.loader.exec_module(emu)

class ModelCamera(emu.Camera):
    def __init__(self, image, devmem=True):
        self.mem = bytearray(emu.AV_PHYS - emu.MEM_BASE) + bytearray(image)
        self.mem.extend(bytearray(emu.AV_END - emu.MEM_BASE - len(self.mem)))
        self.mem_base = emu.MEM_BASE
        self.files = {'/proc/cmdline': b'test\n', '/proc/version': b'test\n'}
        self.dirs = {'/tmp_network': [], '/tmp/jiritsu': [], '/sys/module/liro/parameters': [], '/sys/module/dmm/parameters': []}
        self.devmem = devmem
        self.created = {}
        self.fail_write_at = None
        self.writes = []

def execute(cam):
    before = hashlib.sha256(cam.mem).digest()
    run = emu.Run(LIB, cam).go()
    assert run.bad is None, run.bad
    assert before == hashlib.sha256(cam.mem).digest(), 'emulated camera memory changed'
    assert not cam.writes and all(n != 181 for n, _ in run.calls), 'pwrite attempted'
    return b''.join(bytes(v) for v in cam.created.values()).decode('utf-8', 'replace')

from compare_dump import extract_table, compare

class TestReadOnlyHelper(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.image = FIRMWARE.read_bytes()
        if hashlib.sha256(cls.image).hexdigest() != SHA:
            raise RuntimeError('wrong firmware image')

    def test_binary_audit(self):
        a = emu.audit(LIB)
        self.assertFalse(a['needed'] or a['undefined'] or a['fp_simd'])
        self.assertNotIn(181, a['r7_immediates'])
        self.assertLessEqual(LIB.stat().st_size, 65520)

    def test_stock_table_is_read_exactly(self):
        result = execute(ModelCamera(self.image))
        self.assertEqual(extract_table(result), self.image[TABLE_OFFSET:TABLE_OFFSET + TABLE_LEN])
        self.assertEqual(compare(result, self.image)['differences'], [])
        self.assertIn('== mem yc_mem_handles va 0x6435664c', result)
        self.assertIn('== mem yc_mcavc_data va 0x64356e58', result)
        self.assertIn('== mem yc_mode_table va 0x6433a2ec', result)
        with self.assertRaises(ValueError):
            compare(result[:result.index('== mem tenbit_avc_profiles') + 100], self.image)
        with self.assertRaises(ValueError):
            compare(result, self.image[:-1])

    def test_runtime_table_change_is_observed_not_rewritten(self):
        cam = ModelCamera(self.image)
        offset = emu.AV_PHYS - emu.MEM_BASE + TABLE_OFFSET + 13 * 100 + 0x25
        cam.mem[offset] ^= 1
        table = extract_table(execute(cam))
        self.assertEqual(table[13 * 100 + 0x25], self.image[TABLE_OFFSET + 13 * 100 + 0x25] ^ 1)

    def camcore(self, result):
        marker = '== mem camcore_obj va 0x%08x phys 0x%08x len 0x%08x\n' % (CAMCORE_VA, CAMCORE_VA - 0x60000000, CAMCORE_LEN)
        self.assertEqual(result.count(marker), 1, 'camcore_obj range missing or repeated')
        start = result.index(marker) + len(marker)
        raw = bytearray()
        for line in result[start:result.index('== end\n', start)].splitlines():
            a, h = line.split(' ')
            self.assertEqual(int(a, 16), CAMCORE_VA + len(raw), 'non-contiguous dump')
            raw.extend(bytes.fromhex(h))
        self.assertEqual(len(raw), CAMCORE_LEN)
        return bytes(raw)

    def test_camcore_object_is_read_exactly_and_not_written(self):
        cam = ModelCamera(self.image)
        base = CAMCORE_VA - 0x60000000 - emu.MEM_BASE
        pattern = bytes((i * 37 + 11) & 0xff for i in range(CAMCORE_LEN))   # stand-in for the live object
        cam.mem[base:base + CAMCORE_LEN] = pattern
        self.assertEqual(self.camcore(execute(cam)), pattern)              # execute() also asserts memory unchanged

    def test_camcore_not_read_on_identity_mismatch(self):
        cam = ModelCamera(self.image)
        cam.mem[0x637b0000 - 0x60000000 - emu.MEM_BASE] ^= 1
        self.assertNotIn('== mem camcore_obj', execute(cam))

    def test_bad_header_refuses_table(self):
        cam = ModelCamera(self.image)
        cam.mem[emu.AV_PHYS - emu.MEM_BASE] ^= 1
        self.assertNotIn('== mem tenbit_avc_profiles', execute(cam))

    def test_bad_code_identity_refuses_table(self):
        cam = ModelCamera(self.image)
        cam.mem[0x637b0000 - 0x60000000 - emu.MEM_BASE] ^= 1
        result = execute(cam)
        self.assertIn('tenbit_avc_profiles NOT READ', result)
        self.assertNotIn('== mem tenbit_avc_profiles', result)

    def test_unavailable_devmem_refuses_table(self):
        result = execute(ModelCamera(self.image, devmem=False))
        self.assertIn('VERDICT NOT READY (no /dev/mem)', result)
        self.assertNotIn('== mem tenbit_avc_profiles', result)

    def test_compiler_rejects_write_level(self):
        venv_py = ROOT / 'research/tools/re_venv/bin/python'
        python = str(venv_py) if venv_py.is_file() else sys.executable
        with tempfile.TemporaryDirectory() as directory:
            p = subprocess.run([str(python), '-m', 'ziglang', 'cc', '-target', 'arm-linux-gnueabi', '-DLEVEL=21', '-c', '-I', str(HELPER), str(HERE / 'm3og_camcore_dump.c'), '-o', str(Path(directory) / 'bad.o')], capture_output=True, text=True)
        self.assertNotEqual(p.returncode, 0)
        self.assertIn('must be built read-only', p.stderr)

if __name__ == '__main__':
    unittest.main(verbosity=2)
