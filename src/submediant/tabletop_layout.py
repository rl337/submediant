"""Measured tabletop packing and physical cable routing in one pose system."""
from dataclasses import replace
from hashlib import blake2s
from math import ceil,sqrt
from types import SimpleNamespace

from .component_model import Presentation,Direction,PortKind,child_presentation,require
from .panel_visibility import VisibilityPlan
from .rig_geometry import ModulePose,rotate_point,center_of
from .performance_layout import (Rect,DisplayId,DisplayPlacement,ComponentGroup,PanelLayout,PartBox,
    place_arranged_panel,translate_group_summary,DiagramEndpoint,DiagramConnection,ConnectionEnd,connection_contracts,port_point,route,crosses_interior,rows_for)
from .equipment_parameters import ROUTE_GAIN
from .panel_arrangement import component_arrangement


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
                if candidate.right<=width and all(not candidate.overlaps(Rect(max(0,r.x-gap),max(0,r.y-gap),r.right+gap-max(0,r.x-gap),r.bottom+gap-max(0,r.y-gap))) for _,r in placed):
                    choice=candidate;break
            if choice: break
        require(choice is not None,'Unable to pack measured hardware widgets')
        placed.append((key,choice))
    return placed,max((r.bottom for _,r in placed),default=0)


def build_tabletop(studio,skins,*,default_skin=None,cable_policy=None,video=False,packing_order=None,top_padding=180):
    require(type(top_padding) is int and 80<=top_padding<=180,'Invalid native header clearance')
    roots=[d.component for d in studio.devices];visibility=VisibilityPlan.derive(tuple(roots))
    count=sum(len(c.panel.elements) for root in roots for _,c in root.walk() if c.panel)
    require(0<count<=4096,'Declared panel metadata limit exceeded')
    require(count-len(visibility.field_keys)<=256,'Panel display limit exceeded')
    bound={d.id:skins.bind(d.resolved_skin(default_skin or studio.skin)) for d in studio.devices}
    placements=[];groups=[];local={}
    external=[c for c in connection_contracts(studio) if not c[0]]
    def width(c,path,root=False):
        if c.arrangement is not None:
            plan=component_arrangement(c,bound[path[0]].renderer,visibility.children(c,path),
                lambda child:(width(child,(*path,child.id)),1),Presentation.STANDARD,hardware=True)
            return max(128,40+(plan.width if plan else 0))
        elements=c.panel.elements if c.panel else ()
        cols=min(4,ceil(sqrt(len(elements)))) if root and elements else 1
        if not elements and not visibility.children(c,path): return 128
        own=max(96,max((bound[path[0]].renderer.hardware_minimum_size(e)[0] for e in elements),default=156))*cols+8*max(0,cols-1)+32
        rows=rows_for(c,visibility,path)
        return max(own,max((sum(width(ch,(*path,ch.id)) for ch in row)+32*(len(row)-1)+32 for row in rows),default=own))
    measured={}
    def place(c,path,x,y,w,mode=Presentation.STANDARD):
        renderer=bound[path[0]].renderer;title=c.panel.title if c.panel else c.label
        header=max(28,8+12*len(title_lines(title,w)))
        if c.arrangement is not None:
            children=visibility.children(c,path);cp=child_presentation(c,mode)
            def child_size(child):
                child_path=(*path,child.id);cw=width(child,child_path)
                key=(child_path,cw,cp)
                if key not in measured:
                    p0,g0=len(placements),len(groups)
                    ch=place(child,child_path,0,0,cw,cp)
                    del placements[p0:];del groups[g0:]
                    measured[key]=(cw,ch)
                return measured[key]
            plan=component_arrangement(c,renderer,children,child_size,mode,hardware=True)
            return place_arranged_panel(c,path,x,y,w,header,mode,plan,place,placements,groups,hardware=True,summary=visibility.summary(path),metrics=renderer.flow_metrics(exact=video))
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
        height=max(72,(bottom-y+32) if children else header+h+16,64+24*max(sum(max(1,sum(endpoint.path==path and endpoint.port==p.id for link in external for endpoint in (link[1],link[2]))) if len(path)==1 else 1 for p in c.ports if p.direction is direction) for direction in Direction))
        enclosure=Rect(x+8,top-10,w-16,bottom-top+20) if children else None
        groups.append(ComponentGroup(path,title,Rect(x,y,w,height),c.ports,top,bottom,header,mode,enclosure,tuple(dividers),hardware=True))
        return height
    # Measure in local coordinates first; world positions come only from poses.
    for root in roots:
        w=width(root,(root.id,),True);start_p=len(placements);start_g=len(groups)
        h=place(root,(root.id,),0,0,w);local[root.id]=(w,h,start_p,len(placements),start_g,len(groups))
    # About one third of the previous patchboard padding. Cable crossings no
    # longer need dedicated lanes; only component footprints are obstacles.
    left_gutter=86;module_gap=75
    poses=[];origin_y=top_padding
    order=studio.topological_order();geometry={}
    for index,id_ in enumerate(order):
        w,h,*_=local[id_];fingerprint=blake2s(id_.encode(),digest_size=1).digest()[0]
        angle=(2.0+fingerprint%4*.5)*(1 if index%2 else -1)
        left,top,ew,eh=ModulePose(id_,(0,0,w,h),angle).bounds
        geometry[id_]=(angle,left,top,ceil(ew),ceil(eh))
    content_width=max(studio.tabletop_width or 1420,max(v[3]+left_gutter+40 for v in geometry.values()))
    if packing_order is not None:
        require(isinstance(packing_order,tuple) and len(packing_order)==len(order) and set(packing_order)==set(order),'Packing order must name every native module exactly once')
    priority={id_:i for i,id_ in enumerate(packing_order or order)}
    tensions=getattr(studio,'layout_tensions',())
    if tensions:
        from .layout_tension import pack_with_tensions
        packed,packed_height=pack_with_tensions([(id_,v[3],v[4]) for id_,v in geometry.items()],content_width-left_gutter,tensions,gap=module_gap,priority=priority.__getitem__)
    else:
        packed,packed_height=_pack([(id_,v[3],v[4]) for id_,v in geometry.items()],content_width-left_gutter,gap=module_gap,priority=priority.__getitem__)
    packed=dict(packed)
    for id_ in order:
        w,h,p0,p1,g0,g1=local[id_];angle,left,top,ew,eh=geometry[id_]
        x=left_gutter+packed[id_].x;y=origin_y+packed[id_].y
        px=x-ceil(left);py=y-ceil(top)
        pose=ModulePose(id_,(px,py,w,h),angle);poses.append(pose)
        for i in range(p0,p1):
            p=placements[i];placements[i]=replace(p,box=replace(p.box,x=p.box.x+px,y=p.box.y+py))
        for i in range(g0,g1):
            g=groups[i];groups[i]=replace(g,summary=translate_group_summary(g.summary,px,py),box=replace(g.box,x=g.box.x+px,y=g.box.y+py),child_top=g.child_top+py,child_bottom=g.child_bottom+py,
                enclosure=replace(g.enclosure,x=g.enclosure.x+px,y=g.enclosure.y+py) if g.enclosure else None,
                dividers=tuple(((a[0]+px,a[1]+py),(b[0]+px,b[1]+py)) for a,b in g.dividers))
    legend_spacing=48 if len(getattr(studio,'master_ports',()))>1 else 28
    canvas_width=ceil(max(p.bounds[0]+p.bounds[2] for p in poses))+492;canvas_height=max(650+legend_spacing*len(external),origin_y+packed_height+28);canvas_width+=canvas_width%2;canvas_height+=canvas_height%2
    groups.sort(key=lambda g:(len(g.path),g.path));lookup={g.path:g for g in groups}
    layout=PanelLayout(canvas_width,canvas_height,tuple(placements),tuple(groups),visibility=visibility,poses=tuple(poses))
    from .tabletop_cable_separation import allocate_sockets
    from .tabletop_cable_lengths import CablePolicy
    layout=replace(layout,cable_policy=cable_policy or CablePolicy())
    layout=allocate_sockets(layout,connection_contracts(studio))
    connections=[]
    for scope,source,target,kind,gain in sorted(connection_contracts(studio),key=lambda c:repr(c[:4])):
        if any(h.scope==scope and h.connection.source.port==source.port and h.connection.target.port==target.port and
            (scope if h.connection.source.child is None else (*scope,h.connection.source.child))==source.path and
            (scope if h.connection.target.child is None else (*scope,h.connection.target.child))==target.path for h in visibility.connections): continue
        if not scope: continue
        else:
            a=port_point(lookup[source.path],source.port);b=port_point(lookup[target.path],target.port)
            points=route(a,b,lookup[scope].box,[g for g in groups if g.path[:-1]==scope],[p for p in placements if p.id.path==scope])
            c=DiagramConnection(scope,source,target,kind,gain,points)
        connections.append(c)
    from .tabletop_cable_separation import route_cables
    return replace(layout,connections=(*route_cables(layout,connection_contracts(studio)),*connections))


