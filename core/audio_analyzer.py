"""
Audio Analyzer Module for Video Template Cloner.
Extracts tempo, beat times, onset envelopes, and multi-band FFT audio spectrums
with attack/release temporal smoothing and caching.
"""

import os
import json
import hashlib
import subprocess
import numpy as np
from typing import Dict, Any, List, Optional
from scipy.io import wavfile
from scipy.signal import find_peaks

# Optional high-precision librosa import
try:
    import librosa
    HAS_LIBROSA = True
except ImportError:
    HAS_LIBROSA = False

CACHE_DIR = ".cache_audio"


def get_file_hash(filepath: str) -> str:
    """Computes MD5 hash of first 1MB + size of file for fast caching."""
    hasher = hashlib.md5()
    hasher.update(str(os.path.getsize(filepath)).encode("utf-8"))
    with open(filepath, "rb") as f:
        hasher.update(f.read(1024 * 1024))
    return hasher.hexdigest()


def extract_wav_from_media(media_path: str, target_sr: int = 22050) -> str:
    """
    Extracts audio from any media (video or audio file) to a temporary 16-bit mono WAV
    using ffmpeg. Returns path to the extracted WAV file.
    """
    os.makedirs(CACHE_DIR, exist_ok=True)
    fhash = get_file_hash(media_path)
    wav_path = os.path.join(CACHE_DIR, f"{fhash}_{target_sr}.wav")
    
    if os.path.exists(wav_path) and os.path.getsize(wav_path) > 100:
        return wav_path

    cmd = [
        "ffmpeg", "-y", "-i", media_path,
        "-vn", "-acodec", "pcm_s16le",
        "-ar", str(target_sr), "-ac", "1",
        wav_path
    ]
    res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if res.returncode != 0 or not os.path.exists(wav_path):
        raise RuntimeError(f"FFmpeg failed to extract audio from {media_path}: {res.stderr.decode('utf-8', errors='ignore')}")
    
    return wav_path


