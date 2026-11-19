"""Physical stage blocking, patch plugs and cable routing for focused Wiggle graphs."""
import math
import numpy as np


def _unit(rect,side,index=0,count=1):
    x,y,w,h=rect
    yy=y+h*.50 if count==1 else y+32+index*(h-40)/max(1,count-1)
    return (x if side=='left' else x+w, int(yy)),side


def _extended(p):
    (x,y),side=p
    return (x+(-23 if side=='left' else 23),y)


def _quad(a,b,c):
    return [((1-t)**2*a[0]+2*(1-t)*t*b[0]+t*t*c[0],
             (1-t)**2*a[1]+2*(1-t)*t*b[1]+t*t*c[1]) for t in np.linspace(0,1,17)]


def _route(a,b,via=(),coil=False):
    pts=[a,*via,b]
    if len(pts)==2:
        dx=max(24,abs(b[0]-a[0])*.36)
        s=1 if b[0]>=a[0] else -1
        return [((1-t)**3*a[0]+3*(1-t)**2*t*(a[0]+s*dx)+3*(1-t)*t*t*(b[0]-s*dx)+t**3*b[0],
                 (1-t)**3*a[1]+3*(1-t)**2*t*a[1]+3*(1-t)*t*t*b[1]+t**3*b[1])
                for t in np.linspace(0,1,40)]
    out=[a]; here=a
    for i in range(1,len(pts)-1):
        corner=pts[i]; to=pts[i+1]
        pre=tuple(.13*here[j]+.87*corner[j] for j in (0,1))
        post=tuple(.83*corner[j]+.17*to[j] for j in (0,1))
        out.extend(_quad(pre,corner,post)); here=post
        if coil and i==1:
            dx,dy=post[0]-pre[0],post[1]-pre[1]
            theta=math.atan2(dy,dx)
            # A physically slack loop wraps back across itself only at its entry.
            radius=23
            for t in np.linspace(0,2*math.pi,45):
                out.append((post[0]+radius*math.sin(t)*math.cos(theta)-radius*(1-math.cos(t))*math.sin(theta),
                            post[1]+radius*math.sin(t)*math.sin(theta)+radius*(1-math.cos(t))*math.cos(theta)))
    return out+[b]


