"""Reusable SijoEdit visual, typography, motion, and finishing engine.

Provides theme-agnostic OpenCV/Pillow primitives for building 1080x1920 @ 30fps
editorial-scrapbook reels without embedding any personal media or assets.
"""
from __future__ import annotations

import functools
import math
from pathlib import Path
from typing import Iterable, Sequence

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H = 1080, 1920
FPS = 30
BAR_FRAMES = 75  # 96 BPM -> 4 beats = 2.5 s

# Editorial gouache & charcoal ink palette (OpenCV BGR tuples)
PALETTE = {
    "charcoal_bg": (24, 26, 30),      # #1E1A18
    "cream_bg": (209, 231, 243),      # #F3E7D1
    "cream": (222, 242, 255),         # #FFF2DE
    "gold": (78, 193, 242),           # #F2C14E
    "coral": (91, 107, 226),          # #E26B5B
    "sage": (135, 160, 127),          # #7FA087
    "ink": (24, 28, 34),              # #221C18
    "heart_red": (61, 68, 247),       # #F7443D
}

cache = functools.lru_cache


# --- Easing & Stop-Motion Physics ---

def sat(x: float) -> float:
    return max(0.0, min(1.0, float(x)))


def ease(x: float) -> float:
    u = sat(x)
    return u * u * (3.0 - 2.0 * u)


def ease_out(x: float) -> float:
    return 1.0 - (1.0 - sat(x)) ** 3


def spring_pop(x: float) -> float:
    """Snappy overshoot settle (0 -> ~1.12 -> 1.0)."""
    u = sat(x)
    if u <= 0.0:
        return 0.0
    return 1.0 - math.exp(-6.5 * u) * math.cos(11.0 * u)


def tween(t: float, a: float, b: float) -> float:
    return ease((t - a) / max(1e-6, b - a))


def boil_params(n: int, seed: int = 0, fps_step: int = 4) -> tuple[float, float, float, float]:
    """Return subtle ~7.5 Hz stop-motion jitter: (dx, dy, d_angle_deg, d_scale)."""
    step = n // max(1, fps_step)
    rng = np.random.default_rng((step * 7919 + seed * 104729) & 0xFFFFFFFF)
    dx = float(rng.uniform(-2.0, 2.0))
    dy = float(rng.uniform(-2.0, 2.0))
    da = float(rng.uniform(-1.5, 1.5))
    ds = float(rng.uniform(0.985, 1.015))
    return dx, dy, da, ds


# --- Basic Compositing ---

def fill(w: int, h: int, color: tuple[int, int, int]) -> np.ndarray:
    out = np.empty((h, w, 3), dtype=np.uint8)
    out[:, :] = color
    return out


def mix(a: np.ndarray, b: np.ndarray, p: float) -> np.ndarray:
    p = sat(p)
    return cv2.addWeighted(a, 1.0 - p, b, p, 0)


def mono(a: np.ndarray, p: float = 1.0) -> np.ndarray:
    g = cv2.cvtColor(cv2.cvtColor(a, cv2.COLOR_BGR2GRAY), cv2.COLOR_GRAY2BGR)
    return mix(a, g, p)


def sepia(a: np.ndarray, p: float = 0.65) -> np.ndarray:
    kernel = np.array([
        [0.131, 0.534, 0.272],
        [0.168, 0.686, 0.349],
        [0.189, 0.769, 0.393],
    ], dtype=np.float32)
    s = np.clip(cv2.transform(a, kernel), 0, 255).astype(np.uint8)
    return mix(a, s, p)


def fit(
    im: np.ndarray,
    tw: int = W,
    th: int = H,
    z: float = 1.0,
    fx: float = 0.5,
    fy: float = 0.5,
) -> np.ndarray:
    """Aspect-fill crop/scale toward focal point (fx, fy) with optional zoom z."""
    h, w = im.shape[:2]
    scale = max(tw / w, th / h) * max(1.0, z)
    nw, nh = max(tw, round(w * scale)), max(th, round(h * scale))
    interp = cv2.INTER_AREA if scale < 1.0 else cv2.INTER_LINEAR
    resized = cv2.resize(im, (nw, nh), interpolation=interp)
    x0 = int(round((nw - tw) * sat(fx)))
    y0 = int(round((nh - th) * sat(fy)))
    return resized[y0 : y0 + th, x0 : x0 + tw].copy()


def alpha_blend(dst: np.ndarray, src_bgr: np.ndarray, mask_u8: np.ndarray, op: float = 1.0) -> np.ndarray:
    a = (mask_u8.astype(np.float32) / 255.0) * sat(op)
    if a.ndim == 2:
        a = a[:, :, None]
    out = dst.astype(np.float32) * (1.0 - a) + src_bgr.astype(np.float32) * a
    return np.clip(out, 0, 255).astype(np.uint8)


