"""
Apple-Inspired Theme & Design System for Video Template Cloner.
Implements:
- 4 Vibrant Color Modes (Midnight Nebula, Sunset Mirage, Cyber Emerald, Deep Aurora)
- Liquid Glass / Frosted Glass Material System (backdrop-filter blur, border luminance)
- Apple SF-Pro Typography & Spacing Hierarchy
- Micro-interactions & Smooth Keyframe Animations
"""

from typing import Dict, Any

THEMES: Dict[str, Dict[str, str]] = {
    "Midnight Nebula 🌌": {
        "id": "midnight",
        "bg_primary": "#0B0C12",
        "bg_secondary": "#13141F",
        "card_bg": "rgba(22, 24, 38, 0.72)",
        "card_border": "rgba(255, 255, 255, 0.12)",
        "card_hover_border": "rgba(168, 85, 247, 0.45)",
        "accent_primary": "#8B5CF6",
        "accent_secondary": "#EC4899",
        "accent_gradient": "linear-gradient(135deg, #8B5CF6 0%, #EC4899 50%, #3B82F6 100%)",
        "glow": "rgba(139, 92, 246, 0.40)",
        "text_primary": "#FFFFFF",
        "text_secondary": "#94A3B8",
        "badge_bg": "rgba(139, 92, 246, 0.20)",
        "badge_text": "#C084FC"
    },
    "Sunset Mirage 🌅": {
        "id": "sunset",
        "bg_primary": "#0F0B14",
        "bg_secondary": "#1B1224",
        "card_bg": "rgba(28, 20, 38, 0.72)",
        "card_border": "rgba(255, 255, 255, 0.12)",
        "card_hover_border": "rgba(249, 115, 22, 0.50)",
        "accent_primary": "#F97316",
        "accent_secondary": "#F43F5E",
        "accent_gradient": "linear-gradient(135deg, #F97316 0%, #F43F5E 50%, #FB923C 100%)",
        "glow": "rgba(249, 115, 22, 0.40)",
        "text_primary": "#FFFFFF",
        "text_secondary": "#A8A29E",
        "badge_bg": "rgba(249, 115, 22, 0.20)",
        "badge_text": "#FDBA74"
    },
    "Cyber Emerald 🍏": {
        "id": "emerald",
        "bg_primary": "#08100D",
        "bg_secondary": "#0E1A15",
        "card_bg": "rgba(16, 30, 24, 0.72)",
        "card_border": "rgba(255, 255, 255, 0.12)",
        "card_hover_border": "rgba(16, 185, 129, 0.50)",
        "accent_primary": "#10B981",
        "accent_secondary": "#06B6D4",
        "accent_gradient": "linear-gradient(135deg, #10B981 0%, #06B6D4 50%, #84CC16 100%)",
        "glow": "rgba(16, 185, 129, 0.40)",
        "text_primary": "#FFFFFF",
        "text_secondary": "#94A3B8",
        "badge_bg": "rgba(16, 185, 129, 0.20)",
        "badge_text": "#6EE7B7"
    },
    "Deep Aurora 💎": {
        "id": "aurora",
        "bg_primary": "#070E1A",
        "bg_secondary": "#0D1B2E",
        "card_bg": "rgba(18, 32, 54, 0.72)",
        "card_border": "rgba(255, 255, 255, 0.12)",
        "card_hover_border": "rgba(14, 165, 233, 0.50)",
        "accent_primary": "#0EA5E9",
        "accent_secondary": "#6366F1",
        "accent_gradient": "linear-gradient(135deg, #0EA5E9 0%, #6366F1 50%, #14B8A6 100%)",
        "glow": "rgba(14, 165, 233, 0.40)",
        "text_primary": "#FFFFFF",
        "text_secondary": "#94A3B8",
        "badge_bg": "rgba(14, 165, 233, 0.20)",
        "badge_text": "#7DD3FC"
    }
}


