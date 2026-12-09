"""PFR fields of the c16 FE stripe records, scaled for the H-resized stripes (2026-12-09).

CamCore dumps A/B/C (HD_60P_OVERSAMPLE_ROUTES_2026-12-08.md, 2026-12-09) show CamSigMov copying each record's
+0xd4 (PFR out w,h), +0xd8 (PFR x start, R only) and +0xdc (PFR w,h with margin) one-for-one (0x637765d4 copies the
record halfwords without arithmetic). AIF5 (W2) is armed with +0xd4's width: size[320] in every run so far. Run 14
narrows the stripes to 1344/1336 but left these at the 2080-px-stripe values.
New values = stock x 2488/3840 (the H resize), rounded to multiples of 8 (AIF alignment, 0x639d9268 mask 7):
  out 320 -> 208, margin 360 -> 232, R x start 280 -> 184 (R end 184 + 232 = 416 ~ 2488 / 6). Heights stay 360.
"""
import struct


def _h(*v):
    return struct.pack("<%dH" % len(v), *v).hex()


PFR_BLOCKS = [
    {"va": "0x63e0f7ec", "stock": _h(320, 360, 0, 0, 360, 360),   "new": _h(208, 360, 0, 0, 232, 360)},    # L +0xd4..+0xdf
    {"va": "0x63e1026c", "stock": _h(320, 360, 280, 0, 360, 360), "new": _h(208, 360, 184, 0, 232, 360)},  # R +0xd4..+0xdf
]
