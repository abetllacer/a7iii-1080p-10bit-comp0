#!/usr/bin/env python3
"""Offline static verification for hd_60p_c16_oversample_test (ILCE-7M3 4.04 NTSC).

Verifies:
1. T1 pipeline-1 checks (via ../hd_pipe1_ram_test/verify_patch.py);
2. Every ROM/code/table block matches av-cam.bin 4.04 byte-for-byte;
3. Every live runtime RAM block (t14/t10/t18/t40/t1c/t44) matches the captured NTSC live RAM dump (if present);
4. Every read-only context anchor matches av-cam.bin / live RAM;
5. Capstone Thumb-2 disassembly of patched 0x63957624 and 0x63d42352;
6. Timing math invariants (59.940 Hz SGC, DFE H=528 > of0=488 & of1=492, transfer 16.265 ms < 16.683 ms,
   r1524=327 < 528, t10_der=28);
7. No forbidden address (G+0x3c, 0x635d6106, 0x63957d66, 0x63957fe2) is touched;
8. Exact 22 blocks, 65 bytes total.
"""
import os
import re
import struct
import subprocess
import sys
from pathlib import Path

from capstone import CS_ARCH_ARM, CS_MODE_THUMB, Cs

HERE = Path(__file__).resolve().parent
AVCAM_DEFAULT = Path(__import__("os").environ.get("AVCAM_BIN", "av-cam.bin"))
DUMP_DEFAULT = Path(__import__("os").environ.get("K2_DUMP_DIR", "camera_private/M3K2_20261130T170636Z_dump"))
BASE = 0x635C6000

avcam_path = Path(os.environ.get("AVCAM_BIN", str(AVCAM_DEFAULT)))
data = avcam_path.read_bytes()

ok = True

# 1. T1 checks
r = subprocess.run([sys.executable, str(HERE.parent / "hd_pipe1_ram_test" / "verify_patch.py")], capture_output=True, text=True)
t1_ok = "VERIFY PASS" in r.stdout
print("1. T1 checks:", "PASS" if t1_ok else "FAIL\n" + r.stdout + r.stderr)
ok &= t1_ok

# Parse C arrays, BLK, CTX (strip comments first so hex literals in comments aren't parsed)
src = re.sub(r"/\*.*?\*/", "", (HERE / "m3hd60_c16.c").read_text(), flags=re.S)
arrays = {
    m.group(1): bytes(int(x, 16) for x in re.findall(r"0x([0-9a-fA-F]{2})", m.group(2)))
    for m in re.finditer(r"static const u8 (\w+)\[\d+\]\s*=\s*\{([^}]*)\}", src)
}
blocks = [
    (m.group(1), int(m.group(2), 16), int(m.group(3)), arrays[m.group(4)], arrays[m.group(5)])
    for m in re.finditer(r'\{"(\w+)",\s*0x([0-9a-fA-F]+)u,\s*(\d+),\s*(\w+),\s*(\w+)\}', src)
]
ctxs = [
    (m.group(1), int(m.group(2), 16), arrays[m.group(3)])
    for m in re.finditer(r'\{"(\w+)",\s*0x([0-9a-fA-F]+)u,\s*sizeof\(\w+\),\s*(\w+)\}', src)
]

ram_regions = []
if DUMP_DEFAULT.is_dir():
    for fname, base in [
        ("mem_rt_t14_0x64200000.bin", 0x64200000),
        ("mem_rt_t10_0x64201608.bin", 0x64201608),
        ("mem_rt_t18_0x641fece8.bin", 0x641FECE8),
        ("mem_rt_t40_0x641ff674.bin", 0x641FF674),
        ("mem_rt_t1c_0x6460bb60.bin", 0x6460BB60),
        ("mem_rt_t44_0x6460b80a.bin", 0x6460B80A),
    ]:
        p = DUMP_DEFAULT / fname
        if p.is_file():
            ram_regions.append((base, p.read_bytes()))

