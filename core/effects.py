"""
Visual Effects & Motion Graphics Building Blocks for Video Template Cloner.
Implements:
- Open font management (Poppins & Montserrat) with real typographic metrics
- K-Means cover color extraction & dynamic accent palettes
- Easing curves (easeOutCubic, easeInOutCubic, easeOutBack, spring)
- Blurred, saturated, vignetted photo backdrops with Ken Burns drift
- Liquid glassmorphism cards with sample blur, border gradients, drop shadows, and glow
- Mirrored audio FFT spectrum waveforms with rounded pill caps and gradient glow
- Vector media control icons (play/pause, rewind, skip, shuffle, repeat)
- Clean lyrics with ease-out slides, ghost copies, and soft typographic bloom
- Polished search screen intro with animated typing
- High-end color grading (S-curve contrast, lifted blacks, soft highlight bloom)
- Subtle film grain (2-3%) masked away from text elements
"""

import os
import math
import colorsys
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance
from typing import Tuple, List, Optional, Dict, Any


# ---------------------------------------------------------------------------
# 1. Open Fonts Management
# ---------------------------------------------------------------------------
_FONT_CACHE: Dict[str, ImageFont.ImageFont] = {}

def get_font(
    size: int = 40,
    bold: bool = False,
    semibold: bool = False,
    mono: bool = False
) -> ImageFont.ImageFont:
    """
    Loads open fonts (Poppins, Montserrat) from assets/fonts/ with system fallbacks.
    """
    key = f"{size}_{bold}_{semibold}_{mono}"
    if key in _FONT_CACHE:
        return _FONT_CACHE[key]

    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    fonts_dir = os.path.join(base_dir, "assets", "fonts")

    target_files = []
    if mono:
        target_files = ["consola.ttf", "cour.ttf", "DejaVuSansMono.ttf"]
    elif bold:
        target_files = [
            os.path.join(fonts_dir, "Poppins-Bold.ttf"),
            os.path.join(fonts_dir, "Montserrat-Variable.ttf"),
            "segoeuib.ttf", "arialbd.ttf"
        ]
    elif semibold:
        target_files = [
            os.path.join(fonts_dir, "Poppins-SemiBold.ttf"),
            os.path.join(fonts_dir, "Poppins-Bold.ttf"),
            "seguisb.ttf", "arialbd.ttf"
        ]
    else:
        target_files = [
            os.path.join(fonts_dir, "Poppins-Regular.ttf"),
            os.path.join(fonts_dir, "Montserrat-Variable.ttf"),
            "segoeui.ttf", "arial.ttf"
        ]

    font_obj = None
    for p in target_files:
        if os.path.isabs(p) and os.path.exists(p):
            try:
                font_obj = ImageFont.truetype(p, size)
                break
            except Exception:
                pass
        else:
            win_p = os.path.join(os.environ.get("WINDIR", "C:\\Windows"), "Fonts", p)
            if os.path.exists(win_p):
                try:
                    font_obj = ImageFont.truetype(win_p, size)
                    break
                except Exception:
                    pass
            try:
                font_obj = ImageFont.truetype(p, size)
                break
            except Exception:
                pass

    if font_obj is None:
        try:
            font_obj = ImageFont.load_default(size=size)
        except TypeError:
            font_obj = ImageFont.load_default()

    _FONT_CACHE[key] = font_obj
    return font_obj


# ---------------------------------------------------------------------------
# 2. Dynamic Color Extraction from Cover Photo
# ---------------------------------------------------------------------------
def extract_cover_palette(
    photo: Optional[Image.Image]
) -> Dict[str, Any]:
    """
    Extracts the 3 dominant colors from the user's cover photo using k-means,
    picks the most vibrant/saturated color, adjusts brightness for high contrast/readability,
    and returns a structured palette with accents and glow colors.
    """
    default_accent = (0, 240, 255)      # Electric cyan
    default_secondary = (168, 85, 247)  # Electric purple
    default_palette = [(18, 18, 24), default_accent, (255, 255, 255), (60, 60, 75)]

    if photo is None:
        return {
            "accent": default_accent,
            "secondary": default_secondary,
            "glow": (*default_accent, 160),
            "palette": default_palette
        }

    try:
        # Downscale for instant k-means clustering
        small = photo.resize((100, 100), Image.Resampling.BILINEAR).convert("RGB")
        arr = np.array(small, dtype=np.float32).reshape(-1, 3)

        # K-Means with k=4
        criteria = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 10, 1.0)
        _, labels, centers = cv2.kmeans(arr, 4, None, criteria, 5, cv2.KMEANS_PP_CENTERS)

        counts = np.bincount(labels.flatten())
        sorted_indices = np.argsort(counts)[::-1]
        sorted_centers = centers[sorted_indices]

        # Convert to HSV to find the most vibrant, readable accent
        best_score = -1.0
        best_rgb = default_accent

        colors_hsv = []
        for rgb in sorted_centers:
            r, g, b = [float(c) / 255.0 for c in rgb]
            h, s, v = colorsys.rgb_to_hsv(r, g, b)
            colors_hsv.append((h, s, v, rgb))

            # Score by saturation and distance from extreme dark/bright
            # We want high saturation and moderate-to-high brightness
            score = s * 1.5 + (0.5 - abs(v - 0.75))
            if score > best_score:
                best_score = score
                # Adjust brightness so it glows vividly on dark background (V >= 0.70)
                adj_v = max(0.70, min(0.98, v * 1.35 if v < 0.65 else v))
                adj_s = max(0.65, min(0.95, s * 1.15))
                ar, ag, ab = colorsys.hsv_to_rgb(h, adj_s, adj_v)
                best_rgb = (int(ar * 255), int(ag * 255), int(ab * 255))

        # Pick secondary
        sec_rgb = default_secondary
        if len(colors_hsv) > 1:
            h2, s2, v2, _ = colors_hsv[1]
            ar2, ag2, ab2 = colorsys.hsv_to_rgb(h2, max(0.5, s2), max(0.65, v2))
            sec_rgb = (int(ar2 * 255), int(ag2 * 255), int(ab2 * 255))

        return {
            "accent": best_rgb,
            "secondary": sec_rgb,
            "glow": (best_rgb[0], best_rgb[1], best_rgb[2], 180),
            "palette": [tuple(int(c) for c in rgb) for rgb in sorted_centers]
        }
    except Exception:
        return {
            "accent": default_accent,
            "secondary": default_secondary,
            "glow": (*default_accent, 160),
            "palette": default_palette
        }


