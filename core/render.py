"""
Declarative Template Renderer for Video Template Cloner (v2.0).
Reads ONLY template.json (plus assets and user files) as the single source of truth.
Renders layer-by-layer:
- Backgrounds (blurred photo, gradient, solid, procedural starry/grid)
- Images (bound to fields like PHOTO with rounded corners and drop shadows)
- UI Blocks & Glassmorphism Cards
- Typography & Text (bound to fields like {SONG_TITLE}, {ARTIST}, {EDITOR})
- Audio Spectrum Waveforms & Progress Bars
- Beat-synced Easing, Punch Zoom, Glow, and Camera Motion
- Synchronized Dynamic Lyrics
- 2x Supersampling & Direct FFmpeg Pipe Streaming
"""

import os
import math
import subprocess
import time
import tempfile
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from typing import Dict, Any, List, Optional, Tuple, Callable

from core.ffmpeg_utils import ensure_ffmpeg_in_path
ensure_ffmpeg_in_path()

from core.effects import (
    get_font,
    extract_cover_palette,
    create_photo_background,
    draw_waveform_bars,
    draw_media_icons,
    draw_lyric_lines,
    apply_beat_zoom,
    apply_camera_sway,
    apply_glow_pulse,
    apply_rgb_split_glitch,
    apply_color_grade,
    apply_film_grain,
    ease_out_cubic,
    ease_in_out_cubic,
    ease_out_back
)
from core.audio_analyzer import AudioAnalyzer
from core.lyrics_processor import LyricsProcessor


def hex_to_rgb(hex_code: str, default: Tuple[int, int, int] = (255, 255, 255)) -> Tuple[int, int, int]:
    """Converts hex color string to RGB tuple."""
    if not hex_code:
        return default
    hex_code = str(hex_code).lstrip("#")
    if len(hex_code) == 6:
        try:
            return (int(hex_code[0:2], 16), int(hex_code[2:4], 16), int(hex_code[4:6], 16))
        except ValueError:
            return default
    return default


def parse_color_tuple(val: Any, default: Tuple[int, int, int] = (255, 255, 255)) -> Tuple[int, int, int]:
    """Parses color representation from hex or list/tuple to RGB tuple."""
    if isinstance(val, (list, tuple)) and len(val) >= 3:
        return (int(val[0]), int(val[1]), int(val[2]))
    if isinstance(val, str):
        return hex_to_rgb(val, default)
    return default


