"""
Converts legacy presets into declarative v2.0 template specifications.
Produces templates/<preset>/template.json adhering to TEMPLATE_SCHEMA_V2.
"""

import os
import json
from typing import Dict, Any

from core.schema import validate_template


def get_search_results_lyrics_template() -> Dict[str, Any]:
    """Declarative v2.0 template for search_results_lyrics / search_to_player_lyrics."""
    return {
        "version": "2.0",
        "name": "search_results_lyrics",
        "description": "App search interface zooming into an animated glassmorphism player card with mirrored spectrum and glowing lyrics.",
        "canvas": {
            "width": 1080,
            "height": 1920,
            "fps": 30.0,
            "duration_rule": "match_song"
        },
        "palette": {
            "dominant": ["#0E0E14", "#1DB954", "#FFFFFF", "#282834", "#7E7E90"],
            "accent": "#1DB954",
            "background": "#0B0C10",
            "text": "#FFFFFF",
            "secondary_text": "#B0B0C0"
        },
        "fields": {
            "SONG_TITLE": {
                "type": "text",
                "label": "Song Title",
                "default": "Midnight Echoes",
                "description": "Primary track title"
            },
            "ARTIST": {
                "type": "text",
                "label": "Artist Name",
                "default": "Neon Horizon",
                "description": "Artist or performer name"
            },
            "EDITOR": {
                "type": "text",
                "label": "Editor Watermark",
                "default": "@aesthetic_vibes",
                "description": "Editor or creator handle"
            },
            "PHOTO": {
                "type": "image",
                "label": "Cover Art",
                "default": "sample_assets/sample_cover.jpg",
                "description": "Album or track artwork"
            }
        },
        "camera": {
            "zoom_trend": "in",
            "zoom_amount": 1.15,
            "tilt_strength": 5.0,
            "pan_x": 0.0,
            "pan_y": 0.0,
            "reactions": {
                "beat": {"scale": 0.03, "glow": 0.35},
                "loudness": {"brightness": 0.08}
            }
        },
        "timeline": [
            {
                "name": "intro_search",
                "start_pct": 0.0,
                "end_pct": 0.15,
                "transition": {"type": "zoom_in", "duration": 0.5},
                "camera": {"zoom_trend": "in", "zoom_amount": 1.12, "tilt_strength": 3.0},
                "layers": [
                    {
                        "id": "intro_bg",
                        "type": "background",
                        "style": {"kind": "blurred_photo", "blur_radius": 40, "brightness": 0.32}
                    },
                    {
                        "id": "search_bar",
                        "type": "shape",
                        "style": {"kind": "rounded_rect", "fill_color": "#1C1C28", "fill_opacity": 0.7, "corner_radius": 32, "border_width": 2},
                        "x_pct": 0.5,
                        "y_pct": 0.22,
                        "w_pct": 0.88,
                        "h_pct": 0.06
                    },
                    {
                        "id": "search_text",
                        "type": "text",
                        "text": "{SONG_TITLE} - {ARTIST}",
                        "style": {"font_size": 34, "color": "#FFFFFF", "align": "center", "bold": True},
                        "x_pct": 0.5,
                        "y_pct": 0.22
                    },
                    {
                        "id": "intro_card",
                        "type": "ui_block",
                        "style": {"corner_radius": 28, "opacity": 0.14},
                        "x_pct": 0.5,
                        "y_pct": 0.55,
                        "w_pct": 0.86,
                        "h_pct": 0.42
                    },
                    {
                        "id": "intro_cover",
                        "type": "image",
                        "field": "PHOTO",
                        "style": {"corner_radius": 22, "border_width": 2, "border_color": "#FFFFFF"},
                        "x_pct": 0.5,
                        "y_pct": 0.48,
                        "w_pct": 0.60,
                        "h_pct": 0.26
                    }
                ]
            },
            {
                "name": "main_player",
                "start_pct": 0.15,
                "end_pct": 1.0,
                "transition": {"type": "fade", "duration": 0.3},
                "camera": {"zoom_trend": "in", "zoom_amount": 1.18, "tilt_strength": 5.5},
                "layers": [
                    {
                        "id": "bg_blur",
                        "type": "background",
                        "style": {"kind": "blurred_photo", "blur_radius": 45, "brightness": 0.35, "saturation": 1.25}
                    },
                    {
                        "id": "player_card",
                        "type": "ui_block",
                        "style": {"corner_radius": 28, "opacity": 0.12},
                        "reactions": {"beat": {"scale": 0.025, "glow": 0.4}},
                        "x_pct": 0.5,
                        "y_pct": 0.38,
                        "w_pct": 0.86,
                        "h_pct": 0.44
                    },
                    {
                        "id": "cover_img",
                        "type": "image",
                        "field": "PHOTO",
                        "style": {"corner_radius": 20, "border_width": 2, "border_color": "#FFFFFF"},
                        "reactions": {"beat": {"scale": 0.02}},
                        "x_pct": 0.5,
                        "y_pct": 0.28,
                        "w_pct": 0.64,
                        "h_pct": 0.22
                    },
                    {
                        "id": "track_title",
                        "type": "text",
                        "field": "SONG_TITLE",
                        "style": {"font_size": 44, "bold": True, "color": "#FFFFFF", "align": "center"},
                        "x_pct": 0.5,
                        "y_pct": 0.43
                    },
                    {
                        "id": "track_artist",
                        "type": "text",
                        "field": "ARTIST",
                        "style": {"font_size": 28, "color": "#B0B0D0", "align": "center"},
                        "x_pct": 0.5,
                        "y_pct": 0.47
                    },
                    {
                        "id": "track_progress",
                        "type": "progress_bar",
                        "style": {"height": 6},
                        "x_pct": 0.5,
                        "y_pct": 0.52,
                        "w_pct": 0.74,
                        "h_pct": 0.02
                    },
                    {
                        "id": "audio_waveform",
                        "type": "waveform",
                        "style": {"bars": 44, "mirrored": True},
                        "reactions": {"beat": {"glow": 0.5}},
                        "x_pct": 0.5,
                        "y_pct": 0.56,
                        "w_pct": 0.72,
                        "h_pct": 0.035
                    },
                    {
                        "id": "lyrics_display",
                        "type": "lyrics",
                        "style": {"font_size": 46, "color": "#FFFFFF"},
                        "reactions": {"beat": {"glow": 0.3}},
                        "x_pct": 0.5,
                        "y_pct": 0.72,
                        "w_pct": 0.88,
                        "h_pct": 0.12
                    }
                ]
            }
        ]
    }


