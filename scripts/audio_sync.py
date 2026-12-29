#!/usr/bin/env python3
"""Analyze music downbeat/BPM, render beat-synced mix with tactile SFX, and losslessly mux.

Subcommands:
  analyze  - Detect source BPM & strongest downbeat near a cue timestamp
  mix      - Time-stretch music via rubberband pre-roll, add cosine fades + SFX, output WAV
  mux      - Stream-copy video (-c:v copy) and attach mixed AAC 256k audio (+faststart)
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
import subprocess as sp
import sys


def _require_numpy_scipy():
    import numpy as np
    from scipy import signal as sig
    from scipy.io import wavfile
    return np, sig, wavfile


def cmd_analyze(args: argparse.Namespace) -> int:
    np, sig, _ = _require_numpy_scipy()
    sr = 24000
    raw = sp.check_output([
        "ffmpeg", "-loglevel", "error", "-i", str(args.input),
        "-ac", "1", "-ar", str(sr), "-f", "f32le", "-",
    ])
    x = np.frombuffer(raw, dtype=np.float32)
    dur = len(x) / sr
    if dur < 4.0:
        print("Error: audio shorter than 4 seconds", file=sys.stderr)
        return 1

    # 10 ms RMS onset envelope
    hop = 240
    frames = len(x) // hop
    env = np.sqrt(np.mean(x[: frames * hop].reshape(frames, hop) ** 2, axis=1) + 1e-12)
    onset = np.maximum(0.0, np.diff(env, prepend=env[0]))

    # Autocorrelation BPM scan (80..125 BPM)
    fps = sr / hop
    scores = []
    for bpm in np.arange(80.0, 125.5, 0.5):
        lag = int(round((60.0 / bpm) * fps))
        if lag >= len(onset):
            continue
        score = float(np.dot(onset[lag:], onset[:-lag]))
        scores.append((score, float(bpm)))
    scores.sort(reverse=True)
    src_bpm = scores[0][1]
    target_bpm = float(args.target_bpm)
    tempo = target_bpm / src_bpm

    # Pick strongest beat peak within +-3 s of cue
    cue = float(args.cue)
    lo = max(0, int((cue - 3.0) * fps))
    hi = min(len(onset) - 1, int((cue + 3.0) * fps))
    # Smooth slightly toward 4-beat bar energy
    beat_hop = max(1, int(round((60.0 / src_bpm) * fps)))
    best_idx = lo
    best_score = -1.0
    for idx in range(lo, hi + 1):
        bar_hits = [float(onset[k]) for k in range(idx, min(len(onset), idx + beat_hop * 32), beat_hop * 4)]
        sc = float(onset[idx]) * 1.3 + float(np.mean(bar_hits)) * 2.0
        if sc > best_score:
            best_score = sc
            best_idx = idx

    downbeat = best_idx / fps
    start_pad = max(0.0, downbeat - 2.5 * tempo)
    trim_lead = (downbeat - start_pad) / tempo
    remaining = (dur - downbeat) / tempo

    report = {
        "input": str(args.input),
        "duration_sec": round(dur, 3),
        "src_bpm": round(src_bpm, 2),
        "target_bpm": target_bpm,
        "tempo_factor": round(tempo, 4),
        "downbeat_sec": round(downbeat, 3),
        "start_pad_sec": round(start_pad, 3),
        "trim_lead_sec": round(trim_lead, 3),
        "remaining_after_stretch_sec": round(remaining, 3),
    }
    print(json.dumps(report, indent=2))
    return 0


def build_music_track(
    src_music: Path,
    dur: float,
    hz: int,
    start_pad: float,
    tempo: float,
    trim_lead: float,
    gain_db: float,
    fade_in_ms: float,
    fade_out_sec: float,
):
    np, _, _ = _require_numpy_scipy()
    n_samples = int(round(hz * dur))
    cmd = [
        "ffmpeg", "-loglevel", "error", "-y",
        "-i", str(src_music),
        "-af", (
            f"atrim=start={start_pad:.4f},asetpts=PTS-STARTPTS,"
            f"volume={gain_db:.2f}dB,aresample={hz},"
            f"rubberband=tempo={tempo:.6f}:pitch=1:channels=together:"
            f"pitchq=quality:transients=crisp,"
            f"atrim=start={trim_lead:.4f},asetpts=PTS-STARTPTS"
        ),
        "-ac", "2", "-ar", str(hz), "-f", "f32le", "-",
    ]
    raw = sp.check_output(cmd)
    audio = np.frombuffer(raw, dtype=np.float32).reshape(-1, 2)[:n_samples].astype(np.float64)
    if audio.shape[0] < n_samples:
        raise ValueError(f"Music too short after trim/stretch: got {audio.shape[0]/hz:.2f}s, need {dur:.2f}s")

    # Raised-cosine fade-in eliminates mid-waveform start click without softening kick/clap
    fi_n = max(1, int(hz * (fade_in_ms * 0.001)))
    fi_n = min(fi_n, n_samples)
    audio[:fi_n] *= (0.5 * (1.0 - np.cos(np.pi * np.arange(fi_n) / fi_n)))[:, None]

    # Cosine-power fade-out matching outro fade-to-black
    fo_n = min(n_samples, max(2, int(hz * fade_out_sec)))
    audio[-fo_n:] *= (np.cos(0.5 * np.pi * np.arange(fo_n) / (fo_n - 1)) ** 1.35)[:, None]
    audio[-1] = 0.0
    return audio


def build_sfx_track(dur: float, hz: int, cues: dict):
    np, sig, _ = _require_numpy_scipy()
    n_samples = int(round(hz * dur))
    sfx = np.zeros((n_samples, 2), dtype=np.float64)
    rng = np.random.default_rng(int(cues.get("seed", 42)))

    def layer(buf, t_sec: float, peak: float, pan: float) -> None:
        i = round(t_sec * hz)
        if i < 0 or i >= n_samples or len(buf) == 0:
            return
        mx = float(np.max(np.abs(buf)))
        if mx <= 1e-12:
            return
        buf = buf * (peak / mx)
        j = min(len(buf), n_samples - i)
        sfx[i : i + j] += buf[:j, None] * np.sqrt([max(0.0, 1.0 - pan), max(0.0, 1.0 + pan)])

    def band_noise(t, lo: float, hi: float):
        sos = sig.butter(2, [lo, hi], fs=hz, btype="bandpass", output="sos")
        return sig.sosfilt(sos, rng.standard_normal(len(t)))

    def slide(cue: float, duration: float = 0.50, level: float = 0.040, pan: float = 0.17) -> None:
        t = np.arange(max(1, round(duration * hz))) / hz
        y = (
            band_noise(t, 140, 1050) * np.exp(-((t / duration - 0.59) / 0.17) ** 2)
            + 0.04 * band_noise(t, 1300, 4500) * np.exp(-((t / duration - 0.48) / 0.21) ** 2)
        )
        layer(y, cue - duration * 0.57, level, pan)

    def snap(cue: float, level: float = 0.064) -> None:
        for j, (freq, decay, delay, amp) in enumerate([
            (1800, 0.010, 0.000, 0.79),
            (570, 0.019, 0.007, 0.48),
            (2400, 0.012, 0.054, 0.67),
            (700, 0.020, 0.063, 0.51),
            (4100, 0.007, 0.071, 0.22),
        ]):
            t = np.arange(max(1, round(0.12 * hz))) / hz
            y = band_noise(t, freq * 0.51, freq * 1.6) * np.exp(-t / decay) * (1.0 - np.exp(-t * 6500.0))
            layer(y, cue + delay, level * amp, -0.17 + 0.11 * j)

    # Defaults follow standard 2.5 s bar cuts when cues omitted
    slides = cues.get("slides", [t for t in [x * 2.5 for x in range(1, int(dur / 2.5))] if t < dur - 2.0])
    for t in slides:
        slide(float(t), 0.54, 0.040)

    for j, t in enumerate(cues.get("snaps", [0.08, 3.76, max(0.0, dur - 3.54)])):
        slide(float(t) + 0.12, 0.26, 0.042, (-1) ** j * 0.29)
        snap(float(t) + 0.11, 0.062)

    for ft in cues.get("film_advance", []):
        for j in range(16):
            t = np.arange(int(0.044 * hz)) / hz
            layer(band_noise(t, 630, 3400) * np.exp(-t / 0.009), float(ft) + 0.067 * j, 0.028 * (1.0 - j / 19.0), 0.2)

    for st in cues.get("sparkles", [max(0.0, dur - 2.75)]):
        for j in range(7):
            t = np.arange(int(0.125 * hz)) / hz
            layer(band_noise(t, 2600, 6600) * np.sin(np.pi * t / 0.125) ** 3, float(st) + j * 0.105, 0.009, -0.22 + j * 0.069)

    return sfx


def cmd_mix(args: argparse.Namespace) -> int:
    np, _, wavfile = _require_numpy_scipy()
    hz = 48000
    cues = json.loads(args.cues.read_text(encoding="utf-8")) if args.cues and args.cues.exists() else {}

    music = build_music_track(
        src_music=args.music,
        dur=args.duration,
        hz=hz,
        start_pad=args.start_pad,
        tempo=args.tempo,
        trim_lead=args.trim_lead,
        gain_db=args.music_gain_db,
        fade_in_ms=args.fade_in_ms,
        fade_out_sec=args.fade_out_sec,
    )
    sfx = build_sfx_track(args.duration, hz, cues) if not args.no_sfx else np.zeros_like(music)
    mix = music * 1.05 + sfx * args.sfx_gain
    peak = float(np.max(np.abs(mix)))
    if peak >= 0.985:
        mix *= 0.95 / peak
        peak = float(np.max(np.abs(mix)))
    args.out.parent.mkdir(parents=True, exist_ok=True)
    wavfile.write(args.out, hz, np.int16(np.round(np.clip(mix, -1.0, 1.0) * 32767.0)))
    print(f"Wrote {args.out} ({args.duration:.2f}s @ {hz} Hz, peak={peak:.4f}, {20*math.log10(max(peak, 1e-6)):.2f} dBFS)")
    return 0


def cmd_mux(args: argparse.Namespace) -> int:
    if len(args.inputs) != len(args.outputs):
        print("Error: --inputs and --outputs counts must match", file=sys.stderr)
        return 1
    for src, dst in zip(args.inputs, args.outputs):
        dst.parent.mkdir(parents=True, exist_ok=True)
        cmd = [
            "ffmpeg", "-v", "error", "-y",
            "-i", str(src), "-i", str(args.audio),
            "-map", "0:v", "-map", "1:a",
            "-c:v", "copy", "-c:a", "aac", "-b:a", args.bitrate,
            "-movflags", "+faststart",
        ]
        if args.title:
            cmd += ["-metadata", f"title={args.title}"]
        cmd.append(str(dst))
        sp.check_call(cmd)
        print(f"Muxed {dst}")
    return 0


def parse_args() -> argparse.Namespace:
    ap = argparse.ArgumentParser(description="SijoEdit music beat-sync, tactile SFX synth, and lossless mux.")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_an = sub.add_parser("analyze", help="Detect source BPM and strongest downbeat near --cue.")
    p_an.add_argument("--input", required=True, type=Path)
    p_an.add_argument("--cue", type=float, default=0.0, help="Desired approximate start timestamp in seconds.")
    p_an.add_argument("--target-bpm", type=float, default=96.0)
    p_an.set_defaults(func=cmd_analyze)

    p_mx = sub.add_parser("mix", help="Render beat-synced music + tactile SFX WAV.")
    p_mx.add_argument("--music", required=True, type=Path)
    p_mx.add_argument("--out", required=True, type=Path)
    p_mx.add_argument("--duration", required=True, type=float)
    p_mx.add_argument("--start-pad", type=float, default=0.0)
    p_mx.add_argument("--tempo", type=float, default=1.0)
    p_mx.add_argument("--trim-lead", type=float, default=0.0)
    p_mx.add_argument("--music-gain-db", type=float, default=-5.0)
    p_mx.add_argument("--sfx-gain", type=float, default=0.85)
    p_mx.add_argument("--fade-in-ms", type=float, default=12.0)
    p_mx.add_argument("--fade-out-sec", type=float, default=2.0)
    p_mx.add_argument("--cues", type=Path, default=None)
    p_mx.add_argument("--no-sfx", action="store_true")
    p_mx.set_defaults(func=cmd_mix)

    p_mu = sub.add_parser("mux", help="Losslessly attach mixed audio to Master/Share MP4s.")
    p_mu.add_argument("--audio", required=True, type=Path)
    p_mu.add_argument("--inputs", nargs="+", required=True, type=Path)
    p_mu.add_argument("--outputs", nargs="+", required=True, type=Path)
    p_mu.add_argument("--bitrate", default="256k")
    p_mu.add_argument("--title", default="")
    p_mu.set_defaults(func=cmd_mux)
    return ap.parse_args()


def main() -> int:
    args = parse_args()
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