def _cable(d,path,tube,color,live,start):
    shadow=[(x+3,y+6) for x,y in path]
    d.line(shadow,fill='#34312b' if tube else '#48484b',width=8,joint='curve')
    d.line(path,fill='#211e1b' if tube else '#11151c',width=6,joint='curve')
    d.line([(x,y-1) for x,y in path],fill='#775b42' if tube else '#566173',width=1,joint='curve')
    if live>.09:
        x,y=path[(start//230)%len(path)]
        d.ellipse((x-2,y-2,x+2,y+2),fill=color)


def _plug(d,p,tube,accent,active):
    (x,y),side=p; sign=-1 if side=='left' else 1
    # jack, exposed quarter-inch tip/shaft, insulating ring, metal barrel and strain relief
    d.ellipse((x-6,y-6,x+6,y+6),fill='#211d18',outline='#b19a79' if tube else '#8d969b',width=2)
    def section(n,m,r,body,edge=None):
        a,b=sorted((x+n*sign,x+m*sign))
        d.rounded_rectangle((a,y-r,b,y+r),radius=1,fill=body,outline=edge)
    section(1,7,2,'#dbccb5' if tube else '#d0d7df')
    section(5,6,2,'#2b2927')
    section(7,16,4,'#9d8869' if tube else '#83939f','#d7c2a4' if tube else '#c8d6de')
    section(15,23,3,'#40352d' if tube else '#252c35')
    d.line((x+8*sign,y-2,x+14*sign,y-2),fill='#f2ddbc' if tube else '#ecf6fb')
    if active:
        d.ellipse((x-3,y-3,x+3,y+3),outline=accent,width=1)


_PASS=('bus','damped','box','sub','invert','withoutSub','roomTone','roomReturn')
_ROOM_LAYOUT={
    'bus':(61,134,130,102), 'damped':(250,104,135,104), 'box':(446,129,135,104),
    'sub':(625,68,137,99), 'invert':(624,238,134,97), 'withoutSub':(815,115,140,105),
    'roomTone':(1030,165,171,113), 'delay-bank':(671,364,415,164), 'roomReturn':(435,380,148,138),
    'master':(211,366,150,126), 'monitor':(353,565,711,123),
}
_ROOM_NAMES={
    'bus':'SEND / INPUT','damped':'DAMPER','box':'CABINET EQ','sub':'BASS EXTRACTION',
    'invert':'POLARITY DRIVER','withoutSub':'MULTIPLIER','roomTone':'ROOM MIXER',
    'roomReturn':'RETURN MIXER','delay-bank':'EIGHT-TAP DELAY','master':'MASTER MIXER',
}


def room_wiring(nodes):
    """Fold delay nodes into one enclosure without folding their graph edges."""
    delays=sorted(k for k,n in nodes.items() if n['op']=='delay')
    records=[]
    return_ports=list(nodes['roomReturn']['inputs'])
    for dest,n in nodes.items():
        for i,(port,src) in enumerate(n['inputs'].items()):
            if src not in nodes:
                continue
            if dest in delays:
                tap=delays.index(dest)
                a=_unit(_ROOM_LAYOUT[src],'right',tap,len(delays))
                b=_unit(_ROOM_LAYOUT['delay-bank'],'right',tap,len(delays))
                via=((1248-tap*3,290+tap*2),(1187-tap*6,b[0][1]))
            elif src in delays:
                tap=delays.index(src)
                a=_unit(_ROOM_LAYOUT['delay-bank'],'left',tap,len(delays))
                b=_unit(_ROOM_LAYOUT[dest],'right',i,len(return_ports))
                via=()
            else:
                a=_unit(_ROOM_LAYOUT[src],'right')
                b=_unit(_ROOM_LAYOUT[dest],'left',i,len(n['inputs']))
                via={
                    ('damped','roomTone'):((415,258),(478,277),(965,257)),
                    ('box','roomTone'):((597,222),(591,239),(786,245),(960,235)),
                    ('invert','withoutSub'):((775,280),(793,241)),
                }.get((src,dest),())
            records.append((src,dest,port,a,b,via))
    return delays,records


def draw_rig(board,start,stop,helpers):
    from PIL import ImageDraw
    from .materials import floor, paint_shadow, paint_chassis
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
    if room:
        boxes=_ROOM_LAYOUT
        delays, records=room_wiring(nodes)
    else:
        delays=[]
        boxes=columns(list(nodes.values()),(40,70,1192,400))
        boxes.update(master=(187,502,150,100),monitor=(430,552,690,125))
        records=[]
        for dst,n in nodes.items():
            for i,(port,src) in enumerate(n['inputs'].items()):
                if src in boxes:
                    records.append((src,dst,port,_unit(boxes[src],'right'),
                                    _unit(boxes[dst],'left',i,len(n['inputs'])),()))
    color={n:board.colors[i%len(board.colors)] for i,n in enumerate(nodes)}
    color.update(music=board.colors[0],drums=board.colors[1],room=board.colors[2],output=board.colors[3])
    for box in boxes.values():
        paint_shadow(im,box,tube_mode)
    d=ImageDraw.Draw(im)
    wiring=[(src,a,b,via,False) for src,_,_,a,b,via in records]
    # The wet return is only one contribution; the instrument monitor is driven by actual post-gain output.
    master=boxes['master']; mon=boxes['monitor']
    wet_input=_unit(master,'right',0,3)
    if room:
        wiring.append(('room',_unit(boxes['roomReturn'],'left'),wet_input,((407,430),),False))
    for i,ch in enumerate(('music','drums'),1):
        b=_unit(master,'left',i-1,2)
        a=((42,b[0][1]-135+66*i),'right')
        wiring.append((ch,a,b,((105,b[0][1]-75+29*i),(145,b[0][1]-9)),True))
    a=_unit(master,'right',2,3); b=_unit(mon,'left')
    wiring.append(('output',a,b,((408,511),(377,549),(311,581)),True))
    empty=np.empty(0,dtype=np.int32)
    for src,a,b,via,coil in wiring:
        level=amp(values.get(src,sig.get(src,empty)))
        _cable(d,_route(_extended(a),_extended(b),via,coil),tube_mode,color.get(src,board.ink),level,start)
    for name,box in boxes.items():
        x,y,w,h=box
        kind='bank' if name=='delay-bank' else 'monitor' if name=='monitor' else 'pedal'
        display=(x+12,y+30,w-24,max(3,h-41))
        paint_chassis(im,box,tube_mode,kind,name,display)
    d=ImageDraw.Draw(im)
    for name,box in boxes.items():
        x,y,w,h=box
        if w<18 or h<18:
            continue
        if name=='monitor':
            d.text((x+19,y+8),'OUTPUT MONITOR',font=font(12,True),fill=board.ink)
            d.text((x+w-17,y+8),timecode(start)+'  |  PCM',anchor='ra',font=font(11),fill=board.faint)
            d.text((x+22,y+37),board.title[:53],font=font(12,True),fill=board.faint)
            scope(d,(x+24,y+58,w-48,h-73),sig.get('output',empty),board.colors[0])
        elif name=='master':
            d.text((x+11,y+8),'MASTER MIXER',font=font(12,True),fill=board.ink)
            for i,ch in enumerate(('music','drums','room','output')):
                y1=y+38+i*17
                d.text((x+20,y1),ch.upper(),font=font(9,True),fill=color[ch])
                d.rectangle((x+69,y1+2,x+69+int(63*amp(sig.get(ch,empty))),y1+6),fill=color[ch])
        elif name=='delay-bank':
            d.text((x+15,y+8),'EIGHT-TAP DELAY  /  TRUE I/O',font=font(13,True),fill=board.ink)
            for i,node in enumerate(delays):
                yy=_unit(box,'left',i,len(delays))[0][1]
                c=color[node]; out=values.get(node,empty); g=board._level(('bank',node),out)
                d.text((x+12,yy),f"{nodes[node]['params']['delayMs']:>3} ms",font=font(10),anchor='lm',fill=board.faint)
                meterbox=(x+72,yy-5,w-101,10)
                if tube_mode:
                    d.line((x+73,yy,x+w-22,yy),fill='#604532',width=2)
                    d.line((x+73,yy,x+73+(w-98)*g,yy),fill=c,width=2)
                    d.ellipse((x+w-20,yy-2,x+w-16,yy+2),fill=c if g>.07 else '#76502c')
                else:
                    spectral(d,meterbox,out,c,('bank',node))
        elif name in nodes:
            c=color[name]; n=nodes[name]
            label=_ROOM_NAMES.get(name,n['op'].upper())
            d.text((x+9,y+9),label[:max(1,(w-14)//7)],font=font(11,True),fill=board.ink)
            if h>=46 and w>=58:
                arg=''
                p=n['params']
                if 'frequencyMilliHz' in p:arg=f"{p['frequencyMilliHz']/1000:g} Hz"
                elif 'alphaMilli' in p:arg=f"DAMP {p['alphaMilli']/1000:.3f}"
                elif 'attackMs' in p:arg=f"A {p['attackMs']} R {p['releaseMs']} ms"
                elif 'delayMs' in p:arg=f"{p['delayMs']} ms"
                elif 'semitones' in p:arg=f"{p['semitones']:+d} st"
                if arg:d.text((x+13,y+h-23),arg,font=font(9),fill=board.faint)
                g=board._level(('pedal',name),values[name])
                chart=(x+18,y+38,max(4,w-36),max(4,h-66))
                if tube_mode:
                    meter(d,chart,g,c)
                    if w>84:tube(d,x+w-24,y+7,g)
                elif n['op'] in ('sine','square','sawtooth','triangle','envelope','transport','delay','lowpass'):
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
    done=set()
    for src,a,b,_,_ in wiring:
        level=amp(values.get(src,sig.get(src,empty)))
        for p in (a,b):
            if p not in done:
                _plug(d,p,tube_mode,color.get(src,board.ink),level>.09)
                done.add(p)
    for i,ch in enumerate(('music','drums'),1):
        y=_unit(master,'left',i-1,2)[0][1]-135+66*i
        d.text((22,y-19),ch.upper()+' FEED',font=font(10,True),fill='#201f1a')
    return im
