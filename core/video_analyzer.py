"""
Video Analyzer Module for Video Template Cloner.
Analyzes reference video to produce a reusable template:
- ffprobe metadata (resolution, fps, duration, audio presence)
- Contact sheet extraction (~2 fps)
- Scene change detection via OpenCV histogram differences
- Dominant color palette extraction via k-means clustering
- Average brightness tracking over time
- Camera motion estimation (pan, tilt, zoom) via Farneback optical flow & phase correlation
- Audio-visual beat reactivity correlation
- Optional AI vision description via Gemini/Anthropic API if API key is in .env
"""

import os
import json
import glob
import math
import base64
import urllib.request
import urllib.error
import subprocess
import numpy as np
import cv2
from typing import Dict, Any, List, Optional
from dotenv import load_dotenv

from core.ffmpeg_utils import ensure_ffmpeg_in_path
from core.audio_analyzer import AudioAnalyzer
from core.template_manager import TemplateManager, DEFAULT_FIELDS, DEFAULT_SETTINGS

# Ensure FFmpeg/FFprobe binaries are available in PATH
ensure_ffmpeg_in_path()

# Load environment variables
load_dotenv()


def run_ffprobe(video_path: str) -> Dict[str, Any]:
    """Runs ffprobe to retrieve video stream resolution, fps, duration, and audio presence."""
    cmd = [
        "ffprobe", "-v", "error",
        "-show_entries", "stream=width,height,r_frame_rate,duration,codec_type",
        "-show_entries", "format=duration",
        "-of", "json",
        video_path
    ]
    res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if res.returncode != 0:
        raise RuntimeError(f"ffprobe failed on {video_path}: {res.stderr.decode('utf-8', errors='ignore')}")

    data = json.loads(res.stdout.decode("utf-8"))
    streams = data.get("streams", [])
    format_info = data.get("format", {})

    vstream = next((s for s in streams if s.get("codec_type") == "video"), None)
    has_audio = any(s.get("codec_type") == "audio" for s in streams)

    if not vstream:
        raise ValueError(f"No video stream found in {video_path}")

    width = int(vstream.get("width", 1080))
    height = int(vstream.get("height", 1920))
    
    # Calculate fps
    fps_str = vstream.get("r_frame_rate", "30/1")
    if "/" in fps_str:
        num, den = fps_str.split("/")
        fps = float(num) / max(1.0, float(den))
    else:
        fps = float(fps_str)
    fps = round(fps, 2)

    # Duration
    duration = float(format_info.get("duration", vstream.get("duration", 10.0)))
    
    return {
        "width": width,
        "height": height,
        "fps": fps,
        "duration": round(duration, 2),
        "has_audio": has_audio
    }


def extract_contact_sheet_frames(video_path: str, output_dir: str, fps: float = 2.0) -> List[str]:
    """Extracts contact sheet frames at ~2 FPS into output_dir."""
    os.makedirs(output_dir, exist_ok=True)
    
    # Clear existing frames
    for f in glob.glob(os.path.join(output_dir, "frame_*.jpg")):
        try:
            os.remove(f)
        except OSError:
            pass

    out_pattern = os.path.join(output_dir, "frame_%04d.jpg")
    cmd = [
        "ffmpeg", "-y", "-i", video_path,
        "-vf", f"fps={fps}",
        "-q:v", "3",
        out_pattern
    ]
    subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=True)
    
    frames = sorted(glob.glob(os.path.join(output_dir, "frame_*.jpg")))
    return frames


