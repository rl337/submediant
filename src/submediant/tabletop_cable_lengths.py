"""Standard-length loose cables with tangent-aligned, visibly nested coils."""
from dataclasses import dataclass
from math import hypot,pi,sin,cos,ceil
from .component_model import number,integer,require

@dataclass(frozen=True)
class CablePolicy:
    metres: tuple[float,...]=(1.,2.,3.,5.,*(float(n) for n in range(10,305,5)))
    pixels_per_metre: float=100.
    bend_radius: float=58.
    tolerance_pixels: float=.3
    minimum_coil_radius: float=12.
    maximum_coil_radius: float=36.
    preferred_coil_radius: float=24.
    maximum_coil_turns: int=12
    drape_pixels: float=6.
    coil_aspect: float=.9
    terminal_radius: float=14.
    terminal_continuation: float=8.
    def __post_init__(self):
        object.__setattr__(self,'metres',tuple(self.metres))
        require(bool(self.metres) and tuple(sorted(set(self.metres)))==self.metres,'Cable lengths must be positive, unique and ordered')
        for m in self.metres:number(m,.1,1000,'nominal cable metres')
        number(self.pixels_per_metre,10,1000,'illustrative pixels per metre')
        number(self.bend_radius,6,80,'cable bend radius')
        number(self.tolerance_pixels,.01,1,'cable length tolerance')
        number(self.minimum_coil_radius,8,64,'minimum coil radius')
        number(self.maximum_coil_radius,self.minimum_coil_radius,96,'maximum coil radius')
        number(self.preferred_coil_radius,self.minimum_coil_radius,self.maximum_coil_radius,'preferred coil radius')
        integer(self.maximum_coil_turns,1,16,'maximum coil turns')
        number(self.drape_pixels,0,12,'gentle cable drape')
        number(self.coil_aspect,.8,1.,'coil oval aspect')
        number(self.terminal_radius,6,24,'terminal bend radius')
        number(self.terminal_continuation,4,24,'terminal continuation')


def path_length(path):return sum(hypot(b[0]-a[0],b[1]-a[1]) for a,b in zip(path,path[1:]))


def straight_runs(path):
    result=[]
    for point in path:
        if result and hypot(point[0]-result[-1][0],point[1]-result[-1][1])<1e-7:continue
        if len(result)>=2:
            a,b=result[-2:];u=(b[0]-a[0],b[1]-a[1]);v=(point[0]-b[0],point[1]-b[1])
            if abs(u[0]*v[1]-u[1]*v[0])<1e-7 and u[0]*v[0]+u[1]*v[1]>0:result[-1]=point;continue
        result.append(point)
    return tuple(result)


def draped_path(path,amount):
    """Two gentle cubic spans retain endpoint tangents and all corner vertices."""
    from .physical import _bezier
    result=[path[0]]
    for a,b in zip(path,path[1:]):
        length=hypot(b[0]-a[0],b[1]-a[1])
        if length<64 or not amount:result.append(b);continue
        vx,vy=(b[0]-a[0])/length,(b[1]-a[1])/length
        nx,ny=-vy,vx
        # Canonical screen direction: reversing traversal must not flip the sag.
        if (ny if abs(vx)>=abs(vy) else nx)<0:nx,ny=-nx,-ny
        sag=amount*min(1.,length/200.)
        mid=((a[0]+b[0])/2+nx*sag,(a[1]+b[1])/2+ny*sag);reach=length/6
        c1=(a[0]+vx*reach,a[1]+vy*reach);c2=(mid[0]-vx*reach,mid[1]-vy*reach)
        steps=max(12,ceil(length/8))
        result.extend(_bezier(a,c1,c2,mid,steps))
        c1=(mid[0]+vx*reach,mid[1]+vy*reach);c2=(b[0]-vx*reach,b[1]-vy*reach)
        result.extend(_bezier(mid,c1,c2,b,steps))
    return tuple(result)


def coil_polygon(radius,turns,aspect):
    """One fixed polygon construction, linear in radius, with a shared tangent."""
    result=[(0.,0.)]
    for turn in range(turns):
        r=radius*(1+.22*turn);oval=aspect*(.98+.02*cos(turn*1.7))
        for j in range(1,65):
            t=2*pi*j/64
            result.append((r*sin(t),r*oval*(1-cos(t))))
        result[-1]=(0.,0.)
    return tuple(result)


