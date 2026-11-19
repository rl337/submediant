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
