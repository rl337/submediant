"""Deterministic, off-grid placement for tabletop patch equipment."""
from hashlib import blake2s


def _overlaps(left, right, gap):
    x,y,w,h=left
    u,v,a,b=right
    return x+w+gap>u and u+a+gap>x and y+h+gap>v and v+b+gap>y


def stagger_devices(boxes, keys, *, x_jitter=10, y_jitter=19, min_gap=11, bounds=None):
    """Nudge case positions without touching their shape or socket geometry.

    Coordinates and bounds are (x, y, width, height). Unplaced base boxes
    remain reserved, so a valid base layout stays valid after staggering.
    Plugs should be recomputed from the returned boxes, and route corridors
    should leave the specified maximum displacement as clearance.
    """
    boxes=[tuple(box) for box in boxes]
    keys=list(keys)
    if len(keys)!=len(boxes):
        raise ValueError('Each case needs one stable placement key')
    if any(type(n) is not int or n<0 for n in (x_jitter,y_jitter,min_gap)):
        raise ValueError('Offsets and clearance must be nonnegative integers')
    moved=[]
    for i,((x,y,w,h),key) in enumerate(zip(boxes,keys)):
        fingerprint=blake2s(str(key).encode('utf-8'),digest_size=4).digest()
        magnitude_x=(4+fingerprint[0]%5)*x_jitter//8
        magnitude_y=(5+fingerprint[1]%4)*y_jitter//8
        dx=magnitude_x * (1 if fingerprint[2]&1 else -1)
        dy=magnitude_y * (1 if (i+fingerprint[3]//85)%2 else -1)
        candidates=((dx,dy),(-dx,dy),(dx//2,dy),(-dx//2,dy),
                    (0,dy),(0,-dy),(dx,dy//2),(dx,0),(0,0))
        choice=boxes[i]
        for ex,ey in candidates:
            test=(x+ex,y+ey,w,h)
            if bounds is not None:
                b,u,a,d=bounds
                if not (b<=test[0] and u<=test[1] and test[0]+w<=b+a and test[1]+h<=u+d):
                    continue
            if any(_overlaps(test,previous,min_gap) for previous in moved):
                continue
            if any(_overlaps(test,next_box,min_gap) for next_box in boxes[i+1:]):
                continue
            choice=test
            break
        moved.append(choice)
    return moved


def rotate_point(point, center, angle):
    """Pillow angle convention: positive turns counterclockwise in the image."""
    from math import cos, radians, sin
    c,s=cos(radians(angle)),sin(radians(angle))
    x,y=point[0]-center[0],point[1]-center[1]
    return center[0]+x*c+y*s,center[1]-x*s+y*c


def center_of(box):
    x,y,w,h=box
    return x+w/2,y+h/2


def rotated_bounds(box, angle):
    x,y,w,h=box
    points=[rotate_point(p,center_of(box),angle) for p in ((x,y),(x+w,y),(x+w,y+h),(x,y+h))]
    xx,yy=zip(*points)
    return min(xx),min(yy),max(xx)-min(xx),max(yy)-min(yy)


def case_angles(boxes, *, bounds=(5,5,1270,710), gap=6):
    """Fit stable alternating tilts against other cases and the image boundary."""
    placed={}
    x,y,w,h=bounds
    entries=list(boxes.items())
    for i,(key,box) in enumerate(entries):
        turn=4.5+blake2s(str(key).encode(),digest_size=1).digest()[0]%4
        sign=1 if i%2 else -1
        others=[rotated_bounds(q,placed[k]) for k,q in entries[:i]]+[q for k,q in entries[i+1:]]
        chosen=0
        for a in (sign*turn,sign*turn*.7,sign*turn*.5,sign*turn*.3,-sign*turn*.4,sign,-sign,0):
            b=rotated_bounds(box,a)
            if x<=b[0] and y<=b[1] and b[0]+b[2]<=x+w and b[1]+b[3]<=y+h and not any(_overlaps(b,o,gap) for o in others):
                chosen=a
                break
        placed[key]=chosen
    return placed


def rotate_port(port, box, angle):
    if not angle:
        return port
    point,side=port
    return rotate_point(point,center_of(box),angle),rotate_point((-1.,0.) if side=='left' else (1.,0.),(0,0),angle)


class CaseLayers:
    """Render shell and all controls in one rotated coordinate system."""
    def __init__(self,image,boxes,tube):
        from PIL import Image
        self.image=image
        self.boxes=boxes
        self.tube=tube
        self.angles=case_angles(boxes) if tube else dict.fromkeys(boxes,0)
        self.layer=Image.new('RGBA',image.size) if tube else image

    def socket(self,key,port):
        return rotate_port(port,self.boxes[key],self.angles[key])

    def begin(self,key):
        from PIL import ImageDraw
        return self.layer,ImageDraw.Draw(self.layer)

    def extent(self,key,extra=0):
        x,y,w,h=self.boxes[key];angle=self.angles[key]
        pad=extra+18+round(max(w,h)*abs(angle)/100)
        return (x-pad,y-pad,x+w+pad,y+h+pad)

    def end(self,key, *, extra=0):
        from PIL import Image
        if not self.tube:
            return
        x,y,w,h=self.boxes[key]
        angle=self.angles[key]
        ext=self.extent(key,extra)
        cut=self.layer.crop(ext)
        if angle:
            cut=cut.rotate(angle,resample=Image.Resampling.BICUBIC)
        self.image.paste(cut,ext[:2],cut)
        self.layer.paste(0,(0,0,*self.layer.size))

    def shadow(self,key):
        from .materials import paint_shadow, _shadow_mask
        if not self.tube:
            paint_shadow(self.image,self.boxes[key],False)
            return
        from PIL import Image
        x,y,w,h=self.boxes[key]
        if w<4 or h<4:
            return
        mask=_shadow_mask(w,h,True)
        shaded=Image.new('RGBA',mask.size,(24,20,16))
        shaded.putalpha(mask)
        self.layer.paste(shaded,(x-14,y-14))
        self.end(key,extra=26)


from dataclasses import dataclass

@dataclass(frozen=True)
class ModulePose:
    key: str
    box: tuple[int,int,int,int]
    angle: float

    def __post_init__(self):
        from math import isfinite
        if not isinstance(self.key,str) or not self.key or not isinstance(self.box,tuple) or len(self.box)!=4:
            raise ValueError('Invalid module pose')
        if not all(type(v) is int and 0<=v<=3840 for v in self.box) or min(self.box[2:])<1:
            raise ValueError('Invalid module rectangle')
        if type(self.angle) not in (int,float) or not isfinite(self.angle) or abs(self.angle)>8:
            raise ValueError('Invalid module angle')

    def point(self,point): return rotate_point(point,center_of(self.box),self.angle)
    def port(self,port): return rotate_port(port,self.box,self.angle)
    @property
    def bounds(self): return rotated_bounds(self.box,self.angle)
    @property
    def polygon(self):
        x,y,w,h=self.box
        return tuple(self.point(p) for p in ((x,y),(x+w,y),(x+w,y+h),(x,y+h)))
