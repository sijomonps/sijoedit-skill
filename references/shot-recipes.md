# SijoEdit Shot Recipes & Narrative Arc Blueprints

Every SijoEdit video is composed from modular **`2.5 s` (75-frame) sequence blocks**
locked to a `96 BPM` 4-beat bar. Mix and match shots from the catalog below to
fit any media count and duration.

## 1. Media Triage Before Sequencing

1. **Detect hidden sub-memories:** Any video longer than `~8 s` (especially a
   compilation reel) should be sampled into a `1 fps` contact sheet. Split distinct
   moments inside it into separate `shots.json` entries with tight in/out points.
2. **Honor chronology (optional flashback):** If some media comes from a previous
   year (`<PREV_YEAR>`), group it into a dedicated **Rewind Filmstrip** section early
   in the video, clearly labeled `REC • <PREV_YEAR> REWIND`, then bridge into the
   main year with a handwritten line like `"and then, <YEAR>"`.
3. **Preserve Live Photos & strong stills:**
   - Use a sharp, expressive group/duo frame for the **Cutout Hero Pop**.
   - Use a sweet candid close-up or Live Photo `.mov` for the **Finale Card** so
     the ending breathes gently before freezing into a Polaroid.
   - Use wide/group photos in `polaroid_collage_deck` or `cream_journal_spread`
     so faces stay large and readable on `9:16`.
