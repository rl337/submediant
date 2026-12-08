"""Rendering-only mastering components and bounded, clock-aware observations.

No equipment or processor is synthesized here. Envelopes are measurements of
actual execution buffers at 100 Hz, not reconstructed waveform samples.
"""
from dataclasses import dataclass
from types import MappingProxyType
import math
import numpy as np
from .component_model import (ComponentDefinition,SignalRef,audio_in,audio_out,
    DisplayElement,DisplayKind,ComponentPanel,StereoLevelDisplay,require,integer)
from .mastering_model import MasteringSettings


@dataclass(frozen=True)
class WindowReading:
    peak: np.ndarray
    rms: np.ndarray


@dataclass(frozen=True)
class StageObservation:
    rate: int
    frames: int
    step: int
    minimum: np.ndarray
    maximum: np.ndarray
    mean_square: np.ndarray
    counts: np.ndarray
    offset_seconds: float=0.

    def bounds(self,start,end):
        require(math.isfinite(start) and math.isfinite(end) and 0<=start<=end,'Invalid observation interval')
        # A display window includes each 10 ms bin it intersects; retain the
        # native clock rather than interpreting these bins as audio samples.
        first=max(0,min(len(self.counts),math.floor((start-self.offset_seconds)*self.rate/self.step)))
        last=max(first,min(len(self.counts),math.ceil((end-self.offset_seconds)*self.rate/self.step)))
        return first,last

    def window(self,start,end):
        first,last=self.bounds(start,end)
        if first==last:return WindowReading(np.zeros(2),np.zeros(2))
        peak=np.maximum(np.max(np.abs(self.minimum[first:last]),axis=0),np.max(np.abs(self.maximum[first:last]),axis=0))
        counts=self.counts[first:last]
        rms=np.sqrt(np.sum(self.mean_square[first:last]*counts[:,None],axis=0)/sum(counts))
        return WindowReading(peak,rms)


class MasteringObservations:
    """Owned by one export; each stage holds at most 24,600 stereo envelope bins."""
    def __init__(self):self._stages={}
    @property
    def stages(self):return MappingProxyType(self._stages)
    def capture(self,name,samples,rate):
        require(name in ('input','eq','compression','gain','limiter','delivery') and name not in self._stages,'Unknown or duplicate mastering observation')
        require(type(rate) is int and rate in (24000,48000,192000),'Unsupported observation clock')
        require(samples.ndim==2 and samples.shape[1]==2 and 0<len(samples)<=rate*246,'Expected bounded stereo observation')
        step=rate//100;size=(len(samples)+step-1)//step
        minimum=np.empty((size,2));maximum=np.empty_like(minimum);power=np.empty_like(minimum);counts=np.empty(size,dtype=np.int32)
        for i,start in enumerate(range(0,len(samples),step)):
            block=samples[start:start+step];require(np.isfinite(block).all(),'Nonfinite mastering observation')
            minimum[i]=np.min(block,axis=0);maximum[i]=np.max(block,axis=0)
            power[i]=np.mean(block*block,axis=0);counts[i]=len(block)
        for array in (minimum,maximum,power,counts):array.flags.writeable=False
        self._stages[name]=StageObservation(rate,len(samples),step,minimum,maximum,power,counts)


@dataclass(frozen=True)
class MasteringStage:
    component: ComponentDefinition
    observation: str
    processes_audio: bool=True


@dataclass(frozen=True)
class MasteringConnection:
    source: SignalRef
    target: SignalRef


