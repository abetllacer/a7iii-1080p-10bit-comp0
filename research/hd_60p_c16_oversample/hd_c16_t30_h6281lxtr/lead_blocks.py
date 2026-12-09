"""Post-resize stripe lead-in, copied from stock 6K->4K (2026-12-09; HD_60P_OVERSAMPLE_ROUTES_2026-12-08.md).

6K L record 0x63e0d798: +0x50 = 2016 / m8 / 1968 (before the lead-in); +0x6c = +0x94 = 2020, x 4, 2016, m 12, 1968.
6K R record 0x63e12b98: +0x6c = +0x94 = 2020, x 0, 2016, m 40, 1968 (+4 at the trailing end).
Runs 14/17 keep +0x6c = +0x94 = 1384, x 0, m 12 (L) although the x = -4 group feeds the resizer 4 px earlier.
VARIANT "L": L +0x6c/+0x94 total 1388, +0x70/+0x98 x 4, +0x78/+0xa0 margin 16.
VARIANT "LR": the same + R +0x6c/+0x94 total 1388 (x 0, margin 36 unchanged).
"""
import struct
from pathlib import Path

VARIANT = "LR"
REC = {"L": 0x63e0f718, "R": 0x63e10198}
FW = Path(__import__("os").environ.get("AVCAM_BIN", "av-cam.bin"))
BASE = 0x635C6000


def fields():
    f = {("L", 0x6c): 1388, ("L", 0x94): 1388, ("L", 0x70): 4, ("L", 0x98): 4, ("L", 0x78): 16, ("L", 0xa0): 16}
    if VARIANT == "LR":
        f.update({("R", 0x6c): 1388, ("R", 0x94): 1388})
    return {REC[s] + o: v for (s, o), v in f.items()}


def apply(blocks):
    """Return blocks with the lead-in fields set: edit a block that already covers the field, else add a 2-byte block."""
    img = FW.read_bytes()
    out = [dict(b) for b in blocks]
    for va, v in sorted(fields().items()):
        for b in out:
            b0 = int(b["va"], 16)
            n = len(b["new"]) // 2
            if b0 <= va and va + 2 <= b0 + n:
                raw = bytearray.fromhex(b["new"])
                raw[va - b0:va - b0 + 2] = struct.pack("<H", v)
                b["new"] = raw.hex()
                break
        else:
            stock = img[va - BASE:va - BASE + 2].hex()
            out.append({"va": "0x%08x" % va, "stock": stock, "new": struct.pack("<H", v).hex()})
    return sorted(out, key=lambda b: int(b["va"], 16))
