"""Complete native performance board with render-only compact microphone faces."""
from dataclasses import dataclass,fields,replace
from types import SimpleNamespace
import math
import numpy as np
from submediant.component_model import require,ComponentPanel,SignalRef,DisplayKind
from submediant.room_capture_model import RoomMicrophoneDefinition
from submediant.panel_arrangement import RowContainer,ColumnContainer,DisplayItem,ChildPanels,ChildPanelItem
from submediant.mastering_view import MasteringBoard,MasteringProjection,WindowReading
from submediant.mastering_model import MasteringSettings
from submediant.observation_plan_model import SampleRequirement


@dataclass(frozen=True)
class PerformanceMicrophone(RoomMicrophoneDefinition):
    """Same capture boundary and signals; short native metadata columns."""
    @property
    def component(self):
        original=super().component;elements=[]
        for e in original.panel.elements:
            if e.id.startswith('arrival-'):
                a=self.arrivals[int(e.id.split('-')[1])];p=a.paths[0]
                e=replace(e,label=f'{a.source.device}: {p.distance_m:.1f}m {p.angle_degrees:.0f}deg',value='')
            elif e.id=='response':e=replace(e,label=f'Hz {self.low_cut_hz.as_dsp_float():g}/{self.high_cut_hz.as_dsp_float():g} x{self.sensitivity.text}',value='')
            elif e.signal is not None:e=replace(e,kind=DisplayKind.LED_STRIP)
            else:e=replace(e,label=e.label+': '+e.value,value='')
            elements.append(e)
        settings=tuple(DisplayItem(e.id) for e in elements if e.signal is None)
        signals=tuple(DisplayItem(e.id) for e in elements if e.signal is not None)
        rows=tuple(ColumnContainer(settings[i:i+2]) for i in range(0,len(settings),2))
        children=ChildPanels(ColumnContainer(tuple(ChildPanelItem(c.id) for c in original.children)))
        projected=replace(original,panel=ComponentPanel(original.panel.title,tuple(elements)),arrangement=RowContainer((RowContainer((*rows,*signals)),children)))
        require(projected.ports==original.ports and projected.children==original.children and projected.connections==original.connections,'Microphone projection changed capture topology')
        require([(e.id,e.signal_refs) for e in elements]==[(e.id,e.signal_refs) for e in original.panel.elements],'Microphone projection changed observations')
        return projected


def microphone_projection(studio):
    devices=tuple(PerformanceMicrophone(**{f.name:getattr(d,f.name) for f in fields(d) if f.init}) if isinstance(d,RoomMicrophoneDefinition) else d for d in studio.devices)
    return replace(studio,devices=devices,tabletop_width=3300)


class NativePerformanceCanvas:
    """Keep validated native gear/cables at their exact coordinates, hide legend gutter."""
    def __init__(self,native,width=3840,height=1860,*,camera=None):
        from PIL import Image
        self.native,self.result=native,native.result
        layout=native.result.layout
        right=max([p.bounds[0]+p.bounds[2] for p in layout.poses]+[x for c in layout.connections for x,y in (*c.points,*c.physical_path)])
        bottom=max([p.bounds[1]+p.bounds[3] for p in layout.poses]+[y for c in layout.connections for x,y in (*c.points,*c.physical_path)])
        self.crop=(0,0,math.ceil(right)+12,math.ceil(bottom)+12) if camera is None else tuple(camera)
        require(len(self.crop)==4 and self.crop[:2]==(0,0) and all(type(v) is int for v in self.crop),'Invalid native camera rectangle')
        body_right=max(p.bounds[0]+p.bounds[2] for p in layout.poses);body_bottom=max(p.bounds[1]+p.bounds[3] for p in layout.poses)
        require(self.crop[2]>=max(math.ceil(body_right)+12,math.ceil(right)+8) and self.crop[3]>=max(math.ceil(body_bottom)+12,math.ceil(bottom)+8),'Native camera would clip equipment or cable strokes')
        require(self.crop[2]<=layout.width-400,'Native routing uses the detailed legend gutter')
        require(self.crop[2]<=width and self.crop[3]<=height,'Full native board exceeds the selected performance viewport')
        self.base=Image.new('RGB',(width,height));native.studio_skin.renderer.background(self.base,native.studio_skin.definition)
        self.base.paste(native.base.crop(self.crop),(0,0))
        self.exposure=dict(components=[p.key for p in layout.poses],crop=list(self.crop),diagramId=layout.diagram_identity,
                           microphoneRepresentation='Native receiver / direct distance and angle summary; complete reflected paths in trailing context',
                           acousticConnections=sum(c.__class__.__name__=='AcousticConnection' for c in native.result.plan.effective_studio.routing),detailedRoutingLegend='Trailing context and routing-paths.json; connections remain drawn',musicalEventCards='Diagnostic source cards omitted; retained events and bindings unchanged',
                           participants=[p.definition.id for p in native.result.plan.devices if p.definition.family is not None],scaled=False)
    def frame(self,index,fps):
        image=self.base.copy();image.paste(self.native.frame(index,fps).crop(self.crop),(0,0));return image


class RetainedStageMeter:
    """Read real native-clock 10ms bins without materializing an entire stage."""
    def __init__(self,reader,offers):
        self.reader,self.offers=reader,offers;self.rate=offers[0].data.window.rate;self.frames=offers[0].data.window.frames;self.step=self.rate//100
        require(all(o.data.window.rate==self.rate and o.data.window.frames==self.frames for o in offers),'Mastering stereo clocks differ')
    def window(self,start,end):
        first=max(0,min(self.frames,math.floor(start*self.rate/self.step)*self.step));last=max(first,min(self.frames,math.ceil(end*self.rate/self.step)*self.step))
        peak=np.zeros(2);power=np.zeros(2);count=last-first
        for a in range(first,last,4096):
            b=min(last,a+4096)
            for channel,offer in enumerate(self.offers):
                values=self.reader.read(offer.id,a,b)[:,0];peak[channel]=max(peak[channel],float(np.max(np.abs(values))));power[channel]+=float(np.sum(values*values))
        return WindowReading(peak,np.sqrt(power/count) if count else power)


def retained_mastering(reader):
    settings=MasteringSettings.from_dict(reader.snapshot('master-recipe')['settings']);stages={}
    for name,device in (('input','master-input'),('eq','master-eq'),('compression','master-compression'),('gain','master-gain'),('limiter','master-limiter'),('delivery','master-output')):
        offers=tuple(next(a for a in reader.plan.acquisitions if isinstance(a.data,SampleRequirement) and a.subject.stage.id=='master' and a.subject.path==(device,) and a.subject.port==port) for port in ('left','right'))
        stages[name]=RetainedStageMeter(reader,offers)
    return settings,SimpleNamespace(stages=stages),reader.snapshot('master-summary')['measurements']


class FullPerformanceBoard:
    def __init__(self,native,reader,case,*,camera=None):
        self.canvas=NativePerformanceCanvas(native,camera=camera);settings,observations,report=retained_mastering(reader)
        self.master=MasteringBoard(self.canvas,MasteringProjection.build('mix',('left','right'),settings),observations,report)
        self.case,self.rate,self.branch=case,settings.output_rate,'master'
        self.last_metadata=dict(layout='Full native equipment board with bottom mastering row',size=[case.width,case.height],focusPeriodSeconds=None,
            **self.canvas.exposure,packingOrder=list(case.packing_order),masteringComponents=[s.component.id for s in self.master.projection.stages],masterSettings=settings.to_dict(),audioStage='master')
    def frame_at(self,sample):return self.master.frame(round(sample*self.case.fps/self.rate),self.case.fps)
