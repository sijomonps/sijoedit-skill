#!/usr/bin/env python3
"""Prepare optical-flow slow-motion video frames and optional ONNX subject masks.

Manifest JSON schema:
{
  "shots": {
    "opener": {
      "source": "/path/to/clip.mp4",
      "in_sec": 3.0,
      "out_sec": 4.8,
      "out_frames": 75,
      "rotate_ccw": 0,
      "gamma": 1.0,
      "curve": "s_curve"
    }
  }
}
Curves: "linear", "ease_in", "ease_out", "s_curve".
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import json
from pathlib import Path
import sys

import cv2
import numpy as np

cv2.setNumThreads(1)


def remap_curve(z: float, curve: str) -> float:
    if curve == "ease_in":
        return 0.83 * z + 0.17 * (z ** 3)
    if curve == "ease_out":
        return 1.0 - (1.0 - z) ** 1.38
    if curve == "s_curve":
        return 0.9 * z + 0.1 * (z ** 4)
    return z


def prepare_shot(job: tuple[str, dict, Path, bool]) -> None:
    name, spec, out_root, force = job
    src = Path(spec["source"])
    a = float(spec["in_sec"])
    b = float(spec["out_sec"])
    n = int(spec["out_frames"])
    rot = int(spec.get("rotate_ccw", 0))
    gamma = float(spec.get("gamma", 1.0))
    curve = str(spec.get("curve", "linear"))

    folder = out_root / name
    folder.mkdir(parents=True, exist_ok=True)
    if not force and (folder / f"{n - 1}.jpg").exists():
        print(f"[skip] {name} ({n} frames cached)")
        return

    cap = cv2.VideoCapture(str(src))
    if not cap.isOpened():
        raise RuntimeError(f"Could not open video: {src}")
    cap.set(cv2.CAP_PROP_POS_MSEC, max(a - 0.25, 0.0) * 1000.0)

    lut = None
    if abs(gamma - 1.0) > 1e-3:
        lut = np.uint8(255.0 * (np.arange(256) / 255.0) ** gamma)

    buf: list[np.ndarray] = []
    times: list[float] = []
    while True:
        ret, im = cap.read()
        if not ret:
            break
        t = cap.get(cv2.CAP_PROP_POS_MSEC) * 0.001
        if t < a - 0.1:
            continue
        if rot == 1:
            im = cv2.rotate(im, cv2.ROTATE_90_COUNTERCLOCKWISE)
        elif rot == 2:
            im = cv2.rotate(im, cv2.ROTATE_180)
        elif rot == 3:
            im = cv2.rotate(im, cv2.ROTATE_90_CLOCKWISE)
        if lut is not None:
            im = cv2.LUT(im, lut)
        buf.append(im)
        times.append(t)
        if t > b + 0.03:
            break
    cap.release()

    if not buf:
        raise RuntimeError(f"No frames decoded for {name} from {src} [{a}..{b}]")

    if len(buf) == 1:
        for k in range(n):
            cv2.imwrite(str(folder / f"{k}.jpg"), buf[0], [cv2.IMWRITE_JPEG_QUALITY, 96])
        print(f"{name}: {n} frames (held single frame)")
        return

    h, w = buf[0].shape[:2]
    flow = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_FAST)
    scale = 450.0 / max(w, h)
    u, v = max(16, round(w * scale)), max(16, round(h * scale))
    grid = np.stack(np.meshgrid(np.arange(w, dtype=np.float32), np.arange(h, dtype=np.float32)), axis=2)

    prev = -1
    f_fwd = f_rev = None
    for k, z in enumerate(np.linspace(0.0, 1.0, n)):
        zp = remap_curve(float(z), curve)
        t = a + (b - a) * zp
        j = int(np.clip(np.searchsorted(times, t) - 1, 0, len(times) - 2))
        dt = max(1e-6, times[j + 1] - times[j])
        q = float(np.clip((t - times[j]) / dt, 0.0, 1.0))
        left, right = buf[j], buf[j + 1]
        if q < 0.065:
            im = left
        elif q > 0.935:
            im = right
        else:
            if prev != j:
                g1 = cv2.cvtColor(cv2.resize(left, (u, v), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2GRAY)
                g2 = cv2.cvtColor(cv2.resize(right, (u, v), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2GRAY)
                f_fwd = cv2.resize(flow.calc(g1, g2, None), (w, h)) * (w / u)
                f_rev = cv2.resize(flow.calc(g2, g1, None), (w, h)) * (w / u)
                prev = j
            warped_l = cv2.remap(left, grid - f_fwd * q, None, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
            warped_r = cv2.remap(right, grid - f_rev * (1.0 - q), None, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
            im = cv2.addWeighted(warped_l, 1.0 - q, warped_r, q, 0)
        cv2.imwrite(str(folder / f"{k}.jpg"), im, [cv2.IMWRITE_JPEG_QUALITY, 96])

    print(f"{name}: {n} frames from {len(times)} source frames [{times[0]:.2f}s..{times[-1]:.2f}s]", flush=True)


def generate_masks(onnx_model: Path, photos: list[Path], masks_out: Path, preview_out: Path | None) -> None:
    """Create foreground alpha masks using a U2-Net ONNX model (320x320 RGB ImageNet norm)."""
    cv2.setNumThreads(4)
    net = cv2.dnn.readNetFromONNX(str(onnx_model))
    out_names = net.getUnconnectedOutLayersNames()
    masks_out.mkdir(parents=True, exist_ok=True)
    if preview_out:
        preview_out.mkdir(parents=True, exist_ok=True)

    mean = np.array([0.485, 0.456, 0.406], dtype=np.float32)
    std = np.array([0.229, 0.224, 0.225], dtype=np.float32)

    for photo in photos:
        im = cv2.imread(str(photo))
        if im is None:
            print(f"[warn] skipping unreadable photo {photo}", file=sys.stderr)
            continue
        im = cv2.resize(im, (1080, int(1080 * im.shape[0] / im.shape[1])), interpolation=cv2.INTER_AREA)
        s = cv2.resize(im, (320, 320))[:, :, ::-1].astype(np.float32) / 255.0
        s = (s - mean) / std
        net.setInput(s.transpose(2, 0, 1)[None, ...])
        m = net.forward(out_names[0]).squeeze()
        m = cv2.resize(m, (im.shape[1], im.shape[0]), interpolation=cv2.INTER_CUBIC)
        m = np.clip((m - 0.25) * 2.0, 0.0, 1.0)
        cv2.imwrite(str(masks_out / f"{photo.stem}.png"), np.uint8(255.0 * m))
        if preview_out:
            bg = np.array([130, 110, 210], dtype=np.float32)
            comp = np.uint8(im * m[:, :, None] + (1.0 - m[:, :, None]) * bg)
            prev = cv2.resize(comp, (270, max(1, int(im.shape[0] * 270 / 1080))))
            cv2.imwrite(str(preview_out / f"{photo.stem}_cut.jpg"), prev)
        print(f"Masked {photo.name}")


def parse_args() -> argparse.Namespace:
    ap = argparse.ArgumentParser(description="Prepare optical-flow slow-mo frames and optional ONNX masks.")
    ap.add_argument("--manifest", type=Path, help="JSON shot manifest for frame extraction.")
    ap.add_argument("--out", type=Path, default=Path("work/clips"), help="Output directory for clip frame folders.")
    ap.add_argument("--only", default="", help="Comma-separated shot names to rebuild.")
    ap.add_argument("--workers", type=int, default=3, help="Parallel shot workers (default: 3).")
    ap.add_argument("--force", action="store_true", help="Re-render cached frame folders.")
    ap.add_argument("--onnx-model", type=Path, default=None, help="Optional U2-Net ONNX model for foreground masks.")
    ap.add_argument("--photos", nargs="*", type=Path, default=[], help="Photos to mask when --onnx-model is given.")
    ap.add_argument("--masks-out", type=Path, default=Path("work/masks"), help="Output folder for PNG masks.")
    ap.add_argument("--masks-preview", type=Path, default=None, help="Optional folder for magenta-keyed QA previews.")
    return ap.parse_args()


def main() -> int:
    args = parse_args()
    if args.manifest:
        data = json.loads(args.manifest.read_text(encoding="utf-8"))
        shots = data["shots"] if "shots" in data else data
        only = {s.strip() for s in args.only.split(",") if s.strip()}
        jobs = [(k, v, args.out, args.force) for k, v in shots.items() if not only or k in only]
        with cf.ThreadPoolExecutor(max_workers=max(1, args.workers)) as pool:
            list(pool.map(prepare_shot, jobs))

    if args.onnx_model and args.photos:
        generate_masks(args.onnx_model, args.photos, args.masks_out, args.masks_preview)
    elif args.onnx_model and not args.photos:
        print("[warn] --onnx-model provided without --photos", file=sys.stderr)

    if not args.manifest and not args.onnx_model:
        print("Error: provide --manifest and/or --onnx-model", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
