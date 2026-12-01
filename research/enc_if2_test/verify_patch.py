#!/usr/bin/env python3
"""Offline check (needs AVCAM_BIN=/path/to/av-cam.bin from ILCE-7M3 4.04): stock bytes match av-cam.bin 4.04, and the patched sfmc_enc_codec_video
stores compress=3 at [r4,#0x18], depth=1 at [r4,#0x14], chroma=0 at [r4,#0x1c] -> InputFormat 2."""
import sys
sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[1] / "tools" / "inputfmt_trace"))
import capstone
from avdis import data, BASE
PATCH = {0x63689904: (bytes.fromhex("91f82f30"), bytes.fromhex("0323 00bf".replace(" ", ""))),
         0x63689918: (bytes.fromhex("91f83630"), bytes.fromhex("0123 00bf".replace(" ", "")))}
img = bytearray(data)
ok = True
for va, (stock, tgt) in PATCH.items():
    cur = bytes(img[va - BASE:va - BASE + 4])
    print(f"{va:#x} file={cur.hex()} stock={stock.hex()} {'OK' if cur == stock else 'MISMATCH'}")
    ok &= cur == stock
    img[va - BASE:va - BASE + 4] = tgt
md = capstone.Cs(capstone.CS_ARCH_ARM, capstone.CS_MODE_THUMB)
lo, hi = 0x636898fc, 0x63689926
code = bytes(img[lo - BASE:hi - BASE])
# tiny symbolic run of the straight-line region with r1 = unknown pin (loads would be unknown)
r3 = None; stores = {}; skip_to = None
insns = list(md.disasm(code, lo))
for i in insns:
    print(f"  {i.address:#x}: {i.mnemonic} {i.op_str}")
pc = 0x63689904
by = {i.address: i for i in insns}
while pc < hi:
    i = by[pc]; m, o = i.mnemonic, i.op_str; nxt = pc + i.size
    if m == "movs" and o.startswith("r3, #"): r3 = int(o.split("#")[1], 0)
    elif m.startswith("ldr"): r3 = "UNKNOWN(" + o + ")"
    elif m == "cmp": flag = (r3 == int(o.split("#")[1], 0))
    elif m == "beq" and flag: nxt = int(o.lstrip("#"), 16)
    elif m == "it": pass
    elif m == "movne":
        if not flag: r3 = int(o.split("#")[1], 0)
    elif m == "cbz" and r3 == 0: nxt = int(o.split("#")[1], 16)
    elif m == "str": stores[o.split("#")[1].rstrip("]")] = r3
    pc = nxt
print("stores:", stores)
comp, depth, chroma = stores.get("0x18"), stores.get("0x14"), stores.get("0x1c")
fmt = (4 + depth if chroma == 1 else 6) if comp == 0 else {1: 3, 2: depth, 3: 2 if depth == 1 else "ERR"}.get(comp)
print(f"compress={comp} depth={depth} chroma={chroma} -> InputFormat {fmt}")
ok &= (comp, depth, chroma, fmt) == (3, 1, 0, 2)
print("VERIFY", "PASS" if ok else "FAIL")
sys.exit(0 if ok else 1)
