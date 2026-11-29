"""
Unit tests for AI Prompt Director module.
"""

import unittest
from core.prompt_director import PromptDirector, PROMPT_PRESETS


class TestPromptDirector(unittest.TestCase):
    def test_cyberpunk_prompt(self):
        prompt = "Cyberpunk neon city with aggressive bass zoom punch and heavy chromatic glitch"
        res = PromptDirector.parse_prompt(prompt, base_template_name="test_cyber")
        self.assertEqual(res["name"], "test_cyber")
        self.assertGreaterEqual(res["settings"]["zoom_strength"], 1.25)
        self.assertGreaterEqual(res["settings"]["glitch_intensity"], 1.5)
        self.assertIn("preset", res)
        self.assertIn("palette", res)
        self.assertEqual(len(res["palette"]), 5)

    def test_lofi_prompt(self):
        prompt = "Cozy lo-fi aesthetic chillhop with starry night particles and soft gentle glow"
        res = PromptDirector.parse_prompt(prompt, base_template_name="test_lofi")
        self.assertEqual(res["preset"], "code_editor_lyrics")
        self.assertLessEqual(res["settings"]["zoom_strength"], 1.12)
        self.assertLessEqual(res["settings"]["glitch_intensity"], 0.5)

    def test_spotify_minimal_prompt(self):
        prompt = "Minimalist Apple music black and white card with clean typography"
        res = PromptDirector.parse_prompt(prompt, base_template_name="test_minimal")
        self.assertEqual(res["preset"], "spotify_card_bw")
        self.assertEqual(res["settings"]["glitch_intensity"], 0.0)

    def test_prompt_presets_exist(self):
        self.assertGreaterEqual(len(PROMPT_PRESETS), 4)
        for name, data in PROMPT_PRESETS.items():
            self.assertIn("prompt", data)
            self.assertIn("preset", data)
            self.assertIn("settings", data)
            self.assertIn("palette", data)


if __name__ == "__main__":
    unittest.main()