@dataclass(frozen=True)
class MasteringProjection:
    """An explicit view projection, separate from the executable equipment graph."""
    stages: tuple[MasteringStage,...]
    connections: tuple[MasteringConnection,...]

    @classmethod
    def build(cls,mixer,ports,settings: MasteringSettings):
        require(tuple(ports)==('left','right'),'Mastering view requires ordered stereo left/right')
        c=settings.compressor;e=settings.eq;l=settings.limiter
        specifications=(
            ('master-eq','TONAL EQ','eq',(f'Low {e.low_db:+g} dB / {e.low_hz:g} Hz',f'High {e.high_db:+g} dB / {e.high_hz:g} Hz','Enabled' if e.enabled else 'Bypassed')),
            ('master-compression','LINKED COMPRESSION','compression',(f'Ratio {c.ratio:g}:1 / threshold {c.threshold_db:g} dBFS',f'Attack {c.attack_ms:g} ms / release {c.release_ms:g} ms','Maximum-channel link' if c.enabled else 'Bypassed')),
            ('master-gain','LOUDNESS GAIN','gain',('Constant gain / entire performance',f'Goal {settings.target_lufs:g} LUFS' if settings.target_lufs is not None else 'No loudness goal','Peak ceiling takes priority')),
            ('master-limiter','TRUE-PEAK LIMITER','limiter',(f'Ceiling {l.ceiling_dbtp:g} dBTP',f'Internal margin {l.safety_margin_db:g} dB','192 kHz / compensated lookahead' if l.enabled else 'Bypassed')),
            ('master-conversion','SRC + FINAL DITHER','delivery',(f'Output {settings.output_rate//1000:g} kHz / PCM24','Seeded TPDF / applied once','Decoded delivery signal')),
            ('master-output','OUTPUT MEASUREMENTS','delivery',('Observation panel / no processing','Whole-track LUFS, LRA, true peak','Stereo correlation')))
        stages=[];connections=[];previous=tuple(SignalRef((mixer,),p) for p in ports)
        for index,(id_,label,observation,lines) in enumerate(specifications):
            elements=tuple(DisplayElement(f'setting-{i}',line,DisplayKind.SETTING,value='') for i,line in enumerate(lines))
            if index==5:elements+=(StereoLevelDisplay('stereo-level','Output L/R',signal=SignalRef((id_,),'left'),right_signal=SignalRef((id_,),'right')),)
            component=ComponentDefinition(id_,label,tuple(audio_in('in-'+p) for p in ports)+tuple(audio_out(p) for p in ports),panel=ComponentPanel(label,elements))
            stages.append(MasteringStage(component,observation,index<5))
            connections.extend(MasteringConnection(source,SignalRef((id_,),'in-'+p)) for source,p in zip(previous,ports))
            previous=tuple(SignalRef((id_,),p) for p in ports)
        return cls(tuple(stages),tuple(connections))


