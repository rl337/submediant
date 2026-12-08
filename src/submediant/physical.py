"""Physical stage blocking, patch plugs and cable routing for focused Wiggle graphs."""
import math
from functools import lru_cache
from hashlib import blake2s
import numpy as np


def _unit(rect,side,index=0,count=1):
    x,y,w,h=rect
    yy=y+h*.50 if count==1 else y+32+index*(h-40)/max(1,count-1)
    return (x if side=='left' else x+w, int(yy)),side


def _extended(p):
    (x,y),side=p
    vx,vy=_axis(side)
    return x+23*vx,y+23*vy


def _axis(side):
    if isinstance(side,tuple):
        return side
    return (-1.,0.) if side=='left' else (1.,0.)


def _vadd(a,b,scale=1.):
    return (a[0]+b[0]*scale,a[1]+b[1]*scale)


def _heading(a,b):
    dist=math.dist(a,b)
    return ((b[0]-a[0])/dist,(b[1]-a[1])/dist) if dist else (0.,0.)


def _bezier(a,b,c,d,steps):
    out=[]
    for i in range(1,steps+1):
        t=i/steps
        u=1-t
        out.append(tuple(u**3*a[j]+3*u*u*t*b[j]+3*u*t*t*c[j]+t**3*d[j]
                         for j in range(2)))
    return out


def _straight(out,b,spacing=4):
    a=out[-1]
    n=max(1,math.ceil(math.dist(a,b)/spacing))
    out.extend((a[0]+(b[0]-a[0])*i/n,a[1]+(b[1]-a[1])*i/n)
               for i in range(1,n+1))


def _route(a,b,via=(),coil=False,*,start_direction=None,end_direction=None,corner_radius=58.,lead_distance=None):
    """Tangent-aligned cubic Béziers joined by straight cable; no hard vertices.

    End directions are vectors in order of travel.  Optional slack is a real
    loop tangent to the entering and leaving portion, not a jagged spiral.
    """
    if not via and not coil:
        heading=_heading(a,b)
        if heading==(0.,0.):
            return [a,b]
        tin=start_direction or heading
        tout=end_direction or heading
        reach=max(12.,math.dist(a,b)*.43)
        return [a]+_bezier(a,_vadd(a,tin,reach),_vadd(b,tout,-reach),b,
                           max(34,math.ceil(math.dist(a,b)/2)))
    points=[a,*via,b]
    lead=min(29.,max(14.,math.dist(a,b)*.14)) if lead_distance is None else lead_distance
    if start_direction:
        points.insert(1,_vadd(a,start_direction,lead))
    if end_direction:
        points.insert(-1,_vadd(b,end_direction,-lead))
    points=[p for i,p in enumerate(points) if not i or p!=points[i-1]]
    out=[a]
    spans=[]
    for x,y,z in zip(points,points[1:],points[2:]):
        vin,vout=_heading(x,y),_heading(y,z)
        back=min(corner_radius,math.dist(x,y)*.44)
        onward=min(corner_radius,math.dist(y,z)*.44)
        pre,post=_vadd(y,vin,-back),_vadd(y,vout,onward)
        spans.append((pre,_vadd(pre,vin,back*.61),_vadd(post,vout,-onward*.61),post))
    # Coil uses the first sufficiently long straight after any plug lead.
    legs=[(a if i==0 else spans[i-1][-1],span[0]) for i,span in enumerate(spans)]
    legs.append((spans[-1][-1] if spans else a,b))
    distances=[math.dist(*leg) for leg in legs]
    coil_leg=max(range(len(legs)),key=lambda i:distances[i]) if coil else -1
    for i,(_,target) in enumerate(legs):
        if i==coil_leg and distances[i]>1.:
            x,y=out[-1]
            mid=((x+target[0])/2,(y+target[1])/2)
            _straight(out,mid)
            vx,vy=_heading(mid,target)
            inward=-1 if mid[1]>555 else 1
            radius=24
            for j in range(1,65):
                t=2*math.pi*j/64
                dr=radius*math.sin(t)
                side=inward*radius*(1-math.cos(t))
                out.append((mid[0]+vx*dr-vy*side,mid[1]+vy*dr+vx*side))
            out[-1]=mid
        _straight(out,target)
        if i<len(spans):
            x,c1,c2,y=spans[i]
            count=max(33,math.ceil((math.dist(x,c1)+math.dist(c1,c2)+math.dist(c2,y))/2))
            out.extend(_bezier(x,c1,c2,y,count))
    return out


