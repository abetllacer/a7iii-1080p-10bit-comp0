#!/usr/bin/env python3
"""Offline ARM emulation only. Does not connect to or communicate with a camera."""
import hashlib
import importlib.util
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import struct
from unicorn import UC_PROT_READ

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
WORK = ROOT.parent
HELPER = ROOT / 'windows/tools/camera_tests/K2_open_gate/helper'
FIRMWARE = Path(__import__("os").environ.get("AVCAM_BIN", "av-cam.bin"))
LIB = HERE / 'libJit_isp_reg_dump.so'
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
        self.mmaps, self.unmaps, self.mmap_error = [], [], 0
        self.isp = {}

ISP_PAGES = (0xf3000000, 0xf3002000, 0xf3100000)
ISP_REGS = [(0xf3000000, o) for o in (0xc04, 0xc10, 0xc30, 0xc34, 0xc68, 0xc6c, 0xce0)] + \
           [(0xf3100000, o) for o in (0xc04, 0xc10, 0xc30, 0xc34, 0xc68, 0xc6c, 0xce0)] + \
           [(0xf3002000, o) for o in (0x400, 0x40c, 0x420, 0x424, 0x480, 0x48c, 0x4a0, 0x4a4)]


class IspRun(emu.Run):
    """emu.Run plus mmap2/munmap of /dev/mem: ISP pages are mapped READ-ONLY, so any store fails the run."""
    def sys(self, n, a):
        cam = self.cam
        if n == 192:                                                  # mmap2(addr, len, prot, flags, fd, pgoff)
            f = self.fds.get(a[4])
            assert f and f[0] == 'mem', 'mmap2 not on /dev/mem'
            assert (a[0], a[1], a[2], a[3]) == (0, 0x1000, 1, 1), 'mmap2 must be one read-only shared page'
            phys = a[5] << 12
            cam.mmaps.append(phys)
            if cam.mmap_error:
                return -cam.mmap_error
            assert phys in ISP_PAGES, 'maps an unexpected page %x' % phys
            va = 0x40000000 + 0x1000 * len(cam.mmaps)
            page = bytearray(0x1000)
            for (base, off), v in cam.isp.items():
                if base == phys:
                    page[off:off + 4] = struct.pack('<I', v)
            self.uc.mem_map(va, 0x1000, UC_PROT_READ)
            self.uc.mem_write(va, bytes(page))
            return va
        if n == 91:                                                   # munmap
            cam.unmaps.append(a[0])
            self.uc.mem_unmap(a[0], a[1])
            return 0
        return super().sys(n, a)


def execute(cam):
    before = hashlib.sha256(cam.mem).digest()
    run = IspRun(LIB, cam).go()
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

    def gate(self, cam):
        cc = 0x640c92c8 - 0x60000000 - emu.MEM_BASE
        for off, v in ((0x7b4, 0x646b9538), (0x7b8, 0xf3000000), (0x7d4, 5), (0x3d0, 0x646b96a8), (0x3d4, 0xf3000000),
                       (0xc30, 0x646b96a8), (0xc34, 0xf3100000)):
            cam.mem[cc + off:cc + off + 4] = struct.pack('<I', v)

    def isp_lines(self, result):
        out = {}
        for p in (1, 2):
            start = result.index('== isp pass %d\n' % p) + len('== isp pass %d\n' % p)
            out[p] = [tuple(int(x, 16) for x in l.split(' ')) for l in result[start:result.index('== end\n', start)].splitlines()]
        return out

    def test_isp_regs_read_exactly_read_only(self):
        cam = ModelCamera(self.image)
        self.gate(cam)
        cam.isp = {r: 0x1000 * i + 0x5a for i, r in enumerate(ISP_REGS)}
        result = execute(cam)                                   # pages are read-only in Unicorn: a store would fail
        want = [(b + o, cam.isp[(b, o)]) for b, o in ISP_REGS]
        got = self.isp_lines(result)
        self.assertEqual(got[1], want)
        self.assertEqual(got[2], want)
        self.assertEqual(sorted(cam.mmaps), sorted(ISP_PAGES))
        self.assertEqual(len(cam.unmaps), 3)

    def test_isp_regs_gate_refuses_without_live_bases(self):
        cam = ModelCamera(self.image)
        result = execute(cam)
        self.assertIn('isp_regs NOT READ: live CamCore objects', result)
        self.assertEqual(cam.mmaps, [])
        cam = ModelCamera(self.image)
        self.gate(cam)
        cc = 0x640c92c8 - 0x60000000 - emu.MEM_BASE
        cam.mem[cc + 0xc34:cc + 0xc38] = struct.pack('<I', 0xf3200000)   # wrong bank-1 base
        self.assertIn('isp_regs NOT READ', execute(cam))
        self.assertEqual(cam.mmaps, [])

    def test_isp_regs_mmap_failure_reads_nothing(self):
        cam = ModelCamera(self.image)
        self.gate(cam)
        cam.mmap_error = 1                                        # EPERM
        result = execute(cam)
        self.assertIn('isp_regs mmap failed for 0xf3000000 errno 1', result)
        self.assertNotIn('== isp pass', result)
        self.assertEqual(cam.unmaps, [])

    def test_isp_regs_not_read_on_identity_mismatch(self):
        cam = ModelCamera(self.image)
        self.gate(cam)
        cam.mem[0x637b0000 - 0x60000000 - emu.MEM_BASE] ^= 1
        execute(cam)
        self.assertEqual(cam.mmaps, [])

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
            p = subprocess.run([str(python), '-m', 'ziglang', 'cc', '-target', 'arm-linux-gnueabi', '-DLEVEL=21', '-c', '-I', str(HELPER), str(HERE / 'm3og_isp_reg_dump.c'), '-o', str(Path(directory) / 'bad.o')], capture_output=True, text=True)
        self.assertNotEqual(p.returncode, 0)
        self.assertIn('must be built read-only', p.stderr)

if __name__ == '__main__':
    unittest.main(verbosity=2)
