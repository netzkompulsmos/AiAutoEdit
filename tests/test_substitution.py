"""
Unit tests for Template Management & Field Substitution.
"""

import os
import shutil
import unittest
from core.template_manager import TemplateManager, DEFAULT_FIELDS, DEFAULT_SETTINGS


class TestTemplateSubstitution(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.test_dir = "test_templates"
        cls.mgr = TemplateManager(templates_dir=cls.test_dir)

    @classmethod
    def tearDownClass(cls):
        if os.path.exists(cls.test_dir):
            shutil.rmtree(cls.test_dir, ignore_errors=True)

    def test_field_substitution(self):
        text = "Now playing {SONG_TITLE} by {ARTIST} (Edited by {EDITOR})"
        fields = {
            "SONG_TITLE": "Supercut",
            "ARTIST": "Lorde",
            "EDITOR": "@aesthetic"
        }
        res = TemplateManager.substitute_fields(text, fields)
        self.assertEqual(res, "Now playing Supercut by Lorde (Edited by @aesthetic)")

    def test_save_and_load_template(self):
        tname = "test_cloner_template"
        sample_data = {
            "preset": "code_editor_lyrics",
            "description": "Custom test template",
            "format": {"width": 1080, "height": 1920, "fps": 30, "duration": 12.0},
            "fields": {"SONG_TITLE": "Golden Hour", "ARTIST": "JVKE"}
        }
        self.mgr.save_template(tname, sample_data)
        
        loaded = self.mgr.load_template(tname)
        self.assertEqual(loaded["name"], tname)
        self.assertEqual(loaded["preset"], "code_editor_lyrics")
        self.assertEqual(loaded["fields"]["SONG_TITLE"], "Golden Hour")
        self.assertEqual(loaded["fields"]["ARTIST"], "JVKE")
        # Ensure default fallbacks are preserved
        self.assertIn("EDITOR", loaded["fields"])
        self.assertIn("zoom_strength", loaded["settings"])

    def test_list_templates(self):
        self.mgr.save_template("temp_a", {"preset": "spotify_card_bw"})
        self.mgr.save_template("temp_b", {"preset": "search_to_player_lyrics"})
        t_list = self.mgr.list_templates()
        self.assertIn("temp_a", t_list)
        self.assertIn("temp_b", t_list)


if __name__ == "__main__":
    unittest.main()