def paste_bgr(dst: np.ndarray, src: np.ndarray, x: int, y: int) -> None:
    sh, sw = src.shape[:2]
    dh, dw = dst.shape[:2]
    x0, y0 = max(0, x), max(0, y)
    x1, y1 = min(dw, x + sw), min(dh, y + sh)
    if x1 <= x0 or y1 <= y0:
        return
    dst[y0:y1, x0:x1] = src[y0 - y : y1 - y, x0 - x : x1 - x]


def stamp_rgba(
    dst: np.ndarray,
    rgba: np.ndarray,
    cx: float,
    cy: float,
    target_w: float,
    angle_deg: float = 0.0,
    op: float = 1.0,
    shadow: float = 0.0,
    shadow_offset: tuple[int, int] = (10, 14),
) -> None:
    """Stamp an RGBA layer centered at (cx, cy) with scale, rotation, opacity, and soft shadow."""
    if op <= 0.01 or rgba is None or rgba.size == 0 or target_w <= 2:
        return
    sh, sw = rgba.shape[:2]
    scale = target_w / max(1, sw)
    th = max(1, round(sh * scale))
    tw = max(1, round(target_w))
    interp = cv2.INTER_AREA if scale < 1.0 else cv2.INTER_LINEAR
    layer = cv2.resize(rgba, (tw, th), interpolation=interp)

    rad = math.radians(angle_deg)
    ca, sa = abs(math.cos(rad)), abs(math.sin(rad))
    bw = int(math.ceil(tw * ca + th * sa)) + 2
    bh = int(math.ceil(tw * sa + th * ca)) + 2
    mat = cv2.getRotationMatrix2D((tw / 2.0, th / 2.0), angle_deg, 1.0)
    mat[0, 2] += (bw - tw) / 2.0
    mat[1, 2] += (bh - th) / 2.0
    rot = cv2.warpAffine(layer, mat, (bw, bh), flags=cv2.INTER_LINEAR, borderValue=(0, 0, 0, 0))

    # Optional drop shadow
    if shadow > 0.01:
        sp = 24
        sa_map = cv2.copyMakeBorder(rot[:, :, 3], sp, sp, sp, sp, cv2.BORDER_CONSTANT, value=0)
        sa_map = cv2.GaussianBlur(sa_map, (0, 0), 11.0).astype(np.float32) / 255.0 * (shadow * sat(op))
        sx0 = int(round(cx - (bw + 2 * sp) / 2.0 + shadow_offset[0]))
        sy0 = int(round(cy - (bh + 2 * sp) / 2.0 + shadow_offset[1]))
        _blend_scalar_shadow(dst, sa_map, sx0, sy0)

    x0 = int(round(cx - bw / 2.0))
    y0 = int(round(cy - bh / 2.0))
    dh, dw = dst.shape[:2]
    dx0, dy0 = max(0, x0), max(0, y0)
    dx1, dy1 = min(dw, x0 + bw), min(dh, y0 + bh)
    if dx1 <= dx0 or dy1 <= dy0:
        return
    crop = rot[dy0 - y0 : dy1 - y0, dx0 - x0 : dx1 - x0]
    a = (crop[:, :, 3:4].astype(np.float32) / 255.0) * sat(op)
    roi = dst[dy0:dy1, dx0:dx1]
    roi[:] = np.clip(roi.astype(np.float32) * (1.0 - a) + crop[:, :, :3].astype(np.float32) * a, 0, 255).astype(np.uint8)


def _blend_scalar_shadow(dst: np.ndarray, alpha_f: np.ndarray, x0: int, y0: int) -> None:
    bh, bw = alpha_f.shape[:2]
    dh, dw = dst.shape[:2]
    dx0, dy0 = max(0, x0), max(0, y0)
    dx1, dy1 = min(dw, x0 + bw), min(dh, y0 + bh)
    if dx1 <= dx0 or dy1 <= dy0:
        return
    a = alpha_f[dy0 - y0 : dy1 - y0, dx0 - x0 : dx1 - x0][:, :, None]
    roi = dst[dy0:dy1, dx0:dx1]
    roi[:] = np.clip(roi.astype(np.float32) * (1.0 - a), 0, 255).astype(np.uint8)


