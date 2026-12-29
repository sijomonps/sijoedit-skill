---
name: sijoedit-skill
description: >-
  Create stylized vertical 9:16 editorial-scrapbook recap reels (30s, 60s, 90s+)
  from user photos, videos, and optional music using the SijoEdit style: 96 BPM
  beat-locked pacing, 3D rotating photo carousels, cutout pops with sunburst
  halos, optical-flow slow motion, alternating charcoal and cream illustrated
  paper spreads, die-cut stickers with spring-pop and ink-boil motion, filmstrip
  rewind flashbacks, dry-brush and chromatic-glitch transitions, handwritten
  captions, tactile SFX, and an atmospheric Polaroid finale. Use when asked to
  edit videos or photo memories into a polished scrapbook-style reel; do not use
  for plain trimming, subtitle-only jobs, or rigid corporate templates.
license: MIT
metadata:
  version: "1.0.0"
  format: "9:16 vertical 1080x1920 @ 30fps"
  compatibility: "Antigravity, Claude (Code and web), ChatGPT / Codex"
---

# SijoEdit Style Skill

Turn a folder of raw photos and video clips (plus optional music) into a tactile,
editorial-scrapbook vertical reel (`1080 x 1920`, `30 fps`, H.264/AAC) inspired
by warm indie zines, analog Polaroids, and beat-synced kinetic motion.

This skill contains **editing style, motion recipes, and reusable tooling only**
— never reuse or reference media from another person's project.

## Core Aesthetic Signature

- **Rhythm:** 96 BPM bar grid (`1 bar = 4 beats = 2.5 s = 75 frames` at 30 fps).
  Duration scales cleanly in bars: `30 s` (12 bars), `60 s` (24 bars), `90 s` (36 bars).
- **Alternating textures:** Never repeat one wallpaper across adjacent spreads.
  Alternate dark charcoal botanical grid paper (`#1E1A18`), sunlit cream dot-grid
  journal paper (`#F3E7D1`), full-bleed motion shots, and an atmospheric finale painting.
- **Kinetic handmade feel:** Spring-overshoot pop-ins, `~7.5 Hz` stop-motion
  hand-drawn wobble ("boil"), torn washi tape, corner botanical garlands,
  self-drawing pen underlines, pulsing pixel hearts, and beat-synced golden dust.
- **Warm film finish:** Print S-curve LUT (lifted blacks, warm highlights, cool
  shadows), subtle dual-side light leaks, light animated grain, and tactile SFX
  (paper slides, shutter snaps, mechanical film advance).

## Quick Intake (Ask Only What Changes the Edit)

Confirm from the user's request before editing:
1. Source folder (photos, videos, ZIPs/Live Photos, any compilation videos holding multiple clips).
2. Theme, occasion, and optional names/credits/title/year text (`<YEAR>`, `<NEXT_YEAR>`, `<CLOSING_LINE>`).
3. Target duration (`30 s`, `60 s`, `90 s`, or custom multiple of `2.5 s`).
4. Music preference: user-supplied audio file + optional cue timestamp, or original/instrumental score.
   *(If the user pastes a streaming/YouTube link, ask them to supply an MP3/WAV/M4A file; never attempt to bypass platform restrictions.)*

## End-to-End Workflow

1. **Check environment & dependencies.**
   - Check `ffmpeg`/`ffprobe` (confirm `rubberband` and `ebur128` filters) and Python packages (`scripts/requirements.txt`: `numpy`, `opencv-python-headless`, `Pillow`, `scipy`).
   - If system Python lacks them, stage into a temporary project-local `work/lib` (`python3 -m pip install -t work/lib -r scripts/requirements.txt`) or venv so the global system stays clean.
   - Check fonts (prefer OFL Google Fonts `DM Serif Display`, `Caveat`, `Barlow Condensed Bold`; fall back to system serif/script/condensed sans when offline).

2. **Survey all media thoroughly.**
   - Inventory photos and videos with `ffprobe` (dimensions, fps, duration, rotation side data, creation dates, color transfer).
   - Unpack ZIP archives (watch for iOS Live Photo `.jpg + .mov` pairs — save Live Photos for the living finale!).
   - Scan long/compilation videos into contact sheets so hidden sub-memories inside single clips are discovered and timestamped.
   - Separate older-year clips (e.g., prior year) to group into a labeled rewind filmstrip flashback instead of mixing timelines accidentally.

3. **Lock the soundtrack & beat grid.**
   - Read [references/audio-sync.md](references/audio-sync.md) when working with custom music or building SFX.
   - Run `python3 scripts/audio_sync.py analyze --input <music_file> --cue <sec>` to find the strongest bar downbeat and native BPM.
   - Pitch-preservingly stretch to `96 BPM` with FFmpeg `rubberband` pre-roll so transients land tightly on every `2.5 s` bar cut, or design a 96 BPM instrumental arc.

