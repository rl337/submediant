"""Render or verify all eleven Wiggle sequences, optionally writing the two sides."""
import argparse
import hashlib
import json
from pathlib import Path
import wave

from .sequence import RATE, replay


def sha(data):
    return hashlib.sha256(data).hexdigest()


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("index",type=Path)
    parser.add_argument("--side",choices=["A","B"])
    parser.add_argument("--out-dir",type=Path,help="Write side WAVs. Omit for verification only.")
    args=parser.parse_args(argv)
    index=args.index.resolve()
    album=json.loads(index.read_text(encoding="utf-8"))
    if (album["format"],album["version"],album["sampleRate"])!=("submediant.wiggle-album",1,RATE):
        raise ValueError("Unsupported Wiggle album")
    gap=album["interTrackGapFrames"]
    if type(gap) is not int or not 0<=gap<=RATE*10:
        raise ValueError("Invalid inter-track gap")
    tracks={t["id"]:t for t in album["tracks"]}
    if len(tracks)!=len(album["tracks"]):
        raise ValueError("Duplicate track ID")
    if args.out_dir:
        args.out_dir.mkdir(parents=True,exist_ok=True)
    for side in ([args.side] if args.side else ["A","B"]):
        info=album["sides"][side]
        assembled=[]
        frames=0
        for i,key in enumerate(info["trackIds"]):
            item=tracks[key]
            if frames!=item["sideStartFrame"]:
                raise ValueError(f"{key}: Cue does not match assembled frame")
            source=(index.parent/item["sequence"]).resolve()
            if not source.is_relative_to(index.parent):
                raise ValueError(f"{key}: Escaped album directory")
            data=source.read_bytes()
            if sha(data)!=item["sequenceSha256"]:
                raise ValueError(f"{key}: Sequence digest mismatch")
            wav=replay(json.loads(data))
            if sha(wav)!=item["wavSha256"] or len(wav)!=44+2*item["frameCount"]:
                raise ValueError(f"{key}: WAV digest/length mismatch")
            print(item["slot"],key,item["wavSha256"],flush=True)
            frames+=item["frameCount"]
            if args.out_dir:
                assembled.append(wav[44:])
            if i<len(info["trackIds"])-1:
                frames+=gap
                if args.out_dir:
                    assembled.append(bytes(gap*2))
        if frames!=info["frames"]:
            raise ValueError(f"Side {side}: assembled length mismatch")
        if args.out_dir:
            with wave.open(str(args.out_dir/f"Side {side}.wav"),"wb") as stream:
                stream.setparams((1,2,RATE,frames,"NONE","not compressed"))
                for part in assembled:
                    stream.writeframesraw(part)
        print(f"Side {side}: {frames} frames verified",flush=True)


if __name__=="__main__":
    main()
