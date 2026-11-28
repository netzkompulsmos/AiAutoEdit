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
        [00:00.50] [Placeholder line 1]
        [00:01.20] [Placeholder line 2]
        """
        parsed = LyricsProcessor.parse_lyrics_text(raw_text, total_duration=2.0)
        self.assertEqual(len(parsed), 2)
        self.assertEqual(parsed[0]["text"], "[Placeholder line 1]")
        self.assertEqual(parsed[1]["text"], "[Placeholder line 2]")

    def test_lyrics_grouping_and_hallucination_cleaning(self):
        # Test word grouping and hallucination suppression
        dummy_lines = [
            {"start": 1.0, "end": 2.0, "text": "Thanks for watching", "confidence": 0.9, "low_confidence": False},
            {"start": 2.5, "end": 3.5, "text": "Test vocal line", "confidence": 0.85, "low_confidence": False},
            {"start": 4.0, "end": 5.0, "text": "Repeated line", "confidence": 0.8, "low_confidence": False},
            {"start": 5.2, "end": 6.0, "text": "Repeated line", "confidence": 0.8, "low_confidence": False},
            {"start": 6.2, "end": 7.0, "text": "Repeated line", "confidence": 0.8, "low_confidence": False},
            {"start": 7.2, "end": 8.0, "text": "Repeated line", "confidence": 0.8, "low_confidence": False},
        ]
        cleaned = LyricsProcessor._clean_hallucinations(dummy_lines)
        texts = [x["text"] for x in cleaned]
        # "Thanks for watching" should be stripped
        self.assertNotIn("Thanks for watching", texts)
        # 4th consecutive repetition should be dropped (max 3 allowed)
        self.assertEqual(texts.count("Repeated line"), 3)

    def test_render_preview(self):
        tdata = {
            "name": "render_test",
            "preset": "search_results_lyrics",
            "format": {"width": 540, "height": 960, "fps": 24, "duration": 2.0},
            "fields": {"SONG_TITLE": "Test Track", "ARTIST": "Test Vocalist"}
        }
        engine = RenderEngine(tdata)
        out = engine.render(
            song_path=self.test_wav,
            photo_path=self.test_photo,
            output_path=self.test_out,
            lyrics_data=[
                {"start": 0.2, "end": 1.5, "text": "[Placeholder line 1]"}
            ],
            preview_mode=True,
            preview_duration=1.0,
            fps=24.0
        )
        self.assertTrue(os.path.exists(out))
        self.assertGreater(os.path.getsize(out), 1000)


if __name__ == "__main__":
    unittest.main()
