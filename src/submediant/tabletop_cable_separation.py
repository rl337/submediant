"""Distinct patch terminals and individually colored, overlapping loose cables."""
from dataclasses import replace
from functools import lru_cache
from math import hypot
from .component_model import Direction,require
from .performance_layout import PatchSocket,ConnectionEnd,DiagramEndpoint


def allocate_sockets(layout,contracts):
    contracts=tuple(c for c in contracts if not c[0]);sockets=[]
    for group in (g for g in layout.groups if len(g.path)==1):
        for direction in Direction:
            slots=[]
            end=ConnectionEnd.TARGET if direction is Direction.INPUT else ConnectionEnd.SOURCE
            side='left' if direction is Direction.INPUT else 'right'
            for port in (p for p in group.ports if p.direction is direction):
                endpoint=DiagramEndpoint(group.path,port.id)
                links=sorted((c for c in contracts if c[2 if end is ConnectionEnd.TARGET else 1]==endpoint),key=lambda c:repr(c[:4]))
                slots.extend((c[:4],endpoint) for c in links) if links else slots.append((None,endpoint))
            require(len(slots)<2 or (group.box.height-64)/(len(slots)-1)>=24,'Insufficient space for distinct patch sockets')
            for i,(id_,endpoint) in enumerate(slots):
                y=group.box.y+(group.box.height/2 if len(slots)==1 else 32+i*(group.box.height-64)/(len(slots)-1))
                sockets.append(PatchSocket(id_,end,endpoint,(group.box.x if side=='left' else group.box.right,y),side))
    for c in contracts:
        if c[1].is_part:
            point,side=layout.endpoint_port(c[1]);sockets.append(PatchSocket(c[:4],ConnectionEnd.SOURCE,c[1],point,side))
    return replace(layout,patch_sockets=tuple(sockets))


def validate_patch_geometry(layout):
    cables=[c for c in layout.connections if not c.scope]
    expected={(c.id,end) for c in cables for end in ConnectionEnd}
    actual=[(s.connection_id,s.end) for s in layout.patch_sockets if s.connection_id is not None]
    require(len(actual)==len(expected) and set(actual)==expected,'Patch sockets do not cover every cable end exactly once')
    contracts=[(c.scope,c.source,c.target,c.kind,c.gain) for c in cables]
    require(layout.patch_sockets==allocate_sockets(layout,contracts).patch_sockets,'Patch sockets differ from deterministic terminal allocation')
    colors=cable_colors(tuple(sorted(contracts,key=lambda c:repr(c[:4]))))
    require(all(c.cable_color==colors[c.id] for c in cables),'Cable jacket colors differ from deterministic allocation')
    by_owner={}
    for s in layout.patch_sockets:
        key=(s.endpoint.is_part,s.endpoint.path,s.side);peers=by_owner.setdefault(key,[])
        require(all(hypot(s.point[0]-p[0],s.point[1]-p[1])>=24-1e-6 for p in peers),'Patch sockets coincide or overlap')
        peers.append(s.point)


def route_cables(layout,contracts):
    specs=tuple(sorted((c for c in contracts if not c[0]),key=lambda c:repr(c[:4])))
    return _route_cables(layout,specs,'tabletop-endpoint-aware-terminals-v4')


def cable_colors(contracts):
    from hashlib import blake2s
    from colorsys import hsv_to_rgb
    from .component_model import PortKind
    result={}
    # Keep the small ensemble's palette widely separated rather than allowing
    # several hash slots to land on similar greens. Resolve collisions by ID.
    for musical in (False,True):
        peers=[c for c in contracts if (c[3] in (PortKind.MUSICAL,PortKind.PERFORMANCE))==musical]
        count=max(3 if musical else 8,len(peers));used=set()
        for c in peers:
            slot=int.from_bytes(blake2s(repr(c[:4]).encode(),digest_size=2).digest(),'big')%count
            while slot in used:slot=(slot+1)%count
            used.add(slot)
            hue=.52+.18*slot/max(1,count-1) if musical else slot/count
            rgb=hsv_to_rgb(hue,.45 if musical else .6,.92 if musical else .81)
            result[c[:4]]='#'+''.join(f'{round(v*255):02x}' for v in rgb)
    return result


@lru_cache(maxsize=4)
def _route_cables(layout,contracts,version):
    """Only immutable geometry is cached. Cable-to-cable overlaps are permitted."""
    from .tabletop_layout import physical_connection
    colors=cable_colors(contracts);routed=[]
    for scope,source,target,kind,gain in contracts:
        try:
            wire=physical_connection(layout,scope,source,target,kind,gain)
            routed.append(replace(wire,cable_color=colors[wire.id]))
        except ValueError as exc:
            raise ValueError('Could not route '+'.'.join((*source.path,source.port))+' -> '+'.'.join((*target.path,target.port))+' with a clear coiled cable: '+str(exc)) from exc
    return tuple(routed)
