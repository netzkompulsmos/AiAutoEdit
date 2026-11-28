"""
Visual Effects & Building Blocks for Video Template Cloner.
Implements the 10 core modular building blocks using Pillow, OpenCV, and NumPy:
1. beat_zoom: quick zoom punch on each strong beat, easing back smoothly.
2. camera_sway: slow zoom in/out and ±6° 3D-like tilt via cv2.warpPerspective.
3. glow_pulse: glow bloom and brightness following loudness.
4. rgb_split_glitch: chromatic RGB channel offset on beats and lyric changes.
5. film_grain & vignette: procedural temporal noise overlay and edge darkening.
6. typing_text: letters pop in one by one with a blinking or steady caret.
7. lyric_lines: one line at a time, centered, with a ghost copy of the previous line fading out.
8. player_card: floating music player card (cover thumbnail, title, artist, progress bar with elapsed/remaining time, control icons, animated reactive waveform).
9. search_screen_intro: app-style search page with typing search bar that the camera zooms into.
10. photo_background: dark, blurred, vignetted version of the photo with slow pan/zoom.
"""

import math
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from typing import Tuple, List, Optional, Dict, Any


# ---------------------------------------------------------------------------
# Font Helper
# ---------------------------------------------------------------------------
def get_font(size: int = 40, bold: bool = False, mono: bool = False) -> ImageFont.ImageFont:
    """Safely loads standard Windows/system font or fallback default PIL font."""
    font_names = []
    if mono:
        font_names = ["consola.ttf", "cour.ttf", "DejaVuSansMono.ttf"]
    elif bold:
        font_names = ["arialbd.ttf", "segoeuib.ttf", "helvetica.ttf", "DejaVuSans-Bold.ttf"]
    else:
        font_names = ["arial.ttf", "segoeui.ttf", "helvetica.ttf", "DejaVuSans.ttf"]
    
    # Try Windows font directory
    win_fonts = os.environ.get("WINDIR", "C:\\Windows") + "\\Fonts"
    for name in font_names:
        p = os.path.join(win_fonts, name)
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, size)
            except Exception:
                pass
        try:
            return ImageFont.truetype(name, size)
        except Exception:
            pass

    try:
        return ImageFont.load_default(size=size)
    except TypeError:
        return ImageFont.load_default()


import os


# ---------------------------------------------------------------------------
# 1. BEAT ZOOM
# ---------------------------------------------------------------------------
def apply_beat_zoom(img_np: np.ndarray, beat_factor: float, max_zoom: float = 1.15) -> np.ndarray:
    """
    Applies a punch zoom centered on the image that scales up to max_zoom
    proportional to beat_factor (1.0 = peak hit, 0.0 = resting state).
    """
    if beat_factor <= 0.001:
        return img_np

    zoom = 1.0 + (max_zoom - 1.0) * float(np.clip(beat_factor, 0.0, 1.0))
    h, w = img_np.shape[:2]
    new_w, new_h = int(w * zoom), int(h * zoom)

    # Resize up
    resized = cv2.resize(img_np, (new_w, new_h), interpolation=cv2.INTER_LINEAR)
    
    # Crop center back to original dimensions
    x1 = (new_w - w) // 2
    y1 = (new_h - h) // 2
    cropped = resized[y1:y1 + h, x1:x1 + w]
    return cropped


