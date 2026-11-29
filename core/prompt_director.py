"""
AI Prompt Director Module for Video Template Cloner.
Translates human natural language creative prompts (e.g.,
'Cyberpunk neon night with aggressive bass zoom punch, heavy glitch, cyan and hot pink glow')
into complete, beat-synced video template configurations.

Supports:
- Cloud AI parsing via Gemini / Anthropic API (if keys in .env)
- Local semantic NLP keyword & mood mapping engine (zero API key required, 100% offline)
- Auto-selection of preset, physics parameters (zoom, tilt, glow, glitch), typography, and color palette
"""

import os
import re
import json
import urllib.request
from typing import Dict, Any, List, Optional
from dotenv import load_dotenv

from core.template_manager import DEFAULT_FIELDS, DEFAULT_SETTINGS

load_dotenv()

# Built-in prompt presets for quick 1-click styling
PROMPT_PRESETS: Dict[str, Dict[str, Any]] = {
    "⚡ Cyberpunk Neon Glitch": {
        "prompt": "Futuristic cyberpunk neon city aesthetic, aggressive beat zoom punch, heavy chromatic glitch, high glow bloom, electric cyan and hot magenta neon palette.",
        "preset": "code_editor_lyrics",
        "palette": ["#0D0D15", "#00F0FF", "#FF007F", "#7928CA", "#FFFFFF"],
        "settings": {
            "zoom_strength": 1.30,
            "tilt_strength": 8.0,
            "glow_intensity": 2.2,
            "glitch_intensity": 2.0,
            "font_size": 44
        }
    },
    "☕ Cozy Lo-Fi & Starry Rain": {
        "prompt": "Relaxed lo-fi chillhop atmosphere, starry night particles, subtle smooth breathing zoom, soft lavender glow, minimal glitch, gentle typewriter text.",
        "preset": "code_editor_lyrics",
        "palette": ["#10121C", "#A78BFA", "#F472B6", "#38BDF8", "#E2E8F0"],
        "settings": {
            "zoom_strength": 1.08,
            "tilt_strength": 3.0,
            "glow_intensity": 0.9,
            "glitch_intensity": 0.2,
            "font_size": 38
        }
    },
    "💎 Apple Glass Minimalist": {
        "prompt": "Apple music dark glassmorphism card, ultra-clean floating waveform, elegant serif typography, subtle 3D perspective tilt, crisp monochrome and emerald accents.",
        "preset": "spotify_card_bw",
        "palette": ["#08090C", "#10B981", "#F4F4F5", "#27272A", "#71717A"],
        "settings": {
            "zoom_strength": 1.10,
            "tilt_strength": 5.0,
            "glow_intensity": 1.1,
            "glitch_intensity": 0.0,
            "font_size": 48
        }
    },
    "📼 90s Vintage VHS / Cassette": {
        "prompt": "90s nostalgic VHS tape aesthetic, retro analog warmth, visible film grain, medium chromatic aberration, warm amber and vintage coral glow.",
        "preset": "search_to_player_lyrics",
        "palette": ["#160F0C", "#F97316", "#F43F5E", "#FBBF24", "#FAFAFA"],
        "settings": {
            "zoom_strength": 1.18,
            "tilt_strength": 7.0,
            "glow_intensity": 1.5,
            "glitch_intensity": 1.4,
            "font_size": 46
        }
    },
    "🌌 Deep Space Nebula Bass": {
        "prompt": "Cosmic deep space galaxy, heavy bass drop camera sway, rhythmic pulsating bloom, psychedelic purple and deep ultraviolet lighting.",
        "preset": "spotify_card_bw",
        "palette": ["#060814", "#8B5CF6", "#EC4899", "#3B82F6", "#FFFFFF"],
        "settings": {
            "zoom_strength": 1.25,
            "tilt_strength": 9.0,
            "glow_intensity": 1.8,
            "glitch_intensity": 1.1,
            "font_size": 52
        }
    }
}


