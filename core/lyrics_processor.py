"""
Lyrics Processor Module for Video Template Cloner.
Rules:
- Never invent or fabricate lyrics.
- Loads user-provided lyrics.txt (supports 'seconds | line', '[mm:ss.xx] line', or plain lines).
- Offers optional automatic audio transcription with faster-whisper if installed.
- Prominently surfaces the mandatory copyright warning:
  'WARNING: Only use songs and lyrics you have the right to use.'
"""

import os
import re
from typing import List, Dict, Any, Optional, Tuple

COPYRIGHT_WARNING = "WARNING: Only use songs and lyrics you have the right to use."


class LyricLine:
    def __init__(self, start: float, end: float, text: str):
        self.start = float(start)
        self.end = float(end)
        self.text = text.strip()

    def to_dict(self) -> Dict[str, Any]:
        return {
            "start": round(self.start, 2),
            "end": round(self.end, 2),
            "text": self.text
        }


class LyricsProcessor:
    """Parses and manages song lyrics and time synchronization."""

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
        1) 'seconds | line text' (e.g. '12.5 | I hear the echo')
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

            # If any line has no timestamp, we note it
            timestamped_lines.append((None, line))

        # If timestamped, compute end times
        if is_timestamped:
            parsed = []
            valid_items = [(t, l) for t, l in timestamped_lines if t is not None]
            for i, (start_t, line_text) in enumerate(valid_items):
                if i + 1 < len(valid_items):
                    end_t = valid_items[i + 1][0]
                else:
                    end_t = min(total_duration, start_t + 5.0)
                parsed.append(LyricLine(start_t, max(start_t + 0.5, end_t), line_text).to_dict())
            return parsed

        # Plain lines fallback: distribute evenly from 10% to 90% of duration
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
    def transcribe_audio_whisper(audio_path: str) -> Optional[List[Dict[str, Any]]]:
        """
        Attempts automatic audio transcription using faster-whisper with word-level timestamps.
        Returns parsed lyric items, or None if faster-whisper is not installed.
        """
        try:
            from faster_whisper import WhisperModel
        except ImportError:
            return None

        # Load tiny/base model for fast local inference
        model = WhisperModel("base", device="cpu", compute_type="int8")
        segments, info = model.transcribe(audio_path, beam_size=3, word_timestamps=True)

        results = []
        for segment in segments:
            text = segment.text.strip()
            if text:
                results.append(LyricLine(segment.start, segment.end, text).to_dict())

        return results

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
                dur = max(0.1, end - start)
                prog = (t - start) / dur
                prev_text = lyrics[i - 1]["text"] if i > 0 else None
                return item["text"], prev_text, float(prog)

        # Before first lyric
        if t < lyrics[0]["start"]:
            return None, None, 0.0

        # After last lyric
        return lyrics[-1]["text"], (lyrics[-2]["text"] if len(lyrics) > 1 else None), 1.0