class TemplateRenderer:
    """Renders declarative video templates directly from template.json specification."""

    def __init__(self, template_data: Dict[str, Any]):
        self.template = template_data
        self.canvas_cfg = template_data.get("canvas", {"width": 1080, "height": 1920, "fps": 30.0})
        self.timeline = template_data.get("timeline", [])
        self.palette_cfg = template_data.get("palette", {})
        self.camera_cfg = template_data.get("camera", {})

    def resolve_fields(self, text: str, fields: Dict[str, str]) -> str:
        """Substitutes {KEY} tokens with user or template field values."""
        if not text or "{" not in text:
            return text
        res = text
        for k, v in fields.items():
            res = res.replace(f"{{{k}}}", str(v))
        return res

    def get_scene_at_time(self, t: float, duration: float) -> Tuple[Dict[str, Any], float, float]:
        """Returns the active scene, scene local time, and scene duration."""
        if not self.timeline:
            # Default fallback scene
            return {"name": "default", "layers": []}, t, duration

        t_pct = min(1.0, max(0.0, t / max(0.001, duration)))

        for sc in self.timeline:
            if "start_pct" in sc and "end_pct" in sc:
                st = sc["start_pct"] * duration
                et = sc["end_pct"] * duration
            else:
                st = sc.get("start", 0.0)
                et = sc.get("end", duration)

            if st <= t < et or sc == self.timeline[-1]:
                sc_dur = max(0.001, et - st)
                sc_t = max(0.0, t - st)
                return sc, sc_t, sc_dur

        return self.timeline[0], t, duration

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
        fields: Dict[str, str],
        beat_punch: float = 0.0
    ) -> np.ndarray:
        """Renders a single frame according to the declarative layer graph in the active scene."""
        scene, sc_t, sc_dur = self.get_scene_at_time(t, duration)
        scene_layers = scene.get("layers", [])

        # Accent color determination
        extracted_pal = extract_cover_palette(photo_img)
        accent_rgb = extracted_pal["accent"]
        if "accent" in self.palette_cfg and self.palette_cfg["accent"]:
            accent_rgb = parse_color_tuple(self.palette_cfg["accent"], accent_rgb)

        # Base PIL Canvas
        canvas = Image.new("RGBA", (width, height), (10, 10, 16, 255))
        draw = ImageDraw.Draw(canvas)

        scale = width / 1080.0

        # Render layers from bottom to top
        for layer in scene_layers:
            if layer.get("visible") is False:
                continue

            l_type = layer.get("type")
            l_style = layer.get("style", {})
            l_anim = layer.get("animation", {})
            l_react = layer.get("reactions", {})

            # Layer beat reactions
            layer_beat_scale = 0.0
            layer_beat_glow = 0.0
            if "beat" in l_react:
                b_cfg = l_react["beat"]
                layer_beat_scale = b_cfg.get("scale", 0.0) * beat_punch
                layer_beat_glow = b_cfg.get("glow", 0.0) * beat_punch

            # Calculate layer position / bounds
            x_pct = layer.get("x_pct", 0.5)
            y_pct = layer.get("y_pct", 0.5)
            w_pct = layer.get("w_pct", 1.0)
            h_pct = layer.get("h_pct", 1.0)

            # Apply layer animation keyframe/easing offsets if defined
            reveal_progress = 1.0
            if "reveal" in l_anim:
                rev_start = l_anim["reveal"].get("start", 0.0)
                rev_dur = l_anim["reveal"].get("duration", 1.0)
                if sc_t < rev_start:
                    reveal_progress = 0.0
                elif sc_t < rev_start + rev_dur:
                    reveal_progress = ease_out_back((sc_t - rev_start) / rev_dur)
                else:
                    reveal_progress = 1.0

            if reveal_progress <= 0.0:
                continue

            layer_cx = int(x_pct * width)
            layer_cy = int(y_pct * height)
            layer_w = int(w_pct * width * (1.0 + layer_beat_scale))
            layer_h = int(h_pct * height * (1.0 + layer_beat_scale))

            # ---------------------------------------------------------------
            # 1. Background Layer
            # ---------------------------------------------------------------
            if l_type == "background":
                bg_kind = l_style.get("kind", "blurred_photo")
                if bg_kind == "blurred_photo":
                    canvas = create_photo_background(
                        photo=photo_img,
                        target_w=width,
                        target_h=height,
                        t=t,
                        accent_color=accent_rgb,
                        blur_radius=int(l_style.get("blur_radius", 45)),
                        brightness=float(l_style.get("brightness", 0.35)),
                        saturation=float(l_style.get("saturation", 1.25))
                    )
                    draw = ImageDraw.Draw(canvas)
                elif bg_kind == "solid":
                    bg_col = parse_color_tuple(l_style.get("color", "#0B0C10"))
                    canvas = Image.new("RGBA", (width, height), (*bg_col, 255))
                    draw = ImageDraw.Draw(canvas)
                elif bg_kind == "gradient":
                    top_c = parse_color_tuple(l_style.get("top_color", "#1A1A2E"))
                    bot_c = parse_color_tuple(l_style.get("bottom_color", "#0A0A10"))
                    grad_img = Image.new("RGBA", (width, height))
                    g_draw = ImageDraw.Draw(grad_img)
                    for gy in range(0, height, 4):
                        ratio = gy / float(height)
                        r = int(top_c[0] * (1 - ratio) + bot_c[0] * ratio)
                        g = int(top_c[1] * (1 - ratio) + bot_c[1] * ratio)
                        b = int(top_c[2] * (1 - ratio) + bot_c[2] * ratio)
                        g_draw.rectangle([(0, gy), (width, gy + 4)], fill=(r, g, b, 255))
                    canvas.paste(grad_img, (0, 0))
                    draw = ImageDraw.Draw(canvas)
                elif bg_kind == "procedural_starry":
                    canvas = Image.new("RGBA", (width, height), (12, 14, 22, 255))
                    draw = ImageDraw.Draw(canvas)
                    rng = np.random.RandomState(42)
                    for _ in range(70):
                        sx = rng.randint(0, width)
                        sy = rng.randint(0, height)
                        srad = rng.randint(1, 3)
                        alpha = int(120 + 80 * math.sin(t * 2.0 + sx))
                        draw.ellipse([(sx - srad, sy - srad), (sx + srad, sy + srad)], fill=(200, 220, 255, alpha))

            # ---------------------------------------------------------------
            # 2. UI Block / Glassmorphism Card Layer
            # ---------------------------------------------------------------
            elif l_type == "ui_block":
                corner_r = int(l_style.get("corner_radius", int(28 * scale)))
                card_x1 = layer_cx - layer_w // 2
                card_y1 = layer_cy - layer_h // 2
                card_x2 = card_x1 + layer_w
                card_y2 = card_y1 + layer_h

                # Ambient color glow behind card
                glow_pad = int(45 * scale)
                glow_col = (*accent_rgb, int(35 * (1.0 + layer_beat_glow)))
                draw.rounded_rectangle(
                    [(card_x1 - glow_pad, card_y1 - glow_pad), (card_x2 + glow_pad, card_y2 + glow_pad)],
                    radius=corner_r + glow_pad,
                    fill=glow_col
                )

                # Soft drop shadow
                shadow_off = int(14 * scale)
                draw.rounded_rectangle(
                    [(card_x1, card_y1 + shadow_off), (card_x2, card_y2 + shadow_off)],
                    radius=corner_r,
                    fill=(0, 0, 0, 95)
                )

                # Frosted glass fill
                fill_alpha = int(l_style.get("opacity", 0.12) * 255)
                draw.rounded_rectangle(
                    [(card_x1, card_y1), (card_x2, card_y2)],
                    radius=corner_r,
                    fill=(255, 255, 255, fill_alpha),
                    outline=(255, 255, 255, 60),
                    width=max(1, int(1.5 * scale))
                )

            # ---------------------------------------------------------------
            # 3. Image Layer (Cover / Photo)
            # ---------------------------------------------------------------
            elif l_type == "image":
                img_x1 = layer_cx - layer_w // 2
                img_y1 = layer_cy - layer_h // 2
                img_x2 = img_x1 + layer_w
                img_y2 = img_y1 + layer_h

                if photo_img:
                    p_crop = photo_img.resize((layer_w, layer_h), Image.Resampling.LANCZOS).convert("RGBA")
                else:
                    # Vibrant gradient placeholder
                    p_crop = Image.new("RGBA", (layer_w, layer_h))
                    p_draw = ImageDraw.Draw(p_crop)
                    p_draw.rectangle([(0, 0), (layer_w, layer_h)], fill=(*accent_rgb, 240))

                # Rounded corner mask
                img_rad = int(l_style.get("corner_radius", int(18 * scale)))
                mask = Image.new("L", (layer_w, layer_h), 0)
                m_draw = ImageDraw.Draw(mask)
                m_draw.rounded_rectangle([(0, 0), (layer_w, layer_h)], radius=img_rad, fill=255)

                canvas.paste(p_crop, (img_x1, img_y1), mask)

                # Border
                b_width = max(1, int(l_style.get("border_width", 1.5) * scale))
                b_color = parse_color_tuple(l_style.get("border_color", "#FFFFFF"))
                draw.rounded_rectangle(
                    [(img_x1, img_y1), (img_x2, img_y2)],
                    radius=img_rad,
                    outline=(*b_color, 110),
                    width=b_width
                )

            # ---------------------------------------------------------------
            # 4. Text Layer
            # ---------------------------------------------------------------
            elif l_type == "text":
                raw_text = layer.get("text", "")
                field_key = layer.get("field")
                if field_key and field_key in fields:
                    raw_text = fields[field_key]
                resolved_text = self.resolve_fields(raw_text, fields)

                if resolved_text:
                    f_size = max(12, int(l_style.get("font_size", 36) * scale))
                    f_bold = l_style.get("bold", False)
                    f_mono = l_style.get("mono", False)
                    font = get_font(size=f_size, bold=f_bold, mono=f_mono)

                    t_color = parse_color_tuple(l_style.get("color", "#FFFFFF"))
                    t_align = l_style.get("align", "center")

                    bbox = font.getbbox(resolved_text)
                    tw = bbox[2] - bbox[0]
                    th = bbox[3] - bbox[1]

                    if t_align == "center":
                        tx = layer_cx - tw // 2
                    elif t_align == "right":
                        tx = layer_cx - tw
                    else:
                        tx = layer_cx

                    ty = layer_cy - th // 2

                    # Soft drop shadow
                    draw.text((tx + 2, ty + 2), resolved_text, font=font, fill=(0, 0, 0, 160))
                    draw.text((tx, ty), resolved_text, font=font, fill=(*t_color, 255))

            # ---------------------------------------------------------------
            # 5. Progress Bar Layer
            # ---------------------------------------------------------------
            elif l_type == "progress_bar":
                bar_x1 = layer_cx - layer_w // 2
                bar_y1 = layer_cy - layer_h // 2
                bar_x2 = bar_x1 + layer_w
                bar_h = max(3, int(l_style.get("height", 6) * scale))

                # Track
                draw.rounded_rectangle(
                    [(bar_x1, bar_y1), (bar_x2, bar_y1 + bar_h)],
                    radius=bar_h // 2,
                    fill=(255, 255, 255, 45)
                )

                prog = min(1.0, max(0.0, t / max(0.001, duration)))
                filled_w = int(layer_w * prog)
                if filled_w > 0:
                    draw.rounded_rectangle(
                        [(bar_x1, bar_y1), (bar_x1 + filled_w, bar_y1 + bar_h)],
                        radius=bar_h // 2,
                        fill=(*accent_rgb, 255)
                    )
                    # Knob
                    knob_r = int(bar_h * 1.5)
                    knob_x = bar_x1 + filled_w
                    knob_y = bar_y1 + bar_h // 2
                    draw.ellipse(
                        [(knob_x - knob_r, knob_y - knob_r), (knob_x + knob_r, knob_y + knob_r)],
                        fill=(255, 255, 255, 255)
                    )

                # Time labels
                t_font = get_font(size=max(12, int(18 * scale)), mono=True)
                cur_min = int(t) // 60
                cur_sec = int(t) % 60
                draw.text((bar_x1, bar_y1 + bar_h + int(8 * scale)), f"{cur_min}:{cur_sec:02d}", font=t_font, fill=(180, 185, 200, 200))

                rem_t = max(0.0, duration - t)
                rem_min = int(rem_t) // 60
                rem_sec = int(rem_t) % 60
                rem_str = f"-{rem_min}:{rem_sec:02d}"
                rem_bbox = t_font.getbbox(rem_str)
                draw.text((bar_x2 - (rem_bbox[2] - rem_bbox[0]), bar_y1 + bar_h + int(8 * scale)), rem_str, font=t_font, fill=(180, 185, 200, 200))

            # ---------------------------------------------------------------
            # 6. Audio Waveform Layer
            # ---------------------------------------------------------------
            elif l_type == "waveform":
                w_x1 = layer_cx - layer_w // 2
                w_y1 = layer_cy - layer_h // 2
                canvas = draw_waveform_bars(
                    canvas=canvas,
                    x=w_x1,
                    y=w_y1,
                    width=layer_w,
                    height=layer_h,
                    spectrum_vals=waveform_vals,
                    accent_color=accent_rgb,
                    num_bars=int(l_style.get("bars", 44)),
                    mirrored=bool(l_style.get("mirrored", True)),
                    glow_strength=0.8 + layer_beat_glow
                )
                draw = ImageDraw.Draw(canvas)

            # ---------------------------------------------------------------
            # 7. Lyrics Layer
            # ---------------------------------------------------------------
            elif l_type == "lyrics":
                lyric_f_size = max(24, int(l_style.get("font_size", 42) * scale))
                lyric_font = get_font(size=lyric_f_size, bold=True)
                canvas = draw_lyric_lines(
                    canvas=canvas,
                    current_line=current_lyric or "",
                    prev_line=prev_lyric or "",
                    line_progress=lyric_progress,
                    font=lyric_font,
                    center_y=layer_cy,
                    frame_w=width,
                    text_color=parse_color_tuple(l_style.get("color", "#FFFFFF")),
                    accent_color=accent_rgb
                )
                draw = ImageDraw.Draw(canvas)

            # ---------------------------------------------------------------
            # 8. Shape Layer
            # ---------------------------------------------------------------
            elif l_type == "shape":
                shape_kind = l_style.get("kind", "rounded_rect")
                sh_x1 = layer_cx - layer_w // 2
                sh_y1 = layer_cy - layer_h // 2
                sh_x2 = sh_x1 + layer_w
                sh_y2 = sh_y1 + layer_h
                sh_fill = parse_color_tuple(l_style.get("fill_color", "#FFFFFF"))
                sh_alpha = int(l_style.get("fill_opacity", 0.1) * 255)
                sh_outline = parse_color_tuple(l_style.get("outline_color", "#FFFFFF"))
                sh_border = max(1, int(l_style.get("border_width", 1) * scale))

                if shape_kind == "rounded_rect":
                    sh_rad = int(l_style.get("corner_radius", int(14 * scale)))
                    draw.rounded_rectangle(
                        [(sh_x1, sh_y1), (sh_x2, sh_y2)],
                        radius=sh_rad,
                        fill=(*sh_fill, sh_alpha),
                        outline=(*sh_outline, 80),
                        width=sh_border
                    )
                elif shape_kind == "circle":
                    draw.ellipse(
                        [(sh_x1, sh_y1), (sh_x2, sh_y2)],
                        fill=(*sh_fill, sh_alpha),
                        outline=(*sh_outline, 80),
                        width=sh_border
                    )
                elif shape_kind == "line":
                    draw.line([(sh_x1, layer_cy), (sh_x2, layer_cy)], fill=(*sh_outline, 180), width=sh_border)

        # Convert PIL Canvas to BGR numpy array
        frame_rgb = np.array(canvas.convert("RGB"))
        frame_bgr = cv2.cvtColor(frame_rgb, cv2.COLOR_RGB2BGR)

        # -------------------------------------------------------------------
        # Camera & Beat Post-Effects
        # -------------------------------------------------------------------
        cam = scene.get("camera", self.camera_cfg)
        tilt_str = float(cam.get("tilt_strength", 4.0))
        if tilt_str > 0.0:
            frame_bgr = apply_camera_sway(frame_bgr, t, duration=duration, max_tilt_deg=tilt_str)

        zoom_str = float(cam.get("zoom_amount", 1.05))
        if zoom_str > 1.0 and beat_punch > 0.01:
            frame_bgr = apply_beat_zoom(frame_bgr, beat_punch, max_zoom=zoom_str)

        if is_drop:
            frame_bgr = apply_rgb_split_glitch(frame_bgr, offset_px=max(2, int(4 * scale)))

        # Film grain & Color Grading
        frame_bgr = apply_color_grade(frame_bgr)
        frame_bgr = apply_film_grain(frame_bgr, t, grain_strength=0.02)

        # 0.8s Ending Fade Out
        if t >= duration - 0.8:
            fade = max(0.0, (duration - t) / 0.8)
            frame_bgr = (frame_bgr.astype(np.float32) * fade).astype(np.uint8)

        return frame_bgr

    def render(
        self,
        song_path: str,
        photo_path: Optional[str],
        output_path: str,
        lyrics_data: Optional[List[Dict[str, Any]]] = None,
        field_overrides: Optional[Dict[str, str]] = None,
        custom_resolution: Optional[Tuple[int, int]] = None,
        fps: Optional[float] = None,
        preview_mode: bool = False,
        preview_duration: float = 5.0,
        quality: str = "high",
        progress_callback: Optional[Callable[[int, int, float, str], None]] = None
    ) -> str:
        """
        Renders the entire video directly to FFmpeg stdout pipe from template.json.
        """
        if not os.path.exists(song_path):
            raise FileNotFoundError(f"Song audio file not found: {song_path}")

        # Target dimensions & fps
        target_w = custom_resolution[0] if custom_resolution else self.canvas_cfg.get("width", 1080)
        target_h = custom_resolution[1] if custom_resolution else self.canvas_cfg.get("height", 1920)
        out_fps = fps or float(self.canvas_cfg.get("fps", 30.0))

        # Audio analysis
        analyzer = AudioAnalyzer(song_path, fps=out_fps)
        total_audio_duration = analyzer.duration
        render_duration = min(preview_duration, total_audio_duration) if preview_mode else total_audio_duration

        total_frames = int(render_duration * out_fps)

        # Field values resolution
        template_fields = self.template.get("fields", {})
        merged_fields = {}
        for fk, fv in template_fields.items():
            if isinstance(fv, dict):
                merged_fields[fk] = fv.get("default", "")
            else:
                merged_fields[fk] = str(fv)
        if field_overrides:
            merged_fields.update(field_overrides)

        # Load photo
        photo_img = None
        if photo_path and os.path.exists(photo_path):
            try:
                photo_img = Image.open(photo_path).convert("RGBA")
            except Exception:
                photo_img = None

        # 2x supersampling for high quality
        render_scale = 2 if (quality == "high" and not preview_mode) else 1
        rw = target_w * render_scale
        rh = target_h * render_scale

        # Setup FFmpeg output streaming
        crf = 23 if preview_mode else 16
        preset_speed = "veryfast" if preview_mode else "slow"

        ffmpeg_cmd = [
            "ffmpeg",
            "-y",
            "-f", "rawvideo",
            "-vcodec", "rawvideo",
            "-s", f"{target_w}x{target_h}",
            "-pix_fmt", "bgr24",
            "-r", str(out_fps),
            "-i", "-",
            "-ss", "0",
            "-t", str(render_duration),
            "-i", song_path,
            "-c:v", "libx264",
            "-crf", str(crf),
            "-preset", preset_speed,
            "-pix_fmt", "yuv420p",
            "-c:a", "aac",
            "-b:a", "256k",
            "-movflags", "+faststart",
            output_path
        ]

        stderr_log_path = os.path.join(tempfile.gettempdir(), f"ffmpeg_render_{int(time.time()*1000)}.log")
        stderr_f = open(stderr_log_path, "wb")
        pipe = subprocess.Popen(ffmpeg_cmd, stdin=subprocess.PIPE, stderr=stderr_f)

        t_start = time.time()

        for frame_idx in range(total_frames):
            cur_time = frame_idx / out_fps

            # Audio metrics
            loudness = analyzer.get_loudness_at_time(cur_time)
            b_factor = analyzer.get_beat_factor_at_time(cur_time)
            b_punch = analyzer.get_beat_punch_at_time(cur_time)
            is_drop = any(abs(cur_time - d) < (2.0 / out_fps) for d in getattr(analyzer, "drops", []))
            spec_vals = analyzer.get_spectrum_at_time(cur_time)

            # Active lyric
            curr_line, prev_line, lyric_prog = LyricsProcessor.get_active_lyric(lyrics_data or [], cur_time)

            # Render frame
            frame_bgr = self.render_frame(
                t=cur_time,
                duration=render_duration,
                width=rw,
                height=rh,
                photo_img=photo_img,
                audio_loudness=loudness,
                beat_factor=b_factor,
                is_drop=is_drop,
                current_lyric=curr_line,
                prev_lyric=prev_line,
                lyric_progress=lyric_prog,
                waveform_vals=spec_vals,
                fields=merged_fields,
                beat_punch=b_punch
            )

            # Downsample if supersampled
            if render_scale > 1:
                frame_bgr = cv2.resize(frame_bgr, (target_w, target_h), interpolation=cv2.INTER_AREA)

            pipe.stdin.write(frame_bgr.tobytes())

            if progress_callback and (frame_idx % 10 == 0 or frame_idx == total_frames - 1):
                elapsed = time.time() - t_start
                pct = (frame_idx + 1) / total_frames * 100.0
                fps_actual = (frame_idx + 1) / max(0.001, elapsed)
                rem_frames = total_frames - (frame_idx + 1)
                eta_sec = int(rem_frames / max(0.1, fps_actual))
                progress_callback(frame_idx + 1, total_frames, pct, f"{eta_sec}s")

        pipe.stdin.close()
        pipe.wait()
        stderr_f.close()

        if pipe.returncode != 0:
            err_msg = ""
            if os.path.exists(stderr_log_path):
                with open(stderr_log_path, "r", encoding="utf-8", errors="ignore") as f:
                    err_msg = f.read()[-500:]
            raise RuntimeError(f"FFmpeg encoding error (code {pipe.returncode}): {err_msg}")

        if os.path.exists(stderr_log_path):
            try:
                os.remove(stderr_log_path)
            except OSError:
                pass

        return output_path
