#!/usr/bin/env python3
"""Tiny Thumb disassembler helper for ILCE-7M3 4.04 av-cam.bin.
Usage: dis.py <va_hex> [len_hex]  |  dis.py --refs <target_va_hex> [--lo va] [--hi va]
"""
import struct
import sys
from capstone import Cs, CS_ARCH_ARM, CS_MODE_THUMB

AVCAM = __import__("os").environ.get("AVCAM_BIN", "av-cam.bin")
BASE = 0x635C6000
DATA = open(AVCAM, "rb").read()
md = Cs(CS_ARCH_ARM, CS_MODE_THUMB)
md.detail = False


def lit(addr):
    off = addr - BASE
    if 0 <= off < len(DATA) - 4:
        return struct.unpack_from("<I", DATA, off)[0]
    return None


def dis(va, n):
    off = va - BASE
    for i in md.disasm(DATA[off:off + n], va):
        extra = ""
        if i.mnemonic.startswith("ldr") and "[pc" in i.op_str:
            try:
                imm = int(i.op_str.split("#")[-1].rstrip("]"), 16)
                tgt = ((i.address + 4) & ~3) + imm
                v = lit(tgt)
                extra = f"   ; [0x{tgt:08x}] = 0x{v:08x}" if v is not None else ""
            except ValueError:
                pass
        print(f"0x{i.address:08x}: {i.mnemonic:8s} {i.op_str}{extra}")


def find_bl(target, lo=BASE, hi=BASE + len(DATA)):
    """Find Thumb-2 BL/BLX call sites to target (scan every halfword)."""
    hits = []
    for off in range(lo - BASE, min(hi - BASE, len(DATA) - 4), 2):
        h1, h2 = struct.unpack_from("<HH", DATA, off)
        if (h1 & 0xF800) != 0xF000 or (h2 & 0xD000) not in (0xD000, 0xC000):
            continue
        s = (h1 >> 10) & 1
        j1 = (h2 >> 13) & 1
        j2 = (h2 >> 11) & 1
        i1 = 1 - (j1 ^ s)
        i2 = 1 - (j2 ^ s)
        imm = (s << 24) | (i1 << 23) | (i2 << 22) | ((h1 & 0x3FF) << 12) | ((h2 & 0x7FF) << 1)
        if s:
            imm -= 1 << 25
        pc = BASE + off + 4
        dest = pc + imm
        if (h2 & 0xD000) == 0xC000:
            dest &= ~3
        if dest == target:
            hits.append(BASE + off)
    return hits


if __name__ == "__main__":
    if sys.argv[1] == "--refs":
        t = int(sys.argv[2], 16)
        for h in find_bl(t):
            print(f"call @ 0x{h:08x}")
    else:
        va = int(sys.argv[1], 16)
        n = int(sys.argv[2], 16) if len(sys.argv) > 2 else 0x100
        dis(va, n)
