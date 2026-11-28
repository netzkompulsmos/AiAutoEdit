"""
Schema Definition and Validation for Declarative Video Templates (v2.0).
Defines the schema for templates/<name>/template.json as the single source of truth.
"""

from typing import Dict, Any, Tuple, Optional
import jsonschema

TEMPLATE_SCHEMA_V2 = {
    "$schema": "http://json-schema.org/draft-07/schema#",
    "title": "VideoTemplateV2",
    "type": "object",
    "required": ["version", "canvas", "fields", "timeline"],
    "properties": {
        "version": {"type": "string", "enum": ["2.0"]},
        "name": {"type": "string"},
        "description": {"type": "string"},
        "canvas": {
            "type": "object",
            "required": ["width", "height", "fps"],
            "properties": {
                "width": {"type": "integer", "minimum": 240, "maximum": 3840},
                "height": {"type": "integer", "minimum": 240, "maximum": 3840},
                "fps": {"type": "number", "minimum": 10.0, "maximum": 60.0},
                "duration_rule": {"type": "string", "enum": ["match_song", "fixed"]},
                "fixed_duration": {"type": "number", "minimum": 1.0}
            }
        },
        "palette": {
            "type": "object",
            "properties": {
                "dominant": {"type": "array", "items": {"type": "string"}},
                "accent": {"type": "string"},
                "background": {"type": "string"},
                "text": {"type": "string"},
                "secondary_text": {"type": "string"}
            }
        },
        "fields": {
            "type": "object",
            "additionalProperties": {
                "type": "object",
                "required": ["type", "default"],
                "properties": {
                    "type": {"type": "string", "enum": ["text", "image", "audio"]},
                    "label": {"type": "string"},
                    "default": {"type": "string"},
                    "description": {"type": "string"}
                }
            }
        },
        "camera": {
            "type": "object",
            "properties": {
                "zoom_trend": {"type": "string", "enum": ["in", "out", "none"]},
                "zoom_amount": {"type": "number"},
                "tilt_strength": {"type": "number"},
                "pan_x": {"type": "number"},
                "pan_y": {"type": "number"},
                "easing": {"type": "string"},
                "reactions": {
                    "type": "object",
                    "properties": {
                        "beat": {"type": "object"},
                        "loudness": {"type": "object"}
                    }
                }
            }
        },
        "timeline": {
            "type": "array",
            "minItems": 1,
            "items": {
                "type": "object",
                "required": ["name", "layers"],
                "properties": {
                    "name": {"type": "string"},
                    "start": {"type": "number"},
                    "end": {"type": "number"},
                    "start_pct": {"type": "number", "minimum": 0.0, "maximum": 1.0},
                    "end_pct": {"type": "number", "minimum": 0.0, "maximum": 1.0},
                    "transition": {
                        "type": "object",
                        "properties": {
                            "type": {"type": "string", "enum": ["none", "fade", "zoom_in", "slide_up"]},
                            "duration": {"type": "number"}
                        }
                    },
                    "camera": {"type": "object"},
                    "layers": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "required": ["type"],
                            "properties": {
                                "id": {"type": "string"},
                                "type": {
                                    "type": "string",
                                    "enum": [
                                        "background",
                                        "image",
                                        "text",
                                        "shape",
                                        "progress_bar",
                                        "waveform",
                                        "ui_block",
                                        "lyrics",
                                        "effects"
                                    ]
                                },
                                "visible": {"type": "boolean"},
                                "field": {"type": "string"},
                                "x_pct": {"type": "number"},
                                "y_pct": {"type": "number"},
                                "w_pct": {"type": "number"},
                                "h_pct": {"type": "number"},
                                "style": {"type": "object"},
                                "animation": {"type": "object"},
                                "reactions": {"type": "object"},
                                "children": {"type": "array"}
                            }
                        }
                    }
                }
            }
        }
    }
}


def validate_template(data: Dict[str, Any]) -> Tuple[bool, Optional[str]]:
    """Validates template JSON structure against Schema v2.0."""
    try:
        jsonschema.validate(instance=data, schema=TEMPLATE_SCHEMA_V2)
        return True, None
    except jsonschema.ValidationError as err:
        return False, f"Validation error at path '{'/'.join(str(p) for p in err.path)}': {err.message}"
    except Exception as e:
        return False, f"Schema validation error: {str(e)}"
