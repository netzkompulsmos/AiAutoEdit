"""
Command Line Interface for Video Template Cloner (v2.0).

Usage:
  1. Analyze a reference video:
     python cli.py analyze reference.mp4 --name my_template

  2. Verify template fidelity (round-trip SSIM test):
     python cli.py verify --template my_template [--auto-fix]

  3. Render video using saved template:
     python cli.py render --template my_template --song new.mp3 --photo me.jpg --out out.mp4 --auto-lyrics

  4. Manage templates (list, export, import, delete):
     python cli.py templates list
     python cli.py templates export my_template --out my_template.zip
     python cli.py templates import my_template.zip
     python cli.py templates delete my_template

  5. Transcribe song audio to timed lyrics:
     python cli.py transcribe song.mp3 --out lyrics.json
"""

import os
import sys
import json
import argparse
from typing import Dict, Any

from core.template_manager import TemplateManager, DEFAULT_SETTINGS, DEFAULT_FIELDS
from core.analyze import analyze_reference_video
from core.verify import round_trip_verify
from core.render import TemplateRenderer
from core.render_engine import RenderEngine
from core.lyrics_processor import LyricsProcessor, COPYRIGHT_WARNING
from core.prompt_director import PromptDirector, PROMPT_PRESETS


def parse_set_args(set_args: list) -> Dict[str, str]:
    """
    Parses key=value arguments from --set KEY=VALUE tokens.
    Example: ['SONG_TITLE=Midnight', 'ARTIST=Luna'] -> {'SONG_TITLE': 'Midnight', 'ARTIST': 'Luna'}
    """
    fields = {}
    if not set_args:
        return fields
    for item in set_args:
        if "=" in item:
            k, v = item.split("=", 1)
            fields[k.strip()] = v.strip()
        else:
            print(f"Warning: Ignoring invalid --set argument '{item}'. Use KEY=VALUE format.")
    return fields


def cmd_analyze(args):
    """Executes the reference video analysis command."""
    video_path = args.video
    if not os.path.exists(video_path):
        print(f"Error: Video file not found: {video_path}")
        sys.exit(1)

    template_name = args.name or os.path.splitext(os.path.basename(video_path))[0]
    print(f"\n=======================================================")
    print(f"  VIDEO TEMPLATE CLONER - ANALYZING REFERENCE VIDEO")
    print(f"=======================================================")
    print(f" Reference : {video_path}")
    print(f" Template  : {template_name}\n")

    try:
        data = analyze_reference_video(
            video_path=video_path,
            template_name=template_name
        )
        canvas = data.get("canvas", {})
        print("\nAnalysis Complete!")
        print(f"  Format          : {canvas.get('width')}x{canvas.get('height')} @ {canvas.get('fps')}fps")
        print(f"  Scenes Detected : {len(data.get('timeline', []))}")
        print(f"  Dominant Palette: {', '.join(data.get('palette', {}).get('dominant', []))}")
        print(f"  Accent Color    : {data.get('palette', {}).get('accent')}")
        print(f"  Camera Motion   : Zoom: {data.get('camera', {}).get('zoom_trend')}, Amount: {data.get('camera', {}).get('zoom_amount')}")
        print(f"  Fields Extracted: {list(data.get('fields', {}).keys())}")
        print(f"\nSaved Template to : templates/{template_name}/template.json")
        print(f"Thumbnail saved to: templates/{template_name}/thumbnail.jpg")
        print(f"Reference frames  : templates/{template_name}/reference_frames/\n")
    except Exception as e:
        print(f"\nError during analysis: {e}")
        sys.exit(1)


