"""Authored panel neighbors and bounded deterministic proximity-guided packing."""
from dataclasses import dataclass
from decimal import Decimal
from enum import Enum
from .component_model import identifier,number,require,record


class TensionKind(Enum):
    """A hard horizontal neighbor or a weighted soft proximity preference."""
    ADJACENT='adjacent'
    NEAR='near'


@dataclass(frozen=True)
class LayoutTension:
    """Relationship between visible top-level equipment panels, not room positions.

    ADJACENT puts member directly to anchor's right, with normal cable clearance.
    Hard relationships form disjoint directed chains. NEAR uses a relative weight
    during packing; it guarantees neither pixel distance nor global optimality.
    Multiple soft anchors and soft cycles are valid. Hard weights must stay one.
    """
    anchor: str
    member: str
    kind: TensionKind=TensionKind.NEAR
    weight: float=1.
    def __post_init__(self):
        identifier(self.anchor);identifier(self.member)
        require(self.anchor!=self.member,'Layout tension cannot reference itself')
        require(isinstance(self.kind,TensionKind),'Expected typed layout tension kind')
        number(self.weight,.01,64,'layout tension weight')
        require(self.kind is TensionKind.NEAR or self.weight==1,'Adjacent layout tensions do not take weights')
        object.__setattr__(self,'weight',float(self.weight))

    def to_dict(self):
        """Encode the presentation relationship for descriptors and view metadata."""
        return dict(anchor=self.anchor,member=self.member,kind=self.kind.value,weight=self.weight)


def validate_tensions(tensions,ids):
    require(isinstance(tensions,(tuple,list)) and len(tensions)<=128 and all(isinstance(t,LayoutTension) for t in tensions),'Expected bounded typed layout tensions')
    ids=set(ids);seen=set();following={};previous={}
    for t in tensions:
        require(t.anchor in ids and t.member in ids,'Unknown layout tension panel')
        pair=(t.anchor,t.member);require(pair not in seen,'Duplicate or conflicting layout tension');seen.add(pair)
        if t.kind is TensionKind.ADJACENT:
            require(t.anchor not in following and t.member not in previous,'Adjacent layout tensions cannot branch')
            following[t.anchor]=t.member;previous[t.member]=t.anchor
    for start in following:
        path=set();node=start
        while node in following:
            require(node not in path,'Adjacent layout tension cycle');path.add(node);node=following[node]


def decode_layout_tensions(values):
    require(isinstance(values,list) and len(values)<=128,'Expected bounded layoutTensions list')
    result=[]
    for value in values:
        record(value,('anchor','member','kind'),('weight',))
        weight=value.get('weight',1)
        require(type(weight) in (int,float,Decimal),'Expected numeric layout tension weight')
        result.append(LayoutTension(value['anchor'],value['member'],TensionKind(value['kind']),float(weight)))
    return tuple(result)


def pack_with_tensions(items,width,tensions,*,gap=75,priority=lambda key:0):
    """Pack measured rotated envelopes; return each original member's rectangle.

    Hard groups reserve their complete row footprint. Soft scoring uses actual
    member centers, not group centers. A finite greedy pass considers already
    placed anchors, balances board height and attraction, and resolves ties by
    y/x. It never changes execution order or capture coordinates.
    """
    from .performance_layout import Rect
    from .tabletop_layout import _pack
    items=tuple(items);validate_tensions(tensions,tuple(i[0] for i in items))
    if not tensions:return _pack(items,width,gap=gap,priority=priority)
    sizes={key:(w,h) for key,w,h in items};following={t.anchor:t.member for t in tensions if t.kind is TensionKind.ADJACENT}
    previous={v:k for k,v in following.items()};groups={};owners={};local={}
    for key,_,_ in items:
        if key in previous:continue
        members=[];node=key;cursor=0;height=0
        while True:
            w,h=sizes[node];members.append(node);owners[node]=key;local[node]=Rect(cursor,0,w,h)
            cursor+=w+gap;height=max(height,h)
            if node not in following:break
            node=following[node]
        require(cursor-gap<=width,'Adjacent layout group exceeds available width')
        groups[key]=(tuple(members),cursor-gap,height)
    soft=tuple(t for t in tensions if t.kind is TensionKind.NEAR)
    placed={};actual={};pending=set(groups);bottom=0
    def rank(key):
        authored=min(priority(member) for member in groups[key][0])
        anchors=[min(priority(member) for member in groups[owners[t.anchor]][0])+.5/t.weight for t in soft if owners[t.member]==key and owners[t.anchor] in placed]
        # Pack an anchored dependent before unrelated later groups can occupy
        # its useful neighborhood; this changes placement, never DSP scheduling.
        return min((authored,*anchors)),authored,key
    while pending:
        eligible=[key for key in pending if all(owners[t.anchor] in placed or owners[t.anchor]==key for t in soft if owners[t.member]==key)]
        key=min(eligible or pending,key=rank);members,w,h=groups[key]
        links=[]
        for t in soft:
            if owners[t.member]==key and t.anchor in actual:links.append((t.member,actual[t.anchor],t.weight))
            elif owners[t.anchor]==key and t.member in actual:links.append((t.anchor,actual[t.member],t.weight))
        xs={0,width-w,*[r.right+gap for r in placed.values()]};ys={0,*[r.bottom+gap for r in placed.values()]}
        for member,other,_ in links:
            own=local[member]
            xs.add(round(other.x+other.width/2-own.x-own.width/2))
            ys.add(round(other.y+other.height/2-own.y-own.height/2))
            xs.add(other.x-gap-own.width-own.x);ys.add(other.y-gap-own.height-own.y)
        candidates=[]
        for y in sorted(v for v in ys if 0<=v<=3840-h):
            for x in sorted(v for v in xs if 0<=v<=width-w):
                box=Rect(x,y,w,h)
                if any(not (box.right+gap<=r.x or r.right+gap<=box.x or box.bottom+gap<=r.y or r.bottom+gap<=box.y) for r in placed.values()):continue
                energy=0.
                for member,other,weight in links:
                    own=local[member]
                    dx=(x+own.x+own.width/2-other.x-other.width/2)/width
                    dy=(y+own.y+own.height/2-other.y-other.height/2)/width
                    energy+=weight*(dx*dx+dy*dy)
                score=(energy+.1*(max(bottom,box.bottom)/width)**2,y,x) if links else (0,y,x)
                candidates.append((score,box))
        require(bool(candidates),'Unable to pack layout tension groups within canvas')
        _,chosen=min(candidates,key=lambda candidate:candidate[0]);placed[key]=chosen;pending.remove(key);bottom=max(bottom,chosen.bottom)
        for member in members:
            own=local[member];actual[member]=Rect(chosen.x+own.x,chosen.y+own.y,own.width,own.height)
    return [(key,actual[key]) for key,_,_ in items],bottom
