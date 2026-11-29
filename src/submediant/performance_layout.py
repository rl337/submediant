"""Compound component panels and exact, scoped signal-flow connections."""
from dataclasses import dataclass,replace
import textwrap
from enum import Enum
from .equipment_skins import EquipmentSkinFactory
from .tabletop_cable_lengths import CablePolicy
from .skin_model import ATOMCORE
from .equipment_parameters import ROUTE_GAIN
from .ranged_values import RangedNumber
from .text_flow import TextFlowBlock,FlowToken,TextRole,text_level,flow_tokens,wrap_tokens
from .panel_visibility import VisibilityPlan,HiddenSummary
from .panel_arrangement import component_arrangement,DisplayItem,ChildPanelItem
from .rig_geometry import ModulePose
from .component_model import (DisplayElement,Presentation,ChildLayout,Port,PortKind,Direction,child_presentation,require,integer,identifier,typed_tuple,number,text,identity)


@dataclass(frozen=True)
class DisplayId:
    path: tuple[str,...]
    element: str
    def __post_init__(self):
        require(isinstance(self.path,(tuple,list)) and 0<len(self.path)<=8,'Invalid display instance path')
        object.__setattr__(self,'path',tuple(identifier(p) for p in self.path));identifier(self.element)


@dataclass(frozen=True)
class Rect:
    x: int
    y: int
    width: int
    height: int
    def __post_init__(self):
        for name in ('x','y'): integer(getattr(self,name),0,3840,'layout '+name)
        for name in ('width','height'): integer(getattr(self,name),1,3840,'layout '+name)
    @property
    def right(self): return self.x+self.width
    @property
    def bottom(self): return self.y+self.height
    def contains(self,other): return self.x<=other.x and self.y<=other.y and other.right<=self.right and other.bottom<=self.bottom
    def overlaps(self,other): return not (self.right<=other.x or other.right<=self.x or self.bottom<=other.y or other.bottom<=self.y)


@dataclass(frozen=True)
class DisplayPlacement:
    id: DisplayId
    panel_title: str
    element: DisplayElement
    box: Rect
    presentation: Presentation=Presentation.STANDARD
    text_flow: tuple[str,...] | None=None
    fragments: tuple[Rect,...]=()
    hardware: bool=False
    def __post_init__(self):
        require(type(self.hardware) is bool,'Invalid hardware widget mode')
        require(isinstance(self.presentation,Presentation),'Expected typed display presentation')
        require(isinstance(self.id,DisplayId) and isinstance(self.element,DisplayElement) and isinstance(self.box,Rect),'Expected typed display placement')


@dataclass(frozen=True)
class GroupSummary:
    record: HiddenSummary
    flow: TextFlowBlock
    def __post_init__(self):
        require(isinstance(self.record,HiddenSummary) and isinstance(self.flow,TextFlowBlock),'Expected typed group summary')
        require(self.flow.path==self.record.path,'Hidden summary changed owner')
        require(self.flow.tokens==summary_tokens(self.record),'Hidden summary changed wording or counts')


def summary_tokens(summary):
    return tuple(FlowToken(summary.path,word,TextRole.SUMMARY,summary=summary) for word in summary.label.split())


@dataclass(frozen=True)
class ComponentGroup:
    path: tuple[str,...]
    title: str
    box: Rect
    ports: tuple[Port,...]
    child_top: int
    child_bottom: int
    header_height: int=40
    presentation: Presentation=Presentation.STANDARD
    enclosure: Rect | None=None
    dividers: tuple[tuple[tuple[int,int],tuple[int,int]],...]=()
    text_flow: tuple[str,...] | None=None
    hardware: bool=False
    summary: GroupSummary | None=None
    def __post_init__(self):
        require(self.summary is None or isinstance(self.summary,GroupSummary),"Expected typed group summary")
        require(self.summary is None or self.text_flow is None,'Hidden summary cannot be duplicated in text flow')
        object.__setattr__(self,'path',tuple(identifier(p) for p in self.path))
        typed_tuple(self,'ports',Port)
        require(isinstance(self.box,Rect),'Expected component group rectangle')
        require(type(self.hardware) is bool,'Invalid hardware group mode')
        text(self.title);integer(self.header_height,24,3840,'component heading height')


@dataclass(frozen=True)
class DiagramEndpoint:
    path: tuple[str,...]
    port: str
    is_part: bool=False
    def __post_init__(self):
        object.__setattr__(self,'path',tuple(identifier(v) for v in self.path));identifier(self.port)
        require(0<len(self.path)<=8 and type(self.is_part) is bool,'Invalid diagram endpoint')