def cmd_verify(args):
    """Executes the round-trip fidelity verification test."""
    template_name = args.template
    mgr = TemplateManager()
    if template_name not in mgr.list_templates():
        print(f"Error: Template '{template_name}' not found.")
        sys.exit(1)

    print(f"\n=======================================================")
    print(f"  ROUND-TRIP FIDELITY VERIFICATION TEST: {template_name}")
    print(f"=======================================================")
    print(f"  Auto-Fix Enabled: {args.auto_fix}")
    print(f"  Max Rounds      : {args.rounds}\n")

    try:
        report = round_trip_verify(
            template_name=template_name,
            num_samples=10,
            auto_fix=args.auto_fix,
            max_rounds=args.rounds
        )

        overall = report["overall_score"]
        status = "PASSED (High Fidelity)" if overall >= 0.70 else ("ACCEPTABLE" if overall >= 0.60 else "FLAGGED (Low Similarity)")

        print(f"Fidelity Verification Result:")
        print(f"  Overall Similarity Score : {overall:.2f} / 1.00 ({status})")
        print(f"  Auto-Fix Loop Applied    : {report['auto_fix_applied']} (Rounds: {report['rounds_executed']})")
        print(f"  Scenes Evaluated         : {len(report['scene_scores'])}")

        for sc in report["scene_scores"]:
            flag_str = "⚠️ LOW SIMILARITY" if sc["flagged_low"] else "✅ OK"
            print(f"    - {sc['scene']:<15}: {sc['score']:.2f} ({flag_str})")

        print(f"\nSide-by-side comparison images generated in:")
        print(f"  templates/{template_name}/verification/\n")
        print(f"Disclaimer: {report['disclaimer']}\n")

    except Exception as e:
        print(f"\nError during verification: {e}")
        sys.exit(1)


def cmd_templates(args):
    """Executes template lifecycle commands (list, export, import, delete, duplicate, rename)."""
    mgr = TemplateManager()
    action = args.action

    if action == "list":
        items = mgr.list_templates_metadata()
        if not items:
            print("No templates found in templates/ directory.")
            return

        print(f"\n{'NAME':<24} {'DIMENSIONS':<14} {'SCENES':<8} {'SIZE':<10} {'MODIFIED':<18}")
        print("-" * 76)
        for t in items:
            dims = f"{t['width']}x{t['height']}"
            print(f"{t['name']:<24} {dims:<14} {t['num_scenes']:<8} {t['size_kb']} KB    {t['date']:<18}")
        print()

    elif action == "export":
        if not args.name:
            print("Error: --name <template_name> required for export.")
            sys.exit(1)
        zip_p = mgr.export_template_zip(args.name, args.out)
        print(f"Successfully exported template '{args.name}' to: {zip_p}")

    elif action == "import":
        if not args.file:
            print("Error: --file <archive.zip> required for import.")
            sys.exit(1)
        imported_name = mgr.import_template_zip(args.file, args.name)
        print(f"Successfully imported template '{imported_name}' from: {args.file}")

    elif action == "delete":
        if not args.name:
            print("Error: --name <template_name> required for delete.")
            sys.exit(1)
        confirm = input(f"Are you sure you want to delete template '{args.name}'? (y/N): ") if not args.yes else "y"
        if confirm.lower() == "y":
            mgr.delete_template(args.name)
            print(f"Deleted template '{args.name}'.")
        else:
            print("Deletion cancelled.")

    elif action == "duplicate":
        if not args.name or not args.new_name:
            print("Error: template name and --new-name required for duplicate.")
            sys.exit(1)
        new_t = mgr.duplicate_template(args.name, args.new_name)
        print(f"Duplicated template '{args.name}' to '{new_t}'.")

    elif action == "rename":
        if not args.name or not args.new_name:
            print("Error: template name and --new-name required for rename.")
            sys.exit(1)
        mgr.rename_template(args.name, args.new_name)
        print(f"Renamed template '{args.name}' to '{args.new_name}'.")