def feeder_paths(path,index,fraction,drape):
    a,b=path[index:index+2];length=hypot(b[0]-a[0],b[1]-a[1])
    axis=((b[0]-a[0])/length,(b[1]-a[1])/length)
    mid=(a[0]+fraction*(b[0]-a[0]),a[1]+fraction*(b[1]-a[1]))
    # Construct each feeder with zero normal slope at this explicit insertion
    # point. Off-center coils therefore share its actual tangent exactly.
    left=draped_path((*path[:index+1],mid),drape)
    right=draped_path((mid,*path[index+1:]),drape)
    return left,right,axis


def join_coil(left,right,axis,polygon,side):
    mid=left[-1];vx,vy=axis
    loop=tuple((mid[0]+vx*x-vy*side*y,mid[1]+vy*x+vx*side*y) for x,y in polygon[1:])
    return (*left,*loop,*right[1:])


def coiled_path(path,index,fraction,radius,turns,side,*,drape=0.,aspect=1.):
    left,right,axis=feeder_paths(path,index,fraction,drape)
    return join_coil(left,right,axis,coil_polygon(radius,turns,aspect),side)


def sampled_path(path):
    # The dashed musical-wire painter relies on bounded sample spacing, just
    # like the original physical cable primitive. Coalescing is for fitting only.
    from .physical import _straight
    result=[path[0]]
    for point in path[1:]:
        _straight(result,point,spacing=4);result[-1]=point
    return tuple(result)


def fit_cable(path,policy,accept,*,prefix=(),suffix=()):
    """Fit gentle feeders and oval coils to the actual painted stock length."""
    path=straight_runs(path)
    require(not prefix or prefix[-1]==path[0],'Terminal prefix does not meet cable body')
    require(not suffix or suffix[0]==path[-1],'Terminal suffix does not meet cable body')
    fixed_length=path_length(prefix)+path_length(suffix)
    def assembled(body):return (*prefix,*(body[1:] if prefix else body),*(suffix[1:] if suffix else ()))
    base=path_length(path)+fixed_length
    segments=sorted((i for i in range(len(path)-1) if hypot(path[i+1][0]-path[i][0],path[i+1][1]-path[i][1])>=2*policy.minimum_coil_radius+4),key=lambda i:-hypot(path[i+1][0]-path[i][0],path[i+1][1]-path[i][1]))
    unit={n:coil_polygon(1.,n,policy.coil_aspect) for n in range(1,policy.maximum_coil_turns+1)}
    units={n:path_length(p) for n,p in unit.items()};feeders={}
    drapes=tuple(dict.fromkeys((policy.drape_pixels,-policy.drape_pixels,policy.drape_pixels/2,-policy.drape_pixels/2,0.)))
    for metres in policy.metres:
        target=metres*policy.pixels_per_metre
        if target<base-policy.tolerance_pixels:continue
        # The catalogue is finite; draped feeders also contribute stored length.
        for drape in drapes:
            plain=assembled(sampled_path(draped_path(path,drape)))
            if abs(path_length(plain)-target)<=policy.tolerance_pixels and accept(plain):return plain,metres,0
            choices=[]
            for rank,index in enumerate(segments):
                a,b=path[index:index+2];length=hypot(b[0]-a[0],b[1]-a[1])
                for position,fraction in enumerate((.5,.3,.7)):
                    key=(index,fraction,drape)
                    if key not in feeders:
                        left,right,axis=feeder_paths(path,index,fraction,drape)
                        feeders[key]=(left,right,axis,path_length(left)+path_length(right)+fixed_length) if accept(assembled(sampled_path((*left,*right[1:])))) else None
                    if feeders[key] is None:continue
                    left,right,axis,feeder_length=feeders[key];excess=target-feeder_length
                    if excess<=0:continue
                    for turns,unit_length in units.items():
                        radius=excess/unit_length;outer=radius*(1+.22*(turns-1))
                        if radius<policy.minimum_coil_radius or outer>policy.maximum_coil_radius:continue
                        if min(fraction,1-fraction)*length<outer+2:continue
                        choices.append((abs(outer-policy.preferred_coil_radius),rank,position,turns,radius,key))
            for _,_,_,turns,radius,key in sorted(choices):
                left,right,axis,_=feeders[key]
                polygon=tuple((radius*x,radius*y) for x,y in unit[turns])
                for side in (1,-1):
                    result=assembled(sampled_path(join_coil(left,right,axis,polygon,side)))
                    if abs(path_length(result)-target)<=policy.tolerance_pixels and accept(result):return result,metres,turns
    raise ValueError('No standard cable and coil fit this unobstructed route')
