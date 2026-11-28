"""
Unit tests for Audio & Beat Detection and Caching.
"""

import os
import shutil
import unittest
import numpy as np
from scipy.io import wavfile

from core.audio_analyzer import AudioAnalyzer, extract_wav_from_media, get_file_hash, CACHE_DIR


class TestBeatDetection(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        os.makedirs("test_fixtures_beats", exist_ok=True)
        cls.test_wav = "test_fixtures_beats/test_beat.wav"
        
        # Generate a synthetic 3-second audio with distinct beat pulses at 120 BPM (0.5s interval)
        sr = 22050
        duration = 3.0
        t = np.linspace(0, duration, int(sr * duration), endpoint=False)
        audio = np.zeros_like(t)

        # Pulse energy every 0.5s (0.0, 0.5, 1.0, 1.5, 2.0, 2.5)
        for beat_t in [0.0, 0.5, 1.0, 1.5, 2.0, 2.5]:
            idx = int(beat_t * sr)
            pulse_len = int(0.08 * sr)
            if idx + pulse_len < len(audio):
                freq = 150.0  # Bass kick sine
                pulse_t = np.linspace(0, 0.08, pulse_len)
                audio[idx:idx + pulse_len] = np.sin(2 * np.pi * freq * pulse_t) * np.exp(-pulse_t * 30.0)

        # Normalize and save as 16-bit PCM WAV
        audio_int16 = (audio * 32767).astype(np.int16)
        wavfile.write(cls.test_wav, sr, audio_int16)

    @classmethod
    def tearDownClass(cls):
        if os.path.exists("test_fixtures_beats"):
            shutil.rmtree("test_fixtures_beats", ignore_errors=True)

    def test_audio_analysis_properties(self):
        analyzer = AudioAnalyzer(self.test_wav, fps=30.0, cache_enabled=False)
        self.assertGreater(analyzer.duration, 2.5)
        self.assertEqual(len(analyzer.loudness_curve), int(analyzer.duration * 30.0))
        self.assertTrue(any(v > 0.05 for v in analyzer.loudness_curve))

    def test_beat_factor_decay(self):
        analyzer = AudioAnalyzer(self.test_wav, fps=30.0, cache_enabled=False)
        if analyzer.beat_times:
            first_beat = analyzer.beat_times[0]
            # Exact hit should be close to 1.0
            hit_factor = analyzer.get_beat_factor_at_time(first_beat)
            self.assertGreater(hit_factor, 0.7)
            # Decayed after 0.25s
            decay_factor = analyzer.get_beat_factor_at_time(first_beat + 0.3)
            self.assertLess(decay_factor, 0.1)

    def test_audio_caching(self):
        # First pass creates cache
        analyzer1 = AudioAnalyzer(self.test_wav, fps=30.0, cache_enabled=True)
        cache_file = analyzer1._get_cache_filepath()
        self.assertTrue(os.path.exists(cache_file))

        # Second pass loads from cache
        analyzer2 = AudioAnalyzer(self.test_wav, fps=30.0, cache_enabled=True)
        self.assertEqual(analyzer1.tempo, analyzer2.tempo)
        self.assertEqual(analyzer1.beat_times, analyzer2.beat_times)
        self.assertEqual(analyzer1.loudness_curve, analyzer2.loudness_curve)


if __name__ == "__main__":
    unittest.main()
