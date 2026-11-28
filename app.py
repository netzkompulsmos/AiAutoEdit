"""
Video Template Cloner - Apple Design Studio Edition
An ultra-polished, fluid, Apple-inspired Web UI for creating TikTok/Reels music & lyric edit videos.
Features:
- 4 Vibrant Color Modes (Midnight Nebula, Sunset Mirage, Cyber Emerald, Deep Aurora)
- Liquid Glass Material (frosted blur, radiant gradient highlights, smooth micro-interactions)
- Studio Multi-Page Navigation (Overview, Analysis Lab, Template Studio, Render Lounge, Library)
- High-contrast, vivid aesthetics with fluid animations
"""

import os
import glob
import time
import tempfile
import streamlit as st
from PIL import Image

from core.ffmpeg_utils import ensure_ffmpeg_in_path
ensure_ffmpeg_in_path()

from core.ui_theme import THEMES, get_css, render_hero, render_glass_card
from core.template_manager import TemplateManager, DEFAULT_FIELDS, DEFAULT_SETTINGS
from core.video_analyzer import analyze_reference_video
from core.audio_analyzer import AudioAnalyzer
from core.lyrics_processor import LyricsProcessor, COPYRIGHT_WARNING
from core.render_engine import RenderEngine

st.set_page_config(
    page_title="Video Template Cloner Studio",
    page_icon="🎬",
    layout="wide",
    initial_sidebar_state="expanded"
)

mgr = TemplateManager()

