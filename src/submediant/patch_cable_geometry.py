"""Fixed hanging terminal bends and distance-based schematic dashes."""
from math import hypot,sin,cos,pi
from .physical import _axis,_extended,_straight
from .component_model import number,require


def terminal_turn(port,escape,radius,continuation=8.,*,toward=None,alternate=False):
    """Construct from jack outward; callers reverse the destination terminal.

    Prefer the adjoining span when it lies clearly to one side. Same-height
    horizontal jacks default down; vertical jacks default laterally right.
    """
    number(radius,6,24,'terminal bend radius');number(continuation,4,24,'terminal continuation')
    axis=_axis(port[1]);length=hypot(*axis);require(abs(length-1)<1e-6,'Terminal normal must be unit length')
    vx,vy=axis;nx,ny=-vy,vx
    if ny<-1e-9 or abs(ny)<=1e-9 and nx<0:nx,ny=-nx,-ny
    tip=_extended(port)
    if toward is not None and (toward[0]-tip[0])*nx+(toward[1]-tip[1])*ny<-(radius+continuation):nx,ny=-nx,-ny
    if alternate:nx,ny=-nx,-ny
    distance=(escape[0]-tip[0])*vx+(escape[1]-tip[1])*vy
    axial=max(6.,distance-radius);bend=(tip[0]+vx*axial,tip[1]+vy*axial)
    points=[tip];_straight(points,bend)
    for j in range(1,25):
        t=pi*j/48
        points.append((bend[0]+radius*vx*sin(t)+radius*nx*(1-cos(t)),bend[1]+radius*vy*sin(t)+radius*ny*(1-cos(t))))
    end=points[-1];_straight(points,(end[0]+nx*continuation,end[1]+ny*continuation))
    return tuple(points),(nx,ny)


def dashed_runs(path,dash=10.,gap=7.,terminal=8.):
    """Carry dash phase across vertices; finish at the plug rather than mid-gap."""
    require(len(path)>=2 and dash>0 and gap>0 and terminal>=0,'Invalid dashed path')
    result=[];current=[];draw=True;remaining=dash
    for a,b in zip(path,path[1:]):
        length=hypot(b[0]-a[0],b[1]-a[1])
        if length<1e-10:continue
        offset=0.
        while offset<length-1e-10:
            count=min(remaining,length-offset)
            p=(a[0]+(b[0]-a[0])*offset/length,a[1]+(b[1]-a[1])*offset/length)
            q=(a[0]+(b[0]-a[0])*(offset+count)/length,a[1]+(b[1]-a[1])*(offset+count)/length)
            if draw:
                if not current:current=[p]
                current.append(q)
            elif current:result.append(tuple(current));current=[]
            offset+=count;remaining-=count
            if remaining<=1e-10:
                if draw and current:result.append(tuple(current));current=[]
                draw=not draw;remaining=dash if draw else gap
    if current:result.append(tuple(current))
    if terminal:
        tail=[path[-1]];left=terminal
        for b,a in zip(reversed(path[1:]),reversed(path[:-1])):
            length=hypot(b[0]-a[0],b[1]-a[1])
            if length<1e-10:continue
            if length>=left:
                tail.append((b[0]+(a[0]-b[0])*left/length,b[1]+(a[1]-b[1])*left/length));break
            tail.append(a);left-=length
        result.append(tuple(reversed(tail)))
    return tuple(result)
