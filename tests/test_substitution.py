"""
Unit tests for Template Management & Field Substitution (v2.0).
"""

import os
import shutil
import unittest
from core.template_manager import TemplateManager, DEFAULT_FIELDS, DEFAULT_SETTINGS
from core.template_converter import get_search_results_lyrics_template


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
            "SONG_TITLE": "Test Track",
            "ARTIST": "Test Vocalist",
            "EDITOR": "@placeholder"
        }
        res = TemplateManager.substitute_fields(text, fields)
        self.assertEqual(res, "Now playing Test Track by Test Vocalist (Edited by @placeholder)")

    def test_save_and_load_template(self):
        tname = "test_cloner_template"
        sample_data = get_search_results_lyrics_template()
        sample_data["name"] = tname
        sample_data["fields"]["SONG_TITLE"]["default"] = "Custom Title"
        self.mgr.save_template(tname, sample_data)

        loaded = self.mgr.load_template(tname)
        self.assertEqual(loaded["name"], tname)
        self.assertEqual(loaded["version"], "2.0")
        self.assertEqual(loaded["fields"]["SONG_TITLE"]["default"], "Custom Title")

    def test_zip_export_and_import(self):
        tname = "test_zip_template"
        sample_data = get_search_results_lyrics_template()
        self.mgr.save_template(tname, sample_data)

        zip_out = os.path.join(self.test_dir, "exported_template.zip")
        self.mgr.export_template_zip(tname, zip_out)
        self.assertTrue(os.path.exists(zip_out))

        imported_name = self.mgr.import_template_zip(zip_out, target_name="imported_test_template")
        self.assertEqual(imported_name, "imported_test_template")
        self.assertTrue(os.path.exists(self.mgr.get_template_path(imported_name)))

    def test_duplicate_and_rename(self):
        tname = "test_dup_template"
        self.mgr.save_template(tname, get_search_results_lyrics_template())

        dup = self.mgr.duplicate_template(tname, "test_dup_copy")
        self.assertEqual(dup, "test_dup_copy")
        self.assertTrue(os.path.exists(self.mgr.get_template_path(dup)))

        renamed = self.mgr.rename_template(dup, "test_renamed")
        self.assertEqual(renamed, "test_renamed")
        self.assertTrue(os.path.exists(self.mgr.get_template_path("test_renamed")))
        self.assertFalse(os.path.exists(self.mgr.get_template_dir(dup)))


if __name__ == "__main__":
    unittest.main()