@dataclass(frozen=True)
class DiagramConnection:
    scope: tuple[str,...]
    source: DiagramEndpoint
    target: DiagramEndpoint
    kind: PortKind
    gain: RangedNumber
    points: tuple[tuple[float,float],...]
    text_flow: tuple[str,...] | None=None
    physical_path: tuple[tuple[float,float],...]=()
    cable_metres: float | None=None
    coil_turns: int=0
    cable_color: str | None=None
    terminal_paths: tuple=()
    def __post_init__(self):
        require(isinstance(self.scope,(tuple,list)) and len(self.scope)<=8,'Invalid connection scope')
        object.__setattr__(self,'scope',tuple(identifier(p) for p in self.scope))
        require(isinstance(self.source,DiagramEndpoint) and isinstance(self.target,DiagramEndpoint) and isinstance(self.kind,PortKind),'Expected typed diagram connection')
        object.__setattr__(self,'gain',ROUTE_GAIN.from_dsp(self.gain))
        require(isinstance(self.points,(tuple,list)) and (not self.points if self.text_flow else 2<=len(self.points)<=64),'Invalid connection polyline')
        points=[]
        for point in self.points:
            require(isinstance(point,(tuple,list)) and len(point)==2,'Invalid connection point')
            points.append(tuple(number(v,0,3840,'connection coordinate') for v in point))
        object.__setattr__(self,'points',tuple(points))
        if self.cable_metres is not None:number(self.cable_metres,.1,1000,'cable metres')
        integer(self.coil_turns,0,16,'coil turns')
        require(isinstance(self.terminal_paths,tuple) and len(self.terminal_paths) in (0,2),'Invalid fixed cable terminals')
        for terminal in self.terminal_paths:
            require(isinstance(terminal,tuple) and 2<=len(terminal)<=256,'Invalid fixed terminal geometry')
            for point in terminal:
                require(isinstance(point,tuple) and len(point)==2,'Invalid terminal point')
                for v in point:number(v,0,3840,'terminal coordinate')
        if self.cable_color is not None:
            import re
            require(isinstance(self.cable_color,str) and re.fullmatch(r'#[0-9a-fA-F]{6}',self.cable_color),'Invalid cable jacket color')
        require(isinstance(self.physical_path,tuple) and len(self.physical_path)<=20000,'Invalid physical cable')
        for point in self.physical_path:
            require(isinstance(point,tuple) and len(point)==2,'Invalid cable point')
            for value in point: number(value,0,3840,'physical cable coordinate')
    @property
    def id(self): return self.scope,self.source,self.target,self.kind


class ConnectionEnd(Enum):
    SOURCE='source'
    TARGET='target'


@dataclass(frozen=True)
class PatchSocket:
    """A visible terminal; logical DSP endpoints and connection IDs stay intact."""
    connection_id: tuple | None
    end: ConnectionEnd
    endpoint: DiagramEndpoint
    point: tuple[float,float]
    side: str
    def __post_init__(self):
        require(self.connection_id is None or isinstance(self.connection_id,tuple) and len(self.connection_id)==4,'Invalid patch connection identity')
        require(isinstance(self.end,ConnectionEnd) and isinstance(self.endpoint,DiagramEndpoint),'Invalid patch terminal')
        require(isinstance(self.point,(tuple,list)) and self.side in ('left','right') and len(self.point)==2,'Invalid patch socket geometry')
        object.__setattr__(self,'point',tuple(self.point))
        for v in self.point:number(v,0,3840,'patch socket coordinate')


@dataclass(frozen=True)
class PartBox:
    part: str
    label: str
    box: Rect


def connection_contracts(studio,binding=None):
    records=[]
    from .recording_model import AcousticConnection
    for c in getattr(studio,'routing',getattr(studio,'connections',())):
        kind=PortKind.ACOUSTIC if isinstance(c,AcousticConnection) else PortKind.AUDIO
        records.append(((),DiagramEndpoint((c.source.device,),c.source.port),DiagramEndpoint((c.target.device,),c.target.port),kind,c.gain))
    for device in studio.devices:
        for path,component in device.component.walk():
            for c in component.connections:
                source=path if c.source.child is None else (*path,c.source.child)
                target=path if c.target.child is None else (*path,c.target.child)
                owner=component if c.source.child is None else next(ch for ch in component.children if ch.id==c.source.child)
                records.append((path,DiagramEndpoint(source,c.source.port),DiagramEndpoint(target,c.target.port),owner.port(c.source.port).kind,ROUTE_GAIN.bind(1)))
    if binding is not None:
        for a in binding.assignments:
            records.append(((),DiagramEndpoint((a.part,),'notes',True),DiagramEndpoint((a.device,),'notes'),PortKind.MUSICAL,ROUTE_GAIN.bind(1)))
    return records


def required_connection_ids(studio,binding=None): return {r[:4] for r in connection_contracts(studio,binding)}


def crosses_interior(a,b,box):
    start,end=0.,1.
    for first,last,low,high in ((a[0],b[0],box.x+1,box.right-1),(a[1],b[1],box.y+1,box.bottom-1)):
        delta=last-first
        if delta==0:
            if not low<first<high: return False
        else:
            x,y=(low-first)/delta,(high-first)/delta
            start=max(start,min(x,y));end=min(end,max(x,y))
            if start>=end: return False
    return start<end