def cmd_transcribe(args):
    """Transcribes an audio file into timed lyrics JSON using local faster-whisper."""
    audio_path = args.audio
    if not os.path.exists(audio_path):
        print(f"Error: Audio file not found: {audio_path}")
        sys.exit(1)

    print("\n" + "=" * 65)
    print(f"  {COPYRIGHT_WARNING}")
    print("=" * 65)
    print(f"\nTranscribing audio:")
    print(f"  Audio File     : {audio_path}")
    print(f"  Whisper Model  : {args.whisper_model}")
    print(f"  Language       : {args.language}")
    print(f"  Isolate Vocals : {args.isolate_vocals}")
    print(f"  Output JSON    : {args.out}\n")

    try:
        result = LyricsProcessor.transcribe_audio_whisper(
            audio_path=audio_path,
            model_size=args.whisper_model,
            language=args.language,
            isolate_vocals=args.isolate_vocals
        )
        lyrics = result.get("lyrics", [])
        is_instrumental = result.get("is_instrumental", False)
        detected_lang = result.get("language", "unknown")

        if is_instrumental:
            print("Notice: No singing or speech detected. Audio is instrumental.")
        else:
            print(f"Transcription successful! Generated {len(lyrics)} lines (Language: {detected_lang}).")

        with open(args.out, "w", encoding="utf-8") as f:
            json.dump(result, f, indent=2, ensure_ascii=False)
        print(f"Saved lyrics transcript to: {args.out}\n")

    except Exception as e:
        print(f"\nError during transcription: {e}")
        sys.exit(1)


def cmd_render(args):
    """Executes the render command from saved template."""
    mgr = TemplateManager()
    template_name = args.template or args.preset
    if not template_name:
        print("Error: --template <name> is required.")
        sys.exit(1)

    try:
        tdata = mgr.load_template(template_name)
    except FileNotFoundError as e:
        print(f"Error: {e}")
        sys.exit(1)

    song_path = args.song
    if not os.path.exists(song_path):
        print(f"Error: Song audio file not found: {song_path}")
        sys.exit(1)

    photo_path = args.photo
    if photo_path and not os.path.exists(photo_path):
        print(f"Warning: Photo '{photo_path}' not found. Using default dark background.")
        photo_path = None

    out_path = args.out or f"output_{template_name}.mp4"

    print("\n" + "=" * 65)
    print(f"  {COPYRIGHT_WARNING}")
    print("=" * 65)

    field_overrides = parse_set_args(args.set)

    lyrics_data = []
    if args.lyrics and os.path.exists(args.lyrics):
        lyrics_data = LyricsProcessor.parse_lyrics_file(args.lyrics)
        print(f"Loaded {len(lyrics_data)} lyric lines from {args.lyrics}")
    elif not args.auto_lyrics and os.path.exists("lyrics.txt"):
        lyrics_data = LyricsProcessor.parse_lyrics_file("lyrics.txt")
        print(f"Loaded {len(lyrics_data)} lyric lines from lyrics.txt")
    else:
        print(f"\nAuto-transcribing lyrics from audio with faster-whisper (model={args.whisper_model})...")
        try:
            trans_res = LyricsProcessor.transcribe_audio_whisper(
                audio_path=song_path,
                model_size=args.whisper_model,
                language=args.language,
                isolate_vocals=args.isolate_vocals
            )
            if trans_res.get("is_instrumental", False):
                print("Notice: No sung vocals detected (instrumental). Rendering without lyrics.")
                lyrics_data = []
            else:
                lyrics_data = trans_res.get("lyrics", [])
                print(f"Auto-transcribed {len(lyrics_data)} lines (Detected language: {trans_res.get('language')}).")
        except Exception as ex:
            print(f"Warning: Auto-transcription failed: {ex}. Rendering without lyrics.")
            lyrics_data = []

    print(f"\nRendering Video from Saved Template:")
    print(f"  Template: {template_name}")
    print(f"  Song    : {song_path}")
    print(f"  Photo   : {photo_path or 'None (dynamic background)'}")
    print(f"  Output  : {out_path}")
    print(f"  Lyrics  : {len(lyrics_data)} lines")
    print(f"  Preview : {'Yes (5s)' if args.preview else 'No (Full)'}")
    if field_overrides:
        print(f"  Fields  : {field_overrides}")
    print()

    renderer = TemplateRenderer(tdata)

    def print_progress(cur, total, pct, eta):
        bar_len = 30
        filled = int(bar_len * (cur / total))
        bar = "█" * filled + "-" * (bar_len - filled)
        sys.stdout.write(f"\r  [{bar}] {pct:5.1f}% | Frame {cur}/{total} | ETA: {eta} ")
        sys.stdout.flush()

    try:
        renderer.render(
            song_path=song_path,
            photo_path=photo_path,
            output_path=out_path,
            lyrics_data=lyrics_data,
            field_overrides=field_overrides,
            fps=args.fps,
            preview_mode=args.preview,
            progress_callback=print_progress
        )
        print(f"\n\nRender successfully finished! Video saved to: {out_path}\n")
    except Exception as e:
        print(f"\n\nError during rendering: {e}")
        sys.exit(1)