4. **Generate or prepare cohesive editorial assets.**
   - Read [references/asset-prompts.md](references/asset-prompts.md) if image generation is available. Generate 2 textured 9:16 scrapbook backgrounds (dark + cream), 1 atmospheric 9:16 finale backdrop, and 2–4 `2x3` sticker sheets on solid `#FFFFFF`.
   - Extract transparent PNG stickers with `scripts/cut_stickers.py` and **visually inspect the generated dark+cream QA contact sheet** before compositing. Adjust row bands if tall and short items share a sheet.
   - No image-gen tool? Use procedural fallback paper backgrounds (`dot_grid_bg` in `scripts/sijo_fx.py`) and built-in vector doodles.

5. **Prepare slow-motion clips & optional subject masks.**
   - Read [references/shot-recipes.md](references/shot-recipes.md) to pick a `30 s`, `60 s`, or `90 s` modular bar plan.
   - Write a `shots.json` manifest of selected in/out ranges and easing curves (`ease_in`, `ease_out`, `s_curve`, `linear`).
   - Run `python3 scripts/prepare_clips.py --manifest shots.json --out work/clips` for smooth `DISOpticalFlow` frame interpolation (and optional `--onnx-model u2.onnx` subject isolation for hero cutout-pop shots).

6. **Compose & run Preview-First QA.**
   - Read [references/style-bible.md](references/style-bible.md) for exact palette, LUT, typography, motion physics, and transition specs.
   - Build the project's `film.py` on top of `scripts/sijo_fx.py`, rendering in independent `2.5 s` (75-frame) chunks (`part0.mp4 ... partN.mp4`) in parallel.
   - **Always render key preview frames + a full timeline contact sheet first.** Inspect faces, crop framing, contrast, background variety, and sticker/stamp/text clearances before running the full render. Fix overlaps and re-check modified frames.

7. **Render, mix SFX, and export Master + Share + Cover.**
   - Concatenate chunks losslessly with FFmpeg (`-c:v copy`).
   - Generate and mux audio via `python3 scripts/audio_sync.py mix` / `mux` (12 ms raised-cosine fade-in, 2.0 s cosine-power fade-out matching fade-to-black, tactile SFX layered under music, `-c:v copy -c:a aac -b:a 256k -movflags +faststart`).
   - Export:
     - **Master** (`1080x1920`, H.264 high quality, `yuv420p`, `+faststart`)
     - **Share copy** (`-c:v libx264 -preset veryfast -crf 21 -maxrate 8M -bufsize 12M -pix_fmt yuv420p -c:a copy -movflags +faststart`)
     - **Cover JPG** (sharp hero frame from the intro title reveal)
   - Never overwrite prior approved exports when creating a custom-music or upgraded-illustration pass; save versioned filenames side-by-side.

8. **Verify & clean up.**
   - Run `python3 scripts/audit_export.py verify <master.mp4> <share.mp4> --duration <sec> --sheet verify_sheet.jpg` to check resolution, fps, frame count, exact duration, full decode (`-v error -xerror`), EBU R128 loudness (`-15.5` to `-16.0 LUFS`, true peak `<= -2.0 dBFS`), and silence gaps.
   - Visually inspect 2–3 frames extracted directly from the encoded Share MP4 (especially the intro title, a mid-reel collage, and the finale card).
   - Remove temporary `work/`, `syncwork/`, and `__pycache__/` folders after verification, keeping only clean exports and reproducible project scripts/assets.

## Cross-Platform Adaptation

- **Antigravity / Claude Code / Codex (local shell + tools):** Run the bundled Python scripts directly; use any built-in image generator with `references/asset-prompts.md` for bespoke stickers and paper backdrops.
- **Claude.ai / ChatGPT web (container or no image-gen):** Use `scripts/` inside Python/Code Interpreter if FFmpeg is present; otherwise produce a complete, runnable project bundle (scripts + `shots.json` + edit sheet + image prompts) using the reference docs.

## Resource Map

| File | When to read / run |
| --- | --- |
| [references/style-bible.md](references/style-bible.md) | Palette, LUT, typography, easing/boil physics, transitions, layout rules |
| [references/shot-recipes.md](references/shot-recipes.md) | Shot catalog, 30s / 60s / 90s arc blueprints, compilation triage |
| [references/asset-prompts.md](references/asset-prompts.md) | Image-gen prompts for backgrounds, finale painting, and `2x3` sticker sheets |
| [references/audio-sync.md](references/audio-sync.md) | Beat/downbeat sync, `rubberband` pre-roll, SFX cues, loudness mastering |
| [scripts/sijo_fx.py](scripts/sijo_fx.py) | Reusable Python/OpenCV/Pillow style engine & compositing primitives |
| [scripts/cut_stickers.py](scripts/cut_stickers.py) | Slice `2x3` `#FFFFFF` sticker sheets into defringed RGBA PNGs + QA grid |
| [scripts/prepare_clips.py](scripts/prepare_clips.py) | `DISOpticalFlow` slow-mo/speed-ramp extraction + optional ONNX masks |
| [scripts/audio_sync.py](scripts/audio_sync.py) | Downbeat/BPM analysis, `rubberband` beat-lock, SFX synth, lossless mux |
| [scripts/audit_export.py](scripts/audit_export.py) | `ffprobe`, full decode, `ebur128`, silence check, source-coverage audit |
| [scripts/requirements.txt](scripts/requirements.txt) | Python dependencies (`numpy`, `opencv-python-headless`, `Pillow`, `scipy`) |
