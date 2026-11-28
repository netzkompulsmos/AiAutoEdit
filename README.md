# 🎬 Video Template Cloner (v2.0)

A lightweight, local tool that analyzes reference TikTok / Reels lyric edit videos, extracts reusable declarative templates, and renders new music edit videos with dynamic motion graphics, camera sway, audio waveforms, and automatically transcribed lyrics.

The **saved template is the single source of truth** (`templates/<name>/template.json`). The renderer reads only this declarative spec (plus assets and the user's files), removing hardcoded presets from the render path.

---

## ⚡ Features

- **Single Source of Truth (Declarative Template Spec v2.0)**:
  - Templates are stored in self-contained folders (`templates/<name>/`):
    - `template.json`: Declarative JSON specification (canvas, palette, fields, camera, and layered timeline scenes).
    - `thumbnail.jpg`: Best representative preview frame.
    - `reference_frames/`: Extracted contact sheet and keyframes (~2 FPS).
    - `assets/`: Extracted crops, fonts, and backgrounds.
  - Layer-based compositing (drawn bottom to top): `background`, `image`, `text`, `shape`, `progress_bar`, `waveform`, `ui_block`, `lyrics`, and `effects`.
  - Layer animation tracks with keyframes and easing curves (`easeOutCubic`, `easeInOutCubic`, `easeOutBack`).
  - Audio reactivity: beat scale punches, loudness bloom, and 3D camera sway.

- **Automated Video Analysis & Draft Template Extraction (`core/analyze.py`)**:
  - `ffprobe` stream metadata extraction (width, height, fps, duration).
  - Scene cut detection via HSV histogram differences.
  - Dominant color palette and vibrant accent extraction via k-means clustering.
  - Optical flow camera motion tracking (zoom in/out trend, pan x/y).
  - **OCR Text Detection (`easyocr`)**: Detects bounding boxes, typography sizes, and separates constant text (titles, artists, watermarks) from changing text regions (lyrics).
  - Card & album cover region detection via contour analysis.
  - Assembles a fully valid `template.json` draft automatically.

- **Round-Trip Fidelity Verification & Auto-Fix Loop (`core/verify.py`)**:
  - Evaluates similarity between the reference video and template render at 10 sample times.
  - Computes **SSIM (Structural Similarity)**, **HSV Color Histogram Correlation**, and **Edge/Text Layout Correlation**.
  - Highlights scenes under 0.60 similarity.
  - Generates labeled side-by-side comparison images in `templates/<name>/verification/`.
  - **Auto-Fix Loop**: Explores numeric parameter adjustments (positions, dimensions, blur) up to 3 rounds to optimize fidelity score.

- **Template Lifecycle Management (`core/template_manager.py`)**:
  - List templates with metadata (name, thumbnail, size, duration, date).
  - Rename, duplicate, and delete templates.
  - Export template folders as `.zip` archives.
  - Import `.zip` template archives directly in CLI or UI.

- **Automatic Local Lyrics Transcription (`core/lyrics_processor.py`)**:
  - Local `faster-whisper` (`tiny`, `base`, `small`, `medium`) with word-level timestamps and VAD filtering.
  - Optional Demucs AI vocal stem isolation.
  - Intelligent 3–8 word display grouping and hallucination suppression.
  - Disk caching at `.cache_audio/<hash>.lyrics.json`.

---

## 🛠️ Installation

### 1. Prerequisites
- **Python 3.11+** (Python 3.12 recommended)
- **FFmpeg & FFprobe** on system `PATH`
  - **Windows**: Install via `winget install Gyan.FFmpeg`
  - **macOS**: `brew install ffmpeg`
  - **Linux**: `sudo apt install ffmpeg`

### 2. Setup Virtual Environment

```bash
git clone https://github.com/your-username/AiAutoEdit.git
cd AiAutoEdit

python -m venv .venv

# Windows:
.\.venv\Scripts\activate
# macOS / Linux:
source .venv/bin/activate

pip install -r requirements.txt
pip install faster-whisper easyocr
pip install demucs torch torchvision torchaudio  # Optional for vocal stem isolation
```

---

## 💻 CLI Usage

### 1. Analyze a Reference Video
Upload a reference video to extract contact sheet frames, OCR text regions, and generate a draft `template.json`:

```bash
python cli.py analyze reference.mp4 --name my_template
```

### 2. Verify Fidelity (Round-Trip Test & Auto-Fix)
Compare rendered template frames against the reference video using SSIM and color histogram correlation:

```bash
python cli.py verify --template my_template
```

Enable the automatic numeric search auto-fix loop:
```bash
python cli.py verify --template my_template --auto-fix --rounds 3
```

### 3. Render a New Video Using Saved Template
Render a new video with your template, song, photo, and automatically transcribed lyrics:

```bash
python cli.py render \
  --template my_template \
  --song new.mp3 \
  --photo cover.jpg \
  --out final.mp4 \
  --auto-lyrics \
  --set SONG_TITLE="Midnight City" ARTIST="M83" EDITOR="@aesthetic"
```

To render a **fast 5-second preview**:
```bash
python cli.py render --template my_template --song new.mp3 --photo cover.jpg --preview --out preview.mp4 --auto-lyrics
```

### 4. Template Lifecycle Management
List, export, import, duplicate, or delete templates:

```bash
# List all templates with dimensions, size, and scene counts
python cli.py templates list

# Export template to portable ZIP
python cli.py templates export my_template --out my_template.zip

# Import template from ZIP archive
python cli.py templates import my_template.zip

# Duplicate template
python cli.py templates duplicate my_template --new-name my_template_v2

# Delete template
python cli.py templates delete my_template -y
```

### 5. Transcribe Audio to Lyrics JSON
```bash
python cli.py transcribe song.mp3 --out lyrics.json --whisper-model small --language auto
```

---

## 🌐 Web UI Studio (Streamlit)

Launch the studio:

```bash
streamlit run app.py
```

### Studio Workspaces:
1. **Video Analysis Lab**: Upload reference video, extract OCR bounding boxes, dominant palette, and auto-generate draft `template.json`.
2. **Edit Template & Layers**: Interactive side-by-side time scrubber comparing reference video against the live rendered template. Inspect and tune layer coordinates, widths, heights, colors, and fonts.
3. **Fidelity Verification Lab**: Runs the SSIM round-trip test, shows overall and per-scene similarity scores, and generates side-by-side verification frames.
4. **Render & Export Lounge**: Dynamically builds the input form from `template.fields` (title, artist, cover photo, audio). Transcribe lyrics automatically, adjust time shift, preview 5s, and render full video.
5. **My Templates**: Inspect all saved templates, thumbnails, scenes, dimensions, and use one-click buttons to Duplicate, Delete, Export ZIP, or Import ZIP.

---

## ⚖️ Legal & Safety Notice

> **WARNING**: Use only songs, images, and references you have the right to use.
