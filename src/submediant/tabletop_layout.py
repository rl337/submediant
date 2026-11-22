"""Measured tabletop packing and physical cable routing in one pose system."""
from dataclasses import replace
from hashlib import blake2s
from math import ceil,sqrt
from types import SimpleNamespace

from .component_model import Presentation,Direction,PortKind,child_presentation,require
from .panel_visibility import VisibilityPlan
from .rig_geometry import ModulePose,rotate_point,center_of
from .performance_layout import (Rect,DisplayId,DisplayPlacement,ComponentGroup,PanelLayout,PartBox,
    DiagramEndpoint,DiagramConnection,connection_contracts,port_point,route,crosses_interior,rows_for)
from .equipment_parameters import ROUTE_GAIN


def title_lines(title,width):
    import textwrap
    return textwrap.wrap(title,width=max(1,(width-24)//8),break_long_words=True)


def _pack(items,width,gap=8,priority=lambda element:0):
    """Place measured widgets at the first available bottom-left position."""
    placed=[]
    for key,w,h in sorted(items,key=lambda item:(priority(item[0]),-item[2])):
        require(w<=width,'Hardware widget exceeds module width')
        xs=sorted({0,*[r.right+gap for _,r in placed]});ys=sorted({0,*[r.bottom+gap for _,r in placed]})
        choice=None
        for y in ys:
            for x in xs:
                candidate=Rect(x,y,w,h)
                if candidate.right<=width and all(not candidate.overlaps(Rect(max(0,r.x-gap),max(0,r.y-gap),r.width+gap,r.height+gap)) for _,r in placed):
                    choice=candidate;break
            if choice: break
        require(choice is not None,'Unable to pack measured hardware widgets')
        placed.append((key,choice))
    return placed,max((r.bottom for _,r in placed),default=0)


def build_tabletop(studio,skins,*,default_skin=None):
    roots=[d.component for d in studio.devices];visibility=VisibilityPlan.derive(tuple(roots))
    count=sum(len(c.panel.elements) for root in roots for _,c in root.walk() if c.panel)
    require(0<count<=4096,'Declared panel metadata limit exceeded')
    require(count-len(visibility.field_keys)<=256,'Panel display limit exceeded')
    bound={d.id:skins.bind(d.resolved_skin(default_skin or studio.skin)) for d in studio.devices}
    placements=[];groups=[];local={}
    def width(c,path,root=False):
        elements=c.panel.elements if c.panel else ()
        cols=min(4,ceil(sqrt(len(elements)))) if root and elements else 1
        if not elements and not visibility.children(c,path): return 128
        own=max(96,max((bound[path[0]].renderer.hardware_minimum_size(e)[0] for e in elements),default=156))*cols+8*max(0,cols-1)+32
        rows=rows_for(c,visibility,path)
        return max(own,max((sum(width(ch,(*path,ch.id)) for ch in row)+32*(len(row)-1)+32 for row in rows),default=own))
    def place(c,path,x,y,w,mode=Presentation.STANDARD):
        renderer=bound[path[0]].renderer;title=c.panel.title if c.panel else c.label
        header=max(28,8+12*len(title_lines(title,w)))
        elements=c.panel.elements if c.panel else ()
        cells,h=_pack([(e,*renderer.hardware_minimum_size(e)) for e in elements],w-32,priority=renderer.hardware_priority)
        for e,r in cells:
            placements.append(DisplayPlacement(DisplayId(path,e.id),title,e,Rect(x+16+r.x,y+header+r.y,r.width,r.height),mode,hardware=True))
        children=visibility.children(c,path);top=y+header+h+32;bottom=top;dividers=[]
        if children:
            for row_index,row in enumerate(rows_for(c,visibility,path)):
                row_top=top if row_index==0 else bottom+32
                if row_index:dividers.append(((x+16,row_top-16),(x+w-16,row_top-16)))
                cx=x+16;row_bottom=row_top;vertical=[]
                for index,child in enumerate(row):
                    if index:vertical.append(cx-16)
                    cw=width(child,(*path,child.id));ch=place(child,(*path,child.id),cx,row_top,cw,child_presentation(c,mode))
                    cx+=cw+32;row_bottom=max(row_bottom,row_top+ch)
                dividers.extend(((dx,row_top),(dx,row_bottom)) for dx in vertical)
                bottom=row_bottom
        height=max(72,(bottom-y+32) if children else header+h+16,64+18*max(sum(p.direction is direction for p in c.ports) for direction in Direction))
        enclosure=Rect(x+8,top-10,w-16,bottom-top+20) if children else None
        groups.append(ComponentGroup(path,title,Rect(x,y,w,height),c.ports,top,bottom,header,mode,enclosure,tuple(dividers),hardware=True))
        return height
    # Measure in local coordinates first; world positions come only from poses.
    for root in roots:
        w=width(root,(root.id,),True);start_p=len(placements);start_g=len(groups)
        h=place(root,(root.id,),0,0,w);local[root.id]=(w,h,start_p,len(placements),start_g,len(groups))
    poses=[];x=96;y=180;row_height=0;content_width=max(studio.tabletop_width or 1420,max(v[0]+100 for v in local.values()))
    for index,id_ in enumerate(studio.topological_order()):
        w,h,p0,p1,g0,g1=local[id_]
        fingerprint=blake2s(id_.encode(),digest_size=1).digest()[0]
        angle=(2.0+fingerprint%4*.5)*(1 if index%2 else -1)
        test=ModulePose(id_,(0,0,w,h),angle);left,top,ew,eh=test.bounds
        if x>96 and x+ceil(ew)>content_width:
            x=96;y+=row_height+96;row_height=0
        px=x-ceil(left);py=y-ceil(top)
        pose=ModulePose(id_,(px,py,w,h),angle);poses.append(pose)
        for i in range(p0,p1):
            p=placements[i];placements[i]=replace(p,box=replace(p.box,x=p.box.x+px,y=p.box.y+py))
        for i in range(g0,g1):
            g=groups[i];groups[i]=replace(g,box=replace(g.box,x=g.box.x+px,y=g.box.y+py),child_top=g.child_top+py,child_bottom=g.child_bottom+py,
                enclosure=replace(g.enclosure,x=g.enclosure.x+px,y=g.enclosure.y+py) if g.enclosure else None,
                dividers=tuple(((a[0]+px,a[1]+py),(b[0]+px,b[1]+py)) for a,b in g.dividers))
        x+=ceil(ew)+96;row_height=max(row_height,ceil(eh))
    canvas_width=content_width+540;canvas_height=max(900,y+row_height+80);canvas_width+=canvas_width%2;canvas_height+=canvas_height%2
    groups.sort(key=lambda g:(len(g.path),g.path));lookup={g.path:g for g in groups}
    layout=PanelLayout(canvas_width,canvas_height,tuple(placements),tuple(groups),visibility=visibility,poses=tuple(poses))
    connections=[]
    for scope,source,target,kind,gain in connection_contracts(studio):
        if any(h.scope==scope and h.connection.source.port==source.port and h.connection.target.port==target.port and
            (scope if h.connection.source.child is None else (*scope,h.connection.source.child))==source.path and
            (scope if h.connection.target.child is None else (*scope,h.connection.target.child))==target.path for h in visibility.connections): continue
        if not scope: c=physical_connection(layout,scope,source,target,kind,gain)
        else:
            a=port_point(lookup[source.path],source.port);b=port_point(lookup[target.path],target.port)
            points=route(a,b,lookup[scope].box,[g for g in groups if g.path[:-1]==scope],[p for p in placements if p.id.path==scope])
            c=DiagramConnection(scope,source,target,kind,gain,points)
        connections.append(c)
    return replace(layout,connections=tuple(connections))


def _envelope(pose,padding):
    x,y,w,h=pose.bounds
    return Rect(max(0,int(x)-padding),max(0,int(y)-padding),ceil(w)+2*padding+1,ceil(h)+2*padding+1)


def physical_connection(layout,scope,source,target,kind,gain):
    from .physical import cable_path,_axis
    a=layout.endpoint_port(source);b=layout.endpoint_port(target)
    av,bv=_axis(a[1]),_axis(b[1])
    def escape(endpoint,port,axis):
        require(sum(v*v for v in axis)>.99,'Invalid cable outward normal')
        owner=next((p for p in layout.poses if not endpoint.is_part and p.key==endpoint.path[0]),None)
        distance=48
        if owner is not None:
            box=_envelope(owner,22);exits=[]
            for coordinate,direction,low,high in ((port[0][0],axis[0],box.x,box.right),(port[0][1],axis[1],box.y,box.bottom)):
                if direction>1e-9: exits.append((high-coordinate)/direction)
                elif direction<-1e-9: exits.append((low-coordinate)/direction)
            require(exits and min(exits)>=0,'Cable port escaped its owner bounds')
            distance=max(distance,ceil(min(exits))+12)
        point=tuple(round(port[0][i]+axis[i]*distance) for i in (0,1))
        for pose in layout.poses:
            if owner is not None and pose.key==owner.key: continue
            require(not crosses_interior(port[0],point,_envelope(pose,22)),'Cable escape crosses another module')
        for part in layout.parts:
            if endpoint.is_part and part.part==endpoint.path[0]: continue
            box=Rect(part.box.x-8,part.box.y-8,part.box.width+16,part.box.height+16)
            require(not crosses_interior(port[0],point,box),'Cable escape crosses another musical part')
        require(8<=point[0]<=layout.width-432 and 60<=point[1]<=layout.height-8,'Cable escape outside canvas')
        return point
    start=escape(source,a,av);end=escape(target,b,bv)
    obstacles=[SimpleNamespace(box=_envelope(p,22)) for p in layout.poses]
    obstacles.extend(SimpleNamespace(box=Rect(p.box.x-12,p.box.y-12,p.box.width+24,p.box.height+24)) for p in layout.parts)
    corridor=Rect(8,60,layout.width-440,layout.height-68)
    path=route(start,end,corridor,obstacles,[])
    for radius in (40.,24.,12.,6.,0.):
        physical=tuple(tuple(float(v) for v in point) for point in cable_path(a,b,path,False,bend_radius=radius))
        c=DiagramConnection(scope,source,target,kind,gain,(a[0],*path,b[0]),physical_path=physical)
        try: validate_cable(layout,c)
        except ValueError:
            if radius==0: raise
        else: return c


def validate_cable(layout,c):
    from .physical import _extended,_axis
    a=layout.endpoint_port(c.source);b=layout.endpoint_port(c.target)
    require(c.points[0]==a[0] and c.points[-1]==b[0],'Cable socket does not match module pose')
    require(c.physical_path and c.physical_path[0]==_extended(a) and c.physical_path[-1]==_extended(b),'Cable does not meet its physical plug tips')
    for pose in layout.poses:
        x,y,w,h=pose.box;obstacle=SimpleNamespace(x=x-8,y=y-8,right=x+w+8,bottom=y+h+8)
        def corridor(point,port):
            direction=_axis(port[1]);dx,dy=point[0]-port[0][0],point[1]-port[0][1]
            return 0<=dx*direction[0]+dy*direction[1]<=76 and abs(dx*direction[1]-dy*direction[0])<=12
        for first,last in zip(c.physical_path,c.physical_path[1:]):
            local_a=rotate_point(first,center_of(pose.box),-pose.angle);local_b=rotate_point(last,center_of(pose.box),-pose.angle)
            if not crosses_interior(local_a,local_b,obstacle): continue
            allowed=(not c.source.is_part and c.source.path[0]==pose.key and corridor(first,a) and corridor(last,a)) or (c.target.path[0]==pose.key and corridor(first,b) and corridor(last,b))
            require(allowed,'Physical cable overlaps module '+pose.key)
    for part in layout.parts:
        obstacle=SimpleNamespace(x=part.box.x-8,y=part.box.y-8,right=part.box.right+8,bottom=part.box.bottom+8)
        require(not any(crosses_interior(a,b,obstacle) for a,b in zip(c.physical_path,c.physical_path[1:])),'Physical cable overlaps musical part')
    require(all(8<=x<=layout.width-420 and 60<=y<=layout.height-4 for x,y in c.physical_path),'Physical cable escaped tabletop gutters')


def validate_poses(layout):
    require({p.key for p in layout.poses}=={g.path[0] for g in layout.groups if len(g.path)==1},'Missing tabletop module pose')
    envelopes=[]
    for pose in layout.poses:
        group=next(g for g in layout.groups if g.path==(pose.key,))
        require(pose.box==(group.box.x,group.box.y,group.box.width,group.box.height),'Pose differs from module rectangle')
        envelope=_envelope(pose,8)
        require(envelope.x>=8 and envelope.y>=60 and envelope.right<=layout.width-420 and envelope.bottom<=layout.height,'Rotated module escaped its reserved area')
        require(all(not envelope.overlaps(other) for other in envelopes),'Rotated modules overlap')
        envelopes.append(envelope)


def with_bindings(layout,song,binding):
    parts=[]
    columns=max(1,(layout.width-570)//260)
    rows=(len(binding.assignments)+columns-1)//columns
    delta=max(0,rows-1)*100
    if delta:
        poses=tuple(replace(p,box=(p.box[0],p.box[1]+delta,p.box[2],p.box[3])) for p in layout.poses)
        groups=tuple(replace(g,box=replace(g.box,y=g.box.y+delta),child_top=g.child_top+delta,child_bottom=g.child_bottom+delta,
            enclosure=replace(g.enclosure,y=g.enclosure.y+delta) if g.enclosure else None,
            dividers=tuple(((a[0],a[1]+delta),(b[0],b[1]+delta)) for a,b in g.dividers)) for g in layout.groups)
        placements=tuple(replace(p,box=replace(p.box,y=p.box.y+delta)) for p in layout.placements)
        connections=tuple(replace(c,points=tuple((x,y+delta) for x,y in c.points),physical_path=tuple((x,y+delta) for x,y in c.physical_path)) for c in layout.connections)
        layout=replace(layout,height=layout.height+delta,poses=poses,groups=groups,placements=placements,connections=connections)
    for index,assignment in enumerate(binding.assignments):
        part=next(p for p in song.parts if p.id==assignment.part)
        count=len(part.events) if part.events else len(part.notes);kind='events' if part.events else 'notes'
        parts.append(PartBox(part.id,f'{part.id} / {part.family.value}\n{count} {kind}',Rect(30+(index%columns)*260,72+(index//columns)*100,140,64)))
    result=replace(layout,parts=tuple(parts))
    connections=[physical_connection(result,c.scope,c.source,c.target,c.kind,c.gain) if not c.scope else c for c in result.connections]
    for a in binding.assignments:
        connections.append(physical_connection(result,(),DiagramEndpoint((a.part,),'notes',True),DiagramEndpoint((a.device,),'notes'),PortKind.MUSICAL,ROUTE_GAIN.bind(1)))
    return replace(result,connections=tuple(connections))
