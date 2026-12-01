#!/usr/bin/env python3
"""Thumb disassembler for av-cam.bin (VA base 0x635c6000). Usage: dis.py VA [count] [--arm]"""
import sys, struct, capstone
import os
AV = os.environ.get("AVCAM_BIN", "av-cam.bin")  # av-cam.bin from ILCE-7M3 4.04 (VA base 0x635c6000)
BASE = 0x635c6000
data = open(AV, "rb").read()
def rd32(va): return struct.unpack_from("<I", data, va - BASE)[0]
def dis(va, n=60, arm=False):
    md = capstone.Cs(capstone.CS_ARCH_ARM, capstone.CS_MODE_ARM if arm else capstone.CS_MODE_THUMB)
    md.detail = False
    off = va - BASE; out = []
    for i in md.disasm(data[off:off + n * 4], va):
        s = f"{i.address:08x}: {i.bytes.hex():<10} {i.mnemonic:<8} {i.op_str}"
        if "[pc," in i.op_str and i.mnemonic.startswith("ldr"):
            try:
                imm = int(i.op_str.split("#")[-1].rstrip("]"), 0)
                lit = ((i.address + 4) & ~3) + imm
                s += f"   ; ={rd32(lit):#x}"
            except Exception: pass
        out.append(s)
        if len(out) >= n: break
    return out
if __name__ == "__main__":
    va = int(sys.argv[1], 0); n = int(sys.argv[2]) if len(sys.argv) > 2 else 60
    print("\n".join(dis(va, n, "--arm" in sys.argv)))
