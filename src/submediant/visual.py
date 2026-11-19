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

import numpy as np

SKINS={
    'led-city': ('LED CITY','SPECTRAL PATCHBOARD / SERIES 90','#090f19','#142734','#4a7a90','#e1fff6','#80bcc4',('#4af1b9','#71bfff','#ff89d1','#ffc684')),
    'vacuum-tube-core': ('VACUUM TUBE CORE','ANALOG MONITOR / SERIES VT','#261910','#422c1c','#91653b','#ffe7b4','#d0a877',('#ffa657','#ffa86c','#ffe0a0','#f78456')),
}
W,H=1280,720
MAX_VIDEO_SECONDS=12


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
        self.name,self.subtitle,self.bg,self.panel,self.edge,self.ink,self.faint,self.colors=SKINS[skin]
        self.tube=skin=='vacuum-tube-core'
        self.title=title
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
        from PIL import Image,ImageDraw
        im=Image.new('RGB',(W,H),self.bg);d=ImageDraw.Draw(im)
        for y in range(0,H,12):
            d.line((0,y,W,y),fill='#35251b' if self.tube else '#121f30')
        if not self.tube:
            for x in range(0,W,18):
                d.line((x,113,x,568),fill='#132132')
        for b in [(28,18,1252,107),(28,567,1252,693)]:
            d.rounded_rectangle(b,radius=10,fill=self.panel,outline=self.edge,width=2)
            for x in (b[0]+13,b[2]-13):
                for y in (b[1]+12,b[3]-12):
                    d.ellipse((x-2,y-2,x+2,y+2),fill=self.faint)
        d.text((57,29),self.name,font=font(34,True),fill=self.ink)
        d.text((60,77),self.subtitle,font=font(13,True),fill=self.colors[0])
        d.text((1214,40),self.title[:50],anchor='ra',font=font(19,True),fill=self.ink)
        d.text((1214,77),f'SAMPLE CLOCK  {_time(start)}  /  24 kHz MONO',anchor='ra',font=font(13),fill=self.faint)
        key,group=self._components(start,stop)
        data={k:_slice(a,self.trace.start_frame,start,stop) for k,a in self.trace.signals.items()}
        self._master(d,data,stop-start)
        if not group:
            d.text((640,330),'NO ACTIVE PATCH IN THIS INTERVAL',anchor='mm',font=font(20,True),fill=self.faint)
            return im
        nodes=[q.node for q in group]; lookup={q.node['id']:q for q in group}
        values={k:_slice(q.samples,q.start_frame,start,stop) for k,q in lookup.items()}
        coords=_columns(nodes,(45,148,1190,402))
        color={k:self.colors[i%len(self.colors)] for i,k in enumerate(lookup)}
        outs={};ins={}
        for n in nodes:
            x,y,w,h=coords[n['id']]
            outs[n['id']]=(x+w,y+h//2)
            for i,p in enumerate(n['inputs'],1):
                ins[n['id'],p]=(x,y+20+(h-20)*i//(len(n['inputs'])+1))
        for n in nodes:
            for port,source in n['inputs'].items():
                if source not in outs:continue
                cord=_line(outs[source],ins[n['id'],port]);g=_gain(values[source])
                d.line(cord,fill=self.bg,width=6)
                d.line(cord,fill=color[source] if g>.28 else self.edge,width=2)
                if g>.30:
                    dot=cord[(start//210)%len(cord)]
                    d.ellipse((dot[0]-2,dot[1]-2,dot[0]+2,dot[1]+2),fill=color[source])
        for n in nodes:
            name=n['id']; q=lookup[name]; x,y,w,h=coords[name]; c=color[name]
            k=(q.bundle,q.asset,q.scope,name)
            level=self._level(k,values[name])
            if h<18 or w<30:
                d.rectangle((x,y,x+w,y+h),fill=self.panel,outline=c)
                continue
            d.rounded_rectangle((x,y,x+w,y+h),radius=4,outline=c if level>.46 else self.edge,fill=self.panel)
            d.rectangle((x+2,y+2,x+w-2,y+20),fill='#634028' if self.tube else '#244355')
            f=font(11 if w>95 else 9,True)
            name_limit=max(1,(w-17)//7)
            heading=n['op'].replace('lowpass','low-pass').upper()
            if h<=65 and n['op']=='delay':heading+=' / '+_param(n)
            d.text((x+6,y+4),heading[:name_limit],font=f,fill=self.ink)
            top=y+23; left=x+(46 if len(n['inputs'])>1 else 8)
            if h>65:
                d.text((x+(17 if len(n['inputs'])>1 else 8),y+22),(name+' / '+_param(n))[:max(1,(w-16)//6)],font=font(9),fill=self.faint)
                top+=13
            if self.tube and h>=43 and w>=72:_tube(d,x+w-21,y+4,level)
            chart=(left,top,max(7,x+w-10-left),max(5,y+h-4-top))
            op=n['op'];a=values[name]
            if self.tube and op in ('input','mix','gain','multiply','delay','split3'):
                _meter(d,chart,level,c)
            elif not self.tube and op in ('input','mix','gain','multiply','noise','split3'):
                self._spectrum(d,chart,a,c,k)
            else:
                if op in ('lowpass','delay'):
                    src=next(iter(n['inputs'].values()),None)
                    if src in values:_scope(d,chart,values[src],self.edge)
                _scope(d,chart,a,c)
            if op in ('transport','envelope'):
                p=n['params']; end=max(1,p.get('durationMs',0)*24 if op=='transport' else q.source_offset_frames+len(q.samples))
                path=[(v['atMs']*24/end,v['positionMilli']/1000) for v in p['points']] if op=='transport' else [(0,0),(min(.48,p['attackMs']*24/end),1),(max(.52,1-p['releaseMs']*24/end),1),(1,0)]
                xx,yy,ww,hh=chart
                d.line([(xx+u*ww,yy+hh-v*hh) for u,v in path],fill=self.faint,width=1)
                t=np.clip((start-q.origin_frame)/end,0,1);xp=xx+t*ww
                d.line((xp,yy,xp,yy+hh),fill=c,width=2)
            x0,y0=outs[name]
            d.ellipse((x0-4,y0-4,x0+4,y0+4),fill=self.bg,outline=c,width=2)
            for p,src in n['inputs'].items():
                xx,yy=ins[name,p]
                d.ellipse((xx-4,yy-4,xx+4,yy+4),fill=self.bg,outline=color.get(src,self.faint),width=2)
                if len(n['inputs'])>1 and h>=65 and yy>=y+34:
                    d.text((xx+6,yy),p[:8],anchor='lm',font=font(8),fill=self.faint)
        d.text((49,122),f'PATCH RACK  /  {key[1].upper()} : {key[2].upper()}',
               font=font(13,True),fill=self.faint)
        d.text((1228,122),f'{len(nodes):02d} LIVE MODULES  //  {sum(len(n["inputs"]) for n in nodes):02d} LINKS',anchor='ra',font=font(12),fill=self.faint)
        return im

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
                _tube(d,x+79,595,v)
            else:
                self._spectrum(d,(x,609,94,52),a,c,('bus',k))
        d.line((936,586,936,678),fill=self.edge,width=2)
        d.text((956,583),'SAMPLE WINDOW',font=font(12,True),fill=self.faint)
        _scope(d,(956,609,212,49),master,self.colors[2])
        d.text((956,665),f'{frames:,} SAMPLES  /  REAL DSP',font=font(10),fill=self.faint)


def render_video(sequence,destination,*,skin='led-city',start_seconds=0,duration_seconds=None,
                 fps=30,title='Submediant',focus=('room','room')):
    """Mux trace frames with the same lossless, sample-aligned audio excerpt."""
    from .sequence import replay
    from .trace import RenderTrace

    if skin not in SKINS:raise ValueError(f'Unknown skin: {skin}')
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
    trace=RenderTrace(start_frame=start,stop_frame=stop,focus=focus)
    pcm=replay(sequence,trace=trace)
    board=Board(trace,skin,title)
    out=Path(destination)
    out.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        temp=Path(tmp);audio=temp/'excerpt.wav';video=temp/'result.mp4';errors=temp/'ffmpeg.log'
        with wave.open(io.BytesIO(pcm),'rb') as src,wave.open(str(audio),'wb') as dst:
            src.setpos(start);dst.setparams((1,2,rate,stop-start,'NONE','not compressed'))
            dst.writeframes(src.readframes(stop-start))
        cmd=['ffmpeg','-nostdin','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}',
             '-r',str(fps),'-i','pipe:0','-i',str(audio),'-map','0:v:0','-map','1:a:0','-c:v','libx264',
             '-threads','2','-preset','fast','-crf','17','-pix_fmt','yuv420p','-c:a','alac',
             '-movflags','+faststart',str(video)]
        with errors.open('wb') as log:
            proc=subprocess.Popen(cmd,stdin=subprocess.PIPE,stderr=log)
            try:
                for a,b in intervals:proc.stdin.write(board.image(a,b).tobytes())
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
