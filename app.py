"""
Streamlit Web UI for Video Template Cloner.

Features:
- Tab 1: Analyze Reference Video (upload video, extract contact sheet, scene cuts, palette swatches, beat envelope, AI vision description)
- Tab 2: Edit Template (choose preset, tweak sliders for zoom, tilt, glow, glitch, edit placeholder field defaults, save template)
- Tab 3: Generate Video (upload song + photo, lyric editing/transcription, resolution choice, 5-second fast preview player, full render with progress bar and direct download)
"""

import os
import glob
import time
import tempfile
import streamlit as st
from PIL import Image

from core.template_manager import TemplateManager, DEFAULT_FIELDS, DEFAULT_SETTINGS
from core.video_analyzer import analyze_reference_video
from core.audio_analyzer import AudioAnalyzer
from core.lyrics_processor import LyricsProcessor, COPYRIGHT_WARNING
from core.render_engine import RenderEngine

st.set_page_config(
    page_title="Video Template Cloner",
    page_icon="🎬",
    layout="wide",
    initial_sidebar_state="expanded"
)

mgr = TemplateManager()

# Top Banner & Title
st.title("🎬 Video Template Cloner")
st.caption("TikTok & Reels Music/Lyric Edit Generator • AI Beat-Synced Templates")

# Mandatory Copyright Warning
st.warning(f"⚖️ **Notice**: {COPYRIGHT_WARNING}")

# Navigation Tabs
tab_analyze, tab_edit, tab_generate = st.tabs([
    "🔍 1. Analyze Video",
    "⚙️ 2. Edit Template",
    "🚀 3. Generate Video"
])


# ============================================================================
# TAB 1: ANALYZE REFERENCE VIDEO
# ============================================================================
with tab_analyze:
    st.header("Analyze Reference Video")
    st.write("Drop in a TikTok or lyric edit video you like. The tool extracts its pacing, cuts, palette, and beat reactivity.")

    col1, col2 = st.columns([1, 1])

    with col1:
        uploaded_video = st.file_uploader("Upload Reference Video (MP4, MOV, MKV)", type=["mp4", "mov", "mkv", "webm"])
        template_name_input = st.text_input("Template Name", value="my_tiktok_template", help="Folder name under templates/<name>")
        preset_choice = st.selectbox(
            "Target Preset (Optional Override)",
            ["Auto-detect from aspect ratio", "code_editor_lyrics", "spotify_card_bw", "search_to_player_lyrics"]
        )
        analyze_btn = st.button("🚀 Analyze Video & Save Template", type="primary", use_container_width=True)

    with col2:
        if uploaded_video:
            st.video(uploaded_video)

    if analyze_btn and uploaded_video:
        with st.spinner("Analyzing video streams, contact sheet, scene cuts, and audio beats..."):
            # Save uploaded video to temp file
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
                st.success(f"✅ Template successfully created and saved to `templates/{template_name_input}/`!")
                st.session_state["active_template"] = template_name_input
            except Exception as e:
                st.error(f"Analysis failed: {e}")
            finally:
                if os.path.exists(temp_video_path):
                    try:
                        os.remove(temp_video_path)
                    except OSError:
                        pass

    # Display Analysis Results if active template exists
    active_name = st.session_state.get("active_template", template_name_input)
    tpath = mgr.get_template_path(active_name)
    if os.path.exists(tpath):
        data = mgr.load_template(active_name)
        st.divider()
        st.subheader(f"📊 Template Analysis: `{active_name}`")

        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Resolution", f"{data['format']['width']}x{data['format']['height']}")
        c2.metric("FPS", f"{data['format']['fps']}")
        c3.metric("Duration", f"{data['format']['duration']}s")
        c4.metric("Reactivity", f"{data['beat_reactions']['visual_reactivity'].upper()} ({data['beat_reactions']['correlation']})")

        st.markdown(f"**Style Description:** {data.get('description', '')}")

        # Dominant Color Palette Swatches
        st.markdown("**Dominant Color Palette:**")
        pal_cols = st.columns(len(data.get("palette", [])))
        for idx, hex_color in enumerate(data.get("palette", [])):
            with pal_cols[idx]:
                st.markdown(
                    f"<div style='background-color:{hex_color}; height:48px; border-radius:8px; border:1px solid #444; text-align:center; padding-top:12px; color:#fff; font-weight:bold; text-shadow:0 0 4px #000;'>{hex_color}</div>",
                    unsafe_allow_html=True
                )

        # Contact Sheet Frames Carousel / Grid
        frames_dir = mgr.get_frames_dir(active_name)
        frame_imgs = sorted(glob.glob(os.path.join(frames_dir, "frame_*.jpg")))
        if frame_imgs:
            st.markdown(f"**Contact Sheet ({len(frame_imgs)} frames @ ~2 FPS):**")
            cols = st.columns(min(6, len(frame_imgs)))
            for i, fpath in enumerate(frame_imgs[:12]):
                with cols[i % len(cols)]:
                    st.image(fpath, caption=f"Frame #{i+1}", use_container_width=True)

        # Scene Timeline
        if data.get("scenes"):
            st.markdown("**Scene Timeline:**")
            scene_summary = " ➔ ".join([f"Scene {idx+1} ({s['start']}s - {s['end']}s)" for idx, s in enumerate(data["scenes"][:6])])
            st.info(scene_summary)


