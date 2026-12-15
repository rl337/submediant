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


def main(argv=None, *, studio=None):
    args0 = sys.argv[1:] if argv is None else argv
    if args0[:1] in (["projects"],["project"]):
        from .production_project_cli import main as run_projects
        return run_projects(args0[1:])
    if args0[:1] == ["album"]:
        from .album import main as run_album
        try:
            return run_album(args0[1:],studio=studio) or 0
        except (ValueError,KeyError,OSError,ImportError,RuntimeError) as exc:
            print(f"submediant: {exc}",file=sys.stderr)
            return 2
    parser = argparse.ArgumentParser(prog="submediant", description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    audio = sub.add_parser("audio", help="Verify and render a track WAV")
    audio.add_argument("--performance-mode",choices=("non-expressive","normal","awkward","goat"),help="Default instrument-relative expression mode; local phrase directions override it, except non-expressive disables automatic expression")
    audio.add_argument("--fps",type=int,default=24,help="Full-song video frame rate")
    audio.add_argument("--video", type=Path, help="Also render a full-song MP4 with lossless audio")
    audio.add_argument("--skin", type=lambda value: "atomcore" if value == "vacuum-tube-core" else value,
                       choices=("led-city", "atomcore", "guitar", "diagnostic"), default=None,
                       help="Skin fallback; device overrides remain (guitar/diagnostic require equipment profile)")
    audio.add_argument("--video-config", type=Path, help="Full-song cabinet metadata (default: adjacent full-video.json)")
    video = sub.add_parser("video", help="Render a synchronized patchboard video")
    sub.add_parser("album", help="Verify or render album sides")
    sub.add_parser("projects", help="Manage production sources, cards and handoffs; Git stays manual")
    for p in (audio, video):
        p.add_argument("sequence", type=Path)
        p.add_argument("output", type=Path)
        p.add_argument("--binding",type=Path,help="Musical part-to-equipment binding (note-driven songs)")
        p.add_argument("--studio",type=Path,help="Reusable studio capability descriptor")
    video.add_argument("--rig",type=Path,help="Optional visual-rig JSON; overrides the inline visualRig only for video")
    video.add_argument("--view", choices=("instruments", "circuit"))
    video.add_argument("--cover", type=Path,
                       help="Local square cover art for the instrument view (default: adjacent cover.png)")
    video.add_argument(
        "--skin", type=lambda value: "atomcore" if value == "vacuum-tube-core" else value,
        choices=("led-city", "atomcore"), default=None,
        help="Wiggle excerpt skin override (default: selected studio, or led-city without --studio)",
    )
    video.add_argument("--start", type=float, default=0, metavar="SECONDS")
    video.add_argument("--duration", type=float, metavar="SECONDS")
    video.add_argument("--fps", type=int, default=30)
    video.add_argument("--title", help="Displayed song title (default: sequence title or filename)")
    video.add_argument("--focus", nargs=2, metavar=("BUNDLE", "ASSET"), default=None)
    args = parser.parse_args(args0)
    try:
        from .song_model import SongData
        from .studio import Studio, StudioDefinition
        from .output_paths import check_output_paths as _check_paths
        inputs=[args.sequence,args.binding]
        if args.studio is not None: inputs.append(args.studio)
        if args.command=="video":
            inputs.extend([args.rig,args.cover])
        if args.command=='audio':
            inputs.append(args.video_config)
        elif args.cover is None and (args.view or ('circuit' if args.focus else 'instruments'))=='instruments':
            adjacent=args.sequence.with_name('cover.png')
            if adjacent.is_file(): inputs.append(adjacent)
        outputs=[args.output]
        if args.command=='audio' and args.video is not None: outputs.append(args.video)
        _check_paths(inputs,outputs)
        document=json.loads(args.sequence.read_text(encoding='utf-8'))
        if isinstance(document,dict) and document.get('format')=='submediant.performance':
            return _equipment_audio(args,document,studio)
        if getattr(args,'performance_mode',None) is not None:raise ValueError('--performance-mode requires a note-driven musical song')
        if args.binding is not None: raise ValueError('--binding requires a note-driven musical song')
        selected=studio or (Studio(StudioDefinition.load(args.studio)) if args.studio else None)
        song=SongData.from_json(args.sequence.read_bytes())
        seq=song.to_wire()
        if args.command == "audio":
            if args.video is not None:
                from .full_song_video import render_song
                render_song(song, args.output, args.video, sequence_path=args.sequence,
                            config_path=args.video_config, title=_video_title(seq,args.sequence),
                            skin=args.skin, fps=args.fps, studio=selected)
                print(args.video)
            else:
                if args.video_config is not None:
                    raise ValueError("--video-config requires --video")
                if args.skin is not None:
                    raise ValueError("--skin requires --video")
                args.output.write_bytes(replay(song,studio=selected))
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
            render_video(seq, args.output, skin=args.skin if args.skin is not None else selected.definition.default_skin if selected is not None else "led-city", start_seconds=args.start,
                         duration_seconds=args.duration, fps=args.fps,
                         title=args.title or (_video_title(seq,args.sequence) if view == "instruments" else "Submediant"),
                         focus=tuple(args.focus or ("room","room")),
                         view=view, cover=cover, studio=selected)
        print(args.output)
        return 0
    except (ValueError, KeyError, OSError, ImportError, RuntimeError) as exc:
        print(f"submediant: {exc}", file=sys.stderr)
        return 2


def _equipment_audio(args,document,studio):
    from .performance_model import MusicalSong,PerformanceBinding
    from .equipment_model import EquipmentStudioDefinition
    from .equipment_studio import EquipmentStudio
    from .studio_video import VideoOptions
    if args.command!='audio': raise ValueError('Use audio --video for note-driven full-song video; excerpts remain Wiggle-only')
    if args.binding is None: raise ValueError('A musical song requires --binding')
    if args.video is None and (args.skin is not None or args.video_config is not None):
        raise ValueError('--skin and --video-config require --video')
    if studio is None:
        if args.studio is None: raise ValueError('A musical song requires an equipment --studio')
        studio=EquipmentStudio(EquipmentStudioDefinition.load(args.studio))
    if not isinstance(studio,EquipmentStudio): raise ValueError('A musical song requires an EquipmentStudio')
    song=MusicalSong.from_dict(document);binding=PerformanceBinding.load(args.binding)
    from .phrase_directions import PerformanceMode
    mode=PerformanceMode(args.performance_mode) if args.performance_mode is not None else None
    session=studio.session(song,binding) if mode is None else studio.session(song,binding,performance_mode=mode)
    result=session.export(args.output,args.video,
        options=VideoOptions(skin=args.skin,fps=args.fps,sequence_path=args.sequence,config_path=args.video_config),
        inputs=(args.sequence,args.studio,args.binding))
    try:
        print(f'{args.output}  sha256={result.wav_sha256}  render={result.render_id}  samples={result.frames}')
        if mode is not None:
            print('Performance mode: '+mode.value)
            for entry in result.plan.interpretation_trace:
                if entry.phrase=='performance-mode' and entry.status=='uninterpreted':print(entry.part+': '+entry.detail)
    finally: result.close()
    if args.video is not None: print(args.video)
    return 0