class MasteringBoard:
    """Reserve a measured bottom row beneath an unchanged performance board.

    All mastering meters use actual native-clock 10 ms observations. Audio cables
    describe offline data flow. Fixed whole-track measurements are labeled as such.
    """
    ROW_HEIGHT=300
    COLORS=('#65d5e6','#eeb067')
    def __init__(self,board,projection,observations,report):
        from PIL import Image,ImageDraw,ImageFont
        self.board,self.projection,self.observations,self.report=board,projection,observations,report
        self.font=ImageFont.load_default(size=14);self.heading=ImageFont.load_default(size=18)
        self.top=board.base.height;self.width=board.base.width;self.height=self.top+self.ROW_HEIGHT
        require(self.width>=2520 and self.width<=3840 and self.height<=3840,'Mastering row needs a 2520..3840 px wide board and 300 px bottom clearance')
        self.base=Image.new('RGB',(self.width,self.height),'#161c22');self.base.paste(board.base,(0,0))
        d=ImageDraw.Draw(self.base);d.text((32,self.top+8),'POST-MIX MASTERING  /  L + R',font=self.heading,fill='white')
        d.text((400,self.top+11),'Settings | stage readout / fixed whole-track output statistics',font=self.font,fill='#c5ced7')
        self.boxes={};self.columns={};gap=40;width=(self.width-64-5*gap)//6;y=self.top+68
        for i,stage in enumerate(projection.stages):
            x=32+i*(width+gap);self.boxes[stage.component.id]=(x,y,width,228)
            d.rounded_rectangle((x,y,x+width,y+228),radius=8,fill='#29333d',outline='#7f8f9c',width=2)
            d.text((x+14,y+8),stage.component.label,font=self.heading,fill='white')
            from .performance_layout import Rect
            column_width=(width-44)//2
            columns=(Rect(x+14,y+36,column_width,188),Rect(x+30+column_width,y+36,column_width,188))
            self.columns[stage.component.id]=columns
            if stage.processes_audio:self._write(self.base,columns[0],[e.label for e in stage.component.panel.elements[:3]])
        # The true exposed mixer sockets are transformed by the existing pose.
        source_id=projection.connections[0].source.path[0]
        layout=board.result.layout
        from .rig_geometry import rotate_point,center_of
        source=[]
        for channel,port in enumerate(('left','right')):
            sockets=[s for s in layout.patch_sockets if s.endpoint.path==(source_id,) and s.endpoint.port==port]
            require(bool(sockets),'Missing exposed stereo master socket')
            socket=sockets[0];point=socket.point
            pose=next((p for p in layout.poses if p.key==source_id),None)
            if pose:point=rotate_point(point,center_of(pose.box),pose.angle)
            source.append(point)
        self.cables=[]
        from .performance_layout import crosses_interior
        # Search a clear exit corridor against every actual equipment pose.
        obstacles=[p.bounds for p in layout.poses]
        for channel in range(2):
            for index,stage in enumerate(projection.stages):
                x,y,w,h=self.boxes[stage.component.id];target=(x,y+135+channel*38)
                if index:
                    px,py,pw,ph=self.boxes[projection.stages[index-1].component.id]
                    points=((px+pw,py+135+channel*38),target)
                else:
                    sx,sy=source[channel];lane=self.top+40+channel*14
                    # Existing tabletop routing uses the right gutter for long
                    # patch leads. Fail instead of drawing through an enclosure.
                    from .performance_layout import Rect
                    rects=[Rect(max(0,math.floor(a)),max(0,math.floor(b)),math.ceil(a+w)-max(0,math.floor(a)),math.ceil(b+h)-max(0,math.floor(b))) for a,b,w,h in obstacles if (a,b,w,h)!=pose.bounds] if pose else []
                    clear=None
                    # A tilted owner's lower edge can extend farther right
                    # than its upper output socket. Exit the complete envelope
                    # before turning downward, including on stereo consoles.
                    departure=max(math.ceil(sx)+24,math.ceil(pose.bounds[0]+pose.bounds[2])+12 if pose else 0)
                    for corridor in range(departure,self.width-12,12):
                        candidate=((sx,sy),(corridor,sy),(corridor,lane),(x-14-channel*8,lane),(x-14-channel*8,target[1]),target)
                        if all(not crosses_interior(a,b,r) for a,b in zip(candidate,candidate[1:]) for r in rects):clear=candidate;break
                    require(clear is not None,'No clear stereo master cable corridor')
                    points=clear
                self.cables.append((points,self.COLORS[channel]))
        self._paint_cables(self.base)

    def _paint_cables(self,image):
        from PIL import ImageDraw
        d=ImageDraw.Draw(image)
        for points,color in self.cables:
            d.line(points,fill='#0b1014',width=8,joint='curve');d.line(points,fill=color,width=3,joint='curve')
            for x,y in (points[0],points[-1]):d.ellipse((x-5,y-5,x+5,y+5),fill=color,outline='#101820',width=2)

    def _write(self,image,box,items,*,heading=False,color='#d1dbe3'):
        """Wrap with the actual font and reject overflow rather than clip text."""
        from PIL import ImageDraw
        font=self.heading if heading else self.font
        def width(value):
            ink=font.getbbox(value)
            return math.ceil(max(font.getlength(value),ink[2])-min(0,ink[0]))+2
        lines=[]
        for item in items:
            current=''
            for word in item.split():
                require(width(word)<=box.width,'Mastering word exceeds its column')
                trial=(current+' '+word).strip()
                if current and width(trial)>box.width:lines.append(current);current=word
                else:current=trial
            lines.append(current)
        height=max(22 if heading else 20,max((math.ceil(font.getbbox(line)[3]-min(0,font.getbbox(line)[1]))+2 for line in lines),default=0))
        require(len(lines)*height<=box.height,'Mastering text exceeds its column height')
        draw=ImageDraw.Draw(image)
        for index,line in enumerate(lines):
            ink=font.getbbox(line)
            draw.text((box.x+1-min(0,ink[0]),box.y+index*height+1-min(0,ink[1])),line,font=font,fill=color)
        return len(lines)*height

    def frame(self,index,fps):
        from PIL import ImageDraw
        integer(index,0,100000,'video frame');integer(fps,1,120,'video FPS')
        image=self.base.copy();image.paste(self.board.frame(index,fps),(0,0));self._paint_cables(image)
        d=ImageDraw.Draw(image);start=index/fps;end=(index+1)/fps
        def available(value,suffix=''):return f'{value:.1f}{suffix}' if value is not None else 'unavailable'
        from .performance_layout import Rect
        for stage in self.projection.stages:
            left,right=self.columns[stage.component.id]
            x,y,w,h=right.x,right.y,right.width,right.height
            if not stage.processes_audio:
                from .stereo_levels import StereoLevelReading,paint_stereo_levels
                reading=self.observations.stages['delivery'].window(start,end)
                paint_stereo_levels(image,(x+(w-48)//2,y,48,188),StereoLevelReading(tuple(reading.rms),tuple(reading.peak)),
                    artwork=self.board.studio_skin.renderer.artwork,theme=self.board.studio_skin.definition)
                m=self.report['measurements']['delivered_pcm24']
                lines=('WHOLE TRACK',
                    'Loudness '+available(m['integratedLufs'],' LUFS'),
                    'True peak '+available(m['truePeakDbtp'],' dBTP'),
                    'LRA '+available(m['loudnessRangeLu'],' LU'),
                    'Correlation '+(f"{m['correlation'][0]['value']:.3f}" if m['correlation'][0]['value'] is not None else 'unavailable'))
                self._write(image,left,lines)
            elif stage.observation in ('compression','limiter'):
                data=self.report['compression' if stage.observation=='compression' else 'limiter']
                trace=data.get('trace10Hz',());slot=int(start*10)
                gr=trace[slot]['maximumReductionDb'] if slot<len(trace) else None
                detail='Bypassed' if data.get('bypassed') else 'Reduction '+available(gr,' dB')
                used=self._write(image,right,[detail],heading=True,color='#eeb067')
                bar_y=y+used+6
                d.rectangle((x,bar_y,x+w,bar_y+12),fill='#10171d')
                if gr is not None:d.rectangle((x,bar_y,x+w*min(1,gr/24),bar_y+12),fill='#eeb067')
                caption_y=bar_y+16
                used=self._write(image,Rect(x,caption_y,w,right.bottom-caption_y),['0..24 dB / shared gain'])
                history_y=caption_y+used+8
                for i,k in enumerate(range(max(0,slot-29),min(len(trace),slot+1))):
                    value=trace[k]['maximumReductionDb']
                    if value is not None:
                        xx=x+i*w/30
                        d.line((xx,history_y+32,xx,history_y+32-32*min(1,value/24)),fill='#eeb067',width=3)
                self._write(image,Rect(x,history_y+38,w,right.bottom-history_y-38),['10 Hz / 3 s history'])
            elif stage.observation=='gain':
                used=self._write(image,right,[f"{self.report['constantGainDb']:+.2f} dB"],heading=True,color='#65d5e6')
                before=self.report['measurements']['after_compression']['integratedLufs']
                after=self.report['measurements']['after_gain']['integratedLufs']
                self._write(image,Rect(x,y+used+8,w,h-used-8),['Constant throughout track','Whole-track loudness',available(before)+' -> '+available(after)+' LUFS'])
            elif stage.observation=='eq':
                label='Flat / no EQ change' if self.report['eqBypassed'] else 'Stereo shelves applied'
                used=self._write(image,right,[label],heading=True,color='#65d5e6')
                self._write(image,Rect(x,y+used+8,w,h-used-8),['Same tonal response on L/R'])
            elif stage.observation=='delivery':
                used=self._write(image,right,[f"{self.report['inputRate']//1000:g} -> {self.report['outputRate']//1000:g} kHz"],heading=True,color='#65d5e6')
                self._write(image,Rect(x,y+used+8,w,h-used-8),['PCM24 / seeded TPDF',f"Dither seed {self.report['quantization']['seed']}"])
        return image
