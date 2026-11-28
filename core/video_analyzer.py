"""
Compatibility wrapper for video analysis.
Routes to core.analyze.analyze_reference_video.
"""

from core.analyze import (
    analyze_reference_video,
    run_ffprobe,
    extract_reference_frames,
    detect_scenes,
    extract_color_palette,
    estimate_camera_motion
)

# Alias for older callers
extract_contact_sheet_frames = extract_reference_frames
