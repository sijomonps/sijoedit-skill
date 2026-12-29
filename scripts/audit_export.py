#!/usr/bin/env python3
"""Verify exported SijoEdit MP4s (stdlib + ffmpeg/ffprobe only) and audit source coverage.

Subcommands:
  verify    - Probe streams, run full -xerror decode, check EBU R128 loudness & silences, optional QA sheet
  coverage  - Confirm source files appear in the edit and write a human-readable timestamp map
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import subprocess as sp
import sys


def probe_json(path: Path) -> dict:
    out = sp.check_output([
        "ffprobe", "-v", "error", "-print_format", "json",
        "-show_format", "-show_streams", str(path),
    ])
    return json.loads(out.decode("utf-8"))


def check_one(path: Path, expected_dur: float | None, tol: float, lufs_lo: float, lufs_hi: float, max_peak: float) -> list[str]:
    issues: list[str] = []
    if not path.exists() or path.stat().st_size == 0:
        return [f"Missing or empty file: {path}"]

    meta = probe_json(path)
    streams = meta.get("streams", [])
    v = next((s for s in streams if s.get("codec_type") == "video"), None)
    a = next((s for s in streams if s.get("codec_type") == "audio"), None)
    fmt_dur = float(meta.get("format", {}).get("duration", 0.0))

    print(f"=== {path.name} ({path.stat().st_size / (1024 * 1024):.1f} MB) ===")
    if v:
        print(f"  video: {v.get('codec_name')} {v.get('width')}x{v.get('height')} {v.get('pix_fmt')} fps={v.get('r_frame_rate')} frames={v.get('nb_frames')} dur={v.get('duration')}")
    else:
        issues.append(f"{path.name}: missing video stream")
    if a:
        print(f"  audio: {a.get('codec_name')} {a.get('sample_rate')}Hz {a.get('channels')}ch frames={a.get('nb_frames')} dur={a.get('duration')}")
    else:
        issues.append(f"{path.name}: missing audio stream")

    if expected_dur is not None and abs(fmt_dur - expected_dur) > tol:
        issues.append(f"{path.name}: duration {fmt_dur:.3f}s != expected {expected_dur:.3f}s (±{tol:.3f}s)")

    # Full decode integrity check
    proc = sp.run(["ffmpeg", "-v", "error", "-xerror", "-i", str(path), "-f", "null", "-"], capture_output=True, text=True)
    if proc.returncode != 0:
        issues.append(f"{path.name}: decode failed: {proc.stderr.strip()}")
    else:
        print("  decode: OK")

    # EBU R128 loudness & silence check
    if a:
        r = sp.run([
            "ffmpeg", "-hide_banner", "-i", str(path), "-vn",
            "-af", "ebur128=peak=true,silencedetect=noise=-55dB:d=0.7",
            "-f", "null", "-",
        ], capture_output=True, text=True)
        txt = r.stderr
        m_i = re.findall(r"\bI:\s+([-0-9.]+)\s+LUFS", txt)
        m_lra = re.findall(r"\bLRA:\s+([0-9.]+)\s+LU", txt)
        m_pk = re.findall(r"\bPeak:\s+([-0-9.]+)\s+dBFS", txt)
        silences = re.findall(r"silence_start:\s*([0-9.]+)", txt)
        if m_i:
            lufs = float(m_i[-1])
            lra = float(m_lra[-1]) if m_lra else 0.0
            pk = float(m_pk[-1]) if m_pk else 0.0
            print(f"  loudness: {lufs:.1f} LUFS  LRA: {lra:.1f} LU  true peak: {pk:.1f} dBFS  silences: {len(silences)}")
            if not (lufs_lo <= lufs <= lufs_hi):
                issues.append(f"{path.name}: loudness {lufs:.1f} LUFS outside [{lufs_lo}, {lufs_hi}]")
            if pk > max_peak:
                issues.append(f"{path.name}: true peak {pk:.1f} dBFS exceeds {max_peak:.1f} dBFS")
            if silences:
                issues.append(f"{path.name}: detected silence gap(s) at {silences}")
        else:
            issues.append(f"{path.name}: could not parse ebur128 output")
    return issues


def make_sheet(video: Path, sheet: Path, fps: float, cols: int, rows: int) -> None:
    sheet.parent.mkdir(parents=True, exist_ok=True)
    vf = (
        f"fps={fps},scale=270:480,"
        f"drawtext=text='%{{pts\\:hms}}':x=8:y=8:fontsize=20:fontcolor=white:box=1:boxcolor=black@0.65,"
        f"tile={cols}x{rows}"
    )
    sp.check_call(["ffmpeg", "-loglevel", "error", "-y", "-i", str(video), "-vf", vf, "-frames:v", "1", "-q:v", "2", str(sheet)])
    print(f"Wrote contact sheet: {sheet}")


def cmd_verify(args: argparse.Namespace) -> int:
    all_issues: list[str] = []
    for p in args.files:
        all_issues.extend(check_one(p, args.duration, args.tol, args.lufs_min, args.lufs_max, args.max_peak))
    if args.sheet and args.files:
        # Auto-fit grid for ~target duration
        dur = args.duration or float(probe_json(args.files[0]).get("format", {}).get("duration", 30.0))
        tiles = args.cols * args.rows
        fps = max(0.05, tiles / max(1.0, dur))
        make_sheet(args.files[0], args.sheet, fps, args.cols, args.rows)
    if args.frames and args.files:
        out_dir = args.frames_dir or Path("work")
        out_dir.mkdir(parents=True, exist_ok=True)
        for ts in [s.strip() for s in args.frames.split(",") if s.strip()]:
            dst = out_dir / f"verify_{float(ts):.2f}s.jpg"
            sp.check_call(["ffmpeg", "-loglevel", "error", "-y", "-ss", str(ts), "-i", str(args.files[0]), "-frames:v", "1", "-q:v", "2", str(dst)])
            print(f"Wrote spot frame: {dst}")
    if all_issues:
        print("\nVerification issues:", file=sys.stderr)
        for item in all_issues:
            print(f"  - {item}", file=sys.stderr)
        return 1
    print("\nAll checks passed.")
    return 0


def cmd_coverage(args: argparse.Namespace) -> int:
    data = json.loads(args.report.read_text(encoding="utf-8"))
    missing = {}
    lines = ["Source Coverage Map", ""]
    for kind in ("photos", "videos"):
        items = data.get(kind, [])
        used = data.get("used", {}).get(kind, {})
        miss = [it for it in items if not used.get(it)]
        if miss:
            missing[kind] = miss
        lines.append(f"{kind.upper()} ({len(items) - len(miss)}/{len(items)} used)")
        for it in items:
            times = sorted(used.get(it, []))
            fmt = ", ".join(f"{int(t // 60)}:{t % 60:04.1f}" for t in times) if times else "UNUSED"
            lines.append(f"  {Path(it).name}  ->  {fmt}")
        lines.append("")
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text("\n".join(lines), encoding="utf-8")
        print(f"Wrote {args.out}")
    else:
        print("\n".join(lines))
    if args.strict and missing:
        print(f"Missing sources: {missing}", file=sys.stderr)
        return 1
    return 0


def parse_args() -> argparse.Namespace:
    ap = argparse.ArgumentParser(description="Verify SijoEdit MP4 exports and audit source coverage.")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_v = sub.add_parser("verify", help="Verify video/audio specs, decode integrity, loudness, and silences.")
    p_v.add_argument("files", nargs="+", type=Path)
    p_v.add_argument("--duration", type=float, default=None, help="Expected duration in seconds.")
    p_v.add_argument("--tol", type=float, default=0.05)
    p_v.add_argument("--lufs-min", type=float, default=-18.5)
    p_v.add_argument("--lufs-max", type=float, default=-13.0)
    p_v.add_argument("--max-peak", type=float, default=-1.0)
    p_v.add_argument("--sheet", type=Path, default=None, help="Optional contact sheet output JPEG.")
    p_v.add_argument("--cols", type=int, default=6)
    p_v.add_argument("--rows", type=int, default=6)
    p_v.add_argument("--frames", default="", help="Comma-separated timestamps to extract as JPEG spot checks.")
    p_v.add_argument("--frames-dir", type=Path, default=None)
    p_v.set_defaults(func=cmd_verify)

    p_c = sub.add_parser("coverage", help="Audit source usage map and write Sources.txt.")
    p_c.add_argument("--report", required=True, type=Path)
    p_c.add_argument("--out", type=Path, default=None)
    p_c.add_argument("--strict", action="store_true")
    p_c.set_defaults(func=cmd_coverage)
    return ap.parse_args()


def main() -> int:
    args = parse_args()
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
