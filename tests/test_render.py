"""
Unit tests for Render Engine and Lyrics Processing.
"""

import os
import shutil
import unittest
import numpy as np
from PIL import Image
from scipy.io import wavfile

from core.template_manager import TemplateManager
from core.lyrics_processor import LyricsProcessor
from core.render_engine import RenderEngine


class TestRenderEngine(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        os.makedirs("test_fixtures_render", exist_ok=True)
        cls.test_wav = "test_fixtures_render/test_song.wav"
        cls.test_photo = "test_fixtures_render/test_photo.jpg"
        cls.test_out = "test_fixtures_render/test_render_out.mp4"

        # Generate a 2.0-second dummy tone WAV
        sr = 22050
        t = np.linspace(0, 2.0, sr * 2, endpoint=False)
        audio = (np.sin(2 * np.pi * 440 * t) * 16000).astype(np.int16)
        wavfile.write(cls.test_wav, sr, audio)

        # Generate a test photo
        img = Image.new("RGB", (600, 600), color=(40, 80, 160))
        img.save(cls.test_photo)

    @classmethod
    def tearDownClass(cls):
        if os.path.exists("test_fixtures_render"):
            shutil.rmtree("test_fixtures_render", ignore_errors=True)

    def test_lyrics_parsing(self):
        raw_text = """
        [00:00.50] Into the dark
        [00:01.20] Chasing the sparks
        """
        parsed = LyricsProcessor.parse_lyrics_text(raw_text, total_duration=2.0)
        self.assertEqual(len(parsed), 2)
        self.assertEqual(parsed[0]["text"], "Into the dark")
        self.assertEqual(parsed[1]["text"], "Chasing the sparks")

    def test_render_preview(self):
        tdata = {
            "name": "render_test",
            "preset": "search_to_player_lyrics",
            "format": {"width": 540, "height": 960, "fps": 24, "duration": 2.0},
            "fields": {"SONG_TITLE": "Test Song", "ARTIST": "Test Artist"}
        }
        engine = RenderEngine(tdata)
        out = engine.render(
            song_path=self.test_wav,
            photo_path=self.test_photo,
            output_path=self.test_out,
            preview_mode=True,
            preview_duration=1.0,
            fps=24.0
        )
        self.assertTrue(os.path.exists(out))
        self.assertGreater(os.path.getsize(out), 1000)


if __name__ == "__main__":
    unittest.main()