# ============================================================================
# TAB 2: EDIT TEMPLATE
# ============================================================================
with tab_edit:
    st.header("Edit Template & Settings")
    templates = mgr.list_templates()
    if not templates:
        st.info("No saved templates found. Analyze a video in Tab 1 or click below to initialize standard templates.")
        if st.button("Create Sample Starter Template"):
            mgr.save_template("default_template", {
                "name": "default_template",
                "preset": "search_to_player_lyrics",
                "format": {"width": 1080, "height": 1920, "fps": 30, "duration": 15.0},
                "palette": ["#111111", "#1DB954", "#FFFFFF", "#333333", "#888888"],
                "settings": DEFAULT_SETTINGS.copy(),
                "fields": DEFAULT_FIELDS.copy()
            })
            st.rerun()
    else:
        selected_template = st.selectbox("Select Template to Edit", templates)
        t_data = mgr.load_template(selected_template)

        col_left, col_right = st.columns([1, 1])

        with col_left:
            st.subheader("Visual Preset & Physics Sliders")
            new_preset = st.selectbox(
                "Preset",
                ["code_editor_lyrics", "spotify_card_bw", "search_to_player_lyrics"],
                index=["code_editor_lyrics", "spotify_card_bw", "search_to_player_lyrics"].index(t_data.get("preset", "search_to_player_lyrics"))
            )
            
            cur_settings = t_data.get("settings", DEFAULT_SETTINGS)
            zoom_str = st.slider("Beat Zoom Punch Strength", 1.0, 1.40, float(cur_settings.get("zoom_strength", 1.15)), 0.01)
            tilt_str = st.slider("Camera 3D Sway Tilt (°)", 0.0, 15.0, float(cur_settings.get("tilt_strength", 6.0)), 0.5)
            glow_str = st.slider("Glow & Bloom Intensity", 0.0, 2.5, float(cur_settings.get("glow_intensity", 1.2)), 0.05)
            glitch_str = st.slider("RGB Glitch Offset", 0.0, 3.0, float(cur_settings.get("glitch_intensity", 1.0)), 0.1)
            font_size = st.slider("Lyric Text Size (px)", 24, 72, int(cur_settings.get("font_size", 42)), 2)

            t_desc = st.text_area("Template Description", value=t_data.get("description", ""))

        with col_right:
            st.subheader("Default Text Placeholders")
            st.write("Edit default values for placeholders:")
            cur_fields = t_data.get("fields", DEFAULT_FIELDS)
            new_fields = {}
            for k, default_val in cur_fields.items():
                new_fields[k] = st.text_input(f"Field: {k}", value=str(default_val))

        if st.button("💾 Save Template Changes", type="primary", use_container_width=True):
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
            st.success(f"Changes saved to `templates/{selected_template}/template.json`!")


