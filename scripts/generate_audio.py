#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Synthesizes neural documentary narration (zh-CN-YunyangNeural),
generates millisecond-synced SRT & ASS subtitles,
composes a restrained low-register documentary ambient score (D minor),
and mixes/masters the final broadcast stereo soundtrack (-14 LUFS).
"""

import asyncio
import json
import math
import os
import re
import subprocess
import wave
from pathlib import Path

import edge_tts
import numpy as np

from script_data import BEATS, CHAPTERS

ROOT = Path("/home/antigravity/urumqi-2009-documentary")
AUDIO_DIR = ROOT / "build" / "audio"
LINES_DIR = AUDIO_DIR / "lines"
OUTPUT_DIR = ROOT / "output"

SR = 48000
VOICE = "zh-CN-YunyangNeural"
RATE_NORMAL = "-14%"
RATE_SLOW = "-20%"
PITCH_NORMAL = "-2Hz"
PITCH_SLOW = "-3Hz"


def run_cmd(cmd):
    res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    if res.returncode != 0:
        raise RuntimeError(f"Command failed: {' '.join(cmd)}\n{res.stderr}")
    return res.stdout.strip()


def split_subtitle_clauses(text: str, max_len: int = 24):
    """Split a Chinese narration sentence into balanced subtitle chunks (<= max_len chars)."""
    # Split first by strong punctuation while keeping punctuation attached
    parts = re.split(r"(?<=[。！？；：，——])", text)
    parts = [p.strip() for p in parts if p.strip()]
    chunks = []
    buf = ""
    for p in parts:
        # Remove trailing punctuation only if splitting? Keep natural punctuation, remove trailing comma at line end if clean
        if not buf:
            buf = p
        elif len(buf) + len(p) <= max_len:
            buf += p
        else:
            chunks.append(buf)
            buf = p
    if buf:
        chunks.append(buf)

    # Further split any still-long chunk near midpoint
    final_chunks = []
    for c in chunks:
        if len(c) <= max_len + 4:
            final_chunks.append(c)
        else:
            n = math.ceil(len(c) / max_len)
            step = math.ceil(len(c) / n)
            for i in range(0, len(c), step):
                sub = c[i : i + step].strip()
                if sub:
                    final_chunks.append(sub)
    # Clean trailing punctuation slightly for documentary subtitle elegance
    cleaned = []
    for c in final_chunks:
        c2 = re.sub(r"[，、；：]+$", "", c).strip()
        if c2:
            cleaned.append(c2)
    return cleaned if cleaned else [text]


async def synth_one_line(idx: int, beat_id: str, text: str, slow: bool):
    mp3_path = LINES_DIR / f"{idx:03d}_{beat_id}.mp3"
    wav_path = LINES_DIR / f"{idx:03d}_{beat_id}.wav"
    if not wav_path.exists():
        rate = RATE_SLOW if slow else RATE_NORMAL
        pitch = PITCH_SLOW if slow else PITCH_NORMAL
        for attempt in range(4):
            try:
                comm = edge_tts.Communicate(text, voice=VOICE, rate=rate, pitch=pitch)
                await comm.save(str(mp3_path))
                break
            except Exception as e:
                if attempt == 3:
                    raise
                await asyncio.sleep(1.5 * (attempt + 1))
        # Decode to 48kHz mono 16-bit PCM WAV and trim extreme trailing silence gently
        run_cmd([
            "ffmpeg", "-y", "-i", str(mp3_path),
            "-af", "silenceremove=start_periods=1:start_threshold=-50dB:start_silence=0.05,areverse,silenceremove=start_periods=1:start_threshold=-50dB:start_silence=0.08,areverse",
            "-ar", str(SR), "-ac", "1", "-c:a", "pcm_s16le",
            str(wav_path),
        ])
    # Read samples
    with wave.open(str(wav_path), "rb") as wf:
        frames = wf.readframes(wf.getnframes())
        samples = np.frombuffer(frames, dtype=np.int16).astype(np.float32) / 32768.0
    return samples


def format_srt_time(sec: float) -> str:
    ms = int(round(max(0.0, sec) * 1000))
    h = ms // 3600000
    m = (ms % 3600000) // 60000
    s = (ms % 60000) // 1000
    rem = ms % 1000
    return f"{h:02d}:{m:02d}:{s:02d},{rem:03d}"


def format_ass_time(sec: float) -> str:
    cs = int(round(max(0.0, sec) * 100))
    h = cs // 360000
    m = (cs % 360000) // 6000
    s = (cs % 6000) // 100
    rem = cs % 100
    return f"{h:d}:{m:02d}:{s:02d}.{rem:02d}"


def build_ambient_score(total_sec: float, timeline: list, voice_mono: np.ndarray) -> np.ndarray:
    """
    Synthesizes a warm, restrained, non-fatiguing stereo documentary score in D minor:
    - Low bowed cello harmonic pad with slow breathing LFO
    - Sparse felt-piano meditative single notes with soft reverb
    - Gentle low-frequency pulse on chapter entries
    - Subtle dynamic ducking under active voiceover
    """
    n_samples = int(math.ceil(total_sec * SR))
    t = np.arange(n_samples, dtype=np.float32) / SR

    # Chapter boundaries for musical phrasing
    ch_starts = {}
    for b in timeline:
        ch = b["chapter"]
        if ch not in ch_starts:
            ch_starts[ch] = b["start"]

    # Chord progression roots (D minor / Dorian palette: D2, Bb1, C2, A1, G1, F2)
    # Slow 16-second harmonic movement
    chord_len = 16.0
    progression = [
        (73.42, 110.00, 146.83, 174.61),  # Dm: D2, A2, D3, F3
        (65.41, 110.00, 130.81, 164.81),  # C/A color: C2, A2, C3, E3
        (58.27, 87.31,  116.54, 146.83),  # Bbmaj7: Bb1, F2, Bb2, D3
        (55.00, 82.41,  110.00, 164.81),  # A5/m: A1, E2, A2, E3
        (73.42, 110.00, 146.83, 164.81),  # Dsus2: D2, A2, D3, E3
        (61.74, 98.00,  146.83, 174.61),  # Gm/B color -> G2, D3, F3
    ]

    pad_L = np.zeros(n_samples, dtype=np.float32)
    pad_R = np.zeros(n_samples, dtype=np.float32)

    num_chords = int(math.ceil(total_sec / chord_len))
    fade_s = int(3.2 * SR)

    for ci in range(num_chords):
        st_s = int(ci * chord_len * SR)
        ed_s = min(n_samples, int((ci + 1) * chord_len * SR) + fade_s)
        seg_len = ed_s - st_s
        if seg_len <= 0:
            continue
        tt = np.arange(seg_len, dtype=np.float32) / SR
        env = np.ones(seg_len, dtype=np.float32)
        f_in = min(fade_s, seg_len // 2)
        f_out = min(fade_s, seg_len // 2)
        env[:f_in] = 0.5 * (1.0 - np.cos(np.pi * np.arange(f_in) / f_in))
        env[-f_out:] = 0.5 * (1.0 + np.cos(np.pi * np.arange(f_out) / f_out))

        # Slight breathing modulation
        breath = 0.85 + 0.15 * np.sin(2.0 * np.pi * 0.11 * tt + ci * 0.7)
        freqs = progression[ci % len(progression)]
        sig_l = np.zeros(seg_len, dtype=np.float32)
        sig_r = np.zeros(seg_len, dtype=np.float32)
        weights = [0.42, 0.28, 0.18, 0.12]
        for fi, (f0, w) in enumerate(zip(freqs, weights)):
            # Warm bowed cello tone: fundamental + subtle 2nd & 3rd harmonics, gentle detune across L/R
            det = 0.0018 if fi % 2 == 0 else -0.0016
            fl = f0 * (1.0 + det)
            fr = f0 * (1.0 - det)
            sig_l += w * (
                0.78 * np.sin(2 * np.pi * fl * tt)
                + 0.16 * np.sin(2 * np.pi * 2 * fl * tt + 0.4)
                + 0.06 * np.sin(2 * np.pi * 3 * fl * tt + 1.1)
            )
            sig_r += w * (
                0.78 * np.sin(2 * np.pi * fr * tt)
                + 0.16 * np.sin(2 * np.pi * 2 * fr * tt + 0.9)
                + 0.06 * np.sin(2 * np.pi * 3 * fr * tt + 0.2)
            )
        pad_L[st_s:ed_s] += sig_l * env * breath * 0.22
        pad_R[st_s:ed_s] += sig_r * env * breath * 0.22

    # Sparse felt-piano meditative single notes (D minor pentatonic upper register, soft & warm)
    piano_L = np.zeros(n_samples, dtype=np.float32)
    piano_R = np.zeros(n_samples, dtype=np.float32)
    notes_pool = [293.66, 329.63, 349.23, 440.00, 523.25, 587.33, 261.63, 220.00]
    rng = np.random.default_rng(20090705)
    t_cursor = 5.5
    note_idx = 0
    # Stop piano 10 seconds before the very end for solemn decay
    while t_cursor < total_sec - 10.0:
        # Determine chapter to subtly adjust density
        freq = notes_pool[(note_idx * 3 + int(rng.integers(0, 3))) % len(notes_pool)]
        dur = 5.2
        ns = int(dur * SR)
        st = int(t_cursor * SR)
        ed = min(n_samples, st + ns)
        actual = ed - st
        if actual > 100:
            tt = np.arange(actual, dtype=np.float32) / SR
            # Soft felt attack (35ms) + smooth exponential decay
            att = np.minimum(1.0, tt / 0.035)
            dec = np.exp(-tt * 0.95)
            tone = (
                0.80 * np.sin(2 * np.pi * freq * tt)
                + 0.15 * np.sin(2 * np.pi * 2 * freq * tt) * np.exp(-tt * 1.8)
                + 0.05 * np.sin(2 * np.pi * 3 * freq * tt) * np.exp(-tt * 2.8)
            ) * att * dec * 0.11
            pan = 0.35 + 0.30 * (note_idx % 2)
            piano_L[st:ed] += tone * (1.0 - pan)
            piano_R[st:ed] += tone * pan
            # Subtle warm echo tap at +0.42s and +0.86s
            for delay_s, gain in [(0.42, 0.30), (0.86, 0.16)]:
                dst = st + int(delay_s * SR)
                ded = min(n_samples, dst + actual)
                dlen = ded - dst
                if dlen > 0:
                    piano_L[dst:ded] += tone[:dlen] * pan * gain
                    piano_R[dst:ded] += tone[:dlen] * (1.0 - pan) * gain
        t_cursor += float(rng.uniform(4.4, 7.2))
        note_idx += 1

    # Subtle low-frequency chapter transition pulses (warm muffled sub pulse)
    pulse = np.zeros(n_samples, dtype=np.float32)
    for ch_num, ch_t in ch_starts.items():
        if ch_num == 1:
            continue
        st = max(0, int(ch_t * SR))
        dur_s = int(2.4 * SR)
        ed = min(n_samples, st + dur_s)
        actual = ed - st
        if actual > 100:
            tt = np.arange(actual, dtype=np.float32) / SR
            p_env = np.minimum(1.0, tt / 0.08) * np.exp(-tt * 1.6)
            pulse[st:ed] += np.sin(2 * np.pi * 55.0 * tt) * p_env * 0.16

    bgm_L = pad_L + piano_L + pulse
    bgm_R = pad_R + piano_R + pulse

    # Master fade-in (3s) and solemn fade-out (leaving last 3.0s completely silent)
    fade_in_n = min(n_samples, int(3.0 * SR))
    bgm_L[:fade_in_n] *= np.linspace(0.0, 1.0, fade_in_n, dtype=np.float32)
    bgm_R[:fade_in_n] *= np.linspace(0.0, 1.0, fade_in_n, dtype=np.float32)

    silence_tail = int(3.0 * SR)
    fade_out_n = int(5.0 * SR)
    fo_end = max(0, n_samples - silence_tail)
    fo_start = max(0, fo_end - fade_out_n)
    if fo_end > fo_start:
        ramp = np.linspace(1.0, 0.0, fo_end - fo_start, dtype=np.float32)
        bgm_L[fo_start:fo_end] *= ramp
        bgm_R[fo_start:fo_end] *= ramp
    bgm_L[fo_end:] = 0.0
    bgm_R[fo_end:] = 0.0

    # Gentle dynamic ducking based on smoothed voice RMS envelope
    v_len = min(n_samples, len(voice_mono))
    env_v = np.zeros(n_samples, dtype=np.float32)
    env_v[:v_len] = np.abs(voice_mono[:v_len])
    # Downsample to 20 Hz envelope, smooth, interpolate back
    hop = SR // 20
    n_hops = int(math.ceil(n_samples / hop))
    padded = np.pad(env_v, (0, n_hops * hop - n_samples))
    hop_rms = np.sqrt(np.mean(padded.reshape(n_hops, hop) ** 2, axis=1))
    # Moving average over ~0.8s (16 hops)
    kernel = np.ones(16, dtype=np.float32) / 16.0
    smooth_rms = np.convolve(hop_rms, kernel, mode="same")
    speech_active = np.clip(smooth_rms / 0.025, 0.0, 1.0)
    # Gain: 1.0 during silence/pauses, 0.58 during speech (smooth subtle documentary ducking)
    duck_hop = 1.0 - 0.42 * speech_active
    duck = np.repeat(duck_hop, hop)[:n_samples]

    bgm_L *= duck * 0.42
    bgm_R *= duck * 0.42

    return np.stack([bgm_L, bgm_R], axis=1)


async def main():
    AUDIO_DIR.mkdir(parents=True, exist_ok=True)
    LINES_DIR.mkdir(parents=True, exist_ok=True)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    voice_parts = []
    timeline = []
    subtitles = []

    cursor_sec = 0.0
    line_global_idx = 0

    print("Synthesizing neural voiceover lines...")
    for beat in BEATS:
        beat_start = cursor_sec
        pb = float(beat.get("pause_before", 0.0))
        if pb > 0:
            voice_parts.append(np.zeros(int(round(pb * SR)), dtype=np.float32))
            cursor_sec += pb

        if beat.get("silent_duration"):
            sd = float(beat["silent_duration"])
            voice_parts.append(np.zeros(int(round(sd * SR)), dtype=np.float32))
            cursor_sec += sd
        else:
            for item in beat["lines"]:
                line_global_idx += 1
                samples = await synth_one_line(line_global_idx, beat["id"], item["text"], item.get("slow", False))
                dur = len(samples) / SR
                line_start = cursor_sec
                voice_parts.append(samples)
                cursor_sec += dur

                # Distribute subtitle chunks proportionally by character count across this line's exact audio duration
                chunks = split_subtitle_clauses(item["text"], max_len=24)
                total_c = sum(max(1, len(c)) for c in chunks)
                c_cursor = line_start
                for ci, ch_text in enumerate(chunks):
                    c_dur = dur * (max(1, len(ch_text)) / total_c)
                    subtitles.append({
                        "start": c_cursor,
                        "end": c_cursor + c_dur,
                        "text": ch_text,
                    })
                    c_cursor += c_dur

                pa = float(item.get("pause", 0.8))
                if pa > 0:
                    voice_parts.append(np.zeros(int(round(pa * SR)), dtype=np.float32))
                    cursor_sec += pa

        beat_end = cursor_sec
        timeline.append({
            "id": beat["id"],
            "segment": beat["segment"],
            "chapter": beat["chapter"],
            "visual": beat["visual"],
            "bg": beat["bg"],
            "scrim": beat["scrim"],
            "motion": beat["motion"],
            "timeline_date": beat["timeline_date"],
            "timeline_sub": beat["timeline_sub"],
            "timeline_pos": beat["timeline_pos"],
            "start": round(beat_start, 3),
            "end": round(beat_end, 3),
            "duration": round(beat_end - beat_start, 3),
        })
        print(f"  Beat {beat['id']:5s} [{beat_start:7.2f}s -> {beat_end:7.2f}s] ({beat_end - beat_start:5.2f}s)")

    voice_mono = np.concatenate(voice_parts)
    total_sec = len(voice_mono) / SR
    print(f"\nTotal documentary duration: {total_sec:.2f}s ({total_sec/60:.2f} min)")

    # Save timeline.json
    timeline_path = AUDIO_DIR / "timeline.json"
    with open(timeline_path, "w", encoding="utf-8") as f:
        json.dump({
            "total_duration": round(total_sec, 3),
            "chapters": CHAPTERS,
            "beats": timeline,
        }, f, ensure_ascii=False, indent=2)

    # Save SRT subtitles
    srt_path = OUTPUT_DIR / "2009_urumqi_documentary.zh-CN.srt"
    with open(srt_path, "w", encoding="utf-8") as f:
        for i, sub in enumerate(subtitles, 1):
            f.write(f"{i}\n")
            f.write(f"{format_srt_time(sub['start'])} --> {format_srt_time(sub['end'])}\n")
            f.write(f"{sub['text']}\n\n")

    # Save broadcast-styled ASS subtitles (Noto Sans CJK SC, subtle translucent box, bottom safe margin)
    ass_path = AUDIO_DIR / "subtitles.ass"
    ass_header = """[Script Info]
