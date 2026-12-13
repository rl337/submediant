"""Append separate five-second Waxworks and Submediant QR/logo cards.

Requires FFmpeg (on PATH or through imageio-ffmpeg), an existing film/audio
edition and explicit Waxworks brand/card inputs.
No visual scene is re-rendered and no source file is modified. Review output
remains a local preview until both canonical destinations are deployed.
"""
import argparse
from datetime import datetime,timezone
import json
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import wave
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.build_production_card_assets import prepare,credit_card,load,digest,write_json,CARD


def assemble(args):
    card=load(CARD);out=args.output.resolve()
    if not out.is_relative_to((ROOT/'build').resolve()) or out.exists():raise ValueError('Choose a new directory under build/')
    music=card['musicSeconds'];fps=card['pictureFps'];seconds=card['creditSeconds'];total=music+sum(seconds.values())
    ff=shutil.which('ffmpeg')
    if ff is None:
        try:import imageio_ffmpeg
        except ImportError as error:raise RuntimeError('Install FFmpeg or imageio-ffmpeg to assemble credits') from error
        ff=imageio_ffmpeg.get_ffmpeg_exe()
    def command(arguments):
        with (out/'ffmpeg.log').open('a') as log:subprocess.run([ff,'-nostdin','-v','error',*arguments],stdout=log,stderr=log,check=True)
    out.mkdir(parents=True);inputs=out/'inputs';inputs.mkdir()
    for name,p in [('waxworks-logo.png',args.waxworks_logo),('waxworks-qr.png',args.waxworks_qr)]:shutil.copy2(p,inputs/name)
    generated=prepare()
    shutil.copy2(generated/'submediant-credit.png',out/'submediant-credit.png')
    credit_card(card['title'],'Visual modeling · animation · rendering',card['waxworksPermalink'],args.waxworks_logo,args.waxworks_qr,out/'waxworks-credit.png')
    # Existing audio is copied byte-for-byte; only the WAV header and a literal
    # zero-valued credits interval are added. No second dither or master gain.
    with args.audio.open('rb') as source:
        header=bytearray(source.read(68))
        if header[:4]!=b'RIFF' or header[60:64]!=b'data' or struct.unpack_from('<I',header,24)[0]!=48000:
            raise ValueError('Expected the stereo48kHz24-bit production master')
        size=struct.unpack_from('<I',header,64)[0]
        if size!=music*48000*6:raise ValueError('Music duration differs from card')
        added=sum(seconds.values())*48000*6
        struct.pack_into('<I',header,4,60+size+added);struct.pack_into('<I',header,64,size+added)
        with (out/'assembly-audio.wav').open('xb') as target:
            target.write(header);shutil.copyfileobj(source,target);target.write(bytes(added))
    for project in ['waxworks','submediant']:
        command(['-n','-loop','1','-framerate',str(fps),'-i',str(out/f'{project}-credit.png'),'-frames:v',str(seconds[project]*fps),'-c:v','libx264','-preset','slow','-crf','18','-pix_fmt','yuv420p','-video_track_timescale','12288','-an',str(out/f'{project}-credit.mp4')])
    def escaped(path):return str(path.resolve()).replace("'","'\\''")
    concat=out/'concat.txt'
    concat.write_text(''.join("file '"+escaped(p)+"'\n" for p in [args.video,out/'waxworks-credit.mp4',out/'submediant-credit.mp4']))
    command(['-n','-f','concat','-safe','0','-i',str(concat),'-map','0:v:0','-c:v','copy','-an',str(out/'picture-assembly.mp4')])
    final=out/'riverbed-resonance-with-credits.mp4'
    command(['-n','-i',str(out/'picture-assembly.mp4'),'-i',str(out/'assembly-audio.wav'),'-map','0:v:0','-map','1:a:0','-c:v','copy','-c:a','aac','-b:a','320k','-t',str(total),'-movflags','+faststart',str(final)])
    def packets(path):
        r=subprocess.run([ff,'-v','error','-i',str(path),'-map','0:v:0','-c:v','copy','-f','framecrc','-'],capture_output=True,text=True,check=True)
        return [row for row in r.stdout.splitlines() if row and not row.startswith('#')]
    original=packets(args.video);result=packets(final)
    assert len(original)==music*fps and len(result)==total*fps
    # The concat bitstream filter can repeat SPS/PPS headers. Compare original
    # packet clocks and decoded pixels rather than claiming packet-byte identity.
    clock=lambda row:[value.strip() for value in row.split(',')[:4]]
    assert [clock(r) for r in result[:len(original)]]==[clock(r) for r in original]
    decoded=[]
    for path in [args.video,final]:
        r=subprocess.run([ff,'-v','error','-i',str(path),'-map','0:v:0','-frames:v',str(music*fps),'-f','framemd5','-'],capture_output=True,text=True,check=True)
        decoded.append([line for line in r.stdout.splitlines() if line and not line.startswith('#')])
    assert decoded[0]==decoded[1],'Original decoded pictures differ'
    command(['-i',str(final),'-f','null','-'])
    frames=[]
    for project,t in [('waxworks',music+2),('submediant',music+seconds['waxworks']+2)]:
        path=out/f'{project}-encoded-frame.png'
        command(['-n','-ss',str(t),'-i',str(final),'-frames:v','1',str(path)])
        frames.append(dict(project=project,path=path.name,seconds=t,expected=card['waxworksPermalink'] if project=='waxworks' else card['permalink']))
    scans=[]
    if args.scan_python:
        for frame in frames:
            code='import cv2,sys,json; im=cv2.imread(sys.argv[1]); value,points,_=cv2.QRCodeDetector().detectAndDecode(im); print(json.dumps(dict(payload=value,size=list(im.shape[:2]))))'
            r=subprocess.run([str(args.scan_python),'-c',code,str(out/frame['path'])],capture_output=True,text=True,check=True)
            decoded=json.loads(r.stdout);assert decoded['payload']==frame['expected'],decoded
            scans.append(dict(**frame,decoded=decoded))
    with args.audio.open('rb') as source,(out/'assembly-audio.wav').open('rb') as joined:
        source.seek(68);joined.seek(68)
        while raw:=source.read(1048576):assert joined.read(len(raw))==raw
        assert not any(joined.read()),'Credits audio must be exact digital silence'
    manifest=dict(title=card['title'],productionId=card['productionId'],createdUtc=datetime.now(timezone.utc).isoformat(),owner='Richard Lee / Submediant production assembly',purpose='Local QR/logo credit preview and editor-ready assets',retention='Retain credits handoff and validation',status='local_preview_pending_deployed_URL_checks',musicSeconds=music,totalSeconds=total,fps=fps,totalFrames=len(result),originalDecodedPicturesAndPacketTimestampsPreserved=True,musicPcmPreserved=True,creditsSilent=True,qrScans=scans,credits=[dict(project='waxworks',startSeconds=music,durationSeconds=seconds['waxworks'],url=card['waxworksPermalink']),dict(project='submediant',startSeconds=music+seconds['waxworks'],durationSeconds=seconds['submediant'],url=card['permalink'])],inputs=dict(video=dict(path=str(args.video),sha256=digest(args.video)),audio=dict(path=str(args.audio),sha256=digest(args.audio)),waxworksLogo=dict(sha256=digest(args.waxworks_logo),credit='Richard Lee / Waxworks, CC BY 4.0'),waxworksQr=dict(sha256=digest(args.waxworks_qr))),files={p.name:dict(bytes=p.stat().st_size,sha256=digest(p)) for p in out.iterdir() if p.is_file()})
    write_json(out/'assembly.json',manifest)
    print(out)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ['video','audio','waxworks-logo','waxworks-qr','output']:p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--scan-python',type=Path,help='Optional Python with OpenCV for independent encoded-frame QR validation')
    assemble(p.parse_args())

if __name__=='__main__':main()
