"""
Presets Module for Video Template Cloner.
Defines the 3 ready presets built on the core building blocks:
A. "code_editor_lyrics":
   - Vertical 1080x1920 (9:16)
   - IDE tabs, code-comment lyrics typing on a starry dark background
   - Neon colors, line numbers, bottom IDE status bar
B. "spotify_card_bw":
   - Landscape 1920x1080 (16:9)
   - Black & white black-hole/nebula background
   - 3D floating player card with waveform, elapsed/remaining time, bold lyrics
C. "search_to_player_lyrics":
   - 4:5 portrait (1080x1350) or vertical (1080x1920)
   - App-style search page intro with typing search bar
   - Seamless zoom transition into floating player card, serif uppercase lyrics with ghost glitch
"""

import math
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from typing import Dict, Any, Optional, Tuple, List

from core.effects import (
    get_font,
    apply_beat_zoom,
    apply_camera_sway,
    apply_glow_pulse,
    apply_rgb_split_glitch,
    apply_film_grain_and_vignette,
    draw_typing_text,
    draw_lyric_lines,
    draw_player_card,
    draw_search_screen_intro,
    create_photo_background
)


def hex_to_rgb(hex_code: str) -> Tuple[int, int, int]:
    """Converts hex color code to RGB tuple."""
    hex_code = hex_code.lstrip("#")
    if len(hex_code) == 6:
        return (int(hex_code[0:2], 16), int(hex_code[2:4], 16), int(hex_code[4:6], 16))
    return (255, 255, 255)


# ---------------------------------------------------------------------------
# Base Preset Interface
# ---------------------------------------------------------------------------
class BasePreset:
    def __init__(self, template_data: Dict[str, Any]):
        self.template = template_data
        self.settings = template_data.get("settings", {})
        self.fields = template_data.get("fields", {})
        self.palette = template_data.get("palette", ["#111111", "#1DB954", "#FFFFFF", "#333333", "#888888"])
        self.accent_color = hex_to_rgb(self.palette[1] if len(self.palette) > 1 else "#1DB954")

    def render_frame(
        self,
        t: float,
        duration: float,
        width: int,
        height: int,
        photo_img: Optional[Image.Image],
        audio_loudness: float,
        beat_factor: float,
        is_drop: bool,
        current_lyric: Optional[str],
        prev_lyric: Optional[str],
        lyric_progress: float,
        waveform_vals: List[float]
    ) -> np.ndarray:
        raise NotImplementedError


