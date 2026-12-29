# SijoEdit Style Bible

The visual, typographic, color, motion, and finishing specification behind the
SijoEdit vertical scrapbook editing style. Every value below is theme-agnostic
and ready to adapt to any friendship, couple, travel, birthday, team, or
year-in-review reel.

## 1. Canvas & Temporal Grid

| Parameter | Standard | Notes |
| --- | --- | --- |
| Resolution | `1080 x 1920` | 9:16 portrait raster pixels |
| Frame rate | `30 fps` | Constant frame rate (`30/1`), `yuv420p` |
| Base tempo | `96 BPM` | `0.625 s` per beat (`18.75` frames) |
| Bar / cut unit | `2.5 s` (`75 frames`) | 4 beats per sequence block |
| Standard durations | `30 s` / `60 s` / `90 s` | `12` / `24` / `36` modular bars |

**Adapting to another song tempo:**
- If the song is within `±8%` of `96 BPM` (e.g., `89–104 BPM`), pitch-preservingly
  time-stretch via FFmpeg `rubberband=tempo=96/<src_bpm>:pitch=1` so the cut grid
  stays an exact integer `75` frames/bar.
- If the song is far outside that range (e.g., `128 BPM`), recompute `bar_frames = round(fps * 4 * 60 / bpm)` and scale shot timings proportionally.

## 2. Color Palette

Keep all generated illustrations, doodles, Polaroid borders, badges, and ink
accents locked to one cohesive editorial gouache palette:

| Role | Hex | OpenCV BGR | Usage |
| --- | --- | --- | --- |
| Charcoal Espresso | `#1E1A18` | `(24, 26, 30)` | Dark botanical scrapbook paper base |
| Sunlit Parchment | `#F3E7D1` | `(209, 231, 243)` | Cream dot-grid journal paper base |
| Warm Cream | `#FFF2DE` | `(222, 242, 255)` | Polaroid frames, cutout contours, hero titles |
| Mustard Gold | `#F2C14E` | `(78, 193, 242)` | Script subtitles, sunburst rays, stars, badges, underlines |
| Terracotta Coral | `#E26B5B` | `(91, 107, 226)` | Wax seals, hearts, secondary pill badges (`FINAL!`) |
| Sage Green | `#7FA087` | `(135, 160, 127)` | Diagonal washi tape, botanical washes, calm accents |
| Charcoal Ink | `#221C18` | `(24, 28, 34)` | Hand-drawn ink outlines, handwritten captions on cream |
| Pixel Heart Red | `#F7443D` | `(61, 68, 247)` | Pulsing pixel heart accent |

## 3. Film Grade & Optical Finish

Apply uniformly at the final compositor pass so disparate smartphone cameras,
indoor shots, and outdoor clips feel shot on the same warm stock:

1. **Print S-curve LUT (per-channel BGR):** Soft lifted blacks, warm highlights,
   restrained cool shadows. Control points:
   - Input levels: `[0, 16, 45, 92, 134, 180, 224, 255]`
   - B channel: `[10, 19, 43, 88, 130, 174, 214, 244]`
   - G channel: `[7, 15, 42, 92, 137, 183, 225, 250]`
   - R channel: `[7, 15, 43, 96, 142, 189, 231, 253]`
2. **Dual-side light leaks:** Soft vertical edge glows (warm amber/gold + gentle
   cool rim) blended lightly at transitions and bright reveals.
3. **Animated film grain:** Low-amplitude zero-mean Gaussian luminance noise
   cycled across `8` cached tiles (`std ~ 5.5` scaled mildly) so static paper
   stays alive.
4. **Soft vignette:** Subtle darkening toward the outer corners (`5–12%`),
   leaving faces and center Polaroids luminous.
5. **Rewind / flashback grade:** Desaturated `0.85–0.97` monochrome with optional
   slight warm sepia lift for older-year clips; transition progressively back to
   full color when returning to the present year.

## 4. Typography Pairing (OFL Google Fonts)

| Role | Recommended Font | Style / Weight | Usage |
| --- | --- | --- | --- |
| Hero Display | `DM Serif Display` | Regular / Italic | Large opening year (`<YEAR>`), editorial headings |
| Handwritten Script | `Caveat` | Variable `Weight=620` | Subtitle phrases, Polaroid captions, finale question |
| Micro UI / Credits | `Barlow Condensed` | Bold, uppercase, tracked (`+5px`) | Name credits, pill badges, `REC •` rewind stamps |