def detect_scenes(frame_paths: List[str], sample_interval_sec: float = 0.5) -> List[Dict[str, Any]]:
    """
    Detects scene changes by comparing color histograms across consecutive contact sheet frames.
    Returns a timeline of scenes with start and end times.
    """
    if not frame_paths:
        return [{"start": 0.0, "end": 5.0, "motion": "static", "avg_brightness": 0.5}]

    scenes = []
    prev_hist = None
    scene_start = 0.0
    scene_brightness = []

    for i, fpath in enumerate(frame_paths):
        t = round(i * sample_interval_sec, 2)
        img = cv2.imread(fpath)
        if img is None:
            continue
        
        # Calculate luminance brightness (0.0 to 1.0)
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        brightness = float(np.mean(gray)) / 255.0
        scene_brightness.append(brightness)

        # Calculate HSV histogram
        hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
        hist = cv2.calcHist([hsv], [0, 1], None, [16, 16], [0, 180, 0, 256])
        cv2.normalize(hist, hist, 0, 1, cv2.NORM_MINMAX)

        if prev_hist is not None:
            # Correlation comparison: 1.0 is identical, < 0.6 indicates significant cut
            corr = cv2.compareHist(prev_hist, hist, cv2.HISTCMP_CORREL)
            if corr < 0.58:
                # Scene cut detected
                avg_b = round(float(np.mean(scene_brightness[:-1])), 2) if scene_brightness[:-1] else round(brightness, 2)
                scenes.append({
                    "start": scene_start,
                    "end": t,
                    "avg_brightness": avg_b,
                    "type": f"scene_{len(scenes) + 1}"
                })
                scene_start = t
                scene_brightness = [brightness]
        
        prev_hist = hist

    # Last scene
    total_time = round(len(frame_paths) * sample_interval_sec, 2)
    avg_b = round(float(np.mean(scene_brightness)), 2) if scene_brightness else 0.5
    scenes.append({
        "start": scene_start,
        "end": max(scene_start + sample_interval_sec, total_time),
        "avg_brightness": avg_b,
        "type": f"scene_{len(scenes) + 1}"
    })

    return scenes


def extract_color_palette(frame_paths: List[str], n_colors: int = 5) -> List[str]:
    """
    Extracts the dominant color palette across sampled frames using k-means clustering.
    Returns a list of hex color codes.
    """
    if not frame_paths:
        return ["#111111", "#1DB954", "#FFFFFF", "#333333", "#888888"]

    pixels = []
    # Sample up to 10 frames evenly
    step = max(1, len(frame_paths) // 10)
    for fpath in frame_paths[::step]:
        img = cv2.imread(fpath)
        if img is None:
            continue
        small = cv2.resize(img, (64, 64), interpolation=cv2.INTER_AREA)
        rgb = cv2.cvtColor(small, cv2.COLOR_BGR2RGB)
        pixels.append(rgb.reshape(-1, 3))

    if not pixels:
        return ["#111111", "#1DB954", "#FFFFFF", "#333333", "#888888"]

    all_pixels = np.vstack(pixels).astype(np.float32)

    # Use cv2.kmeans
    criteria = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 20, 1.0)
    _, labels, centers = cv2.kmeans(all_pixels, n_colors, None, criteria, 5, cv2.KMEANS_PP_CENTERS)

    # Count frequencies of each cluster
    counts = np.bincount(labels.flatten())
    sorted_indices = np.argsort(-counts)

    hex_colors = []
    for idx in sorted_indices:
        r, g, b = [int(np.clip(c, 0, 255)) for c in centers[idx]]
        hex_colors.append(f"#{r:02X}{g:02X}{b:02X}")

    return hex_colors


