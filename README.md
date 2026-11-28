# 🎬 Video Template Cloner

A lightweight, local tool that analyzes reference TikTok / Reels lyric edit videos, extracts reusable beat-synced templates, and renders new music edit videos with dynamic effects, camera sway, audio waveforms, and typography.

---

## ⚡ Features

- **Video & Scene Analysis**:
  - `ffprobe` metadata extraction (resolution, fps, duration, audio presence).
  - Scene cut detection via HSV histogram comparison (`cv2.compareHist`).
  - Contact sheet frame extraction (~2 FPS) for manual or AI visual inspection.
  - Dominant color palette extraction via k-means clustering.
  - Camera motion estimation (pan, tilt, zoom in/out) via Farneback optical flow.
  - Audio loudness envelope and beat drop correlation.
  - *Optional AI Vision*: Generates layout and styling descriptions with Gemini or Anthropic if an API key is present in `.env`.

- **Modular Effect Building Blocks (Pillow + OpenCV)**:
  1. `beat_zoom`: Punch zoom on strong beats with exponential decay easing.
  2. `camera_sway`: Smooth 3D-like perspective tilt (±6°) via `cv2.warpPerspective`.
  3. `glow_pulse`: Audio loudness-reactive bloom and highlight glow.
  4. `rgb_split_glitch`: Chromatic aberration offset on drops and lyric changes.
  5. `film_grain & vignette`: Procedural noise overlay and radial edge darkening.
  6. `typing_text`: Typewriter text pop-in with blinking cursor caret.
  7. `lyric_lines`: Centered active lyric line with faded ghost copy of the previous line.
  8. `player_card`: Floating music player card with album art, title, artist, live progress bar, timestamps (`0:15 / -2:45`), and reactive waveform.
  9. `search_screen_intro`: TikTok/Spotify search page intro zooming into the player scene.
  10. `photo_background`: Blurred, darkened, vignetted background with Ken Burns motion.

- **3 Ready Built-in Presets**:
  - `code_editor_lyrics`: Vertical 9:16 (1080x1920), starry background, neon syntax-comment lyrics, editor status bar.
  - `spotify_card_bw`: Landscape 16:9 (1920x1080), monochrome black-hole aesthetic, 3D floating player card, audio waveform.
  - `search_to_player_lyrics`: Portrait 4:5 (1080x1350) or 9:16, search UI intro zooming into player with serif uppercase lyrics.

- **Direct Stream Rendering**:
  - Renders frame-by-frame and streams raw BGR frames directly to `ffmpeg`'s stdin pipe.
  - Low memory footprint: never stores whole videos in RAM.
  - Fast 5-second low-resolution preview mode.
  - Audio feature caching in `.cache_audio/` keyed by file hash.

---

## 🛠️ Installation

### Prerequisites
- **Python 3.11+**
- **FFmpeg & FFprobe** on system `PATH`
  - **Windows**: Install via `winget install Gyan.FFmpeg` or download from [gyan.dev](https://www.gyan.dev/ffmpeg/builds/) and add to PATH.
  - **macOS**: Install via `brew install ffmpeg`.

### Setup

```bash
# Clone or navigate to the project directory
cd "c:\ai autoedit"

# Create a virtual environment (optional but recommended)
python -m venv venv

# Activate virtual environment
# Windows:
.\venv\Scripts\activate
# macOS / Linux:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### Optional API Keys (.env)

If you wish to enable AI Vision descriptions:
```bash
cp .env.example .env
```
Open `.env` and set `GEMINI_API_KEY=your_key` or `ANTHROPIC_API_KEY=your_key`.

---

## 💻 CLI Usage

### 1. Analyze a Reference Video
Analyzes `reference.mp4`, generates contact sheet frames, detects scene changes, dominant palette, and saves `templates/<name>/template.json`:

```bash
python cli.py analyze reference.mp4 --name my_template
```

Optional: specify a preset override:
```bash
python cli.py analyze reference.mp4 --name my_template --preset code_editor_lyrics
```

### 2. Render a New Edit Video
Renders a video with a new song, background photo, lyrics, and custom text placeholders:

```bash
python cli.py render \
  --template my_template \
  --song new_song.mp3 \
  --photo cover.jpg \
  --out final_edit.mp4 \
  --set SONG_TITLE="Midnight Echoes" ARTIST="Neon Horizon" EDITOR="@aesthetic_vibes"
```

To render a **fast 5-second preview**:
```bash
python cli.py render --template my_template --song new_song.mp3 --preview --out preview.mp4
```

With an external lyrics file:
```bash
python cli.py render --template my_template --song new_song.mp3 --lyrics lyrics.txt --out final_edit.mp4
```

---

## 🌐 Web UI (Streamlit)

Launch the local interactive web interface:

```bash
streamlit run app.py
```

The web UI contains 3 intuitive tabs:
1. **Analyze Video**: Upload a reference video, inspect the extracted contact sheet, color palette, scene cut timeline, and AI style description.
2. **Edit Template**: Tweak sliders (beat zoom strength, 3D tilt, glow bloom, glitch offset, font size), select presets, and adjust placeholder defaults.
3. **Generate Video**: Upload a new song and photo, edit or paste lyrics, select output resolution (9:16 vertical, 16:9 landscape, 4:5 portrait), generate a 5-second quick preview, render the full video with a progress bar, and download the MP4.

---

## 📝 Lyrics Format Support

The lyrics processor accepts three formats:

1. **Seconds | Line**:
   ```
   2.0 | First line of the song
   6.5 | Staring at the ceiling
   11.0 | When the bass drops
   ```
2. **LRC Format**:
   ```
   [00:02.00] First line of the song
   [00:06.50] Staring at the ceiling
   [00:11.00] When the bass drops
   ```
3. **Plain Text Lines**:
   ```
   First line of the song
   Staring at the ceiling
   When the bass drops
   ```
   *(Evenly distributed across the song duration)*

---

## 🧪 Running Unit Tests

Run the test suite to verify beat detection, caching, placeholder substitution, and the render engine:

```bash
python -m unittest discover tests -v
```

---

## ⚖️ Legal & Copyright Notice

> **WARNING:** Only use songs and lyrics you have the right to use.