def quad_warp(dst: np.ndarray, src_bgr: np.ndarray, dst_pts: Sequence[Sequence[float]], op: float = 1.0, shadow: float = 0.0) -> None:
    """Perspective-warp a rectangular BGR card into 4 portrait destination corners."""
    pts = np.float32(dst_pts)
    sh, sw = src_bgr.shape[:2]
    src_pts = np.float32([[0, 0], [sw, 0], [sw, sh], [0, sh]])
    hom = cv2.getPerspectiveTransform(src_pts, pts)
    warped = cv2.warpPerspective(src_bgr, hom, (dst.shape[1], dst.shape[0]), flags=cv2.INTER_LINEAR)
    mask = np.zeros((dst.shape[0], dst.shape[1]), dtype=np.uint8)
    cv2.fillConvexPoly(mask, np.int32(np.round(pts)), 255, cv2.LINE_AA)
    if shadow > 0.01:
        sm = cv2.GaussianBlur(np.roll(mask, (10, 14), axis=(0, 1)), (0, 0), 12.0).astype(np.float32) / 255.0 * shadow * sat(op)
        dst[:] = np.clip(dst.astype(np.float32) * (1.0 - sm[:, :, None]), 0, 255).astype(np.uint8)
    a = (mask.astype(np.float32) / 255.0)[:, :, None] * sat(op)
    dst[:] = np.clip(dst.astype(np.float32) * (1.0 - a) + warped.astype(np.float32) * a, 0, 255).astype(np.uint8)


def sticker_draw(
    dst: np.ndarray,
    rgba: np.ndarray,
    cx: float,
    cy: float,
    width: float,
    angle_deg: float,
    frame_idx: int,
    start: int = 0,
    dur: int = 12,
    seed: int = 0,
    op: float = 1.0,
    shadow: float = 0.38,
) -> None:
    """Draw a die-cut RGBA sticker with spring-overshoot pop-in and 7.5 Hz ink boil."""
    if frame_idx < start or op <= 0.01 or rgba is None or rgba.size == 0:
        return
    u = (frame_idx - start) / max(1, dur)
    pop = spring_pop(u)
    dx, dy, da, ds = boil_params(frame_idx, seed=seed)
    # Guard against degenerate bounding masks when scaling
    alpha_nz = cv2.findNonZero((rgba[:, :, 3] > 12).astype(np.uint8))
    if alpha_nz is None or alpha_nz.size == 0:
        return
    w_now = width * max(0.05, pop) * ds
    stamp_rgba(dst, rgba, cx + dx, cy + dy, w_now, angle_deg + da, op * sat(u * 2.5), shadow=shadow)


# --- Film Grade, Leaks, Grain & Procedural Backdrops ---

@cache(maxsize=1)
def make_print_lut() -> np.ndarray:
    """Warm editorial print S-curve LUT (lifted blacks, warm highlights, cool shadows)."""
    levels = np.array([0, 16, 45, 92, 134, 180, 224, 255], dtype=np.float32)
    curves = [
        [10, 19, 43, 88, 130, 174, 214, 244],  # B
        [7, 15, 42, 92, 137, 183, 225, 250],   # G
        [7, 15, 43, 96, 142, 189, 231, 253],   # R
    ]
    return np.stack([np.interp(np.arange(256), levels, c) for c in curves], axis=1).astype(np.uint8)[None, :, :]


@cache(maxsize=4)
def light_leak(side: int) -> np.ndarray:
    yy, xx = np.mgrid[0:480, 0:270].astype(np.float32)
    u = xx if side else 270.0 - xx
    e1 = np.exp(-((u / 130.0) ** 2) - ((yy - 130.0) / 265.0) ** 2)
    e2 = np.exp(-((u / 48.0) ** 2) - ((yy - 291.0) / 190.0) ** 2)
    e3 = np.exp(-(((u - 38.0) / 7.0) ** 2) - ((yy - 220.0) / 210.0) ** 2)
    leak_small = np.clip(
        e1[:, :, None] * np.array([16, 59, 146])
        + e2[:, :, None] * np.array([79, 126, 156])
        + e3[:, :, None] * np.array([10, 26, 35]),
        0,
        255,
    ).astype(np.uint8)
    return cv2.resize(leak_small, (W, H), interpolation=cv2.INTER_LINEAR)