def port_point(group,port):
    selected=next((p for p in group.ports if p.id==port),None)
    require(selected is not None,'Unknown diagram port')
    peers=[p for p in group.ports if p.direction is selected.direction]
    index=peers.index(selected)
    if group.hardware:
        return (group.box.x if selected.direction is Direction.INPUT else group.box.right,group.box.y+(group.box.height//2 if len(peers)==1 else 32+index*(group.box.height-64)//max(1,len(peers)-1)))
    return (group.box.x if selected.direction is Direction.INPUT else group.box.right,group.box.y+28+index*18)


@dataclass(frozen=True)
class PanelLayout:
    width: int
    height: int
    placements: tuple[DisplayPlacement,...]
    groups: tuple[ComponentGroup,...]=()
    connections: tuple[DiagramConnection,...]=()
    parts: tuple[PartBox,...]=()
    text_flows: tuple[TextFlowBlock,...]=()
    visibility: VisibilityPlan=VisibilityPlan()
    poses: tuple[ModulePose,...]=()
    patch_sockets: tuple[PatchSocket,...]=()
    cable_policy: CablePolicy=CablePolicy()
    def __post_init__(self):
        integer(self.width,2,3840,'canvas width');integer(self.height,2,3840,'canvas height')
        require(self.width%2==self.height%2==0,'Video canvas must have even dimensions')
        typed_tuple(self,'placements',DisplayPlacement);typed_tuple(self,'groups',ComponentGroup)
        typed_tuple(self,'connections',DiagramConnection);typed_tuple(self,'parts',PartBox)
        typed_tuple(self,'text_flows',TextFlowBlock);typed_tuple(self,'poses',ModulePose);typed_tuple(self,'patch_sockets',PatchSocket)
        require(len({p.key for p in self.poses})==len(self.poses),'Duplicate module pose')
        require(all(p.hardware==bool(self.poses) for p in self.placements) and all(g.hardware==bool(self.poses) for g in self.groups),'Hardware mode differs from layout')
        require(len({f.path for f in self.text_flows})==len(self.text_flows),'Duplicate text flow block')
        require(isinstance(self.visibility,VisibilityPlan),'Expected typed visibility plan')
        require(isinstance(self.cable_policy,CablePolicy),'Expected typed cable policy')
        require(0<len(self.placements)<=256,'Panel display limit exceeded')
        require(len(self.placements)+len(self.visibility.field_keys)<=4096,'Declared panel metadata limit exceeded')
        require(len(set(self.element_ids))==len(self.placements),'Duplicate display placement')
        require(len({g.path for g in self.groups})==len(self.groups),'Duplicate component group')
        canvas=Rect(0,0,self.width,self.height);groups={g.path:g for g in self.groups}
        for flow in self.text_flows:
            area=Rect(flow.x,flow.y,flow.width,flow.height)
            require(flow.path in groups and groups[flow.path].text_flow==flow.path,'Missing text flow boundary group')
            require(canvas.contains(area) and groups[flow.path].box.contains(area),'Text flow escaped its group or canvas')
            for word in flow.words:
                require(word.token.path in groups and groups[word.token.path].box.contains(word.box),'Text fragment escaped its component group')
        for i,p in enumerate(self.placements):
            require(canvas.contains(p.box),'Display outside canvas')
            if groups:
                require(p.id.path in groups and groups[p.id.path].box.contains(p.box),'Display outside its component group')
                owner=groups[p.id.path]
                require(p.text_flow or p.box.y>=owner.box.y+(owner.header_height if owner.hardware else max(40,18+14*len(group_title_lines(owner.title,owner.box.width)))),'Display overlaps its component heading')
                for g in self.groups:
                    ancestor=p.id.path[:len(g.path)]==g.path
                    require(ancestor or p.text_flow and p.text_flow==g.text_flow or not p.box.overlaps(g.box),'Display overlaps another component group')
            for other in self.placements[:i]:
                require(not any(a.overlaps(b) for a in (p.fragments or (p.box,)) for b in (other.fragments or (other.box,))),'Overlapping panel displays')
        for g in self.groups:
            require(canvas.contains(g.box),'Component group outside canvas')
            require(isinstance(g.presentation,Presentation),'Expected typed group presentation')
            if g.summary:
                flow=g.summary.flow;area=Rect(flow.x,flow.y,flow.width,flow.height)
                require(g.summary.record.path==g.path and g.box.contains(area),'Hidden summary escaped its owner')
                require(all(not area.overlaps(p.box) for p in self.placements if p.id.path==g.path),'Hidden summary overlaps a control')
                require(g.enclosure is None or not area.overlaps(g.enclosure),'Hidden summary overlaps child enclosure')
            children=[other for other in self.groups if other.path[:-1]==g.path]
            require(g.text_flow or bool(children)==(g.enclosure is not None),'Compound panel needs exactly one child enclosure')
            if g.enclosure:
                require(g.box.contains(g.enclosure) and all(g.enclosure.contains(c.box) for c in children),'Child enclosure does not contain its compartments')
                require(all(not g.enclosure.overlaps(p.box) for p in self.placements if p.id.path==g.path),'Parent controls overlap child enclosure')
                for a,b in g.dividers:
                    require((a[0]==b[0] or a[1]==b[1]) and a!=b,'Divider must be a straight nonempty segment')
                    require(all(g.enclosure.x<=x<=g.enclosure.right and g.enclosure.y<=y<=g.enclosure.bottom for x,y in (a,b)),'Divider outside child enclosure')
                    require(all(not crosses_interior(a,b,c.box) for c in children),'Divider crosses a sub-panel')
            if len(g.path)>1: require(g.path[:-1] in groups and groups[g.path[:-1]].box.contains(g.box),'Component escaped its parent panel')
            for other in self.groups:
                if g.path<other.path and g.path[:-1]==other.path[:-1]: require(g.text_flow and g.text_flow==other.text_flow or not g.box.overlaps(other.box),'Overlapping sibling groups')
        for c in self.connections:
            require(all(0<=x<=self.width and 0<=y<=self.height for x,y in c.points),'Connection outside canvas')
            if c.scope:
                require(c.scope in groups,'Connection refers to hidden or missing scope')
                parent=groups[c.scope].box
                require(all(parent.x<=x<=parent.right and parent.y<=y<=parent.bottom for x,y in c.points),'Internal connection escaped its compound panel')

    @property
    def diagram_identity(self):
        # Orientation is presentation-only in DisplayElement's audio identity.
        return identity((self,tuple((p.id,p.element.orientation) for p in self.placements)))

    @property
    def hardware(self): return bool(self.poses)

    def endpoint_port(self,endpoint):
        if endpoint.is_part:
            part=next(p for p in self.parts if p.part==endpoint.path[0])
            return (part.box.right,part.box.y+28),'right'
        group=next(g for g in self.groups if g.path==endpoint.path)
        port=next(p for p in group.ports if p.id==endpoint.port)
        local=(port_point(group,port.id),'left' if port.direction is Direction.INPUT else 'right')
        if self.poses:
            pose=next(p for p in self.poses if p.key==endpoint.path[0])
            return pose.port(local)
        return local

    def connection_port(self,connection,end):
        require(isinstance(end,ConnectionEnd),'Expected typed connection end')
        endpoint=connection.source if end is ConnectionEnd.SOURCE else connection.target
        if not self.hardware or connection.scope:return self.endpoint_port(endpoint)
        sockets=[s for s in self.patch_sockets if s.connection_id==connection.id and s.end is end]
        require(len(sockets)==1 and sockets[0].endpoint==endpoint,'Missing or ambiguous patch socket')
        socket=sockets[0];local=(socket.point,socket.side)
        if endpoint.is_part:return local
        pose=next(p for p in self.poses if p.key==endpoint.path[0])
        return pose.port(local)

    @property
    def element_ids(self): return tuple(p.id for p in self.placements)
    def validate_coverage(self,declarations):
        hidden={DisplayId(path,id_) for path,id_ in self.visibility.field_keys}
        require(not set(self.element_ids)&hidden and set(self.element_ids)|hidden==set(declarations),'Layout must preserve every declared display or explicit hidden record')
    def validate_connections(self,studio,binding):
        require(self.hardware==(getattr(getattr(studio,'layout_style',None),'value','compound')=='tabletop'),'Layout style differs from studio')
        if self.hardware:
            from .tabletop_layout import validate_poses
            from .tabletop_cable_separation import validate_patch_geometry
            validate_poses(self);validate_patch_geometry(self)
        projection=VisibilityPlan.derive(tuple(d.component for d in studio.devices))
        require(self.visibility==projection,'Layout changed the declared visibility projection')
        suppressed=set()
        for hidden in projection.connections:
            link=hidden.connection;scope=hidden.scope
            source=scope if link.source.child is None else (*scope,link.source.child)
            target=scope if link.target.child is None else (*scope,link.target.child)
            owner=next(c for d in studio.devices for path,c in d.component.walk() if path==source)
            suppressed.add((scope,DiagramEndpoint(source,link.source.port),DiagramEndpoint(target,link.target.port),owner.port(link.source.port).kind))
        expected={r[:4]:r[4] for r in connection_contracts(studio,binding) if r[:4] not in suppressed}
        require(len(self.connections)==len(expected) and {c.id for c in self.connections}==set(expected),'Layout must preserve every real connection exactly once')
        require(all(c.gain==expected[c.id] for c in self.connections),'Diagram connection gain differs from actual routing')
        groups={g.path:g for g in self.groups}
        definitions={path:c for d in studio.devices for path,c in d.component.walk()}
        presentations={}
        def modes(component,path=(),inherited=Presentation.STANDARD):
            path=(*path,component.id);presentations[path]=inherited
            for child in component.children: modes(child,path,child_presentation(component,inherited))
        for device in studio.devices: modes(device.component)
        require(all(p.presentation is presentations[p.id.path] for p in self.placements),'Layout changed a declared presentation')
        require(all(g.presentation is presentations[g.path] for g in self.groups),'Layout changed a declared group presentation')
        require(not set(groups)&projection.component_paths and set(groups)|projection.component_paths==set(definitions),'Layout must preserve every component group or explicit hidden record')
        blocks={f.path:f for f in self.text_flows}
        for flow in self.text_flows:
            require(flow.path in definitions,'Unknown text flow component')
            require(text_level(definitions[flow.path],presentations[flow.path],projection,flow.path) is not None,'Standard controls cannot become text flow')
            require(flow.tokens==flow_tokens(definitions[flow.path],flow.path,presentations[flow.path],projection),'Text flow changed a declared title, field or connection')
            for path,component in definitions.items():
                if path[:len(flow.path)]!=flow.path or projection.is_hidden(path): continue
                require(groups[path].text_flow==flow.path,'Text flow omitted a component')
                require(any(w.token.path==path and w.token.role.value=='title' for w in flow.words),'Text flow omitted a component title')
                if component.panel:
                    for element in component.panel.elements:
                        placement=next(p for p in self.placements if p.id==DisplayId(path,element.id))
                        require(placement.text_flow==flow.path and placement.fragments==flow.regions(path,element),'Text flow omitted or replaced a display fragment')
        for parent in {root.path[:-1] for root in projection.hidden if not root.interface_only}:
            summary=projection.summary(parent)
            flow_count=sum(any(w.token.summary==summary for w in f.words) for f in self.text_flows)
            group_count=int(groups[parent].summary is not None and groups[parent].summary.record==summary)
            require(flow_count+group_count==1,'Hidden details require exactly one visible summary')
        require(all(g.text_flow is None or g.text_flow in blocks for g in self.groups),'Unknown group text block')
        require(all(p.text_flow is None or p.text_flow in blocks for p in self.placements),'Unknown display text block')
        for path,group in groups.items():
            component=definitions[path];title=component.panel.title if component.panel else component.label
            require(group.summary is None or group.summary.record==projection.summary(path),'Layout invented a hidden summary')
            require(group.title==title and group.ports==component.ports,'Layout changed declared component title or ports')
            for port in (() if group.text_flow and group.text_flow!=path else group.ports):
                x,y=port_point(group,port.id)
                require(x in (group.box.x,group.box.right) and group.box.y<=y<=group.box.bottom,'Port outside its component boundary')
        parts={p.part:p for p in self.parts}
        require(set(parts)=={a.part for a in binding.assignments},'Missing musical part display')
        for c in self.connections:
            if c.text_flow:
                require(c.text_flow in blocks and c.scope[:len(c.text_flow)]==c.text_flow,'Invalid textual connection scope')
                flow=blocks[c.text_flow]
                require(any(w.token.path==c.scope and w.token.connection is not None and
                    DiagramEndpoint(c.scope if w.token.connection.source.child is None else (*c.scope,w.token.connection.source.child),w.token.connection.source.port)==c.source and
                    DiagramEndpoint(c.scope if w.token.connection.target.child is None else (*c.scope,w.token.connection.target.child),w.token.connection.target.port)==c.target for w in flow.words),'Text flow omitted a real connection')
                continue
            if self.hardware and not c.scope:
                from .tabletop_layout import validate_cable
                validate_cable(self,c)
                continue
            source=(parts[c.source.path[0]].box.right,parts[c.source.path[0]].box.y+28) if c.source.is_part else port_point(groups[c.source.path],c.source.port)
            require(c.points[0]==source and c.points[-1]==port_point(groups[c.target.path],c.target.port),'Connection does not terminate on its actual ports')
            for a,b in zip(c.points,c.points[1:]):
                require(not any(crosses_interior(a,b,r) for p in self.placements for r in (p.fragments or (p.box,))),'Connection obscures a declared control or display')
                for group in groups.values():
                    incident=(group.text_flow and (c.source.path==group.text_flow or c.target.path==group.text_flow)) or (not c.source.is_part and c.source.path[:len(group.path)]==group.path) or c.target.path[:len(group.path)]==group.path
                    require(incident or not crosses_interior(a,b,group.box),'Connection crosses an unrelated component')

    def divider_crossings(self,connection):
        """Only real scoped edges receive directional separator markers."""
        if not connection.scope or connection.text_flow: return ()
        group=next(g for g in self.groups if g.path==connection.scope)
        crossings=[]
        for start,end in group.dividers:
            for a,b in zip(connection.points,connection.points[1:]):
                if start[0]==end[0] and a[1]==b[1] and min(a[0],b[0])<start[0]<max(a[0],b[0]) and min(start[1],end[1])<a[1]<max(start[1],end[1]):
                    crossings.append(((start[0],a[1]),(1 if b[0]>a[0] else -1,0)))
                elif start[1]==end[1] and a[0]==b[0] and min(a[1],b[1])<start[1]<max(a[1],b[1]) and min(start[0],end[0])<a[0]<max(start[0],end[0]):
                    crossings.append(((a[0],start[1]),(0,1 if b[1]>a[1] else -1)))
        return tuple(crossings)

    def with_bindings(self,song,binding):
        if self.hardware:
            from .tabletop_layout import with_bindings
            return with_bindings(self,song,binding)
        groups={g.path:g for g in self.groups};parts=[];connections=list(self.connections)
        for assignment in binding.assignments:
            group=groups[(assignment.device,)];part=next(p for p in song.parts if p.id==assignment.part)
            box=Rect(20,group.box.y,140,100);parts.append(PartBox(part.id,f'{part.id}\n{part.family.value}\n{len(part.notes)} notes',box))
            target=DiagramEndpoint((assignment.device,),'notes');point=port_point(group,target.port)
            connections.append(DiagramConnection((),DiagramEndpoint((part.id,),'notes',True),target,PortKind.MUSICAL,ROUTE_GAIN.bind(1),
                ((box.right,box.y+28),(point[0]-8,box.y+28),(point[0]-8,point[1]),point)))
        return replace(self,connections=tuple(connections),parts=tuple(parts))


def group_title_lines(title,width):
    return textwrap.wrap(title,width=max(10,(width-32)//9),break_long_words=True)


def minimum_display_height(title,element):
    lines=len(textwrap.wrap(element.label,width=32,break_long_words=True))
    values=len(textwrap.wrap(element.value or '',width=32,break_long_words=True))
    return max(44,16+lines*12+values*12) if element.signal is None else max(120,28+lines*12+80)


def rows_for(component,visibility=None,path=None):
    children=visibility.children(component,path) if visibility else component.children
    n=1 if component.child_layout is ChildLayout.COLUMN else component.child_columns if component.child_layout is ChildLayout.GRID else max(1,len(children))
    return tuple(children[i:i+n] for i in range(0,len(children),n))


def component_width(component,bound,presentation=Presentation.STANDARD,visibility=None,path=None):
    path=path or (component.id,)
    if component.arrangement is not None:
        children=visibility.children(component,path) if visibility else component.children
        cp=child_presentation(component,presentation)
        plan=component_arrangement(component,bound.renderer,children,lambda c:(component_width(c,bound,cp,visibility,(*path,c.id)),1),presentation)
        return max(280,40+(plan.width if plan else 0))
    if text_level(component,presentation,visibility,path) is not None: return 1000
    sizes=[bound.renderer.measure(e,presentation) for e in component.panel.elements] if component.panel else []
    own=max(280,max((w+40 for w,h in sizes),default=0))
    if presentation is not Presentation.STANDARD: own=max(220,2*140+12+40 if len(sizes)>3 else 220)
    cp=child_presentation(component,presentation)
    return max(own,max((sum(component_width(c,bound,cp,visibility,(*path,c.id)) for c in row)+48*(len(row)-1)+40 for row in rows_for(component,visibility,path)),default=0))


def route(a,b,parent,children,own,*,start_direction=None,end_direction=None):
    """Shortest orthogonal path through free gutters, never through a control."""
    import heapq
    obstacles=[g.box for g in children]+[p.box for p in own]
    # Bounds are inclusive; routes may meet component boundaries at ports.
    left,top,right,bottom=parent.x+8,parent.y+8,parent.right-8,parent.bottom-8
    xs=sorted({a[0],b[0],left,right,*[v for o in obstacles for v in (o.x-10,o.x,o.right,o.right+10) if left<=v<=right]})
    ys=sorted({a[1],b[1],top,bottom,*[v for o in obstacles for v in (o.y-10,o.y,o.bottom,o.bottom+10) if top<=v<=bottom]})
    def ray(direction,point,reverse=False):
        if direction is None:return None
        axis=0 if abs(direction[0])>=abs(direction[1]) else 1
        sign=(1 if direction[axis]>0 else -1)*(-1 if reverse else 1)
        return axis,sign,point
    departure=ray(start_direction,a);arrival=ray(end_direction,b,True)
    for constraint in (departure,arrival):
        if constraint:
            axis,sign,point=constraint
            values=xs if axis==0 else ys
            extra=point[axis]+sign*16
            if (left if axis==0 else top)<=extra<=(right if axis==0 else bottom):values.append(extra);values[:]=sorted(set(values))
    def terminal_edge(point,other):
        if departure:
            axis,sign,origin=departure;cross=1-axis
            distance=(point[axis]-origin[axis])*sign
            if abs(point[cross]-origin[cross])<1e-7 and 0<=distance<16-1e-7:
                if abs(other[cross]-point[cross])>1e-7 or (other[axis]-point[axis])*sign<=0:return False
        if arrival:
            axis,sign,origin=arrival;cross=1-axis
            distance=(other[axis]-origin[axis])*sign
            if abs(other[cross]-origin[cross])<1e-7 and 0<=distance<16-1e-7:
                if abs(other[cross]-point[cross])>1e-7 or (other[axis]-point[axis])*sign>=0:return False
        return True
    start=(xs.index(a[0]),ys.index(a[1]));end=(xs.index(b[0]),ys.index(b[1]))
    queue=[(0,0,start)];cost={start:0};previous={}
    while queue:
        _,distance,key=heapq.heappop(queue)
        if distance!=cost[key]: continue
        if key==end: break
        ix,iy=key;point=(xs[ix],ys[iy])
        for nx,ny in ((ix-1,iy),(ix+1,iy),(ix,iy-1),(ix,iy+1)):
            if not (0<=nx<len(xs) and 0<=ny<len(ys)): continue
            other=(xs[nx],ys[ny])
            if not terminal_edge(point,other) or any(crosses_interior(point,other,o) for o in obstacles): continue
            value=distance+abs(other[0]-point[0])+abs(other[1]-point[1]);nextkey=(nx,ny)
            if value<cost.get(nextkey,float('inf')):
                cost[nextkey]=value;previous[nextkey]=key
                heapq.heappush(queue,(value+abs(other[0]-b[0])+abs(other[1]-b[1]),value,nextkey))
    require(end in cost,'No unobscured component connection route')
    points=[];key=end
    while True:
        points.append((xs[key[0]],ys[key[1]]))
        if key==start: break
        key=previous[key]
    points.reverse();result=[]
    for point in points:
        if len(result)>=2 and (result[-2][0]==result[-1][0]==point[0] or result[-2][1]==result[-1][1]==point[1]): result[-1]=point
        else: result.append(point)
    return tuple(result)


class PerformanceLayout:
    def __init__(self,skins: EquipmentSkinFactory,cable_policy: CablePolicy=CablePolicy()): self.skins,self.cable_policy=skins,cable_policy

    def build(self,studio,*,default_skin=None,video=False):
        if getattr(getattr(studio,'layout_style',None),'value',None)=='tabletop':
            from .tabletop_layout import build_tabletop
            return build_tabletop(studio,self.skins,default_skin=default_skin,cable_policy=self.cable_policy,video=video)
        components=[d.component for d in studio.devices]
        visibility=VisibilityPlan.derive(tuple(components))
        count=sum(len(c.panel.elements) for root in components for _,c in root.walk() if c.panel)
        require(0<count<=4096,'Declared panel metadata limit exceeded')
        require(count-len(visibility.field_keys)<=256,'Panel display limit exceeded')
        fallback=default_skin or getattr(studio,'skin',ATOMCORE)
        bound={d.component.id:self.skins.bind(d.resolved_skin(fallback) if hasattr(d,'resolved_skin') else getattr(d,'skin',None) or fallback) for d in studio.devices}
        content_width=max(600,max(component_width(c,bound[c.id],visibility=visibility) for c in components));placements=[];groups=[];flows=[]
        measured={}
        def place(component,path,x,y,width,presentation=Presentation.STANDARD):
            title=component.panel.title if component.panel else component.label
            if text_level(component,presentation,visibility,path) is not None:
                renderer=bound[path[0]].renderer;metrics=renderer.flow_metrics(exact=video)
                tokens=flow_tokens(component,path,presentation,visibility)
                words,height=wrap_tokens(tokens,width-40,metrics,x=x+20,y=y+20)
                block=TextFlowBlock(path,tokens,words,metrics.font,x+20,y+20,width-40,height)
                flows.append(block)
                def bounds(regions):
                    left=min(r.x for r in regions);top=min(r.y for r in regions)
                    return Rect(left,top,max(r.right for r in regions)-left,max(r.bottom for r in regions)-top)
                boundary_height=max(height+40,38+18*max(sum(p.direction is direction for p in component.ports) for direction in Direction))
                def text_group(c,owner,mode):
                    box=Rect(x,y,width,boundary_height) if owner==path else bounds(block.regions(owner))
                    groups.append(ComponentGroup(owner,c.panel.title if c.panel else c.label,box,c.ports,box.y,box.bottom,40,mode,text_flow=path))
                    if c.panel:
                        for element in c.panel.elements:
                            fragments=block.regions(owner,element)
                            placements.append(DisplayPlacement(DisplayId(owner,element.id),c.panel.title,element,bounds(fragments),mode,path,fragments))
                    for child in visibility.children(c,owner): text_group(child,(*owner,child.id),child_presentation(c,mode))
                text_group(component,path,presentation)
                return boundary_height
            header=max(40,18+14*len(group_title_lines(title,width)))
            if component.arrangement is not None:
                renderer=bound[path[0]].renderer;cp=child_presentation(component,presentation)
                children=visibility.children(component,path)
                def child_size(c):
                    child_path=(*path,c.id);w=component_width(c,bound[path[0]],cp,visibility,child_path)
                    key=(child_path,w,cp)
                    if key not in measured:
                        p0,g0,f0=len(placements),len(groups),len(flows)
                        h=place(c,child_path,0,0,w,cp)
                        del placements[p0:];del groups[g0:];del flows[f0:]
                        measured[key]=(w,h)
                    return measured[key]
                plan=component_arrangement(component,renderer,children,child_size,presentation)
                return place_arranged_panel(component,path,x,y,width,header,presentation,plan,place,placements,groups,summary=visibility.summary(path),metrics=renderer.flow_metrics(exact=video))
            own=[];cursor=y+header
            if component.panel:
                elements=component.panel.elements;renderer=bound[path[0]].renderer
                minimum_width=max((renderer.measure(e,presentation)[0] for e in elements),default=160)
                cols=max(1,(width-40+12)//(minimum_width+12));cell=(width-40-12*(cols-1))//cols
                for start in range(0,len(elements),cols):
                    row=elements[start:start+cols];height=max(renderer.measure(e,presentation)[1] for e in row)
                    for i,e in enumerate(row):
                        own.append(DisplayPlacement(DisplayId(path,e.id),component.panel.title,e,Rect(x+20+i*(cell+12),cursor,cell,height),presentation))
                    cursor+=height+(4 if presentation is not Presentation.STANDARD else 8)
            child_top=cursor+(18 if presentation is not Presentation.STANDARD else 34);child_bottom=child_top;dividers=[];enclosure=None
            cp=child_presentation(component,presentation)
            rows=rows_for(component,visibility,path)
            row_gap=24 if presentation is not Presentation.STANDARD else 48
            for row_index,row in enumerate(rows):
                widths=[component_width(c,bound[path[0]],cp,visibility,(*path,c.id)) for c in row]
                extra=(width-40-48*(len(widths)-1)-sum(widths))//len(widths)
                cx=x+20;row_top=child_bottom;row_bottom=row_top;vertical=[]
                for index,(child,w) in enumerate(zip(row,widths)):
                    child_height=place(child,(*path,child.id),cx,row_top,w+extra,cp)
                    row_bottom=max(row_bottom,row_top+child_height)
                    if index: vertical.append(cx-24)
                    cx+=w+extra+48
                dividers.extend(((dx,row_top),(dx,row_bottom)) for dx in vertical)
                if row_index: dividers.append(((x+20,row_top-row_gap//2),(x+width-20,row_top-row_gap//2)))
                child_bottom=row_bottom+row_gap
            if visibility.children(component,path):
                child_bottom-=row_gap
                enclosure=Rect(x+10,child_top-12,width-20,child_bottom-child_top+24)
                cursor=child_bottom+(28 if presentation is not Presentation.STANDARD else 48)
            port_height=38+18*max(sum(p.direction is direction for p in component.ports) for direction in Direction)
            height=max(82,cursor-y+20,port_height)
            groups.append(ComponentGroup(path,title,Rect(x,y,width,height),component.ports,child_top,child_bottom,header,presentation,enclosure,tuple(dividers)))
            placements.extend(own)
            return height
        y=80
        for root in components: y+=place(root,(root.id,),180,y,content_width)+44
        groups.sort(key=lambda g:(len(g.path),g.path));lookup={g.path:g for g in groups}
        connections=[];external=0
        for scope,source,target,kind,gain in connection_contracts(studio):
            if any(h.scope==scope and (scope if h.connection.source.child is None else (*scope,h.connection.source.child))==source.path and h.connection.source.port==source.port and (scope if h.connection.target.child is None else (*scope,h.connection.target.child))==target.path and h.connection.target.port==target.port for h in visibility.connections): continue
            a=port_point(lookup[source.path],source.port);b=port_point(lookup[target.path],target.port)
            block=next((f for f in flows if scope[:len(f.path)]==f.path),None) if scope else None
            if block:
                connections.append(DiagramConnection(scope,source,target,kind,gain,(),block.path));continue
            if not scope:
                rail=180+content_width+24+external*14;external+=1
                gap=lookup[target.path].box.y-16
                points=(a,(rail,a[1]),(rail,gap),(168,gap),(168,b[1]),b)
            else:
                parent=lookup[scope]
                children=[g for g in groups if g.path[:-1]==scope]
                own=[p for p in placements if p.id.path==scope]
                points=route(a,b,parent.box,children,own)
            connections.append(DiagramConnection(scope,source,target,kind,gain,points))
        width=max(1680,180+content_width+24+external*14+420);width+=width%2
        musical=sum(any(p.kind in (PortKind.MUSICAL,PortKind.PERFORMANCE) and p.direction is Direction.INPUT for p in c.ports) for c in components)
        height=max(720,y,730+52*(external+musical));height+=height%2
        return PanelLayout(width,height,tuple(placements),tuple(groups),tuple(connections),text_flows=tuple(flows),visibility=visibility)


def place_arranged_panel(component,path,x,y,width,header,mode,plan,place,placements,groups,*,hardware=False,summary=None,metrics=None):
    """Emit exactly the measured leaves; layout containers own no semantic IDs."""
    title=component.panel.title if component.panel else component.label
    inset=20;top=y+header+16
    if plan:
        require(plan.width+2*inset<=width,'Arranged contents exceed measured panel width')
        elements={e.id:e for e in component.panel.elements} if component.panel else {}
        children={c.id:c for c in component.children}
        for item,dx,dy,w,h in plan.leaves:
            if isinstance(item,DisplayItem):
                placements.append(DisplayPlacement(DisplayId(path,item.element),title,elements[item.element],Rect(x+inset+dx,top+dy,w,h),mode,hardware=hardware))
            else:
                actual=place(children[item.child],(*path,item.child),x+inset+dx,top+dy,w,child_presentation(component,mode))
                require(actual==h,'Child panel measurement changed during placement')
    enclosure=Rect(x+inset+plan.enclosure[0],top+plan.enclosure[1],plan.enclosure[2],plan.enclosure[3]) if plan and plan.enclosure else None
    dividers=tuple(((x+inset+a[0],top+a[1]),(x+inset+b[0],top+b[1])) for a,b in plan.dividers) if plan else ()
    port_height=(64 if hardware else 38)+(24 if hardware else 18)*max(sum(p.direction is direction for p in component.ports) for direction in Direction)
    content_height=plan.height if plan else 0
    summary_placement=None
    if summary:
        tokens=summary_tokens(summary);sy=top+content_height+12
        words,sh=wrap_tokens(tokens,width-40,metrics,x=x+20,y=sy)
        flow=TextFlowBlock(path,tokens,words,metrics.font,x+20,sy,width-40,sh)
        summary_placement=GroupSummary(summary,flow);content_height+=12+sh
    height=max(82,header+16+content_height+20,port_height)
    groups.append(ComponentGroup(path,title,Rect(x,y,width,height),component.ports,enclosure.y if enclosure else top,
        enclosure.bottom if enclosure else top,header,mode,enclosure,dividers,hardware=hardware,summary=summary_placement))
    return height


def translate_group_summary(summary,dx,dy):
    if summary is None:return None
    flow=summary.flow
    return replace(summary,flow=replace(flow,x=flow.x+dx,y=flow.y+dy,
        words=tuple(replace(word,x=word.x+dx,y=word.y+dy) for word in flow.words)))