# ---------------------------------------------------------------------------
# 2. CAMERA SWAY (3D Perspective Tilt & Slow Zoom)
# ---------------------------------------------------------------------------
def apply_camera_sway(
    img_np: np.ndarray,
    t: float,
    duration: float,
    max_tilt_deg: float = 6.0,
    sway_speed: float = 1.0
) -> np.ndarray:
    """
    Applies a smooth sinusoidal floating oscillation and ±max_tilt_deg 3D-like
    perspective warp via cv2.warpPerspective.
    """
    h, w = img_np.shape[:2]
    
    # Oscillate angles
    phase = t * sway_speed * 1.2
    pitch = math.sin(phase * 0.7) * (max_tilt_deg * 0.5)  # Tilt up/down
    yaw = math.cos(phase * 0.9) * max_tilt_deg            # Tilt left/right
    slow_zoom = 1.02 + 0.03 * math.sin(phase * 0.5)       # Slow breathing zoom

    # Define 4 source corner points
    src_pts = np.float32([
        [0, 0],
        [w - 1, 0],
        [w - 1, h - 1],
        [0, h - 1]
    ])

    # Offset corners according to perspective tilt and zoom
    # Horizontal shift for yaw (trapezoid effect)
    dx = (yaw / 30.0) * (w * 0.08)
    dy = (pitch / 30.0) * (h * 0.08)
    
    margin_x = (w * (slow_zoom - 1.0)) * 0.5
    margin_y = (h * (slow_zoom - 1.0)) * 0.5

    dst_pts = np.float32([
        [-margin_x + dx, -margin_y + dy],
        [w - 1 + margin_x + dx, -margin_y - dy],
        [w - 1 + margin_x - dx, h - 1 + margin_y + dy],
        [-margin_x - dx, h - 1 + margin_y - dy]
    ])

    matrix = cv2.getPerspectiveTransform(src_pts, dst_pts)
    warped = cv2.warpPerspective(
        img_np, matrix, (w, h),
        borderMode=cv2.BORDER_REFLECT_101,
        flags=cv2.INTER_LINEAR
    )
    return warped


