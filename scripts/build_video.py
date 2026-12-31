#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Assembles the full 1080p 24fps historical documentary video:
- Layer 4: Slow Ken Burns documentary ambient backdrop with subtle dark archival scrim
- Layers 1–3: Crisp 1920x1080 transparent HTML/SVG timeline, 2D maps, charts & archival cards
- Smooth 0.55s transitions between beats + broadcast ASS subtitles + -14 LUFS stereo audio
- Encoded for crisp 1080p quality while staying safely under GitHub's 100 MB direct-push limit.
"""

import concurrent.futures
import json
import os
import subprocess
from pathlib import Path

ROOT = Path("/home/antigravity/urumqi-2009-documentary")
BG_DIR = ROOT / "assets" / "backgrounds"
AUDIO_DIR = ROOT / "build" / "audio"
OVERLAYS_DIR = ROOT / "build" / "overlays"
CLIPS_DIR = ROOT / "build" / "clips"
OUTPUT_DIR = ROOT / "output"

FPS = 24


def run_cmd(cmd):
    res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    if res.returncode != 0:
        raise RuntimeError(f"FFmpeg failed:\n{' '.join(cmd)}\n{res.stderr[-1500:]}")
    return res.stdout


def is_valid_clip(path: Path, expected_dur: float) -> bool:
    if not path.exists() or path.stat().st_size < 10000:
        return False
    res = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "default=noprint_wrappers=1:nokey=1", str(path)],
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
    )
    if res.returncode != 0 or not res.stdout.strip():
        return False
    try:
        return abs(float(res.stdout.strip()) - expected_dur) <= 0.5
    except ValueError:
        return False


def render_beat_clip(args):
    idx, beat, total_beats = args
    beat_id = beat["id"]
    dur = float(beat["duration"])
    bg_path = BG_DIR / f"{beat['bg']}.jpg"
    ov_path = OVERLAYS_DIR / f"overlay_{beat_id}.png"
    out_clip = CLIPS_DIR / f"clip_{idx:02d}_{beat_id}.mp4"

    if is_valid_clip(out_clip, dur):
        return idx, beat_id, out_clip

    scrim = float(beat["scrim"])
    motion = beat.get("motion", "zoom_in")

    # Smooth subtle drift via crop on slightly oversized 2064x1161 frame (silky smooth, fast CPU)
    if motion == "pan_right":
        crop_expr = f"crop=1920:1080:x='144*(t/{dur:.3f})':y='40'"
    elif motion == "pan_left":
        crop_expr = f"crop=1920:1080:x='144*(1-t/{dur:.3f})':y='40'"
    elif motion == "zoom_in":
        crop_expr = f"crop=1920:1080:x='72':y='81*(t/{dur:.3f})'"
    elif motion == "zoom_out":
        crop_expr = f"crop=1920:1080:x='72':y='81*(1-t/{dur:.3f})'"
    else:
        crop_expr = "crop=1920:1080:x='72':y='40'"

    fade_in = 0.8 if idx == 0 else 0.45
    fade_out = 2.0 if idx == total_beats - 1 else 0.45
    fade_out_st = max(0.0, dur - fade_out)

    filter_complex = (
        f"[0:v]scale=2064:1161:force_original_aspect_ratio=increase,"
        f"crop=2064:1161,{crop_expr},"
        f"eq=saturation=0.55:contrast=1.04:brightness=-0.04,"
        f"drawbox=x=0:y=0:w=1920:h=1080:color=black@{scrim:.2f}:t=fill[bg];"
        f"[1:v]format=rgba[ov];"
        f"[bg][ov]overlay=0:0:shortest=1,"
        f"fade=t=in:st=0:d={fade_in:.2f},"
        f"fade=t=out:st={fade_out_st:.3f}:d={fade_out:.2f},"
        f"format=yuv420p[vout]"
    )

    cmd = [
        "ffmpeg", "-y",
        "-loop", "1", "-framerate", str(FPS), "-t", f"{dur:.3f}", "-i", str(bg_path),
        "-loop", "1", "-framerate", str(FPS), "-t", f"{dur:.3f}", "-i", str(ov_path),
        "-filter_complex", filter_complex,
        "-map", "[vout]",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
        "-r", str(FPS), "-pix_fmt", "yuv420p",
        str(out_clip),
    ]
    run_cmd(cmd)
    return idx, beat_id, out_clip


def main():
    CLIPS_DIR.mkdir(parents=True, exist_ok=True)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    with open(AUDIO_DIR / "timeline.json", "r", encoding="utf-8") as f:
        tl = json.load(f)

    beats = tl["beats"]
    total_beats = len(beats)
    workers = max(2, min(4, (os.cpu_count() or 2)))
    print(f"Checking/rendering {total_beats} documentary clips at 1920x1080 @ {FPS}fps using {workers} workers...")

    tasks = [(i, b, total_beats) for i, b in enumerate(beats)]
    clip_paths = [None] * total_beats
    with concurrent.futures.ProcessPoolExecutor(max_workers=workers) as ex:
        for idx, bid, cpath in ex.map(render_beat_clip, tasks):
            clip_paths[idx] = cpath
            print(f"  [{idx+1:02d}/{total_beats}] Ready {cpath.name}")

    concat_list = CLIPS_DIR / "concat.txt"
    with open(concat_list, "w", encoding="utf-8") as f:
        for cp in clip_paths:
            f.write(f"file '{cp.resolve()}'\n")

    final_mp4 = OUTPUT_DIR / "2009_urumqi_documentary_1080p.mp4"
    ass_path = AUDIO_DIR / "subtitles.ass"
    audio_path = AUDIO_DIR / "final_audio.m4a"

    print("Concatenating scenes, burning synchronized ASS subtitles, and muxing mastered audio...")
    ass_escaped = str(ass_path).replace("\\", "/").replace(":", "\\:")
    cmd = [
        "ffmpeg", "-y",
        "-f", "concat", "-safe", "0", "-i", str(concat_list),
        "-i", str(audio_path),
        "-vf", f"ass='{ass_escaped}'",
        "-c:v", "libx264", "-preset", "fast", "-crf", "22",
        "-maxrate", "550k", "-bufsize", "1100k",
        "-g", "240", "-pix_fmt", "yuv420p",
        "-c:a", "copy",
        "-shortest",
        "-movflags", "+faststart",
        str(final_mp4),
    ]
    run_cmd(cmd)

    size_mb = final_mp4.stat().st_size / (1024 * 1024)
    print(f"\nDONE! Final documentary video: {final_mp4}")
    print(f"File size: {size_mb:.2f} MB")

    # Verify duration & streams via ffprobe
    probe = run_cmd([
        "ffprobe", "-v", "error",
        "-show_entries", "format=duration,size,bit_rate:stream=codec_type,codec_name,width,height,r_frame_rate",
        "-of", "json", str(final_mp4),
    ])
    print("Stream verification:", probe)


if __name__ == "__main__":
    main()