# ---------------------------------------------------------------------------
# 3. Motion & Animation Easing Functions
# ---------------------------------------------------------------------------
def ease_out_cubic(x: float) -> float:
    """Fast initial move with gentle smooth landing."""
    x = max(0.0, min(1.0, float(x)))
    return 1.0 - math.pow(1.0 - x, 3)

def ease_in_out_cubic(x: float) -> float:
    """Smooth acceleration and deceleration."""
    x = max(0.0, min(1.0, float(x)))
    return 4.0 * x * x * x if x < 0.5 else 1.0 - math.pow(-2.0 * x + 2.0, 3) / 2.0

def ease_out_back(x: float, s: float = 1.70158) -> float:
    """Slight overshoot for lively, spring-like motion."""
    x = max(0.0, min(1.0, float(x)))
    c1 = s
    c3 = c1 + 1.0
    return 1.0 + c3 * math.pow(x - 1.0, 3) + c1 * math.pow(x - 1.0, 2)

def spring(t: float, freq: float = 2.5, decay: float = 4.0) -> float:
    """Damped spring oscillation arriving at 1.0."""
    if t <= 0.0:
        return 0.0
    return 1.0 - math.exp(-decay * t) * math.cos(freq * t * 2.0 * math.pi)


# ---------------------------------------------------------------------------
# 4. Background Creation: Blurred, Saturated Backdrop with Ken Burns & Radial Vignette
# ---------------------------------------------------------------------------
def create_photo_background(
    photo: Optional[Image.Image],
    target_w: int,
    target_h: int,
    t: float,
    accent_color: Tuple[int, int, int] = (0, 240, 255),
    card_center: Optional[Tuple[int, int]] = None,
    blur_radius: int = 40,
    brightness: float = 0.35,
    saturation: float = 1.25
) -> Image.Image:
    """
    Creates a deep, atmospheric backdrop:
    - Cover photo enlarged with gentle Ken Burns pan & 1-2% zoom
    - Gaussian blur (radius ~40px)
    - Brightness dimming and saturation boost
    - Soft radial vignette darkening edges
    - Subtle ambient gradient glow in the accent color directly behind the card
    """
    # 1. Base image or procedural dark gradient
    if photo:
        pw, ph = photo.size
        # Add 10% margin for Ken Burns pan/zoom
        base_scale = max(target_w / pw, target_h / ph) * 1.12
        # Ken Burns gentle breathing zoom (1.0 to 1.025) and sinusoidal pan
        zoom = 1.0 + 0.025 * math.sin(t * 0.45)
        scale = base_scale * zoom
        nw, nh = max(target_w, int(pw * scale)), max(target_h, int(ph * scale))

        scaled = photo.resize((nw, nh), Image.Resampling.BILINEAR)

        dx = int(math.sin(t * 0.35) * (nw - target_w) * 0.35)
        dy = int(math.cos(t * 0.28) * (nh - target_h) * 0.35)
        x1 = (nw - target_w) // 2 + dx
        y1 = (nh - target_h) // 2 + dy
        x1 = max(0, min(nw - target_w, x1))
        y1 = max(0, min(nh - target_h, y1))
        cropped = scaled.crop((x1, y1, x1 + target_w, y1 + target_h))

        # Heavy Gaussian blur
        blurred = cropped.filter(ImageFilter.GaussianBlur(radius=blur_radius))

        # Enhance saturation
        enhancer = ImageEnhance.Color(blurred)
        saturated = enhancer.enhance(saturation)

        # Dim brightness
        dimmed = saturated.point(lambda p: int(p * brightness))
        base_canvas = dimmed.convert("RGBA")
    else:
        # Deep space dark gradient
        base_canvas = Image.new("RGBA", (target_w, target_h), (12, 13, 18, 255))

    # 2. Soft Ambient Accent Glow behind Card Position
    cx = card_center[0] if card_center else target_w // 2
    cy = card_center[1] if card_center else int(target_h * 0.38)
    glow_radius = int(min(target_w, target_h) * 0.42)

    # Fast procedural radial glow using numpy
    y, x = np.ogrid[:target_h, :target_w]
    dist_sq = (x - cx) ** 2 + (y - cy) ** 2
    glow_radius_sq = float(glow_radius ** 2)
    glow_mask = np.clip(1.0 - (dist_sq / glow_radius_sq), 0.0, 1.0) ** 2.2
    
    # Ambient accent glow layer
    glow_alpha = (glow_mask * 65.0).astype(np.uint8)
    glow_r = np.full((target_h, target_w), accent_color[0], dtype=np.uint8)
    glow_g = np.full((target_h, target_w), accent_color[1], dtype=np.uint8)
    glow_b = np.full((target_h, target_w), accent_color[2], dtype=np.uint8)
    glow_rgba = np.stack([glow_r, glow_g, glow_b, glow_alpha], axis=2)
    glow_layer = Image.fromarray(glow_rgba, mode="RGBA")
    base_canvas = Image.alpha_composite(base_canvas, glow_layer)

    # 3. Soft Radial Vignette
    max_d = math.sqrt((target_w / 2.0)**2 + (target_h / 2.0)**2)
    v_dist = np.sqrt((x - target_w / 2.0)**2 + (y - target_h / 2.0)**2)
    norm_v = np.clip(v_dist / max_d, 0.0, 1.0)
    # Smooth quadratic darkening
    vignette_alpha = (np.clip((norm_v ** 1.8) * 160.0, 0, 220)).astype(np.uint8)
    v_black = np.zeros((target_h, target_w), dtype=np.uint8)
    v_layer = Image.fromarray(np.stack([v_black, v_black, v_black, vignette_alpha], axis=2), mode="RGBA")
    base_canvas = Image.alpha_composite(base_canvas, v_layer)

    return base_canvas.convert("RGB")