# ---------------------------------------------------------------------------
# 3. GLOW PULSE (Loudness-reactive Bloom)
# ---------------------------------------------------------------------------
def apply_glow_pulse(img_np: np.ndarray, loudness: float, intensity: float = 1.2) -> np.ndarray:
    """
    Creates an additive blurred bloom of highlight regions, scaled by audio loudness (0.0 to 1.0).
    """
    if loudness <= 0.02 or intensity <= 0.0:
        return img_np

    # Downscale for fast Gaussian blur
    h, w = img_np.shape[:2]
    small_w, small_h = max(16, w // 4), max(16, h // 4)
    small = cv2.resize(img_np, (small_w, small_h), interpolation=cv2.INTER_AREA)

    # Extract highlights (> 140)
    gray = cv2.cvtColor(small, cv2.COLOR_BGR2GRAY)
    _, mask = cv2.threshold(gray, 140, 255, cv2.THRESH_TOZERO)
    highlight_img = cv2.bitwise_and(small, small, mask=mask)

    # Blur highlights heavily to create soft glow
    blurred = cv2.GaussianBlur(highlight_img, (25, 25), sigmaX=8, sigmaY=8)
    glow = cv2.resize(blurred, (w, h), interpolation=cv2.INTER_LINEAR)

    # Additive blend scaled by loudness
    boost = float(np.clip(loudness * intensity * 0.65, 0.0, 1.0))
    result = cv2.addWeighted(img_np, 1.0, glow, boost, 0)
    return result


# ---------------------------------------------------------------------------
# 4. RGB SPLIT GLITCH (Chromatic Aberration)
# ---------------------------------------------------------------------------
def apply_rgb_split_glitch(img_np: np.ndarray, glitch_factor: float) -> np.ndarray:
    """
    Shifts the Red channel horizontally/vertically relative to Blue channel,
    simulating an energetic VHS/TikTok chromatic glitch.
    """
    if glitch_factor <= 0.01:
        return img_np

    offset = int(np.clip(glitch_factor * 18, 1, 35))
    h, w = img_np.shape[:2]

    b, g, r = cv2.split(img_np)

    # Shift Red right
    r_shifted = np.zeros_like(r)
    r_shifted[:, offset:] = r[:, :-offset]
    r_shifted[:, :offset] = r[:, :1]

    # Shift Blue left
    b_shifted = np.zeros_like(b)
    b_shifted[:, :-offset] = b[:, offset:]
    b_shifted[:, -offset:] = b[:, -1:]

    glitched = cv2.merge([b_shifted, g, r_shifted])
    return glitched


# ---------------------------------------------------------------------------
# 5. FILM GRAIN & VIGNETTE
# ---------------------------------------------------------------------------
def apply_film_grain_and_vignette(
    img_np: np.ndarray,
    t: float,
    grain_strength: float = 0.07,
    vignette_strength: float = 0.55
) -> np.ndarray:
    """
    Adds dynamic procedural grain noise and a dark radial gradient vignette.
    """
    h, w = img_np.shape[:2]
    float_img = img_np.astype(np.float32)

    # 1. Procedural Noise
    if grain_strength > 0.005:
        # Pseudo-random seed modulated by time for temporal flutter
        seed = int((t * 1000) % 999983)
        rng = np.random.default_rng(seed)
        noise = rng.normal(0, grain_strength * 255.0, (h, w, 1)).astype(np.float32)
        float_img = np.clip(float_img + noise, 0, 255)

    # 2. Radial Vignette
    if vignette_strength > 0.01:
        # Precomputed radial gradient centered at (w/2, h/2)
        y, x = np.ogrid[:h, :w]
        cx, cy = w / 2.0, h / 2.0
        max_dist = math.sqrt(cx**2 + cy**2)
        dist = np.sqrt((x - cx)**2 + (y - cy)**2)
        norm_dist = np.clip(dist / max_dist, 0.0, 1.0)
        
        # Smooth quadratic darkening towards borders
        vignette_mask = 1.0 - (vignette_strength * (norm_dist ** 1.8))
        vignette_mask = np.expand_dims(vignette_mask, axis=2).astype(np.float32)
        float_img = float_img * vignette_mask

    return np.clip(float_img, 0, 255).astype(np.uint8)


# ---------------------------------------------------------------------------
# 6. TYPING TEXT (Typewriter with Caret)
# ---------------------------------------------------------------------------
def draw_typing_text(
    draw: ImageDraw.ImageDraw,
    text: str,
    font: ImageFont.ImageFont,
    xy: Tuple[int, int],
    progress: float,
    fill: Tuple[int, int, int] = (255, 255, 255),
    caret: bool = True,
    t: float = 0.0
) -> Tuple[int, int]:
    """
    Draws text character-by-character based on progress (0.0 to 1.0).
    Renders an active blinking cursor caret at the end.
    """
    p = float(np.clip(progress, 0.0, 1.0))
    char_count = int(round(len(text) * p))
    visible_text = text[:char_count]

    # Draw visible string
    draw.text(xy, visible_text, font=font, fill=fill)

    # Draw caret if enabled
    bbox = font.getbbox(visible_text) if visible_text else (0, 0, 0, font.size)
    text_w = bbox[2] - bbox[0] if visible_text else 0
    text_h = bbox[3] - bbox[1] if visible_text else font.size

    caret_x = xy[0] + text_w + 3
    caret_y = xy[1]

    # Caret blink: 2Hz cycle
    if caret and (math.sin(t * 8.0) > -0.2 or p < 0.99):
        caret_h = text_h
        draw.line(
            [(caret_x, caret_y + 4), (caret_x, caret_y + caret_h + 2)],
            fill=fill,
            width=3
        )

    return (caret_x, caret_y)


# ---------------------------------------------------------------------------
# 7. LYRIC LINES (Active line + Fading Ghost of Previous Line)
# ---------------------------------------------------------------------------
def draw_lyric_lines(
    canvas: Image.Image,
    current_line: str,
    prev_line: str,
    line_progress: float,
    font: ImageFont.ImageFont,
    center_y: int,
    frame_w: int,
    text_color: Tuple[int, int, int] = (255, 255, 255),
    accent_color: Tuple[int, int, int] = (29, 185, 84),
    style: str = "default"
):
    """
    Renders active lyric line centered horizontally at center_y,
    with a previous line fading upward as a ghost copy.
    """
    draw = ImageDraw.Draw(canvas)

    # 1. Ghost previous line (fading out and drifting upwards)
    if prev_line and line_progress < 0.85:
        ghost_alpha = int(180 * (1.0 - (line_progress / 0.85)))
        ghost_y = int(center_y - 75 - (line_progress * 30))
        
        # Render ghost line to an alpha overlay
        ghost_overlay = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
        gdraw = ImageDraw.Draw(ghost_overlay)
        g_bbox = font.getbbox(prev_line)
        gw = g_bbox[2] - g_bbox[0]
        gx = (frame_w - gw) // 2
        g_color = (180, 180, 180, ghost_alpha)
        gdraw.text((gx, ghost_y), prev_line, font=font, fill=g_color)
        canvas.paste(ghost_overlay, (0, 0), ghost_overlay)

    # 2. Current active line
    if current_line:
        # Smooth pop-in scale / brightness
        c_bbox = font.getbbox(current_line)
        cw = c_bbox[2] - c_bbox[0]
        cx = (frame_w - cw) // 2
        
        # Drop shadow for clean legibility
        draw.text((cx + 2, center_y + 2), current_line, font=font, fill=(0, 0, 0, 200))
        draw.text((cx, center_y), current_line, font=font, fill=text_color)


# ---------------------------------------------------------------------------
# 8. PLAYER CARD (Music Player Card with Waveform & Timestamps)
# ---------------------------------------------------------------------------
def draw_player_card(
    canvas: Image.Image,
    photo_thumb: Optional[Image.Image],
    title: str,
    artist: str,
    current_sec: float,
    total_sec: float,
    waveform_vals: List[float],
    card_rect: Tuple[int, int, int, int],  # (x1, y1, x2, y2)
    accent_color: Tuple[int, int, int] = (29, 185, 84),
    theme: str = "glass_dark"
):
    """
    Draws a music-player card with:
    - Rounded frosted card body
    - Album/photo cover artwork
    - Song title & artist
    - Live progress bar with elapsed (0:15) and remaining (-2:45)
    - Playback control icons (play/pause, skip)
    - Dynamic animated audio waveform bars
    """
    draw = ImageDraw.Draw(canvas)
    x1, y1, x2, y2 = card_rect
    card_w = x2 - x1
    card_h = y2 - y1

    # 1. Card Background with Rounded Corners
    card_bg = Image.new("RGBA", (card_w, card_h), (18, 18, 22, 220))
    # Border stroke
    bg_draw = ImageDraw.Draw(card_bg)
    bg_draw.rounded_rectangle([(0, 0), (card_w - 1, card_h - 1)], radius=24, outline=(70, 70, 85, 200), width=2)
    canvas.paste(card_bg, (x1, y1), card_bg)

    # 2. Album Thumbnail
    thumb_size = int(card_h * 0.72)
    thumb_x = x1 + 24
    thumb_y = y1 + (card_h - thumb_size) // 2

    if photo_thumb:
        thumb = photo_thumb.resize((thumb_size, thumb_size), Image.Resampling.LANCZOS)
        # Rounded mask for thumb
        mask = Image.new("L", (thumb_size, thumb_size), 0)
        mask_draw = ImageDraw.Draw(mask)
        mask_draw.rounded_rectangle([(0, 0), (thumb_size - 1, thumb_size - 1)], radius=16, fill=255)
        canvas.paste(thumb, (thumb_x, thumb_y), mask)
    else:
        draw.rounded_rectangle(
            [(thumb_x, thumb_y), (thumb_x + thumb_size, thumb_y + thumb_size)],
            radius=16, fill=(35, 35, 45)
        )

    # 3. Title & Artist Info
    content_x = thumb_x + thumb_size + 24
    content_w = (x2 - 24) - content_x
    
    title_font = get_font(size=max(20, int(card_h * 0.14)), bold=True)
    artist_font = get_font(size=max(16, int(card_h * 0.10)), bold=False)

    # Truncate if too long
    display_title = title if len(title) <= 24 else title[:22] + "..."
    display_artist = artist if len(artist) <= 28 else artist[:26] + "..."

    draw.text((content_x, thumb_y + 6), display_title, font=title_font, fill=(255, 255, 255))
    draw.text((content_x, thumb_y + int(card_h * 0.17)), display_artist, font=artist_font, fill=(180, 180, 185))

    # 4. Animated Waveform Bars
    wave_y = thumb_y + int(card_h * 0.32)
    wave_h = int(card_h * 0.16)
    n_bars = 24
    bar_w = max(2, (content_w - (n_bars * 3)) // n_bars)

    for i in range(n_bars):
        bx = content_x + i * (bar_w + 3)
        val = waveform_vals[i % len(waveform_vals)] if waveform_vals else 0.3
        bar_height = max(4, int(val * wave_h))
        by1 = wave_y + (wave_h - bar_height)
        by2 = wave_y + wave_h
        
        # Color wave bars with gradient
        c_interp = int(255 * (i / n_bars))
        bar_color = (
            int(accent_color[0] * 0.8 + 50),
            int(accent_color[1] * 0.9),
            int(accent_color[2] * 0.8)
        )
        draw.rounded_rectangle([(bx, by1), (bx + bar_w, by2)], radius=2, fill=bar_color)

    # 5. Progress Bar & Real Elapsed / Remaining Time
    progress_ratio = float(np.clip(current_sec / max(0.1, total_sec), 0.0, 1.0))
    bar_y = thumb_y + int(card_h * 0.54)
    bar_total_w = content_w
    
    # Track background
    draw.rounded_rectangle([(content_x, bar_y), (content_x + bar_total_w, bar_y + 6)], radius=3, fill=(60, 60, 75))
    # Filled progress
    filled_w = int(bar_total_w * progress_ratio)
    if filled_w > 0:
        draw.rounded_rectangle([(content_x, bar_y), (content_x + filled_w, bar_y + 6)], radius=3, fill=accent_color)
        draw.ellipse([(content_x + filled_w - 4, bar_y - 2), (content_x + filled_w + 4, bar_y + 8)], fill=(255, 255, 255))

    # Timestamps
    time_font = get_font(size=max(12, int(card_h * 0.07)), mono=True)
    m_cur, s_cur = divmod(int(current_sec), 60)
    elapsed_str = f"{m_cur}:{s_cur:02d}"
    
    rem_sec = max(0, int(total_sec - current_sec))
    m_rem, s_rem = divmod(rem_sec, 60)
    rem_str = f"-{m_rem}:{s_rem:02d}"

    draw.text((content_x, bar_y + 12), elapsed_str, font=time_font, fill=(160, 160, 170))
    rem_bbox = time_font.getbbox(rem_str)
    rem_w = rem_bbox[2] - rem_bbox[0]
    draw.text((content_x + bar_total_w - rem_w, bar_y + 12), rem_str, font=time_font, fill=(160, 160, 170))


# ---------------------------------------------------------------------------
# 9. SEARCH SCREEN INTRO
# ---------------------------------------------------------------------------
def draw_search_screen_intro(
    canvas: Image.Image,
    search_query: str,
    typing_progress: float,
    t: float,
    accent_color: Tuple[int, int, int] = (29, 185, 84)
):
    """
    Renders an app-style search screen intro (like TikTok/Spotify):
    - Status bar
    - Search title
    - Rounded search pill bar with typing search query
    - Trending / recommended chips
    """
    draw = ImageDraw.Draw(canvas)
    w, h = canvas.size

    # Background gradient
    overlay = Image.new("RGBA", (w, h), (14, 14, 18, 255))
    canvas.paste(overlay, (0, 0))

    # Top Status Bar
    status_font = get_font(size=max(16, int(h * 0.016)), bold=True)
    draw.text((40, 24), "9:41", font=status_font, fill=(240, 240, 240))
    draw.text((w - 110, 24), "5G  100%", font=status_font, fill=(240, 240, 240))

    # Header "Search"
    header_font = get_font(size=max(36, int(h * 0.038)), bold=True)
    draw.text((40, 80), "Search", font=header_font, fill=(255, 255, 255))

    # Search Bar Box
    bar_y1 = 145
    bar_y2 = 215
    bar_x1 = 40
    bar_x2 = w - 40
    draw.rounded_rectangle([(bar_x1, bar_y1), (bar_x2, bar_y2)], radius=18, fill=(38, 38, 48), outline=(65, 65, 80), width=1)

    # Magnifying glass icon (simple geometric icon)
    icon_cx = bar_x1 + 32
    icon_cy = (bar_y1 + bar_y2) // 2
    draw.ellipse([(icon_cx - 8, icon_cy - 8), (icon_cx + 8, icon_cy + 8)], outline=(180, 180, 190), width=2)
    draw.line([(icon_cx + 6, icon_cy + 6), (icon_cx + 14, icon_cy + 14)], fill=(180, 180, 190), width=2)

    # Typing Query Text
    query_font = get_font(size=max(22, int(h * 0.022)), bold=False)
    draw_typing_text(
        draw=draw,
        text=search_query,
        font=query_font,
        xy=(icon_cx + 28, icon_cy - 14),
        progress=typing_progress,
        fill=(255, 255, 255),
        caret=True,
        t=t
    )

    # Recommended Trending Chips
    chips_y = 250
    chip_font = get_font(size=max(16, int(h * 0.016)), bold=False)
    chips = ["Trending Now", "Viral Edits", "Late Night Hits", "Aesthetic Vibes"]
    cur_x = 40
    for chip in chips:
        c_box = chip_font.getbbox(chip)
        cw = c_box[2] - c_box[0] + 28
        if cur_x + cw > w - 40:
            break
        draw.rounded_rectangle([(cur_x, chips_y), (cur_x + cw, chips_y + 38)], radius=19, fill=(28, 28, 35))
        draw.text((cur_x + 14, chips_y + 9), chip, font=chip_font, fill=(200, 200, 210))
        cur_x += cw + 14


# ---------------------------------------------------------------------------
# 10. PHOTO BACKGROUND (Darkened, Blurred, Vignetted Backdrop)
# ---------------------------------------------------------------------------
def create_photo_background(
    photo: Image.Image,
    target_w: int,
    target_h: int,
    t: float,
    blur_radius: int = 24,
    brightness: float = 0.40
) -> Image.Image:
    """
    Prepares a dark, blurred, and subtly moving background from user's photo.
    """
    pw, ph = photo.size
    
    # Scale to fill target dimensions with margin for Ken Burns pan/zoom
    scale = max(target_w / pw, target_h / ph) * 1.10
    nw, nh = int(pw * scale), int(ph * scale)
    scaled_photo = photo.resize((nw, nh), Image.Resampling.LANCZOS)

    # Gentle sinusoidal pan/zoom
    dx = int(math.sin(t * 0.4) * (nw - target_w) * 0.4)
    dy = int(math.cos(t * 0.3) * (nh - target_h) * 0.4)
    x1 = (nw - target_w) // 2 + dx
    y1 = (nh - target_h) // 2 + dy
    cropped = scaled_photo.crop((x1, y1, x1 + target_w, y1 + target_h))

    # Apply heavy blur
    blurred = cropped.filter(ImageFilter.GaussianBlur(radius=blur_radius))

    # Dim brightness
    dimmed = blurred.point(lambda p: int(p * brightness))
    return dimmed