# ---------------------------------------------------------------------------
# Sidebar: Vibrant Theme & Page Navigation
# ---------------------------------------------------------------------------
with st.sidebar:
    st.markdown("""
    <div style="padding: 10px 0 16px 0; display: flex; align-items: center; gap: 10px;">
        <span style="font-size: 1.8rem;">🎬</span>
        <div>
            <div style="font-size: 1.15rem; font-weight: 800; color: #FFF; letter-spacing: -0.03em;">Template Cloner</div>
            <div style="font-size: 0.75rem; color: #71717A; text-transform: uppercase; letter-spacing: 0.05em;">Pro Studio</div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    # Vibrant Theme Selector
    st.markdown("**🎨 VIBRANT COLOR MODE**")
    theme_choice = st.selectbox(
        "Color Palette",
        list(THEMES.keys()),
        index=0,
        label_visibility="collapsed"
    )

    st.markdown("---")

    # Multi-Page Navigation
    st.markdown("**🧭 STUDIO WORKSPACE**")
    page_choice = st.radio(
        "Navigation",
        [
            "🏠 Studio Overview",
            "🔍 Video Analysis Lab",
            "🎛️ Template & Physics Studio",
            "⚡ Render & Export Lounge",
            "📂 Template Library"
        ],
        label_visibility="collapsed"
    )

    st.markdown("---")

    # Quick System Status Card
    templates_count = len(mgr.list_templates())
    st.markdown(f"""
    <div style="background: rgba(255,255,255,0.03); border: 1px solid rgba(255,255,255,0.08); border-radius: 14px; padding: 14px; font-size: 0.82rem;">
        <div style="display:flex; justify-content:space-between; margin-bottom: 6px;">
            <span style="color:#A1A1AA;">Saved Templates:</span>
            <span style="color:#FFF; font-weight:700;">{templates_count}</span>
        </div>
        <div style="display:flex; justify-content:space-between; margin-bottom: 6px;">
            <span style="color:#A1A1AA;">Engine Hardware:</span>
            <span style="color:#34D399; font-weight:700;">GPU / CPU Ready</span>
        </div>
        <div style="display:flex; justify-content:space-between;">
            <span style="color:#A1A1AA;">FFmpeg Stream:</span>
            <span style="color:#38BDF8; font-weight:700;">Active Pipe</span>
        </div>
    </div>
    """, unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)
    st.caption("⚖️ " + COPYRIGHT_WARNING)

# Inject Apple Liquid Glass Dynamic Stylesheet
st.markdown(get_css(theme_choice), unsafe_allow_html=True)


# ============================================================================
# PAGE 1: STUDIO OVERVIEW
# ============================================================================
if page_choice == "🏠 Studio Overview":
    st.markdown(render_hero(
        title="TikTok & Reels Music Edit Studio",
        subtitle="Extract visual rhythm, camera physics, and color palettes from reference videos, then render new beat-synced videos with zero RAM overhead.",
        badge="STUDIO DASHBOARD"
    ), unsafe_allow_html=True)

    # 4 Stat Cards
    c1, c2, c3, c4 = st.columns(4)
    with c1:
        st.metric("Total Presets", "3 Ready", "Code • Spotify • Search")
    with c2:
        st.metric("Video Pipeline", "FFmpeg Raw Pipe", "Low RAM Streaming")
    with c3:
        st.metric("Audio Analysis", "Librosa + Scipy", "Beat Sync & RMS")
    with c4:
        st.metric("Active Theme", theme_choice.split()[0], "Dynamic Glow")

    st.markdown("<br>", unsafe_allow_html=True)

    # Preset Showcase Cards
    st.subheader("✨ Available Design Presets")
    col_p1, col_p2, col_p3 = st.columns(3)

    with col_p1:
        st.markdown("""
        <div class="apple-card">
            <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 12px;">
                <span class="apple-pill">9:16 VERTICAL</span>
                <span style="font-size: 1.3rem;">💻</span>
            </div>
            <div style="font-size: 1.2rem; font-weight: 700; color: #FFF; margin-bottom: 8px;">code_editor_lyrics</div>
            <div style="color: #94A3B8; font-size: 0.88rem; line-height: 1.5; margin-bottom: 16px;">
                Dark IDE background with starry particles, neon syntax comments, live typing caret, and bottom status bar.
            </div>
            <div style="font-size: 0.78rem; color: #38BDF8; font-family: 'JetBrains Mono', monospace;">
                Best for: Rap, Lo-Fi, Developer Beats
            </div>
        </div>
        """, unsafe_allow_html=True)

    with col_p2:
        st.markdown("""
        <div class="apple-card">
            <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 12px;">
                <span class="apple-pill">16:9 LANDSCAPE</span>
                <span style="font-size: 1.3rem;">🎵</span>
            </div>
            <div style="font-size: 1.2rem; font-weight: 700; color: #FFF; margin-bottom: 8px;">spotify_card_bw</div>
            <div style="color: #94A3B8; font-size: 0.88rem; line-height: 1.5; margin-bottom: 16px;">
                High-contrast monochrome black-hole aesthetic, 3D floating glass player card with real-time waveform bars.
            </div>
            <div style="font-size: 0.78rem; color: #F43F5E; font-family: 'JetBrains Mono', monospace;">
                Best for: Atmospheric, R&B, Cinematic
            </div>
        </div>
        """, unsafe_allow_html=True)

    with col_p3:
        st.markdown("""
        <div class="apple-card">
            <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 12px;">
                <span class="apple-pill">4:5 OR 9:16</span>
                <span style="font-size: 1.3rem;">🔍</span>
            </div>
            <div style="font-size: 1.2rem; font-weight: 700; color: #FFF; margin-bottom: 8px;">search_to_player_lyrics</div>
            <div style="color: #94A3B8; font-size: 0.88rem; line-height: 1.5; margin-bottom: 16px;">
                App-style search bar typing intro that zooms on the beat into a floating player card with serif uppercase lyrics.
            </div>
            <div style="font-size: 0.78rem; color: #10B981; font-family: 'JetBrains Mono', monospace;">
                Best for: TikTok Viral, Pop, Indie
            </div>
        </div>
        """, unsafe_allow_html=True)

    # Quick Workflow Steps
    st.markdown("<br>", unsafe_allow_html=True)
    st.subheader("🚀 Quick 3-Step Workflow")
    st.markdown("""
    <div style="display: grid; grid-template-columns: repeat(3, 1fr); gap: 16px;">
        <div class="apple-card" style="margin-bottom: 0;">
            <div style="color: #A855F7; font-weight: 800; font-size: 1.3rem; margin-bottom: 6px;">01. Analyze</div>
            <div style="font-weight: 600; color: #FFF; margin-bottom: 4px;">Upload Reference Video</div>
            <div style="color: #94A3B8; font-size: 0.85rem;">Extract contact sheet, camera motion, scene cuts, and dominant colors.</div>
        </div>
        <div class="apple-card" style="margin-bottom: 0;">
            <div style="color: #EC4899; font-weight: 800; font-size: 1.3rem; margin-bottom: 6px;">02. Tune</div>
            <div style="font-weight: 600; color: #FFF; margin-bottom: 4px;">Physics & Preset Studio</div>
            <div style="color: #94A3B8; font-size: 0.85rem;">Adjust beat zoom punch, 3D sway tilt, glow bloom, and placeholders.</div>
        </div>
        <div class="apple-card" style="margin-bottom: 0;">
            <div style="color: #06B6D4; font-weight: 800; font-size: 1.3rem; margin-bottom: 6px;">03. Export</div>
            <div style="font-weight: 600; color: #FFF; margin-bottom: 4px;">Render New Edit</div>
            <div style="color: #94A3B8; font-size: 0.85rem;">Drop in your song + photo, test a 5-second fast preview, and export in full HD.</div>
        </div>
    </div>
    """, unsafe_allow_html=True)


# ============================================================================
# PAGE 2: VIDEO ANALYSIS LAB
# ============================================================================
elif page_choice == "🔍 Video Analysis Lab":
    st.markdown(render_hero(
        title="Video Analysis & Template Extraction",
        subtitle="Upload a TikTok edit you love. The engine extracts resolution, cuts, contact sheet frames (~2 FPS), dominant color palette, and audio-visual beat sync.",
        badge="ANALYSIS LAB"
    ), unsafe_allow_html=True)

    col_up1, col_up2 = st.columns([1, 1], gap="large")

    with col_up1:
        st.markdown("### 📥 Reference Video")
        uploaded_video = st.file_uploader(
            "Upload Reference MP4 / MOV / MKV",
            type=["mp4", "mov", "mkv", "webm"],
            help="Drop any video you want to clone the visual style from."
        )

        template_name_input = st.text_input(
            "Template Name",
            value="my_tiktok_template",
            help="Unique identifier for saving under templates/<name>"
        )

        preset_choice = st.selectbox(
            "Target Preset Mapping",
            ["Auto-detect from aspect ratio", "code_editor_lyrics", "spotify_card_bw", "search_to_player_lyrics"]
        )

        analyze_btn = st.button("⚡ Start Intelligent Analysis", type="primary", use_container_width=True)

    with col_up2:
        st.markdown("### 👁️ Video Preview")
        if uploaded_video:
            st.video(uploaded_video)
        else:
            # Show sample placeholder
            sample_ref_path = "sample_assets/sample_reference.mp4"
            if os.path.exists(sample_ref_path):
                st.caption("Sample reference available in project:")
                st.video(sample_ref_path)
            else:
                st.info("Upload a video to preview it here.")

    # Execute Analysis
    if analyze_btn and uploaded_video:
        with st.spinner("Analyzing frames, detecting scene cuts, and extracting beat correlation..."):
            suffix = os.path.splitext(uploaded_video.name)[1] or ".mp4"
            with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp_f:
                tmp_f.write(uploaded_video.read())
                temp_video_path = tmp_f.name

            preset_param = None if preset_choice.startswith("Auto") else preset_choice
            try:
                tdata = analyze_reference_video(
                    video_path=temp_video_path,
                    template_name=template_name_input,
                    preset_override=preset_param
                )
                st.session_state["active_template"] = template_name_input
                st.success(f"🎉 Analysis Complete! Template saved to `templates/{template_name_input}/`")
            except Exception as e:
                st.error(f"Analysis failed: {e}")
            finally:
                if os.path.exists(temp_video_path):
                    try:
                        os.remove(temp_video_path)
                    except OSError:
                        pass

    # Display Analysis Dashboard if template exists
    active_name = st.session_state.get("active_template", template_name_input)
    tpath = mgr.get_template_path(active_name)
    if os.path.exists(tpath):
        data = mgr.load_template(active_name)
        st.markdown("<br><hr style='border-color: rgba(255,255,255,0.08);'>", unsafe_allow_html=True)
        st.subheader(f"📊 Extraction Report: `{active_name}`")

        # Metrics Row
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Dimensions", f"{data['format']['width']}x{data['format']['height']}")
        m2.metric("FPS & Length", f"{data['format']['fps']} fps • {data['format']['duration']}s")
        m3.metric("Detected Preset", data.get("preset", "auto"))
        m4.metric("Reactivity", f"{data['beat_reactions']['visual_reactivity'].upper()}", f"corr {data['beat_reactions']['correlation']}")

        # AI Vision Description Banner
        if data.get("description"):
            st.markdown(f"""
            <div class="apple-card" style="border-left: 4px solid var(--accent-primary);">
                <div style="font-weight: 700; color: #FFF; margin-bottom: 4px;">🧠 Style & Typography Analysis:</div>
                <div style="color: #CBD5E1; font-size: 0.95rem; line-height: 1.5;">{data['description']}</div>
            </div>
            """, unsafe_allow_html=True)

        # Dominant Color Palette
        st.markdown("#### 🎨 Dominant Palette (K-Means)")
        pal_cols = st.columns(len(data.get("palette", [])))
        for idx, hex_color in enumerate(data.get("palette", [])):
            with pal_cols[idx]:
                st.markdown(f"""
                <div style="background-color: {hex_color}; height: 56px; border-radius: 12px; border: 1px solid rgba(255,255,255,0.18);
                            display: flex; align-items: center; justify-content: center; color: #FFF; font-weight: 700; font-size: 0.85rem;
                            box-shadow: 0 4px 14px rgba(0,0,0,0.4); text-shadow: 0 1px 3px #000;">
                    {hex_color}
                </div>
                """, unsafe_allow_html=True)

        # Contact Sheet Frames Carousel
        st.markdown("<br>", unsafe_allow_html=True)
        st.markdown("#### 🎞️ Contact Sheet Filmstrip (~2 FPS)")
        frames_dir = mgr.get_frames_dir(active_name)
        frame_imgs = sorted(glob.glob(os.path.join(frames_dir, "frame_*.jpg")))
        if frame_imgs:
            cols = st.columns(min(6, len(frame_imgs)))
            for i, fpath in enumerate(frame_imgs[:12]):
                with cols[i % len(cols)]:
                    st.image(fpath, caption=f"Frame #{i+1}", use_container_width=True)

        # Scene Cuts Timeline
        if data.get("scenes"):
            st.markdown("<br>", unsafe_allow_html=True)
            st.markdown("#### ⏱️ Detected Scene Cuts")
            scenes_html = "".join([
                f'<span class="apple-pill" style="margin-right:8px; margin-bottom:8px;">Cut #{idx+1}: {s["start"]}s - {s["end"]}s ({s.get("type", "scene")})</span>'
                for idx, s in enumerate(data["scenes"][:8])
            ])
            st.markdown(f"<div style='display:flex; flex-wrap:wrap;'>{scenes_html}</div>", unsafe_allow_html=True)


# ============================================================================
# PAGE 3: TEMPLATE & PHYSICS STUDIO
# ============================================================================
elif page_choice == "🎛️ Template & Physics Studio":
    st.markdown(render_hero(
        title="Template & Physics Studio",
        subtitle="Fine-tune procedural motion, 3D camera sway, beat-reactive zoom punch, glow bloom, and text placeholder defaults.",
        badge="PHYSICS STUDIO"
    ), unsafe_allow_html=True)

    templates = mgr.list_templates()
    if not templates:
        st.info("No saved templates found. Analyze a video first or initialize the default templates.")
        if st.button("Create Sample Starter Template", type="primary"):
            mgr.save_template("tiktok_neon", {
                "name": "tiktok_neon",
                "preset": "search_to_player_lyrics",
                "format": {"width": 1080, "height": 1920, "fps": 30, "duration": 15.0},
                "palette": ["#111111", "#1DB954", "#FFFFFF", "#333333", "#888888"],
                "settings": DEFAULT_SETTINGS.copy(),
                "fields": DEFAULT_FIELDS.copy()
            })
            st.rerun()
    else:
        selected_template = st.selectbox("Select Active Template", templates)
        t_data = mgr.load_template(selected_template)

        col_p1, col_p2 = st.columns([1, 1], gap="large")

        with col_p1:
            st.markdown("### 🎛️ Physics Sliders & Preset")
            new_preset = st.selectbox(
                "Active Preset Layout",
                ["code_editor_lyrics", "spotify_card_bw", "search_to_player_lyrics"],
                index=["code_editor_lyrics", "spotify_card_bw", "search_to_player_lyrics"].index(t_data.get("preset", "search_to_player_lyrics"))
            )

            cur_settings = t_data.get("settings", DEFAULT_SETTINGS)
            
            zoom_str = st.slider("💥 Beat Zoom Punch Scale", 1.0, 1.45, float(cur_settings.get("zoom_strength", 1.15)), 0.01)
            tilt_str = st.slider("📐 3D Camera Sway Tilt (°)", 0.0, 15.0, float(cur_settings.get("tilt_strength", 6.0)), 0.5)
            glow_str = st.slider("✨ Audio Loudness Bloom / Glow", 0.0, 3.0, float(cur_settings.get("glow_intensity", 1.2)), 0.05)
            glitch_str = st.slider("⚡ Chromatic RGB Glitch Offset", 0.0, 3.0, float(cur_settings.get("glitch_intensity", 1.0)), 0.1)
            font_size = st.slider("🔤 Lyric Font Size (px)", 24, 76, int(cur_settings.get("font_size", 42)), 2)

            t_desc = st.text_area("Template Description / Notes", value=t_data.get("description", ""), height=90)

        with col_p2:
            st.markdown("### 🏷️ Placeholder Field Defaults")
            st.caption("These default tokens can be overridden anytime in the UI or CLI.")
            cur_fields = t_data.get("fields", DEFAULT_FIELDS)
            new_fields = {}
            for k, default_val in cur_fields.items():
                new_fields[k] = st.text_input(f"Token: {{{k}}}", value=str(default_val), key=f"field_edit_{k}")

        st.markdown("<br>", unsafe_allow_html=True)
        if st.button("💾 Save Template Configuration", type="primary", use_container_width=True):
            t_data["preset"] = new_preset
            t_data["description"] = t_desc
            t_data["settings"] = {
                "zoom_strength": zoom_str,
                "tilt_strength": tilt_str,
                "glow_intensity": glow_str,
                "glitch_intensity": glitch_str,
                "font_size": font_size
            }
            t_data["fields"] = new_fields
            mgr.save_template(selected_template, t_data)
            st.success(f"✅ Successfully saved configuration to `templates/{selected_template}/template.json`!")


# ============================================================================
# PAGE 4: RENDER & EXPORT LOUNGE
# ============================================================================
elif page_choice == "⚡ Render & Export Lounge":
    st.markdown(render_hero(
        title="Render & Export Lounge",
        subtitle="Combine your template with a new song, album artwork, and synchronized lyrics. Generates frame-by-frame directly to FFmpeg with zero disk bloat.",
        badge="RENDER STUDIO"
    ), unsafe_allow_html=True)

    templates = mgr.list_templates()
    if not templates:
        st.warning("Please create or analyze a template first in the Analysis Lab.")
    else:
        col_r1, col_r2 = st.columns([1, 1], gap="large")

        with col_r1:
            st.markdown("### 🎵 Media Input")
            gen_template = st.selectbox("Selected Template", templates, key="gen_template_select_lounge")
            t_active = mgr.load_template(gen_template)

            uploaded_song = st.file_uploader("Upload New Song (MP3, WAV, M4A, FLAC)", type=["mp3", "wav", "m4a", "flac", "ogg"])
            uploaded_photo = st.file_uploader("Upload Background / Cover Photo (JPG, PNG)", type=["jpg", "jpeg", "png"])

            st.markdown("#### 📐 Aspect Ratio & Resolution")
            res_option = st.radio(
                "Export Dimensions",
                [
                    "📱 Vertical 9:16 (1080x1920) • TikTok / Reels",
                    "🖥️ Landscape 16:9 (1920x1080) • YouTube / Desktop",
                    "🖼️ Portrait 4:5 (1080x1350) • Instagram Feed",
                    "🔒 Keep Original Template Resolution"
                ],
                index=0
            )
            res_dict = {
                "📱 Vertical 9:16 (1080x1920) • TikTok / Reels": (1080, 1920),
                "🖥️ Landscape 16:9 (1920x1080) • YouTube / Desktop": (1920, 1080),
                "🖼️ Portrait 4:5 (1080x1350) • Instagram Feed": (1080, 1350),
                "🔒 Keep Original Template Resolution": (t_active["format"]["width"], t_active["format"]["height"])
            }
            target_res = res_dict[res_option]

        with col_r2:
            st.markdown("### ✏️ Content & Typography Overrides")
            active_fields = t_active.get("fields", DEFAULT_FIELDS)
            render_fields = {}
            f_cols = st.columns(2)
            for i, (k, val) in enumerate(active_fields.items()):
                with f_cols[i % 2]:
                    render_fields[k] = st.text_input(f"{k}", value=val, key=f"render_{k}")

            st.markdown("#### 📜 Lyrics Timeline Editor")
            sample_lyrics_default = (
                "2.0 | First line of the song\n"
                "6.0 | Watching the night fade away\n"
                "10.5 | And the beat hits right now\n"
                "15.0 | Outro echoes in the dark"
            )
            lyrics_input = st.text_area(
                "Lyrics (format: 'seconds | line' or '[mm:ss.xx] line' or plain text)",
                value=sample_lyrics_default,
                height=130,
                help="Supports timestamp format 'seconds | line', LRC tags '[00:12.50] line', or plain text lines."
            )

        st.markdown("<br><hr style='border-color: rgba(255,255,255,0.08);'>", unsafe_allow_html=True)

        col_act1, col_act2 = st.columns(2, gap="medium")
        with col_act1:
            preview_btn = st.button("⚡ Fast 5-Second Preview", type="secondary", use_container_width=True)
        with col_act2:
            render_btn = st.button("🎬 Render Full Video", type="primary", use_container_width=True)

        prog_bar = st.progress(0.0)
        status_box = st.empty()

        # Handle Render Execution
        if (preview_btn or render_btn) and uploaded_song:
            audio_suffix = os.path.splitext(uploaded_song.name)[1] or ".mp3"
            with tempfile.NamedTemporaryFile(delete=False, suffix=audio_suffix) as tmp_audio:
                tmp_audio.write(uploaded_song.read())
                temp_audio_path = tmp_audio.name

            temp_photo_path = None
            if uploaded_photo:
                photo_suffix = os.path.splitext(uploaded_photo.name)[1] or ".jpg"
                with tempfile.NamedTemporaryFile(delete=False, suffix=photo_suffix) as tmp_p:
                    tmp_p.write(uploaded_photo.read())
                    temp_photo_path = tmp_p.name

            parsed_lyrics = LyricsProcessor.parse_lyrics_text(lyrics_input)

            mode_prefix = "preview" if preview_btn else "final"
            out_filename = f"{mode_prefix}_{gen_template}_{int(time.time())}.mp4"
            out_filepath = os.path.abspath(out_filename)

            def update_progress(cur, total, pct, eta):
                prog_bar.progress(min(1.0, cur / total))
                status_box.markdown(f"""
                <div style="background: rgba(255,255,255,0.04); border: 1px solid rgba(255,255,255,0.1); border-radius: 12px; padding: 10px 16px; margin-top: 10px; display:flex; justify-content:space-between; align-items:center;">
                    <span style="color:#FFF; font-weight:600;">Rendering: {pct:.1f}% ({cur}/{total} frames)</span>
                    <span class="apple-pill">ETA: {eta}</span>
                </div>
                """, unsafe_allow_html=True)

            try:
                engine = RenderEngine(t_active)
                engine.render(
                    song_path=temp_audio_path,
                    photo_path=temp_photo_path,
                    output_path=out_filepath,
                    lyrics_data=parsed_lyrics,
                    field_overrides=render_fields,
                    custom_resolution=target_res,
                    preview_mode=preview_btn,
                    preview_duration=5.0,
                    progress_callback=update_progress
                )
                prog_bar.progress(1.0)
                status_box.success("🎉 Video rendering complete!")

                st.markdown("<br>", unsafe_allow_html=True)
                st.subheader("📺 Output Video Player")
                st.video(out_filepath)

                # Direct Download Button
                with open(out_filepath, "rb") as f:
                    st.download_button(
                        label="⬇️ Download Exported MP4 Video",
                        data=f,
                        file_name=os.path.basename(out_filepath),
                        mime="video/mp4",
                        use_container_width=True
                    )
            except Exception as e:
                st.error(f"Render failed: {e}")
            finally:
                if os.path.exists(temp_audio_path):
                    try:
                        os.remove(temp_audio_path)
                    except OSError:
                        pass
                if temp_photo_path and os.path.exists(temp_photo_path):
                    try:
                        os.remove(temp_photo_path)
                    except OSError:
                        pass
        elif (preview_btn or render_btn) and not uploaded_song:
            # Fallback to sample song if available
            sample_song_path = "sample_assets/sample_song.wav"
            sample_photo_path = "sample_assets/sample_cover.jpg"
            if os.path.exists(sample_song_path):
                st.info("ℹ️ No song uploaded. Click below to render using the built-in sample track!")
                if st.button("Render with Sample Assets"):
                    parsed_lyrics = LyricsProcessor.parse_lyrics_text(lyrics_input)
                    out_filepath = os.path.abspath(f"sample_export_{int(time.time())}.mp4")
                    engine = RenderEngine(t_active)
                    engine.render(
                        song_path=sample_song_path,
                        photo_path=sample_photo_path,
                        output_path=out_filepath,
                        lyrics_data=parsed_lyrics,
                        field_overrides=render_fields,
                        preview_mode=True,
                        preview_duration=3.0
                    )
                    st.video(out_filepath)
            else:
                st.error("Please upload an audio song file first.")


# ============================================================================
# PAGE 5: TEMPLATE LIBRARY
# ============================================================================
elif page_choice == "📂 Template Library":
    st.markdown(render_hero(
        title="Template Library & Asset Manager",
        subtitle="Manage, inspect, and organize all stored templates, contact sheets, and preset overrides.",
        badge="LIBRARY"
    ), unsafe_allow_html=True)

    templates = mgr.list_templates()
    if not templates:
        st.info("No templates in library yet.")
    else:
        for tname in templates:
            t_info = mgr.load_template(tname)
            frames_dir = mgr.get_frames_dir(tname)
            first_frame = glob.glob(os.path.join(frames_dir, "frame_0001.jpg"))

            col_lib1, col_lib2 = st.columns([1, 3], gap="medium")
            with col_lib1:
                if first_frame and os.path.exists(first_frame[0]):
                    st.image(first_frame[0], caption="Cover Frame", use_container_width=True)
                else:
                    st.markdown("""
                    <div style="background: rgba(255,255,255,0.05); height: 160px; border-radius: 12px; display:flex; align-items:center; justify-content:center; color:#71717A;">
                        No Preview
                    </div>
                    """, unsafe_allow_html=True)

            with col_lib2:
                st.markdown(f"### `{tname}`")
                st.markdown(f"**Preset:** `{t_info.get('preset')}` • **Format:** {t_info['format']['width']}x{t_info['format']['height']} @ {t_info['format']['fps']} fps")
                st.markdown(f"**Description:** {t_info.get('description', 'N/A')}")
                
                # Palette chips
                pal_html = " ".join([
                    f"<span style='display:inline-block; width:18px; height:18px; background-color:{c}; border-radius:4px; vertical-align:middle; border:1px solid #444;'></span>"
                    for c in t_info.get("palette", [])
                ])
                st.markdown(f"**Palette:** {pal_html}", unsafe_allow_html=True)

            st.markdown("<hr style='border-color: rgba(255,255,255,0.06);'>", unsafe_allow_html=True)
