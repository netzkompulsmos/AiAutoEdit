"""
Presets Module for Video Template Cloner.
Defines the 3 ready presets upgraded to Apple-level motion graphics aesthetic:
A. "code_editor_lyrics": Vertical 9:16 (1080x1920), starry IDE tabs, syntax lyrics, audio spectrum.
B. "spotify_card_bw": Landscape 16:9 (1920x1080), monochrome/silver glass card, FFT waveform, bold lyrics.
C. "search_to_player_lyrics": Portrait (4:5 / 9:16), app search page zooming into glassmorphism player card,
   mirrored spectrum waveform, serif uppercase lyrics, and beat sync.
"""

import math
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from typing import Dict, Any, Optional, Tuple, List

from core.effects import (
    get_font,
    extract_cover_palette,
    ease_out_cubic,
    ease_in_out_cubic,
    ease_out_back,
    create_photo_background,
    draw_player_card,
    draw_search_screen_intro,
    draw_lyric_lines,
    apply_beat_zoom,
    apply_camera_sway,
    apply_glow_pulse,
    apply_rgb_split_glitch,
    apply_color_grade,
    apply_film_grain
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
        self.palette = template_data.get("palette", ["#111111", "#00F0FF", "#FFFFFF", "#333333", "#888888"])
        self.extracted_palette: Optional[Dict[str, Any]] = None

    def get_palette_for_photo(self, photo_img: Optional[Image.Image]) -> Dict[str, Any]:
        """Extracts or returns cached palette from the cover photo."""
        if self.extracted_palette is None:
            self.extracted_palette = extract_cover_palette(photo_img)
            # If template has explicit vibrant accent override, allow it
            if len(self.palette) > 1 and self.palette[1] not in ["#1DB954", "#303030", "#111111"]:
                self.extracted_palette["accent"] = hex_to_rgb(self.palette[1])
        return self.extracted_palette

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
        waveform_vals: List[float],
        beat_punch: float = 0.0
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
        waveform_vals: List[float],
        beat_punch: float = 0.0
    ) -> np.ndarray:
        scale = width / 1080.0
        punch = max(beat_punch, beat_factor)

        # 1. Base dark starry IDE canvas
        canvas = Image.new("RGB", (width, height), (13, 15, 23))
        draw = ImageDraw.Draw(canvas)

        # Starry dark particles
        rng = np.random.default_rng(42)
        star_x = rng.integers(0, width, size=80)
        star_y = rng.integers(0, height, size=80)
        for sx, sy in zip(star_x, star_y):
            twinkle = int(120 + 80 * math.sin(t * 2.8 + sx))
            draw.ellipse([(sx, sy), (sx + max(1, int(2 * scale)), sy + max(1, int(2 * scale)))], fill=(twinkle, twinkle, twinkle + 35))

        # 2. IDE Top Tab Bar
        tab_h = int(60 * scale)
        draw.rectangle([(0, 0), (width, tab_h)], fill=(20, 22, 33))
        tab_w = int(280 * scale)
        draw.rectangle([(int(24 * scale), int(10 * scale)), (int(24 * scale) + tab_w, tab_h)], fill=(28, 32, 48))
        tab_font = get_font(size=max(14, int(22 * scale)), mono=True)
        draw.text((int(48 * scale), int(18 * scale)), "🎵 lyrics.py", font=tab_font, fill=(185, 215, 255))
        draw.text((int(24 * scale) + tab_w - int(32 * scale), int(18 * scale)), "×", font=tab_font, fill=(130, 140, 160))

        # 3. Editor Gutter & Line Numbers
        gutter_w = int(75 * scale)
        draw.rectangle([(0, tab_h), (gutter_w, height)], fill=(16, 18, 28))
        line_font = get_font(size=max(14, int(20 * scale)), mono=True)
        for i in range(1, 24):
            ly = tab_h + int(i * 38 * scale)
            if ly < height - int(60 * scale):
                draw.text((int(20 * scale), ly), f"{i:2d}", font=line_font, fill=(75, 82, 105))

        # 4. Code Syntax Content
        code_font = get_font(size=max(16, int(24 * scale)), mono=True)
        content_x = gutter_w + int(24 * scale)

        code_lines = [
            (f"# Track: {self.fields.get('SONG_TITLE', 'Track')}", (90, 160, 95)),
            (f"# Artist: {self.fields.get('ARTIST', 'Artist')}", (90, 160, 95)),
            ("import vibes, beat_sync", (220, 130, 200)),
            ("from emotion import resonance", (220, 130, 200)),
            ("", (0, 0, 0)),
            ("def stream_lyrics():", (100, 200, 255)),
            ("    \"\"\"Live audio-synchronized lyric render\"\"\"", (210, 180, 130)),
        ]

        for idx, (code_text, color) in enumerate(code_lines):
            ly = tab_h + int((idx + 1) * 38 * scale)
            draw.text((content_x, ly), code_text, font=code_font, fill=color)

        # 5. Active Lyric Line (Styled as Comment / Code String)
        lyric_y = int(height * 0.46)
        if current_lyric:
            active_str = f"    yield \"{current_lyric}\""
            draw.text((content_x - int(10 * scale), lyric_y - int(36 * scale)), "# >>> NOW PLAYING <<<", font=code_font, fill=(0, 240, 255))
            draw.text((content_x, lyric_y), active_str, font=get_font(size=max(20, int(30 * scale)), bold=True, mono=True), fill=(255, 255, 255))

        # 6. Audio Spectrum Monitor
        viz_y = height - int(280 * scale)
        viz_h = int(180 * scale)
        draw.rounded_rectangle(
            [(content_x, viz_y), (width - int(40 * scale), viz_y + viz_h)],
            radius=int(14 * scale),
            fill=(22, 25, 38),
            outline=(55, 62, 85),
            width=1
        )
        draw.text((content_x + int(20 * scale), viz_y + int(14 * scale)), "[AUDIO_SPECTRUM_MONITOR]", font=get_font(size=max(12, int(18 * scale)), mono=True), fill=(100, 210, 255))

        # Mirrored FFT bars
        bar_count = min(36, len(waveform_vals)) if waveform_vals else 32
        avail_w = (width - int(40 * scale) - content_x) - int(40 * scale)
        b_w = max(4, int(avail_w // bar_count - 3))
        wave_mid = viz_y + viz_h - int(65 * scale)

        for b_i in range(bar_count):
            val = waveform_vals[b_i % len(waveform_vals)] if waveform_vals else 0.3
            bh = int(val * (viz_h - int(70 * scale)) * 0.5)
            bx = content_x + int(20 * scale) + b_i * (b_w + 3)
            c_fill = (0, 240, 255) if b_i % 2 == 0 else (168, 85, 247)
            draw.rounded_rectangle([(bx, wave_mid - bh), (bx + b_w, wave_mid + bh)], radius=2, fill=c_fill)

        # 7. IDE Bottom Status Bar
        status_h = int(40 * scale)
        draw.rectangle([(0, height - status_h), (width, height)], fill=(0, 122, 204))
        status_font = get_font(size=max(13, int(18 * scale)), mono=True)
        draw.text((int(20 * scale), height - status_h + int(10 * scale)), f"main* | UTF-8 | Python 3.12 | Beat: {int(t*2)}", font=status_font, fill=(255, 255, 255))

        frame_np = cv2.cvtColor(np.array(canvas), cv2.COLOR_RGB2BGR)

        # Effects
        frame_np = apply_beat_zoom(frame_np, punch, max_zoom=1.04)
        frame_np = apply_camera_sway(frame_np, t, duration, max_tilt_deg=2.5)
        frame_np = apply_glow_pulse(frame_np, audio_loudness, beat_punch=punch, intensity=1.0)
        if is_drop:
            frame_np = apply_rgb_split_glitch(frame_np, 0.4)
        frame_np = apply_color_grade(frame_np)
        frame_np = apply_film_grain(frame_np, t, grain_strength=0.02)

        # Ending fade
        if t >= duration - 0.8:
            fade = max(0.0, (duration - t) / 0.8)
            frame_np = (frame_np.astype(np.float32) * fade).astype(np.uint8)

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
        waveform_vals: List[float],
        beat_punch: float = 0.0
    ) -> np.ndarray:
        scale = width / 1920.0
        punch = max(beat_punch, beat_factor)
        card_w = min(1180, int(width * 0.65))
        card_h = int(270 * scale)
        card_x1 = (width - card_w) // 2
        card_y1 = height - card_h - int(120 * scale)
        card_x2 = card_x1 + card_w
        card_y2 = card_y1 + card_h

        # 1. Deep Monochrome / Silver Background
        accent_color = (235, 235, 245)
        canvas = create_photo_background(
            photo_img, width, height, t,
            accent_color=accent_color,
            card_center=((card_x1 + card_x2) // 2, (card_y1 + card_y2) // 2),
            blur_radius=42,
            brightness=0.30,
            saturation=0.20  # Monochrome aesthetic
        )

        # 2. Centered Large Bold Lyrics
        lyric_font = get_font(size=max(28, int(self.settings.get("font_size", 54) * scale)), bold=True)
        draw_lyric_lines(
            canvas=canvas,
            current_line=current_lyric or "",
            prev_line=prev_lyric or "",
            line_progress=lyric_progress,
            font=lyric_font,
            center_y=int(height * 0.32),
            frame_w=width,
            text_color=(255, 255, 255),
            accent_color=accent_color
        )

        # 3. Floating 3D Liquid Glass Player Card
        intro_prog = min(1.0, t / 1.5)
        draw_player_card(
            canvas=canvas,
            photo_thumb=photo_img,
            title=self.fields.get("SONG_TITLE", "Black & White Edit"),
            artist=self.fields.get("ARTIST", "Artist"),
            current_sec=t,
            total_sec=duration,
            waveform_vals=waveform_vals,
            card_rect=(card_x1, card_y1, card_x2, card_y2),
            accent_color=accent_color,
            intro_progress=intro_prog,
            beat_punch=punch,
            light_sweep=punch if punch > 0.4 else 0.0,
            theme="monochrome"
        )

        frame_np = cv2.cvtColor(np.array(canvas), cv2.COLOR_RGB2BGR)

        # Effects
        frame_np = apply_beat_zoom(frame_np, punch, max_zoom=1.03)
        frame_np = apply_camera_sway(frame_np, t, duration, max_tilt_deg=2.5)
        frame_np = apply_glow_pulse(frame_np, audio_loudness, beat_punch=punch, intensity=0.9)
        if is_drop:
            frame_np = apply_rgb_split_glitch(frame_np, 0.4)
        frame_np = apply_color_grade(frame_np)
        frame_np = apply_film_grain(frame_np, t, grain_strength=0.02)

        # Ending fade
        if t >= duration - 0.8:
            fade = max(0.0, (duration - t) / 0.8)
            frame_np = (frame_np.astype(np.float32) * fade).astype(np.uint8)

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
        waveform_vals: List[float],
        beat_punch: float = 0.0
    ) -> np.ndarray:
        scale = width / 1080.0
        punch = max(beat_punch, beat_factor)
        palette_data = self.get_palette_for_photo(photo_img)
        accent_color = palette_data["accent"]

        intro_duration = 2.4

        # -----------------------------------------------------------------------
        # Phase 1: Search Screen Intro (0.0s to 2.4s)
        # -----------------------------------------------------------------------
        if t < intro_duration:
            canvas = Image.new("RGB", (width, height), (13, 14, 18))
            search_query = self.fields.get("SEARCH_TEXT", "Best late night vibes")
            typing_prog = min(1.0, t / (intro_duration * 0.65))

            # Backdrop
            photo_bg = create_photo_background(
                photo_img, width, height, t,
                accent_color=accent_color,
                blur_radius=50,
                brightness=0.20,
                saturation=1.10
            )

            draw_search_screen_intro(
                canvas=canvas,
                search_query=search_query,
                typing_progress=typing_prog,
                t=t,
                accent_color=accent_color,
                photo_bg=photo_bg
            )

            frame_np = cv2.cvtColor(np.array(canvas), cv2.COLOR_RGB2BGR)

            # Smooth zoom into player as we approach transition
            if t > intro_duration * 0.65:
                trans_t = (t - intro_duration * 0.65) / (intro_duration * 0.35)
                zoom_scale = 1.0 + ease_out_cubic(trans_t) * 0.22
                frame_np = apply_beat_zoom(frame_np, trans_t, max_zoom=zoom_scale)

            frame_np = apply_color_grade(frame_np)
            frame_np = apply_film_grain(frame_np, t, grain_strength=0.02)
            return frame_np

        # -----------------------------------------------------------------------
        # Phase 2: Main Scene (Player Card + Lyrics) (2.4s to end)
        # -----------------------------------------------------------------------
        # Layout & Safe Area: keep inside y=250*scale and y=1500*scale
        card_w = min(width - int(80 * scale), int(960 * scale))
        card_h = int(280 * scale)
        card_x1 = (width - card_w) // 2
        card_y1 = int(320 * scale)
        card_x2 = card_x1 + card_w
        card_y2 = card_y1 + card_h

        # 1. Deep Blurred Saturated Background
        canvas = create_photo_background(
            photo_img, width, height, t,
            accent_color=accent_color,
            card_center=((card_x1 + card_x2) // 2, (card_y1 + card_y2) // 2),
            blur_radius=42,
            brightness=0.35,
            saturation=1.25
        )

        # 2. Player Card Animation & Reveal
        card_t = t - intro_duration
        intro_progress = min(1.0, card_t / 1.2)
        light_sweep = punch if punch > 0.4 else 0.0

        draw_player_card(
            canvas=canvas,
            photo_thumb=photo_img,
            title=self.fields.get("SONG_TITLE", "Midnight Echoes"),
            artist=self.fields.get("ARTIST", "Neon Horizon"),
            current_sec=t,
            total_sec=duration,
            waveform_vals=waveform_vals,
            card_rect=(card_x1, card_y1, card_x2, card_y2),
            accent_color=accent_color,
            intro_progress=intro_progress,
            beat_punch=punch,
            light_sweep=light_sweep,
            theme="glass"
        )

        # 3. Lyrics: Safe zone below player card (y = card_y2 + 220*scale)
        lyric_font = get_font(size=max(26, int(self.settings.get("font_size", 44) * scale)), bold=True)
        lyric_center_y = min(int(height * 0.70), card_y2 + int(240 * scale))

        draw_lyric_lines(
            canvas=canvas,
            current_line=(current_lyric or "").upper(),
            prev_line=(prev_lyric or "").upper(),
            line_progress=lyric_progress,
            font=lyric_font,
            center_y=lyric_center_y,
            frame_w=width,
            text_color=(255, 255, 255),
            accent_color=accent_color
        )

        # 4. Subtle Editor / Aesthetic Tag inside safe bottom area (y = 1480*scale)
        draw = ImageDraw.Draw(canvas)
        editor_tag = self.fields.get("EDITOR", "@aesthetic_vibes")
        tag_font = get_font(size=max(14, int(22 * scale)), semibold=True)
        tag_w = tag_font.getbbox(editor_tag)[2] - tag_font.getbbox(editor_tag)[0]
        tag_y = min(height - int(100 * scale), int(1480 * scale))
        draw.text(((width - tag_w) // 2, tag_y), editor_tag, font=tag_font, fill=(200, 205, 220, 160))

        frame_np = cv2.cvtColor(np.array(canvas), cv2.COLOR_RGB2BGR)

        # Post-Processing:
        # Beat zoom punch (2-4%)
        frame_np = apply_beat_zoom(frame_np, punch, max_zoom=1.035)
        # 3D tilt & floating sway
        frame_np = apply_camera_sway(frame_np, t, duration, max_tilt_deg=2.5)
        # Loudness & beat reactive glow bloom
        frame_np = apply_glow_pulse(frame_np, audio_loudness, beat_punch=punch, intensity=1.0)

        # Drop chromatic flash
        if is_drop:
            frame_np = apply_rgb_split_glitch(frame_np, 0.45)

        # Color grading: S-curve contrast, lifted blacks, soft highlight bloom
        frame_np = apply_color_grade(frame_np)

        # Subtle film grain (masked away from text)
        frame_np = apply_film_grain(frame_np, t, grain_strength=0.02)

        # Ending fade out visuals over last 0.8s
        if t >= duration - 0.8:
            fade = max(0.0, (duration - t) / 0.8)
            frame_np = (frame_np.astype(np.float32) * fade).astype(np.uint8)

        return frame_np


# Preset registry
PRESETS = {
    "code_editor_lyrics": CodeEditorLyricsPreset,
    "spotify_card_bw": SpotifyCardBWPreset,
    "search_to_player_lyrics": SearchToPlayerLyricsPreset,
    "search_results_lyrics": SearchToPlayerLyricsPreset
}


def get_preset(preset_name: str, template_data: Dict[str, Any]) -> BasePreset:
    """Instantiates the requested preset with template overrides."""
    cls = PRESETS.get(preset_name, SearchToPlayerLyricsPreset)
    return cls(template_data)