def get_spotify_card_bw_template() -> Dict[str, Any]:
    """Declarative v2.0 template for spotify_card_bw."""
    return {
        "version": "2.0",
        "name": "spotify_card_bw",
        "description": "Landscape 16:9 minimalist frosted glass player card with real spectrum waveform and bold lyrics.",
        "canvas": {
            "width": 1920,
            "height": 1080,
            "fps": 30.0,
            "duration_rule": "match_song"
        },
        "palette": {
            "dominant": ["#08080C", "#00F0FF", "#FFFFFF", "#1E1E26", "#808090"],
            "accent": "#00F0FF",
            "background": "#08080C",
            "text": "#FFFFFF",
            "secondary_text": "#A0A0B0"
        },
        "fields": {
            "SONG_TITLE": {"type": "text", "label": "Song Title", "default": "Golden Hour", "description": "Track title"},
            "ARTIST": {"type": "text", "label": "Artist Name", "default": "JVKE", "description": "Artist name"},
            "EDITOR": {"type": "text", "label": "Editor", "default": "@aesthetic", "description": "Editor handle"},
            "PHOTO": {"type": "image", "label": "Cover Art", "default": "sample_assets/sample_cover.jpg", "description": "Cover art"}
        },
        "camera": {
            "zoom_trend": "in",
            "zoom_amount": 1.10,
            "tilt_strength": 4.0,
            "pan_x": 0.0,
            "pan_y": 0.0
        },
        "timeline": [
            {
                "name": "main_scene",
                "start_pct": 0.0,
                "end_pct": 1.0,
                "layers": [
                    {
                        "id": "bg",
                        "type": "background",
                        "style": {"kind": "blurred_photo", "blur_radius": 50, "brightness": 0.28, "saturation": 1.1}
                    },
                    {
                        "id": "card",
                        "type": "ui_block",
                        "style": {"corner_radius": 24, "opacity": 0.10},
                        "reactions": {"beat": {"scale": 0.02, "glow": 0.3}},
                        "x_pct": 0.30,
                        "y_pct": 0.50,
                        "w_pct": 0.38,
                        "h_pct": 0.65
                    },
                    {
                        "id": "cover",
                        "type": "image",
                        "field": "PHOTO",
                        "style": {"corner_radius": 18, "border_width": 2, "border_color": "#FFFFFF"},
                        "x_pct": 0.30,
                        "y_pct": 0.38,
                        "w_pct": 0.28,
                        "h_pct": 0.34
                    },
                    {
                        "id": "title",
                        "type": "text",
                        "field": "SONG_TITLE",
                        "style": {"font_size": 42, "bold": True, "color": "#FFFFFF", "align": "center"},
                        "x_pct": 0.30,
                        "y_pct": 0.60
                    },
                    {
                        "id": "artist",
                        "type": "text",
                        "field": "ARTIST",
                        "style": {"font_size": 26, "color": "#A0A0C0", "align": "center"},
                        "x_pct": 0.30,
                        "y_pct": 0.65
                    },
                    {
                        "id": "progress",
                        "type": "progress_bar",
                        "style": {"height": 5},
                        "x_pct": 0.30,
                        "y_pct": 0.72,
                        "w_pct": 0.32,
                        "h_pct": 0.02
                    },
                    {
                        "id": "lyrics_panel",
                        "type": "lyrics",
                        "style": {"font_size": 52, "color": "#FFFFFF"},
                        "x_pct": 0.72,
                        "y_pct": 0.50,
                        "w_pct": 0.40,
                        "h_pct": 0.30
                    }
                ]
            }
        ]
    }