@cache(maxsize=8)
def film_grain(idx: int) -> np.ndarray:
    rng = np.random.default_rng(1000 + idx)
    g = rng.normal(0.0, 5.6, (H // 2, W // 2)).astype(np.float32)
    g = cv2.resize(g, (W, H), interpolation=cv2.INTER_LINEAR)
    return np.repeat(g[:, :, None], 3, axis=2)


@cache(maxsize=1)
def vignette_mask() -> np.ndarray:
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    nx = (xx - W * 0.5) / (W * 0.62)
    ny = (yy - H * 0.5) / (H * 0.60)
    r2 = nx * nx + ny * ny
    return np.clip(1.0 - 0.11 * r2, 0.80, 1.0)[:, :, None].astype(np.float32)


def apply_grade(frame_bgr: np.ndarray, n: int, leak_strength: float = 0.0, leak_side: int = 0, grain_strength: float = 0.45) -> np.ndarray:
    out = cv2.LUT(frame_bgr, make_print_lut())
    if leak_strength > 0.005:
        out = cv2.add(out, cv2.convertScaleAbs(light_leak(leak_side), alpha=leak_strength))
    if grain_strength > 0.01:
        f = out.astype(np.float32) + film_grain(n % 8) * grain_strength
        out = np.clip(f * vignette_mask(), 0, 255).astype(np.uint8)
    else:
        out = np.clip(out.astype(np.float32) * vignette_mask(), 0, 255).astype(np.uint8)
    return out


@cache(maxsize=4)
def paper_texture(w: int, h: int, color: tuple[int, int, int], seed: int = 223) -> np.ndarray:
    base = fill(w, h, color)
    rng = np.random.default_rng(seed)
    for scale, sigma in [(1, 4.0), (4, 2.0), (80, 2.2)]:
        noise = cv2.resize(np.int16(rng.normal(0, sigma, (max(1, h // scale), max(1, w // scale)))), (w, h))
        base = cv2.add(base, np.repeat(noise[:, :, None], 3, axis=2), dtype=cv2.CV_8U)
    return base


@cache(maxsize=4)
def dot_grid_bg(dark: bool = True, seed: int = 313) -> np.ndarray:
    """Procedural fallback background when bespoke illustrated papers are unavailable."""
    base_col = PALETTE["charcoal_bg"] if dark else PALETTE["cream_bg"]
    bg = paper_texture(W, H, base_col, seed=seed).copy()
    line_col = (44, 44, 48) if dark else (188, 208, 220)
    dot_col = (72, 82, 92) if dark else (162, 184, 198)
    for x in range(36, W, 72):
        if dark:
            cv2.line(bg, (x, 0), (x, H), line_col, 1)
    for y in range(36, H, 72):
        if dark:
            cv2.line(bg, (0, y), (W, y), line_col, 1)
        else:
            for x in range(36, W, 72):
                cv2.circle(bg, (x, y), 2, dot_col, -1, cv2.LINE_AA)
    return np.clip(bg.astype(np.float32) * vignette_mask(), 0, 255).astype(np.uint8)


# --- Typography & Hand-Drawn Accents ---

def load_font(role: str, size: int, fonts_dir: Path | None = None) -> ImageFont.FreeTypeFont:
    """Resolve OFL editorial fonts (DM Serif Display, Caveat, Barlow Condensed) with fallbacks."""
    search_dirs = [d for d in [fonts_dir, Path("fonts"), Path("/usr/share/fonts")] if d and d.exists()]
    candidates = {
        "book": ["DMSerifDisplay-Regular.ttf", "DejaVuSerif-Bold.ttf", "LiberationSerif-Bold.ttf"],
        "book_i": ["DMSerifDisplay-Italic.ttf", "DejaVuSerif-BoldItalic.ttf", "LiberationSerif-Italic.ttf"],
        "pen": ["Caveat[wght].ttf", "Caveat%5Bwght%5D.ttf", "LiberationSerif-Italic.ttf", "DejaVuSerif-Italic.ttf"],
        "cond": ["BarlowCondensed-Bold.ttf", "NotoSans-Bold.ttf", "DejaVuSans-Bold.ttf"],
    }.get(role, ["DejaVuSans-Bold.ttf"])

    for name in candidates:
        for root in search_dirs:
            direct = root / name
            if direct.exists():
                f = ImageFont.truetype(str(direct), size)
                _maybe_set_weight(f, role)
                return f
            for hit in root.rglob(name):
                f = ImageFont.truetype(str(hit), size)
                _maybe_set_weight(f, role)
                return f
    return ImageFont.load_default()


def _maybe_set_weight(font: ImageFont.FreeTypeFont, role: str) -> None:
    if role == "pen":
        try:
            font.set_variation_by_axes([620])
        except Exception:
            pass


def type_rgba(
    text: str,
    role: str,
    size: int,
    bgr_col: tuple[int, int, int],
    tracking: int = 0,
    fonts_dir: Path | None = None,
) -> np.ndarray:
    f = load_font(role, size, fonts_dir)
    pad = max(16, size // 2)
    est_w = int(f.getlength(text) + len(text) * tracking + size * 2)
    im = Image.new("RGBA", (max(4, est_w), max(4, size * 3)), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    rgb = (bgr_col[2], bgr_col[1], bgr_col[0], 255)
    x = float(pad)
    if tracking:
        for ch in text:
            d.text((x, pad), ch, font=f, fill=rgb)
            x += f.getlength(ch) + tracking
    else:
        d.text((x, pad), text, font=f, fill=rgb)
    bbox = im.getbbox()
    if bbox is None:
        return np.zeros((1, 1, 4), dtype=np.uint8)
    im = im.crop(bbox)
    arr = np.array(im)
    return arr[:, :, [2, 1, 0, 3]].copy()  # RGBA -> BGRA


def draw_words(
    dst: np.ndarray,
    text: str,
    role: str,
    size: int,
    bgr_col: tuple[int, int, int],
    cx: float,
    cy: float,
    target_w: float,
    angle_deg: float = 0.0,
    op: float = 1.0,
    reveal: float = 1.0,
    shadow: float = 0.32,
    tracking: int = 0,
    fonts_dir: Path | None = None,
) -> None:
    if op <= 0.01 or reveal <= 0.01:
        return
    layer = type_rgba(text, role, size, bgr_col, tracking=tracking, fonts_dir=fonts_dir)
    if reveal < 0.999:
        layer = layer.copy()
        cut_x = max(1, round(layer.shape[1] * sat(reveal)))
        layer[:, cut_x:, 3] = 0
    stamp_rgba(dst, layer, cx, cy, target_w, angle_deg, op, shadow=shadow)


def draw_pen(dst: np.ndarray, pts: Sequence[Sequence[float]], prog: float = 1.0, col: tuple[int, int, int] = PALETTE["gold"], thickness: int = 8) -> None:
    if prog <= 0.0 or len(pts) < 2:
        return
    arr = np.float32(pts)
    seg = np.linalg.norm(np.diff(arr, axis=0), axis=1)
    total = float(np.sum(seg))
    rem = sat(prog) * total
    for p, q, length in zip(arr, arr[1:], seg):
        if rem <= 0.0:
            break
        end = p + (q - p) * min(1.0, rem / max(float(length), 0.01))
        cv2.line(dst, (int(round(p[0])), int(round(p[1]))), (int(round(end[0])), int(round(end[1]))), col, thickness, cv2.LINE_AA)
        rem -= float(length)


def draw_star(dst: np.ndarray, cx: float, cy: float, r: float, prog: float = 1.0, col: tuple[int, int, int] = PALETTE["gold"]) -> None:
    if prog <= 0.01 or r <= 1:
        return
    pts = [(0, -1), (0.16, -0.22), (0.8, 0), (0.15, 0.17), (0, 1), (-0.17, 0.22), (-0.8, 0), (-0.17, -0.2), (0, -1)]
    draw_pen(dst, [(cx + dx * r, cy + dy * r) for dx, dy in pts], prog, col, max(3, round(r * 0.10)))


def draw_rays(dst: np.ndarray, cx: float, cy: float, r: float, prog: float = 1.0, col: tuple[int, int, int] = PALETTE["gold"], angle: float = 0.0, thickness: int = 9) -> None:
    for j in (-1, 0, 1):
        ang = angle + j * 0.49
        d1, d2 = 0.53, (1.23 if j == 0 else 1.05)
        draw_pen(dst, [(cx + r * d * math.cos(ang), cy + r * d * math.sin(ang)) for d in (d1, d2)], prog, col, thickness)


def draw_pixel_heart(dst: np.ndarray, cx: int, cy: int, unit: float, scale: float = 1.0) -> None:
    k = int(round(unit * scale))
    if k <= 0:
        return
    patt = ["01100110", "11111111", "11111111", "11111111", "01111110", "00111100", "00011000"]
    for j, row in enumerate(patt):
        for i, ch in enumerate(row):
            if ch == "1":
                u = cx + (i - 4) * k
                v = cy + (j - 3) * k
                col = PALETTE["cream"] if (j == 1 and i in (1, 2)) else PALETTE["heart_red"]
                cv2.rectangle(dst, (u, v), (u + k, v + k), col, -1)


def draw_pill_badge(
    dst: np.ndarray,
    text: str,
    cx: float,
    cy: float,
    frame_idx: int,
    start: int = 0,
    bg_col: tuple[int, int, int] = PALETTE["gold"],
    fg_col: tuple[int, int, int] = PALETTE["ink"],
    size: int = 34,
    angle_deg: float = -3.0,
    seed: int = 0,
    fonts_dir: Path | None = None,
) -> None:
    if frame_idx < start:
        return
    pop = spring_pop((frame_idx - start) / 10.0)
    txt = type_rgba(text, "cond", size, fg_col, tracking=2, fonts_dir=fonts_dir)
    th, tw = txt.shape[:2]
    px, py = 24, 14
    pw, ph = tw + px * 2, th + py * 2
    card = np.zeros((ph + 8, pw + 8, 4), dtype=np.uint8)
    r = min(ph // 2, pw // 2)
    # Crisp pill fill + ink border
    cv2.rectangle(card, (r + 4, 4), (pw - r + 4, ph + 4), bg_col + (255,), -1, cv2.LINE_AA)
    cv2.circle(card, (r + 4, r + 4), r, bg_col + (255,), -1, cv2.LINE_AA)
    cv2.circle(card, (pw - r + 4, r + 4), r, bg_col + (255,), -1, cv2.LINE_AA)
    cv2.line(card, (r + 4, 4), (pw - r + 4, 4), PALETTE["ink"] + (255,), 3, cv2.LINE_AA)
    cv2.line(card, (r + 4, ph + 4), (pw - r + 4, ph + 4), PALETTE["ink"] + (255,), 3, cv2.LINE_AA)
    cv2.ellipse(card, (r + 4, r + 4), (r, r), 0, 90, 270, PALETTE["ink"] + (255,), 3, cv2.LINE_AA)
    cv2.ellipse(card, (pw - r + 4, r + 4), (r, r), 0, -90, 90, PALETTE["ink"] + (255,), 3, cv2.LINE_AA)
    # Composite text onto pill
    ta = txt[:, :, 3:4].astype(np.float32) / 255.0
    roi = card[py + 4 : py + 4 + th, px + 4 : px + 4 + tw]
    roi[:, :, :3] = (txt[:, :, :3].astype(np.float32) * ta + roi[:, :, :3].astype(np.float32) * (1.0 - ta)).astype(np.uint8)
    roi[:, :, 3] = np.maximum(roi[:, :, 3], txt[:, :, 3])
    dx, dy, da, ds = boil_params(frame_idx, seed=seed)
    stamp_rgba(dst, card, cx + dx, cy + dy, (pw + 8) * max(0.05, pop) * ds, angle_deg + da, 1.0, shadow=0.35)


def draw_viewfinder_ticks(dst: np.ndarray, margin: int = 38, length: int = 28, col: tuple[int, int, int] = PALETTE["cream"], op: float = 0.72) -> None:
    ov = dst.copy()
    for sx, sy in [(margin, margin), (W - margin, margin), (margin, H - margin), (W - margin, H - margin)]:
        dx = length if sx < W // 2 else -length
        dy = length if sy < H // 2 else -length
        cv2.line(ov, (sx, sy), (sx + dx, sy), col, 2, cv2.LINE_AA)
        cv2.line(ov, (sx, sy), (sx, sy + dy), col, 2, cv2.LINE_AA)
    dst[:] = mix(dst, ov, op)


def draw_dust(dst: np.ndarray, n: int, count: int = 26, seed: int = 77) -> None:
    """Gentle beat-pulsing golden dust and soft bokeh orbs."""
    rng = np.random.default_rng(seed)
    xs = rng.uniform(30, W - 30, count)
    ys = rng.uniform(0, H, count)
    speeds = rng.uniform(0.35, 1.25, count)
    radii = rng.uniform(2.0, 5.5, count)
    beat_pulse = 0.75 + 0.25 * math.sin(2.0 * math.pi * n / 18.75)
    ov = dst.copy()
    for i in range(count):
        px = int(xs[i] + 18.0 * math.sin(n * 0.03 + i)) % W
        py = int(ys[i] - n * speeds[i]) % H
        r = max(1, int(round(radii[i] * beat_pulse)))
        col = PALETTE["gold"] if i % 3 else PALETTE["cream"]
        cv2.circle(ov, (px, py), r, col, -1, cv2.LINE_AA)
    dst[:] = mix(dst, ov, 0.42)


def draw_confetti(dst: np.ndarray, n: int, start: int, cx: int = W // 2, cy: int = H // 3, count: int = 28, seed: int = 42) -> None:
    dt = n - start
    if dt < 0 or dt > 38:
        return
    rng = np.random.default_rng(seed)
    palette = [PALETTE["gold"], PALETTE["coral"], PALETTE["cream"], PALETTE["sage"]]
    t = dt / 30.0
    op = sat(1.0 - max(0.0, t - 0.65) / 0.6)
    ov = dst.copy()
    for i in range(count):
        ang = rng.uniform(-math.pi, 0.15)
        spd = rng.uniform(220, 620)
        px = int(cx + math.cos(ang) * spd * t)
        py = int(cy + math.sin(ang) * spd * t + 360.0 * t * t)
        if 0 <= px < W and 0 <= py < H:
            col = palette[i % len(palette)]
            cv2.rectangle(ov, (px - 5, py - 3), (px + 5, py + 3), col, -1)
    dst[:] = mix(dst, ov, op)


def draw_zzz(dst: np.ndarray, n: int, x: int, y: int, fonts_dir: Path | None = None) -> None:
    for j, sz in enumerate([26, 36, 48]):
        phase = ((n * 0.045) + j * 0.33) % 1.0
        px = x + j * 22 + phase * 18
        py = y - j * 26 - phase * 24
        op = math.sin(math.pi * phase)
        draw_words(dst, "z", "pen", sz, PALETTE["gold"], px, py, sz * 0.7, -12, op, 1.0, shadow=0.25, fonts_dir=fonts_dir)


# --- Signature Transitions ---

@cache(maxsize=2)
def brushtime(axis: int = 1) -> np.ndarray:
    """Multi-octave dry-brush arrival-time field normalized to [0, 1]."""
    rng = np.random.default_rng(793 + axis)
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    d = (x - 0.22 * y + 345.0) if axis else (y + 0.34 * x - 170.0)
    for w, h, amp in [(7, 7, 66.0), (52, 44, 20.0), (245, 151, 12.0), (540, 675, 6.0), (W, H, 5.0)]:
        d += amp * cv2.resize(rng.normal(size=(h, w)).astype(np.float32), (W, H), interpolation=cv2.INTER_CUBIC)
    streak = rng.normal(0.0, 33.0, (H // 2, 3) if axis else (3, W // 2)).astype(np.float32)
    d += cv2.resize(streak, (W, H), interpolation=cv2.INTER_LINEAR)
    mn, mx = float(d.min()), float(d.max())
    return (d - mn) / max(1e-6, mx - mn)


def brush_wipe(a: np.ndarray, b: np.ndarray, prog: float, axis: int = 1, feather: float = 0.045) -> np.ndarray:
    field = brushtime(axis)
    p = ease_out(prog)
    mask = np.clip((p * (1.0 + 2.0 * feather) - field) / feather, 0.0, 1.0)[:, :, None]
    return np.clip(a.astype(np.float32) * (1.0 - mask) + b.astype(np.float32) * mask, 0, 255).astype(np.uint8)


def glitch_hit(im: np.ndarray, amount: float, seed: int = 0) -> np.ndarray:
    """Chromatic RGB split + horizontal slice displacement for morphs & kinetic hits."""
    amt = sat(amount)
    if amt <= 0.01:
        return im
    out = im.copy()
    shift = max(1, int(round(20 * amt)))
    # Chromatic split (B left, R right)
    out[:, :, 0] = np.roll(im[:, :, 0], -shift, axis=1)
    out[:, :, 2] = np.roll(im[:, :, 2], shift, axis=1)
    rng = np.random.default_rng(seed)
    n_slices = int(6 + 10 * amt)
    for _ in range(n_slices):
        y0 = int(rng.integers(0, H - 16))
        sh = int(rng.integers(8, min(90, H - y0)))
        dx = int(rng.integers(-int(65 * amt), int(65 * amt) + 1))
        out[y0 : y0 + sh] = np.roll(out[y0 : y0 + sh], dx, axis=1)
    return out


def whip_blur(im: np.ndarray, ksize: int = 27, vertical: bool = False) -> np.ndarray:
    k = max(3, ksize | 1)
    kernel = np.zeros((k, k), dtype=np.float32)
    if vertical:
        kernel[:, k // 2] = 1.0 / k
    else:
        kernel[k // 2, :] = 1.0 / k
    return cv2.filter2D(im, -1, kernel)


# --- Signature Frames & Layouts ---

def polaroid_card(photo_bgr: np.ndarray, inner_w: int = 820, inner_h: int = 980, border: int = 28, chin: int = 165, fx: float = 0.5, fy: float = 0.30) -> np.ndarray:
    card = paper_texture(inner_w + 2 * border, inner_h + border + chin, PALETTE["cream"], seed=511).copy()
    cropped = fit(photo_bgr, inner_w, inner_h, 1.0, fx, fy)
    paste_bgr(card, cropped, border, border)
    return card


def sunburst_halo(dst: np.ndarray, cx: int, cy: int, frame_idx: int, rays: int = 18, op: float = 0.28) -> None:
    ov = dst.copy()
    ang0 = frame_idx * 0.018
    rad = int(math.hypot(W, H))
    step = 2.0 * math.pi / rays
    for i in range(rays):
        if i % 2:
            continue
        a1 = ang0 + i * step
        a2 = a1 + step * 0.46
        tri = np.array([
            [cx, cy],
            [cx + rad * math.cos(a1), cy + rad * math.sin(a1)],
            [cx + rad * math.cos(a2), cy + rad * math.sin(a2)],
        ], dtype=np.int32)
        cv2.fillConvexPoly(ov, tri, PALETTE["gold"], cv2.LINE_AA)
    dst[:] = mix(dst, ov, op)


def cutout_pop(
    bg_photo: np.ndarray,
    fg_bgra: np.ndarray,
    t_sec: float,
    frame_idx: int,
    fx: float = 0.5,
    fy: float = 0.32,
    halo: bool = True,
) -> np.ndarray:
    """Color foreground cutout scaling over a desaturating B&W background with sunburst halo."""
    u = ease_out(t_sec / 0.54)
    plate = fit(bg_photo, W, H, 1.0 + 0.025 * min(t_sec, 1.6), fx, fy)
    plate = mono(plate, 0.85 * (1.0 - tween(t_sec, 0.50, 1.06)))
    plate = cv2.convertScaleAbs(plate, alpha=0.82 + 0.18 * tween(t_sec, 0.40, 1.1))
    if halo:
        sunburst_halo(plate, W // 2, int(H * 0.46), frame_idx, op=0.22 * tween(t_sec, 0.0, 0.45))

    fg = fit(fg_bgra, W, H, 1.0 + 0.048 * u + 0.042 * min(t_sec, 1.4), fx, fy)
    mask = fg[:, :, 3]
    k_outer = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (19, 19))
    outline = cv2.dilate(mask, k_outer)
    out_op = 1.0 - 0.65 * tween(t_sec, 0.65, 1.25)
    plate = alpha_blend(plate, fill(W, H, PALETTE["cream"]), cv2.convertScaleAbs(outline, alpha=out_op))
    return alpha_blend(plate, fg[:, :, :3], mask)


def carousel_3d(dst: np.ndarray, cards_bgr: Sequence[np.ndarray], t_sec: float, zoom_k: float = 0.0, cy: float = 1140.0) -> None:
    """Perspective-projected rotating cylinder of bordered photo cards."""
    if not cards_bgr:
        return
    n_cards = len(cards_bgr)
    spin = -4.0 * (1.0 - sat(t_sec / 3.22)) ** 1.45 - 0.1 * (1.0 - sat(t_sec / 3.2)) * math.sin(2.0 * math.pi * t_sec / 1.35)
    roll = (6.0 * math.cos(t_sec * 1.42) - 2.0) * (1.0 - zoom_k) * math.pi / 180.0
    arrival = ease_out(t_sec / 0.6)
    items = []
    for j, card in enumerate(cards_bgr):
        ang = (j - spin) * (2.0 * math.pi / n_cards)
        depth = math.cos(ang)
        if depth < 0.3:
            continue
        pts = []
        for dx, dy in [(-1, -1), (1, -1), (1, 1), (-1, 1)]:
            x = 1060.0 * math.sin(ang) + dx * 306.0 * math.cos(ang)
            z = 1060.0 * (1.0 - math.cos(ang)) + dx * 306.0 * math.sin(ang)
            q = 1520.0 / (1520.0 + z)
            v = dy * 405.0 + math.sin(ang) * 50.0
            rx = (x * math.cos(roll) - v * math.sin(roll)) * q
            ry = (v * math.cos(roll) + x * math.sin(roll)) * q
            pts.append([W * 0.5 + rx * (1.0 + 1.45 * zoom_k), cy + ry * (1.0 + 1.45 * zoom_k) - 180.0 * zoom_k + 95.0 * (1.0 - arrival)])
        items.append((depth, card, pts))

    for depth, card, pts in sorted(items, key=lambda it: it[0]):
        toned = card if depth > 0.99 else cv2.convertScaleAbs(card, alpha=0.55 + 0.45 * depth)
        quad_warp(dst, toned, pts, op=1.0, shadow=0.52)


def sprocket_filmstrip(
    dst: np.ndarray,
    frame_idx: int,
    label: str = "FLASHBACK",
    index_str: str = "01",
    strip_w: int = 58,
    fonts_dir: Path | None = None,
) -> None:
    """Overlay left/right cinema sprocket borders + blinking REC label + frame number."""
    cv2.rectangle(dst, (0, 0), (strip_w, H), (14, 14, 16), -1)
    cv2.rectangle(dst, (W - strip_w, 0), (W, H), (14, 14, 16), -1)
    for y in range(20, H - 10, 62):
        cv2.rectangle(dst, (15, y), (strip_w - 15, y + 34), (218, 226, 232), -1)
        cv2.rectangle(dst, (W - strip_w + 15, y), (W - 15, y + 34), (218, 226, 232), -1)
    # Bottom HUD bar
    cv2.rectangle(dst, (strip_w, H - 110), (W - strip_w, H), (14, 14, 16), -1)
    if (frame_idx // 15) % 2 == 0:
        cv2.circle(dst, (strip_w + 46, H - 55), 9, PALETTE["heart_red"], -1, cv2.LINE_AA)
    draw_words(dst, f"REC  •  {label}", "cond", 34, PALETTE["cream"], strip_w + 205, H - 55, 250, 0, 0.92, 1.0, shadow=0.0, tracking=3, fonts_dir=fonts_dir)
    draw_words(dst, index_str, "cond", 42, PALETTE["gold"], W - strip_w - 58, H - 55, 48, 0, 0.95, 1.0, shadow=0.0, tracking=2, fonts_dir=fonts_dir)
