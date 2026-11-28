"""
Lyrics Processor Module for Video Template Cloner.
Features:
- Automatic local transcription with faster-whisper (tiny / base / small / medium).
- Optional vocal isolation using Demucs (htdemucs --two-stems=vocals).
- Intelligent word grouping into 3-8 word display lines based on pauses and punctuation.
- Backing vocal preservation (in parentheses).
- Hallucination suppression (drops >3x duplicate lines, silences, and video junk).
- Low-confidence scoring (marked for visual warning).
- Instrumental detection.
- Audio transcript caching (.cache_audio/<hash>.lyrics.json).
- LRC and plain-text lyrics file parsing.
- Prominently surfaces the mandatory copyright warning:
  "WARNING: Only use songs you have the right to use."
"""

import os
import re
import sys
import json
import hashlib
import tempfile
import subprocess
from typing import List, Dict, Any, Optional, Tuple

# Compatibility patch for PyAV 14+ with faster-whisper (removes deprecated metadata_errors kwarg)
try:
    import av
    if hasattr(av, "open"):
        _orig_av_open = av.open
        def _safe_av_open(*args, **kwargs):
            kwargs.pop("metadata_errors", None)
            return _orig_av_open(*args, **kwargs)
        av.open = _safe_av_open
except Exception:
    pass

COPYRIGHT_WARNING = "WARNING: Only use songs you have the right to use."

CACHE_DIR = os.path.abspath(".cache_audio")

# Common Whisper hallucinations in songs and video transcriptions
JUNK_PHRASES = [
    "thanks for watching",
    "thank you for watching",
    "subtitles by",
    "subscribe",
    "please subscribe",
    "like and subscribe",
    "like & subscribe",
    "copyright",
    "all rights reserved",
    "translated by",
    "music playing",
    "[applause]",
    "[music]",
    "(applause)",
    "(music)"
]


class LyricLine:
    def __init__(
        self,
        start: float,
        end: float,
        text: str,
        confidence: float = 1.0,
        low_confidence: bool = False
    ):
        self.start = float(start)
        self.end = float(end)
        self.text = text.strip()
        self.confidence = float(confidence)
        self.low_confidence = bool(low_confidence)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "start": round(self.start, 2),
            "end": round(self.end, 2),
            "text": self.text,
            "confidence": round(self.confidence, 2),
            "low_confidence": self.low_confidence
        }


