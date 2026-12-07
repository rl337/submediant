"""Bounded V1 SVG equipment views of existing read-only performance results.

This additive prototype leaves the technical board untouched. Typography is
qualified against the configured installed font, recorded in each manifest;
panel labels remain text while shared symbol glyphs use portable font outlines. No render method owns an
instrument, capture service or mastering service.
"""
from dataclasses import dataclass,replace
from html import escape
import json
from functools import cached_property
from hashlib import sha256
from pathlib import Path
import io
import math
from pyiv import Config
import numpy as np
from .component_model import Direction,PortKind,DisplayKind,NumericControlKind,SignalRef,identity,require,canonical
from .equipment_representation_model import (RepresentationFamily as F,ViewSize,EquipmentViewRequest,EquipmentViewOptions,RouteOccurrence,ComponentPlot,ComponentDetail)
from .schematic_symbols import SchematicSymbols,ConnectionStyle
from .equipment_chart_artwork import EquipmentChartArtwork,SharedSchematicSymbols
from .component_representations import ComponentRepresentationLayouts


@dataclass(frozen=True)
class ViewTypographyOptions:
    font_path: str|None=None
    size: int=16
    def __post_init__(self):
        require(self.font_path is None or isinstance(self.font_path,str) and self.font_path,'Invalid font path')
        require(type(self.size) is int and 16<=self.size<=24,'Readable text size must be 16–24 pixels')


class ViewTypography:
    def __init__(self,options: ViewTypographyOptions):self.options=options
    @cached_property
    def _font(self):
        # Optional visual dependency stays out of model/catalogue imports.
        from .visual import font
        from PIL import ImageFont
        return ImageFont.truetype(io.BytesIO(Path(self.options.font_path).read_bytes()),self.options.size) if self.options.font_path else font(self.options.size)
    def load(self):return self._font
    @property
    def identity(self):
        f=self.load();source=f.path
        data=source.getvalue() if hasattr(source,'getvalue') else Path(source).read_bytes()
        return sha256(data).hexdigest()
    def width(self,text):
        f=self.load();box=f.getbbox(text)
        return math.ceil(max(f.getlength(text),box[2]-min(0,box[0])))


@dataclass(frozen=True)
class RenderedEquipmentView:
    svg: str
    metadata_json: str
    @property
    def manifest(self):return json.loads(self.metadata_json)


@dataclass
class _Card:
    id: str
    path: tuple[str,...]
    component: object
    device: object
    family: F
    width: int
    height: int
    lines: tuple[str,...]
    symbol: str|None
    rejected: tuple[str,...]=()
    inner: bool=False
    x: int=0
    y: int=0
    reading: tuple[float,float]|None=None
    setting: object=None
    controls: tuple=()
    plot: object=None
    signal: SignalRef|None=None
    plot_kind: ComponentPlot|None=None
    selected_ports: tuple[str,...]|None=None

    def ports(self):
        for p in self.component.ports:
            if self.selected_ports is not None and p.id not in self.selected_ports:continue
            # Composite boundary inner-face occurrences invert graphical flow.
            incoming=(p.direction is Direction.INPUT)!=self.inner
            yield p,incoming
    def anchor(self,port):
        ports=list(self.ports());p,incoming=next((p,inc) for p,inc in ports if p.id==port)
        same=[p for p,inc in ports if inc==incoming]
        return (self.x if incoming else self.x+self.width,self.y+80+same.index(p)*24)


@dataclass(frozen=True)
class _Edge:
    source: str
    source_port: str
    target: str
    target_port: str
    style: ConnectionStyle
    label: str
    scope: tuple[str,...]