# ============================================================================
# TAB 3: GENERATE VIDEO
# ============================================================================
with tab_generate:
    st.header("Generate New Edit Video")
    templates = mgr.list_templates()
    if not templates:
        st.warning("Please create or analyze a template first.")
    else:
        col_gen_left, col_gen_right = st.columns([1, 1])

        with col_gen_left:
            gen_template = st.selectbox("Choose Template", templates, key="gen_template_select")
            t_active = mgr.load_template(gen_template)

            uploaded_song = st.file_uploader("Upload New Song (MP3, WAV, M4A)", type=["mp3", "wav", "m4a", "ogg"])
            uploaded_photo = st.file_uploader("Upload New Photo / Artwork (JPG, PNG)", type=["jpg", "jpeg", "png"])

            res_option = st.radio(
                "Export Resolution",
                ["Vertical 9:16 (1080x1920)", "Landscape 16:9 (1920x1080)", "Portrait 4:5 (1080x1350)", "Keep Original Template"]
            )
            res_map = {
                "Vertical 9:16 (1080x1920)": (1080, 1920),
                "Landscape 16:9 (1920x1080)": (1920, 1080),
                "Portrait 4:5 (1080x1350)": (1080, 1350),
                "Keep Original Template": (t_active["format"]["width"], t_active["format"]["height"])
            }
            target_res = res_map[res_option]

        with col_gen_right:
            st.subheader("Edit Placeholder Fields")
            active_fields = t_active.get("fields", DEFAULT_FIELDS)
            render_fields = {}
            for k, val in active_fields.items():
                render_fields[k] = st.text_input(f"{k}", value=val, key=f"gen_{k}")

            st.subheader("Lyrics Editor")
            lyrics_input = st.text_area(
                "Lyrics (format: 'seconds | line' or plain lines)",
                value="2.0 | First line of the song\n6.0 | Watching the night fade away\n10.5 | And the beat hits right now\n15.0 | Outro echoes in the dark",
                height=150,
                help="Supports timestamp format 'seconds | line', LRC tags '[00:12.50] line', or plain text lines."
            )

        st.divider()

        col_btn1, col_btn2 = st.columns(2)
        with col_btn1:
            preview_btn = st.button("⚡ Fast 5-Second Preview", type="secondary", use_container_width=True)
        with col_btn2:
            render_btn = st.button("🎬 Render Full Video", type="primary", use_container_width=True)

        # Progress bar container
        prog_bar = st.progress(0.0)
        status_text = st.empty()

        if (preview_btn or render_btn) and uploaded_song:
            # Save uploaded audio to temp
            audio_suffix = os.path.splitext(uploaded_song.name)[1] or ".mp3"
            with tempfile.NamedTemporaryFile(delete=False, suffix=audio_suffix) as tmp_audio:
                tmp_audio.write(uploaded_song.read())
                temp_audio_path = tmp_audio.name

            # Save uploaded photo to temp if provided
            temp_photo_path = None
            if uploaded_photo:
                photo_suffix = os.path.splitext(uploaded_photo.name)[1] or ".jpg"
                with tempfile.NamedTemporaryFile(delete=False, suffix=photo_suffix) as tmp_p:
                    tmp_p.write(uploaded_photo.read())
                    temp_photo_path = tmp_p.name

            # Parse lyrics
            parsed_lyrics = LyricsProcessor.parse_lyrics_text(lyrics_input)

            # Output path
            mode_prefix = "preview" if preview_btn else "final"
            out_filename = f"{mode_prefix}_{gen_template}_{int(time.time())}.mp4"
            out_filepath = os.path.abspath(out_filename)

            def update_ui_progress(cur, total, pct, eta):
                prog_bar.progress(min(1.0, cur / total))
                status_text.text(f"Rendering: {pct:.1f}% ({cur}/{total} frames) - ETA: {eta}")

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
                    progress_callback=update_ui_progress
                )
                prog_bar.progress(1.0)
                status_text.success("Render complete!")

                # Preview video player
                st.subheader("Exported Video")
                st.video(out_filepath)

                # Download Button
                with open(out_filepath, "rb") as f:
                    st.download_button(
                        label="⬇️ Download Video (MP4)",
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
            st.error("Please upload a song audio file first.")