def get_css(theme_key: str = "Midnight Nebula 🌌") -> str:
    """Generates ultra-polished Apple-grade CSS with custom animations and glassmorphism."""
    theme = THEMES.get(theme_key, THEMES["Midnight Nebula 🌌"])

    return f"""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@300;400;500;600;700;800&family=JetBrains+Mono:wght@400;500;600&display=swap');

    :root {{
        --bg-main: {theme['bg_primary']};
        --bg-secondary: {theme['bg_secondary']};
        --card-bg: {theme['card_bg']};
        --card-border: {theme['card_border']};
        --card-hover-border: {theme['card_hover_border']};
        --accent-primary: {theme['accent_primary']};
        --accent-secondary: {theme['accent_secondary']};
        --accent-grad: {theme['accent_gradient']};
        --glow: {theme['glow']};
        --text-primary: {theme['text_primary']};
        --text-secondary: {theme['text_secondary']};
        --badge-bg: {theme['badge_bg']};
        --badge-text: {theme['badge_text']};
    }}

    /* Global Body & Background Styling */
    .stApp {{
        background: radial-gradient(circle at 15% 10%, rgba(139, 92, 246, 0.08) 0%, transparent 40%),
                    radial-gradient(circle at 85% 85%, rgba(6, 182, 212, 0.08) 0%, transparent 40%),
                    linear-gradient(180deg, var(--bg-main) 0%, var(--bg-secondary) 100%) !important;
        font-family: -apple-system, BlinkMacSystemFont, 'Plus Jakarta Sans', 'SF Pro Display', sans-serif !important;
        color: var(--text-primary) !important;
    }}

    /* Hide standard Streamlit header and footer decoration */
    header[data-testid="stHeader"] {{
        background: rgba(11, 12, 18, 0.6) !important;
        backdrop-filter: blur(16px) !important;
        -webkit-backdrop-filter: blur(16px) !important;
        border-bottom: 1px solid rgba(255, 255, 255, 0.06) !important;
    }}
    footer {{
        visibility: hidden !important;
    }}

    /* Typography Hierarchy */
    h1, h2, h3, h4, h5, h6 {{
        font-family: -apple-system, BlinkMacSystemFont, 'Plus Jakarta Sans', 'SF Pro Display', sans-serif !important;
        font-weight: 700 !important;
        letter-spacing: -0.03em !important;
        color: #FFFFFF !important;
    }}

    /* Apple Liquid Glass Cards */
    .apple-card {{
        background: var(--card-bg) !important;
        backdrop-filter: blur(24px) saturate(180%) !important;
        -webkit-backdrop-filter: blur(24px) saturate(180%) !important;
        border: 1px solid var(--card-border) !important;
        border-radius: 20px !important;
        padding: 24px !important;
        margin-bottom: 20px !important;
        box-shadow: 0 12px 32px 0 rgba(0, 0, 0, 0.35),
                    inset 0 1px 0 rgba(255, 255, 255, 0.15) !important;
        transition: transform 0.28s cubic-bezier(0.16, 1, 0.3, 1),
                    border-color 0.28s cubic-bezier(0.16, 1, 0.3, 1),
                    box-shadow 0.28s cubic-bezier(0.16, 1, 0.3, 1) !important;
    }}

    .apple-card:hover {{
        transform: translateY(-2px) scale(1.002) !important;
        border-color: var(--card-hover_border) !important;
        box-shadow: 0 16px 40px 0 rgba(0, 0, 0, 0.45),
                    0 0 20px var(--glow),
                    inset 0 1px 0 rgba(255, 255, 255, 0.25) !important;
    }}

    /* Hero Banner Component */
    .apple-hero {{
        background: linear-gradient(135deg, rgba(255, 255, 255, 0.04) 0%, rgba(255, 255, 255, 0.01) 100%),
                    var(--card-bg) !important;
        backdrop-filter: blur(30px) !important;
        -webkit-backdrop-filter: blur(30px) !important;
        border: 1px solid var(--card-border) !important;
        border-radius: 24px !important;
        padding: 32px 36px !important;
        margin-bottom: 28px !important;
        position: relative;
        overflow: hidden;
        box-shadow: 0 20px 50px rgba(0, 0, 0, 0.4), inset 0 1px 0 rgba(255, 255, 255, 0.2) !important;
    }}

    .apple-hero::before {{
        content: '';
        position: absolute;
        top: 0; left: 0; right: 0; height: 3px;
        background: var(--accent-grad);
        filter: drop-shadow(0 0 8px var(--accent-primary));
    }}

    .hero-title {{
        font-size: 2.3rem !important;
        font-weight: 800 !important;
        background: linear-gradient(120deg, #FFFFFF 30%, #D4D4D8 70%, var(--accent-primary) 100%) !important;
        -webkit-background-clip: text !important;
        -webkit-text-fill-color: transparent !important;
        margin-bottom: 6px !important;
        letter-spacing: -0.04em !important;
    }}

    .hero-caption {{
        color: var(--text-secondary) !important;
        font-size: 1.05rem !important;
        font-weight: 400 !important;
        line-height: 1.5 !important;
    }}

    /* Status Pill Badges */
    .apple-pill {{
        display: inline-flex;
        align-items: center;
        gap: 6px;
        background: var(--badge-bg) !important;
        color: var(--badge-text) !important;
        border: 1px solid rgba(255, 255, 255, 0.1) !important;
        border-radius: 9999px !important;
        padding: 5px 14px !important;
        font-size: 0.82rem !important;
        font-weight: 600 !important;
        letter-spacing: 0.02em !important;
        text-transform: uppercase !important;
        box-shadow: 0 2px 10px var(--glow) !important;
    }}

    /* Pulse Dot Animation */
    .pulse-dot {{
        width: 8px;
        height: 8px;
        border-radius: 50%;
        background-color: var(--accent-primary);
        box-shadow: 0 0 10px var(--accent-primary);
        animation: pulseAnimation 2s infinite ease-in-out;
    }}

    @keyframes pulseAnimation {{
        0% {{ transform: scale(0.95); opacity: 0.7; }}
        50% {{ transform: scale(1.35); opacity: 1; filter: brightness(1.3); }}
        100% {{ transform: scale(0.95); opacity: 0.7; }}
    }}

    /* Polished Primary Buttons */
    button[kind="primary"], .stButton > button[kind="primary"] {{
        background: var(--accent-grad) !important;
        color: #FFFFFF !important;
        font-weight: 700 !important;
        font-size: 0.98rem !important;
        padding: 12px 26px !important;
        border: none !important;
        border-radius: 14px !important;
        box-shadow: 0 8px 24px var(--glow),
                    inset 0 1px 0 rgba(255, 255, 255, 0.35) !important;
        transition: all 0.25s cubic-bezier(0.16, 1, 0.3, 1) !important;
    }}

    button[kind="primary"]:hover, .stButton > button[kind="primary"]:hover {{
        transform: translateY(-2px) scale(1.02) !important;
        box-shadow: 0 12px 30px var(--glow),
                    inset 0 1px 0 rgba(255, 255, 255, 0.5) !important;
    }}

    button[kind="secondary"], .stButton > button[kind="secondary"] {{
        background: rgba(255, 255, 255, 0.06) !important;
        backdrop-filter: blur(12px) !important;
        color: #F4F4F5 !important;
        font-weight: 600 !important;
        border: 1px solid rgba(255, 255, 255, 0.14) !important;
        border-radius: 14px !important;
        padding: 10px 22px !important;
        transition: all 0.22s cubic-bezier(0.16, 1, 0.3, 1) !important;
    }}

    button[kind="secondary"]:hover, .stButton > button[kind="secondary"]:hover {{
        background: rgba(255, 255, 255, 0.12) !important;
        border-color: rgba(255, 255, 255, 0.28) !important;
        transform: translateY(-1px) !important;
    }}

    /* Streamlit Input Fields & Select Boxes */
    div[data-baseweb="input"] > div,
    div[data-baseweb="select"] > div {{
        background: rgba(18, 20, 30, 0.85) !important;
        border: 1px solid rgba(255, 255, 255, 0.12) !important;
        border-radius: 12px !important;
        color: #FFFFFF !important;
        transition: border-color 0.2s ease, box-shadow 0.2s ease !important;
    }}

    div[data-baseweb="input"] > div:focus-within,
    div[data-baseweb="select"] > div:focus-within {{
        border-color: var(--accent-primary) !important;
        box-shadow: 0 0 16px var(--glow) !important;
    }}

    /* Sliders Styling */
    div[data-testid="stSlider"] > div > div > div {{
        background: var(--accent-grad) !important;
    }}

    /* Progress Bar */
    div[data-testid="stProgress"] > div > div > div {{
        background: var(--accent-grad) !important;
        border-radius: 9999px !important;
        box-shadow: 0 0 14px var(--accent-primary) !important;
    }}

    /* Sidebar Glass Styling */
    section[data-testid="stSidebar"] {{
        background: rgba(12, 13, 20, 0.85) !important;
        backdrop-filter: blur(28px) !important;
        -webkit-backdrop-filter: blur(28px) !important;
        border-right: 1px solid rgba(255, 255, 255, 0.08) !important;
    }}

    /* Radio navigation item pills */
    div[data-testid="stRadio"] > div {{
        gap: 8px !important;
    }}

    div[data-testid="stRadio"] label {{
        background: rgba(255, 255, 255, 0.04) !important;
        border: 1px solid rgba(255, 255, 255, 0.08) !important;
        border-radius: 12px !important;
        padding: 8px 16px !important;
        transition: all 0.2s ease !important;
    }}

    div[data-testid="stRadio"] label:hover {{
        background: rgba(255, 255, 255, 0.08) !important;
        border-color: rgba(255, 255, 255, 0.18) !important;
    }}

    /* Metrics Cards */
    div[data-testid="stMetric"] {{
        background: rgba(255, 255, 255, 0.03) !important;
        border: 1px solid rgba(255, 255, 255, 0.09) !important;
        border-radius: 16px !important;
        padding: 16px 20px !important;
        backdrop-filter: blur(12px) !important;
    }}

    /* Custom Scrollbar */
    ::-webkit-scrollbar {{
        width: 8px;
        height: 8px;
    }}
    ::-webkit-scrollbar-track {{
        background: rgba(0, 0, 0, 0.2);
    }}
    ::-webkit-scrollbar-thumb {{
        background: rgba(255, 255, 255, 0.15);
        border-radius: 4px;
    }}
    ::-webkit-scrollbar-thumb:hover {{
        background: var(--accent-primary);
    }}
    </style>
    """


def render_hero(title: str, subtitle: str, badge: str = "APPLE DESIGN STUDIO"):
    """Returns HTML for the Apple-styled Hero header."""
    return f"""
    <div class="apple-hero">
        <div style="display: flex; justify-content: space-between; align-items: flex-start; margin-bottom: 12px;">
            <div class="apple-pill">
                <span class="pulse-dot"></span>
                {badge}
            </div>
            <div style="font-family: 'JetBrains Mono', monospace; font-size: 0.78rem; color: #71717A;">
                AGY • ENGINE v1.2
            </div>
        </div>
        <div class="hero-title">{title}</div>
        <div class="hero-caption">{subtitle}</div>
    </div>
    """


def render_glass_card(title: str, content: str, icon: str = "✨", badge: str = "") -> str:
    """Returns a standalone Apple glass card snippet."""
    badge_html = f'<span class="apple-pill">{badge}</span>' if badge else ""
    return f"""
    <div class="apple-card">
        <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 14px;">
            <div style="font-size: 1.15rem; font-weight: 700; color: #FFFFFF; display: flex; align-items: center; gap: 8px;">
                <span>{icon}</span> {title}
            </div>
            {badge_html}
        </div>
        <div>{content}</div>
    </div>
    """