def _envelope(pose,padding):
    x,y,w,h=pose.bounds
    return Rect(max(0,int(x)-padding),max(0,int(y)-padding),ceil(w)+2*padding+1,ceil(h)+2*padding+1)


def physical_connection(layout,scope,source,target,kind,gain,previous=()):
    from .physical import _axis
    placeholder=DiagramConnection(scope,source,target,kind,gain,((0,0),(0,0)))
    a=layout.connection_port(placeholder,ConnectionEnd.SOURCE);b=layout.connection_port(placeholder,ConnectionEnd.TARGET)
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
    obstacles.extend(SimpleNamespace(box=Rect(p.box.x-22,p.box.y-22,p.box.width+44,p.box.height+44)) for p in layout.parts)
    corridor=Rect(8,60,layout.width-440,layout.height-68)
    from .physical import _route,_extended
    from .tabletop_cable_lengths import fit_cable,sampled_path
    if kind is not PortKind.AUDIO:
        path=route(start,end,corridor,obstacles,[])
        physical=sampled_path((_extended(a),*path,_extended(b)))
        c=DiagramConnection(scope,source,target,kind,gain,(a[0],*path,b[0]),physical_path=physical)
        validate_cable(layout,c);return c
    from .patch_cable_geometry import terminal_turn
    def routes(first,last,departure,arrival):
        yield route(first,last,corridor,obstacles,[],start_direction=departure,end_direction=arrival)
        mx,my=(first[0]+last[0])/2,(first[1]+last[1])/2
        for point in ((16,my),(corridor.right-8,my),(mx,68),(mx,corridor.bottom-8)):
            if not (16<=point[0]<=corridor.right-8 and 68<=point[1]<=corridor.bottom-8):continue
            if any(o.box.x<point[0]<o.box.right and o.box.y<point[1]<o.box.bottom for o in obstacles):continue
            try:yield (*route(first,point,corridor,obstacles,[],start_direction=departure),*route(point,last,corridor,obstacles,[],end_direction=arrival)[1:])
            except ValueError:continue
    error=None
    radii=tuple(dict.fromkeys((layout.cable_policy.terminal_radius,min(layout.cable_policy.terminal_radius,10.),min(layout.cable_policy.terminal_radius,8.))))
    from itertools import product
    for (source_alt,target_alt),source_radius,target_radius in product(((False,False),(False,True),(True,False),(True,True)),radii,radii):
        prefix,departure=terminal_turn(a,start,source_radius,layout.cable_policy.terminal_continuation,toward=b[0],alternate=source_alt)
        target_out,target_tangent=terminal_turn(b,end,target_radius,layout.cable_policy.terminal_continuation,toward=a[0],alternate=target_alt);suffix=tuple(reversed(target_out))
        try:
            validate_cable_geometry(layout,placeholder,prefix,check_endpoints=False)
            validate_cable_geometry(layout,placeholder,suffix,check_endpoints=False)
        except ValueError as exc:error=exc;continue
        first,last=prefix[-1],suffix[0];arrival=tuple(-v for v in target_tangent)
        try:
          for path in routes(first,last,departure,arrival):
            for radius in dict.fromkeys((layout.cable_policy.bend_radius,40.,24.,12.,6.)):
                base=tuple(_route(first,last,path[1:-1],False,start_direction=departure,end_direction=arrival,corner_radius=radius,lead_distance=4.))
                def accept(physical):
                    try:validate_cable_geometry(layout,placeholder,physical);return True
                    except ValueError:return False
                try:
                    physical,metres,turns=fit_cable(base,layout.cable_policy,accept,prefix=prefix,suffix=suffix)
                    c=DiagramConnection(scope,source,target,kind,gain,(a[0],*path,b[0]),physical_path=physical,cable_metres=metres,coil_turns=turns,terminal_paths=(prefix,suffix))
                    validate_cable(layout,c);return c
                except ValueError as exc:error=exc
        except ValueError as exc:error=exc
    raise error or ValueError('No unobstructed hanging cable route')