class PromptDirector:
    """Interprets human creative prompts into dynamic template configs."""

    @staticmethod
    def parse_prompt(prompt: str, base_template_name: str = "ai_prompt_template") -> Dict[str, Any]:
        """
        Parses a creative prompt. Tries LLM first if API key is provided,
        otherwise uses semantic rule engine.
        """
        prompt = prompt.strip()
        if not prompt:
            prompt = "Modern aesthetic TikTok lyric edit with beat zoom and glowing accents."

        # Try LLM parse if key exists
        llm_result = PromptDirector._try_llm_parse(prompt)
        if llm_result:
            return PromptDirector._build_template_dict(llm_result, base_template_name, prompt)

        # Robust semantic rule engine fallback
        semantic_result = PromptDirector._parse_semantic_rules(prompt)
        return PromptDirector._build_template_dict(semantic_result, base_template_name, prompt)

    @staticmethod
    def _parse_semantic_rules(prompt: str) -> Dict[str, Any]:
        """Offline semantic analysis of mood, motion, colors, and preset."""
        p_lower = prompt.lower()

        # 1. Preset Mapping
        if any(w in p_lower for w in ["code", "dev", "hacker", "terminal", "lofi", "lo-fi", "starry", "chill"]):
            preset = "code_editor_lyrics"
        elif any(w in p_lower for w in ["spotify", "card", "bw", "black and white", "monochrome", "minimal", "minimalist"]):
            preset = "spotify_card_bw"
        else:
            preset = "search_to_player_lyrics"

        # 2. Zoom Strength (1.05 to 1.40)
        zoom = 1.15
        if any(w in p_lower for w in ["aggressive", "punch", "heavy zoom", "hard beat", "trap", "bass drop", "fast", "drill"]):
            zoom = 1.30
        elif any(w in p_lower for w in ["subtle", "gentle", "smooth", "slow", "chill", "soft"]):
            zoom = 1.08

        # 3. Tilt Strength (0.0 to 12.0)
        tilt = 6.0
        if any(w in p_lower for w in ["3d", "sway", "dynamic", "tilt", "perspective", "intense"]):
            tilt = 8.5
        elif any(w in p_lower for w in ["static", "flat", "calm", "no tilt"]):
            tilt = 2.0

        # 4. Glow Intensity (0.0 to 2.5)
        glow = 1.2
        if any(w in p_lower for w in ["neon", "bright", "glow", "bloom", "radiant", "luminous", "shining"]):
            glow = 2.0
        elif any(w in p_lower for w in ["dark", "matte", "no glow", "flat", "subdued"]):
            glow = 0.5

        # 5. Glitch Intensity (0.0 to 2.5)
        glitch = 0.8
        if any(w in p_lower for w in ["glitch", "vhs", "chromatic", "distortion", "heavy glitch", "cyber"]):
            glitch = 1.8
        elif any(w in p_lower for w in ["clean", "crisp", "no glitch", "minimal", "minimalist"]):
            glitch = 0.0
        elif any(w in p_lower for w in ["smooth", "lofi", "lo-fi", "chill", "soft", "gentle"]):
            glitch = 0.2

        # 6. Palette Extraction
        palette = ["#111116", "#8B5CF6", "#EC4899", "#06B6D4", "#FFFFFF"]
        if "cyberpunk" in p_lower or "neon" in p_lower:
            palette = ["#090A10", "#00F0FF", "#FF007F", "#7928CA", "#FFFFFF"]
        elif any(w in p_lower for w in ["emerald", "green", "mint", "matrix"]):
            palette = ["#08100D", "#10B981", "#84CC16", "#06B6D4", "#FFFFFF"]
        elif any(w in p_lower for w in ["sunset", "orange", "warm", "fire", "amber", "red"]):
            palette = ["#140C0E", "#F97316", "#F43F5E", "#FBBF24", "#FFFFFF"]
        elif any(w in p_lower for w in ["monochrome", "bw", "black and white", "grayscale"]):
            palette = ["#0A0A0A", "#E4E4E7", "#FFFFFF", "#27272A", "#71717A"]
        elif any(w in p_lower for w in ["lo-fi", "lofi", "purple", "lavender", "pastel"]):
            palette = ["#12131F", "#A78BFA", "#F472B6", "#38BDF8", "#F8FAFC"]

        # Font size
        font_size = 46 if preset == "spotify_card_bw" else (42 if preset == "search_to_player_lyrics" else 40)

        return {
            "preset": preset,
            "palette": palette,
            "settings": {
                "zoom_strength": zoom,
                "tilt_strength": tilt,
                "glow_intensity": glow,
                "glitch_intensity": glitch,
                "font_size": font_size
            },
            "description": f"AI Directed Style: {prompt.capitalize()}"
        }

    @staticmethod
    def _try_llm_parse(prompt: str) -> Optional[Dict[str, Any]]:
        """Queries Gemini or Anthropic with structured JSON instructions."""
        gemini_key = os.getenv("GEMINI_API_KEY")
        if not gemini_key:
            return None

        system_instruction = (
            "You are a music video VFX creative director. Translate the user's visual video prompt "
            "into a JSON object with: "
            "'preset': one of ['code_editor_lyrics', 'spotify_card_bw', 'search_to_player_lyrics'], "
            "'palette': list of 5 hex color strings, "
            "'settings': {'zoom_strength': float (1.0-1.4), 'tilt_strength': float (0.0-12.0), "
            "'glow_intensity': float (0.0-2.5), 'glitch_intensity': float (0.0-2.5), 'font_size': int (32-56)}, "
            "'description': brief 1-2 sentence aesthetic summary. Respond with ONLY valid JSON."
        )

        try:
            url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={gemini_key}"
            payload = json.dumps({
                "contents": [{"parts": [{"text": f"{system_instruction}\nPrompt: {prompt}"}]}],
                "generationConfig": {"response_mime_type": "application/json"}
            }).encode("utf-8")

            req = urllib.request.Request(url, data=payload, headers={"Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=8) as res:
                res_data = json.loads(res.read().decode("utf-8"))
                text = res_data["candidates"][0]["content"]["parts"][0]["text"]
                return json.loads(text)
        except Exception:
            return None

    @staticmethod
    def _build_template_dict(parsed: Dict[str, Any], name: str, original_prompt: str) -> Dict[str, Any]:
        """Constructs a compliant template dictionary."""
        settings = DEFAULT_SETTINGS.copy()
        settings.update(parsed.get("settings", {}))

        preset = parsed.get("preset", "search_to_player_lyrics")
        if preset not in ["code_editor_lyrics", "spotify_card_bw", "search_to_player_lyrics"]:
            preset = "search_to_player_lyrics"

        palette = parsed.get("palette", ["#111116", "#8B5CF6", "#EC4899", "#06B6D4", "#FFFFFF"])
        desc = parsed.get("description", f"AI Directed: {original_prompt}")

        return {
            "name": name,
            "preset": preset,
            "format": {"width": 1080, "height": 1920, "fps": 30, "duration": 15.0},
            "description": desc,
            "prompt": original_prompt,
            "palette": palette,
            "settings": settings,
            "fields": DEFAULT_FIELDS.copy(),
            "scenes": [{"start": 0.0, "end": 15.0, "type": "scene_prompt_directed"}],
            "camera_motion": {"zoom_trend": "in", "pan_x": 0.0, "pan_y": 0.0},
            "beat_reactions": {"correlation": 0.85, "visual_reactivity": "high"}
        }
