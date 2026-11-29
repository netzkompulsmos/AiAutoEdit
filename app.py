"""
Video Template Cloner - Apple Design Studio Edition (v2.0)
An ultra-polished, fluid, Apple-inspired Web UI for creating TikTok/Reels music & lyric edit videos.
Features:
- Declarative Template Specification (v2.0) as the Single Source of Truth
- Video Analysis Lab with OCR text region detection & automatic draft template generation
- Interactive Side-by-Side Template Editor with Live Time Slider & Layer Property Inspection
- Round-Trip SSIM Fidelity Verification with Auto-Fix Optimization Loop
- My Templates Lifecycle Manager (Use, Rename, Duplicate, Delete, Export zip, Import zip)
- 4 Vibrant Color Modes & Liquid Glass Material UI
"""

import os
import glob
import time
import json
import hashlib
import tempfile
import pandas as pd
import numpy as np
import cv2
import streamlit as st
from PIL import Image

from core.ffmpeg_utils import ensure_ffmpeg_in_path
ensure_ffmpeg_in_path()

from core.ui_theme import THEMES, get_css, render_hero
from core.template_manager import TemplateManager, DEFAULT_FIELDS, DEFAULT_SETTINGS
from core.analyze import analyze_reference_video
from core.verify import round_trip_verify
from core.render import TemplateRenderer
from core.render_engine import RenderEngine
from core.lyrics_processor import LyricsProcessor, COPYRIGHT_WARNING
from core.prompt_director import PromptDirector, PROMPT_PRESETS

st.set_page_config(
    page_title="Video Template Cloner Studio",
    page_icon="🎬",
    layout="wide",
    initial_sidebar_state="expanded"
)

mgr = TemplateManager()

LANG_MAP = {
    "Auto-detect (Default)": "auto",
    "English": "en",
    "Spanish": "es",
    "French": "fr",
    "Korean": "ko",
    "Japanese": "ja",
    "Khmer": "km",
    "German": "de",
    "Chinese": "zh",
    "Indonesian": "id",
    "Tagalog": "tl",
    "Vietnamese": "vi",
    "Thai": "th",
    "Arabic": "ar",
    "Italian": "it",
    "Portuguese": "pt",
    "Russian": "ru",
    "Hindi": "hi"
}