Title: 2009 Urumqi Documentary Subtitles
ScriptType: v4.00+
PlayResX: 1920
PlayResY: 1080
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: DocSub,Noto Sans CJK SC,38,&H00F2EFE9,&H00F2EFE9,&H78101316,&H96101316,0,0,0,0,100,100,1.2,0,3,10,0,2,120,120,46,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    with open(ass_path, "w", encoding="utf-8") as f:
        f.write(ass_header)
        for sub in subtitles:
            st = format_ass_time(sub["start"])
            ed = format_ass_time(sub["end"])
            txt = sub["text"].replace("\n", "\\N")
            f.write(f"Dialogue: 0,{st},{ed},DocSub,,0,0,0,,{txt}\n")

    print("Synthesizing restrained documentary ambient score...")
    bgm_stereo = build_ambient_score(total_sec, timeline, voice_mono)

    # Mix stereo: voice centered at comfortable headroom + subtle ambient score
    mix = np.zeros((len(voice_mono), 2), dtype=np.float32)
    mix[:, 0] = voice_mono * 0.88 + bgm_stereo[: len(voice_mono), 0]
    mix[:, 1] = voice_mono * 0.88 + bgm_stereo[: len(voice_mono), 1]
    mix = np.clip(mix, -0.98, 0.98)

    raw_mix_wav = AUDIO_DIR / "raw_mix.wav"
    pcm = (mix * 32767.0).astype(np.int16)
    with wave.open(str(raw_mix_wav), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())

    # Broadcast loudness normalization (-14 LUFS for YouTube) + clean gentle high-pass / de-mud EQ
    final_m4a = AUDIO_DIR / "final_audio.m4a"
    print("Mastering stereo soundtrack to YouTube -14 LUFS...")
    run_cmd([
        "ffmpeg", "-y", "-i", str(raw_mix_wav),
        "-af", "highpass=f=45,loudnorm=I=-14:TP=-1.5:LRA=11",
        "-c:a", "aac", "-b:a", "128k", "-ar", str(SR),
        str(final_m4a),
    ])
    print(f"Done! Final audio: {final_m4a} ({final_m4a.stat().st_size / (1024*1024):.2f} MB)")


if __name__ == "__main__":
    asyncio.run(main())
