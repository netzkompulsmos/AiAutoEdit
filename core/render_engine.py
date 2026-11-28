"""
Render Engine Module for Video Template Cloner.
Streams raw video frames directly to ffmpeg stdin:
- Very low memory usage (single frame in memory at any time)
- Audio-visual beat and loudness synchronization
- Progress callback for CLI and Streamlit UI
- Fast low-resolution preview rendering mode (5 seconds)
"""

import os
import time
import subprocess
import numpy as np
from PIL import Image
from typing import Optional, Callable, Dict, Any, List

from core.audio_analyzer import AudioAnalyzer
from core.lyrics_processor import LyricsProcessor
from core.presets import get_preset
from core.template_manager import TemplateManager


class RenderEngine:
    """Renders video templates with synchronized beat effects and direct ffmpeg pipe streaming."""

    def __init__(self, template_data: Dict[str, Any]):
        self.template = template_data
        self.preset_name = template_data.get("preset", "search_to_player_lyrics")
        self.preset = get_preset(self.preset_name, self.template)

    def render(
        self,
        song_path: str,
        photo_path: Optional[str],
        output_path: str,
        lyrics_data: Optional[List[Dict[str, Any]]] = None,
        field_overrides: Optional[Dict[str, str]] = None,
        settings_overrides: Optional[Dict[str, Any]] = None,
        custom_resolution: Optional[tuple[int, int]] = None,
        fps: float = 30.0,
        preview_mode: bool = False,
        preview_duration: float = 5.0,
        progress_callback: Optional[Callable[[int, int, float, str], None]] = None
    ) -> str:
        """
        Renders the video and writes directly to output_path.
        
        Args:
            song_path: Path to the new song / audio file.
            photo_path: Path to user's photo (optional, fallback to dark theme).
            output_path: Target .mp4 file.
            lyrics_data: Parsed list of lyric dicts.
            field_overrides: Dictionary of field replacement values.
            settings_overrides: Slider overrides (zoom, tilt, glow, glitch).
            custom_resolution: (width, height) tuple or None.
            fps: Frame rate.
            preview_mode: If True, renders only preview_duration seconds at lower scale.
            preview_duration: Seconds to render in preview mode.
            progress_callback: Callback fn(current_frame, total_frames, percent, eta_str).
        """
        if not os.path.exists(song_path):
            raise FileNotFoundError(f"Song file not found: {song_path}")

        os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)

        # Apply field & settings overrides to template
        active_template = self.template.copy()
        if field_overrides:
            current_fields = active_template.get("fields", {}).copy()
            current_fields.update(field_overrides)
            active_template["fields"] = current_fields

        if settings_overrides:
            current_settings = active_template.get("settings", {}).copy()
            current_settings.update(settings_overrides)
            active_template["settings"] = current_settings

        # Re-initialize preset with merged overrides
        preset = get_preset(self.preset_name, active_template)

        # Analyze audio
        audio = AudioAnalyzer(song_path, fps=fps)
        total_duration = min(preview_duration, audio.duration) if preview_mode else audio.duration
        total_frames = max(1, int(total_duration * fps))

        # Resolution determination
        default_fmt = active_template.get("format", {})
        target_w = default_fmt.get("width", 1080)
        target_h = default_fmt.get("height", 1920)

        if custom_resolution:
            target_w, target_h = custom_resolution

        if preview_mode:
            # Scale down for fast preview generation
            scale = 0.5
            target_w = int(target_w * scale)
            target_h = int(target_h * scale)
            # Ensure dimensions are even numbers for ffmpeg yuv420p
            target_w = target_w if target_w % 2 == 0 else target_w + 1
            target_h = target_h if target_h % 2 == 0 else target_h + 1

        # Load photo
        photo_img = None
        if photo_path and os.path.exists(photo_path):
            try:
                photo_img = Image.open(photo_path).convert("RGB")
            except Exception:
                pass

        # Prepare FFmpeg pipe subprocess
        # Use a temporary file for stderr to avoid OS pipe deadlocks on Windows
        import tempfile
        err_file = tempfile.TemporaryFile()

        ffmpeg_cmd = [
            "ffmpeg", "-y",
            "-loglevel", "error",
            "-f", "rawvideo",
            "-vcodec", "rawvideo",
            "-s", f"{target_w}x{target_h}",
            "-pix_fmt", "bgr24",
            "-r", str(fps),
            "-i", "-",  # Read raw video frames from stdin pipe
            "-ss", "0",
            "-t", str(total_duration),
            "-i", song_path,
            "-c:v", "libx264",
            "-pix_fmt", "yuv420p",
            "-preset", "veryfast" if preview_mode else "fast",
            "-crf", "22" if preview_mode else "20",
            "-c:a", "aac",
            "-b:a", "192k",
            "-shortest",
            output_path
        ]

        pipe = subprocess.Popen(
            ffmpeg_cmd,
            stdin=subprocess.PIPE,
            stdout=subprocess.DEVNULL,
            stderr=err_file
        )

        start_time = time.time()

        try:
            for frame_idx in range(total_frames):
                t = frame_idx / fps
                
                # Audio reactive metrics
                loudness = audio.get_loudness_at_time(t)
                beat_factor = audio.get_beat_factor_at_time(t, decay_sec=0.22)
                
                # Check drop moment within ±0.15s
                is_drop = any(abs(t - drop_t) < 0.15 for drop_t in audio.drops)

                # Active lyric line
                curr_line, prev_line, lyric_prog = LyricsProcessor.get_active_lyric(lyrics_data or [], t)

                # Simulated 32-band audio waveform centered around current frame
                w_start = max(0, frame_idx - 16)
                w_end = min(len(audio.loudness_curve), frame_idx + 16)
                local_wave = audio.loudness_curve[w_start:w_end]
                if len(local_wave) < 32:
                    local_wave = (local_wave + [0.2] * 32)[:32]

                # Render single frame using preset
                frame_bgr = preset.render_frame(
                    t=t,
                    duration=total_duration,
                    width=target_w,
                    height=target_h,
                    photo_img=photo_img,
                    audio_loudness=loudness,
                    beat_factor=beat_factor,
                    is_drop=is_drop,
                    current_lyric=curr_line,
                    prev_lyric=prev_line,
                    lyric_progress=lyric_prog,
                    waveform_vals=local_wave
                )

                # Write raw bytes to ffmpeg stdin
                pipe.stdin.write(frame_bgr.tobytes())

                # Report progress
                if progress_callback and (frame_idx % max(1, int(fps * 0.5)) == 0 or frame_idx == total_frames - 1):
                    elapsed = time.time() - start_time
                    percent = round(((frame_idx + 1) / total_frames) * 100.0, 1)
                    fps_render = (frame_idx + 1) / max(0.001, elapsed)
                    rem_sec = (total_frames - (frame_idx + 1)) / max(0.001, fps_render)
                    eta_str = f"{int(rem_sec)}s"
                    progress_callback(frame_idx + 1, total_frames, percent, eta_str)

            pipe.stdin.close()
            pipe.wait()

            if pipe.returncode != 0:
                err_file.seek(0)
                err = err_file.read().decode("utf-8", errors="ignore")
                err_file.close()
                raise RuntimeError(f"FFmpeg rendering failed: {err}")
            err_file.close()

        except Exception as e:
            if pipe.stdin and not pipe.stdin.closed:
                pipe.stdin.close()
            pipe.kill()
            try:
                err_file.close()
            except Exception:
                pass
            raise e

        return output_path
