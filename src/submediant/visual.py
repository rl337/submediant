"""Signal-driven, optional patchboard video."""
import hashlib
import io
import math
from pathlib import Path
import shutil
import subprocess
import tempfile
import wave
from functools import lru_cache
from types import MappingProxyType

import numpy as np

from .skin_model import ATOMCORE, LED_CITY, SkinStyle, resolve_skin, legacy_skin

# Detached legacy tuple view; painters use the typed definitions directly.
SKINS=MappingProxyType({s.id:(s.name,s.subtitle,s.excerpt.background,s.excerpt.panel,
    s.excerpt.edge,s.excerpt.ink,s.excerpt.faint,s.excerpt.source_colors)
    for s in (LED_CITY,ATOMCORE)})
W,H=1280,720
MAX_VIDEO_SECONDS=12


def canonical_skin(skin):
    """Normalize a historical spelling at the public video boundary."""
    return resolve_skin(skin).id


def frame_intervals(start,stop,sample_rate,fps):
    if any(type(x) is not int for x in (start,stop,sample_rate,fps)) or not 0<=start<stop or not 1<=fps<=min(120,sample_rate):
        raise ValueError('Invalid video timing')
    for i in range(((stop-start)*fps+sample_rate-1)//sample_rate):
        yield start+i*sample_rate//fps,min(stop,start+(i+1)*sample_rate//fps)


@lru_cache(maxsize=24)
def font(size,bold=False):
    from PIL import ImageFont
    try:
        return ImageFont.truetype('DejaVuSansMono'+('-Bold' if bold else '')+'.ttf',size)
    except OSError:
        return ImageFont.load_default(size=size)


def _gain(a):
    rms=np.sqrt(np.mean(np.square(a,dtype=np.float64)))/32768 if len(a) else 0
    return min(1,max(0,(20*math.log10(max(rms,1e-5))+66)/66))


def _band(a,count=10):
    if len(a)<8:return np.zeros(count)
    freq=np.fft.rfftfreq(len(a),1/24000)
    spec=np.abs(np.fft.rfft(a*np.hanning(len(a))))/(len(a)*8192)
    cuts=np.geomspace(max(28,24000/len(a)),12000,count+1)
    peaks=[np.max(spec[(freq>=x)&(freq<y)],initial=0) for x,y in zip(cuts,cuts[1:])]
    return np.clip((20*np.log10(np.maximum(peaks,1e-6))+65)/65,0,1)


def _slice(a,origin,start,stop):
    return a[max(0,start-origin):max(0,stop-origin)]


def _scope(d,b,a,c):
    x,y,w,h=b
    d.line((x,y+h/2,x+w,y+h/2),fill='#483e36')
    if len(a)<2:return
    idx=np.linspace(0,len(a)-1,max(2,w)).astype(int)
    vals=np.clip(a[idx].astype(np.float64)/32768,-1,1)
    d.line([(x+i,y+h*(.5-.45*v)) for i,v in enumerate(vals)],fill=c,width=2)


def _spectrum(d,box,levels,hold,color):
    x,y,w,h=box
    rows=7
    dx=w/len(levels)
    dy=h/rows
    for j,(v,p) in enumerate(zip(levels,hold)):
        for i in range(rows):
            lit=(i+1)/rows<=v
            yy=y+h-(i+1)*dy
            d.rectangle((x+j*dx,yy,x+(j+1)*dx-2,yy+max(0,dy-1)),
                        fill=(color if i<5 else '#ffd67e') if lit else '#203744')
        if p>.04:
            yy=y+h-p*h
            d.line((x+j*dx,yy,x+(j+1)*dx-2,yy),fill='#dbfff0',width=1)


def _meter(d,b,v,color):
    x,y,w,h=b
    r=min(w*.45,h*.93); cx=x+w/2; cy=y+h-2
    for i in range(13):
        a=math.radians(205+i*130/12)
        xx,yy=math.cos(a)*r,math.sin(a)*r
        inset=.71 if i%3==0 else .86
        d.line((cx+xx,cy+yy,cx+xx*inset,cy+yy*inset),fill='#ffe1a7' if i<10 else '#d97739',width=1)
    a=math.radians(205+130*v)
    d.line((cx,cy,cx+math.cos(a)*r*.87,cy+math.sin(a)*r*.87),fill=color,width=2)
    d.ellipse((cx-2,cy-2,cx+2,cy+2),fill='#ffdfaa')


def _tube(d,x,y,level):
    fire=(int(97+158*level),int(52+103*level),int(21+52*level))
    d.rounded_rectangle((x,y,x+14,y+24),radius=5,fill=(74,45,29),outline='#bb7e45')
    for j in (4,7,10):
        d.line((x+j,y+7,x+j,y+18),fill=fire,width=2)
    d.line((x+3,y+20,x+11,y+20),fill=fire,width=2)
    d.rounded_rectangle((x-1,y+23,x+15,y+28),radius=2,fill='#885d38')


def _columns(nodes,rect):
    byid={n['id']:n for n in nodes}
    memo={}
    def depth(k):
        if k not in memo:
            memo[k]=1+max((depth(src) for src in byid[k]['inputs'].values() if src in byid),default=-1)
        return memo[k]
    for k in byid:depth(k)
    x,y,w,h=rect; cols=1+max(memo.values(),default=0); cw=w/cols
    coords={}
    for col in range(cols):
        ids=[k for k in byid if memo[k]==col]
        if not ids:continue
        ch=min(108,h/len(ids))
        top=y+(h-ch*len(ids))/2
        for i,k in enumerate(ids):
            coords[k]=(int(x+col*cw+5),int(top+i*ch+3),max(11,int(cw-20)),max(5,int(ch-7)))
    return coords


def _line(a,b):
    x,y=a; u,v=b
    r=(u-x)*.38
    return [((1-t)**3*x+3*(1-t)**2*t*(x+r)+3*(1-t)*t*t*(u-r)+t**3*u,
             (1-t)**3*y+3*(1-t)**2*t*y+3*(1-t)*t*t*v+t**3*v) for t in np.linspace(0,1,21)]


def _time(frame):
    m=frame*1000//24000
    return f'{m//60000:02}:{m//1000%60:02}.{m%1000:03}'


def _param(n):
    p=n['params']
    for k,unit in (('frequencyMilliHz','Hz'),('delayMs','ms'),('alphaMilli','damp'),('semitones','st'),('durationMs','ms')):
        if k in p:return f'{p[k]/(1000 if k.endswith("MilliHz") else 1):g} {unit}'
    if n['op']=='input':return p['name']
    if n['op']=='envelope':return f'A {p["attackMs"]} R {p["releaseMs"]} ms'
    if n['op']=='mix':return f'{len(n["inputs"])} inputs'
    return ''


class Board:
    """Aesthetic display of actual node and bus PCM, driven by sample intervals."""
    def __init__(self,trace,skin,title):
        self.trace=trace
        self.skin_definition=definition=legacy_skin(skin)
        self.skin=definition.id
        self.name,self.subtitle=definition.name,definition.subtitle
        palette=definition.excerpt
        self.bg,self.panel,self.edge=palette.background,palette.panel,palette.edge
        self.ink,self.faint,self.colors=palette.ink,palette.faint,palette.source_colors
        self.tube=definition.style is SkinStyle.ATOMCORE
        self.title=title
        self.cover=None
        self.show_case=False
        self.groups={};self.heat={};self.peak={}
        for n in trace.nodes:
            key=(n.occurrence,n.bundle,n.asset,n.scope)
            self.groups.setdefault(key,[]).append(n)

    def _components(self,start,stop):
        active=[]
        for k,g in self.groups.items():
            count=sum(len(_slice(n.samples,n.start_frame,start,stop)) for n in g)
            if count:active.append((count,k,g))
        return max(active,key=lambda x:x[0])[1:] if active else (None,[])

    def _spectrum(self,d,b,a,c,key):
        bands=_band(a)
        hold=np.maximum(bands,self.peak.get(key,np.zeros_like(bands))*.89)
        self.peak[key]=hold
        _spectrum(d,b,bands,hold,c)

    def _level(self,key,a):
        v=max(_gain(a),self.heat.get(key,0)*.83)
        self.heat[key]=v
        return v

    def image(self,start,stop):
        from .physical import draw_rig

        return draw_rig(self,start,stop,(
            font,_scope,_meter,self._spectrum,_tube,_gain,_slice,_time,_columns))

    def _master(self,d,data,frames):
        d.text((53,581),'FINAL WAVEFORM  /  MONO',font=font(13,True),fill=self.ink)
        empty=np.empty(0,dtype=np.int32)
        master=data.get('output',empty)
        _scope(d,(54,609,363,54),master,self.colors[0])
        d.line((437,586,437,678),fill=self.edge,width=2)
        for i,k in enumerate(('music','drums','room','output')):
            x=460+i*121; a=data.get(k,empty); c=self.colors[i];v=self._level(('bus',k),a)
            d.text((x,581),k.upper(),font=font(12,True),fill=self.faint)
            if self.tube:
                _meter(d,(x,609,94,56),v,c)
            else:
                self._spectrum(d,(x,609,94,52),a,c,('bus',k))
        d.line((936,586,936,678),fill=self.edge,width=2)
        d.text((956,583),'SAMPLE WINDOW',font=font(12,True),fill=self.faint)
        _scope(d,(956,609,212,49),master,self.colors[2])
        d.text((956,665),f'{frames:,} SAMPLES  /  REAL DSP',font=font(10),fill=self.faint)


def load_cover(path):
    """Decode the local single artwork; never fetch a URL or edit the sequence."""
    from PIL import Image, ImageOps, UnidentifiedImageError

    try:
        with Image.open(path) as art:
            if art.width != art.height or not 1 <= art.width <= 4096:
                raise ValueError('Cover art must be square and no larger than 4096 × 4096 pixels')
            rgba=ImageOps.exif_transpose(art).convert('RGBA')
            background=Image.new('RGBA',rgba.size,'#f1ece2')
            background.alpha_composite(rgba)
            return background.convert('RGB')
    except (UnidentifiedImageError, Image.DecompressionBombError) as exc:
        raise ValueError(f'Cannot read cover art: {path}') from exc


def render_video(sequence,destination,*,skin=None,start_seconds=0,duration_seconds=None,
                 fps=30,title=None,focus=('room','room'),view='circuit',cover=None,studio=None):
    """Mux trace frames with the same lossless, sample-aligned audio excerpt."""
    from .sequence import replay
    from .trace import RenderTrace

    skin=legacy_skin(skin if skin is not None else studio.definition.default_skin if studio is not None else LED_CITY)
    if not shutil.which('ffmpeg'):raise RuntimeError('Video rendering requires FFmpeg on PATH')
    try:
        import PIL  # noqa: F401
    except ImportError as exc:
        raise RuntimeError('Video rendering requires the Pillow video extra') from exc
    rate=sequence['sampleRate']
    if not math.isfinite(start_seconds) or start_seconds<0:raise ValueError('Invalid start')
    start=round(start_seconds*rate);stop=sequence['outputFrames']
    if duration_seconds is None:
        duration_seconds=MAX_VIDEO_SECONDS
    if not math.isfinite(duration_seconds) or not 0<duration_seconds<=MAX_VIDEO_SECONDS:
        raise ValueError(f'Video excerpts must be no longer than {MAX_VIDEO_SECONDS} seconds')
    stop=min(stop,start+round(duration_seconds*rate))
    intervals=list(frame_intervals(start,stop,rate,fps))
    if view not in ('circuit','instruments'):
        raise ValueError('Unknown video view')
    if cover is not None and view!='instruments':
        raise ValueError('Cover artwork is only supported in the instruments view')
    width,height=(W,H)
    show_case=view=='instruments'
    if show_case:
        from .jewel_case import COVER_STAGE_SIZE
        width,height=COVER_STAGE_SIZE
    cover_image=load_cover(cover) if cover is not None else None
    trace=RenderTrace(start_frame=start,stop_frame=stop,focus=focus if view=='circuit' else None)
    pcm=replay(sequence,trace=trace,studio=studio)
    title_from_sequence=sequence.get('title')
    if not isinstance(title_from_sequence,str) or not title_from_sequence.strip():
        title_from_sequence=None
    board=Board(trace,skin,title or title_from_sequence or ('Untitled sequence' if show_case else 'Submediant'))
    board.cover=cover_image
    board.show_case=show_case
    if view=='instruments':
        from .instruments import instrument_groups
        from .instrument_rig import draw_instrument_rig
        board.instruments=instrument_groups(sequence,trace)
        frame_image=lambda a,b:draw_instrument_rig(board,a,b,(font,_scope,_meter,board._spectrum,_tube,_gain,_slice,_time,_columns))
    else:
        frame_image=board.image
    out=Path(destination)
    out.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        temp=Path(tmp);audio=temp/'excerpt.wav';video=temp/'result.mp4';errors=temp/'ffmpeg.log'
        with wave.open(io.BytesIO(pcm),'rb') as src,wave.open(str(audio),'wb') as dst:
            src.setpos(start);dst.setparams((1,2,rate,stop-start,'NONE','not compressed'))
            dst.writeframes(src.readframes(stop-start))
        cmd=['ffmpeg','-nostdin','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{width}x{height}',
             '-r',str(fps),'-i','pipe:0','-i',str(audio),'-map','0:v:0','-map','1:a:0','-c:v','libx264',
             '-threads','2','-preset','fast','-crf','17','-pix_fmt','yuv420p','-c:a','alac',
             '-movflags','+faststart',str(video)]
        with errors.open('wb') as log:
            proc=subprocess.Popen(cmd,stdin=subprocess.PIPE,stderr=log)
            try:
                for a,b in intervals:proc.stdin.write(frame_image(a,b).tobytes())
                proc.stdin.close()
            except BrokenPipeError:
                proc.wait()
                raise RuntimeError('FFmpeg failed: '+errors.read_text(errors='replace')) from None
            except BaseException:
                proc.stdin.close();proc.kill();proc.wait()
                raise
            if proc.wait():raise RuntimeError('FFmpeg failed: '+errors.read_text(errors='replace'))
        shutil.copyfile(video,out)
    return out


def audio_sha256(file):
    blob=subprocess.run(['ffmpeg','-nostdin','-v','error','-i',str(file),'-map','0:a:0','-f','s16le','pipe:1'],
                        check=True,stdout=subprocess.PIPE).stdout
    return hashlib.sha256(blob).hexdigest()