class EquipmentViewRenderer:
    implementation_id='submediant.equipment-representations-v4-native-observations'
    def __init__(self,symbols: SchematicSymbols,typography: ViewTypography,layouts: ComponentRepresentationLayouts,artwork: EquipmentChartArtwork):
        self.symbols,self.typography,self.layouts=symbols,typography,layouts
        self.artwork=artwork

    def _symbol(self,device,path):
        if len(path)>1:return None
        from .observation_snapshots import ObservationEquipment
        if isinstance(device,ObservationEquipment):return device.symbol_id
        from .equipment_model import PluckedInstrumentDefinition,PercussionKitDefinition,DrumKitDefinition,AmplifierDefinition,MixerDefinition,CabinetDefinition,RoomDefinition
        from .microphone_model import MicrophoneDefinition
        from .room_capture_model import RoomMicrophoneDefinition
        from .bowed_equipment import BowedInstrumentDefinition
        from .xylophone_equipment import MalletInstrumentDefinition
        from .ukulele_equipment import UkuleleDefinition
        pairs=((PluckedInstrumentDefinition,'instrument-plucked-strings'),(UkuleleDefinition,'instrument-plucked-strings'),
               (BowedInstrumentDefinition,'instrument-bowed-strings'),(MalletInstrumentDefinition,'instrument-mallet'),
               (PercussionKitDefinition,'instrument-drum'),(DrumKitDefinition,'instrument-drum'),
               (AmplifierDefinition,'processor-amp'),(MixerDefinition,'processor-mixer'),
               (CabinetDefinition,'output-speaker'),(RoomDefinition,'recording-room'),
               (MicrophoneDefinition,'recording-mic'),(RoomMicrophoneDefinition,'recording-mic'))
        return next((symbol for cls,symbol in pairs if isinstance(device,cls)),None)

    def _card(self,id,path,component,device,family,result,request,options,*,inner=False):
        setting=None;reading=None;plot=None
        if request.ports is not None:
            for port in request.ports:component.port(port)
        settings=tuple(e for e in component.panel.elements if e.kind is DisplayKind.SETTING) if component.panel else ()
        lines=()
        if family is F.NUMERIC:
            setting=next((e for e in settings if e.id==request.setting and e.numeric is not None),None)
            numeric=tuple(e for e in settings if e.numeric is not None)
            require(setting is not None or request.setting is None and not numeric,'A declared numeric setting is required')
            lines=(setting.label+' / '+setting.numeric.unit,setting.numeric.text,'Read-only resolved setting') if setting else ('No declared numeric settings',)
        elif family is F.METER:
            require(request.signal is not None and request.signal in result.signals,'Required retained observation unavailable')
            require(component.port(request.signal.port).kind is PortKind.AUDIO,'Measured view requires an audio port')
            reader=result.signals[request.signal]
            require(options.stop_frame<=len(reader),'Observation window exceeds retained signal')
            values=np.asarray(reader[options.start_frame:options.stop_frame],dtype=np.float64)
            require(values.ndim==1 and len(values)==options.stop_frame-options.start_frame and np.all(np.isfinite(values)),'Invalid retained observation window')
            require(np.max(np.abs(values),initial=0)<=1e100,'Meter samples outside qualified numeric range')
            from .equipment_skins import rms_peak
            reading=rms_peak(values)
            lines=(request.signal.port+' / linear amplitude',f'RMS {reading[0]:.5g} / peak {reading[1]:.5g}',
                   f'Frames {options.start_frame}:{options.stop_frame} @ {self._clock(result)} Hz')
        elif family is F.PLOT:
            if request.plot is ComponentPlot.POLAR:
                from .microphone_model import MicrophoneDefinition
                from .room_capture_model import RoomMicrophoneDefinition
                from .observation_snapshots import ObservationEquipment
                require(len(path)==1 and (isinstance(device,(MicrophoneDefinition,RoomMicrophoneDefinition)) or isinstance(device,ObservationEquipment) and device.pattern is not None),'Polar model not applicable: no declared microphone pattern')
                lines=(device.pattern.value,'Declared signed response model','Solid: positive / dashed: negative');plot=('polar',None)
            else:
                require(request.signal in result.signals,'Required retained plot observation unavailable')
                require(component.port(request.signal.port).kind is PortKind.AUDIO,'Measured plot requires an audio port');reader=result.signals[request.signal]
                require(options.stop_frame<=len(reader),'Plot window exceeds retained signal')
                values=np.asarray(reader[options.start_frame:options.stop_frame],dtype=np.float64)
                require(values.ndim==1 and len(values)==options.stop_frame-options.start_frame and np.isfinite(values).all(),'Invalid retained plot observation')
                require(np.max(np.abs(values),initial=0)<=1e100,'Plot samples outside qualified numeric range')
                rate=self._clock(result)
                if request.plot is ComponentPlot.WAVEFORM:
                    # One interval per horizontal pixel; extrema preserve short peaks.
                    bins=np.array_split(values,min(256,len(values)))
                    plot=('waveform',tuple((float(np.min(b)),float(np.max(b))) for b in bins),
                          tuple(float(v) for v in np.r_[0,np.cumsum([len(b) for b in bins])]+options.start_frame))
                    lines=(request.signal.port+' / actual retained waveform',f'Frames {options.start_frame}:{options.stop_frame} @ {rate} Hz','Time (ms) / linear amplitude')
                else:
                    require(len(values)>=2,'Spectrum needs at least two retained samples')
                    n=len(values);w=.5-.5*np.cos(2*np.pi*np.arange(n)/n)
                    power=np.abs(np.fft.rfft(values*w))**2/(n*np.sum(w*w))
                    power[1:-1 if n%2==0 else None]*=2
                    plot=('spectrum',tuple(float(v) for v in power))
                    lines=(request.signal.port+' / periodic Hann power per bin',f'Frames {options.start_frame}:{options.stop_frame} @ {rate} Hz','Frequency (Hz) / dB re unit power','Display columns show maximum bin power')
        elif family is F.FACE:
            lines=tuple(e.label+': '+e.value for e in settings)+('Read-only equipment settings',) if settings else ('No declared panel controls','Read-only equipment interface')
        elif family is F.GRAPH:
            lines=('Atomic component','No declared internal components') if not component.children else ()
        inputs=sum(inc for _,inc in _Card(id,path,component,device,family,1,1,(),None,inner=inner,selected_ports=request.ports).ports())
        ports=max(inputs,(len(component.ports) if request.ports is None else len(request.ports))-inputs)
        width=max(250,self.typography.width(component.label)+40,self.typography.width('/'.join(path)+(' / inner boundary' if inner else ''))+40,
                  *(self.typography.width(s)+40 for s in lines),
                  max((self.typography.width(p.id+' / '+p.kind.value) for p in component.ports),default=0)*2+120)
        if self._symbol(device,path) is None:width=max(width,self.typography.width('Generic functional block')+40)
        if family is F.METER:width=max(width,self.typography.width('-60 dBFS ... 0 dBFS / OVER')+40)
        height=max(170,110+ports*24)+len(lines)*26
        if family is F.NUMERIC and setting:height+=56;width=max(width,80+len(setting.numeric.text)*32)
        if family is F.METER:height+=72
        if family is F.PLOT:height+=220;width=max(width,360)
        if family is F.FACE:height+=30;width+=50
        layout=self.layouts.describe(path,component).layout(family)
        width=max(width,layout.minimum.width);height=max(height,layout.minimum.height)
        return _Card(id,path,component,device,family,width,height,lines,self._symbol(device,path),inner=inner,reading=reading,setting=setting,controls=settings if family is F.FACE else (),plot=plot,signal=request.signal,plot_kind=request.plot,selected_ports=request.ports)

    def render(self,result,requests,options=EquipmentViewOptions(),*,routes=()):
        require(isinstance(options,EquipmentViewOptions),'Expected typed view options')
        require(isinstance(requests,(tuple,list)) and all(isinstance(r,EquipmentViewRequest) for r in requests),'Expected typed view requests')
        require(isinstance(routes,(tuple,list)) and len(routes)<=options.max_edges,'Visual edge limit exceeded')
        requests=tuple(requests);routes=tuple(routes)
        require(0<len(requests)<=options.max_instances and len({r.id for r in requests})==len(requests),'Invalid or duplicate visual instance inventory')
        require(all(isinstance(r,RouteOccurrence) for r in routes) and len(set(routes))==len(routes),'Invalid route occurrence inventory')
        # Access checks the lifetime even when this view has no dynamic meters.
        len(result.signals)
        rate=self._clock(result)
        from .observation_views import RetainedEquipmentView
        retained=isinstance(result,RetainedEquipmentView)
        studio=result.studio if retained else result.plan.effective_studio
        devices={d.id:d for d in studio.devices}
        inventory={path:(component,d) for d in studio.devices for path,component in d.component.walk()}
        contracts={path:self.layouts.describe(path,node) for path,(node,_) in inventory.items()}
        cards=[];edges=[];selections=[]
        for request in requests:
            require(request.path in inventory,f'Unknown component: {request.path}')
            component,device=inventory[request.path];family=request.family
            # Validate the exhaustive contract even for a simple schematic request.
            self.layouts.describe(request.path,component)
            if family is F.GRAPH:
                candidates,connections=self._graph(request,component,device,result,options)
                size=self._size(candidates,connections)
            else:
                card=self._card(request.id,request.path,component,device,family,result,request,options)
                candidates=[card];connections=[];size=ViewSize(card.width,card.height)
            require(request.available.contains(size),'Representation exceeds readable bounds; author another explicit layout')
            cards.extend(candidates);edges.extend(connections)
            selections.append(dict(id=request.id,path=list(request.path),family=family.value,minimum=dict(width=size.width,height=size.height),
                                   scope='selected-port-boundary' if request.ports is not None else 'expanded-topology' if family is F.GRAPH and component.children else 'atomic-boundary' if family is F.GRAPH else 'equipment-boundary',
                                   selectedPorts=list(request.ports) if request.ports is not None else None,symbol=candidates[0].symbol or 'generic-labelled-block',plot=request.plot.value if request.plot else None,
                                   observation=(dict(path=list(request.signal.path),port=request.signal.port,
                                   start=options.start_frame,stop=options.stop_frame,rate=rate,method='linear RMS and absolute peak' if family is F.METER else request.plot.value) if request.signal else None)))
        by_id={c.id:c for c in cards}
        require(len(by_id)==len(cards)<=options.max_instances,'Visual instance limit exceeded')
        require(all(len(c.id)<=160 for c in cards),'Visual instance identifier too long')
        for route in routes:
            require(route.source in by_id and route.target in by_id,'Unknown visual route occurrence')
            a,b=by_id[route.source],by_id[route.target]
            require(len(a.path)==len(b.path)==1 and not a.inner and not b.inner,'External routes need explicit outer boundary instances')
            require(route.source_port in {p.id for p,inc in a.ports()} and route.target_port in {p.id for p,inc in b.ports()},'Displayed route endpoint was omitted by port selection')
            actual=next((c for c in studio.routing if c.source.device==a.path[0] and c.source.port==route.source_port and c.target.device==b.path[0] and c.target.port==route.target_port),None)
            require(actual is not None,'Visual route does not exist in executed graph')
            from .recording_model import AcousticConnection
            style=ConnectionStyle.ACOUSTIC if isinstance(actual,AcousticConnection) else ConnectionStyle.ELECTRICAL
            label='ACOUSTIC' if style is ConnectionStyle.ACOUSTIC else 'AUDIO / gain '+actual.gain.text
            edges.append(_Edge(route.source,route.source_port,route.target,route.target_port,style,label,()))
        require(len(edges)<=options.max_edges,'Visual edge limit exceeded')
        size=self._size(cards,edges)
        require(ViewSize(options.width,options.height).contains(size),'Equipment view exceeds canvas; select another representation or author another view')
        self._place(cards,edges)
        coverage=[]
        shown={c.path for c in cards}
        for path in inventory:
            state='shown' if path in shown else 'abstracted' if any(path[:len(r.path)]==r.path for r in requests) else 'intentionally omitted'
            ancestors=[c.path for c in cards if len(c.path)<len(path) and path[:len(c.path)]==c.path]
            coverage.append(dict(path=list(path),state=state,abstractedBy=list(max(ancestors,key=len)) if state=='abstracted' and ancestors else None,claim='component boundary; internal traces not claimed'))
        font=self.typography.load()
        metadata=dict(format='submediant.equipment-view',version=2,renderer=self.implementation_id,symbols=self.symbols.implementation_id,
                      symbolsId=self.symbols.identity,renderId=result.render_id,wavSha256=result.wav_sha256,configurationId=result.configuration_id if retained else result.plan.configuration_id,
                      observationRate=rate,scope='equipment graph only; score bindings and unrequested signal traces are not drawn',size=dict(width=options.width,height=options.height),instances=selections,coverage=coverage,
                      typography=dict(family=font.getname()[0],size=self.typography.options.size,fontSha256=self.typography.identity,qualification='configured-font environment; not portable-font conformance'),
                      layoutContracts=[dict(path=list(path),layouts=[dict(family=l.family.value,minimum=dict(width=l.minimum.width,height=l.minimum.height),requiredData=list(l.data)) for l in contract.layouts]) for path,contract in contracts.items()],
                      occurrences=[dict(id=c.id,path=list(c.path),family=c.family.value,face='inner' if c.inner else 'outer',
                                        bounds=dict(x=c.x,y=c.y,width=c.width,height=c.height),
                                        observation=dict(path=list(c.signal.path),port=c.signal.port,start=options.start_frame,stop=options.stop_frame,rate=rate,method=c.plot_kind.value if c.plot_kind else 'linear RMS and absolute peak') if c.signal else None,
                                        ports=[dict(id=p.id,kind=p.kind.value,direction=p.direction.value,anchor=list(c.anchor(p.id))) for p,inc in c.ports()],
                                        omittedPorts=[dict(id=p.id,kind=p.kind.value,direction=p.direction.value) for p in c.component.ports if c.selected_ports is not None and p.id not in c.selected_ports],
                                        settings=[dict(id=e.id,value=e.value,control=e.numeric.control.value if e.numeric else 'text',unit=e.numeric.unit if e.numeric else '') for e in (c.controls if c.family is F.FACE else (c.setting,) if c.setting else ())]) for c in cards],
                      edges=[dict(source=e.source,sourcePort=e.source_port,target=e.target,targetPort=e.target_port,sourcePath=list(by_id[e.source].path),targetPath=list(by_id[e.target].path),scope=list(e.scope),style=e.style.value,label=e.label) for e in edges])
        visible={(e.scope,by_id[e.source].path,e.source_port,by_id[e.target].path,e.target_port) for e in edges}
        topology=[]
        for scope,(node,_) in inventory.items():
            for link in node.connections:
                a,b=link.source,link.target
                source=(*scope,a.child) if a.child is not None else scope
                target=(*scope,b.child) if b.child is not None else scope
                key=(scope,source,a.port,target,b.port)
                state='shown' if key in visible else 'abstracted' if any(scope[:len(r.path)]==r.path for r in requests) else 'intentionally omitted'
                topology.append(dict(scope=list(scope),source=list(source),sourcePort=a.port,target=list(target),targetPort=b.port,state=state))
        for link in studio.routing:
            key=((),(link.source.device,),link.source.port,(link.target.device,),link.target.port)
            topology.append(dict(scope=[],source=[link.source.device],sourcePort=link.source.port,target=[link.target.device],targetPort=link.target.port,
                                 state='shown' if key in visible else 'intentionally omitted'))
        metadata['topologyCoverage']=topology
        if retained:metadata['retainedObservationProvenance']=canonical(result.provenance)
        metadata['viewId']=identity(metadata)
        svg=self._paint(cards,edges,options,metadata)
        return RenderedEquipmentView(svg,json.dumps(metadata,sort_keys=True,allow_nan=False))

    def _clock(self,result):
        from .observation_views import RetainedEquipmentView
        if isinstance(result,RetainedEquipmentView):return result.rate
        import io,wave
        source=str(result.wav_path) if hasattr(result,'wav_path') else io.BytesIO(result.wav)
        with wave.open(source,'rb') as stream:
            rate=stream.getframerate()
        require(rate in (24000,48000),'Unsupported observation clock')
        return rate

    def _graph(self,request,component,device,result,options):
        if not component.children:
            require(not request.graph_layout.overrides,'Atomic graph has no descendants to override')
            return [self._card(request.id,request.path,component,device,F.GRAPH,result,request,options)],[]
        descendants={path for path,node in component.walk(request.path[:-1]) if path!=request.path}
        overrides={d.path:d for d in request.graph_layout.overrides}
        require(set(overrides)<=descendants,'Unknown graph descendant override')
        cards=[];edges=[]
        def visit(node,path):
            require(len(cards)<options.max_instances,'Expanded graph instance limit exceeded')
            inner_id=request.id+'-inner-'+str(len(cards))
            boundary=replace(request,path=path,family=request.graph_layout.boundary,setting=None,signal=None,plot=None,graph_layout=None)
            cards.append(self._card(inner_id,path,node,device,boundary.family,result,boundary,options,inner=True))
            child_ids={}
            for child in node.children:
                require(len(cards)<options.max_instances,'Expanded graph instance limit exceeded')
                id=request.id+'-node-'+str(len(cards));child_ids[child.id]=id
                child_path=(*path,child.id);detail=overrides.get(child_path,ComponentDetail(child_path,request.graph_layout.descendants))
                child_request=replace(request,path=child_path,family=detail.family,setting=detail.setting,signal=detail.signal,plot=detail.plot,graph_layout=None)
                cards.append(self._card(id,child_path,child,device,detail.family,result,child_request,options))
            for connection in node.connections:
                require(len(edges)<options.max_edges,'Expanded graph edge limit exceeded')
                a,b=connection.source,connection.target
                endpoint=node if a.child is None else next(c for c in node.children if c.id==a.child)
                from .component_model import PortKind
                style=ConnectionStyle.MUSIC if endpoint.port(a.port).kind in (PortKind.MUSICAL,PortKind.PERFORMANCE) else ConnectionStyle.ELECTRICAL
                edges.append(_Edge(inner_id if a.child is None else child_ids[a.child],a.port,
                                   inner_id if b.child is None else child_ids[b.child],b.port,style,endpoint.port(a.port).kind.value,path))
            for child in node.children:
                if child.children:visit(child,(*path,child.id))
        visit(component,request.path)
        require(len(cards)<=options.max_instances and len(edges)<=options.max_edges,'Expanded graph instance/edge limit exceeded')
        return cards,edges

    def _signal_plot(self,c,bottom,txt,options,rate):
        """Display bounded interval extrema/power, retaining explicit axes/units."""
        x=c.x+96;y=bottom+len(c.lines)*26+18;width=c.width-126;height=140
        out=[]
        if c.plot[0]=='waveform':
            values=c.plot[1];peak=max((abs(v) for pair in values for v in pair),default=0);scale=max(peak,1e-12)
            edges=tuple(frame/rate*1000 for frame in c.plot[2])
            artwork=self.artwork.waveform((x,y,width,height),edges,values,(-scale,scale))
            out.extend((txt(c.x+8,y+14,f'{peak:.2g}'),txt(c.x+8,y+height,f'{-peak:.2g}'),txt(x,y+height+24,f'{options.start_frame/rate*1000:.3g}'),txt(x+width-60,y+height+24,f'{options.stop_frame/rate*1000:.3g} ms')))
        else:
            values=np.array(c.plot[1]);db=10*np.log10(np.maximum(values,1e-120));ceiling=max(0,float(np.max(db)));floor=ceiling-120
            groups=np.array_split(np.arange(len(db)),min(256,len(db)))
            magnitudes=tuple(max(floor,float(np.max(db[g]))) for g in groups)
            # Use actual FFT-bin centres, including unequal final aggregation bins.
            n=options.stop_frame-options.start_frame
            positions=tuple(float(np.mean(g))*rate/n for g in groups)
            artwork=self.artwork.spectrum((x,y,width,height),positions,magnitudes,(0,rate/2),(floor,ceiling))
            out.extend((txt(c.x+8,y+14,f'{ceiling:g}'),txt(c.x+8,y+height,f'{floor:g}'),txt(x,y+height+24,'0'),txt(x+width-95,y+height+24,f'{rate/2:g} Hz')))
        return [artwork,*out]

    def _size(self,cards,edges):
        gutter=40+len(edges)*10
        width=max(max(c.width for c in cards)+2*gutter,self.typography.width('RETAINED EQUIPMENT / READ-ONLY')+48,self.typography.width('Read-only / coverage in metadata')+48)
        height=80+sum(c.height+40 for c in cards)+len(edges)*28+70
        return ViewSize(width,height)

    def _place(self,cards,edges):
        gutter=40+len(edges)*10;y=80
        for card in cards:
            incoming=sum(e.target==card.id for e in edges)
            y+=incoming*28;card.x=gutter;card.y=y;y+=card.height+40

    def _paint(self,cards,edges,options,metadata):
        font=self.typography.load();family=escape(font.getname()[0],quote=True);size=self.typography.options.size
        out=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{options.width}" height="{options.height}" viewBox="0 0 {options.width} {options.height}">',
             '<metadata>'+escape(json.dumps(metadata,sort_keys=True))+'</metadata>',self.symbols.definitions(),
             f'<g font-family="{family}" font-size="{size}" stroke="black" stroke-width="1.8" fill="none">',
             f'<rect width="{options.width}" height="{options.height}" fill="white" stroke="none"/>']
        def txt(x,y,text):return f'<text x="{x}" y="{y}" fill="black" stroke="none">{escape(str(text))}</text>'
        out.append(txt(24,28,'RETAINED EQUIPMENT / READ-ONLY'))
        out.append(txt(24,52,'Audio '+metadata['renderId'][:12]))
        for c in cards:
            out.append(f'<g id="instance-{escape(c.id,quote=True)}"><rect x="{c.x}" y="{c.y}" width="{c.width}" height="{c.height}" rx="{10 if c.family in (F.MINIMAL,F.FACE) else 0}"/>')
            out.append(txt(c.x+16,c.y+25,c.component.label));out.append(txt(c.x+16,c.y+48,'/'.join(c.path)+(' / inner boundary' if c.inner else '')))
            for p,incoming in c.ports():
                x,y=c.anchor(p.id);label=p.id+' / '+p.kind.value
                out.append(f'<circle cx="{x}" cy="{y}" r="3" fill="white"/>')
                out.append(txt(x+8 if incoming else x-self.typography.width(label)-8,y-6,label))
            bottom=c.y+max(170,110+max(sum(inc for _,inc in c.ports()),sum(not inc for _,inc in c.ports()))*24)
            if c.family in (F.SCHEMATIC,F.MINIMAL,F.FACE):
                if c.symbol:out.append(f'<use href="#{c.symbol}" x="{c.x+c.width/2-32}" y="{c.y+66}" width="64" height="64"/>')
                else:out.append(txt(c.x+16,bottom-8,'Generic functional block'))
            for i,line in enumerate(c.lines):out.append(txt(c.x+16,bottom+20+i*26,line))
            if c.family is F.NUMERIC and c.setting:out.append(self._digits(c.x+18,bottom+len(c.lines)*26+10,c.setting.numeric.text))
            if c.family is F.METER:
                rms,peak=c.reading;y=bottom+len(c.lines)*26+12
                # Fixed dBFS scale, overflow explicit; never modify numerical readings.
                value=max(0,min(1,(20*math.log10(max(rms,1e-12))+60)/60))
                out.append(self.artwork.meter((c.x+16,y,c.width-32,20),value))
                out.append(txt(c.x+16,y+42,'-60 dBFS ... 0 dBFS'+(' / OVER' if peak>1 else '')))
            if c.family is F.PLOT and c.plot[0]!='polar':
                out.extend(self._signal_plot(c,bottom,txt,options,metadata['observationRate']))
            if c.family is F.PLOT and c.plot[0]=='polar':
                cx=c.x+c.width/2;cy=bottom+len(c.lines)*26+115;r=90
                out.append(f'<circle cx="{cx}" cy="{cy}" r="{r}" stroke-dasharray="2 7"/>')
                out.append(txt(cx-25,cy-r-8,'0 deg'))
                for negative in (False,True):
                    segments=[];active=[]
                    for angle in range(-180,181,2):
                        v=c.device.pattern.response(angle)
                        if (v<0)==negative:
                            theta=math.radians(angle);active.append((cx+abs(v)*r*math.sin(theta),cy-abs(v)*r*math.cos(theta)))
                        elif active:segments.append(active);active=[]
                    if active:segments.append(active)
                    for points in segments:
                        out.append('<polyline points="'+' '.join(f'{x:.3f},{y:.3f}' for x,y in points)+'"'+(' stroke-dasharray="8 4"' if negative else '')+'/>')
            if c.family is F.FACE:
                for i,element in enumerate(c.controls):
                    if element.numeric is None or element.numeric.control is NumericControlKind.READOUT:continue
                    y=bottom+20+i*26;cx=c.x+c.width-20;cy=y-5
                    out.append(f'<g data-control="{element.numeric.control.value}" data-setting="{escape(element.id,quote=True)}">')
                    if element.numeric.control is NumericControlKind.SLIDER:
                        value=element.numeric.position
                        out.append(f'<path d="M{cx} {cy-10} V{cy+10}"/><path d="M{cx-6} {cy+10-20*value} H{cx+6}" stroke-width="4"/>')
                    elif element.numeric.control is NumericControlKind.KNOB:
                        angle=math.radians(-225+270*element.numeric.position)
                        out.append(f'<circle cx="{cx}" cy="{cy}" r="8"/><path d="M{cx} {cy} L{cx+6*math.cos(angle)} {cy+6*math.sin(angle)}"/>')
                    out.append('</g>')
            out.append('</g>')
        out.extend(self._wires(cards,edges,txt))
        out.append(txt(24,options.height-20,'Read-only / coverage in metadata'))
        out.append('</g></svg>');return ''.join(out)

    def _digits(self,x,y,text):
        from .equipment_skins import SEGMENTS
        require(all(c in SEGMENTS or c=='.' for c in text),'Setting cannot use seven-segment notation')
        parts=[]
        for char in text:
            if char=='.':parts.append(f'<circle cx="{x}" cy="{y+36}" r="2" fill="black"/>');x+=10;continue
            segments={'a':(x,y,x+18,y),'b':(x+18,y,x+18,y+18),'c':(x+18,y+18,x+18,y+36),
                      'd':(x,y+36,x+18,y+36),'e':(x,y+18,x,y+36),'f':(x,y,x,y+18),'g':(x,y+18,x+18,y+18)}
            for key,(a,b,c,d) in segments.items():
                if key in SEGMENTS[char]:parts.append(f'<path d="M{a} {b} L{c} {d}" stroke-width="3"/>')
            x+=28
        return ''.join(parts)

    def _wires(self,cards,edges,txt):
        by_id={c.id:c for c in cards};segments=[];out=[];targets={};fanout={};fanin={}
        right=max(c.x+c.width for c in cards)
        for i,e in enumerate(edges):
            a,b=by_id[e.source],by_id[e.target];sx,sy=a.anchor(e.source_port);tx,ty=b.anchor(e.target_port)
            targets[b.id]=targets.get(b.id,0)+1
            lane_y=b.y-28*targets[b.id];rx=right+20+i*10;lx=b.x-20-i*10
            # Sources always leave their scoped right face, targets enter left.
            require(sx==a.x+a.width and tx==b.x,'Invalid scoped route anchor direction')
            points=((sx,sy),(rx,sy),(rx,lane_y),(lx,lane_y),(lx,ty),(tx,ty))
            for p,q in zip(points,points[1:]):segments.append((p,q,e))
            dash=f' stroke-dasharray="{e.style.dash}"' if e.style.dash else ''
            out.append('<polyline data-route="actual" points="'+' '.join(f'{x},{y}' for x,y in points)+'"'+dash+' marker-end="url(#arrow)"/>')
            # Text stays in its own target-row lane, outside all card contents.
            out.append(txt(b.x,lane_y-3,e.label))
            fanout[(e.source,e.source_port)]=fanout.get((e.source,e.source_port),0)+1
            fanin[(e.target,e.target_port)]=fanin.get((e.target,e.target_port),0)+1
        # A perpendicular visual intersection is not a semantic junction. Draw a
        # white gap in the vertical route with the horizontal route continuing.
        seen=set()
        for p,q,e in segments:
            if p[1]!=q[1]:continue
            for a,b,f in segments:
                if a[0]!=b[0] or e==f:continue
                x,y=a[0],p[1]
                if min(p[0],q[0])<x<max(p[0],q[0]) and min(a[1],b[1])<y<max(a[1],b[1]) and (x,y) not in seen:
                    seen.add((x,y));out.append(f'<path data-crossing="unconnected" d="M{x} {y-4} V{y+4}" stroke="white" stroke-width="5"/>')
                    out.append(f'<path d="M{x-4} {y} H{x+4}"/>')
        for (id,port),count in fanout.items():
            if count>1:
                x,y=by_id[id].anchor(port);out.append(f'<circle cx="{x}" cy="{y}" r="4" fill="black"/>')
                for i,e in enumerate(edges):
                    if (e.source,e.source_port)==(id,port):
                        out.append(f'<circle cx="{right+20+i*10}" cy="{y}" r="3" fill="black"/>')
        for (id,port),count in fanin.items():
            if count>1:
                x,y=by_id[id].anchor(port);out.append(f'<circle cx="{x}" cy="{y}" r="4" fill="black"/>')
                for i,e in enumerate(edges):
                    if (e.target,e.target_port)==(id,port):
                        out.append(f'<circle cx="{by_id[id].x-20-i*10}" cy="{y}" r="3" fill="black"/>')
        return out


