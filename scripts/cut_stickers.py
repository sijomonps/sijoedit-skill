#!/usr/bin/env python3
"""Slice a 2x3 editorial sticker sheet on solid white (#FFFFFF) into RGBA PNGs.

Uses border-seeded connected-component white-keying, optional enclosed-hole
punching, 1px fringe defringing, optional warm-cream die-cut border, and writes
a dual-background (dark + cream) QA contact sheet for visual verification.
"""
from __future__ import annotations

import argparse
from pathlib import Path
import sys

import cv2
import numpy as np


def cutout_cell(
    bgr: np.ndarray,
    name: str,
    out_dir: Path,
    border_px: int = 0,
    punch_white_holes: bool = False,
    min_area: int = 35,
    pad: int = 10,
) -> Path | None:
    """Extract a single sticker cell against a solid white background."""
    if bgr is None or bgr.size == 0:
        print(f"[warn] empty cell for {name}", file=sys.stderr)
        return None

    h, w = bgr.shape[:2]
    rgb_max = bgr.max(axis=2).astype(np.int16)
    rgb_min = bgr.min(axis=2).astype(np.int16)
    sat = rgb_max - rgb_min
    is_bg_cand = ((rgb_min >= 236) & (sat <= 18)).astype(np.uint8)

    # Border-seeded flood via connected components (robust and fast)
    _, labels = cv2.connectedComponents(is_bg_cand, connectivity=4)
    border_labels = (
        set(labels[0, :].tolist())
        | set(labels[-1, :].tolist())
        | set(labels[:, 0].tolist())
        | set(labels[:, -1].tolist())
    )
    border_labels.discard(0)
    bg = np.isin(labels, list(border_labels)) if border_labels else np.zeros((h, w), bool)

    if punch_white_holes:
        # Remove pure achromatic enclosed pockets (mug handles, floral gaps)
        pure_white = (rgb_min >= 247) & (sat <= 8)
        bg = bg | pure_white

    fg = (~bg).astype(np.uint8) * 255

    # Drop tiny compression specks outside the illustration
    n_fg, fg_lab, stats, _ = cv2.connectedComponentsWithStats(fg, connectivity=8)
    clean_fg = np.zeros_like(fg)
    for idx in range(1, n_fg):
        if stats[idx, cv2.CC_STAT_AREA] >= min_area:
            clean_fg[fg_lab == idx] = 255

    if not np.any(clean_fg):
        print(f"[warn] no foreground pixels found for {name}", file=sys.stderr)
        return None

    if border_px > 0:
        k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (border_px * 2 + 1, border_px * 2 + 1))
        dil_soft = cv2.GaussianBlur(cv2.dilate(clean_fg, k), (3, 3), 0.7)
        cream_bgr = np.array([222, 242, 255], dtype=np.float32)  # #FFF2DE
        inner_soft = cv2.GaussianBlur(clean_fg, (3, 3), 0.55).astype(np.float32) / 255.0
        comp = (
            bgr.astype(np.float32) * inner_soft[:, :, None]
            + cream_bgr * (1.0 - inner_soft[:, :, None])
        ).clip(0, 255).astype(np.uint8)
        out_rgba = np.dstack([comp, dil_soft])
    else:
        k3 = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))
        eroded = cv2.erode(clean_fg, k3)
        alpha = cv2.GaussianBlur(clean_fg, (3, 3), 0.55)
        # Defringe semi-transparent boundary pixels to suppress white halos
        edge = (clean_fg > 0) & (eroded == 0)
        comp = bgr.copy()
        comp[edge] = np.clip((comp[edge].astype(np.float32) - 25.0) / 0.88, 0, 255).astype(np.uint8)
        out_rgba = np.dstack([comp, alpha])

    ys, xs = np.where(out_rgba[:, :, 3] > 12)
    if ys.size == 0 or xs.size == 0:
        print(f"[warn] alpha empty after feathering for {name}", file=sys.stderr)
        return None

    y0, y1 = max(0, int(ys.min()) - pad), min(h, int(ys.max()) + pad + 1)
    x0, x1 = max(0, int(xs.min()) - pad), min(w, int(xs.max()) + pad + 1)
    out_rgba = out_rgba[y0:y1, x0:x1]

    out_path = out_dir / f"{name}.png"
    cv2.imwrite(str(out_path), out_rgba)
    print(f"Saved {out_path}  ({out_rgba.shape[1]}x{out_rgba.shape[0]})")
    return out_path


