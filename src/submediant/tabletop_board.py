"""Skin-owned hardware modules composited in their compiled tabletop poses."""
from types import MappingProxyType
import numpy as np

from .signal_spool import validate_signal
from .component_model import RATE,require,StereoLevelDisplay,DisplayKind
from .panel_visibility import VisibilityPlan
from .equipment_skins import EquipmentSkinFactory
from .rig_geometry import CaseLayers
from .tabletop_layout import title_lines,validate_poses,validate_cable
from .performance_layout import port_point,ConnectionEnd


class TabletopBoard:
    def __init__(self,result,title,studio,cover,skin,skins):
        from PIL import Image
        self.result=result;self.skin=skin
        self.notes={d.definition.id:d.notes for d in result.plan.devices}
        self.studio_skin=skins.bind(skin)
        self.device_skins=MappingProxyType({d.id:skins.bind(d.resolved_skin(skin)) for d in studio.devices})
        require(result.layout.visibility==VisibilityPlan.derive(tuple(d.component for d in studio.devices)),'Board visibility differs from declared policy')
        result.layout.validate_coverage(result.plan.display_ids);validate_poses(result.layout)
        for p in result.layout.placements:
            bound=self.skin_for(p.id.path);w,h=bound.renderer.hardware_minimum_size(p.element)
            require(p.hardware and p.box.width>=w and p.box.height>=h,'Selected skin cannot fit hardware widget')
            if p.element.signal:
                for ref in p.element.signal_refs:
                    require(ref in result.signals,'Missing actual hardware signal')
                    validate_signal(result.signals[ref])
                require(len({len(result.signals[ref]) for ref in p.element.signal_refs})==1,'Stereo observations have different extents')
        self.boxes={p.key:p.box for p in result.layout.poses};self.angles={p.key:p.angle for p in result.layout.poses}
        self.base=Image.new('RGB',(result.layout.width,result.layout.height))
        renderer,theme=self.studio_skin.renderer,self.studio_skin.definition
        renderer.background(self.base,theme);renderer.text(self.base,theme,(20,15),title,18,True)
        caption=' / dotted: acoustic paths' if len(getattr(studio,'master_ports',()))>1 else ''
        renderer.text(self.base,theme,(20,44),'SUBMEDIANT / '+studio.id+' / audio patch / blue: musical events'+caption,11)
        renderer.cover(self.base,theme,cover,title)
        layers=self.layers(self.base)
        for key in self.boxes: self.skin_for((key,)).renderer.hardware_shadow(layers,key)
        for part in result.layout.parts: renderer.part(self.base,theme,part)
        self.plugs=[]
        for index,c in enumerate(result.layout.connections):
            if c.scope: continue
            validate_cable(result.layout,c)
            bound=self.connection_skin(c);bound.renderer.hardware_cable(self.base,bound.definition,c,index)
            self.plugs.extend((bound,result.layout.connection_port(c,end),c.kind) for end in ConnectionEnd)
        self.templates={}
        for key in self.boxes:
            layer,_=layers.begin(key);bound=self.skin_for((key,));r,t=bound.renderer,bound.definition
            root=next(g for g in result.layout.groups if g.path==(key,));r.paint_group(layer,t,root)
            for g in (g for g in result.layout.groups if g.path[0]==key):
                if len(g.path)>1: r.hardware_group(layer,t,g)
                r.compartment(layer,t,g)
                if g.summary:r.paint_flow(layer,t,g.summary.flow,{})
                for index,line in enumerate(title_lines(g.title,g.box.width)):
                    r.text(layer,t,(g.box.x+12,g.box.y+7+index*12),line,10,True)
                if len(g.path)==1:
                    for socket in result.layout.patch_sockets:
                        if not socket.endpoint.is_part and socket.endpoint.path==g.path:
                            port=next(p for p in g.ports if p.id==socket.endpoint.port)
                            r.port(layer,t,socket.point,port.kind)
                else:
                    for port in g.ports:r.port(layer,t,port_point(g,port.id),port.kind)
            for index,c in enumerate(result.layout.connections):
                if c.scope and c.scope[0]==key:
                    r.connection(layer,t,c,index)
                    for point,direction in result.layout.divider_crossings(c):
                        r.flow_marker(layer,t,point,direction,r.connection_color(t,c,index))
            for p in (p for p in result.layout.placements if p.id.path[0]==key): r.hardware_element(layer,t,p)
            extent=layers.extent(key);self.templates[key]=(extent,layer.crop(extent))
            layers.end(key)
        legend_x=result.layout.width-390;y=590
        renderer.text(self.base,theme,(legend_x,y),'PATCH ROUTING',12,True)
        renderer.text(self.base,theme,(legend_x,y-22),f'Cable scale: {result.layout.cable_policy.pixels_per_metre:g} px/m (illustrative)',9)
        for index,c in enumerate(c for c in result.layout.connections if not c.scope):
            bound=self.connection_skin(c)
            label='.'.join((*c.source.path,c.source.port))+' -> '+'.'.join((*c.target.path,c.target.port))+f' x{c.gain.text}'+(f' / {c.cable_metres:g} m' if c.cable_metres else '')
            from .recording_model import acoustic_label
            caption=acoustic_label(studio,c)
            if caption:label+=' / '+caption
            spacing=48 if len(getattr(studio,'master_ports',()))>1 else 28
            renderer.legend(self.base,theme,(legend_x,y+28+index*spacing),label,bound.renderer.connection_color(bound.definition,c,index))

    def skin_for(self,path): return self.device_skins[path[0]]
    def connection_skin(self,c): return self.skin_for(c.scope or (c.target.path if c.source.is_part else c.source.path))
    def layers(self,image):
        layers=CaseLayers(image,self.boxes,True);layers.angles=self.angles
        return layers

    def frame(self,index,fps):
        image=self.base.copy();layers=self.layers(image)
        left=index*RATE//fps;right=min(self.result.frames,(index+1)*RATE//fps)
        for key,(extent,template) in self.templates.items():
            layer,_=layers.begin(key);layer.paste(template,extent[:2])
            bound=self.skin_for((key,));r,t=bound.renderer,bound.definition
            for p in self.result.layout.placements:
                if p.id.path[0]==key and p.element.kind is DisplayKind.PIANO_KEYS:
                    r.piano_keys(layer,t,p,self.notes[key],left,right)
            for number,p in enumerate(p for p in self.result.layout.placements if p.id.path[0]==key and p.element.signal):
                if isinstance(p.element,StereoLevelDisplay):
                    r.stereo_levels(layer,t,p,*(self.result.signals[ref][left:right] for ref in p.element.signal_refs))
                else:r.hardware_signal(layer,t,p,self.result.signals[p.element.signal][left:right],number)
            layers.end(key)
        for bound,port,kind in self.plugs: bound.renderer.hardware_plug(image,bound.definition,port,kind)
        self.studio_skin.renderer.text(image,self.studio_skin.definition,(20,image.height-30),f'{left/RATE:.2f} / {self.result.frames/RATE:.2f} s',12)
        return image


class TabletopBoardFactory:
    def __init__(self,skins: EquipmentSkinFactory): self.skins=skins
    def create(self,result,title,studio,cover,skin): return TabletopBoard(result,title,studio,cover,skin,self.skins)
