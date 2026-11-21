"""Perform typed album data through reusable studios, with fresh track sessions."""
import argparse
from pathlib import Path
import wave

from .album_model import AlbumData
from .song_model import SongData
from .studio import Studio, StudioDefinition
from .wire_format import RATE, digest, require


# Retain the small public helper used by older integrations.
sha=digest


def perform_album(index,*,studio=None,side=None,out_dir=None):
    index=Path(index).resolve();album=AlbumData.load(index);studio=studio or Studio()
    sides=(side,) if side else ('A','B')
    require(all(key in album.sides for key in sides),'Unknown album side')
    sessions={};sources=[index,studio.definition.source_path]
    # Check every selected song's input pins and studio requirements before any
    # audio is performed or destination side is opened.
    for key in sides:
        for id_ in album.sides[key].track_ids:
            track=album.tracks[id_];source=(index.parent/track.sequence).resolve()
            require(source.is_relative_to(index.parent),f'{id_}: Escaped album directory')
            sources.append(source)
            data=source.read_bytes();require(digest(data)==track.sequence_sha256,f'{id_}: Sequence digest mismatch')
            song=SongData.from_json(data)
            require(song.expected_wav_sha256==track.wav_sha256 and song.output_frames==track.frames,f'{id_}: WAV digest/length mismatch')
            sessions[id_]=studio.session(song)
    out=Path(out_dir) if out_dir is not None else None
    if out is not None:
        from .output_paths import check_output_paths
        check_output_paths(sources,[out/f'Side {key}.wav' for key in sides])
        out.mkdir(parents=True,exist_ok=True)
    for key in sides:
        info=album.sides[key];assembled=[]
        for i,id_ in enumerate(info.track_ids):
            track=album.tracks[id_];wav=sessions[id_].render_audio()
            require(digest(wav)==track.wav_sha256 and len(wav)==44+2*track.frames,f'{id_}: WAV digest/length mismatch')
            print(track.slot,id_,track.wav_sha256,flush=True)
            if out is not None:
                assembled.append(wav[44:])
                if i<len(info.track_ids)-1: assembled.append(bytes(album.gap_frames*2))
        if out is not None:
            with wave.open(str(out/f'Side {key}.wav'),'wb') as stream:
                stream.setparams((1,2,RATE,info.frames,'NONE','not compressed'))
                for part in assembled: stream.writeframesraw(part)
        print(f'Side {key}: {info.frames} frames verified',flush=True)
    return album


def main(argv=None,*,studio=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('index',type=Path)
    parser.add_argument('--side',choices=['A','B'])
    parser.add_argument('--out-dir',type=Path,help='Write side WAVs. Omit for verification only.')
    parser.add_argument('--studio',type=Path,help='Reusable studio capability descriptor')
    args=parser.parse_args(argv)
    selected=studio or (Studio(StudioDefinition.load(args.studio)) if args.studio else Studio())
    perform_album(args.index,studio=selected,side=args.side,out_dir=args.out_dir)


if __name__=='__main__':
    main()