def compute_file_hash(file_path: str) -> str:
    """Computes a SHA-256 hash for file content."""
    hasher = hashlib.sha256()
    with open(file_path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            hasher.update(chunk)
    return hasher.hexdigest()[:16]


def isolate_vocals_demucs(audio_path: str, cache_dir: str = CACHE_DIR) -> str:
    """
    Runs Demucs (htdemucs --two-stems=vocals) on the song before transcribing.
    Caches the resulting vocals WAV per song file.
    Returns the path to the isolated vocals WAV file.
    """
    os.makedirs(cache_dir, exist_ok=True)
    audio_hash = compute_file_hash(audio_path)
    cached_vocals = os.path.join(cache_dir, f"{audio_hash}_vocals.wav")

    if os.path.exists(cached_vocals) and os.path.getsize(cached_vocals) > 1000:
        return cached_vocals

    print(f"Demucs: Isolating vocals for {os.path.basename(audio_path)} (Note: slow on CPU)...")
    with tempfile.TemporaryDirectory() as tmp_out:
        cmd = [
            sys.executable,
            "-m",
            "demucs.separate",
            "--two-stems=vocals",
            "-n",
            "htdemucs",
            "-o",
            tmp_out,
            audio_path
        ]
        try:
            res = subprocess.run(cmd, capture_output=True, text=True, check=True)
        except Exception as e:
            print(f"Demucs vocal isolation failed: {e}. Falling back to raw audio.")
            return audio_path

        # Demucs outputs to: <tmp_out>/htdemucs/<track_stem>/vocals.wav
        track_stem = os.path.splitext(os.path.basename(audio_path))[0]
        vocals_file = os.path.join(tmp_out, "htdemucs", track_stem, "vocals.wav")
        if not os.path.exists(vocals_file):
            # Search for any vocals.wav in tmp_out
            found = False
            for root, _, files in os.walk(tmp_out):
                if "vocals.wav" in files:
                    vocals_file = os.path.join(root, "vocals.wav")
                    found = True
                    break
            if not found:
                print("Demucs vocals.wav not found in output. Falling back to raw audio.")
                return audio_path

        # Save to cache
        import shutil
        shutil.copyfile(vocals_file, cached_vocals)
        print(f"Demucs vocal isolation complete. Cached at: {cached_vocals}")
        return cached_vocals


class LyricsProcessor:
    """Parses, transcribes, cleans, and manages song lyrics with time synchronization."""

    def __init__(self):
        self.warning = COPYRIGHT_WARNING

    @staticmethod
    def parse_lyrics_file(file_path: str, total_duration: float = 30.0) -> List[Dict[str, Any]]:
        """Reads a lyrics file from disk and parses lines."""
        if not os.path.exists(file_path):
            return []
        with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
            content = f.read()
        return LyricsProcessor.parse_lyrics_text(content, total_duration=total_duration)

    @staticmethod
    def parse_lyrics_text(text: str, total_duration: float = 30.0) -> List[Dict[str, Any]]:
        """
        Parses lyric lines from string. Supports:
        1) 'seconds | line text' (e.g. '12.5 | Line text')
        2) '[mm:ss.xx] line text' (Standard LRC format)
        3) Plain text lines (evenly distributed across song duration)
        """
        raw_lines = [l.strip() for l in text.strip().splitlines() if l.strip()]
        if not raw_lines:
            return []

        timestamped_lines = []
        is_timestamped = False

        # Regex for [01:23.45] or [1:23]
        lrc_regex = re.compile(r"^\[(\d+):(\d+(?:\.\d+)?)\](.*)$")
        # Regex for '12.5 | text' or '12.5 - text' or '12.5 : text'
        sec_regex = re.compile(r"^(\d+(?:\.\d+)?)\s*(?:\||-|:)\s*(.*)$")

        for line in raw_lines:
            # Check LRC
            m_lrc = lrc_regex.match(line)
            if m_lrc:
                mins = float(m_lrc.group(1))
                secs = float(m_lrc.group(2))
                start_t = mins * 60.0 + secs
                lyric_content = m_lrc.group(3).strip()
                timestamped_lines.append((start_t, lyric_content))
                is_timestamped = True
                continue

            # Check seconds | line
            m_sec = sec_regex.match(line)
            if m_sec:
                start_t = float(m_sec.group(1))
                lyric_content = m_sec.group(2).strip()
                timestamped_lines.append((start_t, lyric_content))
                is_timestamped = True
                continue

            timestamped_lines.append((None, line))

        if is_timestamped:
            parsed = []
            valid_items = [(t, l) for t, l in timestamped_lines if t is not None]
            for i, (start_t, line_text) in enumerate(valid_items):
                if i + 1 < len(valid_items):
                    end_t = valid_items[i + 1][0]
                else:
                    end_t = min(total_duration, start_t + 4.5)
                parsed.append(LyricLine(start_t, max(start_t + 0.5, end_t), line_text).to_dict())
            return parsed

        # Plain lines fallback: distribute evenly from 8% to 92% of duration
        start_offset = min(2.0, total_duration * 0.08)
        available_time = max(1.0, total_duration - start_offset - 2.0)
        line_duration = available_time / len(raw_lines)

        parsed = []
        for i, line_text in enumerate(raw_lines):
            st = start_offset + (i * line_duration)
            et = st + line_duration
            parsed.append(LyricLine(st, et, line_text).to_dict())
        return parsed

    @staticmethod
    def _group_words_into_lines(words: List[Any], segment_avg_logprob: float = 0.0) -> List[Dict[str, Any]]:
        """
        Groups word-level timestamps into display lines of 3-8 words
        using pauses between words (> 0.4s) and punctuation.
        Preserves backing vocals in parentheses.
        Calculates confidence and flags low-confidence lines.
        """
        if not words:
            return []

        lines: List[Dict[str, Any]] = []
        current_words: List[Any] = []

        def flush_current_line():
            nonlocal current_words
            if not current_words:
                return
            start_t = current_words[0].start
            end_t = current_words[-1].end
            text = " ".join(w.word.strip() for w in current_words).strip()
            
            # Clean up whitespace around parentheses
            text = re.sub(r'\(\s+', '(', text)
            text = re.sub(r'\s+\)', ')', text)

            probs = [getattr(w, "probability", 0.8) for w in current_words]
            avg_prob = sum(probs) / max(1, len(probs)) if probs else 0.8
            is_low = (avg_prob < 0.5) or (segment_avg_logprob < -1.0)

            if text and end_t > start_t:
                lines.append(
                    LyricLine(
                        start=start_t,
                        end=max(start_t + 0.4, end_t),
                        text=text,
                        confidence=avg_prob,
                        low_confidence=is_low
                    ).to_dict()
                )
            current_words = []

        for i, word in enumerate(words):
            word_str = word.word.strip()
            if not word_str:
                continue

            if current_words:
                prev_word = current_words[-1]
                pause = word.start - prev_word.end
                prev_text = prev_word.word.strip()
                has_punct = bool(re.search(r'[,.?!;:]$', prev_text))

                # Split conditions:
                # 1. Audible pause (> 0.42s)
                # 2. Punctuation with at least 3 words in current line
                # 3. Maximum length threshold (7+ words with micro pause or 8 words)
                # 4. Long silence gap (> 1.2s)
                should_split = False
                if pause > 0.42:
                    should_split = True
                elif has_punct and len(current_words) >= 3:
                    should_split = True
                elif len(current_words) >= 7 and (pause > 0.25 or has_punct):
                    should_split = True
                elif len(current_words) >= 8:
                    should_split = True

                if should_split:
                    flush_current_line()

            current_words.append(word)

        flush_current_line()
        return lines

    @staticmethod
    def _clean_hallucinations(lines: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Removes hallucinated or junk lines:
        - Drops identical lines repeating more than 3 times in a row.
        - Filters typical YouTube/video junk ('thanks for watching', 'subtitles by', etc.).
        - Filters empty or unreasonable duration lines.
        """
        if not lines:
            return []

        cleaned: List[Dict[str, Any]] = []
        repeat_count = 0
        last_norm = ""

        for item in lines:
            raw_text = item["text"]
            norm_text = re.sub(r'[^a-zA-Z0-9\s]', '', raw_text).lower().strip()

            # 1. Check junk boilerplate
            is_junk = False
            for junk in JUNK_PHRASES:
                if junk in norm_text:
                    is_junk = True
                    break
            if is_junk:
                continue

            # 2. Silence / absurd duration check (> 12s with < 3 words)
            words = raw_text.split()
            dur = item["end"] - item["start"]
            if dur > 12.0 and len(words) < 3:
                continue

            # 3. Repetition filter (> 3 identical lines in a row)
            if norm_text == last_norm and norm_text != "":
                repeat_count += 1
                if repeat_count > 3:
                    continue
            else:
                repeat_count = 1
                last_norm = norm_text

            cleaned.append(item)

        return cleaned

    @classmethod
    def transcribe_audio_whisper(
        cls,
        audio_path: str,
        model_size: str = "small",
        language: Optional[str] = "auto",
        isolate_vocals: bool = False,
        force_recompute: bool = False
    ) -> Dict[str, Any]:
        """
        Transcribes sung vocals from the audio file using local faster-whisper.
        Caches result in .cache_audio/<hash>_<model>_<lang>_<vocals>.lyrics.json.
        Returns:
            {
                "lyrics": [ {"start": float, "end": float, "text": str, "confidence": float, "low_confidence": bool}, ... ],
                "is_instrumental": bool,
                "language": str,
                "cached": bool
            }
        """
        if not os.path.exists(audio_path):
            raise FileNotFoundError(f"Audio file not found: {audio_path}")

        os.makedirs(CACHE_DIR, exist_ok=True)
        audio_hash = compute_file_hash(audio_path)
        lang_key = (language or "auto").lower()
        vocals_key = "demucs" if isolate_vocals else "raw"
        cache_file = os.path.join(
            CACHE_DIR,
            f"{audio_hash}_{model_size}_{lang_key}_{vocals_key}.lyrics.json"
        )
        standard_cache_file = os.path.join(CACHE_DIR, f"{audio_hash}.lyrics.json")

        # Check cache unless force recompute requested
        if not force_recompute:
            target_cache = cache_file if os.path.exists(cache_file) else standard_cache_file
            if os.path.exists(target_cache):
                try:
                    with open(target_cache, "r", encoding="utf-8") as f:
                        cached_data = json.load(f)
                    cached_data["cached"] = True
                    print(f"Loaded cached transcript: {os.path.basename(target_cache)} ({len(cached_data.get('lyrics', []))} lines)")
                    return cached_data
                except Exception as e:
                    print(f"Cache read error: {e}. Recomputing transcript...")

        # Optional vocal isolation with Demucs
        transcribe_target = audio_path
        if isolate_vocals:
            try:
                transcribe_target = isolate_vocals_demucs(audio_path, cache_dir=CACHE_DIR)
            except Exception as e:
                print(f"Vocal isolation step failed ({e}), continuing with raw audio.")

        try:
            from faster_whisper import WhisperModel
        except ImportError:
            raise ImportError(
                "faster-whisper is not installed. Install it with: pip install faster-whisper"
            )

        print(f"faster-whisper: Loading '{model_size}' model locally (device=cpu, compute_type=int8)...")
        model = WhisperModel(model_size, device="cpu", compute_type="int8")

        lang_param = None if (not language or language == "auto") else language

        print(f"faster-whisper: Transcribing '{os.path.basename(audio_path)}' (language={lang_param or 'auto-detect'})...")
        segments_gen, info = model.transcribe(
            transcribe_target,
            beam_size=5,
            word_timestamps=True,
            vad_filter=True,
            condition_on_previous_text=False,
            language=lang_param
        )

        all_lines: List[Dict[str, Any]] = []
        detected_language = getattr(info, "language", lang_param or "en")

        for segment in segments_gen:
            words = getattr(segment, "words", None)
            avg_logprob = getattr(segment, "avg_logprob", 0.0)
            if words:
                grouped = cls._group_words_into_lines(words, segment_avg_logprob=avg_logprob)
                all_lines.extend(grouped)
            elif segment.text.strip():
                # Segment without word timestamps fallback
                all_lines.append(
                    LyricLine(
                        start=segment.start,
                        end=segment.end,
                        text=segment.text.strip(),
                        confidence=0.8,
                        low_confidence=(avg_logprob < -1.0)
                    ).to_dict()
                )

        cleaned_lyrics = cls._clean_hallucinations(all_lines)
        is_instrumental = len(cleaned_lyrics) == 0

        result = {
            "lyrics": cleaned_lyrics,
            "is_instrumental": is_instrumental,
            "language": detected_language,
            "cached": False
        }

        # Cache result
        try:
            with open(cache_file, "w", encoding="utf-8") as f:
                json.dump(result, f, indent=2, ensure_ascii=False)
            with open(standard_cache_file, "w", encoding="utf-8") as f:
                json.dump(result, f, indent=2, ensure_ascii=False)
        except Exception as e:
            print(f"Warning: Failed to write lyrics cache: {e}")

        return result

    @staticmethod
    def shift_lyrics(lyrics: List[Dict[str, Any]], shift_seconds: float) -> List[Dict[str, Any]]:
        """Shifts all start and end timestamps by shift_seconds, clamping to 0.0."""
        shifted = []
        for item in lyrics:
            c = item.copy()
            c["start"] = max(0.0, round(float(c["start"]) + shift_seconds, 2))
            c["end"] = max(c["start"] + 0.2, round(float(c["end"]) + shift_seconds, 2))
            shifted.append(c)
        return shifted

    @staticmethod
    def get_active_lyric(lyrics: List[Dict[str, Any]], t: float) -> Tuple[Optional[str], Optional[str], float]:
        """
        Given current playback time t, returns:
        (current_line_text, previous_line_text, line_progress_0_to_1)
        """
        if not lyrics:
            return None, None, 0.0

        for i, item in enumerate(lyrics):
            start = item["start"]
            end = item["end"]
            if start <= t < end:
                curr_text = item["text"]
                prev_text = lyrics[i - 1]["text"] if i > 0 else None
                dur = max(0.001, end - start)
                prog = min(1.0, max(0.0, (t - start) / dur))
                return curr_text, prev_text, prog

        # Between lines: show the most recently completed line as previous
        for i in range(len(lyrics) - 1, -1, -1):
            if t >= lyrics[i]["end"]:
                return None, lyrics[i]["text"], 1.0

        return None, None, 0.0
