#!/usr/bin/env python3
"""R1f generator: c16 (APS-C 4K, mode 0x4c) FE stripe records with a 6K-style FE pre-scale.

Offline only. Reads av-cam.bin (4.04), writes nothing to any camera.

Builds new versions of the two c16 dual-stripe FE records
  L = 0x63e0f718 (sub 0x0a), R = 0x63e10198 (sub 0x19), 0x540 bytes each,
using rules learned from the stock resized records (6K 0x1f, 5K 0x13):

  ratio      +0x20c (H), +0x20e (V), 4.12 fixed point (4096 = 1.0)
  out size   +0x050 = floor8(in_w * 4096 / rH), +0x052 = floor4(in_h * 4096 / rV)
             (in = +0x028/+0x02a; holds exactly for 6K and 5K)
  post-resize size fields   v_new = v_stock + (out_new - out_stock)       (H or V)
  half post-resize fields   v_new = v_stock + (out_new - out_stock) / 2
  right-stripe output x     +0x0ee/+0x0f0/+0x354 = round(1736 / rH), +0x3b4 = that / 2
  resizer mode fields       copied from the 6K record of the same side
  +0x258                    1.5 * +0x03c (resized) instead of 3 * (unresized)

Field classes come from the 6K records (in and out differ by ~1000 px there, so the
split is unambiguous). Everything else (sensor / DFE input side) is left stock.

Usage: r1f_fe_gen.py [--ratio 8131] [--json out.json]
"""
import argparse
import json
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "tools"))
import disasm as D  # noqa: E402

B, DATA = D.BASE, D.DATA
REC = 0x540
C16 = {"L": 0x63e0f718, "R": 0x63e10198}
K6 = {"L": 0x63e0d798, "R": 0x63e12b98}
K5 = {"L": 0x63e10c18, "R": 0x63e0ad98}
IN_W, IN_H, OUT_W, OUT_H = 0x028, 0x02a, 0x050, 0x052
RATIO_H, RATIO_V = 0x20c, 0x20e
# resizer-mode fields: identical in 6K and 5K, different from every unresized record
MODE_COPY = [0x23e, 0x240, 0x244, 0x246, 0x24a, 0x24c, 0x25c, 0x268, 0x2ce, 0x2d2]
X_OFF_R = [0x0ee, 0x0f0, 0x354]       # right-stripe output x (c16: 1736)
X_OFF_R_HALF = [0x3b4]                # c16: 868
# statistics-grid rows: value = cropH/6 + offset (exact for c16, 6K and 5K, both sides)
GRID_V = [0x0d6, 0x0de, 0x4e0, 0x4e8, 0x4f0, 0x4f4, 0x4f8, 0x506, 0x51a]
# v2 (2026-12-08, after camera run 2): layout rules, each exact on 6K and 5K (and c16 where it applies).
# Resized-mode fields: identical in 6K and 5K (same side), different in unresized c16 -> copied from 6K.
RESIZED_COPY = {"L": [0x05c, 0x070, 0x098, 0x31c, 0x320, 0x3b6, 0x49c, 0x4a0, 0x4a4, 0x4a8, 0x4ac],
                "R": [0x31e]}
X_OFF_R_MORE = [0x49c, 0x4a0, 0x4a4, 0x4a8, 0x4ac]   # R: = right-stripe output x (c16 1736, 6K 1912, 5K 1840)
# v5 (2026-12-08, after run 12): left-stripe lead-in. Every two-stripe mode except c16 (6K, 5K and the unresized
# HD60/S60 records) starts the left stripe at x = -4 (14-bit 16380 at +0x354 and +0x49c..+0x4ac, 15-bit half 32766
# at +0x3b4) with +0x070/+0x098 = 4; c16 has 0 there. RESIZED_COPY["L"] holds all of these except +0x354/+0x3b4.
LEAD_IN_L = [0x354, 0x3b4]
# v5b bisect (after run 13: lead-in cured the AIF stall but brought 0x820a at 29.97p): the two lead-in groups.
LEAD_GROUPS = {"x": {"L": [0x354, 0x3b4, 0x3b6, 0x49c, 0x4a0, 0x4a4, 0x4a8, 0x4ac], "R": []},
               "flags": {"L": [0x05c, 0x070, 0x098, 0x31c, 0x320, 0x498], "R": [0x31e, 0x498]}}


