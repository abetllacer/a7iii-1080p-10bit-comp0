#!/usr/bin/env python3
"""Offline check for T3 (needs av-cam.bin 4.04; set AVCAM_BIN or use the research default):
1. the T1 checks (getter stock bytes, patched disassembly, single caller, pipelines 2..5 -> 1), via ../hd_pipe1_ram_test;
2. the 4K 24p 100M encoder-row stock bytes match the firmware;
3. the row blocks in m3pipe1_422.c are byte-identical to 4k_avc422_test (verified on camera);
4. no forbidden address (G+0x3c, 0x635d6106, 0x63957d66, 0x63957fe2) is a block."""
import os, re, subprocess, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "inputfmt_trace"))
if "AVCAM_BIN" in os.environ:
    import avdis; avdis.data = open(os.environ["AVCAM_BIN"], "rb").read()
from avdis import data, BASE

ok = True
r = subprocess.run([sys.executable, str(HERE.parent / "hd_pipe1_ram_test" / "verify_patch.py")], capture_output=True, text=True)
print("1. T1 checks:", "PASS" if "VERIFY PASS" in r.stdout else "FAIL\n" + r.stdout + r.stderr); ok &= "VERIFY PASS" in r.stdout

def blocks(src):
    arrays = {m.group(1): bytes(int(x, 16) for x in re.findall(r"0x([0-9a-f]{2})", m.group(2)))
              for m in re.finditer(r"static const u8 (\w+)\[\d+\]\s*=\s*\{([^}]*)\}", src)}
    return {m.group(1): (int(m.group(2), 16), arrays[m.group(3)], arrays[m.group(4)])
            for m in re.finditer(r'\{"(\w+)",\s*0x([0-9a-f]+)u,\s*\d+,\s*(\w+),\s*(\w+)\}', src)}

mine = blocks((HERE / "m3pipe1_422.c").read_text())
ref = blocks((HERE.parent / "4k_avc422_test" / "m3k4_avc422.c").read_text())
for name in ("avc_start_4k_24p_100m", "create_ch_4k_24p_100m"):
    va, st, tg = mine[name]
    cur = data[va - BASE:va - BASE + len(st)]
    same = ref.get(name) == (va, st, tg)
    print(f"2/3. {name} {va:#x} file={cur.hex()} stock={st.hex()} target={tg.hex()} "
          f"{'OK' if cur == st else 'STOCK MISMATCH'}, {'same as 4k_avc422_test' if same else 'DIFFERS from 4k_avc422_test'}")
    ok &= cur == st and same
forbidden = {0x6433ccac, 0x635d6106, 0x63957d66, 0x63957fe2}
hit = [n for n, (va, st, _t) in mine.items() if any(va <= f < va + len(st) for f in forbidden)]
print("4. blocks:", sorted(mine), "forbidden hit:", hit or "none"); ok &= not hit and len(mine) == 3
print("VERIFY", "PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)
