#!/usr/bin/env python3
"""v7f seam fix on top of r1f_fe_gen.py v7e (offline only; r1f_fe_gen.py is not modified).

Camera finding (2026-12-09, clips C0001..C0006 of hd_60p_c16_fev7_422_200m, v7e geometry):
  a horizontal stitch misregistration at picture x = 967|968 (about 4 px of picture missing), no level/colour/row offset.

Rule (exact in stock 6K and 5K): the right-stripe resizer starts at input  floor4(ee * ratio / 4096)  relative to the
left stripe, with the remainder in R[+0x210] = (ee * ratio) % 16384 (6K 16184, 5K 4128 reproduced exactly).
c16 keeps its stock input split (R input starts 1736 sensor px after L; input side untouched by R1f), so
  v7e: ee = 872 -> floor4(872 * 8128 / 4096) = floor4(1730.375) = 1728 != 1736 -> R content 8 sensor px = 4.03 out px too far
  v7f: ee = 876 -> floor4(876 * 8128 / 4096) = floor4(1738.3125) = 1736  -> seam exact (residual 0)
876 is the only ee giving 1736 at ratio 8128 (874.8 <= ee < 876.8, multiple of 4). It also stays exact if the
firmware derives the R input start from ee instead of the table.

Keeping 1920 total width and identical global crop windows: the right-stripe margin goes 36 -> 32, the value stock 5K
uses ({+0x05c, +0x078, +0x0a0, +0x456} = m, {+0x45a, +0x462, +0x46a} = d0 + m - 1 on every stock R record).
All ee-dependent v7 fields (CamDcv1, CamArc phase, CamDev1 stitch start, Blk0600, CamDev2 PFR) are recomputed by
apply_v7() from the new ee.
"""
import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import r1f_fe_gen as G  # noqa: E402

RATIO = 8128
SPLIT_IN = 1736                     # c16 R input start relative to L (stock, unresized: = stock ee)
R_MARGIN = 32                        # stock 5K right-stripe margin
MARGIN_FIELDS = (0x05c, 0x078, 0x0a0, 0x456)
MARGIN_END_FIELDS = (0x45a, 0x462, 0x46a)


def seam_ee(ratio, split_in=SPLIT_IN, align=4):
    for ee in range(split_in * 4096 // ratio - 8, split_in * 4096 // ratio + 9):
        if ee % align == 0 and (ee * ratio) // 4096 // 4 * 4 == split_in:
            return ee
    raise ValueError("no seam-exact ee")


def seam_residual_px(R, ratio, split_in=SPLIT_IN):
    """Sensor-px offset of R content vs L at the seam (0 = exact)."""
    ee = R[0x0ee // 2]
    start = (ee * ratio - R[0x210 // 2]) / 4096.0
    return split_in - start


def build_v7e(ratio=RATIO):
    return G.apply_v7(G.restrict_lead_in(G.build(ratio, ratio, x_align=8, lead_in=True, d0_align=32), "x"), ratio)


def build_v7f(ratio=RATIO):
    res = G.restrict_lead_in(G.build(ratio, ratio, x_align=8, lead_in=True, d0_align=32), "x")
    R, nr = res["R"]["new"], res["R"]["notes"]
    ee = seam_ee(ratio)
    for o in G.X_OFF_R + G.X_OFF_R_MORE:
        R[o // 2] = ee
        nr[o] = f"v7f right-stripe output x = {ee} (floor4(ee*ratio) = {SPLIT_IN})"
    for o in G.X_OFF_R_HALF:
        R[o // 2] = ee // 2
        nr[o] = f"v7f right-stripe output x / 2 = {ee // 2}"
    d0 = R[0x0d0 // 2]
    for o in MARGIN_FIELDS:
        R[o // 2] = R_MARGIN
        nr[o] = f"v7f right-stripe margin {R_MARGIN} (stock 5K value)"
    for o in MARGIN_END_FIELDS:
        R[o // 2] = d0 + R_MARGIN - 1
        nr[o] = f"v7f right-stripe margin end = d0 + {R_MARGIN} - 1"
    G.set_crop(res["L"]["new"], R, res["L"]["notes"], nr)
    return G.apply_v7(res, ratio)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--json")
    a = ap.parse_args()
    v7e, v7f = build_v7e(), build_v7f()
    for nm, res in (("v7e", v7e), ("v7f", v7f)):
        L, R = res["L"]["new"], res["R"]["new"]
        print(f"{nm}: ee {R[0xee // 2]}  R210 {R[0x210 // 2]}  seam residual {seam_residual_px(R, RATIO):+.3f} sensor px "
              f"({seam_residual_px(R, RATIO) * 4096 / RATIO:+.3f} out px)  total {G.total_width(L, R)}  crop {G.crop_windows(L, R)}")
    print("v7f vs v7e field changes:")
    for s in "LR":
        for i, (x, y) in enumerate(zip(v7e[s]["new"], v7f[s]["new"])):
            if x != y:
                print(f"  {s} +{i * 2:#05x}: {x} -> {y}   ({v7f[s]['notes'].get(i * 2, '')})")
    blocks = []
    for s in "LR":
        blocks += G.blocks(G.C16[s], v7f[s]["stock"], v7f[s]["new"])
    print(f"v7f FE patch: {len(blocks)} blocks, {sum(len(b[1]) // 2 for b in blocks)} bytes")
    if a.json:
        doc = {"variant": "v7f", "ratio_h": RATIO, "ratio_v": RATIO, "ee": v7f["R"]["new"][0xee // 2], "r_margin": R_MARGIN,
               "total_width": G.total_width(v7f["L"]["new"], v7f["R"]["new"]),
               "blocks": [{"va": hex(v), "stock": sh, "new": nh} for v, sh, nh in blocks]}
        with open(a.json, "w") as f:
            json.dump(doc, f, indent=1)
        print("wrote", a.json)


if __name__ == "__main__":
    main()