def get_code_editor_lyrics_template() -> Dict[str, Any]:
    """Declarative v2.0 template for code_editor_lyrics."""
    return {
        "version": "2.0",
        "name": "code_editor_lyrics",
        "description": "Starry dark IDE background with syntax comments, typing caret, and spectrum status bar.",
        "canvas": {
            "width": 1080,
            "height": 1920,
            "fps": 30.0,
            "duration_rule": "match_song"
        },
        "palette": {
            "dominant": ["#0B0E17", "#00F0FF", "#61AFEF", "#21252B", "#5C6370"],
            "accent": "#00F0FF",
            "background": "#0B0E17",
            "text": "#E5C07B",
            "secondary_text": "#5C6370"
        },
        "fields": {
            "SONG_TITLE": {"type": "text", "label": "Song Title", "default": "Cyber Pulse", "description": "Track title"},
            "ARTIST": {"type": "text", "label": "Artist Name", "default": "Zero Day", "description": "Artist name"},
            "EDITOR": {"type": "text", "label": "Editor", "default": "@developer_vibes", "description": "Editor handle"}
        },
        "camera": {
            "zoom_trend": "in",
            "zoom_amount": 1.12,
            "tilt_strength": 4.0,
            "pan_x": 0.0,
            "pan_y": 0.0
        },
        "timeline": [
            {
                "name": "ide_scene",
                "start_pct": 0.0,
                "end_pct": 1.0,
                "layers": [
                    {
                        "id": "starry_bg",
                        "type": "background",
                        "style": {"kind": "procedural_starry"}
                    },
                    {
                        "id": "ide_window",
                        "type": "ui_block",
                        "style": {"corner_radius": 20, "opacity": 0.16},
                        "reactions": {"beat": {"scale": 0.015, "glow": 0.35}},
                        "x_pct": 0.5,
                        "y_pct": 0.48,
                        "w_pct": 0.90,
                        "h_pct": 0.70
                    },
                    {
                        "id": "tab_header",
                        "type": "text",
                        "text": "# // {ARTIST} - {SONG_TITLE}.py",
                        "style": {"font_size": 28, "color": "#5C6370", "mono": True, "align": "center"},
                        "x_pct": 0.5,
                        "y_pct": 0.20
                    },
                    {
                        "id": "code_title",
                        "type": "text",
                        "text": "const track = \"{SONG_TITLE}\";",
                        "style": {"font_size": 36, "color": "#61AFEF", "mono": True, "align": "center", "bold": True},
                        "x_pct": 0.5,
                        "y_pct": 0.32
                    },
                    {
                        "id": "code_artist",
                        "type": "text",
                        "text": "const artist = \"{ARTIST}\";",
                        "style": {"font_size": 32, "color": "#98C379", "mono": True, "align": "center"},
                        "x_pct": 0.5,
                        "y_pct": 0.38
                    },
                    {
                        "id": "lyrics_line",
                        "type": "lyrics",
                        "style": {"font_size": 44, "color": "#E5C07B"},
                        "x_pct": 0.5,
                        "y_pct": 0.54,
                        "w_pct": 0.86,
                        "h_pct": 0.12
                    },
                    {
                        "id": "ide_waveform",
                        "type": "waveform",
                        "style": {"bars": 40, "mirrored": False},
                        "x_pct": 0.5,
                        "y_pct": 0.74,
                        "w_pct": 0.80,
                        "h_pct": 0.04
                    }
                ]
            }
        ]
    }


def save_converted_presets(templates_dir: str = "templates"):
    """Generates template.json for all standard presets."""
    os.makedirs(templates_dir, exist_ok=True)
    presets = {
        "search_results_lyrics": get_search_results_lyrics_template(),
        "search_to_player_lyrics": get_search_results_lyrics_template(),
        "spotify_card_bw": get_spotify_card_bw_template(),
        "code_editor_lyrics": get_code_editor_lyrics_template(),
        "tiktok_neon": get_search_results_lyrics_template()
    }

    for name, tdata in presets.items():
        tdir = os.path.join(templates_dir, name)
        os.makedirs(tdir, exist_ok=True)
        tpath = os.path.join(tdir, "template.json")
        is_valid, msg = validate_template(tdata)
        if not is_valid:
            print(f"Warning: {name} failed validation: {msg}")
        with open(tpath, "w", encoding="utf-8") as f:
            json.dump(tdata, f, indent=2, ensure_ascii=False)
        print(f"Saved declarative template: {tpath} (valid: {is_valid})")


if __name__ == "__main__":
    save_converted_presets()