def cable_path(start_port,end_port,via=(),coil=False,*,bend_radius=58.):
    """Generate an immutable path exiting and entering the actual plugs."""
    return _cached_path(start_port,end_port,tuple(via),coil,bend_radius)


@lru_cache(maxsize=1024)
def _cached_path(start_port,end_port,via,coil,bend_radius):
    # A left-side plug points left as we leave it, but right as we enter it.
    start=_axis(start_port[1])
    direction=_axis(end_port[1])
    end=(-direction[0],-direction[1])
    return tuple(_route(_extended(start_port),_extended(end_port),via,coil,
                        start_direction=start,end_direction=end,corner_radius=bend_radius))


_RUBBER_JACKETS=(
    "#6e3c37",  # oxblood
    "#77613c",  # ochre
    "#526043",  # faded olive
    "#5a4964",  # plum
    "#7b4939",  # rust
)
_COOL_JACKETS=("#633941","#7b6548","#4d635c","#594c68","#704f40")


@lru_cache(maxsize=256)
def _jacket_index(a,b):
    token=f"{a[0]:.2f},{a[1]:.2f}>{b[0]:.2f},{b[1]:.2f}".encode("ascii")
    return int.from_bytes(blake2s(token,digest_size=2).digest(),"big")%len(_RUBBER_JACKETS)


def cable_jacket(path,tube):
    """Individual jacket rubber color, stable across frames and independent of gain."""
    palette=_RUBBER_JACKETS if tube else _COOL_JACKETS
    return palette[_jacket_index(tuple(path[0]),tuple(path[-1]))]