- When rendering handwritten text, animate left-to-right alpha reveal synced
  with a soft pen/pencil underline stroke drawn beneath the key word.
- Add a soft drop shadow under light text placed on busy video, and keep dark
  charcoal ink text on sunlit cream Polaroid chins.
- Offline fallback order: system Serif (`DejaVuSerif`, `LiberationSerif`),
  Italic (`NotoSerif-Italic`, `FreeSerifItalic`), Condensed Sans (`NotoSans-Bold`).

## 5. Motion Physics & Handmade Life

- **Smoothstep (`ease`):** `u*u*(3 - 2*u)` — camera drifts, fades, cross-blends.
- **Cubic ease-out (`ease_out`):** `1 - (1 - u)**3` — title arrivals, card slides, brush wipes.
- **Spring overshoot (`spring_pop`):** `1 - exp(-6.5*u) * cos(11*u)` — snappy
  tactile pop-ins for stickers, Polaroids, wax seals, and pill badges (`8–15` frames).
- **Stop-motion ink boil (`~7.5 Hz`):** Quantize frame index `q = n // 4` (at 30 fps)
  and derive deterministic tiny jitter (`dx, dy in [-2, +2] px`, `d_angle in [-1.6°, +1.6°]`,
  `d_scale in [0.985, 1.015]`) seeded per sticker ID so elements feel genuinely
  hand-animated without chaotic vibration.
- **3D Carousel Projection:** Place cards around a vertical cylinder (`radius ~ 1060 px`),
  project corners via `q = focal / (focal + z)` (`focal ~ 1520 px`), cull back-facing
  cards (`cos(ang) < 0.3`), depth-sort by `cos(ang)`, darken side cards (`0.55 + 0.45*z`),
  add gentle sinusoidal roll sway (`±6°`), and zoom continuously through the centered
  hero card at the end of the intro.
- **Cutout Sunburst Halo:** Scale the color foreground cutout forward faster than
  the desaturating B&W background (`1.04–1.09x`), stroke a dilated cream contour
  around the alpha silhouette (`15–21 px` ellipse dilation), and spin golden wedge
  sunburst rays softly behind the foreground.

## 6. Signature Transitions

1. **Beat Cut + Micro-Zoom / Flash:** Snap on the `2.5 s` bar downbeat with a
   2–4 frame soft warm exposure kiss (`+8%` to `+18%` lift) or quick `1.04 -> 1.00` punch.
2. **Zoom-Through Hero Card:** Expand the front carousel card past full bleed
   while fading the title up and out.
3. **Dry-Brush Wipe:** Precompute a multi-octave noise + directional streak
   `brushtime` arrival field so the incoming shot paints organically across the
   outgoing frame over `15–19` frames (`0.5–0.63 s`).
4. **Chromatic Glitch / Slice Hit:** For energetic cuts and *Then vs Now* morphs,
   run `4–8` frames of horizontal strip displacement plus R/B channel offset
   (`±6 to ±22 px`) ramping cleanly in and out.
5. **Directional Whip Pan Blur:** Horizontal or vertical motion blur kernel on
   `4–6` edge frames bridging high-energy handheld clips.
6. **Outro Fade-to-Black:** Smooth `0.6–0.7 s` video fade to black locked to the
   final tail of the `2.0 s` audio fade-out.

## 7. Restraint & Visual QA Rules

- **Background cadence:** Never run two identical static paper spreads back-to-back.
  Pattern: Dark spread → Full-bleed motion / strip → Cream spread → Rewind/motion → Finale painting.
- **Calm center rule:** Keep the center `70–75%` of textured backgrounds dark (or
  clean parchment) and low-contrast so tilted Polaroids pop without clutter.
- **Face & text safety:** Never let stickers, wax seals, postage stamps, tape, or
  badges overlap faces, eyes, or caption baselines. Give every stamp `>= 18 px` margin.
- **Breathe on emotion:** Reserve at least `20–30%` of the timeline for unhurried,
  full-bleed slow-motion clips with minimal overlays (corner ticks + tiny dust + 1 accent sticker).
- **Zero borrowed identity:** Always replace every placeholder title, year, badge
  label, credit line, and closing question with copy tailored to the current user's media.
