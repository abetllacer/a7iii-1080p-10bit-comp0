#!/usr/bin/env python3
"""Measure luma/chroma stripe contrast per column of the chroma chart. Usage: analyze_chart.py clip [clip ...]
Decodes 10 frames to yuv422p10le (4:2:0 clips get ffmpeg's default upsampling), averages them, then per column:
top half (horizontal stripes): average across x -> profile vs y; bottom half (vertical stripes): average across y -> profile vs x.
Contrast = std of the profile after removing a 31-sample moving average. Reported raw and normalised to the 12 px column."""
import subprocess, sys
import numpy as np
COLS = [(40, 232), (248, 438), (455, 645), (660, 850), (865, 1055), (1070, 1260), (1275, 1468), (1482, 1675), (1690, 1885)]
SIZES = [1, 2, 3, 4, 5, 6, 8, 10, 12]
TOP, BOT = (75, 555), (620, 1060)
def planes(f, n=10, t=1.5):
    sim = f.endswith('@420')  # 'clip@420': squeeze the clip's chroma to 4:2:0 and back (same swscale path as a stock decode)
    src = f[:-4] if sim else f
    vf = ['-vf', 'format=yuv420p10le,format=yuv422p10le'] if sim else []
    p = subprocess.run(['ffmpeg', '-v', 'error', '-ss', str(t), '-i', src, '-frames:v', str(n)] + vf + ['-f', 'rawvideo', '-pix_fmt', 'yuv422p10le', '-'], capture_output=True).stdout
    a = np.frombuffer(p, '<u2').astype(np.float64); fs = 1920 * 1080 * 2; k = len(a) // fs
    a = a[:k * fs].reshape(k, fs).mean(0); y = 1920 * 1080; c = 960 * 1080
    return a[:y].reshape(1080, 1920), a[y:y + c].reshape(1080, 960), a[y + c:].reshape(1080, 960)
def hp_std(v, k=31):
    m = np.convolve(v, np.ones(k) / k, mode='same'); r = (v - m)[k:-k]; return r.std()
def measure(f):
    Y, U, V = planes(f); out = {}
    for name, pl, sx in (('Y', Y, 1), ('U', U, 2), ('V', V, 2)):
        top = []; bot = []
        for x0, x1 in COLS:
            a, b = x0 // sx, x1 // sx; w = b - a; a += w // 5; b -= w // 5
            top.append(hp_std(pl[TOP[0]:TOP[1], a:b].mean(1)))
            a2, b2 = x0 // sx + 6 // sx, x1 // sx - 6 // sx
            bot.append(hp_std(pl[BOT[0]:BOT[1], a2:b2].mean(0), 15 // sx | 1))
        out[name] = (np.array(top), np.array(bot))
    return out
if __name__ == '__main__':
    res = {f: measure(f) for f in sys.argv[1:]}
    for half, idx in (('TOP (horizontal stripes -> vertical colour resolution)', 0), ('BOTTOM (vertical stripes -> horizontal colour resolution, control)', 1)):
        print('\n' + half); print('%-18s %-3s ' % ('clip', 'ch') + ' '.join('%6s' % (str(s) + 'px') for s in SIZES))
        for f, r in res.items():
            for ch in ('Y', 'U', 'V'):
                v = r[ch][idx]; print('%-18s %-3s ' % (f.split('/')[-1][:18], ch) + ' '.join('%6.1f' % x for x in v))
        print('normalised to 12px (U+V average):')
        for f, r in res.items():
            v = (r['U'][idx] / r['U'][idx][-1] + r['V'][idx] / r['V'][idx][-1]) / 2
            print('%-18s     ' % f.split('/')[-1][:18] + ' '.join('%6.2f' % x for x in v))
