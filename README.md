# sijoedit-skill

A portable Agent Skill for creating stylized vertical **9:16 editorial-scrapbook recap reels** (`30s`, `60s`, `90s+`) in **Antigravity**, **Claude**, and **ChatGPT / Codex**.

![SijoEdit Style Kit — palette and die-cut sticker language](docs/style-kit-banner.jpg)

Contains **editing style, animation recipes, illustration prompt templates, and reusable Python/FFmpeg scripts only**—no personal clips, photos, audio, or sample footage are included.

## Style Showcase

*All previews below are original illustrative mockups showing the visual language only (no real photos or edited user videos).*

| 3D Carousel Intro | Cutout Pop & Flashback Filmstrip | Sunlit Cream Journal Spread |
| :---: | :---: | :---: |
| ![3D Rotating Photo Carousel Intro mockup](docs/preview-01-carousel.jpg) | ![Cutout Pop with Sunburst Rays and 35mm Filmstrip mockup](docs/preview-02-cutout-filmstrip.jpg) | ![Sunlit Cream Dot-Grid Journal Spread mockup](docs/preview-03-journal-spread.jpg) |
| Perspective-projected Polaroid wheel on dark charcoal botanical paper (`#1E1A18`), serif year + handwritten script reveal, and zoom-through opener. | Color foreground cutout popping off a monochrome frame with cream die-cut contour, rotating sunburst halo, `REC • FLASHBACK` sprockets, and pill badge. | Warm ivory dot-grid parchment (`#F3E7D1`), overlapping tilted Polaroids, torn washi tape, corner garlands, wax seal heart, and handwritten caption. |

## Style Highlights

- `1080 x 1920 @ 30 fps`, **96 BPM** beat-locked `2.5 s` (75-frame) bar grid
- 3D perspective rotating photo carousel + hero zoom-through transition
- Foreground subject cutout pops with cream die-cut contour & rotating sunburst halo
- `DISOpticalFlow` slow-motion speed ramps (`ease_in`, `ease_out`, `s_curve`)
- Alternating dark charcoal botanical grid and sunlit cream dot-grid paper spreads
- Die-cut gouache stickers with spring-overshoot pop-ins & `~7.5 Hz` stop-motion ink boil
- Vintage sprocket rewind filmstrip (`REC •`), triple-strip staggered mono-to-color reveals
- Dry-brush wipes, chromatic slice glitches, whip-pan blur, and print S-curve film grade
- `DM Serif Display` + `Caveat` + `Barlow Condensed Bold` typography pairing
- Pitch-preserved `rubberband` custom-music beat sync, procedural tactile SFX, and `-15.5` to `-16.0 LUFS` verification
- Atmospheric Polaroid finale with handwritten closing prompt and cosine fade-out

## Install

### Antigravity
Global:
```bash
git clone https://github.com/sijomonps/sijoedit-skill.git ~/.gemini/config/skills/sijoedit-skill
```
Or per-project inside `.agents/skills/sijoedit-skill`.

### Claude Code / Claude.ai
Claude Code:
```bash
git clone https://github.com/sijomonps/sijoedit-skill.git ~/.claude/skills/sijoedit-skill
```
Claude.ai: download this repo as a ZIP (`Code -> Download ZIP`) and upload it in Skills settings (keeping `SKILL.md` inside the top-level `sijoedit-skill/` folder).

### ChatGPT / Codex
```bash
git clone https://github.com/sijomonps/sijoedit-skill.git ~/.codex/skills/sijoedit-skill
```
Invoke explicitly with `$sijoedit-skill` or let the agent discover it automatically when asking for a scrapbook-style vertical highlight reel.

## Requirements (for local rendering)

- `ffmpeg` and `ffprobe` (with `rubberband` and `ebur128` filters recommended)
- Python 3.10+ with packages in `scripts/requirements.txt` (`numpy`, `opencv-python-headless`, `Pillow`, `scipy`)

## Structure

```text
sijoedit-skill/
├── SKILL.md
├── README.md
├── LICENSE
├── agents/openai.yaml
├── docs/
│   ├── preview-01-carousel.jpg
│   ├── preview-02-cutout-filmstrip.jpg
│   ├── preview-03-journal-spread.jpg
│   └── style-kit-banner.jpg
├── references/
│   ├── asset-prompts.md
│   ├── audio-sync.md
│   ├── shot-recipes.md
│   └── style-bible.md
└── scripts/
    ├── audio_sync.py
    ├── audit_export.py
    ├── cut_stickers.py
    ├── prepare_clips.py
    ├── requirements.txt
    └── sijo_fx.py
```

## License

MIT — see [LICENSE](LICENSE).