def restrict_lead_in(res, keep, keep_flags=()):
    """Keep only one lead-in group (x = -4 fields, or margin/flag fields incl. +0x498 out+4); the other goes back
    to the v3/v4 value (c16 stock, or out_w for +0x498). Crop windows are recomputed."""
    drop = "flags" if keep == "x" else "x"
    for side in "LR":
        r = res[side]
        for o in LEAD_GROUPS[drop][side]:
            if o in keep_flags:
                r["notes"][o] = r["notes"].get(o, "") + " (kept: v5c subset)"
                continue
            if o == 0x498:
                r["new"][o // 2] = r["out_w"]
                r["notes"][o] = "out_w (c16 rule, lead-in group x only)"
            else:
                r["new"][o // 2] = r["stock"][o // 2]
                r["notes"][o] = f"stock (lead-in group {keep} only)"
    set_crop(res["L"]["new"], res["R"]["new"], res["L"]["notes"], res["R"]["notes"])
    return res


OUT_PLUS = 0x498                                      # = out_w + 4 when resized (6K, 5K), out_w unresized (c16)
# Output crop windows (global x): L [+0x4d4, +0x4d8], R [+0x4d4, +0x4d8]
#   L start = L.a0 - L.98; R start = R.x + R.a0 - R.98; ends = start + d0
#   ends reproduce c16, 6K and 5K exactly. The split point is a per-mode table value (c16 1932 = middle of
#   the overlap, 6K 1976 = L end, 5K 1976 = inside the overlap), so R1f uses the c16 choice:
#   split = middle of the overlap, rounded down to even (both stripes keep real pixels on each side).
CROP_A, CROP_B = 0x4d4, 0x4d8
# left as stock but not understood; differ between c16 and the resized 6K/5K records
REVIEW = {
    0x0d4: "grid width? (c16 320, 6K 328/324, 5K 328/324)", 0x0dc: "grid width? (c16 360, 6K 344/352, 5K 360)",
    0x4d6: "vertical crop start (c16 8, 6K 6, 5K 4); +0x4da = start + cropH - 1 follows it",
}
NOT_SIZE = set(GRID_V + MODE_COPY + X_OFF_R + X_OFF_R_HALF + X_OFF_R_MORE + RESIZED_COPY["L"]
               + [RATIO_H, RATIO_V, 0x258, 0x24e, 0x322, OUT_PLUS, CROP_A, CROP_B])


def u16s(addr):
    return list(struct.unpack_from("<%dH" % (REC // 2), DATA, addr - B))


def classify():
    """Return {offset: (axis, half)} for post-resize size fields, from 6K/5K/c16."""
    cls = {}
    for side in "LR":
        k6, k5, c = u16s(K6[side]), u16s(K5[side]), u16s(C16[side])
        for i in range(REC // 2):
            o = i * 2
            if o in NOT_SIZE or o < 0x040:
                continue
            for ax, io, oo in (("H", IN_W, OUT_W), ("V", IN_H, OUT_H)):
                i6, o6 = k6[io // 2], k6[oo // 2]
                i5, o5 = k5[io // 2], k5[oo // 2]
                ic, oc = c[io // 2], c[oo // 2]
                v6, v5, vc = k6[i], k5[i], c[i]
                if abs(v6 - o6) <= 80 and abs(v6 - i6) > 300 and abs(v5 - o5) <= 80 and abs(vc - oc) <= 260:
                    cls.setdefault(o, set()).add((ax, False))
                elif (abs(v6 - o6 // 2) <= 40 and abs(v6 - i6 // 2) > 150 and abs(v5 - o5 // 2) <= 40
                      and abs(vc - oc // 2) <= 130):
                    cls.setdefault(o, set()).add((ax, True))
    out = {}
    for o, s in cls.items():
        if len(s) == 1:
            out[o] = next(iter(s))
        else:
            out[o] = ("?", False)
    return out


def floor_to(v, m):
    return int(v) // m * m


def build(ratio_h, ratio_v, resized_flags=False, x_align=1, lead_in=False, d0_align=1):
    """resized_flags=True adds RESIZED_COPY and +0x498 = out+4 (v2). Camera run 3 (v2) brought 0x820a back,
    so the default (v3) leaves them stock: geometry fixes only (crop windows, R x)."""
    resized_flags = resized_flags or lead_in
    cls = classify()
    res = {}
    for side in "LR":
        st = u16s(C16[side])
        k6 = u16s(K6[side])
        new = list(st)
        in_w, in_h = st[IN_W // 2], st[IN_H // 2]
        out_w = floor_to(in_w * 4096 / ratio_h, 8)
        # v6 (after run 16): AIF4 size[2064] = 2 x L stripe 1032 fails at 59.94p; keep the stripe (+0x0d0) a multiple
        # of d0_align px (post-H fields shift with out_w, so +0x0d0 = stock + out_w - stock out_w).
        out_w -= (st[0x0d0 // 2] + out_w - st[OUT_W // 2]) % d0_align
        out_h = floor_to(in_h * 4096 / ratio_v, 4)
        d = {"H": out_w - st[OUT_W // 2], "V": out_h - st[OUT_H // 2]}
        notes = {}
        for o, (ax, half) in cls.items():
            if ax == "?":
                notes[o] = "ambiguous class, left stock"
                continue
            delta = d[ax] // 2 if half else d[ax]
            v = st[o // 2] + delta
            if st[o // 2] == 0:
                continue
            new[o // 2] = v & 0xFFFF
            notes[o] = f"post-{ax}{'/2' if half else ''} {delta:+d}"
        new[RATIO_H // 2], new[RATIO_V // 2] = ratio_h, ratio_v
        notes[RATIO_H] = notes[RATIO_V] = "resize ratio"
        for o in MODE_COPY:
            new[o // 2] = k6[o // 2]
            notes[o] = "copied from 6K"
        for o in GRID_V:
            off = st[o // 2] - st[0x062 // 2] // 6
            new[o // 2] = new[0x062 // 2] // 6 + off
            notes[o] = f"grid: cropH/6 {off:+d}"
        new[0x258 // 2] = (3 * st[0x03c // 2]) // 2
        notes[0x258] = "1.5 x +0x03c (resized)"
        if side == "R":
            xo = round(st[0x0f0 // 2] * 4096 / ratio_h)
            xo = xo // x_align * x_align  # v4: stock x values are multiples of 8 (1736); 875 (odd) stalled AIF5 (runs 1-9)
            for o in X_OFF_R:
                new[o // 2] = xo
                notes[o] = "right-stripe output x"
            for o in X_OFF_R_HALF:
                new[o // 2] = xo // 2
                notes[o] = "right-stripe output x / 2"
        if resized_flags:
            for o in RESIZED_COPY[side]:
                new[o // 2] = k6[o // 2]
                notes[o] = "resized-mode value (6K = 5K), copied from 6K"
        if lead_in and side == "L":
            for o in LEAD_IN_L:
                new[o // 2] = k6[o // 2]
                notes[o] = "left-stripe lead-in x = -4 (all modes but c16), copied from 6K"
        if side == "R":
            for o in X_OFF_R_MORE:
                new[o // 2] = new[0x0ee // 2]
                notes[o] = "right-stripe output x"
        new[OUT_PLUS // 2] = out_w + (4 if resized_flags else 0)
        notes[OUT_PLUS] = "out_w + 4 (resized, v2)" if resized_flags else "out_w (c16 rule, v1/v3)"
        res[side] = {"stock": st, "new": new, "notes": notes, "out_w": out_w, "out_h": out_h}
    set_crop(res["L"]["new"], res["R"]["new"], res["L"]["notes"], res["R"]["notes"])
    return res


AXIS_OF = (("post-V", "v"), ("grid:", "v"), ("post-H", "h"), ("right-stripe", "h"), ("out_w", "h"), ("output crop", "h"))


def restrict_axis(res, axis):
    """Bisect helper: keep only one axis of the resize. Fields of the other axis (and its ratio) go back to stock;
    axis-neutral fields (6K mode copies, +0x258) stay as built."""
    drop = "v" if axis == "h" else "h"
    for side in "LR":
        r = res[side]
        for o, why in list(r["notes"].items()):
            ax = next((x for pre, x in AXIS_OF if why.startswith(pre)), None)
            if why == "resize ratio":
                ax = "h" if o == RATIO_H else "v"
            if ax == drop:
                r["new"][o // 2] = r["stock"][o // 2]
                r["notes"][o] = f"stock (axis {axis} only)"
    return res


def crop_windows(L, R):
    """Return (L start, L end, R start, R end) of the output crop, inclusive ends."""
    s16 = lambda v: v - 0x10000 if v & 0x8000 else v  # noqa: E731
    l0 = s16(L[0x0a0 // 2]) - s16(L[0x098 // 2])
    l_end = l0 + L[0x0d0 // 2]
    r0 = R[0x0ee // 2] + s16(R[0x0a0 // 2]) - s16(R[0x098 // 2])
    r_end = r0 + R[0x0d0 // 2]
    split = ((r0 + l_end) // 2) & ~1
    return l0, split - 1, split, r_end - 1


def set_crop(L, R, nl=None, nr=None):
    a, b, c, d = crop_windows(L, R)
    L[CROP_A // 2], L[CROP_B // 2], R[CROP_A // 2], R[CROP_B // 2] = a, b, c, d
    for n in (nl, nr):
        if n is not None:
            n[CROP_A] = n[CROP_B] = "output crop window (split = middle of overlap, even)"


def apply_v7(res, ratio_h):
    """v7 (2026-12-09): exact closed-form fixes for all 4+1 FE/ISP blockers:
      1. CamDcv1 (+0x2c4/+0x2c8/+0x2cc/+0x2d0): exact W_full/outH shading grid & -0xC000 seam wrap.
      2. CamArc  (R[+0x210]): exact right-stripe resizer H initial phase = (ee * ratio_h) % 16384.
      3. CamDev1 (+0x468_hi/+0x464_hi/+0x454_hi) + Blk0600 (+0x376): exact stitch crop & half-width window.
      4. CamDev2 (+0x4e2..+0x528) + FE hdr PFR (+0x0d4/+0x0d8/+0x0dc): exact ÷6 horizontal PFR geometry.
    """
    L, R = res["L"]["new"], res["R"]["new"]
    nl, nr = res["L"]["notes"], res["R"]["notes"]
    out_w_l, out_w_r = res["L"]["out_w"], res["R"]["out_w"]
    out_h_l = res["L"]["out_h"]
    ee = R[0x0ee // 2]
    w_full = ee + out_w_r
    l_x0 = -4 if L[0x49c // 2] == 0x3ffc else 0

    # 1. CamDcv1 (MMIO 0x13018 / 0x13020 / 0x13024 / 0x13028)
    cc_hi = (100 * 65536) // (w_full - 1)
    v_step = (3 * 65536) // out_h_l
    c8_l = cc_hi // 2 + 8
    c4_lo = (-ee) % 50
    c8_r = c8_l + (ee // 50) * cc_hi - 49152
    assert 0 <= c8_r < 0x10000, f"CamDcv1 c8_r out of range: {c8_r}"
    for arr, notes in ((L, nl), (R, nr)):
        arr[0x2ce // 2] = cc_hi
        notes[0x2ce] = f"v7 CamDcv1 H step = floor(100*65536/(W_full-1)) for W_full={w_full}"
        arr[0x2d2 // 2] = v_step
        notes[0x2d2] = f"v7 CamDcv1 V step = floor(3*65536/outH) for outH={out_h_l}"
    L[0x2c8 // 2] = c8_l
    nl[0x2c8] = "v7 CamDcv1 L initial H coord"
    R[0x2c4 // 2] = c4_lo
    nr[0x2c4] = "v7 CamDcv1 R (-ee) % 50"
    R[0x2c8 // 2] = c8_r
    nr[0x2c8] = "v7 CamDcv1 R initial H coord = c8_L + (ee//50)*cc_hi - 0xC000"

    # 2. CamArc (MMIO 0x11218) right-stripe resizer H initial phase
    p210 = (ee * ratio_h) % 16384
    R[0x210 // 2] = p210
    nr[0x210] = f"v7 CamArc R H phase = ({ee}*{ratio_h}) % 16384"

    # 3. CamDev1 stitch crop (+0x468_hi / +0x464_hi / +0x454_hi), window widths (+0x47a/+0x47e/+0x482),
    #    lead-in header (+0x6c/+0x94/+0x70/+0x98/+0x78/+0xa0), + Blk0600 half-width (+0x376)
    if l_x0 == -4:
        L[0x06c // 2] = out_w_l + 4
        L[0x094 // 2] = out_w_l + 4
        L[0x070 // 2] = 4
        L[0x098 // 2] = 4
        L[0x078 // 2] = 16
        L[0x0a0 // 2] = 16
        R[0x06c // 2] = out_w_r + 4
        R[0x094 // 2] = out_w_r + 4
        for o in (0x06c, 0x094, 0x070, 0x098, 0x078, 0x0a0):
            nl[o] = "v7 lead-in header (matches Run 19/20 lead_blocks)"
        for o in (0x06c, 0x094):
            nr[o] = "v7 lead-in header (matches Run 19/20 lead_blocks)"
        set_crop(L, R, nl, nr)
    L[0x46a // 2] = L[0x4d8 // 2] - l_x0
    nl[0x46a] = "v7 CamDev1 L stitch end = L[0x4d8] - L_x0"
    R[0x466 // 2] = R[0x4d4 // 2] - ee
    nr[0x466] = "v7 CamDev1 R stitch start = R[0x4d4] - ee"
    r_m = L[0x456 // 2] + (R[0x45a // 2] - L[0x45a // 2])
    R[0x456 // 2] = r_m
    nr[0x456] = "v7 CamDev1 R margin = L_margin + (R_end - L_end)"
    for side, arr, notes, ow in (("L", L, nl, out_w_l), ("R", R, nr, out_w_r)):
        arr[0x376 // 2] = ow // 2 - 50
        notes[0x376] = "v7 Blk0600 half-width = outW/2 - 50"
        for o, d in ((0x47a, -124), (0x47e, -142), (0x482, -86)):
            arr[o // 2] = ow + d
            notes[o] = f"v7 CamDev1 window width = outW {d:+d} (Run 20 window_blocks)"

    # 4. CamDev2 ÷6 PFR horizontal (+0x4e2..+0x528) + FE header PFR (+0x0d4/+0x0d8/+0x0dc)
    p518_l = out_w_l // 6 - (1 if out_w_l % 6 else 0)
    p518_r = out_w_r // 6
    for side, arr, notes, w in (("L", L, nl, p518_l), ("R", R, nr, p518_r)):
        arr[0x518 // 2] = w
        arr[0x4e2 // 2] = w + 15
        arr[0x528 // 2] = w + 16
        arr[0x4ea // 2] = w + 5
        arr[0x4fa // 2] = w + 6
        arr[0x4f2 // 2] = (w - 1) if side == "L" else (w + 5)
        for o in (0x518, 0x4e2, 0x528, 0x4ea, 0x4fa, 0x4f2):
            notes[o] = f"v7 CamDev2 ÷6 H (base={w})"
        arr[0x0dc // 2] = ((w + 6 + 7) // 8) * 8
        notes[0x0dc] = "v7 FE hdr PFR ÷6 stride"
        arr[0x0d4 // 2] = (((arr[0x0d0 // 2] // 6) - 8) // 8) * 8
        notes[0x0d4] = "v7e FE hdr PFR ÷6 active width (AIF5 line bytes, 160 on 8128)"
    p514_r = (ee - (52 if l_x0 == -4 else 56)) // 6
    d8_r = p514_r & ~7
    fc_r = p514_r - d8_r
    R[0x514 // 2] = p514_r
    R[0x4fc // 2] = fc_r
    R[0x524 // 2] = 14989 - 4 * p514_r
    R[0x0d8 // 2] = d8_r
    nr[0x514] = "v7 CamDev2 R ÷6 start = (ee - 52)//6"
    nr[0x4fc] = "v7 CamDev2 R ÷6 align rem = 514_R - d8_R"
    nr[0x524] = "v7 CamDev2 R ÷6 phase = 14989 - 4*514_R"
    nr[0x0d8] = "v7 FE hdr PFR R ÷6 start (floor8)"
    return res


def total_width(L, R):
    """Same formula as 0x63cc9974 (stripe merge)."""
    s16 = lambda v: v - 0x10000 if v & 0x8000 else v  # noqa: E731
    g = lambda r, o: r[o // 2]  # noqa: E731
    return (s16(g(R, 0xa0)) + g(R, 0xf0) + s16(g(L, 0x98)) + g(R, 0xd0)
            - s16(g(R, 0x98)) - s16(g(L, 0xa0)))


def blocks(addr, stock, new):
    """Contiguous changed byte runs -> [(va, stock_hex, new_hex)]."""
    sb = struct.pack("<%dH" % len(stock), *stock)
    nb = struct.pack("<%dH" % len(new), *new)
    out, i = [], 0
    while i < len(sb):
        if sb[i] != nb[i]:
            j = i
            while j < len(sb) and (sb[j] != nb[j] or (j + 1 < len(sb) and j - i < 64 and sb[j + 1] != nb[j + 1])):
                j += 1
            out.append((addr + i, sb[i:j].hex(), nb[i:j].hex()))
            i = j
        else:
            i += 1
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ratio", type=int, default=8131, help="4.12 ratio for both axes (8192 = 2.0)")
    ap.add_argument("--ratio-v", type=int, default=None)
    ap.add_argument("--json")
    ap.add_argument("--resized-flags", action="store_true", help="v2: also copy the 6K resized-mode values (+0x498 = out+4)")
    ap.add_argument("--x-align", type=int, default=1, help="v4: round the right-stripe output x down to a multiple (8 = stock-like)")
    ap.add_argument("--lead-in", action="store_true", help="v5: --resized-flags + left-stripe x = -4 (+0x354/+0x3b4) as in every non-c16 mode")
    ap.add_argument("--lead-in-only", choices=("x", "flags"), help="v5b bisect: keep one lead-in group (implies --lead-in)")
    ap.add_argument("--keep-flags", default="", help="v5c: with --lead-in-only x, also keep these flag-group offsets (comma hex, e.g. 0x498)")
    ap.add_argument("--d0-align", type=int, default=1, help="v6: floor each stripe width (+0x0d0) to a multiple (32 = 64-byte lines)")
    ap.add_argument("--v7", action="store_true", help="v7: apply exact CamDcv1, CamArc +0x210, CamDev1 stitch crop, Blk0600 +0x376, and CamDev2/AIF5 PFR ÷6 H fixes")
    ap.add_argument("--axis", choices=("both", "h", "v"), default="both", help="bisect: resize one axis only")
    a = ap.parse_args()
    rv = a.ratio_v or a.ratio
    a.lead_in = a.lead_in or bool(a.lead_in_only)
    res = build(a.ratio, rv, a.resized_flags, a.x_align, a.lead_in, a.d0_align)
    if a.axis != "both":
        restrict_axis(res, a.axis)
    if a.lead_in_only:
        restrict_lead_in(res, a.lead_in_only, tuple(int(x, 16) for x in a.keep_flags.split(",") if x))
    if a.v7:
        apply_v7(res, a.ratio)
    L, R = res["L"]["new"], res["R"]["new"]
    tw = total_width(L, R)
    print(f"ratio H {a.ratio} ({a.ratio / 4096:.4f})  V {rv} ({rv / 4096:.4f})")
    for s in "LR":
        r = res[s]
        n = r["new"]
        print(f"  {s}: FE out {r['out_w']}x{r['out_h']}  stripe (+0xd0) {n[0xd0 // 2]}x{n[0xd2 // 2]}  "
              f"changed fields {sum(1 for x, y in zip(r['stock'], n) if x != y)}")
    print(f"  total width (0x63cc9974 formula) {tw}, height {L[0xd2 // 2]}")
    stock_tw = total_width(res["L"]["stock"], res["R"]["stock"])
    print(f"  stock c16 total {stock_tw} (expect 3840)")
    T = 528 / 72.0
    lim = 192 * T - 40
    worst = max(L[0xd0 // 2], R[0xd0 // 2])
    print(f"  limiter @DRV_H 528: L={worst} vs 192T-40={lim:.0f} ({100 * worst / lim:.0f} %), "
          f"strict branch limit {(192 * T - 64) / 1.2:.0f}")
    all_blocks = []
    for s in "LR":
        all_blocks += blocks(C16[s], res[s]["stock"], res[s]["new"])
    nbytes = sum(len(b[1]) // 2 for b in all_blocks)
    print(f"  patch: {len(all_blocks)} blocks, {nbytes} bytes")
    a_, b_, c_, d_ = crop_windows(L, R)
    print(f"  crop: L {a_}..{b_} ({b_ - a_ + 1}), R {c_}..{d_} ({d_ - c_ + 1}), span {d_ - a_ + 1}")
    print(f"  left stock for review: {', '.join(hex(o) for o in REVIEW)}")
    if a.json:
        doc = {
            "axis": a.axis, "x_align": a.x_align, "lead_in": a.lead_in, "lead_in_only": a.lead_in_only, "keep_flags": a.keep_flags, "d0_align": a.d0_align, "ratio_h": a.ratio, "ratio_v": rv, "total_width": tw, "height": L[0xd2 // 2],
            "records": {s: {"va": hex(C16[s]), "fields": [
                {"off": hex(o), "stock": res[s]["stock"][o // 2], "new": res[s]["new"][o // 2],
                 "why": res[s]["notes"].get(o, "")}
                for o in range(0, REC, 2) if res[s]["stock"][o // 2] != res[s]["new"][o // 2]
                or o in res[s]["notes"]]} for s in "LR"},
            "review": {hex(o): t for o, t in REVIEW.items()},
            "blocks": [{"va": hex(v), "stock": sh, "new": nh} for v, sh, nh in all_blocks],
        }
        with open(a.json, "w") as f:
            json.dump(doc, f, indent=1)
        print(f"  wrote {a.json}")


if __name__ == "__main__":
    main()
