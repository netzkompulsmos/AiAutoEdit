"""
Unit tests for Declarative Template Schema (v2.0) & Validation.
"""

import unittest
from core.schema import validate_template
from core.template_converter import (
    get_search_results_lyrics_template,
    get_spotify_card_bw_template,
    get_code_editor_lyrics_template
)


class TestTemplateSchema(unittest.TestCase):
    def test_valid_templates(self):
        # All converted presets must be valid v2.0 templates
        t1 = get_search_results_lyrics_template()
        ok1, err1 = validate_template(t1)
        self.assertTrue(ok1, f"Search template invalid: {err1}")

        t2 = get_spotify_card_bw_template()
        ok2, err2 = validate_template(t2)
        self.assertTrue(ok2, f"Spotify template invalid: {err2}")

        t3 = get_code_editor_lyrics_template()
        ok3, err3 = validate_template(t3)
        self.assertTrue(ok3, f"Code editor template invalid: {err3}")

    def test_missing_required_fields(self):
        # Missing canvas
        invalid_data = {
            "version": "2.0",
            "name": "invalid_template",
            "fields": {},
            "timeline": []
        }
        ok, err = validate_template(invalid_data)
        self.assertFalse(ok)
        self.assertIn("canvas", err)

        # Missing version
        invalid_data2 = {
            "canvas": {"width": 1080, "height": 1920, "fps": 30},
            "fields": {},
            "timeline": []
        }
        ok2, err2 = validate_template(invalid_data2)
        self.assertFalse(ok2)
        self.assertIn("version", err2)


if __name__ == "__main__":
    unittest.main()
