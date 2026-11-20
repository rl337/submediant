"""Render a Wiggle sequence locally."""
import argparse
import json
import re
from pathlib import Path
import sys

from .sequence import replay


def _video_title(sequence, path):
    title = sequence.get("title")
    if isinstance(title, str) and title.strip():
        return title.strip()
    filename = path.stem.removesuffix(".sequence")
    name = path.parent.name if filename == "sequence" and path.parent.name else filename
    return re.sub(r"[-_]+", " ", name).strip().title() or "Untitled sequence"


def main(argv=None):
    args0 = sys.argv[1:] if argv is None else argv
    if args0[:1] == ["album"]:
        from .album import main as run_album
        return run_album(args0[1:]) or 0
    parser = argparse.ArgumentParser(prog="submediant", description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    audio = sub.add_parser("audio", help="Verify and render a track WAV")
    audio.add_argument("--video", type=Path, help="Also render a full-song MP4 with lossless audio")
    audio.add_argument("--skin", type=lambda value: "atomcore" if value == "vacuum-tube-core" else value,
                       choices=("led-city", "atomcore"), default=None,
                       help="Full-song video skin (default: atomcore)")
    audio.add_argument("--video-config", type=Path, help="Full-song cabinet metadata (default: adjacent full-video.json)")
    video = sub.add_parser("video", help="Render a synchronized patchboard video")
    sub.add_parser("album", help="Verify or render album sides")
    for p in (audio, video):
        p.add_argument("sequence", type=Path)
        p.add_argument("output", type=Path)
    video.add_argument("--rig",type=Path,help="Optional visual-rig JSON; overrides the inline visualRig only for video")
    video.add_argument("--view", choices=("instruments", "circuit"))
    video.add_argument("--cover", type=Path,
                       help="Local square cover art for the instrument view (default: adjacent cover.png)")
    video.add_argument(
        "--skin", type=lambda value: "atomcore" if value == "vacuum-tube-core" else value,
        choices=("led-city", "atomcore"), default="led-city",
    )
    video.add_argument("--start", type=float, default=0, metavar="SECONDS")
    video.add_argument("--duration", type=float, metavar="SECONDS")
    video.add_argument("--fps", type=int, default=30)
    video.add_argument("--title", help="Displayed song title (default: sequence title or filename)")
    video.add_argument("--focus", nargs=2, metavar=("BUNDLE", "ASSET"), default=None)
    args = parser.parse_args(args0)
    try:
        seq = json.loads(args.sequence.read_text(encoding="utf-8"))
        if args.command == "audio":
            if args.video is not None:
                from .full_song_video import render_song
                render_song(seq, args.output, args.video, sequence_path=args.sequence,
                            config_path=args.video_config, title=_video_title(seq,args.sequence),
                            skin=args.skin or "atomcore")
                print(args.video)
            else:
                if args.video_config is not None:
                    raise ValueError("--video-config requires --video")
                if args.skin is not None:
                    raise ValueError("--skin requires --video")
                args.output.write_bytes(replay(seq))
        else:
            from .visual import render_video
            if args.rig is not None:
                seq = dict(seq, visualRig=json.loads(args.rig.read_text(encoding="utf-8")))
            view = args.view or ("circuit" if args.focus else "instruments")
            cover = args.cover
            if cover is None and view == "instruments":
                adjacent = args.sequence.with_name("cover.png")
                if adjacent.is_file():
                    cover = adjacent
            render_video(seq, args.output, skin=args.skin, start_seconds=args.start,
                         duration_seconds=args.duration, fps=args.fps,
                         title=args.title or (_video_title(seq,args.sequence) if view == "instruments" else "Submediant"),
                         focus=tuple(args.focus or ("room","room")),
                         view=view, cover=cover)
        print(args.output)
        return 0
    except (ValueError, KeyError, OSError, ImportError, RuntimeError) as exc:
        print(f"submediant: {exc}", file=sys.stderr)
        return 2