class AudioAnalyzer:
    """
    High-precision audio analysis:
    - Beat tracking & tempo estimation
    - Multi-band FFT spectral bands (48 bands) with attack/release smoothing
    - Loudness envelope
    - Beat punch with attack (60ms) and release (280ms)
    - Drop detection with cooldown
    """

    NUM_SPECTRUM_BANDS = 48

    def __init__(self, audio_path: str, fps: float = 30.0, cache_enabled: bool = True):
        self.audio_path = audio_path
        self.fps = fps
        self.cache_enabled = cache_enabled
        self.sr = 22050
        
        # Extracted features
        self.duration = 0.0
        self.tempo = 120.0
        self.beat_times: List[float] = []
        self.strong_beats: List[float] = []
        self.loudness_curve: List[float] = []      # length = int(duration * fps), values 0.0 to 1.0
        self.drops: List[float] = []               # timestamps of strong drops/energy surges
        self.onset_strengths: List[float] = []     # normalized per-frame onset strength
        self.spectrum_matrix: List[List[float]] = []  # [num_frames][48 bands], values 0.0 to 1.0
        
        self._analyze()

    def _get_cache_filepath(self) -> str:
        fhash = get_file_hash(self.audio_path)
        return os.path.join(CACHE_DIR, f"audio_v2_{fhash}_fps{int(self.fps)}.json")

    def _analyze(self):
        """Runs or loads cached analysis."""
        os.makedirs(CACHE_DIR, exist_ok=True)
        cache_file = self._get_cache_filepath()

        if self.cache_enabled and os.path.exists(cache_file):
            try:
                with open(cache_file, "r", encoding="utf-8") as f:
                    data = json.load(f)
                self.duration = data["duration"]
                self.tempo = data["tempo"]
                self.beat_times = data["beat_times"]
                self.strong_beats = data.get("strong_beats", self.beat_times)
                self.loudness_curve = data["loudness_curve"]
                self.drops = data["drops"]
                self.onset_strengths = data.get("onset_strengths", [])
                self.spectrum_matrix = data.get("spectrum_matrix", [])
                if len(self.spectrum_matrix) >= max(1, int(self.duration * self.fps)):
                    return
            except Exception:
                pass  # Corrupted cache, re-run

        # Extract WAV
        wav_path = extract_wav_from_media(self.audio_path, target_sr=self.sr)

        if HAS_LIBROSA:
            self._analyze_with_librosa(wav_path)
        else:
            self._analyze_with_scipy(wav_path)

        # Cache results
        if self.cache_enabled:
            data = {
                "duration": self.duration,
                "tempo": self.tempo,
                "beat_times": self.beat_times,
                "strong_beats": self.strong_beats,
                "loudness_curve": self.loudness_curve,
                "drops": self.drops,
                "onset_strengths": self.onset_strengths,
                "spectrum_matrix": self.spectrum_matrix
            }
            try:
                with open(cache_file, "w", encoding="utf-8") as f:
                    json.dump(data, f)
            except Exception:
                pass

    def _analyze_with_librosa(self, wav_path: str):
        """High-precision analysis with librosa."""
        y, sr = librosa.load(wav_path, sr=self.sr)
        self.duration = float(len(y) / sr)
        if self.duration <= 0.01:
            self.duration = 1.0
            y = np.zeros(int(self.sr * self.duration), dtype=np.float32)

        total_frames = max(1, int(self.duration * self.fps))
        hop_length = int(sr / self.fps)

        # Beat tracking
        try:
            tempo, beat_frames = librosa.beat.beat_track(y=y, sr=sr)
            self.tempo = float(np.atleast_1d(tempo)[0]) if np.atleast_1d(tempo).size > 0 else 120.0
            self.beat_times = [round(float(t), 3) for t in librosa.frames_to_time(beat_frames, sr=sr)]
        except Exception:
            self.tempo = 120.0
            self.beat_times = []

        # Loudness (RMS envelope)
        rms = librosa.feature.rms(y=y, hop_length=hop_length)[0]
        max_rms = float(np.max(rms)) if len(rms) > 0 and np.max(rms) > 0 else 1.0
        norm_rms = (rms / max_rms).tolist()
        if len(norm_rms) < total_frames:
            norm_rms.extend([0.0] * (total_frames - len(norm_rms)))
        else:
            norm_rms = norm_rms[:total_frames]
        self.loudness_curve = [round(float(v), 4) for v in norm_rms]

        # Onset strength
        onset_env = librosa.onset.onset_strength(y=y, sr=sr, hop_length=hop_length)
        max_onset = float(np.max(onset_env)) if len(onset_env) > 0 and np.max(onset_env) > 0 else 1.0
        norm_onset = (onset_env / max_onset).tolist()
        if len(norm_onset) < total_frames:
            norm_onset.extend([0.0] * (total_frames - len(norm_onset)))
        else:
            norm_onset = norm_onset[:total_frames]
        self.onset_strengths = [round(float(v), 4) for v in norm_onset]

        # Filter strong beats (onset strength > 0.35 and minimum spacing 0.28s)
        self.strong_beats = self._filter_cooldown_beats(self.beat_times, self.onset_strengths, min_gap_sec=0.28)

        # Detect major drops: significant onset peaks with at least 2.0s cooldown
        peaks, _ = find_peaks(norm_onset, height=0.65, distance=int(self.fps * 2.0))
        self.drops = [round(float(p / self.fps), 3) for p in peaks]

        # Multi-band Mel Spectrogram (48 bands)
        try:
            melspec = librosa.feature.melspectrogram(
                y=y, sr=sr,
                n_fft=2048,
                hop_length=hop_length,
                n_mels=self.NUM_SPECTRUM_BANDS,
                fmin=35,
                fmax=10000
            )
            # Convert to log amplitude (dB)
            melspec_db = librosa.power_to_db(melspec, ref=np.max)
            # Normalize between 0.0 and 1.0 (assuming -60dB noise floor)
            melspec_norm = np.clip((melspec_db + 60.0) / 60.0, 0.0, 1.0)
            self.spectrum_matrix = self._apply_attack_release_smoothing(melspec_norm.T, total_frames)
        except Exception:
            self._fallback_spectrum(total_frames)

    def _analyze_with_scipy(self, wav_path: str):
        """Fallback analysis using scipy & numpy."""
        sr, y = wavfile.read(wav_path)
        if y.ndim > 1:
            y = y[:, 0]
        y = y.astype(np.float32)
        max_val = np.max(np.abs(y)) or 1.0
        y = y / max_val
        
        self.duration = float(len(y) / sr)
        if self.duration <= 0.01:
            self.duration = 1.0
            y = np.zeros(int(sr * self.duration), dtype=np.float32)

        samples_per_frame = int(sr / self.fps)
        total_frames = max(1, int(self.duration * self.fps))
        
        rms_vals = []
        for i in range(total_frames):
            start = i * samples_per_frame
            end = min(len(y), (i + 1) * samples_per_frame)
            if start < len(y):
                chunk = y[start:end]
                rms = np.sqrt(np.mean(chunk**2)) if len(chunk) > 0 else 0.0
            else:
                rms = 0.0
            rms_vals.append(rms)

        max_rms = max(rms_vals) if rms_vals and max(rms_vals) > 0 else 1.0
        self.loudness_curve = [round(float(v / max_rms), 4) for v in rms_vals]

        arr_rms = np.array(self.loudness_curve)
        diff = np.diff(arr_rms, prepend=arr_rms[0])
        diff = np.maximum(0, diff)
        diff_max = np.max(diff) or 1.0
        self.onset_strengths = [round(float(v / diff_max), 4) for v in diff]
        
        peaks, _ = find_peaks(diff, height=0.3, distance=int(self.fps * 0.35))
        self.beat_times = [round(float(p / self.fps), 3) for p in peaks]
        self.strong_beats = self._filter_cooldown_beats(self.beat_times, self.onset_strengths, min_gap_sec=0.28)
        
        if len(self.beat_times) >= 2:
            intervals = np.diff(self.beat_times)
            median_interval = np.median(intervals)
            self.tempo = round(float(60.0 / median_interval), 1) if median_interval > 0.1 else 120.0
        else:
            self.tempo = 120.0

        drop_peaks, _ = find_peaks(diff, height=0.7, distance=int(self.fps * 2.0))
        self.drops = [round(float(p / self.fps), 3) for p in drop_peaks]
        self._fallback_spectrum(total_frames)

    def _filter_cooldown_beats(self, beat_times: List[float], onsets: List[float], min_gap_sec: float = 0.28) -> List[float]:
        """Limits frequency of beat hits to prevent visual chaos."""
        filtered = []
        last_t = -10.0
        for b in beat_times:
            if b - last_t >= min_gap_sec:
                # Check if onset at this time is meaningful
                f_idx = min(len(onsets) - 1, max(0, int(b * self.fps)))
                if not onsets or onsets[f_idx] > 0.15:
                    filtered.append(b)
                    last_t = b
        return filtered

    def _apply_attack_release_smoothing(self, frames_spectrum: np.ndarray, target_length: int) -> List[List[float]]:
        """
        Applies asymmetric temporal ballistics:
        - Fast attack (0.65) so bars rise instantly with drum/vocal energy.
        - Gentle release (0.18) so bars glide down smoothly.
        """
        smoothed = []
        n_frames, n_bands = frames_spectrum.shape
        prev = np.zeros(n_bands, dtype=np.float32)

        attack_coeff = 0.65
        release_coeff = 0.18

        for i in range(target_length):
            if i < n_frames:
                target = frames_spectrum[i]
            else:
                target = np.zeros(n_bands, dtype=np.float32)

            curr = np.where(
                target > prev,
                prev + attack_coeff * (target - prev),
                prev - release_coeff * (prev - target)
            )
            curr = np.clip(curr, 0.0, 1.0)
            prev = curr
            smoothed.append([round(float(v), 3) for v in curr])

        return smoothed

    def _fallback_spectrum(self, total_frames: int):
        """Simulates smooth multi-band spectral bands from loudness curve."""
        spec = []
        prev = np.zeros(self.NUM_SPECTRUM_BANDS, dtype=np.float32)
        for i in range(total_frames):
            loud = self.loudness_curve[i] if i < len(self.loudness_curve) else 0.2
            # Create a curved spectral distribution (bass heavy, roll off highs)
            bands = np.zeros(self.NUM_SPECTRUM_BANDS, dtype=np.float32)
            for b in range(self.NUM_SPECTRUM_BANDS):
                freq_factor = 1.0 - (b / self.NUM_SPECTRUM_BANDS) * 0.45
                noise = 0.85 + 0.3 * np.sin(i * 0.3 + b * 0.5)
                bands[b] = np.clip(loud * freq_factor * noise, 0.05, 1.0)

            # Attack / release
            curr = np.where(bands > prev, prev + 0.6 * (bands - prev), prev - 0.18 * (prev - bands))
            prev = curr
            spec.append([round(float(v), 3) for v in curr])
        self.spectrum_matrix = spec

    def get_spectrum_at_time(self, t: float) -> List[float]:
        """Returns 48 normalized FFT band values for current time t."""
        f_idx = int(round(t * self.fps))
        if 0 <= f_idx < len(self.spectrum_matrix):
            return self.spectrum_matrix[f_idx]
        if self.spectrum_matrix:
            return self.spectrum_matrix[-1]
        return [0.2] * self.NUM_SPECTRUM_BANDS

    def get_beat_factor_at_time(self, t: float, decay_sec: float = 0.25) -> float:
        """Original beat decay factor (for backward compatibility)."""
        if not self.beat_times:
            return 0.0
        past_beats = [b for b in self.beat_times if b <= t]
        if not past_beats:
            return 0.0
        last_beat = past_beats[-1]
        dt = t - last_beat
        if dt < decay_sec:
            return float(np.exp(-dt * (4.0 / decay_sec)))
        return 0.0

    def get_beat_punch_at_time(self, t: float, attack_sec: float = 0.06, release_sec: float = 0.28) -> float:
        """
        Asymmetric beat punch:
        - Attack ramp over 60ms (0.0 -> 1.0)
        - Exponential release decay over 280ms (1.0 -> 0.0)
        Returns a factor from 0.0 to 1.0.
        """
        beats = self.strong_beats if self.strong_beats else self.beat_times
        if not beats:
            return 0.0

        best_punch = 0.0
        for b in beats:
            dt = t - b
            # Attack phase (just before the beat)
            if -attack_sec <= dt < 0:
                ramp = (dt + attack_sec) / attack_sec
                punch = float(ramp ** 2)
                best_punch = max(best_punch, punch)
            # Release phase (just after the beat)
            elif 0 <= dt <= release_sec:
                decay = np.exp(-dt * (4.2 / release_sec))
                punch = float(decay)
                best_punch = max(best_punch, punch)

        return float(np.clip(best_punch, 0.0, 1.0))

    def get_loudness_at_time(self, t: float) -> float:
        """Returns normalized loudness at time `t`."""
        frame_idx = int(t * self.fps)
        if 0 <= frame_idx < len(self.loudness_curve):
            return self.loudness_curve[frame_idx]
        return 0.0
