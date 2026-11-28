"""
Render Engine Module for Video Template Cloner.
Wraps the unified declarative TemplateRenderer (core.render) as the single source of truth.
"""

from typing import Dict, Any, List, Optional, Tuple, Callable

from core.render import TemplateRenderer
from core.template_converter import (
    get_search_results_lyrics_template,
    get_spotify_card_bw_template,
    get_code_editor_lyrics_template
)


def upgrade_template_to_v2(tdata: Dict[str, Any]) -> Dict[str, Any]:
    """Ensures template adheres to v2.0 schema."""
    if tdata.get("version") == "2.0" and "timeline" in tdata:
        return tdata

    # Map preset name to v2 template
    preset = tdata.get("preset", "search_results_lyrics")
    if "spotify" in preset:
        base = get_spotify_card_bw_template()
    elif "code" in preset:
        base = get_code_editor_lyrics_template()
    else:
        base = get_search_results_lyrics_template()

    # Preserve custom dimensions if defined
    if "format" in tdata:
        base["canvas"]["width"] = tdata["format"].get("width", base["canvas"]["width"])
        base["canvas"]["height"] = tdata["format"].get("height", base["canvas"]["height"])
        base["canvas"]["fps"] = tdata["format"].get("fps", base["canvas"]["fps"])

    if "palette" in tdata and isinstance(tdata["palette"], list):
        base["palette"]["dominant"] = tdata["palette"]
        if len(tdata["palette"]) > 1:
            base["palette"]["accent"] = tdata["palette"][1]

    if "fields" in tdata:
        for k, v in tdata["fields"].items():
            if k in base["fields"]:
                base["fields"][k]["default"] = str(v)
            else:
                base["fields"][k] = {"type": "text", "default": str(v), "label": k}

    return base


class RenderEngine:
    """Unified Render Engine driving declarative template execution."""

    def __init__(self, template_data: Dict[str, Any]):
        self.v2_template = upgrade_template_to_v2(template_data)
        self.renderer = TemplateRenderer(self.v2_template)

    def render(
        self,
        song_path: str,
        photo_path: Optional[str],
        output_path: str,
        lyrics_data: Optional[List[Dict[str, Any]]] = None,
        field_overrides: Optional[Dict[str, str]] = None,
        settings_overrides: Optional[Dict[str, Any]] = None,
        custom_resolution: Optional[Tuple[int, int]] = None,
        fps: Optional[float] = None,
        preview_mode: bool = False,
        preview_duration: float = 5.0,
        quality: str = "high",
        progress_callback: Optional[Callable[[int, int, float, str], None]] = None
    ) -> str:
        return self.renderer.render(
            song_path=song_path,
            photo_path=photo_path,
            output_path=output_path,
            lyrics_data=lyrics_data,
            field_overrides=field_overrides,
            custom_resolution=custom_resolution,
            fps=fps,
            preview_mode=preview_mode,
            preview_duration=preview_duration,
            quality=quality,
            progress_callback=progress_callback
        )