def validate_cable_geometry(layout,c,physical,*,check_endpoints=True):
    from .physical import _extended,_axis
    a=layout.connection_port(c,ConnectionEnd.SOURCE);b=layout.connection_port(c,ConnectionEnd.TARGET)
    if check_endpoints:require(physical and physical[0]==_extended(a) and physical[-1]==_extended(b),'Cable does not meet its physical plug tips')
    for pose in layout.poses:
        x,y,w,h=pose.box;obstacle=SimpleNamespace(x=x-12,y=y-12,right=x+w+12,bottom=y+h+12)
        def corridor(point,port):
            direction=_axis(port[1]);dx,dy=point[0]-port[0][0],point[1]-port[0][1]
            return 0<=dx*direction[0]+dy*direction[1]<=76 and abs(dx*direction[1]-dy*direction[0])<=12
        for first,last in zip(physical,physical[1:]):
            local_a=rotate_point(first,center_of(pose.box),-pose.angle);local_b=rotate_point(last,center_of(pose.box),-pose.angle)
            if not crosses_interior(local_a,local_b,obstacle): continue
            allowed=(not c.source.is_part and c.source.path[0]==pose.key and corridor(first,a) and corridor(last,a)) or (c.target.path[0]==pose.key and corridor(first,b) and corridor(last,b))
            require(allowed,'Physical cable overlaps module '+pose.key)
    for part in layout.parts:
        obstacle=SimpleNamespace(x=part.box.x-12,y=part.box.y-12,right=part.box.right+12,bottom=part.box.bottom+12)
        require(not any(crosses_interior(a,b,obstacle) for a,b in zip(physical,physical[1:])),'Physical cable overlaps musical part')
    require(all(8<=x<=layout.width-420 and 60<=y<=layout.height-4 for x,y in physical),'Physical cable escaped tabletop gutters')


