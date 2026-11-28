"""
Template Manager for Video Template Cloner.
Handles:
- Loading and saving template definitions (templates/<name>/template.json)
- Validating template schemas
- Placeholder field substitutions (e.g. {SONG_TITLE}, {ARTIST}, {EDITOR})
- Managing frame contact sheets and presets
"""

import os
import json
import re
from typing import Dict, Any, Optional

DEFAULT_FIELDS = {
    "SONG_TITLE": "Midnight Echoes",
    "ARTIST": "Neon Horizon",
    "EDITOR": "@aesthetic_vibes",
    "SEARCH_TEXT": "Best late night vibes",
    "HASHTAGS": "#music #fyp #lyrics #aesthetic",
    "LIKES": "482.5K",
    "WATERMARK": "tiktok/@aesthetic_vibes"
}

DEFAULT_SETTINGS = {
    "zoom_strength": 1.15,
    "tilt_strength": 6.0,
    "glow_intensity": 1.2,
    "glitch_intensity": 1.0,
    "font_size": 42
}


class TemplateManager:
    """Manages template storage, schema, and field substitution."""

    def __init__(self, templates_dir: str = "templates"):
        self.templates_dir = templates_dir
        os.makedirs(self.templates_dir, exist_ok=True)

    def get_template_path(self, name: str) -> str:
        return os.path.join(self.templates_dir, name, "template.json")

    def get_frames_dir(self, name: str) -> str:
        return os.path.join(self.templates_dir, name, "frames")

    def list_templates(self) -> list[str]:
        """Returns names of all available saved templates."""
        if not os.path.exists(self.templates_dir):
            return []
        templates = []
        for d in os.listdir(self.templates_dir):
            tpath = self.get_template_path(d)
            if os.path.exists(tpath):
                templates.append(d)
        return sorted(templates)

    def load_template(self, name: str) -> Dict[str, Any]:
        """Loads a template by name, applying safe fallbacks."""
        tpath = self.get_template_path(name)
        if not os.path.exists(tpath):
            raise FileNotFoundError(f"Template '{name}' not found at {tpath}")
        
        with open(tpath, "r", encoding="utf-8") as f:
            data = json.load(f)

        # Ensure required keys exist
        data.setdefault("name", name)
        data.setdefault("format", {"width": 1080, "height": 1920, "fps": 30, "duration": 15.0})
        data.setdefault("preset", "search_to_player_lyrics")
        data.setdefault("description", "Aesthetic TikTok edit with beat-synced motion and lyric animations.")
        data.setdefault("palette", ["#111111", "#1DB954", "#FFFFFF", "#333333", "#888888"])
        data.setdefault("scenes", [])
        data.setdefault("camera_motion", {"zoom_trend": "in", "pan_x": 0.0, "pan_y": 0.0})
        data.setdefault("beat_reactions", {"correlation": 0.7, "visual_reactivity": "high"})
        
        # Merge default settings & fields
        settings = DEFAULT_SETTINGS.copy()
        settings.update(data.get("settings", {}))
        data["settings"] = settings

        fields = DEFAULT_FIELDS.copy()
        fields.update(data.get("fields", {}))
        data["fields"] = fields

        return data

    def save_template(self, name: str, data: Dict[str, Any]) -> str:
        """Saves template data to templates/<name>/template.json."""
        target_dir = os.path.join(self.templates_dir, name)
        os.makedirs(target_dir, exist_ok=True)
        os.makedirs(os.path.join(target_dir, "frames"), exist_ok=True)

        data["name"] = name
        tpath = self.get_template_path(name)
        with open(tpath, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        return tpath

    @staticmethod
    def substitute_fields(text: str, fields: Dict[str, str]) -> str:
        """
        Substitutes placeholders like {SONG_TITLE} or SONG_TITLE in text.
        Supports both curly brace syntax {KEY} and raw tokens.
        """
        if not text:
            return ""
        result = text
        for key, val in fields.items():
            # Replace {KEY}
            result = result.replace(f"{{{key}}}", str(val))
            # Also replace %KEY%
            result = result.replace(f"%{key}%", str(val))
        return result
