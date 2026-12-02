#!/usr/bin/env python3
"""Chroma-resolution chart: equal-luma magenta/green stripes, so luma is (nearly) flat and only colour changes.
Top half: HORIZONTAL stripes (tests VERTICAL chroma resolution: 4:2:2 keeps it, 4:2:0 halves it).
Bottom half: VERTICAL stripes (tests horizontal chroma resolution: both 4:2:0 and 4:2:2 halve it -> control).
Each half has columns/rows of stripe sizes 1..12 screen px. Black ruler marks label each size. Output 2560x1600."""
from PIL import Image, ImageDraw, ImageFont
W, H = 2560, 1600
M = (255, 0, 255)   # Rec.709 Y ~ 72.6
G = (0, 102, 0)     # Rec.709 Y ~ 72.9
GREY = (73, 73, 73)
SIZES = [1, 2, 3, 4, 5, 6, 8, 10, 12]
im = Image.new('RGB', (W, H), GREY); d = ImageDraw.Draw(im)
try: f = ImageFont.truetype('/System/Library/Fonts/Helvetica.ttc', 34)
except Exception: f = ImageFont.load_default()
pad, top = 20, 60
cw = (W - pad * (len(SIZES) + 1)) // len(SIZES)
hh = (H - top * 2 - pad * 3) // 2
for k, s in enumerate(SIZES):
    x0 = pad + k * (cw + pad)
    # top: horizontal stripes of height s
    y0 = top
    for y in range(y0, y0 + hh):
        d.line([(x0, y), (x0 + cw - 1, y)], fill=M if ((y - y0) // s) % 2 == 0 else G)
    # bottom: vertical stripes of width s
    y1 = top + hh + pad * 2
    for x in range(x0, x0 + cw):
        d.line([(x, y1), (x, y1 + hh - 1)], fill=M if ((x - x0) // s) % 2 == 0 else G)
    d.text((x0 + 6, 12), f'{s}px', fill=(230, 230, 230), font=f)
    d.text((x0 + 6, H - 50), f'{s}px', fill=(230, 230, 230), font=f)
# corner alignment marks (white squares) for registration
for (x, y) in [(0, 0), (W - 16, 0), (0, H - 16), (W - 16, H - 16)]:
    d.rectangle([x, y, x + 15, y + 15], fill=(255, 255, 255))
im.save('chroma_chart_2560x1600.png')
print('wrote chroma_chart_2560x1600.png')
