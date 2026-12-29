# SijoEdit Illustration & Sticker Asset Prompts

Use these theme-agnostic prompts when an image generation tool is available.
Replace bracketed placeholders (`<...>`) to fit the user's story (friendship,
couple, travel, college, wedding, pet, team, birthday).

**Palette Lock (include in every prompt so all assets feel painted by one artist):**
- Warm cream `#FFF2DE`
- Mustard gold `#F2C14E`
- Terracotta coral `#E26B5B`
- Sage green `#7FA087`
- Charcoal ink `#221C18`
- Style: editorial gouache + crisp warm charcoal ink line-art, subtle paper grain.

---

## 1. Dark Botanical Scrapbook Paper (9:16)

> Generate a vertical 9:16 (portrait, high-resolution) textured background
> illustration for a nostalgic scrapbook film. Style: warm editorial art-journal
> flat-lay texture (no text, no words, no letters, no photos, no borders, no
> people). Color palette: deep warm charcoal-espresso (`#1E1A18`) cotton paper
> with tactile fine grain, subtle faint hand-drawn vintage botanical sprigs
> (tiny leaves and delicate wildflowers) in muted warm gold (`#D8AE48`) and pale
> cream (`#F6E9D2`) tucked near the outer edges and corners, faint tiny scattered
> golden stars/speckles, very subtle dark graph/grid lines at 8% opacity, and a
> soft warm amber vignette glow in the top-left and bottom-right corners. Keep
> the center 70% dark, calm, uncluttered, and low-contrast so tilted Polaroid
> prints pop dramatically on top.

## 2. Sunlit Cream Dot-Grid Journal Paper (9:16)

> Generate a vertical 9:16 (portrait, high-resolution) textured background
> illustration for a nostalgic scrapbook film. Style: warm sunlit vintage cream
> cotton art-journal paper flat-lay (no text, no words, no letters, no photos,
> no people, no frames). Color palette: soft warm ivory/parchment (`#F3E7D1`)
> textured paper with delicate fiber grain, very subtle faint sepia dot-grid
> lines, faint watercolor/gouache washes near the edges in soft sage green
> (`#9DB09E`) and muted honey gold (`#E7C87D`), delicate fine-ink botanical
> sketches (tiny daisies and leafy twigs) tucked gracefully only in the outer
> corners, and a couple of tiny scattered gold flecks. Keep the center 75% calm,
> bright, clean, and uncluttered so Polaroid photos look crisp and editorial on top.

## 3. Atmospheric Finale Backdrop Painting (9:16)

Tailor `<FOREGROUND_FRAME>` and `<LANDSCAPE_SCENE>` to the user's shared motif
(e.g., bus window over misty green hills, café window over rainy street lights,
airplane window over golden clouds, balcony rail over ocean dusk).

> Generate a vertical 9:16 (portrait, high-resolution) editorial gouache and ink
> illustration for the ending backdrop of a nostalgic memory film. Scene:
> looking slightly out through `<FOREGROUND_FRAME>` at twilight over
> `<LANDSCAPE_SCENE>` fading into a warm golden-peach and deep slate-blue sunset
> sky with a soft glowing crescent moon and twinkling stars. Near the outer left,
> right, and bottom corners, keep soft dark framing edges, warm fairy-light
> reflections, tiny hand-drawn wildflowers near the bottom corners, and a tiny
> cream paper airplane soaring across the dusk sky in the upper right. No people,
> no faces, NO text, NO words, NO numbers, NO outer border. Style: warm animated
> cinema meets indie editorial zine gouache with delicate paper grain and fine
> charcoal ink accents. Keep the center area calm, atmospheric, and slightly
> darker so a tilted white Polaroid photo placed in the middle stands out cleanly.

---

## 4. Modular `2x3` Die-Cut Sticker Sheet Template

Generating **6 stickers per square sheet** keeps the style cohesive and fast to cut
out with `scripts/cut_stickers.py`.

