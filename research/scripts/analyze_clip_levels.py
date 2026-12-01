#!/usr/bin/env python3
"""Analyze Y/U/V unique code levels, mod-4 distribution, and gradient step sizes in MP4 clips."""

import argparse
import array
import json
import subprocess
import sys


def probe_video(path: str) -> dict:
    cmd = [
        "ffprobe",
        "-v", "error",
        "-select_streams", "v:0",
        "-show_entries", "stream=codec_name,profile,pix_fmt,width,height,r_frame_rate,nb_frames,duration,bit_rate",
        "-of", "json",
        path,
    ]
    out = subprocess.check_output(cmd)
    streams = json.loads(out).get("streams", [])
    if not streams:
        raise RuntimeError(f"No video stream found in {path}")
    return streams[0]


def analyze_plane(vals: array.array, width: int, is_10bit: bool):
    uniq = len(set(vals))
    mod4 = [0, 0, 0, 0]
    fine = 0
    coarse = 0
    step1_8bit = 0
    for i, v in enumerate(vals):
        if is_10bit:
            mod4[v & 3] += 1
        if (i % width) != 0:
            d = abs(v - vals[i - 1])
            if d > 0:
                if is_10bit:
                    if d <= 3:
                        fine += 1
                    else:
                        coarse += 1
                else:
                    if d == 1:
                        step1_8bit += 1
                    else:
                        coarse += 1
    return uniq, mod4, fine, coarse, step1_8bit


def analyze_clip(path: str, ss: float, frames: int):
    info = probe_video(path)
    w = int(info["width"])
    h = int(info["height"])
    src_pix_fmt = info.get("pix_fmt", "")
    is_10bit = "10" in src_pix_fmt
    is_422 = "422" in src_pix_fmt
    decode_pix_fmt = (
        ("yuv422p10le" if is_422 else "yuv420p10le")
        if is_10bit
        else ("yuv422p" if is_422 else "yuv420p")
    )

    cmd = [
        "ffmpeg",
        "-v", "error",
        "-ss", str(ss),
        "-i", path,
        "-frames:v", str(frames),
        "-f", "rawvideo",
        "-pix_fmt", decode_pix_fmt,
        "-",
    ]
    raw = subprocess.check_output(cmd)
    arr = array.array("H" if is_10bit else "B")
    arr.frombytes(raw)

    y_size = w * h
    uv_w = w // 2
    uv_h = h if is_422 else h // 2
    uv_size = uv_w * uv_h
    frame_elems = y_size + 2 * uv_size
    n_frames = len(arr) // frame_elems
    if n_frames == 0:
        raise RuntimeError(f"Decoded 0 frames from {path} at ss={ss}")

    y_vals = array.array(arr.typecode)
    u_vals = array.array(arr.typecode)
    v_vals = array.array(arr.typecode)
    for f in range(n_frames):
        base = f * frame_elems
        y_vals.extend(arr[base : base + y_size])
        u_vals.extend(arr[base + y_size : base + y_size + uv_size])
        v_vals.extend(arr[base + y_size + uv_size : base + frame_elems])

    print(f"=== {path} ===")
    print(
        f"  stream: {info.get('codec_name')} ({info.get('profile')}), {w}x{h} @ {info.get('r_frame_rate')}, "
        f"pix_fmt={src_pix_fmt}, decoded={n_frames}f as {decode_pix_fmt}"
    )
    for name, plane, pw in [("Y", y_vals, w), ("U", u_vals, uv_w), ("V", v_vals, uv_w)]:
        uniq, mod4, fine, coarse, step1_8bit = analyze_plane(plane, pw, is_10bit)
        if is_10bit:
            total = len(plane)
            non_m4_pct = 100.0 * (total - mod4[0]) / total
            nz = fine + coarse
            fine_pct = 100.0 * fine / nz if nz else 0.0
            coarse_pct = 100.0 * coarse / nz if nz else 0.0
            print(
                f"  {name}: unique={uniq}/1024 | mod4={mod4} (non-mult-of-4={non_m4_pct:.2f}%)"
                f" | steps: fine(1..3)={fine_pct:.2f}%, coarse(>=4)={coarse_pct:.2f}%"
            )
        else:
            nz = step1_8bit + coarse
            s1_pct = 100.0 * step1_8bit / nz if nz else 0.0
            print(
                f"  {name}: unique={uniq}/256 | 8-bit step==1: {s1_pct:.2f}% (10-bit fine 1..3 = 0.00%)"
            )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("clips", nargs="+", help="One or more MP4/MOV clip paths")
    parser.add_argument("--ss", type=float, default=1.0, help="Start timestamp in seconds (default: 1.0)")
    parser.add_argument("--frames", type=int, default=3, help="Number of frames to analyze (default: 3)")
    args = parser.parse_args()

    for clip in args.clips:
        analyze_clip(clip, args.ss, args.frames)


if __name__ == "__main__":
    sys.exit(main())