4. **Source coverage audit:** Track which source files appear in each bar (e.g.,
   with `audit_export.py`'s `write_coverage_report`) so maximum distinct memories
   are included when the user asks for an extended cut.

## 2. Signature Shot Catalog

| Shot Type | Duration | Visual Recipe | Motion / SFX Accent |
| --- | --- | --- | --- |
| `intro_carousel` | `1–1.5 bars` (`2.5–3.75 s`) | Dark botanical grid + 3D perspective carousel of 8–10 cream-bordered prints + `<YEAR>` serif + `<SUBTITLE>` script + subtle credits bar + paper plane | Gentle roll sway, cards darken on sides, zoom-through front card; paper slide SFX |
| `cutout_hero_pop` | `0.5–1 bar` (`1.25–2.5 s`) | Full-bleed photo desaturating to B&W behind an isolated color foreground cutout + dilated cream contour + rotating golden sunburst rays + crown/sparkle doodle + bottom pill badge | Cutout scales faster than plate (`1.05–1.09x`), spring-pop badge, confetti puff |
| `rewind_filmstrip` | `2–4 bars` (`5–10 s`) | Sprocket-hole film borders left/right + blinking red dot `REC • <PREV_YEAR> REWIND` + frame counter `01..04` + monochrome/sepia clips & sub-beat paired stills | Mechanical film advance SFX on entry, crisp slide-ins for paired prints |
| `slowmo_breather` | `1 bar` (`2.5 s`) | Full-bleed optical-flow slow-mo video (`ease_out` or `s_curve` ramp) + subtle viewfinder corner ticks + tiny floating dust + 1 tasteful sticker or short script cue | Minimal clutter; emotional anchor between dense collages |
| `stacked_triple_strips` | `1 bar` (`2.5 s`) | 3 horizontal bands (`~634 px` tall, `~9 px` dark gap) sliding in from alternating left/right directions with staggered B&W-to-color sweeps | Kinetic badges (`ROUND 01 / 02 / FINAL!`, `ON THE ROAD`, `MILES`), animated icon along divider |
| `split_screen_pair` | `1 bar` (`2.5 s`) | 2 stacked panels (e.g., two sides of a conversation, reaction + action) separated by a thin taped seam | Alternating micro-zoom, tiny icon/vehicle gliding along the seam, pill badge |
| `dark_polaroid_spread` | `1 bar` (`2.5 s`) | Dark botanical paper + 1–2 tilted Polaroids (`±4°`) pinned with gold/sage washi tape + floating stickers (camera, moon, headphones, coffee) + corner stars | Spring-pop entry, `7.5 Hz` ink boil, shutter snap SFX |
| `cream_journal_spread` | `1 bar` (`2.5 s`) | Sunlit cream dot-grid paper + botanical corner garlands + 1–2 tilted prints + wax seal / postage stamp + handwritten caption + self-drawing gold underline | Sub-beat reveal, gentle parallax zoom inside prints |
| `polaroid_collage_deck` | `1 bar` (`2.5 s`) | Fast `0.83 s` triplet deck: 3 tilted Polaroids slap onto the frame in sequence (`1/3 bar` each), alternating paper background or blurred echo | Paper slide + crisp shutter snap on every card landing |
| `then_vs_now_morph` | `1–2 bars` (`2.5–5 s`) | Single centered Polaroid over dark botanical paper holding a B&W throwback photo, morphing via chromatic slice-glitch or dry-brush into the matching present-day color photo | Handwritten caption (`"Same vibe, new chapter."` / custom line) + golden underline + paper plane trail |
| `finale_card` | `2 bars` (`5.0 s`) | Full-bleed live/moving portrait or photo zooming out cleanly into a tilted Polaroid over the atmospheric twilight backdrop painting; `<YEAR> -> <NEXT_YEAR>` stamp, gold tape, wax seal, paper plane, handwritten `<CLOSING_LINE>` + underline + credits + pulsing pixel heart | Slow reveal, gentle floating sparkles, `0.65 s` fade to black synced to `2.0 s` audio fade-out |

## 3. Duration Arc Blueprints

### 30-Second Reel (12 bars × 2.5 s)
1. **Bars 1–2 (`0–5 s`):** `intro_carousel` (0–3.75 s) zooming into `cutout_hero_pop` (3.75–5 s).
2. **Bars 3–4 (`5–10 s`):** High-energy opener clip + punchy visual transition (dry-brush or iris/zoom flash) → `stacked_triple_strips` (hero action/duo moments).
3. **Bars 5–6 (`10–15 s`):** `slowmo_breather` → dry-brush wipe → second `slowmo_breather` or `cutout_hero_pop`.
4. **Bars 7–8 (`15–20 s`):** `polaroid_collage_deck` (triplet slap) → `split_screen_pair`.
5. **Bars 9–10 (`20–25 s`):** `cream_journal_spread` or `stacked_triple_strips` (second theme) → `slowmo_breather`.
6. **Bars 11–12 (`25–30 s`):** `finale_card` (live clip / portrait pulling back over twilight backdrop → closing line → fade to black).

### 60-Second Reel (24 bars × 2.5 s)
- **Act I — Hook (`0–10 s`, Bars 1–4):** `intro_carousel` + `cutout_hero_pop` + 2 quick energetic/rewind bars.
- **Act II — Story & Energy (`10–25 s`, Bars 5–10):** Alternate `cream_journal_spread`, `stacked_triple_strips`, `slowmo_breather`, `dark_polaroid_spread`, and `split_screen_pair`.
- **Act III — Heartbeat (`25–42.5 s`, Bars 11–17):** Feature a `then_vs_now_morph` (2 bars) flanked by candid slow-mo breathers and a `polaroid_collage_deck`.
- **Act IV — Climax & Home (`42.5–60 s`, Bars 18–24):** High-energy triple-strip montage, calm golden-hour slow-mo, final dark portrait spread, and `finale_card` (Bars 23–24).

### 90-Second Extended Reel (36 bars × 2.5 s)
- **Act I — Opening & Flashback (`0–15 s`, Bars 1–6):** `intro_carousel` (0–2.6 s) → `cutout_hero_pop` (2.6–4.0 s) → 4 bars `rewind_filmstrip` (`01..04`) for prior-year media.
- **Act II — Present Chapter (`15–30 s`, Bars 7–12):** `"and then, <YEAR>"` slow-mo opener → group/candid clip → dark Polaroid spread → triplet collage deck → `then_vs_now_morph` (2 bars, `25–30 s`).
- **Act III — Playful Montage (`30–50 s`, Bars 13–20):** Rapid visual contrast every bar: food/coffee clip → split-screen pair → commute selfie → `stacked_triple_strips` action sequence → cream journal crown payoff → outdoor slow-mo breathers → `cutout_hero_pop` (second hero cutout) → cream spread + dark card deck.
- **Act IV — Warmth & Climax (`50–77.5 s`, Bars 21–31):** Candid viewfinder clip → dark Polaroid → split-screen conversation → cream portrait → golden sparkle selfie → alternating dark/cream Polaroids, `stacked_triple_strips` journeys, and intimate slow-mo breathers.
- **Act V — Resolution (`77.5–90 s`, Bars 32–36):** Final `stacked_triple_strips` → golden light slow-mo → full-bleed portrait with handwritten theme word → `finale_card` (Bars 35–36, `85–90 s`).

## 4. Micro-Timing Checklist

- Trigger **handwriting reveals** `0.15–0.35 s` after the Polaroid settles, completing within `0.8–1.2 s` so viewers comfortably read the line before the bar ends (hold finale question at least `2.2 s` fully visible).
- Trigger **cutout pops** on the bar downbeat (`k = 0`) and keep the B&W background desaturating smoothly over frames `0–18`.
- Avoid placing **two `stacked_triple_strips` or two `polaroid_collage_deck` blocks back-to-back** — always cushion dense multi-panel layouts with a single calm frame.
- Give **every clip in a `rewind_filmstrip` or `stacked_triple_strips` an explicit aspect-safe focal center `(fx, fy)`** (`fy ~ 0.25–0.40` for portraits so tops of heads are never cropped).
