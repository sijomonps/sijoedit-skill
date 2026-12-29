# SijoEdit Audio Sync, SFX & Mastering Guide

Locking cuts, pop-ins, and tactile SFX cleanly to the music is what makes a
scrapbook reel feel effortlessly rhythmic instead of like a slideshow.

## 1. Soundtrack Modes

### Mode A: User-Supplied Music File (Preferred)
If the user supplies an MP3/WAV/M4A (and optionally a cue timestamp like `0:29`),
use `scripts/audio_sync.py`:

```bash
python3 scripts/audio_sync.py analyze --input song.mp3 --cue 29.0
```

This scans onset energy to report:
1. Detected native tempo (`src_bpm`, typically `80–125 BPM`)
2. Strongest bar downbeat within `±3 s` of `--cue` (`downbeat_sec`)
3. Remaining song duration to confirm coverage for the target video length

**Why `rubberband` needs a pre-roll:**
Starting `rubberband` right on a sharp downbeat can smear the first clap or drum
transient. Instead, trim starting `2.4 s` *before* the downbeat (in stretched
time, `2.5 s` before), run `rubberband`, and trim off the exact `2.5 s` lead-in:

```text
START_PAD = downbeat_sec - (2.5 * tempo_factor)
atrim=start=<START_PAD>,asetpts=PTS-STARTPTS,
volume=-5dB,aresample=48000,
rubberband=tempo=<tempo_factor>:pitch=1:channels=together:pitchq=quality:transients=crisp,
atrim=start=2.5,asetpts=PTS-STARTPTS
```

**Clean start & ending fades:**
- **Opening (`12 ms` raised-cosine fade-in):** Removes any mid-waveform DC click
  while keeping an opening clap/kick transient crisp.
- **Closing (`2.0 s` cosine-power fade-out):** Multiply tail samples by
  `cos(0.5 * pi * i / (N - 1)) ** 1.35`, ending on exact `0.0`, matched to the
  video's `~0.65 s` fade-to-black.

### Mode B: Original / Instrumental Score (When No Song Is Provided)
If audio generation is available, request a warm, dynamic, **96 BPM**
no-vocal track built around clear `5 s` / `10 s` structural arcs:
- **Opening (`0–5 s`):** Soft reverse swell into delicate fingerpicked guitar / piano hook.
- **Memories (`5–15 s`):** Warm rounded bass and crisp gentle drums enter.
- **Lift (`15–25 s`):** Bright strings or countermelody bloom over bouncing beat.
- **Home (`25–30 s`):** Pull back to opening motif and resolve cleanly into final chord.

For `60 s` or `90 s` edits, generate a second matching movement (entering on a
`2.5 s` bar seam with a `0.30 s` crossfade) and reprise the final `5 s` cadence
over the finale Polaroid card.

## 2. Procedural Tactile SFX Layer

Synthesized bandpass-filtered noise bursts add subtle physical warmth beneath
the music (`audio_sync.py` generates all four automatically from a cue JSON):

| SFX Type | Bandpass / Envelope | Placed On |
| --- | --- | --- |
| **Paper slide** | `140–1050 Hz` + faint `1300–4500 Hz` shimmer, Gaussian peak at `0.59 * dur` | Major `2.5 s` bar cuts & card deck sweeps |
| **Camera shutter snap** | 5 staggered damped clicks (`1800 / 570 / 2400 / 700 / 4100 Hz` over `71 ms`, slight L→R pan) | Hero cutout pop, Polaroid drops, finale freeze |
| **Film advance** | `16` rapid `630–3400 Hz` micro-clicks every `67 ms`, gently tapering | Opening of the `REC • <PREV_YEAR> REWIND` filmstrip |
| **Sparkle tick** | `7` airy `2600–6600 Hz` `sin^3` chimes every `105 ms`, panning L→R | Title / finale handwriting reveal completion |

Keep SFX subtle (`~8–14 dB` below the music bed) so it feels like real paper and
shutter warmth, never distracting clicks.

## 3. Lossless Video Mux & Mastering Targets

Always preserve the rendered video stream when swapping or polishing audio:

```bash
ffmpeg -v error -y -i video_master.mp4 -i mixed.wav \
  -map 0:v -map 1:a -c:v copy -c:a aac -b:a 256k \
  -movflags +faststart out_master.mp4
```

**Verification targets (enforced by `scripts/audit_export.py`):**
- Sample rate / channels: `48000 Hz`, stereo (`2 ch`), AAC `256 kbps`
- Integrated loudness: **`-15.5` to `-16.0 LUFS`** (balanced for mobile speakers & Reels)
- Loudness range (`LRA`): calm and cohesive (`~2–6 LU`)
- True peak: **`<= -2.0 dBFS`** (zero inter-sample clipping)
- Drift check: exact video & audio duration match (`±0.05 s`), zero unintended dead silence gaps (`-55 dB` for `>= 0.7 s`).
- Cut-to-beat check: aim for median cut-to-peak offset `<= 25 ms`.