# ---------------------------------------------------------------------------
# Sidebar: Vibrant Theme & Page Navigation
# ---------------------------------------------------------------------------
with st.sidebar:
    st.markdown("""
    <div style="padding: 10px 0 16px 0; display: flex; align-items: center; gap: 10px;">
        <span style="font-size: 1.8rem;">🎬</span>
        <div>
            <div style="font-size: 1.15rem; font-weight: 800; color: #FFF; letter-spacing: -0.03em;">Template Cloner</div>
            <div style="font-size: 0.75rem; color: #71717A; text-transform: uppercase; letter-spacing: 0.05em;">Studio v2.0</div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    st.markdown("**🎨 VIBRANT COLOR MODE**")
    theme_choice = st.selectbox(
        "Color Palette",
        list(THEMES.keys()),
        index=0,
        label_visibility="collapsed"
    )

    st.markdown("---")

    st.markdown("**🧭 STUDIO WORKSPACE**")
    page_choice = st.radio(
        "Navigation",
        [
            "🏠 Studio Overview",
            "🪄 AI Prompt-to-Video",
            "🔍 Video Analysis Lab",
            "🎛️ Edit Template & Layers",
            "🔬 Fidelity Verification Lab",
            "⚡ Render & Export Lounge",
            "📂 My Templates"
        ],
        label_visibility="collapsed"
    )

    st.markdown("---")

    templates_count = len(mgr.list_templates())
    st.markdown(f"""
    <div style="background: rgba(255,255,255,0.03); border: 1px solid rgba(255,255,255,0.08); border-radius: 14px; padding: 14px; font-size: 0.82rem;">
        <div style="display:flex; justify-content:space-between; margin-bottom: 6px;">
            <span style="color:#A1A1AA;">Saved Templates:</span>
            <span style="color:#FFF; font-weight:700;">{templates_count}</span>
        </div>
        <div style="display:flex; justify-content:space-between; margin-bottom: 6px;">
            <span style="color:#A1A1AA;">Render Pipeline:</span>
            <span style="color:#34D399; font-weight:700;">Declarative v2.0</span>
        </div>
        <div style="display:flex; justify-content:space-between;">
            <span style="color:#A1A1AA;">Fidelity Check:</span>
            <span style="color:#38BDF8; font-weight:700;">SSIM + Auto-Fix</span>
        </div>
    </div>
    """, unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)
    st.caption("⚖️ " + COPYRIGHT_WARNING)

st.markdown(get_css(theme_choice), unsafe_allow_html=True)


# ============================================================================
# PAGE 1: STUDIO OVERVIEW
# ============================================================================
if page_choice == "🏠 Studio Overview":
    st.markdown(render_hero(
        title="TikTok & Reels Music Edit Studio",
        subtitle="Upload ANY reference video to extract reusable declarative templates. Render new videos that reproduce reference visual rhythm, layout, and beat-synced motion.",
        badge="STUDIO DASHBOARD"
    ), unsafe_allow_html=True)

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        st.metric("Templates", f"{templates_count} Ready", "Declarative Spec")
    with c2:
        st.metric("Video Pipeline", "FFmpeg Raw Pipe", "Low RAM Streaming")
    with c3:
        st.metric("OCR & Vision", "EasyOCR + Vision", "Automatic Layout")
    with c4:
        st.metric("Fidelity Engine", "SSIM + Auto-Fix", "Round-Trip Verification")

    st.markdown("<br>", unsafe_allow_html=True)
    st.subheader("🚀 Quick Start Workflow")
    st.markdown("""
    1. **Prompt to Video (New!)**: No reference video? Just type a prompt, drop in your song and cover image, and render instantly.
    2. **Analyze Video**: Drop in a reference edit. The engine measures cuts, colors, camera motion, and detects text regions with OCR to save a reusable `template.json`.
    3. **Edit & Verify**: Inspect side-by-side with the reference, tweak layer parameters with a live time slider, and run the SSIM Auto-Fix loop.
    4. **Render Lounge**: Select the template, upload a new song + photo, transcribe lyrics automatically, and render high-fidelity videos.
    """)


# ============================================================================
# PAGE: AI PROMPT-TO-VIDEO
# ============================================================================
elif page_choice == "🪄 AI Prompt-to-Video":
    st.markdown(render_hero(
        title="AI Creative Prompt Director",
        subtitle="No reference video needed! Describe the visual mood, colors, and rhythm. The AI engine auto-tunes 3D camera physics, beat zooms, glitch effects, and layouts.",
        badge="PROMPT DIRECTOR"
    ), unsafe_allow_html=True)

    # 1. Quick Inspo Chips
    st.markdown("#### 💡 Quick Prompt Inspiration")
    inspo_cols = st.columns(len(PROMPT_PRESETS))
    for idx, (p_name, p_data) in enumerate(PROMPT_PRESETS.items()):
        with inspo_cols[idx]:
            if st.button(p_name, key=f"inspo_btn_{idx}", use_container_width=True):
                st.session_state["prompt_input_text"] = p_data["prompt"]

    default_prompt_val = st.session_state.get(
        "prompt_input_text",
        "Cyberpunk neon night aesthetic, aggressive beat zoom punch, glowing cyan and hot magenta bloom, heavy chromatic glitch on drops."
    )

    user_prompt = st.text_area(
        "Creative Visual Prompt",
        value=default_prompt_val,
        height=100,
        placeholder="E.g., Vintage 90s VHS lo-fi tape with warm amber glow, gentle 3D sway tilt, and starry rain particles...",
        help="Type any aesthetic description. The AI engine translates it into physics, colors, and layouts."
    )

    # Parse Prompt
    parsed_config = PromptDirector.parse_prompt(user_prompt, base_template_name="prompt_directed")

    # Real-Time Visual Feedback Card
    st.markdown("""
    <div class="apple-card">
        <div style="font-weight: 700; color: #FFF; margin-bottom: 8px;">✨ Generated Visual Parameters:</div>
    """, unsafe_allow_html=True)

    g1, g2, g3, g4, g5 = st.columns(5)
    g1.metric("Preset Layout", parsed_config["preset"])
    g2.metric("Zoom Scale", f"{parsed_config['settings']['zoom_strength']}x")
    g3.metric("3D Tilt", f"{parsed_config['settings']['tilt_strength']}°")
    g4.metric("Glow Bloom", f"{parsed_config['settings']['glow_intensity']}")
    g5.metric("RGB Glitch", f"{parsed_config['settings']['glitch_intensity']}")

    # Palette
    st.markdown("##### 🎨 AI Palette")
    pal_cols = st.columns(len(parsed_config["palette"]))
    for i, hex_c in enumerate(parsed_config["palette"]):
        with pal_cols[i]:
            st.markdown(f"""
            <div style="background-color: {hex_c}; height: 42px; border-radius: 10px; border: 1px solid rgba(255,255,255,0.2);
                        display: flex; align-items: center; justify-content: center; color: #FFF; font-weight: 700; font-size: 0.78rem; text-shadow: 0 1px 2px #000;">
                {hex_c}
            </div>
            """, unsafe_allow_html=True)
    st.markdown("</div>", unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)
    st.markdown("### 🎬 Media & Details")

    col_m1, col_m2 = st.columns([1, 1], gap="large")

    with col_m1:
        prompt_song = st.file_uploader("Upload Song Audio (MP3, WAV, M4A, FLAC)", type=["mp3", "wav", "m4a", "flac", "ogg"], key="prompt_song_up")
        prompt_photo = st.file_uploader("Upload Background / Cover Photo (JPG, PNG)", type=["jpg", "jpeg", "png"], key="prompt_photo_up")

        prompt_res = st.radio(
            "Export Dimensions",
            [
                "📱 Vertical 9:16 (1080x1920) • TikTok / Reels",
                "🖥️ Landscape 16:9 (1920x1080) • YouTube / Desktop",
                "🖼️ Portrait 4:5 (1080x1350) • Instagram Feed"
            ],
            key="prompt_res_select"
        )
        res_map = {
            "📱 Vertical 9:16 (1080x1920) • TikTok / Reels": (1080, 1920),
            "🖥️ Landscape 16:9 (1920x1080) • YouTube / Desktop": (1920, 1080),
            "🖼️ Portrait 4:5 (1080x1350) • Instagram Feed": (1080, 1350)
        }
        target_dims = res_map[prompt_res]

    with col_m2:
        st.markdown("##### ✏️ Metadata Placeholders")
        f1, f2 = st.columns(2)
        with f1:
            p_title = st.text_input("Song Title", value="Neon Horizon", key="prompt_title")
            p_editor = st.text_input("Editor Handle", value="@aesthetic_director", key="prompt_editor")
        with f2:
            p_artist = st.text_input("Artist", value="Cyber Beats", key="prompt_artist")
            p_search = st.text_input("Search Text", value=user_prompt[:30], key="prompt_search")

        p_fields = {
            "SONG_TITLE": p_title,
            "ARTIST": p_artist,
            "EDITOR": p_editor,
            "SEARCH_TEXT": p_search,
            "HASHTAGS": "#ai #fyp #beats #lyrics",
            "LIKES": "850K",
            "WATERMARK": f"tiktok/{p_editor}"
        }

        st.markdown("##### 📜 Lyrics Timeline")
        p_lyrics_text = st.text_area(
            "Lyrics",
            value="2.0 | Neon lights shining in the dark\n6.0 | Running through the night\n10.5 | The bass hits right now\n15.0 | Fading into the digital dawn",
            height=110,
            key="prompt_lyrics_input"
        )

    st.markdown("<br><hr style='border-color: rgba(255,255,255,0.08);'>", unsafe_allow_html=True)

    col_btn_a, col_btn_b, col_btn_c = st.columns([1, 1, 1], gap="medium")
    with col_btn_a:
        p_preview_btn = st.button("⚡ Fast 5-Second Preview", type="secondary", use_container_width=True, key="prompt_prev_btn")
    with col_btn_b:
        p_render_btn = st.button("🎬 Render Full Video", type="primary", use_container_width=True, key="prompt_full_btn")
    with col_btn_c:
        p_save_btn = st.button("💾 Save as Reusable Template", use_container_width=True, key="prompt_save_btn")

    if p_save_btn:
        save_name = re.sub(r'[^a-zA-Z0-9_]', '_', p_title.lower()).strip('_') or "prompt_template"
        parsed_config["name"] = save_name
        parsed_config["fields"] = p_fields
        mgr.save_template(save_name, parsed_config)
        st.success(f"💾 Template saved as `templates/{save_name}/template.json`! You can also find it in the Library.")

    p_prog_bar = st.progress(0.0)
    p_status_box = st.empty()

    if (p_preview_btn or p_render_btn) and prompt_song:
        audio_suffix = os.path.splitext(prompt_song.name)[1] or ".mp3"
        with tempfile.NamedTemporaryFile(delete=False, suffix=audio_suffix) as tmp_audio:
            tmp_audio.write(prompt_song.read())
            temp_audio_path = tmp_audio.name

        temp_photo_path = None
        if prompt_photo:
            photo_suffix = os.path.splitext(prompt_photo.name)[1] or ".jpg"
            with tempfile.NamedTemporaryFile(delete=False, suffix=photo_suffix) as tmp_p:
                tmp_p.write(prompt_photo.read())
                temp_photo_path = tmp_p.name

        parsed_lyrics = LyricsProcessor.parse_lyrics_text(p_lyrics_text)

        mode_prefix = "prompt_preview" if p_preview_btn else "prompt_final"
        out_filename = f"{mode_prefix}_{int(time.time())}.mp4"
        out_filepath = os.path.abspath(out_filename)

        def update_prompt_progress(cur, total, pct, eta):
            p_prog_bar.progress(min(1.0, cur / total))
            p_status_box.markdown(f"""
            <div style="background: rgba(255,255,255,0.04); border: 1px solid rgba(255,255,255,0.1); border-radius: 12px; padding: 10px 16px; margin-top: 10px; display:flex; justify-content:space-between; align-items:center;">
                <span style="color:#FFF; font-weight:600;">Rendering from Prompt: {pct:.1f}% ({cur}/{total} frames)</span>
                <span class="apple-pill">ETA: {eta}</span>
            </div>
            """, unsafe_allow_html=True)

        try:
            engine = RenderEngine(parsed_config)
            engine.render(
                song_path=temp_audio_path,
                photo_path=temp_photo_path,
                output_path=out_filepath,
                lyrics_data=parsed_lyrics,
                field_overrides=p_fields,
                custom_resolution=target_dims,
                preview_mode=p_preview_btn,
                preview_duration=5.0,
                progress_callback=update_prompt_progress
            )
            p_prog_bar.progress(1.0)
            p_status_box.success("🎉 Video successfully generated from creative prompt!")

            st.markdown("<br>", unsafe_allow_html=True)
            st.subheader("📺 Generated Video Player")
            st.video(out_filepath)

            with open(out_filepath, "rb") as f:
                st.download_button(
                    label="⬇️ Download Generated MP4",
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
    elif (p_preview_btn or p_render_btn) and not prompt_song:
        sample_song_path = "sample_assets/sample_song.wav"
        sample_photo_path = "sample_assets/sample_cover.jpg"
        if os.path.exists(sample_song_path):
            st.info("ℹ️ No song uploaded. Click below to test with sample audio & photo:")
            if st.button("⚡ Test with Sample Track"):
                parsed_lyrics = LyricsProcessor.parse_lyrics_text(p_lyrics_text)
                out_filepath = os.path.abspath(f"sample_prompt_export_{int(time.time())}.mp4")
                engine = RenderEngine(parsed_config)
                engine.render(
                    song_path=sample_song_path,
                    photo_path=sample_photo_path,
                    output_path=out_filepath,
                    lyrics_data=parsed_lyrics,
                    field_overrides=p_fields,
                    preview_mode=True,
                    preview_duration=3.0
                )
                st.video(out_filepath)
        else:
            st.error("Please upload an audio song file first.")


# ============================================================================
# PAGE 2: VIDEO ANALYSIS LAB
# ============================================================================
elif page_choice == "🔍 Video Analysis Lab":
    st.markdown(render_hero(
        title="Video Analysis & Draft Template Extraction",
        subtitle="Upload any TikTok/Reels edit. The engine detects scene cuts, camera motion, dominant palette, and OCR text bounding boxes to generate a declarative template.",
        badge="ANALYSIS LAB"
    ), unsafe_allow_html=True)

    col1, col2 = st.columns([1, 1], gap="large")

    with col1:
        st.markdown("### 🕹️ Reference Video Input")
        uploaded_video = st.file_uploader(
            "Upload Reference MP4 / MOV / MKV",
            type=["mp4", "mov", "mkv", "avi", "webm"]
        )

        template_name = st.text_input(
            "Template Name",
            value="my_tiktok_template" if not uploaded_video else os.path.splitext(uploaded_video.name)[0]
        )

        analyze_clicked = st.button("⚡ Start Intelligent Analysis", type="primary", use_container_width=True)

    with col2:
        st.markdown("### 👁️ Reference Preview")
        if uploaded_video:
            st.video(uploaded_video)
        else:
            st.markdown("""
            <div style="background: rgba(255,255,255,0.02); border: 2px dashed rgba(255,255,255,0.1); border-radius: 16px; height: 320px; display:flex; align-items:center; justify-content:center; color:#71717A;">
                Upload a reference clip to analyze layout and motion
            </div>
            """, unsafe_allow_html=True)

    if analyze_clicked and uploaded_video:
        with st.spinner("Running optical flow, OCR text detection, and generating declarative template..."):
            with tempfile.NamedTemporaryFile(delete=False, suffix=os.path.splitext(uploaded_video.name)[1]) as tmp:
                tmp.write(uploaded_video.read())
                temp_video_path = tmp.name

            try:
                data = analyze_reference_video(
                    video_path=temp_video_path,
                    template_name=template_name
                )
                st.success(f"🎉 Template `{template_name}` created and saved to `templates/{template_name}/template.json`!")
                st.session_state["active_template_name"] = template_name
            except Exception as e:
                st.error(f"Analysis failed: {e}")
                data = None
            finally:
                if os.path.exists(temp_video_path):
                    try:
                        os.remove(temp_video_path)
                    except OSError:
                        pass

        if data:
            st.markdown("---")
            st.subheader(f"📊 Extraction Report: `{template_name}`")
            canvas = data.get("canvas", {})
            r1, r2, r3, r4 = st.columns(4)
            with r1:
                st.metric("Dimensions", f"{canvas.get('width')}x{canvas.get('height')}")
            with r2:
                st.metric("FPS", f"{canvas.get('fps')} fps")
            with r3:
                st.metric("Scenes Detected", len(data.get("timeline", [])))
            with r4:
                st.metric("Accent Color", data.get("palette", {}).get("accent", "N/A"))


# ============================================================================
# PAGE 3: EDIT TEMPLATE & LAYERS (SIDE-BY-SIDE LIVE PREVIEW)
# ============================================================================
elif page_choice == "🎛️ Edit Template & Layers":
    st.markdown(render_hero(
        title="Template Editor & Layer Inspector",
        subtitle="Compare reference video frames against template renders side-by-side with a live time slider, and adjust layer parameters in real-time.",
        badge="TEMPLATE EDITOR"
    ), unsafe_allow_html=True)

    templates = mgr.list_templates()
    if not templates:
        st.warning("No templates found. Analyze a reference video first.")
    else:
        active_tname = st.selectbox("Select Active Template", templates, index=0)
        t_data = mgr.load_template(active_tname)
        tdir = mgr.get_template_dir(active_tname)

        # Check reference frames
        ref_frames_dir = os.path.join(tdir, "reference_frames")
        ref_frames = sorted(glob.glob(os.path.join(ref_frames_dir, "*.jpg")))
        if not ref_frames:
            ref_frames = sorted(glob.glob(os.path.join(tdir, "frames", "*.jpg")))

        max_dur = max(5.0, len(ref_frames) * 0.5 if ref_frames else 10.0)

        # Live Time Slider
        st.markdown("### ⏱️ Timeline Scrubber")
        slider_t = st.slider("Scrub Time (seconds)", min_value=0.0, max_value=max_dur, value=min(2.0, max_dur * 0.3), step=0.1)

        # Side-by-side preview columns
        col_ref, col_gen = st.columns(2, gap="medium")

        # 1. Reference Frame at time
        with col_ref:
            st.markdown("#### 📺 Reference Video Frame")
            ref_img_to_show = None
            if ref_frames:
                frame_idx = min(len(ref_frames) - 1, int(slider_t / 0.5))
                ref_fp = ref_frames[frame_idx]
                if os.path.exists(ref_fp):
                    ref_img_to_show = cv2.imread(ref_fp)
                    st.image(cv2.cvtColor(ref_img_to_show, cv2.COLOR_BGR2RGB), use_container_width=True, caption=f"Reference @ {slider_t:.1f}s")
            if ref_img_to_show is None:
                st.info("No reference frame captured at this timestamp.")

        # 2. Rendered Template Frame at time
        with col_gen:
            st.markdown("#### 🎨 Template Live Render")
            renderer = TemplateRenderer(t_data)
            photo_path = os.path.join("sample_assets", "sample_cover.jpg")
            photo_img = Image.open(photo_path).convert("RGBA") if os.path.exists(photo_path) else None

            rendered_bgr = renderer.render_frame(
                t=slider_t,
                duration=max_dur,
                width=540,
                height=960,
                photo_img=photo_img,
                audio_loudness=0.3,
                beat_factor=0.0,
                is_drop=False,
                current_lyric="LIVE TEMPLATE PREVIEW",
                prev_lyric=None,
                lyric_progress=0.5,
                waveform_vals=[0.3] * 44,
                fields={"SONG_TITLE": "Song Title", "ARTIST": "Artist Name"},
                beat_punch=0.0
            )
            st.image(cv2.cvtColor(rendered_bgr, cv2.COLOR_BGR2RGB), use_container_width=True, caption=f"Template Render @ {slider_t:.1f}s")

        st.markdown("---")
        st.markdown("### 🎚️ Layer Property Panel")

        # Find active scene
        timeline = t_data.get("timeline", [])
        if timeline:
            scene_names = [sc.get("name", f"scene_{i}") for i, sc in enumerate(timeline)]
            sel_scene_name = st.selectbox("Active Scene", scene_names)
            sel_scene = next((sc for sc in timeline if sc.get("name") == sel_scene_name), timeline[0])

            layers = sel_scene.get("layers", [])
            layer_ids = [l.get("id", f"layer_{i} ({l.get('type')})") for i, l in enumerate(layers)]
            sel_layer_id = st.selectbox("Inspect Layer", layer_ids)
            sel_layer = next((l for l in layers if l.get("id") == sel_layer_id), layers[0])

            lp1, lp2, lp3, lp4 = st.columns(4)
            with lp1:
                new_x = st.slider("X Position (pct)", 0.0, 1.0, float(sel_layer.get("x_pct", 0.5)), 0.01)
            with lp2:
                new_y = st.slider("Y Position (pct)", 0.0, 1.0, float(sel_layer.get("y_pct", 0.5)), 0.01)
            with lp3:
                new_w = st.slider("Width (pct)", 0.05, 1.2, float(sel_layer.get("w_pct", 0.8)), 0.02)
            with lp4:
                new_h = st.slider("Height (pct)", 0.02, 1.0, float(sel_layer.get("h_pct", 0.3)), 0.02)

            sel_layer["x_pct"] = new_x
            sel_layer["y_pct"] = new_y
            sel_layer["w_pct"] = new_w
            sel_layer["h_pct"] = new_h

        btn_c1, btn_c2, btn_c3 = st.columns(3)
        with btn_c1:
            if st.button("💾 Save Template Changes", type="primary", use_container_width=True):
                mgr.save_template(active_tname, t_data)
                st.success("Template saved successfully!")
        with btn_c2:
            if st.button("🔧 Auto-Fix: Compare with Reference", use_container_width=True):
                with st.spinner("Running numeric auto-fix optimization loop..."):
                    res = round_trip_verify(active_tname, auto_fix=True, max_rounds=3)
                    st.success(f"Auto-fix complete! New similarity score: {res['overall_score']:.2f}")
                    st.rerun()
        with btn_c3:
            if st.button("🔄 Re-Analyze Reference", use_container_width=True):
                st.info("Navigate to Video Analysis Lab to re-analyze with a fresh reference.")


# ============================================================================
# PAGE 4: FIDELITY VERIFICATION LAB (ROUND-TRIP SSIM TEST)
# ============================================================================
elif page_choice == "🔬 Fidelity Verification Lab":
    st.markdown(render_hero(
        title="Round-Trip Fidelity Verification Lab",
        subtitle="Measures SSIM and color histogram correlation against the reference video. Highlights scenes under 0.6 similarity and displays side-by-side inspection frames.",
        badge="FIDELITY LAB"
    ), unsafe_allow_html=True)

    templates = mgr.list_templates()
    if not templates:
        st.warning("No templates found to verify.")
    else:
        v_tname = st.selectbox("Select Template to Verify", templates)
        enable_autofix = st.checkbox("Enable Auto-Fix Loop (adjust numeric parameters by search)", value=False)
        rounds = st.slider("Max Auto-Fix Rounds", 1, 3, 2) if enable_autofix else 1

        if st.button("🔬 Run Fidelity Verification Test", type="primary"):
            with st.spinner("Computing SSIM and color correlation across sample timestamps..."):
                report = round_trip_verify(
                    template_name=v_tname,
                    auto_fix=enable_autofix,
                    max_rounds=rounds
                )

            st.markdown("---")
            st.subheader(f"Fidelity Report: `{v_tname}`")
            score = report["overall_score"]
            status_text = "PASSED (High Fidelity)" if score >= 0.70 else ("ACCEPTABLE" if score >= 0.60 else "FLAGGED (Low Similarity)")

            m1, m2, m3 = st.columns(3)
            with m1:
                st.metric("Overall Similarity", f"{score:.2f} / 1.00", status_text)
            with m2:
                st.metric("Auto-Fix Optimization", "Applied" if report.get("auto_fix_applied") else "None", f"Rounds: {report.get('rounds_executed', 1)}")
            with m3:
                st.metric("Fidelity Status", "Approximate", "SSIM + Histogram")

            st.caption("ℹ️ *Disclaimer: " + report.get("disclaimer", "Similarity scores are an approximation.") + "*")

            # Scene Breakdown
            if report.get("scene_scores"):
                st.markdown("#### 🎬 Scene Breakdown")
                for sc in report["scene_scores"]:
                    if sc.get("flagged_low"):
                        st.warning(f"⚠️ **{sc['scene']}**: Score {sc['score']:.2f} (< 0.60 threshold) - visual elements or colors deviate significantly from reference.")
                    else:
                        st.success(f"✅ **{sc['scene']}**: Score {sc['score']:.2f} (Within acceptable visual bounds)")

            # Side-by-side samples
            if report.get("samples"):
                st.markdown("#### 🖼️ Side-by-Side Verification Frames")
                for s in report["samples"][:4]:
                    if os.path.exists(s["comparison_path"]):
                        st.image(s["comparison_path"], caption=f"Sample @ {s['time']}s | Similarity: {s['metrics']['composite']:.2f}", use_container_width=True)


# ============================================================================
# PAGE 5: RENDER & EXPORT LOUNGE
# ============================================================================
elif page_choice == "⚡ Render & Export Lounge":
    st.markdown(render_hero(
        title="Render & Export Lounge",
        subtitle="Combine your saved template with a new song, album artwork, and automatically transcribed lyrics. Generates frame-by-frame directly to FFmpeg with zero disk bloat.",
        badge="RENDER STUDIO"
    ), unsafe_allow_html=True)

    st.markdown(f"""
    <div style="background: rgba(234, 179, 8, 0.08); border: 1px solid rgba(234, 179, 8, 0.25); border-radius: 12px; padding: 10px 16px; margin-bottom: 20px; display: flex; align-items: center; gap: 10px;">
        <span style="font-size: 1.2rem;">⚖️</span>
        <span style="color: #FDE047; font-size: 0.88rem; font-weight: 500;">
            <b>Notice:</b> Use only songs, images, and references you have the right to use.
        </span>
    </div>
    """, unsafe_allow_html=True)

    templates = mgr.list_templates()
    if not templates:
        st.warning("Please create or analyze a template first in the Analysis Lab.")
    else:
        if "lyrics_items" not in st.session_state:
            st.session_state["lyrics_items"] = []
        if "active_audio_hash" not in st.session_state:
            st.session_state["active_audio_hash"] = None
        if "is_instrumental" not in st.session_state:
            st.session_state["is_instrumental"] = False

        col_r1, col_r2 = st.columns([1, 1], gap="large")

        with col_r1:
            st.markdown("### 🎵 Media Input")
            gen_template = st.selectbox("Selected Saved Template", templates, key="gen_template_select_lounge")
            t_active = mgr.load_template(gen_template)

            uploaded_song = st.file_uploader(
                "Upload Song Audio (MP3, WAV, M4A, FLAC)",
                type=["mp3", "wav", "m4a", "flac", "ogg"]
            )
            uploaded_photo = st.file_uploader(
                "Upload Background / Cover Photo (JPG, PNG)",
                type=["jpg", "jpeg", "png"]
            )

            st.markdown("#### 📐 Resolution")
            canvas_cfg = t_active.get("canvas", {})
            orig_w = canvas_cfg.get("width", 1080)
            orig_h = canvas_cfg.get("height", 1920)

            res_option = st.radio(
                "Output Dimensions",
                [
                    f"🔒 Original Template Resolution ({orig_w}x{orig_h})",
                    "📱 Vertical 9:16 (1080x1920) • TikTok / Reels"
                ],
                index=0
            )
            target_res = (orig_w, orig_h) if res_option.startswith("🔒") else (1080, 1920)

            st.markdown("---")
            st.markdown("### 🎙️ Lyrics Mode")
            c_mod, c_lang = st.columns(2)
            with c_mod:
                whisper_model = st.selectbox("Whisper Model", ["tiny", "base", "small", "medium"], index=2)
            with c_lang:
                selected_lang_name = st.selectbox("Language", list(LANG_MAP.keys()), index=0)
                selected_lang_code = LANG_MAP[selected_lang_name]

            isolate_vocals = st.checkbox("Isolate vocals first (Demucs)", value=False)
            btn_auto_transcribe = st.button("🎙️ Transcribe automatically", use_container_width=True)
            uploaded_lyrics_txt = st.file_uploader("Or upload lyrics.txt (optional)", type=["txt", "lrc"])
            btn_use_txt = st.button("📄 Use my lyrics.txt instead", use_container_width=True)

        with col_r2:
            st.markdown("### ✏️ Form Fields (From Template)")
            active_fields = t_active.get("fields", {})
            render_fields = {}
            for k, f_info in active_fields.items():
                default_val = f_info.get("default", "") if isinstance(f_info, dict) else str(f_info)
                label = f_info.get("label", k) if isinstance(f_info, dict) else k
                render_fields[k] = st.text_input(label, value=default_val, key=f"render_{k}")

            st.markdown("---")
            st.markdown("### 📜 Timed Lyrics Review")

            # Audio handling & automatic transcription
            if uploaded_song:
                audio_bytes = uploaded_song.getvalue()
                audio_hash = hashlib.sha256(audio_bytes).hexdigest()[:16]
                os.makedirs(".cache_audio", exist_ok=True)
                cached_song_path = os.path.join(".cache_audio", f"{audio_hash}{os.path.splitext(uploaded_song.name)[1]}")
                if not os.path.exists(cached_song_path):
                    with open(cached_song_path, "wb") as f:
                        f.write(audio_bytes)

                needs_trans = (st.session_state["active_audio_hash"] != audio_hash) or btn_auto_transcribe
                if needs_trans:
                    with st.spinner("Auto-transcribing lyrics with faster-whisper..."):
                        try:
                            t_res = LyricsProcessor.transcribe_audio_whisper(
                                audio_path=cached_song_path,
                                model_size=whisper_model,
                                language=selected_lang_code,
                                isolate_vocals=isolate_vocals,
                                force_recompute=btn_auto_transcribe
                            )
                            st.session_state["active_audio_hash"] = audio_hash
                            st.session_state["lyrics_items"] = t_res.get("lyrics", [])
                            st.session_state["is_instrumental"] = t_res.get("is_instrumental", False)
                        except Exception as ex:
                            st.error(f"Transcription error: {ex}")

            if btn_use_txt and uploaded_lyrics_txt:
                txt_content = uploaded_lyrics_txt.read().decode("utf-8", errors="ignore")
                st.session_state["lyrics_items"] = LyricsProcessor.parse_lyrics_text(txt_content)
                st.session_state["is_instrumental"] = False
                st.success("Loaded lyrics from file!")

            lyrics_list = st.session_state.get("lyrics_items", [])
            if lyrics_list:
                df = pd.DataFrame(lyrics_list)
                edited_df = st.data_editor(
                    df[["start", "end", "text", "confidence"]],
                    num_rows="dynamic",
                    use_container_width=True
                )
                st.session_state["lyrics_items"] = edited_df.to_dict(orient="records")

                shift_s = st.slider("⏱️ Time Shift (Shift all +/- s)", -5.0, 5.0, 0.0, 0.1)
                if st.button("Apply Time Shift") and shift_s != 0.0:
                    st.session_state["lyrics_items"] = LyricsProcessor.shift_lyrics(st.session_state["lyrics_items"], shift_s)
                    st.rerun()

        st.markdown("<br><hr style='border-color: rgba(255,255,255,0.08);'>", unsafe_allow_html=True)
        col_act1, col_act2 = st.columns(2, gap="medium")
        with col_act1:
            preview_btn = st.button("⚡ Fast 5-Second Preview", type="secondary", use_container_width=True)
        with col_act2:
            render_btn = st.button("🎬 Render Full Video", type="primary", use_container_width=True)

        prog_bar = st.progress(0.0)
        status_box = st.empty()

        if (preview_btn or render_btn) and uploaded_song:
            with tempfile.NamedTemporaryFile(delete=False, suffix=os.path.splitext(uploaded_song.name)[1]) as tmp_a:
                tmp_a.write(uploaded_song.getvalue())
                temp_audio_path = tmp_a.name

            temp_photo_path = None
            if uploaded_photo:
                with tempfile.NamedTemporaryFile(delete=False, suffix=os.path.splitext(uploaded_photo.name)[1]) as tmp_p:
                    tmp_p.write(uploaded_photo.getvalue())
                    temp_photo_path = tmp_p.name

            out_filepath = os.path.abspath(f"{'preview' if preview_btn else 'final'}_{gen_template}_{int(time.time())}.mp4")

            def update_progress(cur, total, pct, eta):
                prog_bar.progress(min(1.0, cur / total))
                status_box.markdown(f"**Rendering:** {pct:.1f}% ({cur}/{total} frames) | ETA: {eta}")

            try:
                engine = RenderEngine(t_active)
                engine.render(
                    song_path=temp_audio_path,
                    photo_path=temp_photo_path,
                    output_path=out_filepath,
                    lyrics_data=st.session_state.get("lyrics_items", []),
                    field_overrides=render_fields,
                    custom_resolution=target_res,
                    preview_mode=preview_btn,
                    preview_duration=5.0,
                    progress_callback=update_progress
                )
                prog_bar.progress(1.0)
                status_box.success("🎉 Rendering complete!")
                st.video(out_filepath)
                with open(out_filepath, "rb") as f:
                    st.download_button("⬇️ Download MP4", f, file_name=os.path.basename(out_filepath), mime="video/mp4", use_container_width=True)
            except Exception as e:
                st.error(f"Render failed: {e}")
            finally:
                if os.path.exists(temp_audio_path):
                    os.remove(temp_audio_path)
                if temp_photo_path and os.path.exists(temp_photo_path):
                    os.remove(temp_photo_path)


# ============================================================================
# PAGE 6: MY TEMPLATES (LIFECYCLE MANAGER)
# ============================================================================
elif page_choice == "📂 My Templates":
    st.markdown(render_hero(
        title="My Templates & Asset Library",
        subtitle="Manage, inspect, rename, duplicate, delete, export, and import all saved declarative video templates.",
        badge="MY TEMPLATES"
    ), unsafe_allow_html=True)

    # Import Zip Section
    with st.expander("📥 Import Template (.zip)", expanded=False):
        uploaded_zip = st.file_uploader("Upload exported template .zip", type=["zip"])
        if uploaded_zip and st.button("Import Archive"):
            with tempfile.NamedTemporaryFile(delete=False, suffix=".zip") as tz:
                tz.write(uploaded_zip.getvalue())
                tz_path = tz.name
            try:
                imported_name = mgr.import_template_zip(tz_path)
                st.success(f"Successfully imported template `{imported_name}`!")
                st.rerun()
            except Exception as e:
                st.error(f"Import failed: {e}")
            finally:
                if os.path.exists(tz_path):
                    os.remove(tz_path)

    templates_meta = mgr.list_templates_metadata()
    if not templates_meta:
        st.info("No saved templates found.")
    else:
        for t in templates_meta:
            tname = t["name"]
            c_thumb, c_info, c_acts = st.columns([1, 2, 1], gap="medium")

            with c_thumb:
                if t["thumbnail"] and os.path.exists(t["thumbnail"]):
                    st.image(t["thumbnail"], use_container_width=True)
                else:
                    st.markdown("""
                    <div style="background: rgba(255,255,255,0.05); height: 140px; border-radius: 12px; display:flex; align-items:center; justify-content:center; color:#71717A;">
                        No Thumbnail
                    </div>
                    """, unsafe_allow_html=True)

            with c_info:
                st.markdown(f"### `{tname}`")
                st.markdown(f"**Dimensions:** `{t['width']}x{t['height']}` @ `{t['fps']} fps` • **Scenes:** `{t['num_scenes']}`")
                st.markdown(f"**Modified:** `{t['date']}` • **Size:** `{t['size_kb']} KB` • **Version:** `{t['version']}`")
                st.caption(t["description"])

            with c_acts:
                # Export zip
                zip_path = mgr.export_template_zip(tname)
                if os.path.exists(zip_path):
                    with open(zip_path, "rb") as zf:
                        st.download_button(f"📦 Export ZIP", zf, file_name=f"{tname}.zip", mime="application/zip", key=f"exp_{tname}", use_container_width=True)

                # Duplicate
                if st.button("📑 Duplicate", key=f"dup_{tname}", use_container_width=True):
                    dup_name = mgr.duplicate_template(tname)
                    st.success(f"Duplicated to `{dup_name}`!")
                    st.rerun()

                # Delete
                if st.button("🗑️ Delete", key=f"del_{tname}", use_container_width=True):
                    mgr.delete_template(tname)
                    st.warning(f"Deleted template `{tname}`.")
                    st.rerun()

            st.markdown("<hr style='border-color: rgba(255,255,255,0.06);'>", unsafe_allow_html=True)
