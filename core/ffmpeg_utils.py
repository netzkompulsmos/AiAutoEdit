"""
FFmpeg & FFprobe Path Resolution Utilities.
Ensures ffmpeg and ffprobe are always found on Windows, even if installed
via winget/chocolatey after the parent shell was spawned.
"""

import os
import sys
import shutil
import glob

from typing import Tuple, Optional

def ensure_ffmpeg_in_path() -> Tuple[Optional[str], Optional[str]]:
    """
    Finds ffmpeg and ffprobe, adding their directory to os.environ['PATH']
    if not already present.
    """
    ffmpeg_p = shutil.which("ffmpeg")
    ffprobe_p = shutil.which("ffprobe")

    if ffmpeg_p and ffprobe_p:
        return ffmpeg_p, ffprobe_p

    # 1. Check Windows Registry User and Machine PATH
    if sys.platform == "win32":
        try:
            import winreg
            paths_to_add = []
            
            # User PATH
            try:
                with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Environment") as key:
                    u_path, _ = winreg.QueryValueEx(key, "Path")
                    paths_to_add.extend(u_path.split(";"))
            except Exception:
                pass

            # Machine PATH
            try:
                with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Control\Session Manager\Environment") as key:
                    m_path, _ = winreg.QueryValueEx(key, "Path")
                    paths_to_add.extend(m_path.split(";"))
            except Exception:
                pass

            for p in paths_to_add:
                p_clean = p.strip().strip('"')
                if p_clean and os.path.isdir(p_clean) and p_clean not in os.environ.get("PATH", ""):
                    os.environ["PATH"] = p_clean + os.pathsep + os.environ.get("PATH", "")

            ffmpeg_p = shutil.which("ffmpeg")
            ffprobe_p = shutil.which("ffprobe")
            if ffmpeg_p and ffprobe_p:
                return ffmpeg_p, ffprobe_p
        except Exception:
            pass

    # 2. Search common WinGet and local directories
    local_app_data = os.environ.get("LOCALAPPDATA", "")
    candidates = [
        os.path.join(local_app_data, "Microsoft", "WinGet", "Packages"),
        r"C:\Program Files\ffmpeg*\bin",
        r"C:\ffmpeg*\bin"
    ]

    for cand_pattern in candidates:
        matches = glob.glob(os.path.join(cand_pattern, "**", "ffmpeg.exe"), recursive=True)
        for m in matches:
            d = os.path.dirname(m)
            ffprobe_cand = os.path.join(d, "ffprobe.exe")
            if os.path.exists(ffprobe_cand):
                os.environ["PATH"] = d + os.pathsep + os.environ.get("PATH", "")
                return m, ffprobe_cand

    return shutil.which("ffmpeg"), shutil.which("ffprobe")


# Run resolution immediately on module import
ensure_ffmpeg_in_path()