def cmd_prompt_render(args):
    """Generates a video directly from a natural language prompt."""
    prompt_text = args.prompt
    song_path = args.song
    if not os.path.exists(song_path):
        print(f"Error: Song audio file not found: {song_path}")
        sys.exit(1)

    photo_path = args.photo
    if photo_path and not os.path.exists(photo_path):
        print(f"Warning: Photo '{photo_path}' not found. Using default dark background.")
        photo_path = None

    out_path = args.out or "output_prompt_directed.mp4"

    print("\n" + "=" * 65)
    print("  AI PROMPT DIRECTOR - GENERATING VIDEO FROM PROMPT")
    print(f"  {COPYRIGHT_WARNING}")
    print("=" * 65)
    print(f" Prompt        : {prompt_text}")

    tdata = PromptDirector.parse_prompt(prompt_text, base_template_name="prompt_directed")
    print(f" Mapped Preset : {tdata['preset']}")
    print(f" Palette       : {', '.join(tdata['palette'])}")
    print(f" Physics       : Zoom: {tdata['settings']['zoom_strength']}, Tilt: {tdata['settings']['tilt_strength']}°, Glow: {tdata['settings']['glow_intensity']}, Glitch: {tdata['settings']['glitch_intensity']}")

    field_overrides = parse_set_args(args.set)

    lyrics_data = []
    if args.lyrics and os.path.exists(args.lyrics):
        lyrics_data = LyricsProcessor.parse_lyrics_file(args.lyrics)
        print(f" Loaded {len(lyrics_data)} lyric lines from {args.lyrics}")

    engine = RenderEngine(tdata)

    def print_progress(cur, total, pct, eta):
        bar_len = 30
        filled = int(bar_len * (cur / total))
        bar = "█" * filled + "-" * (bar_len - filled)
        sys.stdout.write(f"\r  [{bar}] {pct:5.1f}% | Frame {cur}/{total} | ETA: {eta} ")
        sys.stdout.flush()

    try:
        engine.render(
            song_path=song_path,
            photo_path=photo_path,
            output_path=out_path,
            lyrics_data=lyrics_data,
            field_overrides=field_overrides,
            fps=args.fps,
            preview_mode=args.preview,
            progress_callback=print_progress
        )
        print(f"\n\nRender successfully finished! Video saved to: {out_path}\n")
    except Exception as e:
        print(f"\n\nError during rendering: {e}")
        sys.exit(1)