def _cable(d,path,tube,color,live,start,*,jacket=None):
    from PIL import ImageColor
    shadow=[(x+3,y+6) for x,y in path]
    edge='#211b17' if tube else '#121a20'
    main=ImageColor.getrgb(jacket or cable_jacket(path,tube))
    sheen=tuple((3*c+w)//4 for c,w in zip(main,(182,156,127) if tube else (144,165,178)))
    d.line(shadow,fill='#34312b' if tube else '#48484b',width=8,joint='curve')
    d.line(path,fill=edge,width=7,joint='curve')
    d.line(path,fill=main,width=5,joint='curve')
    d.line([(x,y-1) for x,y in path],fill=sheen,width=1,joint='curve')
    if live>.09:
        x,y=path[(start//230)%len(path)]
        d.ellipse((x-2,y-2,x+2,y+2),fill=color)


def _plug(d,p,tube,accent,active):
    (x,y),side=p; sign=-1 if side=='left' else 1
    # jack, exposed quarter-inch tip/shaft, insulating ring, metal barrel and strain relief
    d.ellipse((x-6,y-6,x+6,y+6),fill='#211d18',outline='#b19a79' if tube else '#8d969b',width=2)
    def section(n,m,r,body,edge=None):
        if isinstance(side,tuple):
            vx,vy=side
            d.polygon([(x+t*vx-q*vy,y+t*vy+q*vx) for t,q in ((n,-r),(m,-r),(m,r),(n,r))],fill=body,outline=edge)
            return
        a,b=sorted((x+n*sign,x+m*sign))
        d.rounded_rectangle((a,y-r,b,y+r),radius=1,fill=body,outline=edge)
    section(1,7,2,'#dbccb5' if tube else '#d0d7df')
    section(5,6,2,'#2b2927')
    section(7,16,4,'#9d8869' if tube else '#83939f','#d7c2a4' if tube else '#c8d6de')
    section(15,23,3,'#40352d' if tube else '#252c35')
    if isinstance(side,tuple):
        vx,vy=side
        d.line([(x+t*vx+2*vy,y+t*vy-2*vx) for t in (8,14)],fill='#f2ddbc')
    else:
        d.line((x+8*sign,y-2,x+14*sign,y-2),fill='#f2ddbc' if tube else '#ecf6fb')
    if active:
        d.ellipse((x-3,y-3,x+3,y+3),outline=accent,width=1)


_PASS=('bus','damped','box','sub','invert','withoutSub','roomTone','roomReturn')
_ROOM_LAYOUT={
    'bus':(61,134,130,102), 'damped':(250,104,135,104), 'box':(446,129,135,104),
    'sub':(650,68,137,99), 'invert':(618,248,134,103), 'withoutSub':(842,115,140,105),
    'roomTone':(1030,165,171,113), 'delay-bank':(671,364,415,164), 'roomReturn':(435,380,148,138),
    'master':(211,366,150,126), 'monitor':(353,565,711,123),
}
# Deep cases are placed before cables are calculated, keeping the actual
# external plugs and route tangents in sync with their physical enclosures.
_ATOM_ROOM_LAYOUT={
    'bus':(42,127,152,126), 'damped':(236,84,156,126), 'box':(437,123,151,124),
    'sub':(641,45,150,122), 'invert':(609,235,157,119), 'withoutSub':(832,92,155,129),
    'roomTone':(1031,155,176,130), 'delay-bank':(664,369,424,171), 'roomReturn':(419,384,166,145),
    'master':(184,385,155,132), 'monitor':(348,565,716,125),
}


def atomcore_room_layout():
    """Case positions are independent from the frame sample clock."""
    from .rig_geometry import stagger_devices
    return dict(zip(_ATOM_ROOM_LAYOUT,stagger_devices(
        _ATOM_ROOM_LAYOUT.values(),_ATOM_ROOM_LAYOUT,
        x_jitter=11,y_jitter=13,min_gap=7,bounds=(23,30,1231,672))))


def atomcore_pedal_zones(box, has_controls):
    """Reserve separate mechanical knob and needle areas on one faceplate."""
    x,y,w,h=box
    if w<44 or h<47:
        return None,None
    cx,cw=x+11,w-22
    if not has_controls or h<78 or cw<48:
        return None,(cx,y+27,cw,h-37)
    # The 5 px gap keeps the raised brass plate below the meter glass.
    ctl=min(44,max(30,(h-29)//2))
    remaining=h-39-ctl
    return (cx,y+h-8-ctl,cw,ctl),((cx,y+26,cw,remaining) if remaining>=15 else None)


_ROOM_NAMES={
    'bus':'SEND / INPUT','damped':'DAMPER','box':'CABINET EQ','sub':'BASS EXTRACTION',
    'invert':'POLARITY DRIVER','withoutSub':'MULTIPLIER','roomTone':'ROOM MIXER',
    'roomReturn':'RETURN MIXER','delay-bank':'EIGHT-TAP DELAY','master':'MASTER MIXER',
}


def room_wiring(nodes, layout=None, socket=None):
    """Fold delay nodes into one enclosure without folding their graph edges."""
    layout=_ROOM_LAYOUT if layout is None else layout
    port_at=socket or (lambda k,*args:_unit(layout[k],*args))
    delays=sorted(k for k,n in nodes.items() if n['op']=='delay')
    records=[]
    return_ports=list(nodes['roomReturn']['inputs'])
    for dest,n in nodes.items():
        for i,(port,src) in enumerate(n['inputs'].items()):
            if src not in nodes:
                continue
            if dest in delays:
                tap=delays.index(dest)
                a=port_at(src,'right',tap,len(delays))
                b=port_at('delay-bank','right',tap,len(delays))
                if layout is _ROOM_LAYOUT:
                    via=((1248-tap*3,290+tap*2),(1187-tap*6,b[0][1]))
                else:
                    via=((1257+tap*2,301+tap*5),(1190-tap*6,b[0][1]))
            elif src in delays:
                tap=delays.index(src)
                a=port_at('delay-bank','left',tap,len(delays))
                b=port_at(dest,'right',i,len(return_ports))
                via=()
            else:
                a=port_at(src,'right')
                b=port_at(dest,'left',i,len(n['inputs']))
                via={
                    ('damped','roomTone'):((415,258),(478,277),(965,257)),
                    ('box','roomTone'):((632,237),(786,248),(960,238)),
                    ('invert','withoutSub'):((798,281),(806,212)),
                }.get((src,dest),())
            records.append((src,dest,port,a,b,via))
    return delays,records


def draw_rig(board,start,stop,helpers):
    from .materials import floor
    from .rig_controls import controls_for, paint_controls
    from .analog_face import paint_face_analog, paint_analog_meter
    font,scope,meter,spectral,tube,amp,_slice,timecode,columns=helpers
    tube_mode=board.tube
    def substrate():
        return floor((1280,720),tube_mode)
    if not hasattr(board,'_floor'):
        board._floor=substrate()
    im=board._floor.copy()
    key,parts=board._components(start,stop)
    shown={q.node['id']:q for q in parts}
    nodes={name:q.node for name,q in shown.items()}
    values={name:_slice(q.samples,q.start_frame,start,stop) for name,q in shown.items()}
    sig={name:_slice(a,board.trace.start_frame,start,stop) for name,a in board.trace.signals.items()}
    room=all(n in nodes for n in _PASS) and len([n for n in nodes.values() if n['op']=='delay'])==8
    from .rig_geometry import CaseLayers, stagger_devices
    if room:
        if tube_mode:
            boxes=atomcore_room_layout()
        else:
            boxes=_ROOM_LAYOUT

    else:
        delays=[]
        boxes=columns(list(nodes.values()),(40,70,1192,400))
        boxes=dict(zip(boxes,stagger_devices(list(boxes.values()),list(boxes),
                                 x_jitter=7,y_jitter=14,min_gap=4,bounds=(25,55,1225,435))))
        boxes.update(master=(187,502,150,100),monitor=(430,552,690,125))
    layers=CaseLayers(im,boxes,tube_mode)
    def port_at(k,*args):
        return layers.socket(k,_unit(boxes[k],*args))
    if room:
        delays,records=room_wiring(nodes,boxes,port_at)
    else:
        records=[]
        for dst,n in nodes.items():
            for i,(port,src) in enumerate(n['inputs'].items()):
                if src in boxes:
                    records.append((src,dst,port,port_at(src,'right'),
                                    port_at(dst,'left',i,len(n['inputs'])),()))
    color={n:board.colors[i%len(board.colors)] for i,n in enumerate(nodes)}
    color.update(music=board.colors[0],drums=board.colors[1],room=board.colors[2],output=board.colors[3])
    wiring=[(src,a,b,via,False) for src,_,_,a,b,via in records]
    # The wet return is only one contribution; the instrument monitor is driven by actual post-gain output.
    wet_input=port_at('master','right',0,3)
    if room:
        wiring.append(('room',port_at('roomReturn','left'),wet_input,
                       () if tube_mode else ((407,430),),False))
    feed_labels=[]
    for i,ch in enumerate(('music','drums'),1):
        b=port_at('master','left',i-1,2)
        a=((42,b[0][1]-135+66*i),'right')
        feed_labels.append(((21,a[0][1]-25),ch.upper()+' FEED'))
        wiring.append((ch,a,b,((105,b[0][1]-75+29*i),(145,b[0][1]-9)),True))
    a=port_at('master','right',2,3); b=port_at('monitor','left')
    out_via=((401,538),(329,553),(294,578),(298,b[0][1])) if tube_mode else ((408,511),(377,549),(311,581))
    wiring.append(('output',a,b,out_via,True))
    # Paint on the floor before placing any shadows, cables, or controls.
    d=board.drawing(im)
    from .chalk import painter_tape_label, tape_label
    label_feed=painter_tape_label if tube_mode else tape_label
    for xy,label in feed_labels:
        label_feed(d,xy,label,size=12)
    for name in boxes:
        layers.shadow(name)
    d=board.drawing(im)
    empty=np.empty(0,dtype=np.int32)
    for src,a,b,via,coil in wiring:
        level=amp(values.get(src,sig.get(src,empty)))
        _cable(d,cable_path(a,b,via,coil),tube_mode,color.get(src,board.ink),level,start)
    for name,box in boxes.items():
        x,y,w,h=box
        kind='bank' if name=='delay-bank' else 'monitor' if name=='monitor' else 'pedal'
        display=(x+12,y+30,w-24,max(3,h-41))
        if tube_mode and kind!='monitor':
            display=None
        layer,d=layers.begin(name)
        d=board.drawing(layer)
        board.artwork.panel(layer,board.skin_definition,box)
        if display:d.symbol(display,'readout')
        if w<18 or h<18:
            layers.end(name)
            continue
        if name=='monitor':
            d.text((x+19,y+8),'CRT SIGNAL MONITOR' if tube_mode else 'OUTPUT MONITOR',font=font(12,True),fill=board.ink)
            d.text((x+w-17,y+8),timecode(start)+'  |  PCM',anchor='ra',font=font(11),fill=board.faint)
            d.text((x+22,y+37),board.title[:53],font=font(12,True),fill=board.faint)
            if tube_mode:
                from .crt import paint_crt_monitor
                origin=board.trace.start_frame
                history=_slice(board.trace.signals.get('output',empty),origin,max(origin,stop-4096),stop)
                paint_crt_monitor(d,(x+24,y+55,w-48,h-62),history,font=font)
            else:
                scope(d,(x+24,y+58,w-48,h-73),sig.get('output',empty),board.colors[0])
        elif name=='master':
            d.text((x+11,y+8),'MASTER MIXER',font=font(12,True),fill=board.ink)
            for i,ch in enumerate(('music','drums','room','output')):
                if tube_mode:
                    cw=(w-22)//2; row=(h-33)//2
                    bx=x+11+i%2*cw; by=y+24+i//2*row
                    paint_analog_meter(d,(bx,by,cw-4,row-4),amp(sig.get(ch,empty)),ch.upper(),font=font)
                else:
                    y1=y+38+i*17
                    d.text((x+20,y1),ch.upper(),font=font(9,True),fill=color[ch])
                    d.rectangle((x+69,y1+2,x+69+int(63*amp(sig.get(ch,empty))),y1+6),fill=color[ch])
        elif name=='delay-bank':
            d.text((x+15,y+8),'EIGHT-TAP DELAY  /  TRUE I/O',font=font(13,True),fill=board.ink)
            for i,node in enumerate(delays):
                yy=_unit(box,'left',i,len(delays))[0][1]
                c=color[node]; out=values.get(node,empty); g=board._level(('bank',node),out)
                if tube_mode:
                    cw=(w-42)//4
                    bx=x+21+(i%4)*cw; by=y+34+i//4*61
                    paint_face_analog(d,(bx,by,cw-7,52),nodes[node],g,label=f'TAP {i+1:02}',font=font)
                else:
                    d.text((x+12,yy),f"{nodes[node]['params']['delayMs']:>3} ms",font=font(10),anchor='lm',fill=board.faint)
                    spectral(d,(x+72,yy-5,w-101,10),out,c,('bank',node))
        elif name in nodes:
            c=color[name]; n=nodes[name]
            label=_ROOM_NAMES.get(name,n['op'].upper())
            d.text((x+9,y+9),label[:max(1,(w-14)//7)],font=font(11,True),fill=board.ink)
            if tube_mode:
                knobs,meter_box=atomcore_pedal_zones(box,bool(controls_for(n)))
                g=board._level(('pedal',name),values[name])
                if knobs:
                    paint_face_analog(d,knobs,n,g,label='',font=font)
                if meter_box:
                    paint_analog_meter(d,meter_box,g,font=font)
            elif h>=46 and w>=58:
                arg=''
                p=n['params']
                if 'frequencyMilliHz' in p:arg=f"{p['frequencyMilliHz']/1000:g} Hz"
                elif 'alphaMilli' in p:arg=f"DAMP {p['alphaMilli']/1000:.3f}"
                elif 'attackMs' in p:arg=f"A {p['attackMs']} R {p['releaseMs']} ms"
                elif 'delayMs' in p:arg=f"{p['delayMs']} ms"
                elif 'semitones' in p:arg=f"{p['semitones']:+d} st"
                knobs=w>=99 and h>=79 and bool(controls_for(n))
                if knobs:
                    paint_controls(d,(x+11,y+h-30,w-22,26),n,tube_mode,font)
                elif arg:
                    d.text((x+13,y+h-21),arg,font=font(9),fill=board.faint)
                g=board._level(('pedal',name),values[name])
                chart=(x+18,y+31,max(4,w-36),max(7,h-66))
                if n['op'] in ('sine','square','sawtooth','triangle','envelope','transport','delay','lowpass'):
                    if n['op'] in ('delay','lowpass'):
                        origin=next(iter(n['inputs'].values()),None)
                        if origin in values:scope(d,chart,values[origin],board.edge)
                    scope(d,chart,values[name],c)
                    if n['op'] in ('transport','envelope'):
                        nt=shown[name]
                        dur=max(1,n['params'].get('durationMs',0)*24 or nt.source_offset_frames+len(nt.samples))
                        pos=np.clip((start-nt.origin_frame)/dur,0,1)
                        cx,cy,cw,ch=chart
                        d.line((cx+cw*pos,cy,cx+cw*pos,cy+ch),fill=c,width=1)
                else:spectral(d,chart,values[name],c,('pedal',name))
        layers.end(name)
    d=board.drawing(im)
    done=set()
    for src,a,b,_,_ in wiring:
        level=amp(values.get(src,sig.get(src,empty)))
        for p in (a,b):
            if p not in done:
                _plug(d,p,tube_mode,color.get(src,board.ink),level>.09)
                done.add(p)
    return im