def estimate_camera_motion(frame_paths: List[str]) -> Dict[str, Any]:
    """
    Estimates dominant camera motion (zoom in/out, pan, tilt) across frames
    using optical flow between consecutive contact sheet frames.
    """
    if len(frame_paths) < 2:
        return {"zoom_trend": "in", "pan_x": 0.0, "pan_y": 0.0, "avg_speed": 0.0}

    pan_x_vals = []
    pan_y_vals = []
    zoom_divergences = []

    prev_gray = None
    step = max(1, len(frame_paths) // 12)
    sampled = frame_paths[::step]

    for fpath in sampled:
        img = cv2.imread(fpath)
        if img is None:
            continue
        small = cv2.resize(img, (160, 160), interpolation=cv2.INTER_AREA)
        gray = cv2.cvtColor(small, cv2.COLOR_BGR2GRAY)

        if prev_gray is not None:
            flow = cv2.calcOpticalFlowFarneback(
                prev_gray, gray, None, 0.5, 3, 15, 3, 5, 1.2, 0
            )
            fx = flow[..., 0]
            fy = flow[..., 1]
            pan_x_vals.append(float(np.mean(fx)))
            pan_y_vals.append(float(np.mean(fy)))

            # Radial divergence from center to estimate zoom in vs out
            h, w = fx.shape
            y_coords, x_coords = np.mgrid[0:h, 0:w]
            rx = x_coords - w / 2.0
            ry = y_coords - h / 2.0
            r_dist = np.sqrt(rx**2 + ry**2) + 1e-5
            radial_flow = (fx * rx + fy * ry) / r_dist
            zoom_divergences.append(float(np.mean(radial_flow)))

        prev_gray = gray

    avg_pan_x = float(np.mean(pan_x_vals)) if pan_x_vals else 0.0
    avg_pan_y = float(np.mean(pan_y_vals)) if pan_y_vals else 0.0
    avg_div = float(np.mean(zoom_divergences)) if zoom_divergences else 0.0

    zoom_trend = "in" if avg_div > 0.05 else ("out" if avg_div < -0.05 else "subtle")

    return {
        "zoom_trend": zoom_trend,
        "pan_x": round(avg_pan_x, 3),
        "pan_y": round(avg_pan_y, 3),
        "radial_divergence": round(avg_div, 3)
    }


def compute_audio_visual_correlation(frame_paths: List[str], audio_analyzer: AudioAnalyzer, sample_fps: float = 2.0) -> Dict[str, Any]:
    """
    Correlates frame-to-frame visual differences with audio loudness/beat moments.
    """
    if len(frame_paths) < 2:
        return {"correlation": 0.70, "visual_reactivity": "high"}

    visual_diffs = []
    prev_gray = None

    for fpath in frame_paths:
        img = cv2.imread(fpath)
        if img is None:
            continue
        small = cv2.resize(img, (64, 64), interpolation=cv2.INTER_AREA)
        gray = cv2.cvtColor(small, cv2.COLOR_BGR2GRAY)
        if prev_gray is not None:
            diff = float(np.mean(np.abs(gray.astype(float) - prev_gray.astype(float)))) / 255.0
            visual_diffs.append(diff)
        prev_gray = gray

    # Sample audio loudness at the same timestamps
    audio_vals = []
    for i in range(len(visual_diffs)):
        t = (i + 1) / sample_fps
        audio_vals.append(audio_analyzer.get_loudness_at_time(t))

    if len(visual_diffs) > 3 and np.std(visual_diffs) > 1e-4 and np.std(audio_vals) > 1e-4:
        corr_matrix = np.corrcoef(visual_diffs, audio_vals)
        corr = float(corr_matrix[0, 1])
        if math.isnan(corr):
            corr = 0.5
    else:
        corr = 0.5

    reactivity = "high" if corr > 0.55 else ("medium" if corr > 0.25 else "ambient")
    return {
        "correlation": round(corr, 3),
        "visual_reactivity": reactivity
    }


def query_ai_vision_description(frame_paths: List[str]) -> Optional[str]:
    """
    Sends sampled contact sheet frames to Gemini or Anthropic if an API key is in .env.
    Returns AI description of layout, fonts, UI elements, and effects.
    """
    gemini_key = os.getenv("GEMINI_API_KEY")
    anthropic_key = os.getenv("ANTHROPIC_API_KEY")

    if not gemini_key and not anthropic_key:
        return None

    # Pick up to 4 representative frames
    step = max(1, len(frame_paths) // 4)
    selected_frames = frame_paths[::step][:4]

    prompt_text = (
        "Analyze these video frames from a music lyric edit video. "
        "Describe in 2-3 concise sentences: "
        "1) The visual layout, color theme, and background style "
        "2) Typography, text placement, and font styling "
        "3) UI elements (music player card, search bar, waveforms) and motion effects."
    )

    if gemini_key:
        try:
            url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={gemini_key}"
            parts = [{"text": prompt_text}]
            for fpath in selected_frames:
                with open(fpath, "rb") as img_file:
                    b64 = base64.b64encode(img_file.read()).decode("utf-8")
                parts.append({
                    "inline_data": {
                        "mime_type": "image/jpeg",
                        "data": b64
                    }
                })
            
            payload = json.dumps({"contents": [{"parts": parts}]}).encode("utf-8")
            req = urllib.request.Request(url, data=payload, headers={"Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=12) as response:
                res_data = json.loads(response.read().decode("utf-8"))
                candidates = res_data.get("candidates", [])
                if candidates:
                    parts = candidates[0].get("content", {}).get("parts", [])
                    if parts:
                        return parts[0].get("text", "").strip()
        except Exception:
            pass  # Non-blocking fallback

    if anthropic_key:
        try:
            url = "https://api.anthropic.com/v1/messages"
            content = []
            for fpath in selected_frames:
                with open(fpath, "rb") as img_file:
                    b64 = base64.b64encode(img_file.read()).decode("utf-8")
                content.append({
                    "type": "image",
                    "source": {"type": "base64", "media_type": "image/jpeg", "data": b64}
                })
            content.append({"type": "text", "text": prompt_text})

            payload = json.dumps({
                "model": "claude-3-haiku-20240307",
                "max_tokens": 300,
                "messages": [{"role": "user", "content": content}]
            }).encode("utf-8")

            req = urllib.request.Request(
                url, data=payload,
                headers={
                    "Content-Type": "application/json",
                    "x-api-key": anthropic_key,
                    "anthropic-version": "2023-06-01"
                }
            )
            with urllib.request.urlopen(req, timeout=12) as response:
                res_data = json.loads(response.read().decode("utf-8"))
                contents = res_data.get("content", [])
                if contents:
                    return contents[0].get("text", "").strip()
        except Exception:
            pass

    return None


def analyze_reference_video(video_path: str, template_name: str, preset_override: Optional[str] = None) -> Dict[str, Any]:
    """
    Main entry point to analyze a reference video and generate a template.json + contact frames.
    """
    if not os.path.exists(video_path):
        raise FileNotFoundError(f"Reference video {video_path} not found.")

    mgr = TemplateManager()
    frames_dir = mgr.get_frames_dir(template_name)
    os.makedirs(frames_dir, exist_ok=True)

    # 1. ffprobe format analysis
    meta = run_ffprobe(video_path)

    # 2. Extract contact sheet (~2 fps)
    frame_paths = extract_contact_sheet_frames(video_path, frames_dir, fps=2.0)

    # 3. Detect scenes
    scenes = detect_scenes(frame_paths, sample_interval_sec=0.5)

    # 4. Dominant palette & brightness
    palette = extract_color_palette(frame_paths, n_colors=5)
    brightness_curve = [s["avg_brightness"] for s in scenes]

    # 5. Camera motion
    camera_motion = estimate_camera_motion(frame_paths)

    # 6. Audio analysis & audio-visual correlation
    audio_analyzer = AudioAnalyzer(video_path, fps=meta["fps"])
    beat_reactions = compute_audio_visual_correlation(frame_paths, audio_analyzer, sample_fps=2.0)

    # 7. AI Vision Description (optional)
    ai_desc = query_ai_vision_description(frame_paths)
    if not ai_desc:
        aspect_ratio_desc = "Vertical 9:16" if meta["width"] < meta["height"] else "Horizontal 16:9"
        ai_desc = (
            f"{aspect_ratio_desc} lyric edit video featuring a dynamic {camera_motion['zoom_trend']} "
            f"camera sway, responsive beat zooms ({beat_reactions['visual_reactivity']} reactivity), "
            f"and stylized typography with glowing accents."
        )

    # Determine recommended preset based on aspect ratio and motion
    if preset_override:
        preset = preset_override
    elif meta["width"] < meta["height"]:
        preset = "search_to_player_lyrics" if camera_motion["zoom_trend"] == "in" else "code_editor_lyrics"
    else:
        preset = "spotify_card_bw"

    # Assemble template schema
    template_data = {
        "name": template_name,
        "format": {
            "width": meta["width"],
            "height": meta["height"],
            "fps": meta["fps"],
            "duration": meta["duration"],
            "has_audio": meta["has_audio"]
        },
        "preset": preset,
        "description": ai_desc,
        "palette": palette,
        "scenes": scenes,
        "camera_motion": camera_motion,
        "beat_reactions": beat_reactions,
        "settings": {
            "zoom_strength": 1.18 if beat_reactions["visual_reactivity"] == "high" else 1.10,
            "tilt_strength": 6.0,
            "glow_intensity": 1.25,
            "glitch_intensity": 1.1 if beat_reactions["visual_reactivity"] == "high" else 0.8,
            "font_size": 42
        },
        "fields": DEFAULT_FIELDS.copy()
    }

    # Save to templates/<name>/template.json
    mgr.save_template(template_name, template_data)
    return template_data
