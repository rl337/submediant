"""Shared full-song cabinet painter with Atomcore and LED City faces."""
import math
from PIL import ImageDraw
from .sequence import RATE
from .visual import font, canonical_skin, _scope, _band, _spectrum
from .materials import floor, paint_chassis
from .chalk import painter_tape_label
from .rig_geometry import CaseLayers, rotate_point, center_of
from .physical import _unit, cable_path, _cable, _plug
from .rig_controls import paint_controls
from .analog_face import paint_face_analog
from .crt import paint_crt_monitor
from .jewel_case import paint_jewel_case, COVER_STAGE_SIZE

INK='#ffefce'
FAINT='#dfc49b'

def text(d, xy, txt, size=11, color=INK, bold=False, anchor='lt', max_width=None):
    if max_width is not None:
        while txt and d.textlength(txt,font=font(size,bold))>max_width:
            txt=txt[:-1]
    d.text(xy,txt,font=font(size,bold),fill=color,anchor=anchor)

class Atomcore:
    def __init__(self, cover, config, pcm, fps, skin='atomcore'):
        self.skin=canonical_skin(skin)
        self.tube=self.skin=='atomcore'
        self.ink=INK if self.tube else '#e1fff6'
        self.faint=FAINT if self.tube else '#80bcc4'

        self.title=config['title']
        self.fps=fps
        self.music=tuple(g['id'] for g in config['groups'] if g['bus']=='music')
        self.drums=tuple(g['id'] for g in config['groups'] if g['bus']=='drums')
        self.names={g['id']:g['label'] for g in config['groups']}
        self.captions={g['id']:g['caption'] for g in config['groups']}
        for key, panel in config['panels'].items():
            self.names[key]=panel['label']; self.captions[key]=panel['caption']
        palette=(('#ffd78b','#ffa562','#bddb95','#ef9882','#eeb172') if self.tube else
                 ('#4af1b9','#71bfff','#ff89d1','#ffc684','#a6b1ff'))
        self.colors={k:palette[i%5] for i,k in enumerate(self.music)}
        self.colors.update(dict(music='#e7bd88',kit='#f0a97c',room='#d5b98f',output='#f2d6aa') if self.tube else
                           dict(music='#4af1b9',kit='#71bfff',room='#ff89d1',output='#4af1b9'))
        self.colors.update({g['id']:palette[i%5] for i,g in enumerate(config['groups']) if g['bus']=='drums'})
        slots=((43,100,165,156),(246,89,163,156),(439,109,162,156),(634,88,166,156),(836,103,164,156))
        self.boxes=dict(zip(self.music,slots))
        self.boxes.update(music=(1059,120,169,154),kit=(82,358,527,139),room=(663,362,179,139),output=(940,370,182,139),scope=(599,554,633,125))
        sections=config['chapters']
        meta={'controls':config['controls']}

        size=COVER_STAGE_SIZE
        self.base=floor(size,self.tube).convert('RGB')
        self.sections=sections
        self.meta=meta
        self.meters={}; self.cables=[]
        self.layers=ly=CaseLayers(self.base,self.boxes,self.tube)
        # Broad horizontal monitor is square to keep the live spectrum legible.
        ly.angles['scope']=0
        d=ImageDraw.Draw(self.base)
        painter_tape_label(d,(52,27),'SOURCE MODULES  /  ANALOG PATCH',size=15)
        painter_tape_label(d,(91,293),'RHYTHM & RETURN',size=15)
        painter_tape_label(d,(937,315),'SUMMING AMP',size=11)
        painter_tape_label(d,(1340,144),'SINGLE  /  INSERT',size=13)
        painter_tape_label(d,(65,535),self.title.upper()[:36],size=18)
        text(d,(85,601),'SUBMEDIANT  /  '+self.skin.upper().replace('-',' '),13,'#242123',True)
        text(d,(85,622),f'{len(pcm)/RATE:.2f} S   •   MONO 24 kHz',11,'#31302e')
        text(d,(85,640),config['credit'],11,'#31302e')
        for k in self.boxes:ly.shadow(k)
        d=ImageDraw.Draw(self.base)
        def port(k,side,n=0,cnt=1):return ly.socket(k,_unit(self.boxes[k],side,n,cnt))
        plugs=[]
        def patch(a,b,key,via=(),coil=False,shade=None):
            path=cable_path(a,b,via,coil)
            c=self.colors[key]
            _cable(d,path,self.tube,c,0,0,jacket=shade if self.tube else None)
            plugs.extend(((a,c),(b,c)))
            self.cables.append((key,path[8:-8] or path,c))
        for j,k in enumerate(self.music):
            out=port(k,'right'); inp=port('music','left',j,len(self.music))
            sx,sy=out[0]
            y=271+j*9
            patch(out,inp,k,((sx+17,sy+19),(sx+21,y),(1020+j*4,y),(1031+j*3,inp[0][1]+8)),
                 j in (0,2),('#82483d','#566445','#835a45','#5e4f64','#687342')[j])
        patch(port('music','right'),port('output','right',0,2),'music',((1265,192),(1261,330),(1201,352)),True,'#6c5944')
        p=port('kit','right',0,2)
        patch(p,port('room','left'),'kit',((635,392),(638,432)),False,'#5e5d42')
        patch(port('kit','right',1,2),port('output','left',1,2),'kit',((638,482),(642,525),(879,527),(897,470)),False,'#7b4939')
        patch(port('room','right'),port('output','left',0,2),'room',((875,428),(903,413)),False,'#827046')
        patch(port('output','right',1,2),port('scope','right'),'output',((1191,484),(1260,528),(1268,616)),True,'#5b525d')
        for k,b in self.boxes.items():
            lay,draw=ly.begin(k)
            kind='monitor' if k=='scope' else 'bank' if k=='kit' else 'pedal'
            paint_chassis(lay,b,self.tube,kind,k)
            x,y,w,h=b
            text(draw,(x+12,y+10),self.names[k],11,self.ink,bold=True,max_width=w-24)
            if k!='scope': text(draw,(x+13,y+26),self.captions[k],8,self.faint,max_width=w-26)
            if k=='kit':
                kw=(w-31)//max(1,len(self.drums))
                for j,ch in enumerate(self.drums):
                    xx=x+14+j*kw
                    text(draw,(xx+5,y+57),self.names[ch],9,self.ink,bold=True,max_width=kw-17)
                    self.plate(draw,k,ch,(xx,y+72,kw-7,47))
            elif meta['controls'].get(k):
                stages=meta['controls'][k]
                same=stages
                for j,n in enumerate(same):
                    desc={'transport':'PITCH PATH','lowpass':'TONE STAGE','envelope':'CONTOUR','delay':'ROOM TAP'}.get(n['op'],n['op'].upper())
                    self.paint_parameter(draw,(x+13,y+39+j*25,w-26,24),n,desc)
                self.plate(draw,k,k,(x+13,y+94,w-26,h-106))
            elif k in self.music or k=='room':
                self.plate(draw,k,k,(x+13,y+94,w-26,h-106))
            elif k=='music':
                for j,src in enumerate(self.music):
                    text(draw,(x+13,y+45+j*14),self.names[src].split(' / ')[-1][:12],8,self.faint)
                self.plate(draw,k,k,(x+67,y+56,w-82,65))
            elif k=='output':
                self.plate(draw,k,k,(x+18,y+48,w-35,63))
            ly.end(k)
        d=ImageDraw.Draw(self.base)
        # Full cabinet is static. The visible plugs sit on the case lip.
        for p,c in plugs:_plug(d,p,self.tube,c,False)
        paint_jewel_case(self.base,cover,title=self.title)
        d=ImageDraw.Draw(self.base)
        text(d,(1350,548),'A WIGGLE SEQUENCE',11,'#2e2b26',True)
        text(d,(1350,567),'H.264 VIDEO  /  LOSSLESS PCM',10,'#37332b')
        self.show_base=self.base

    def paint_parameter(self,d,b,n,desc):
        # The control values are fixed (as on a cabinet); lamps/needles are live.
        if self.tube:
            paint_face_analog(d,b,n,0.,label=desc)
        else:
            paint_controls(d,b,n,False,font)

    def plate(self,d,cab,group,b):
        x,y,w,h=b
        if not self.tube:
            d.rounded_rectangle((x,y,x+w-1,y+h-1),radius=3,fill='#080d11',outline='#4a7a90')
            self.meters[group]=(b,self.colors[group])
            return
        d.rounded_rectangle((x,y,x+w-1,y+h-1),radius=4,fill='#332c24',outline='#b59567')
        d.rounded_rectangle((x+2,y+2,x+w-3,y+h-3),radius=3,fill='#dfc99f',outline='#6a5334')
        cx=x+w/2;cy=y+h-7
        r=min(w*.43,h*.75)
        for i in range(13):
            t=math.radians(213+114*i/12)
            q=.79 if i%3==0 else .88
            d.line((cx+r*q*math.cos(t),cy+r*q*math.sin(t),cx+r*math.cos(t),cy+r*math.sin(t)),
                   fill='#93452f' if i>9 else '#5c4a31')
        text(d,(x+7,y+7),'VU',7,'#514226',True)
        d.line((x+9,y+4,x+w-10,y+4),fill='#f8ddb2')
        center=center_of(self.boxes[cab]); angle=self.layers.angles[cab]
        self.meters[group]=(rotate_point((cx,cy),center,angle),r,angle)

    def frame(self, i, pcm, levels):
        im=self.show_base.copy()
        d=ImageDraw.Draw(im)
        for k,meter in self.meters.items():
            if self.tube:
                p,r,tilt=meter
                a=math.radians(213+114*levels[k][i]-tilt)
                p2=(p[0]+r*.93*math.cos(a),p[1]+r*.93*math.sin(a))
                d.line((*p,*p2),fill='#8c3e29',width=2)
                d.ellipse((p[0]-2.5,p[1]-2.5,p[0]+2.5,p[1]+2.5),fill='#56402d')
            else:
                (x,y,w,h),color=meter
                for j in range(16):
                    left=x+5+j*(w-10)/16
                    lit=levels[k][i]>=(j+1)/16
                    d.rectangle((left,y+8,left+(w-10)/16-2,y+h-12),
                                fill=(color if j<13 else '#ffc684') if lit else '#203744')
                text(d,(x+5,y+h-10),'LEVEL',7,self.faint,bold=True)
        for j,(k,path,c) in enumerate(self.cables):
            power=levels[k][i]
            if power>.13:
                x,y=path[(i*7+11*j)%len(path)]
                d.ellipse((x-2,y-2,x+2,y+2),fill=c)
        stop=min(len(pcm),(i+1)*RATE//self.fps)
        window=pcm[max(0,stop-4096):stop]
        scope_box=(self.boxes['scope'][0]+13,self.boxes['scope'][1]+29,
                   self.boxes['scope'][2]-26,self.boxes['scope'][3]-43)
        if self.tube:
            paint_crt_monitor(d,scope_box,window,font=font)
        else:
            x,y,w,h=scope_box
            d.rounded_rectangle((x,y,x+w,y+h),radius=3,fill='#080d11',outline='#4a7a90')
            text(d,(x+6,y+5),'MASTER WAVEFORM',8,self.faint)
            text(d,(x+w//2+6,y+5),'MASTER SPECTRUM',8,self.faint)
            _scope(d,(x+6,y+20,w//2-16,h-28),window,self.colors['output'])
            bands=_band(window,32)
            _spectrum(d,(x+w//2+6,y+20,w//2-16,h-28),bands,bands,self.colors['kit'])
        sec=i/self.fps
        chapter=next((x for x in reversed(self.sections) if x['frame']<=i*RATE//self.fps),{})
        d.rounded_rectangle((86,656,519,684),radius=4,fill='#2e2821' if self.tube else '#080d11',outline='#a68a5c' if self.tube else '#4a7a90')
        text(d,(98,665),f'{int(sec)//60:02d}:{sec%60:05.2f}  /  {chapter.get("name","PERFORMANCE").upper()[:29]}',10,'#e6c291' if self.tube else self.ink,True)
        return im
