"""
Audio & Beat Analysis Module for Video Template Cloner.
Analyzes audio/music files to detect:
- Beat times & tempo (BPM)
- Loudness per frame (RMS envelope resampled to video FPS)
- Peak 'drop' moments (sudden audio energy surges)
- Audio-visual beat correlation
- Local caching to avoid re-analyzing the same audio
"""

import os
import json
import hashlib
import subprocess
import numpy as np

# Try importing librosa; provide clean scipy/numpy fallback if librosa is absent or fails
try:
    import librosa
    HAS_LIBROSA = True
except Exception:
    HAS_LIBROSA = False

from scipy.io import wavfile
from scipy.signal import find_peaks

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

    # Extract mono WAV at target sample rate using ffmpeg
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
    """Extracts beat times, loudness curves, and drop moments from audio."""

    def __init__(self, audio_path: str, fps: float = 30.0, cache_enabled: bool = True):
        self.audio_path = audio_path
        self.fps = fps
        self.cache_enabled = cache_enabled
        self.sr = 22050
        
        # Extracted features
        self.duration = 0.0
        self.tempo = 120.0
        self.beat_times = []
        self.loudness_curve = []  # length = int(duration * fps), values 0.0 to 1.0
        self.drops = []           # timestamps of strong drops/energy surges
        self.onset_strengths = [] # normalized per-frame onset strength
        
        self._analyze()

    def _get_cache_filepath(self) -> str:
        fhash = get_file_hash(self.audio_path)
        return os.path.join(CACHE_DIR, f"audio_analysis_{fhash}_fps{int(self.fps)}.json")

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
                self.loudness_curve = data["loudness_curve"]
                self.drops = data["drops"]
                self.onset_strengths = data.get("onset_strengths", [])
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
                "loudness_curve": self.loudness_curve,
                "drops": self.drops,
                "onset_strengths": self.onset_strengths
            }
            try:
                with open(cache_file, "w", encoding="utf-8") as f:
                    json.dump(data, f, indent=2)
            except Exception:
                pass

    def _analyze_with_librosa(self, wav_path: str):
        """High-precision analysis with librosa."""
        y, sr = librosa.load(wav_path, sr=self.sr)
        self.duration = float(len(y) / sr)
        if self.duration <= 0.01:
            self.duration = 1.0
            y = np.zeros(int(self.sr * self.duration), dtype=np.float32)

        # Beat tracking
        tempo, beat_frames = librosa.beat.beat_track(y=y, sr=sr)
        self.tempo = float(np.atleast_1d(tempo)[0]) if np.atleast_1d(tempo).size > 0 else 120.0
        self.beat_times = [float(t) for t in librosa.frames_to_time(beat_frames, sr=sr)]

        # Loudness (RMS envelope)
        hop_length = int(sr / self.fps)
        rms = librosa.feature.rms(y=y, hop_length=hop_length)[0]
        
        # Normalize RMS to 0.0 - 1.0
        max_rms = float(np.max(rms)) if len(rms) > 0 and np.max(rms) > 0 else 1.0
        norm_rms = (rms / max_rms).tolist()
        
        total_frames = max(1, int(self.duration * self.fps))
        if len(norm_rms) < total_frames:
            norm_rms.extend([0.0] * (total_frames - len(norm_rms)))
        else:
            norm_rms = norm_rms[:total_frames]
        self.loudness_curve = [round(float(v), 4) for v in norm_rms]

        # Onset strength for punch / drop detection
        onset_env = librosa.onset.onset_strength(y=y, sr=sr, hop_length=hop_length)
        max_onset = float(np.max(onset_env)) if len(onset_env) > 0 and np.max(onset_env) > 0 else 1.0
        norm_onset = (onset_env / max_onset).tolist()
        if len(norm_onset) < total_frames:
            norm_onset.extend([0.0] * (total_frames - len(norm_onset)))
        else:
            norm_onset = norm_onset[:total_frames]
        self.onset_strengths = [round(float(v), 4) for v in norm_onset]

        # Detect drops: significant peaks in onset strength or sudden loudness jump
        peaks, props = find_peaks(norm_onset, height=0.6, distance=int(self.fps * 1.5))
        self.drops = [round(float(p / self.fps), 3) for p in peaks]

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

        # Chunk audio by video frame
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

        # Estimate beats based on energy envelope peaks
        arr_rms = np.array(self.loudness_curve)
        diff = np.diff(arr_rms, prepend=arr_rms[0])
        diff = np.maximum(0, diff)
        diff_max = np.max(diff) or 1.0
        self.onset_strengths = [round(float(v / diff_max), 4) for v in diff]
        
        peaks, _ = find_peaks(diff, height=0.3, distance=int(self.fps * 0.35))
        self.beat_times = [round(float(p / self.fps), 3) for p in peaks]
        
        # Estimate tempo from inter-beat intervals
        if len(self.beat_times) >= 2:
            intervals = np.diff(self.beat_times)
            median_interval = np.median(intervals)
            self.tempo = round(float(60.0 / median_interval), 1) if median_interval > 0.1 else 120.0
        else:
            self.tempo = 120.0

        drop_peaks, _ = find_peaks(diff, height=0.7, distance=int(self.fps * 2.0))
        self.drops = [round(float(p / self.fps), 3) for p in drop_peaks]

    def get_beat_factor_at_time(self, t: float, decay_sec: float = 0.25) -> float:
        """
        Returns a value from 1.0 down to 0.0 representing how close time `t` is to a beat,
        with an exponential decay ease-out.
        """
        if not self.beat_times:
            return 0.0
        
        # Find the most recent beat before or at time t
        past_beats = [b for b in self.beat_times if b <= t]
        if not past_beats:
            return 0.0
        
        last_beat = past_beats[-1]
        dt = t - last_beat
        if dt < decay_sec:
            # Exponential ease out
            return float(np.exp(-dt * (4.0 / decay_sec)))
        return 0.0

    def get_loudness_at_time(self, t: float) -> float:
        """Returns normalized loudness at time `t`."""
        frame_idx = int(t * self.fps)
        if 0 <= frame_idx < len(self.loudness_curve):
            return self.loudness_curve[frame_idx]
        return 0.0
