"""Render a Wiggle sequence locally."""
import argparse
import json
from pathlib import Path
import sys

from .sequence import replay


def main(argv=None):
    args0 = sys.argv[1:] if argv is None else argv
    if args0[:1] == ["album"]:
        from .album import main as run_album
        return run_album(args0[1:]) or 0
    parser = argparse.ArgumentParser(prog="submediant", description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    audio = sub.add_parser("audio", help="Verify and render a track WAV")
    video = sub.add_parser("video", help="Render a synchronized patchboard video")
    sub.add_parser("album", help="Verify or render album sides")
    for p in (audio, video):
        p.add_argument("sequence", type=Path)
        p.add_argument("output", type=Path)
    video.add_argument("--rig",type=Path,help="Optional visual-rig JSON; overrides the inline visualRig only for video")
    video.add_argument("--view", choices=("instruments", "circuit"))
    video.add_argument(
        "--skin", type=lambda value: "atomcore" if value == "vacuum-tube-core" else value,
        choices=("led-city", "atomcore"), default="led-city",
    )
    video.add_argument("--start", type=float, default=0, metavar="SECONDS")
    video.add_argument("--duration", type=float, metavar="SECONDS")
    video.add_argument("--fps", type=int, default=30)
    video.add_argument("--title", default="Submediant")
    video.add_argument("--focus", nargs=2, metavar=("BUNDLE", "ASSET"), default=None)
    args = parser.parse_args(args0)
    try:
        seq = json.loads(args.sequence.read_text(encoding="utf-8"))
        if args.command == "audio":
            args.output.write_bytes(replay(seq))
        else:
            from .visual import render_video
            if args.rig is not None:
                seq = dict(seq, visualRig=json.loads(args.rig.read_text(encoding="utf-8")))
            render_video(seq, args.output, skin=args.skin, start_seconds=args.start,
                         duration_seconds=args.duration, fps=args.fps, title=args.title,
                         focus=tuple(args.focus or ("room","room")),
                         view=args.view or ("circuit" if args.focus else "instruments"))
        print(args.output)
        return 0
    except (ValueError, KeyError, OSError, ImportError, RuntimeError) as exc:
        print(f"submediant: {exc}", file=sys.stderr)
        return 2