class EquipmentViewConfig(Config):
    def get_symbols_class(self):return SharedSchematicSymbols
    def get_chart_artwork_class(self):return EquipmentChartArtwork
    def get_chart_config_class(self):
        # ChartConfig.get_skin_pack() supplies SVG Skin Pack v1 for chrome;
        # EquipmentChartArtwork forwards figures.skin_pack into LayoutContext.
        from unchartable import ChartConfig
        return ChartConfig
    def get_chart_renderer(self):
        from pyiv import get_injector
        from unchartable.renderers.base import Renderer
        return get_injector(self.get_chart_config_class()).inject(Renderer)
    def get_chart_figures(self):
        from pyiv import get_injector
        from unchartable import FigureService, SkinPack
        injector = get_injector(self.get_chart_config_class())
        # Do not let FigureService optional injection swallow pack load errors.
        injector.inject(SkinPack)
        return injector.inject(FigureService)
    def get_typography_class(self):return ViewTypography
    def get_typography_options(self):return ViewTypographyOptions()
    def get_renderer_class(self):return EquipmentViewRenderer
    def get_layouts_class(self):return ComponentRepresentationLayouts
    def configure(self):
        super().configure()
        from unchartable import SchematicSymbols as SharedGlyphs
        from unchartable.renderers.base import Renderer
        from unchartable import FigureService
        self.register(FigureService,self.get_chart_figures,singleton=True)
        self.register(Renderer,self.get_chart_renderer,singleton=True)
        self.register(SharedGlyphs,SharedGlyphs,singleton=True)
        self.register(EquipmentChartArtwork,self.get_chart_artwork_class(),singleton=True)
        self.register_instance(ViewTypographyOptions,self.get_typography_options())
        self.register(SchematicSymbols,self.get_symbols_class(),singleton=True)
        self.register(ViewTypography,self.get_typography_class(),singleton=True)
        self.register(ComponentRepresentationLayouts,self.get_layouts_class(),singleton=True)
        self.register(EquipmentViewRenderer,self.get_renderer_class(),singleton=True)