def validate_cable(layout,c):
    a=layout.connection_port(c,ConnectionEnd.SOURCE);b=layout.connection_port(c,ConnectionEnd.TARGET)
    require(c.points[0]==a[0] and c.points[-1]==b[0],'Cable socket does not match module pose')
    validate_cable_geometry(layout,c,c.physical_path)
    if c.kind is not PortKind.AUDIO:
        require(c.cable_metres is None and c.coil_turns==0 and not c.terminal_paths,'Schematic links must not have physical cable length or coils')
        return
    require(len(c.terminal_paths)==2,'Audio cable is missing fixed terminal bends')
    prefix,suffix=c.terminal_paths
    require(c.physical_path[:len(prefix)]==prefix and c.physical_path[-len(suffix):]==suffix,'Cable fitter changed a fixed terminal bend')
    from .tabletop_cable_lengths import path_length
    require(c.cable_metres in layout.cable_policy.metres,'Cable length is not in the standard inventory')
    require(abs(path_length(c.physical_path)-c.cable_metres*layout.cable_policy.pixels_per_metre)<=layout.cable_policy.tolerance_pixels,'Physical cable does not match its nominal length')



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
        groups=tuple(replace(g,summary=translate_group_summary(g.summary,0,delta),box=replace(g.box,y=g.box.y+delta),child_top=g.child_top+delta,child_bottom=g.child_bottom+delta,
            enclosure=replace(g.enclosure,y=g.enclosure.y+delta) if g.enclosure else None,
            dividers=tuple(((a[0],a[1]+delta),(b[0],b[1]+delta)) for a,b in g.dividers)) for g in layout.groups)
        placements=tuple(replace(p,box=replace(p.box,y=p.box.y+delta)) for p in layout.placements)
        connections=tuple(replace(c,points=tuple((x,y+delta) for x,y in c.points),physical_path=tuple((x,y+delta) for x,y in c.physical_path)) for c in layout.connections)
        layout=replace(layout,height=layout.height+delta,poses=poses,groups=groups,placements=placements,connections=connections)
    for index,assignment in enumerate(binding.assignments):
        part=next(p for p in song.parts if p.id==assignment.part)
        count=len(part.events) if part.events else len(part.notes);kind='events' if part.events else 'notes'
        parts.append(PartBox(part.id,f'{part.id} / {part.family.value}\n{count} {kind}',Rect(30+(index%columns)*260,72+(index//columns)*100,140,64)))
    legend_height=650+28*(sum(not c.scope for c in layout.connections)+len(binding.assignments))
    result=replace(layout,parts=tuple(parts),height=max(layout.height,legend_height))
    from .tabletop_cable_separation import allocate_sockets
    specs=[(c.scope,c.source,c.target,c.kind,c.gain) for c in result.connections]
    specs.extend(((),DiagramEndpoint((a.part,),'notes',True),DiagramEndpoint((a.device,),'notes'),PortKind.MUSICAL,ROUTE_GAIN.bind(1)) for a in binding.assignments)
    result=allocate_sockets(result,specs)
    connections=[]
    for scope,source,target,kind,gain in sorted(specs,key=lambda c:repr(c[:4])):
        if not scope:continue
        else:connections.append(next(c for c in result.connections if c.id==(scope,source,target,kind)))
    from .tabletop_cable_separation import route_cables
    return replace(result,connections=(*route_cables(result,specs),*connections))