# ---------------------------------------------------------------------------
# Preset A: code_editor_lyrics (Vertical 1080x1920)
# ---------------------------------------------------------------------------
class CodeEditorLyricsPreset(BasePreset):
    def render_frame(
        self,
        t: float,
        duration: float,
        width: int,
        height: int,
        photo_img: Optional[Image.Image],
        audio_loudness: float,
        beat_factor: float,
        is_drop: bool,
        current_lyric: Optional[str],
        prev_lyric: Optional[str],
        lyric_progress: float,
        waveform_vals: List[float]
    ) -> np.ndarray:
        # 1. Base starry IDE canvas
        canvas = Image.new("RGB", (width, height), (15, 17, 26))
        draw = ImageDraw.Draw(canvas)

        # Starry dark particles
        rng = np.random.default_rng(42)
        star_x = rng.integers(0, width, size=75)
        star_y = rng.integers(0, height, size=75)
        for sx, sy in zip(star_x, star_y):
            twinkle = int(120 + 80 * math.sin(t * 3.0 + sx))
            draw.ellipse([(sx, sy), (sx + 2, sy + 2)], fill=(twinkle, twinkle, twinkle + 30))

        # 2. IDE Top Tab Bar
        tab_h = 55
        draw.rectangle([(0, 0), (width, tab_h)], fill=(22, 24, 35))
        # Active tab
        tab_w = 260
        draw.rectangle([(20, 10), (20 + tab_w, tab_h)], fill=(30, 33, 48))
        tab_font = get_font(size=20, mono=True)
        draw.text((45, 18), "🎵 lyrics.py", font=tab_font, fill=(180, 210, 255))
        # Tab close icon
        draw.text((20 + tab_w - 30, 18), "×", font=tab_font, fill=(120, 130, 150))
        # Inactive tab
        draw.text((20 + tab_w + 30, 18), "config.json", font=tab_font, fill=(100, 110, 130))

        # 3. Editor Gutter & Line Numbers
        gutter_w = 70
        draw.rectangle([(0, tab_h), (gutter_w, height - 40)], fill=(18, 20, 30))
        line_num_font = get_font(size=22, mono=True)
        for i in range(1, 24):
            ly = tab_h + 30 + (i - 1) * 48
            draw.text((20, ly), f"{i:02d}", font=line_num_font, fill=(70, 75, 95))

        # 4. Code Syntax Content & Metadata
        code_font = get_font(size=24, mono=True)
        content_x = gutter_w + 25

        # Code header lines
        draw.text((content_x, tab_h + 30), "import", font=code_font, fill=(249, 123, 203))  # pink
        draw.text((content_x + 95, tab_h + 30), "beat_drop, emotions", font=code_font, fill=(230, 230, 240))
        
        song_title = self.fields.get("SONG_TITLE", "Track Title")
        artist = self.fields.get("ARTIST", "Artist")
        editor = self.fields.get("EDITOR", "@editor")

        draw.text((content_x, tab_h + 78), f"TRACK  = '{song_title}'", font=code_font, fill=(137, 221, 255))  # cyan
        draw.text((content_x, tab_h + 126), f"ARTIST = '{artist}'", font=code_font, fill=(195, 232, 141))  # green
        draw.text((content_x, tab_h + 174), f"EDITOR = '{editor}'", font=code_font, fill=(255, 203, 107))  # orange
        draw.text((content_x, tab_h + 222), "# --- LIVE LYRIC STREAM ---", font=code_font, fill=(90, 100, 125))

        # 5. Live Typing Lyric Line
        lyric_y = tab_h + 320
        lyric_font = get_font(size=self.settings.get("font_size", 42), bold=True, mono=True)

        if current_lyric:
            display_str = f"> \"{current_lyric}\""
            draw_typing_text(
                draw=draw,
                text=display_str,
                font=lyric_font,
                xy=(content_x, lyric_y),
                progress=lyric_progress,
                fill=(255, 255, 255),
                caret=True,
                t=t
            )

        # Ghost / previous line above
        if prev_lyric and lyric_progress < 0.7:
            ghost_font = get_font(size=30, mono=True)
            prev_str = f"# \"{prev_lyric}\""
            alpha = int(140 * (1.0 - lyric_progress / 0.7))
            draw.text((content_x, lyric_y - 65), prev_str, font=ghost_font, fill=(100, 110, 135))

        # 6. Mini Visualizer Box inside IDE
        viz_y = height - 260
        viz_h = 160
        draw.rounded_rectangle([(content_x, viz_y), (width - 40, viz_y + viz_h)], radius=12, fill=(24, 27, 40), outline=(50, 55, 75))
        draw.text((content_x + 18, viz_y + 12), "[AUDIO_SPECTRUM_MONITOR]", font=get_font(size=18, mono=True), fill=(100, 200, 255))
        
        # Audio bars
        bar_count = 32
        avail_w = (width - 40 - content_x) - 40
        b_w = max(4, avail_w // bar_count - 3)
        for b_i in range(bar_count):
            val = waveform_vals[b_i % len(waveform_vals)] if waveform_vals else 0.4
            bh = int(val * (viz_h - 60))
            bx = content_x + 20 + b_i * (b_w + 3)
            by1 = viz_y + viz_h - 20 - bh
            by2 = viz_y + viz_h - 20
            # Neon color
            c_fill = (137, 221, 255) if b_i % 2 == 0 else (195, 232, 141)
            draw.rounded_rectangle([(bx, by1), (bx + b_w, by2)], radius=2, fill=c_fill)

        # 7. IDE Bottom Status Bar
        status_h = 36
        draw.rectangle([(0, height - status_h), (width, height)], fill=(0, 122, 204))  # VS Code blue
        status_font = get_font(size=18, mono=True)
        draw.text((20, height - status_h + 8), f"main* | UTF-8 | Python 3.12 | Beats: {int(t*2)}", font=status_font, fill=(255, 255, 255))
        draw.text((width - 180, height - status_h + 8), "Ln 18, Col 42", font=status_font, fill=(255, 255, 255))

        # Convert to numpy for OpenCV filters
        frame_np = cv2.cvtColor(np.array(canvas), cv2.COLOR_RGB2BGR)

        # Apply building blocks:
        # Beat zoom
        frame_np = apply_beat_zoom(frame_np, beat_factor, max_zoom=self.settings.get("zoom_strength", 1.15))
        # Camera sway
        frame_np = apply_camera_sway(frame_np, t, duration, max_tilt_deg=self.settings.get("tilt_strength", 5.0) * 0.5)
        # Glow pulse
        frame_np = apply_glow_pulse(frame_np, audio_loudness, intensity=self.settings.get("glow_intensity", 1.2))
        # RGB split glitch on drop or beat hit
        glitch_amt = self.settings.get("glitch_intensity", 1.0) * (0.8 if is_drop else (beat_factor * 0.5))
        frame_np = apply_rgb_split_glitch(frame_np, glitch_amt)
        # Film grain & vignette
        frame_np = apply_film_grain_and_vignette(frame_np, t, grain_strength=0.06, vignette_strength=0.45)

        return frame_np


# ---------------------------------------------------------------------------
# Preset B: spotify_card_bw (Landscape 16:9, 1920x1080)
# ---------------------------------------------------------------------------
class SpotifyCardBWPreset(BasePreset):
    def render_frame(
        self,
        t: float,
        duration: float,
        width: int,
        height: int,
        photo_img: Optional[Image.Image],
        audio_loudness: float,
        beat_factor: float,
        is_drop: bool,
        current_lyric: Optional[str],
        prev_lyric: Optional[str],
        lyric_progress: float,
        waveform_vals: List[float]
    ) -> np.ndarray:
        # 1. Black & White Black-Hole / Radial Nebula Background
        if photo_img:
            # Grayscale blurred background
            bg_color = photo_img.convert("L").convert("RGB")
            canvas = create_photo_background(bg_color, width, height, t, blur_radius=32, brightness=0.25)
        else:
            canvas = Image.new("RGB", (width, height), (10, 10, 10))

        # Add radial monochrome halo
        draw = ImageDraw.Draw(canvas)
        cx, cy = width // 2, height // 2
        for r in range(450, 50, -50):
            alpha = int(18 + 15 * math.sin(t * 1.5 + r * 0.01))
            draw.ellipse([(cx - r, cy - r), (cx + r, cy + r)], outline=(alpha, alpha, alpha), width=3)

        # 2. Centered Large Bold Monochrome Lyrics
        lyric_font = get_font(size=self.settings.get("font_size", 54), bold=True)
        draw_lyric_lines(
            canvas=canvas,
            current_line=current_lyric or "",
            prev_line=prev_lyric or "",
            line_progress=lyric_progress,
            font=lyric_font,
            center_y=int(height * 0.28),
            frame_w=width,
            text_color=(250, 250, 250)
        )

        # 3. Floating 3D Player Card in Lower Third
        card_w = min(1000, int(width * 0.65))
        card_h = 240
        card_x1 = (width - card_w) // 2
        card_y1 = height - card_h - 100
        card_x2 = card_x1 + card_w
        card_y2 = card_y1 + card_h

        draw_player_card(
            canvas=canvas,
            photo_thumb=photo_img,
            title=self.fields.get("SONG_TITLE", "Black & White Edit"),
            artist=self.fields.get("ARTIST", "Artist"),
            current_sec=t,
            total_sec=duration,
            waveform_vals=waveform_vals,
            card_rect=(card_x1, card_y1, card_x2, card_y2),
            accent_color=(220, 220, 220),  # Monochrome accent
            theme="monochrome"
        )

        # Convert to numpy
        frame_np = cv2.cvtColor(np.array(canvas), cv2.COLOR_RGB2BGR)

        # Effects
        frame_np = apply_beat_zoom(frame_np, beat_factor, max_zoom=self.settings.get("zoom_strength", 1.12))
        frame_np = apply_camera_sway(frame_np, t, duration, max_tilt_deg=self.settings.get("tilt_strength", 6.0))
        frame_np = apply_glow_pulse(frame_np, audio_loudness, intensity=self.settings.get("glow_intensity", 1.1))
        
        # Subtle chromatic glitch on drops
        glitch_amt = self.settings.get("glitch_intensity", 1.0) * (0.9 if is_drop else 0.0)
        frame_np = apply_rgb_split_glitch(frame_np, glitch_amt)
        frame_np = apply_film_grain_and_vignette(frame_np, t, grain_strength=0.08, vignette_strength=0.65)

        return frame_np


# ---------------------------------------------------------------------------
# Preset C: search_to_player_lyrics (4:5 Portrait or 9:16 Vertical)
# ---------------------------------------------------------------------------
class SearchToPlayerLyricsPreset(BasePreset):
    def render_frame(
        self,
        t: float,
        duration: float,
        width: int,
        height: int,
        photo_img: Optional[Image.Image],
        audio_loudness: float,
        beat_factor: float,
        is_drop: bool,
        current_lyric: Optional[str],
        prev_lyric: Optional[str],
        lyric_progress: float,
        waveform_vals: List[float]
    ) -> np.ndarray:
        intro_duration = 3.0

        if t < intro_duration:
            # Intro Scene: Search Screen with typing search text
            canvas = Image.new("RGB", (width, height), (14, 14, 18))
            search_query = self.fields.get("SEARCH_TEXT", "Best late night vibes")
            typing_prog = min(1.0, t / (intro_duration * 0.75))
            
            draw_search_screen_intro(
                canvas=canvas,
                search_query=search_query,
                typing_progress=typing_prog,
                t=t,
                accent_color=self.accent_color
            )

            # Zoom into the search screen as we transition into the player
            frame_np = cv2.cvtColor(np.array(canvas), cv2.COLOR_RGB2BGR)
            if t > intro_duration * 0.7:
                trans_prog = (t - intro_duration * 0.7) / (intro_duration * 0.3)
                zoom_scale = 1.0 + (trans_prog ** 2) * 0.35
                frame_np = apply_beat_zoom(frame_np, trans_prog, max_zoom=zoom_scale)
            return frame_np

        # Main Scene: Player Card + Serif Lyrics
        # 1. Dark blurred photo background
        if photo_img:
            canvas = create_photo_background(photo_img, width, height, t, blur_radius=28, brightness=0.38)
        else:
            canvas = Image.new("RGB", (width, height), (18, 18, 24))

        # 2. Player Card in Upper/Middle Area
        card_w = min(width - 60, 680)
        card_h = 230
        card_x1 = (width - card_w) // 2
        card_y1 = int(height * 0.16)
        card_x2 = card_x1 + card_w
        card_y2 = card_y1 + card_h

        draw_player_card(
            canvas=canvas,
            photo_thumb=photo_img,
            title=self.fields.get("SONG_TITLE", "Track Title"),
            artist=self.fields.get("ARTIST", "Artist Name"),
            current_sec=t,
            total_sec=duration,
            waveform_vals=waveform_vals,
            card_rect=(card_x1, card_y1, card_x2, card_y2),
            accent_color=self.accent_color
        )

        # 3. Serif Uppercase Lyrics with Ghost Effect
        lyric_font = get_font(size=self.settings.get("font_size", 46), bold=True)
        lyric_center_y = int(height * 0.62)

        draw_lyric_lines(
            canvas=canvas,
            current_line=(current_lyric or "").upper(),
            prev_line=(prev_lyric or "").upper(),
            line_progress=lyric_progress,
            font=lyric_font,
            center_y=lyric_center_y,
            frame_w=width,
            text_color=(255, 255, 255),
            accent_color=self.accent_color
        )

        # 4. Watermark & Editor Tag at Bottom
        draw = ImageDraw.Draw(canvas)
        editor_tag = self.fields.get("EDITOR", "@aesthetic")
        tag_font = get_font(size=22, bold=False)
        tag_box = tag_font.getbbox(editor_tag)
        tag_w = tag_box[2] - tag_box[0]
        draw.text(((width - tag_w) // 2, height - 80), editor_tag, font=tag_font, fill=(180, 180, 190, 180))

        frame_np = cv2.cvtColor(np.array(canvas), cv2.COLOR_RGB2BGR)

        # Apply building blocks
        frame_np = apply_beat_zoom(frame_np, beat_factor, max_zoom=self.settings.get("zoom_strength", 1.15))
        frame_np = apply_camera_sway(frame_np, t, duration, max_tilt_deg=self.settings.get("tilt_strength", 6.0))
        frame_np = apply_glow_pulse(frame_np, audio_loudness, intensity=self.settings.get("glow_intensity", 1.25))
        
        # RGB split glitch on beat hits and drops
        glitch_val = self.settings.get("glitch_intensity", 1.0) * (1.0 if is_drop else (beat_factor * 0.45))
        frame_np = apply_rgb_split_glitch(frame_np, glitch_val)
        frame_np = apply_film_grain_and_vignette(frame_np, t, grain_strength=0.07, vignette_strength=0.55)

        return frame_np


# Preset registry
PRESETS = {
    "code_editor_lyrics": CodeEditorLyricsPreset,
    "spotify_card_bw": SpotifyCardBWPreset,
    "search_to_player_lyrics": SearchToPlayerLyricsPreset
}


def get_preset(preset_name: str, template_data: Dict[str, Any]) -> BasePreset:
    """Instantiates the requested preset with template overrides."""
    cls = PRESETS.get(preset_name, SearchToPlayerLyricsPreset)
    return cls(template_data)