> Generate a crisp high-resolution square sticker sheet containing EXACTLY 6
> separate, generously spaced hand-drawn illustrations arranged in a neat
> 2-column by 3-row grid on a completely FLAT, PURE, SOLID WHITE (`#FFFFFF`)
> background with ZERO drop shadows on the background, ZERO borders, ZERO
> dividing lines, ZERO overlapping, and ZERO text unless explicitly specified.
> Style: cohesive editorial gouache + warm crisp charcoal ink line-art, palette
> of warm cream (`#FFF2DE`), mustard gold (`#F2C14E`), soft terracotta coral
> (`#E26B5B`), sage green (`#7FA087`), and charcoal ink (`#221C18`). Bold clean
> hand-inked outlines suitable for cutting out as die-cut scrapbook stickers:
> 1. Top-left: `<ITEM_1>`
> 2. Top-right: `<ITEM_2>`
> 3. Middle-left: `<ITEM_3>`
> 4. Middle-right: `<ITEM_4>`
> 5. Bottom-left: `<ITEM_5>`
> 6. Bottom-right: `<ITEM_6>`
> Give every sticker generous pure white empty margin around it so each item can
> be cropped and cut out cleanly without touching any neighbor or image edge.

### Recommended 4-Sheet Kit (24 Generic Stickers)

- **Sheet A — Journey & Moments**
  1. Cute retro side-view transit vehicle / scooter / car in cream & mustard with tiny heart detail
  2. Cream paper airplane with swirling golden dotted trail loop
  3. Steaming ceramic coffee mug on saucer with cream/gold steam curls
  4. Vintage instant Polaroid camera in charcoal & cream with golden starburst flash
  5. Cozy bowls of favorite food / noodles with rising steam curls
  6. Mini bouquet of cream daisies and sage leaves tied with a mustard ribbon bow
- **Sheet B — Nostalgia & Keepsakes**
  1. Playful hand-drawn golden crown with tiny coral jewels
  2. Retro cassette tape with unraveling ribbon loop
  3. Sleepy golden crescent moon resting on a tiny fluffy cream cloud
  4. Round terracotta coral wax heart seal stamp with scalloped melted edge
  5. Circular illustrated badge of misty hills and winding road (no text)
  6. Stacked vintage notebooks / journal with fountain pen resting on top
- **Sheet C — Tape, Florals & Celebration**
  1. Torn horizontal strip of mustard-gold washi masking tape with cream polka dots & jagged ripped ends
  2. Torn horizontal strip of sage-green & cream diagonal-striped washi tape with jagged ripped ends
  3. Sweeping L-shaped corner garland of cream wildflowers, coral buds, gold stars & sage leaves
  4. Vintage scalloped postage stamp frame with gold sunrays & tiny coral heart (no text)
  5. Cluster of celebration confetti ribbons, tiny stars, gold sparkles & coral hearts
  6. Cute coral heart balloon on a curling ink string with two tiny gold stars
- **Sheet D — Custom Labels & Extras** *(verify exact spelling in output!)*
  1. Scalloped cream postage stamp reading `"<YEAR> -> <NEXT_YEAR>"` with tiny gold star & coral heart
  2. Vintage cream-and-mustard perforated ticket stub reading `"<SHORT_LABEL>"` (e.g., `WINDOW SEAT`, `DAY ONE`, `OUR TRIP`)
  3. Retro over-ear headphones in charcoal & mustard gold with sparkle stars & tiny musical note
  4. Cheerful golden sun with wavy rays and tiny cream cloud tucked in front
  5. Vintage metal paperclip holding a miniature folded striped memo card with coral heart seal
  6. Pair of clinking iced-coffee / tea glasses with straws and golden sparkle rays

---

## 5. Extraction & QA Checklist

- Run `scripts/cut_stickers.py` with `--qa-sheet work/qa_sheet.png`.
- Use `--punch-holes` on items with enclosed white gaps (mug handles, floral
  garlands, bouquet stems, clinking glasses) so white pockets become transparent.
- **Inspect both halves of the QA sheet:**
  - On the **dark** background, catch any white halos or un-punched interior pockets.
  - On the **cream** background, catch any clipped edges or faint speckles.
- If a sheet pairs short horizontal items (washi tapes) with tall items (garlands),
  pass custom `--row-splits 0,0.26,0.65,1.0` so nothing gets sliced in half.