def main():
    parser = argparse.ArgumentParser(
        description="Video Template Cloner (v2.0) - Declarative Template System & Render Engine"
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    # 1. Analyze subcommand
    p_analyze = subparsers.add_parser("analyze", help="Analyze reference video and save template")
    p_analyze.add_argument("video", help="Path to reference video (mp4, mov, mkv, etc.)")
    p_analyze.add_argument("--name", help="Name for the template (defaults to video filename)")
    p_analyze.set_defaults(func=cmd_analyze)

    # 2. Verify subcommand
    p_verify = subparsers.add_parser("verify", help="Run round-trip SSIM fidelity verification")
    p_verify.add_argument("--template", required=True, help="Name of template to verify")
    p_verify.add_argument("--auto-fix", action="store_true", help="Run numeric search auto-fix loop")
    p_verify.add_argument("--rounds", type=int, default=3, help="Max auto-fix rounds (default: 3)")
    p_verify.set_defaults(func=cmd_verify)

    # 3. Templates management subcommand
    p_templates = subparsers.add_parser("templates", help="Manage saved templates (list, export, import, delete)")
    p_templates.add_argument("action", choices=["list", "export", "import", "delete", "duplicate", "rename"], help="Action to perform")
    p_templates.add_argument("--name", help="Template name")
    p_templates.add_argument("--new-name", help="New template name (for rename/duplicate)")
    p_templates.add_argument("--file", help="Zip archive file (for import)")
    p_templates.add_argument("--out", help="Output zip archive path (for export)")
    p_templates.add_argument("--yes", "-y", action="store_true", help="Confirm deletion without prompt")
    p_templates.set_defaults(func=cmd_templates)

    # 4. Transcribe subcommand
    p_transcribe = subparsers.add_parser("transcribe", help="Transcribe audio to timed lyrics JSON")
    p_transcribe.add_argument("audio", help="Path to audio file (mp3, wav, m4a, flac, ogg)")
    p_transcribe.add_argument("--out", required=True, help="Output path for lyrics JSON file")
    p_transcribe.add_argument(
        "--whisper-model",
        choices=["tiny", "base", "small", "medium"],
        default="small",
        help="Whisper model size (default: small)"
    )
    p_transcribe.add_argument("--language", default="auto", help="Language code or 'auto' (default: auto)")
    p_transcribe.add_argument("--isolate-vocals", action="store_true", help="Isolate vocals using Demucs before transcribing")
    p_transcribe.set_defaults(func=cmd_transcribe)

    # 5. Render subcommand
    p_render = subparsers.add_parser("render", help="Render video with template, song, and photo")
    p_render.add_argument("--template", help="Name of template to use")
    p_render.add_argument("--preset", help="Alias for template name")
    p_render.add_argument("--song", required=True, help="Path to song audio file (mp3, wav, m4a, etc.)")
    p_render.add_argument("--photo", help="Path to background/cover photo (jpg, png)")
    p_render.add_argument("--lyrics", help="Path to lyrics text file (seconds | line, LRC, or plain lines)")
    p_render.add_argument("--auto-lyrics", action="store_true", help="Automatically transcribe lyrics from audio with faster-whisper")
    p_render.add_argument(
        "--whisper-model",
        choices=["tiny", "base", "small", "medium"],
        default="small",
        help="Whisper model size for auto-transcription (default: small)"
    )
    p_render.add_argument("--language", default="auto", help="Audio language for transcription or 'auto' (default: auto)")
    p_render.add_argument("--isolate-vocals", action="store_true", help="Run Demucs vocal isolation before transcribing")
    p_render.add_argument("--out", help="Output file path (default: output_<template>.mp4)")
    p_render.add_argument("--fps", type=float, default=30.0, help="Video frames per second (default: 30)")
    p_render.add_argument("--preview", action="store_true", help="Render 5-second quick preview")
    p_render.add_argument("--set", nargs="+", help="Field overrides in KEY=VALUE format (e.g. SONG_TITLE='My Song')")
    p_render.set_defaults(func=cmd_render)

    # 6. Prompt-Render subcommand
    p_prompt = subparsers.add_parser("prompt-render", help="Render video directly from an AI prompt (no reference video needed)")
    p_prompt.add_argument("--prompt", required=True, help="Creative prompt describing video visual style, mood, and pace")
    p_prompt.add_argument("--song", required=True, help="Path to song audio file (mp3, wav, m4a, etc.)")
    p_prompt.add_argument("--photo", help="Path to background/cover photo (jpg, png)")
    p_prompt.add_argument("--lyrics", help="Path to lyrics text file")
    p_prompt.add_argument("--out", help="Output file path")
    p_prompt.add_argument("--fps", type=float, default=30.0, help="Video frames per second (default: 30)")
    p_prompt.add_argument("--preview", action="store_true", help="Render 5-second quick preview")
    p_prompt.add_argument("--set", nargs="+", help="Field overrides in KEY=VALUE format")
    p_prompt.set_defaults(func=cmd_prompt_render)

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
