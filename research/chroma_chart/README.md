# Chroma-resolution chart: is the 4:2:2 colour real?

A camera test that tells **real 4:2:2** (full vertical colour resolution) apart from **4:2:0 that was scaled up to 4:2:2**. Use it for any mod that writes `yuv422p10le`.

## The chart (`chroma_chart_2560x1600.png`, made by `make_chart.py`)

- **The stripes change colour, not brightness.** They alternate magenta `(255,0,255)` and green `(0,102,0)`, which have about the same Rec.709 brightness, on grey. The camera sees almost no luma detail, only colour detail.
- **Top half, horizontal stripes:** this tests **vertical colour resolution**, the part 4:2:2 keeps and 4:2:0 halves.
- **Bottom half, vertical stripes:** this tests horizontal colour resolution, which both 4:2:0 and 4:2:2 halve. **It's the control:** all clips should match here.
- **Columns:** stripe sizes of 1, 2, 3, 4, 5, 6, 8, 10 and 12 screen pixels.

## Shooting

1. Show the PNG full screen on a laptop or monitor. Turn off True Tone / Night Shift / auto-brightness.
2. Tripod, square to the screen, with the chart filling the frame. Use manual focus on the 4 px stripes, then don't touch the camera.
3. M mode, fixed white balance, low ISO, the same picture profile for all clips.
4. Record 5 s in stock, then 5 s with the mod (battery pull between them).

## Analysis (`analyze_chart.py`, needs `numpy` and `ffmpeg`)

```bash
python3 analyze_chart.py STOCK.MP4 MOD.MP4 MOD.MP4@420
```

- For each column, it measures the stripe contrast of Y, U and V in both halves (10 frames averaged). The column positions in `COLS` / `TOP` / `BOT` match a chart filling a 1920×1080 frame; adjust them for your framing.
- **`clip@420`** squeezes that clip's colour to 4:2:0 and back, through the same path ffmpeg uses to decode a 4:2:0 file. It shows what the clip would look like if it were 4:2:0.

**Reading it:**
- **Real 4:2:2:** the mod's top-half colour contrast at small stripes is clearly above stock, and its `@420` version drops back to stock.
- **Scaled-up 4:2:0:** the mod's numbers and its `@420` numbers both match stock.
- The bottom half and the luma must match between clips. If they don't, the focus or framing changed.

## Results

| Mod | Result |
|---|---|
| [`hd_120p_422_200m`](../hd_120p_422_200m/) (120p, comp 1) | **Real 4:2:2.** 45–75 % more vertical colour contrast than stock at 2–5 px; `@420` drops exactly to stock; controls match. |
