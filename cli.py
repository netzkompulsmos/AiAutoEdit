"""
Command Line Interface for Video Template Cloner.

Usage:
  1. Analyze a reference video:
     python cli.py analyze reference.mp4 --name my_template

  2. Render a new video using a template:
     python cli.py render --template my_template --song new.mp3 --photo me.jpg --out out.mp4 --set SONG_TITLE="Midnight" ARTIST="Luna" EDITOR="@aesthetic"
"""

import os
import sys
import argparse
from typing import Dict

from core.template_manager import TemplateManager
from core.video_analyzer import analyze_reference_video
from core.render_engine import RenderEngine
from core.lyrics_processor import LyricsProcessor, COPYRIGHT_WARNING


def parse_set_args(set_args: list[str]) -> Dict[str, str]:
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
    """Executes the analyze command."""
    video_path = args.video
    if not os.path.exists(video_path):
        print(f"Error: Video file not found: {video_path}")
        sys.exit(1)

    template_name = args.name or os.path.splitext(os.path.basename(video_path))[0]
    print(f"\n=======================================================")
    print(f"  VIDEO TEMPLATE CLONER - ANALYZING REFERENCE VIDEO")
    print(f"=======================================================")
    print(f" Reference: {video_path}")
    print(f" Template : {template_name}")
    print(f" Presets  : {args.preset or 'auto-detect'}\n")

    try:
        data = analyze_reference_video(
            video_path=video_path,
            template_name=template_name,
            preset_override=args.preset
        )
        print("\nAnalysis Complete!")
        print(f"  Format          : {data['format']['width']}x{data['format']['height']} @ {data['format']['fps']}fps ({data['format']['duration']}s)")
        print(f"  Detected Preset : {data['preset']}")
        print(f"  Scenes Detected : {len(data['scenes'])}")
        print(f"  Palette Colors  : {', '.join(data['palette'])}")
        print(f"  Camera Motion   : Zoom: {data['camera_motion']['zoom_trend']}, PanX: {data['camera_motion']['pan_x']}")
        print(f"  Beat Reactivity : {data['beat_reactions']['visual_reactivity']} (corr: {data['beat_reactions']['correlation']})")
        print(f"  AI Description  : {data['description']}")
        print(f"\nSaved Template to: templates/{template_name}/template.json")
        print(f"Contact frames in: templates/{template_name}/frames/\n")
    except Exception as e:
        print(f"\nError during analysis: {e}")
        sys.exit(1)


def cmd_render(args):
    """Executes the render command."""
    mgr = TemplateManager()
    template_name = args.template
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

    # Display required copyright warning
    print("\n" + "=" * 65)
    print(f"  {COPYRIGHT_WARNING}")
    print("=" * 65)

    # Parse field overrides
    field_overrides = parse_set_args(args.set)

    # Process lyrics
    lyrics_data = []
    if args.lyrics and os.path.exists(args.lyrics):
        lyrics_data = LyricsProcessor.parse_lyrics_file(args.lyrics)
        print(f"Loaded {len(lyrics_data)} lyric lines from {args.lyrics}")
    else:
        # Check if lyrics.txt exists in current directory or template directory
        fallback_lyrics = os.path.join(mgr.templates_dir, template_name, "lyrics.txt")
        if os.path.exists("lyrics.txt"):
            lyrics_data = LyricsProcessor.parse_lyrics_file("lyrics.txt")
            print(f"Loaded {len(lyrics_data)} lyric lines from lyrics.txt")
        elif os.path.exists(fallback_lyrics):
            lyrics_data = LyricsProcessor.parse_lyrics_file(fallback_lyrics)
            print(f"Loaded {len(lyrics_data)} lyric lines from {fallback_lyrics}")

    print(f"\nRendering Video:")
    print(f"  Template: {template_name} (Preset: {tdata['preset']})")
    print(f"  Song    : {song_path}")
    print(f"  Photo   : {photo_path or 'None (dark theme)'}")
    print(f"  Output  : {out_path}")
    print(f"  Preview : {'Yes (5s)' if args.preview else 'No (Full)'}")
    if field_overrides:
        print(f"  Fields  : {field_overrides}")
    print()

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
        description="Video Template Cloner - TikTok-Style Music & Lyric Edit Video Generator"
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    # 1. Analyze subcommand
    p_analyze = subparsers.add_parser("analyze", help="Analyze reference video and save template")
    p_analyze.add_argument("video", help="Path to reference video (mp4, mov, mkv, etc.)")
    p_analyze.add_argument("--name", help="Name for the template (defaults to video filename)")
    p_analyze.add_argument("--preset", choices=["code_editor_lyrics", "spotify_card_bw", "search_to_player_lyrics"],
                           help="Force a specific preset")
    p_analyze.set_defaults(func=cmd_analyze)

    # 2. Render subcommand
    p_render = subparsers.add_parser("render", help="Render video with template, song, and photo")
    p_render.add_argument("--template", required=True, help="Name of template to use")
    p_render.add_argument("--song", required=True, help="Path to song audio file (mp3, wav, m4a, etc.)")
    p_render.add_argument("--photo", help="Path to background/cover photo (jpg, png)")
    p_render.add_argument("--lyrics", help="Path to lyrics text file (seconds | line or plain lines)")
    p_render.add_argument("--out", help="Output file path (default: output_<template>.mp4)")
    p_render.add_argument("--fps", type=float, default=30.0, help="Video frames per second (default: 30)")
    p_render.add_argument("--preview", action="store_true", help="Render 5-second quick preview")
    p_render.add_argument("--set", nargs="+", help="Field overrides in KEY=VALUE format (e.g. SONG_TITLE='My Song')")
    p_render.set_defaults(func=cmd_render)

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