def write_qa_sheet(png_paths: list[Path], qa_path: Path, cell: int = 220, cols: int = 6) -> None:
    """Render extracted stickers over both dark and cream grounds for halo/edge QA."""
    valid = [p for p in png_paths if p and p.exists()]
    if not valid:
        return
    cols = max(1, min(cols, len(valid)))
    rows = (len(valid) + cols - 1) // cols
    canvas = np.zeros((rows * cell * 2, cols * cell, 3), np.uint8)
    canvas[: rows * cell] = np.array([24, 26, 30], np.uint8)      # charcoal espresso
    canvas[rows * cell :] = np.array([209, 231, 243], np.uint8)  # sunlit cream

    for idx, p in enumerate(valid):
        im = cv2.imread(str(p), cv2.IMREAD_UNCHANGED)
        if im is None or im.ndim != 3 or im.shape[2] != 4:
            continue
        h, w = im.shape[:2]
        scale = min((cell - 24) / max(1, w), (cell - 38) / max(1, h))
        nw, nh = max(1, round(w * scale)), max(1, round(h * scale))
        rim = cv2.resize(im, (nw, nh), interpolation=cv2.INTER_AREA)
        r, c_ = divmod(idx, cols)
        for half in (0, 1):
            y0 = half * rows * cell + r * cell + (cell - 18 - nh) // 2
            x0 = c_ * cell + (cell - nw) // 2
            roi = canvas[y0 : y0 + nh, x0 : x0 + nw]
            a = rim[:, :, 3:4].astype(np.float32) / 255.0
            roi[:] = (rim[:, :, :3].astype(np.float32) * a + roi.astype(np.float32) * (1.0 - a)).astype(np.uint8)
            txt_col = (230, 240, 250) if half == 0 else (34, 28, 24)
            cv2.putText(
                canvas,
                f"{p.stem} {w}x{h}",
                (c_ * cell + 8, half * rows * cell + (r + 1) * cell - 8),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.42,
                txt_col,
                1,
                cv2.LINE_AA,
            )

    qa_path.parent.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(qa_path), canvas)
    print(f"Wrote QA sheet: {qa_path}")


def parse_args() -> argparse.Namespace:
    ap = argparse.ArgumentParser(description="Cut a 2x3 white-background sticker sheet into RGBA PNGs.")
    ap.add_argument("--sheet", required=True, type=Path, help="Input 2x3 sticker sheet image path.")
    ap.add_argument(
        "--labels",
        required=True,
        help="Comma-separated names in row-major order (e.g. bus,plane,coffee,camera,noodles,bouquet).",
    )
    ap.add_argument("--out", required=True, type=Path, help="Output directory for RGBA PNG stickers.")
    ap.add_argument("--rows", type=int, default=3, help="Grid rows (default: 3).")
    ap.add_argument("--cols", type=int, default=2, help="Grid columns (default: 2).")
    ap.add_argument(
        "--row-splits",
        default="",
        help="Optional normalized row boundaries, e.g. 0,0.26,0.65,1.0 for short tape + tall garlands.",
    )
    ap.add_argument(
        "--col-splits",
        default="",
        help="Optional normalized column boundaries, e.g. 0,0.5,1.0.",
    )
    ap.add_argument("--border-px", type=int, default=0, help="Optional cream die-cut border width in px.")
    ap.add_argument(
        "--punch-holes",
        default="",
        help="Comma-separated labels whose enclosed pure-white gaps should become transparent.",
    )
    ap.add_argument("--qa-sheet", type=Path, default=None, help="Optional output path for dark+cream QA grid.")
    return ap.parse_args()


def main() -> int:
    args = parse_args()
    img = cv2.imread(str(args.sheet))
    if img is None:
        print(f"Error: could not read image {args.sheet}", file=sys.stderr)
        return 1

    labels = [s.strip() for s in args.labels.split(",") if s.strip()]
    expected = args.rows * args.cols
    if len(labels) != expected:
        print(f"Error: expected {expected} labels for {args.rows}x{args.cols}, got {len(labels)}", file=sys.stderr)
        return 1

    punch_set = {s.strip() for s in args.punch_holes.split(",") if s.strip()}
    h, w = img.shape[:2]

    if args.row_splits:
        row_pts = [float(x) for x in args.row_splits.split(",")]
        if len(row_pts) != args.rows + 1:
            print(f"Error: --row-splits needs {args.rows + 1} values", file=sys.stderr)
            return 1
    else:
        row_pts = [r / args.rows for r in range(args.rows + 1)]

    if args.col_splits:
        col_pts = [float(x) for x in args.col_splits.split(",")]
        if len(col_pts) != args.cols + 1:
            print(f"Error: --col-splits needs {args.cols + 1} values", file=sys.stderr)
            return 1
    else:
        col_pts = [c / args.cols for c in range(args.cols + 1)]

    args.out.mkdir(parents=True, exist_ok=True)
    saved: list[Path] = []
    for r in range(args.rows):
        y0, y1 = int(round(row_pts[r] * h)), int(round(row_pts[r + 1] * h))
        for c_ in range(args.cols):
            x0, x1 = int(round(col_pts[c_] * w)), int(round(col_pts[c_ + 1] * w))
            name = labels[r * args.cols + c_]
            p = cutout_cell(
                img[y0:y1, x0:x1],
                name,
                args.out,
                border_px=args.border_px,
                punch_white_holes=(name in punch_set),
            )
            if p:
                saved.append(p)

    if args.qa_sheet:
        write_qa_sheet(saved, args.qa_sheet, cols=min(6, max(1, len(saved))))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