# ---------------------------------------------------------------------------
# 5. Glassmorphism Player Card Component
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
    accent_color: Tuple[int, int, int] = (0, 240, 255),
    intro_progress: float = 1.0,
    beat_punch: float = 0.0,
    light_sweep: float = 0.0,
    theme: str = "glass"
):
    """
    Renders an Apple-inspired Liquid Glassmorphism music player card:
    - Backdrop blur of the area behind the card
    - Frosted glass body with 10% white luminance
    - Subtle luminous border with top-to-bottom gradient
    - Soft rounded corners (~28px radius at 1080w)
    - Deep drop shadow and accent glow
    - Cover art thumbnail with rounded corners and subtle shadow (or gradient placeholder)
    - Typography in Poppins/Montserrat (pure white title, 70% white artist)
    - Thin rounded progress bar with accent fill & glowing knob
    - Mirrored audio FFT spectrum waveform with rounded caps
    - Clean vector media controls (rewind, play/pause, forward, shuffle, repeat)
    - Subtle specular light sweep on strong beats
    """
    x1, y1, x2, y2 = card_rect
    card_w = x2 - x1
    card_h = y2 - y1

    if card_w <= 20 or card_h <= 20:
        return

    # Responsive scaling based on card width
    scale = card_w / 960.0
    corner_radius = max(16, int(28 * scale))

    # Staggered sub-element reveals during intro
    # intro_progress ranges from 0.0 to 1.0 (settles within ~0.55s)
    reveal_card = ease_out_back(min(1.0, intro_progress / 0.38))
    reveal_cover = ease_out_cubic(max(0.0, min(1.0, (intro_progress - 0.08) / 0.32)))
    reveal_text = ease_out_cubic(max(0.0, min(1.0, (intro_progress - 0.14) / 0.32)))
    reveal_wave = ease_out_cubic(max(0.0, min(1.0, (intro_progress - 0.18) / 0.32)))
    reveal_bar = ease_out_cubic(max(0.0, min(1.0, (intro_progress - 0.22) / 0.28)))
    reveal_ctrls = ease_out_cubic(max(0.0, min(1.0, (intro_progress - 0.26) / 0.25)))

    if reveal_card <= 0.01:
        return

    # 1. Soft Drop Shadow
    shadow_offset_y = int(14 * scale)
    shadow_blur = int(24 * scale)
    shadow_layer = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    s_draw = ImageDraw.Draw(shadow_layer)
    s_rect = [
        (x1 - int(4 * scale), y1 + shadow_offset_y),
        (x2 + int(4 * scale), y2 + shadow_offset_y + int(6 * scale))
    ]
    shadow_alpha = int(110 * reveal_card)
    s_draw.rounded_rectangle(s_rect, radius=corner_radius + 4, fill=(0, 0, 0, shadow_alpha))
    shadow_blurred = shadow_layer.filter(ImageFilter.GaussianBlur(radius=shadow_blur))
    canvas.paste(shadow_blurred, (0, 0), shadow_blurred)

    # 2. Glassmorphism: Crop background under card & apply Gaussian blur
    card_crop_box = (max(0, x1), max(0, y1), min(canvas.width, x2), min(canvas.height, y2))
    bg_under = canvas.crop(card_crop_box).filter(ImageFilter.GaussianBlur(radius=int(18 * scale)))

    # Create frosted glass surface
    glass_surface = Image.new("RGBA", (card_w, card_h), (0, 0, 0, 0))
    # Paste blurred background into glass mask
    glass_mask = Image.new("L", (card_w, card_h), 0)
    m_draw = ImageDraw.Draw(glass_mask)
    m_draw.rounded_rectangle([(0, 0), (card_w - 1, card_h - 1)], radius=corner_radius, fill=255)
    glass_surface.paste(bg_under, (0, 0), glass_mask)

    # Frost tint (10% white overlay)
    frost_overlay = Image.new("RGBA", (card_w, card_h), (255, 255, 255, int(26 * reveal_card)))
    # Blend frost onto glass surface
    frost_masked = Image.new("RGBA", (card_w, card_h), (0, 0, 0, 0))
    frost_masked.paste(frost_overlay, (0, 0), glass_mask)
    glass_surface = Image.alpha_composite(glass_surface, frost_masked)

    # 3. Specular Light Sweep on strong beats
    if light_sweep > 0.01:
        sweep_layer = Image.new("RGBA", (card_w, card_h), (0, 0, 0, 0))
        sweep_draw = ImageDraw.Draw(sweep_layer)
        # Angled linear gradient band
        sweep_x = int(light_sweep * (card_w + 300)) - 150
        sweep_w = int(140 * scale)
        pts = [
            (sweep_x - sweep_w, 0),
            (sweep_x + sweep_w, 0),
            (sweep_x + sweep_w + 80, card_h),
            (sweep_x - sweep_w + 80, card_h)
        ]
        sweep_alpha = int(45 * (1.0 - abs(light_sweep - 0.5) * 1.5))
        sweep_alpha = max(0, min(60, sweep_alpha))
        if sweep_alpha > 0:
            sweep_draw.polygon(pts, fill=(255, 255, 255, sweep_alpha))
            sweep_masked = Image.new("RGBA", (card_w, card_h), (0, 0, 0, 0))
            sweep_masked.paste(sweep_layer, (0, 0), glass_mask)
            glass_surface = Image.alpha_composite(glass_surface, sweep_masked)

    # 4. Luminous Border (1.5px top-to-bottom subtle gradient)
    border_draw = ImageDraw.Draw(glass_surface)
    border_w = max(1, int(1.5 * scale))
    border_draw.rounded_rectangle(
        [(0, 0), (card_w - 1, card_h - 1)],
        radius=corner_radius,
        outline=(255, 255, 255, int(45 * reveal_card)),
        width=border_w
    )

    # Paste compiled glass surface to canvas
    canvas.paste(glass_surface, (x1, y1), glass_surface)

    # ---------------------------------------------------------------------------
    # Card Contents (Cover, Info, Waveform, Progress, Controls)
    # ---------------------------------------------------------------------------
    draw = ImageDraw.Draw(canvas)

    # Pad margins
    pad_x = int(32 * scale)
    pad_y = int(28 * scale)

    # 5. Cover Image
    thumb_size = int(card_h * 0.72)
    thumb_x = x1 + pad_x
    # Slide upward during reveal
    slide_y = int((1.0 - reveal_cover) * 16 * scale)
    thumb_y = y1 + (card_h - thumb_size) // 2 + slide_y

    if reveal_cover > 0.05:
        thumb_radius = max(10, int(18 * scale))
        thumb_layer = Image.new("RGBA", (thumb_size, thumb_size), (0, 0, 0, 0))

        if photo_thumb:
            thumb_resized = photo_thumb.resize((thumb_size, thumb_size), Image.Resampling.LANCZOS).convert("RGBA")
            t_mask = Image.new("L", (thumb_size, thumb_size), 0)
            tm_draw = ImageDraw.Draw(t_mask)
            tm_draw.rounded_rectangle([(0, 0), (thumb_size - 1, thumb_size - 1)], radius=thumb_radius, fill=255)
            thumb_layer.paste(thumb_resized, (0, 0), t_mask)
        else:
            # Gradient placeholder with musical disk / icon (never an empty box!)
            t_draw = ImageDraw.Draw(thumb_layer)
            t_draw.rounded_rectangle([(0, 0), (thumb_size - 1, thumb_size - 1)], radius=thumb_radius, fill=(35, 28, 48))
            # Diagonal accent gradient lines
            for gi in range(0, thumb_size, 12):
                t_draw.line([(0, gi), (gi, 0)], fill=(accent_color[0], accent_color[1], accent_color[2], 60), width=4)
            # Center disk
            c_center = thumb_size // 2
            t_draw.ellipse(
                [(c_center - 24, c_center - 24), (c_center + 24, c_center + 24)],
                fill=(accent_color[0], accent_color[1], accent_color[2], 200)
            )
            t_draw.ellipse(
                [(c_center - 8, c_center - 8), (c_center + 8, c_center + 8)],
                fill=(255, 255, 255, 240)
            )

        # Thin white border on cover art
        tl_draw = ImageDraw.Draw(thumb_layer)
        tl_draw.rounded_rectangle(
            [(0, 0), (thumb_size - 1, thumb_size - 1)],
            radius=thumb_radius,
            outline=(255, 255, 255, 75),
            width=1
        )
        canvas.paste(thumb_layer, (thumb_x, thumb_y), thumb_layer)

    # 6. Song Title & Artist
    content_x = thumb_x + thumb_size + int(28 * scale)
    content_w = (x2 - pad_x) - content_x
    text_slide = int((1.0 - reveal_text) * 14 * scale)

    if reveal_text > 0.05 and content_w > 80:
        title_font = get_font(size=max(22, int(34 * scale)), bold=True)
        artist_font = get_font(size=max(16, int(22 * scale)), semibold=True)

        # Truncate with "..." if text overflows available width
        display_title = title
        while title_font.getbbox(display_title)[2] > content_w and len(display_title) > 3:
            display_title = display_title[:-4] + "..."

        display_artist = artist
        while artist_font.getbbox(display_artist)[2] > content_w and len(display_artist) > 3:
            display_artist = display_artist[:-4] + "..."

        title_y = thumb_y + int(2 * scale) + text_slide
        artist_y = title_y + int(42 * scale)

        # Drop shadow for pure clarity
        draw.text((content_x + 1, title_y + 1), display_title, font=title_font, fill=(0, 0, 0, 160))
        draw.text((content_x, title_y), display_title, font=title_font, fill=(255, 255, 255))

        # Artist in 70% crisp white
        draw.text((content_x, artist_y), display_artist, font=artist_font, fill=(185, 185, 195))

    # 7. Waveform: Smooth Mirrored Audio Spectrum with Rounded Caps & Glow
    wave_y = thumb_y + int(76 * scale)
    wave_h = int(card_h * 0.22)
    wave_center_y = wave_y + wave_h // 2

    if reveal_wave > 0.05 and content_w > 100:
        num_bars = min(40, max(24, int(content_w // (11 * scale))))
        bar_w = max(4, int(5.5 * scale))
        bar_gap = max(3, int((content_w - (num_bars * bar_w)) / max(1, num_bars - 1)))

        for i in range(num_bars):
            bx = content_x + i * (bar_w + bar_gap)
            val = waveform_vals[i % len(waveform_vals)] if waveform_vals else 0.25
            # Dynamic bounce with beat punch
            val_punch = min(1.0, val * (1.0 + beat_punch * 0.40))
            # Smooth curved base height so quiet bars are smooth pills, not tiny dots
            base_curve = 0.15 + 0.10 * math.sin((i / num_bars) * math.pi)
            combined_val = max(base_curve, val_punch)
            bar_half_h = max(int(5 * scale), int((combined_val * wave_h * 0.5) * reveal_wave))

            by1 = wave_center_y - bar_half_h
            by2 = wave_center_y + bar_half_h

            # Accent color gradient across the spectrum
            t_ratio = i / float(num_bars)
            bar_color = (
                int(accent_color[0] * (0.85 + 0.15 * t_ratio)),
                int(accent_color[1] * (0.90 + 0.10 * math.sin(t_ratio * math.pi))),
                int(accent_color[2] * (0.85 + 0.15 * (1.0 - t_ratio)))
            )
            draw.rounded_rectangle([(bx, by1), (bx + bar_w, by2)], radius=bar_w // 2, fill=bar_color)

    # 8. Progress Bar & Accurate Timestamps
    bar_y = thumb_y + int(144 * scale)
    bar_h = max(4, int(5 * scale))

    if reveal_bar > 0.05 and content_w > 80:
        progress_ratio = float(np.clip(current_sec / max(0.1, total_sec), 0.0, 1.0))
        
        # Track background: smooth continuous pill in soft glass / white 18%
        draw.rounded_rectangle(
            [(content_x, bar_y), (content_x + content_w, bar_y + bar_h)],
            radius=bar_h // 2,
            fill=(255, 255, 255, 45)
        )

        # Filled portion in accent color
        filled_w = int(content_w * progress_ratio)
        if filled_w > 0:
            draw.rounded_rectangle(
                [(content_x, bar_y), (content_x + filled_w, bar_y + bar_h)],
                radius=bar_h // 2,
                fill=accent_color
            )
            # Glowing thumb knob
            knob_radius = int(5 * scale)
            knob_cx = content_x + filled_w
            knob_cy = bar_y + bar_h // 2
            draw.ellipse(
                [(knob_cx - knob_radius - 2, knob_cy - knob_radius - 2),
                 (knob_cx + knob_radius + 2, knob_cy + knob_radius + 2)],
                fill=(accent_color[0], accent_color[1], accent_color[2], 120)
            )
            draw.ellipse(
                [(knob_cx - knob_radius, knob_cy - knob_radius),
                 (knob_cx + knob_radius, knob_cy + knob_radius)],
                fill=(255, 255, 255)
            )

        # Tabular timestamps
        time_font = get_font(size=max(13, int(16 * scale)), mono=True)
        m_cur, s_cur = divmod(int(current_sec), 60)
        elapsed_str = f"{m_cur}:{s_cur:02d}"

        rem_sec = max(0, int(total_sec - current_sec))
        m_rem, s_rem = divmod(rem_sec, 60)
        rem_str = f"-{m_rem}:{s_rem:02d}"

        text_time_y = bar_y + bar_h + int(8 * scale)
        draw.text((content_x, text_time_y), elapsed_str, font=time_font, fill=(175, 175, 185))
        rem_w = time_font.getbbox(rem_str)[2] - time_font.getbbox(rem_str)[0]
        draw.text((content_x + content_w - rem_w, text_time_y), rem_str, font=time_font, fill=(175, 175, 185))

    # 9. Clean Vector Media Controls
    ctrl_y = thumb_y + int(192 * scale)
    if reveal_ctrls > 0.05 and content_w > 120 and ctrl_y + int(24 * scale) <= y2 - int(10 * scale):
        ctrl_cx = content_x + content_w // 2
        _draw_vector_controls(draw, ctrl_cx, ctrl_y, scale, accent_color)


def draw_media_icons(draw: ImageDraw.ImageDraw, cx: int, cy: int, scale: float, accent: Tuple[int, int, int]):
    """Public wrapper to draw playback icons."""
    _draw_vector_controls(draw, cx, cy, scale, accent)


def draw_waveform_bars(
    canvas: Image.Image,
    x: int,
    y: int,
    width: int,
    height: int,
    spectrum_vals: List[float],
    accent_color: Tuple[int, int, int],
    num_bars: int = 44,
    mirrored: bool = True,
    glow_strength: float = 1.0
) -> Image.Image:
    """Draws rounded audio spectrum waveform bars with accent gradient."""
    draw = ImageDraw.Draw(canvas)
    total_w = max(10, width)
    bar_w = max(2, int(total_w / (num_bars * 1.6)))
    bar_gap = max(1, int(bar_w * 0.6))
    actual_width = num_bars * (bar_w + bar_gap)
    start_x = x + (total_w - actual_width) // 2
    wave_center_y = y + height // 2
    max_h = max(10, height)

    for i in range(num_bars):
        spec_idx = int((i / float(num_bars)) * len(spectrum_vals))
        spec_idx = min(len(spectrum_vals) - 1, max(0, spec_idx))
        val = spectrum_vals[spec_idx] if spectrum_vals else 0.2

        if mirrored:
            center_dist = abs(i - num_bars / 2.0) / (num_bars / 2.0)
            bar_h = int(max_h * 0.15 + (val * max_h * 0.80) * (1.0 - 0.25 * center_dist))
        else:
            bar_h = int(max_h * 0.15 + val * max_h * 0.85)

        bar_half_h = max(bar_w // 2, bar_h // 2)
        bx = start_x + i * (bar_w + bar_gap)
        by1 = wave_center_y - bar_half_h
        by2 = wave_center_y + bar_half_h

        t_ratio = i / float(num_bars)
        bar_color = (
            int(accent_color[0] * (0.85 + 0.15 * t_ratio)),
            int(accent_color[1] * (0.90 + 0.10 * math.sin(t_ratio * math.pi))),
            int(accent_color[2] * (0.85 + 0.15 * (1.0 - t_ratio)))
        )
        draw.rounded_rectangle([(bx, by1), (bx + bar_w, by2)], radius=bar_w // 2, fill=bar_color)

    return canvas


def _draw_vector_controls(draw: ImageDraw.ImageDraw, cx: int, cy: int, scale: float, accent: Tuple[int, int, int]):
    """Draws vector playback buttons: shuffle, rewind, play, forward, repeat."""
    icon_alpha = 190
    ic = (220, 220, 230)

    # Play/Pause Circle Button in Center
    btn_r = int(16 * scale)
    draw.ellipse(
        [(cx - btn_r, cy - btn_r), (cx + btn_r, cy + btn_r)],
        fill=(255, 255, 255)
    )
    # Pause twin bars
    bar_w = max(2, int(3 * scale))
    bar_h = int(12 * scale)
    draw.rectangle([(cx - bar_w - 2, cy - bar_h // 2), (cx - 2, cy + bar_h // 2)], fill=(15, 15, 20))
    draw.rectangle([(cx + 2, cy - bar_h // 2), (cx + bar_w + 2, cy + bar_h // 2)], fill=(15, 15, 20))

    # Rewind <<
    spacing = int(48 * scale)
    rx = cx - spacing
    tri_s = int(8 * scale)
    draw.polygon([(rx, cy), (rx + tri_s, cy - tri_s), (rx + tri_s, cy + tri_s)], fill=ic)
    draw.polygon([(rx - tri_s, cy), (rx, cy - tri_s), (rx, cy + tri_s)], fill=ic)

    # Forward >>
    fx = cx + spacing
    draw.polygon([(fx, cy), (fx - tri_s, cy - tri_s), (fx - tri_s, cy + tri_s)], fill=ic)
    draw.polygon([(fx + tri_s, cy), (fx, cy - tri_s), (fx, cy + tri_s)], fill=ic)

    # Shuffle ⇄ on far left
    sx = rx - int(44 * scale)
    draw.text((sx - int(8 * scale), cy - int(12 * scale)), "⇄", font=get_font(size=max(14, int(18 * scale))), fill=ic)

    # Repeat ↻ on far right
    px = fx + int(44 * scale)
    draw.text((px - int(8 * scale), cy - int(12 * scale)), "↻", font=get_font(size=max(14, int(18 * scale))), fill=ic)


# ---------------------------------------------------------------------------
# 6. Lyric Lines Component (Slide, Ghost Copy, Soft Glow)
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
    accent_color: Tuple[int, int, int] = (0, 240, 255)
):
    """
    Renders active lyric line with an upward 12px ease-out entrance slide,
    70-90% crisp white text with a soft luminous bloom,
    and a previous line fading upward as a ghost copy.
    """
    draw = ImageDraw.Draw(canvas)

    # 1. Ghost previous line drifting upward
    if prev_line and line_progress < 0.75:
        ghost_t = line_progress / 0.75
        ghost_alpha = int(140 * (1.0 - ghost_t))
        ghost_y = center_y - int(70 + ghost_t * 25)

        g_bbox = font.getbbox(prev_line)
        gw = g_bbox[2] - g_bbox[0]
        gx = (frame_w - gw) // 2

        ghost_overlay = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
        gdraw = ImageDraw.Draw(ghost_overlay)
        gdraw.text((gx, ghost_y), prev_line, font=font, fill=(190, 190, 205, ghost_alpha))
        canvas.paste(ghost_overlay, (0, 0), ghost_overlay)

    # 2. Current active line
    if current_line:
        # Upward ease-out slide (12 px)
        entry_t = min(1.0, line_progress / 0.25)
        slide_offset = int((1.0 - ease_out_cubic(entry_t)) * 14)
        active_y = center_y + slide_offset

        c_bbox = font.getbbox(current_line)
        cw = c_bbox[2] - c_bbox[0]
        cx = (frame_w - cw) // 2

        # Soft typography bloom shadow
        draw.text((cx + 2, active_y + 2), current_line, font=font, fill=(0, 0, 0, 180))
        draw.text((cx - 1, active_y - 1), current_line, font=font, fill=(0, 0, 0, 120))

        # Pure white sharp typography
        draw.text((cx, active_y), current_line, font=font, fill=text_color)

    return canvas


# ---------------------------------------------------------------------------
# 7. Search Screen Intro Component
# ---------------------------------------------------------------------------
def draw_search_screen_intro(
    canvas: Image.Image,
    search_query: str,
    typing_progress: float,
    t: float,
    accent_color: Tuple[int, int, int] = (0, 240, 255),
    photo_bg: Optional[Image.Image] = None
):
    """
    Apple / TikTok style polished search screen intro:
    - Subtle darkened backdrop
    - Status bar
    - Large crisp header
    - Frosted search pill bar with vector magnifying glass & animated typing
    - Trending chips with pill borders
    """
    w, h = canvas.size
    scale = w / 1080.0

    draw = ImageDraw.Draw(canvas)

    # Background
    if photo_bg:
        canvas.paste(photo_bg, (0, 0))
    else:
        canvas.paste(Image.new("RGB", (w, h), (14, 15, 20)), (0, 0))

    # Top Status Bar
    status_font = get_font(size=max(16, int(22 * scale)), semibold=True)
    draw.text((int(48 * scale), int(42 * scale)), "9:41", font=status_font, fill=(245, 245, 250))
    draw.text((w - int(140 * scale), int(42 * scale)), "5G  100%", font=status_font, fill=(245, 245, 250))

    # Large Header "Search"
    header_font = get_font(size=max(36, int(54 * scale)), bold=True)
    draw.text((int(48 * scale), int(130 * scale)), "Search", font=header_font, fill=(255, 255, 255))

    # Frosted Search Pill Bar
    bar_x1 = int(48 * scale)
    bar_x2 = w - int(48 * scale)
    bar_y1 = int(225 * scale)
    bar_y2 = int(315 * scale)
    bar_h = bar_y2 - bar_y1
    bar_radius = bar_h // 2

    bar_layer = Image.new("RGBA", (bar_x2 - bar_x1, bar_h), (0, 0, 0, 0))
    b_draw = ImageDraw.Draw(bar_layer)
    b_draw.rounded_rectangle(
        [(0, 0), (bar_x2 - bar_x1 - 1, bar_h - 1)],
        radius=bar_radius,
        fill=(35, 38, 48, 220),
        outline=(255, 255, 255, 45),
        width=max(1, int(1.5 * scale))
    )
    canvas.paste(bar_layer, (bar_x1, bar_y1), bar_layer)

    # Vector Magnifying Glass
    icon_cx = bar_x1 + int(42 * scale)
    icon_cy = (bar_y1 + bar_y2) // 2
    ir = int(10 * scale)
    draw.ellipse([(icon_cx - ir, icon_cy - ir), (icon_cx + ir, icon_cy + ir)], outline=(200, 205, 220), width=max(2, int(2.5 * scale)))
    draw.line(
        [(icon_cx + int(7 * scale), icon_cy + int(7 * scale)),
         (icon_cx + int(16 * scale), icon_cy + int(16 * scale))],
        fill=(200, 205, 220),
        width=max(2, int(2.5 * scale))
    )

    # Typing Query Text
    query_font = get_font(size=max(22, int(30 * scale)), semibold=False)
    char_count = int(round(len(search_query) * np.clip(typing_progress, 0.0, 1.0)))
    visible_str = search_query[:char_count]
    text_x = icon_cx + int(32 * scale)
    text_y = icon_cy - int(16 * scale)
    draw.text((text_x, text_y), visible_str, font=query_font, fill=(255, 255, 255))

    # Caret
    if math.sin(t * 8.0) > -0.2:
        tw = query_font.getbbox(visible_str)[2] - query_font.getbbox(visible_str)[0] if visible_str else 0
        caret_x = text_x + tw + 4
        caret_h = int(28 * scale)
        draw.line([(caret_x, text_y + 2), (caret_x, text_y + caret_h)], fill=accent_color, width=max(2, int(3 * scale)))

    # Trending Chips
    chips_y = int(360 * scale)
    chip_font = get_font(size=max(16, int(20 * scale)), semibold=True)
    chips = ["Trending Now", "Viral Edits", "Late Night Hits", "Aesthetic Vibes"]
    cur_x = int(48 * scale)
    for chip in chips:
        cw = chip_font.getbbox(chip)[2] - chip_font.getbbox(chip)[0] + int(36 * scale)
        if cur_x + cw > w - int(48 * scale):
            break
        draw.rounded_rectangle(
            [(cur_x, chips_y), (cur_x + cw, chips_y + int(48 * scale))],
            radius=int(24 * scale),
            fill=(26, 28, 38, 220),
            outline=(255, 255, 255, 30),
            width=1
        )
        draw.text((cur_x + int(18 * scale), chips_y + int(12 * scale)), chip, font=chip_font, fill=(210, 215, 225))
        cur_x += cw + int(16 * scale)


# ---------------------------------------------------------------------------
# 8. Post-Processing: Beat Zoom, 3D Tilt, Glow Bloom, Color Grade & Film Grain
# ---------------------------------------------------------------------------
def apply_beat_zoom(img_np: np.ndarray, beat_punch: float, max_zoom: float = 1.04) -> np.ndarray:
    """
    Card scale punch of 2-4% on each strong beat with exponential decay easing.
    """
    if beat_punch <= 0.005:
        return img_np

    zoom = 1.0 + (max_zoom - 1.0) * float(np.clip(beat_punch, 0.0, 1.0))
    h, w = img_np.shape[:2]
    new_w, new_h = int(w * zoom), int(h * zoom)

    resized = cv2.resize(img_np, (new_w, new_h), interpolation=cv2.INTER_LINEAR)
    x1 = (new_w - w) // 2
    y1 = (new_h - h) // 2
    return resized[y1:y1 + h, x1:x1 + w]


def apply_camera_sway(
    img_np: np.ndarray,
    t: float,
    duration: float,
    max_tilt_deg: float = 3.0,
    sway_speed: float = 0.8
) -> np.ndarray:
    """
    Card idle floating motion: slow sine vertical float (8px) and 3D perspective
    tilt by about ±3° via cv2.warpPerspective.
    """
    h, w = img_np.shape[:2]
    phase = t * sway_speed
    pitch = math.sin(phase * 0.75) * (max_tilt_deg * 0.5)
    yaw = math.cos(phase * 0.95) * max_tilt_deg
    slow_zoom = 1.01 + 0.015 * math.sin(phase * 0.4)

    src_pts = np.float32([
        [0, 0],
        [w - 1, 0],
        [w - 1, h - 1],
        [0, h - 1]
    ])

    dx = (yaw / 30.0) * (w * 0.05)
    dy = (pitch / 30.0) * (h * 0.05)
    margin_x = (w * (slow_zoom - 1.0)) * 0.5
    margin_y = (h * (slow_zoom - 1.0)) * 0.5

    dst_pts = np.float32([
        [-margin_x + dx, -margin_y + dy],
        [w - 1 + margin_x + dx, -margin_y - dy],
        [w - 1 + margin_x - dx, h - 1 + margin_y + dy],
        [-margin_x - dx, h - 1 + margin_y - dy]
    ])

    matrix = cv2.getPerspectiveTransform(src_pts, dst_pts)
    return cv2.warpPerspective(img_np, matrix, (w, h), borderMode=cv2.BORDER_REFLECT_101, flags=cv2.INTER_LINEAR)


def apply_glow_pulse(img_np: np.ndarray, loudness: float, beat_punch: float = 0.0, intensity: float = 1.0) -> np.ndarray:
    """
    Audio loudness-reactive highlight bloom (+40% on strong beats).
    """
    total_energy = loudness + beat_punch * 0.40
    if total_energy <= 0.05 or intensity <= 0.0:
        return img_np

    h, w = img_np.shape[:2]
    small_w, small_h = max(16, w // 4), max(16, h // 4)
    small = cv2.resize(img_np, (small_w, small_h), interpolation=cv2.INTER_AREA)

    # Threshold highlights
    gray = cv2.cvtColor(small, cv2.COLOR_BGR2GRAY)
    _, mask = cv2.threshold(gray, 185, 255, cv2.THRESH_TOZERO)
    highlight_img = cv2.bitwise_and(small, small, mask=mask)

    blurred = cv2.GaussianBlur(highlight_img, (21, 21), sigmaX=7, sigmaY=7)
    glow = cv2.resize(blurred, (w, h), interpolation=cv2.INTER_LINEAR)

    boost = float(np.clip(total_energy * intensity * 0.35, 0.0, 0.65))
    return cv2.addWeighted(img_np, 1.0, glow, boost, 0)


def apply_rgb_split_glitch(img_np: np.ndarray, glitch_offset: float) -> np.ndarray:
    """
    Subtle chromatic aberration offset on drops (3-6 px, tasteful, never messy distortion).
    """
    if glitch_offset <= 0.05:
        return img_np

    offset = int(np.clip(glitch_offset * 6, 2, 8))
    b, g, r = cv2.split(img_np)

    r_shifted = np.zeros_like(r)
    r_shifted[:, offset:] = r[:, :-offset]
    r_shifted[:, :offset] = r[:, :1]

    b_shifted = np.zeros_like(b)
    b_shifted[:, :-offset] = b[:, offset:]
    b_shifted[:, -offset:] = b[:, -1:]

    return cv2.merge([b_shifted, g, r_shifted])


# Precomputed S-Curve LUT for color grading
_S_CURVE_LUT = np.zeros(256, dtype=np.uint8)
for i in range(256):
    x = i / 255.0
    # S-curve: x^2 * (3 - 2x)
    s = x * x * (3.0 - 2.0 * x)
    # Lift blacks slightly (+8 to black floor)
    lifted = 8.0 + s * (255.0 - 8.0)
    _S_CURVE_LUT[i] = int(np.clip(lifted, 0, 255))


def apply_color_grade(img_np: np.ndarray) -> np.ndarray:
    """
    Polished motion-graphics color grading:
    - Gentle S-curve contrast
    - Slightly lifted blacks (deep obsidian rather than clipped murky gray)
    - Light highlight bloom (blur bright areas >210, add back at 20-30%)
    """
    # 1. Apply S-curve contrast via LUT
    graded = cv2.LUT(img_np, _S_CURVE_LUT)

    # 2. Light highlight bloom
    h, w = img_np.shape[:2]
    small = cv2.resize(graded, (max(16, w // 4), max(16, h // 4)), interpolation=cv2.INTER_AREA)
    gray = cv2.cvtColor(small, cv2.COLOR_BGR2GRAY)
    _, mask = cv2.threshold(gray, 210, 255, cv2.THRESH_TOZERO)
    hl = cv2.bitwise_and(small, small, mask=mask)
    hl_blur = cv2.GaussianBlur(hl, (19, 19), sigmaX=6)
    hl_full = cv2.resize(hl_blur, (w, h), interpolation=cv2.INTER_LINEAR)

    return cv2.addWeighted(graded, 1.0, hl_full, 0.25, 0)


def apply_film_grain(img_np: np.ndarray, t: float, grain_strength: float = 0.025) -> np.ndarray:
    """
    Subtle temporal film grain (2-4%), masked away from bright pure-white text pixels
    so text remains 100% razor sharp!
    """
    if grain_strength <= 0.005:
        return img_np

    h, w = img_np.shape[:2]
    seed = int((t * 1000) % 999983)
    rng = np.random.default_rng(seed)
    noise = rng.normal(0, grain_strength * 255.0, (h, w, 1)).astype(np.float32)

    # Mask: protect bright pure white pixels (text) from grain noise
    gray = cv2.cvtColor(img_np, cv2.COLOR_BGR2GRAY)
    # Text protection factor: where gray > 230, fade noise to 0
    protect = np.clip(1.0 - ((gray.astype(np.float32) - 210.0) / 45.0), 0.0, 1.0)
    protect = np.expand_dims(protect, axis=2)

    float_img = img_np.astype(np.float32) + noise * protect
    return np.clip(float_img, 0, 255).astype(np.uint8)