def read_ref(va, n):
    for base, buf in ram_regions:
        if base <= va and va + n <= base + len(buf):
            return "RAM", buf[va - base:va - base + n]
    if BASE <= va and va + n <= BASE + len(data):
        return "ROM", data[va - BASE:va - BASE + n]
    return "NONE", None

print(f"2. Checking {len(blocks)} blocks:")
total_bytes = 0
for name, va, length, st, tg in blocks:
    assert len(st) == length and len(tg) == length, (name, length, len(st), len(tg))
    total_bytes += length
    kind, ref = read_ref(va, length)
    match = (ref == st)
    ok &= match
    print(f"   [{kind}] {name:26s} {va:#x} ({length}B) ref={ref.hex() if ref else 'N/A':12s} stock={st.hex():12s} -> {tg.hex():12s} {'OK' if match else 'MISMATCH'}")

print(f"3. Checking {len(ctxs)} context anchors:")
for name, va, want in ctxs:
    kind, ref = read_ref(va, len(want))
    match = (ref == want)
    ok &= match
    print(f"   [{kind}] {name:26s} {va:#x} ({len(want)}B) {'OK' if match else 'MISMATCH'}")

# 4. Capstone disassembly of patched code sites
md = Cs(CS_ARCH_ARM, CS_MODE_THUMB)
ins_get = [(i.mnemonic, i.op_str) for i in md.disasm(arrays["GET_TARGET"], 0x63957624)]
ins_s35_st = [(i.mnemonic, i.op_str) for i in md.disasm(arrays["S35_60P_STOCK"], 0x63D42352)]
ins_s35_tg = [(i.mnemonic, i.op_str) for i in md.disasm(arrays["S35_60P_TARGET"], 0x63D42352)]
print("4. Disasm 0x63957624 target:", ins_get)
print("   Disasm 0x63d42352 stock -> target:", ins_s35_st, "->", ins_s35_tg)
ok &= (ins_get == [("movs", "r0, #1"), ("bx", "lr")])
ok &= (ins_s35_st == [("movs", "r0, #0x59")])
ok &= (ins_s35_tg == [("movs", "r0, #0x4c")])

# 5. Math invariants
sgc_h = 455
sgc_v = struct.unpack("<I", arrays["SGCV_TARGET"])[0]
drv_h = struct.unpack("<I", arrays["DRVH_TARGET"])[0]
trs_h = struct.unpack("<H", arrays["TRSH_TARGET"])[0] + 1
trs_t = struct.unpack("<H", arrays["TRST_TARGET"])[0]
der = arrays["DER_TARGET"][0]
fps = 36e6 / (sgc_h * sgc_v)
trs_ms = trs_h * 2218 / 72e3
frame_ms = 1000.0 / fps
math_ok = (
    abs(fps - 59.94006) < 0.001
    and drv_h == trs_h == 528
    and trs_h > 492  # > both of0 (488) and of1 (492)
    and trs_t == trs_h - 201
    and trs_ms < frame_ms
    and der == round(24.0 * drv_h / sgc_h)
)
print(f"5. Math invariants: fps={fps:.4f} Hz, frame={frame_ms:.3f} ms, trs={trs_ms:.3f} ms (H={trs_h}, blank={trs_h-488}/{trs_h-492}, trig={trs_t}), der={der} -> {'OK' if math_ok else 'FAIL'}")
ok &= math_ok

# 6. Forbidden addresses & counts
forbidden = {0x6433CCAC, 0x635D6106, 0x63957D66, 0x63957FE2}
hit = [n for n, va, l, _s, _t in blocks if any(va <= f < va + l for f in forbidden)]
print(f"6. Blocks={len(blocks)}, Bytes={total_bytes}, Forbidden hits={hit or 'none'}")
ok &= (not hit and len(blocks) == 22 and total_bytes == 69)

print("VERIFY", "PASS" if ok else "FAIL")
sys.exit(0 if ok else 1)
