"""Physical instrument view derived from declared groups or actual source roots."""
from dataclasses import dataclass

import numpy as np

KIT_BOX=(68,338,871,173)
ATOMCORE_KIT_BOX=(49,320,888,197)


@dataclass(frozen=True)
class RigPage:
    channels: tuple
    label: str
    enclosure: bool
    index: int
    count: int


def _declared(group):
    return bool(getattr(group, "defined", getattr(group, "declared", False)))


def _mode(group):
    return "drum" if group.kind in ("drum","drums") else "music"


def rig_pages(groups, width=1160):
    """Return stable, explicit display pages; capacities come from readable widths.

    Every group channel appears once. Grouped drum channels retain their
    authored casing; unlabelled roots always get individual enclosures.
    """
    voices=[g for g in groups if _mode(g)=="music"]
    drums=[g for g in groups if _mode(g)=="drum"]

    def build(records):
        n=len(records)
        return [RigPage(tuple(values),label,case,i+1,n)
                for i,(values,label,case) in enumerate(records)]

    voice_limit=max(1,(width-276)//175)
    music_label=("VOICES / SYNTH DEVICES" if any(_declared(g) for g in voices)
                 else "MUSIC / SOURCE DEVICES")
    vs=[(voices[i:i+voice_limit],music_label,False)
        for i in range(0,len(voices),voice_limit)]
    ds=[]
    # Metadata order is authoritative. Cases stay separate, even if titles repeat.
    racks={}
    for g in drums:
        key=(getattr(g,"group_id",""),getattr(g,"group_label",""),True) if _declared(g) else ("", "DRUM BUS / SOURCE DEVICES",False)
        racks.setdefault(key,[]).append(g)
    for (_,label,case),values in racks.items():
        cap=max(1,(width-310)//105) if case else max(1,(width-225)//155)
        for i in range(0,len(values),cap):
            ds.append((values[i:i+cap],label or "DRUM GROUP",case))
    return build(vs),build(ds)


def _page(pages, start, origin, stop):
    if not pages:
        return RigPage((),"",False,0,0)
    # Bounded, deterministic paging across the excerpt; no level-based reshuffle.
    index=min(len(pages)-1,max(0,(start-origin)*len(pages)//max(1,stop-origin)))
    return pages[index]


def _active_nodes(group,start,stop,cut):
    result=[]
    for q in group.nodes:
        a=cut(q.samples,q.start_frame,start,stop)
        if len(a):
            result.append((int(np.max(np.abs(a))),q.node))
    return [n for _,n in sorted(result,key=lambda t:t[0],reverse=True)]


def _settings(board,group,start,stop,cut):
    current=_active_nodes(group,start,stop,cut)
    prior=board._settings.get(group.key)
    if prior is None:
        prior=list(getattr(group,"settings",())) or [q.node for q in group.nodes]
    families=[("sine","square","triangle","sawtooth","noise"),("envelope",),
              ("lowpass","gain","multiply","mix","transport","tune","delay","filter")]
    settings=[]
    for family in families:
        value=next((n for n in current if n["op"] in family),None)
        if value is None:
            value=next((n for n in prior if n["op"] in family),None)
        if value is not None:
            settings.append(value)
    board._settings[group.key]=settings
    return settings


def component_section_pages(component, rows):
    """Keep declared face sections in their authored order without dropping any."""
    if not isinstance(rows,int) or isinstance(rows,bool) or rows<1:
        raise ValueError("Expected at least one physical face row")
    if component is None:
        return ()
    all_sections=tuple(component.sections)
    return tuple(all_sections[i:i+rows] for i in range(0,len(all_sections),rows))


def atomcore_section_grid(sections, box):
    """Assign every section a permanent rectangle; never advance with transport."""
    if not sections:
        return ()
    x,y,w,h=box
    rows=max(1,h//25)
    cols=min(max(1,w//75),max(1,(len(sections)+rows-1)//rows))
    rows=(len(sections)+cols-1)//cols
    return tuple((stage,(x+(i//rows)*w//cols,y+(i%rows)*h//rows,
                         ((i//rows+1)*w//cols)-(i//rows)*w//cols-2,
                         ((i%rows+1)*h//rows)-(i%rows)*h//rows-1))
                 for i,stage in enumerate(sections))


def atomcore_stage_setting(stage):
    """A panel's control identity comes from the declared graph, not its RMS."""
    from .rig_controls import controls_for
    return next((node for node in stage.settings if controls_for(node)),None)


def _port_labels(component,direction):
    if component is None:
        return ()
    return tuple(p["label"] for p in component.ports if p["direction"]==direction)


def _textfit(draw,text,available,font):
    while len(text)>1 and draw.textlength(text,font=font)>available:
        text=text[:-1]
    return text


def _strip(start,end,count,top,height,minimum=130):
    if not count:
        return []
    span=end-start
    cell=span/count
    width=min(232,max(minimum,int(cell-38)))
    return [(int(start+(i+.5)*cell-width/2),top+(0,-8,7,-3,4)[i%5],
             width,height) for i in range(count)]


def _port(box,side,i=0,n=1):
    from .physical import _unit
    return _unit(box,side,i,n)


def _display_box(box):
    x,y,w,h=box
    return x+13,y+29,w-26,h-41


def _kit_meter_box(kit_box, ch_x, ch_width, compact):
    """Inset the complete signal widget, including the peak marker, in the glass."""
    gx,gy,gw,gh=_display_box(kit_box)
    bottom=gy+gh-4
    height=12 if compact else 35
    left=max(gx+4,ch_x+8)
    right=min(gx+gw-4,ch_x+ch_width-14)
    return left,bottom-height,max(1,right-left),height


def draw_instrument_rig(board,start,stop,helpers):

    from .materials import floor
    from .chalk import painter_tape_label, tape_label
    from .physical import _plug, _cable, cable_path
    from .rig_controls import paint_controls
    from .analog_face import paint_face_analog, paint_analog_meter
    from .rig_geometry import CaseLayers, stagger_devices
    from .jewel_case import COVER_STAGE_SIZE, paint_jewel_case

    font,scope,meter,spectrum,_glow,amp,cut,timecode,_=helpers
    tube=board.tube
    cover=getattr(board,"cover",None)
    show_case=getattr(board,"show_case",False) or cover is not None
    size=COVER_STAGE_SIZE if show_case else (1280,720)
    if not hasattr(board,"_floor") or board._floor.size!=size:
        board._floor=floor(size,tube)
        if show_case:
            paint_jewel_case(board._floor,cover,title=board.title)
    if not hasattr(board,"_rig_pages"):
        board._settings={}
        board._rig_pages=rig_pages(board.instruments)
    im=board._floor.copy()
    empty=np.empty(0,dtype=np.int32)
    origin=board.trace.start_frame
    end=board.trace.stop_frame
    sig={k:cut(v,origin,start,stop) for k,v in board.trace.signals.items()}
    all_m,all_d=board._rig_pages
    m=_page(all_m,start,origin,end)
    kit=_page(all_d,start,origin,end)

    voice_mixer=(971,135,251,152)
    voice_boxes=_strip(38,923,len(m.channels),89,143)
    drum_mixer=(1014,373,211,128)
    drum_boxes=_strip(47,981,len(kit.channels),362,133,125) if not kit.enclosure else []
    kit_box=KIT_BOX
    master=(116,554,241,131)
    monitor=(469,560,708,129)
    voice_offsets=(16,-27,23,-13,12)
    voice_boxes=[(x,y+voice_offsets[i%5],w,h) for i,(x,y,w,h) in enumerate(voice_boxes)]
    voice_boxes=stagger_devices(voice_boxes,[g.key for g in m.channels],
                                x_jitter=21,y_jitter=8,min_gap=14,bounds=(33,49,897,217))
    if drum_boxes:
        drum_boxes=stagger_devices(drum_boxes,[g.key for g in kit.channels],
                                   x_jitter=13,y_jitter=23,min_gap=11,bounds=(43,329,944,183))
    voice_mixer,drum_mixer=stagger_devices([voice_mixer,drum_mixer],["mix-voice","mix-drum"],
                                          x_jitter=12,y_jitter=22,bounds=(954,97,290,424))
    master,monitor=stagger_devices([master,monitor],["master","scope"],
                                   x_jitter=18,y_jitter=12,bounds=(105,538,1094,169))
    if tube:
        # The larger enclosures make room for things you could reach over
        # and turn. These are deliberately hand-set, not uniform shelves.
        voice_boxes=_strip(37,937,len(m.channels),77,163,145)
        offsets=(12,-16,27,-12,12)
        voice_boxes=[(x,y+offsets[i%5],w,h) for i,(x,y,w,h) in enumerate(voice_boxes)]
        voice_boxes=stagger_devices(voice_boxes,[g.key for g in m.channels],
                                    x_jitter=23,y_jitter=7,min_gap=13,bounds=(27,48,919,234))
        drum_boxes=_strip(42,975,len(kit.channels),346,153,124) if not kit.enclosure else []
        offsets=(9,-22,17,-9,2,11)
        drum_boxes=[(x,y+offsets[i%6],w,h) for i,(x,y,w,h) in enumerate(drum_boxes)]
        if drum_boxes:
            drum_boxes=stagger_devices(drum_boxes,[g.key for g in kit.channels],
                                       x_jitter=17,y_jitter=9,min_gap=12,bounds=(27,319,962,207))
        voice_mixer=(988,116,236,161)
        drum_mixer=(1002,383,225,128)
        kit_box=ATOMCORE_KIT_BOX
        master=(138,569,256,128)
        monitor=(490,543,710,137)
    chassis=[]
    for g,box in zip(m.channels,voice_boxes):
        chassis.append((g.key,box,"pedal"))
    if voice_boxes:
        chassis.append(("voice-mixer",voice_mixer,"pedal"))
    for g,box in zip(kit.channels,drum_boxes):
        chassis.append((g.key,box,"pedal"))
    if kit.channels:
        chassis.append(("drum-mixer",drum_mixer,"pedal"))
    if kit.enclosure:
        chassis.append(("casing:"+kit.label,kit_box,"bank"))
    chassis.extend((("master",master,"pedal"),("monitor",monitor,"monitor")))
    layers=CaseLayers(im,{k:b for k,b,_ in chassis},tube)
    by_box={b:k for k,b,_ in chassis}
    kinds={k:kind for k,_,kind in chassis}
    # Tape is part of the floor, beneath shadows, wires, and hardware.
    d=board.drawing(im)
    def header(page,xy):
        if not page.channels:
            return
        label=page.label.upper()
        if page.count>1:
            label+=f"  /  PAGE {page.index} OF {page.count}"
        (painter_tape_label if tube else tape_label)(d,xy,label[:98],size=12)

    header(m,(50,24) if tube else (42,26))
    header(kit,(66,269) if tube else (69,304))

    has_room_return=amp(sig.get("room",empty))>0. or np.any(board.trace.signals.get("room",empty))
    if has_room_return:
        (painter_tape_label if tube else tape_label)(d,(17,675 if tube else 697),"ROOM RETURN",size=10)
    for key,_,_ in chassis:
        layers.shadow(key)
    def socket(box,*args):
        return layers.socket(by_box[box], _port(box,*args))
    d=board.drawing(im)
    connections=[]
    def cable(ap,bp,signal,color,via=(),coil=False,*,jacket=None):
        _cable(d,cable_path(ap,bp,via,coil),tube,color,amp(signal),start,jacket=jacket)
        connections.extend(((ap,color,signal),(bp,color,signal)))

    def clip(group):
        return cut(group.samples,group.start_frame,start,stop)

    # Each Voice has a real monitor signal and its own inlet on the rack's
    # representation of the music bus. The shared output uses native music PCM,
    # not the sum of approximate group monitor taps.
    for i,(g,box) in enumerate(zip(m.channels,voice_boxes)):
        ap=socket(box,"right")
        bp=socket(voice_mixer,"left",i,len(voice_boxes))
        x,y=ap[0]
        ht=250+i*13
        cable(ap,bp,clip(g),board.colors[i%4],
              ((x+26,y+32),(x+31,ht),(886+i*9,ht),(922,bp[0][1])))
    if voice_boxes:
        ap=socket(voice_mixer,"right")
        bp=socket(master,"right",0,3)
        cable(ap,bp,sig.get("music",empty),board.colors[0],
              ((1267,365),(1261,519),(779,524),(402,527),(399,bp[0][1])),True,jacket="#686440")

    for i,(g,box) in enumerate(zip(kit.channels,drum_boxes)):
        ap=socket(box,"right")
        bp=socket(drum_mixer,"left",i,len(drum_boxes))
        x,y=ap[0]; ht=503+i*6
        cable(ap,bp,clip(g),board.colors[i%4],((x+25,y+32),(x+30,ht),(972-i*5,ht),(988,bp[0][1])))

    if kit.enclosure:
        # Aggregate only visible monitor taps for the case's own cable;
        # master receives the exact drum bus, including off-page channels.
        taps=np.zeros(stop-start,dtype=np.int64)
        for group in kit.channels:
            part=clip(group)
            taps[:len(part)]+=part
        ap=socket(kit_box,"right")
        bp=socket(drum_mixer,"left")
        cable(ap,bp,taps,board.colors[1],((977,430),))
    if kit.channels:
        ap=socket(drum_mixer,"right")
        bp=socket(master,"left",0,2)
        cable(ap,bp,sig.get("drums",empty),board.colors[1],
              ((1258,524),(1237,535),(59,542),(70,595)),jacket="#884e40")

    # Room input is explicitly a return (not another dry instrument). Its
    # waveform is separately represented in the mixer, even in this cutaway.
    if has_room_return:
        bp=socket(master,"left",1,2)
        ap=((29,632),"right")
        cable(ap,bp,sig.get("room",empty),board.colors[2],((64,647),(72,667)),True,jacket="#916941")
    cable(socket(master,"right",2,3),socket(monitor,"left"),sig.get("output",empty),board.colors[0],
          ((408,660),(404,622)),True,jacket="#5a4964")
    def begin(box):
        key=by_box[box]
        lay,draw=layers.begin(key)
        draw=board.drawing(lay)
        display=_display_box(box) if not tube or key=="monitor" else None
        board.artwork.panel(lay,board.skin_definition,box)
        if display:draw.symbol(display,'readout')
        return draw

    def face(group,box,tone,rows):
        # One enclosing device face, not a cable-level decomposition. Draw
        # authored stage labels and their actual controls/statistics.
        from .rig_controls import controls_for
        comp=getattr(group,"component",None)
        if comp is None or not comp.sections:
            return False
        pages=(tuple(comp.sections),) if tube else component_section_pages(comp,rows)
        if not pages:
            return False
        x,y,w,h=box
        idx=min(len(pages)-1,max(0,(start-origin)*len(pages)//max(1,end-origin)))
        f=font(8,True)
        d.text((x,y),_textfit(d,comp.label.upper(),w-29 if len(pages)>1 else w,f),font=f,fill=board.faint)
        if len(pages)>1:
            d.text((x+w,y),f"{idx+1}/{len(pages)}",anchor="ra",font=f,fill=board.faint)
        has_ports=bool(comp.ports)
        card_y=y+13
        ih=(h-13-(12 if has_ports else 0))//rows
        if tube:
            available=h-13-(12 if has_ports else 0)
            for stage,(sx,sy,sw,sh) in atomcore_section_grid(comp.sections,(x,card_y,w,available)):
                if sh < 5:
                    continue
                d.rounded_rectangle((sx,sy,sx+sw-1,sy+sh-1),radius=3,fill=(49,34,24),outline=(116,86,62))
                if sh>=21:
                    paint_face_analog(d,(sx,sy,sw,sh),atomcore_stage_setting(stage),0.,label=stage.label)
                else:
                    tiny=font(min(8,max(5,sh-2)),True)
                    d.text((sx+3,sy+1),_textfit(d,stage.label.upper(),sw-7,tiny),font=tiny,fill=board.ink)
        for i,stage in enumerate(pages[idx] if not tube else ()):
            yy=card_y+i*ih
            if ih<14:
                break
            d.rounded_rectangle((x,yy,x+w-1,yy+ih-2),radius=3,fill=(18,27,32),outline=(55,76,86))
            active=[]
            for q in stage.nodes:
                arr=cut(q.samples,q.start_frame,start,stop)
                if len(arr):
                    active.append((int(np.max(np.abs(arr))),q.node,arr))
            active.sort(key=lambda item:item[0],reverse=True)
            candidates=[item[1] for item in active if item[0]>0]+list(stage.settings)
            settings=next((node for node in candidates if controls_for(node)),None)
            stage_audio=active[0][2] if active else empty
            d.text((x+4,yy+2),_textfit(d,stage.label.upper(),w-9,f),font=f,fill=board.ink)
            if ih>=36 and settings is not None:
                paint_controls(d,(x+3,yy+12,w-6,ih-15),settings,tube,font)
            else:
                if settings is not None and ih>=26:
                    vals="  ".join(c.text for c in controls_for(settings))
                    d.text((x+4,yy+12),_textfit(d,vals,w-9,font(8)),font=font(8),fill=board.faint)
                rate=amp(stage_audio)
                d.line((x+5,yy+ih-5,x+5+(w-11)*rate,yy+ih-5),fill=tone,width=2)
        if has_ports:
            inp=" / ".join(_port_labels(comp,"in"))
            out=" / ".join(_port_labels(comp,"out"))
            yy=y+h-10
            if inp:
                d.text((x+2,yy),_textfit(d,"IN "+inp,w//2-4,f),font=f,fill=board.faint)
            if out:
                d.text((x+w-2,yy),_textfit(d,"OUT "+out,w//2-4 if inp else w-4,f),
                       anchor="ra",font=f,fill=board.faint)
        return True

    def module(group,box,index,kind):
        nonlocal d
        d=begin(box)
        x,y,w,h=box
        a=clip(group); c=board.colors[index%4]
        d.text((x+12,y+9),group.label.upper()[:max(1,(w-31)//7)],font=font(11,True),fill=board.ink)
        authored=face(group,(x+12,y+31,w-24,h-(64 if tube else 52)),c,2)
        if not authored:
            settings=_settings(board,group,start,stop,cut) if not tube else tuple(getattr(group,"settings",()))
            for i,n in enumerate(settings[:2]):
                cell=(x+12,y+29+i*41,w-24,39) if tube else (x+12,y+34+i*26,w-24,24)
                if tube:
                    paint_face_analog(d,cell,n,amp(a))
                else:
                    paint_controls(d,cell,n,False,font)
        yy=y+h-17 if authored else y+89
        height=12 if authored else (36 if kind=="music" else 30)
        if tube:
            mh=27 if authored else h-123
            paint_analog_meter(d,(x+15,y+h-mh-7,w-30,mh),board._level(("meter",group.key),a))
        elif not tube and kind=="drum":
            spectrum(d,(x+14,yy,w-28,height),a,c,("meter",group.key))
        else:
            scope(d,(x+14,yy,w-28,height),a,c)

        layers.end(by_box[box])

    for i,(g,b) in enumerate(zip(m.channels,voice_boxes)):
        module(g,b,i,"music")
    for i,(g,b) in enumerate(zip(kit.channels,drum_boxes)):
        module(g,b,i,"drum")

    def mixer(box,title,out,groups,bus,count):
        nonlocal d
        d=begin(box)
        x,y,w,h=box
        d.text((x+12,y+9),title,font=font(12,True),fill=board.ink)
        for i,g in enumerate(groups):
            yy=_port(box,"left",i,len(groups))[0][1]
            d.text((x+14,yy),g.label[:17].upper(),anchor="lm",font=font(8),fill=board.faint)
        d.text((x+w-11,y+h-30),out,anchor="ra",font=font(10,True),fill=board.ink)
        if tube:
            paint_analog_meter(d,(x+w-105,y+42,82,50),board._level(("analog-out",bus),sig.get(bus,empty)))
        else:
            scope(d,(x+w-100,y+51,74,48),sig.get(bus,empty),board.colors[count])
        layers.end(by_box[box])
    if voice_boxes:
        declared=any(_declared(g) for page in all_m for g in page.channels)
        mixer(voice_mixer,"VOICE MIXER" if declared else "SOURCE MIXER",
              "VOICE BUS OUT" if declared else "MUSIC BUS OUT",m.channels,"music",0)
    if kit.enclosure:
        mixer(drum_mixer,"DRUM BUS MIXER","DRUM BUS OUT",(),"drums",1)
    elif drum_boxes:
        mixer(drum_mixer,"DRUM SOURCE MIXER","DRUM BUS OUT",kit.channels,"drums",1)

    if kit.enclosure:
        d=begin(kit_box)
        x,y,w,h=kit_box
        kit_title=kit.label.upper() if tube else f"{kit.label.upper()} / {len(kit.channels)} CHANNELS"
        d.text((x+17,y+9),kit_title,font=font(13,True),fill=board.ink)
        d.text((x+w-17,y+9),"CHANNEL GROUP OUT",anchor="ra",font=font(10,True),fill=board.faint)
        cwidth=(w-37)/len(kit.channels)
        for i,g in enumerate(kit.channels):
            cx=int(x+19+i*cwidth); col=int(cwidth); a=clip(g); c=board.colors[i%4]
            if i:
                d.line((cx-3,y+34,cx-3,y+h-12),fill=board.edge,width=1)
            d.text((cx+7,y+34),g.label.upper()[:max(1,(col-13)//7)],font=font(10,True),fill=board.ink)
            authored=face(g,(cx+5,y+46,col-10,h-(84 if tube else 74)),c,2)
            if not authored:
                settings=_settings(board,g,start,stop,cut) if not tube else tuple(getattr(g,"settings",()))
                for j,n in enumerate(settings[:2]):
                    cell=(cx+5,y+50+j*36,col-10,34) if tube else (cx+5,y+53+j*25,col-10,24)
                    if tube:
                        paint_face_analog(d,cell,n,amp(a))
                    else:
                        paint_controls(d,cell,n,False,font)
            if tube:
                mh=30 if authored else 49
                paint_analog_meter(d,(cx+11,y+h-mh-7,col-30,mh),board._level(("drum",g.key),a))
            else:
                spectrum(d,_kit_meter_box(kit_box,cx,col,authored),a,c,("drum",g.key))

        layers.end(by_box[kit_box])

    d=begin(master)
    x,y,w,h=master
    d.text((x+13,y+9),"MASTER MIXER",font=font(13,True),fill=board.ink)
    for i,ch in enumerate(("music","drums","room","output")):
        yy=y+36+i*19; color=board.colors[i]
        v=board._level(("bus",ch),sig.get(ch,empty))
        if tube:
            cx=x+12+i*(w-24)//4
            d.text((cx+2,y+35),ch.upper(),font=font(9,True),fill=board.ink)
            paint_analog_meter(d,(cx,y+52,(w-24)//4-5,50),v)
        else:
            d.text((x+16,yy),ch.upper(),font=font(10,True),fill=color)
            d.rectangle((x+82,yy+2,x+82+(w-112)*v,yy+7),fill=color)
    layers.end("master")
    d=begin(monitor)
    x,y,w,h=monitor
    d.text((x+13,y+9),"CRT SIGNAL MONITOR" if tube else "OUTPUT MONITOR",font=font(12,True),fill=board.ink)
    d.text((x+18,y+35),board.title[:55],font=font(12,True),fill=board.faint)
    if not tube:
        d.text((x+w-18,y+35),timecode(start)+" / 24 kHz",anchor="rt",font=font(11,True),fill=board.faint)
    if tube:
        from .crt import paint_crt_monitor
        history=cut(board.trace.signals.get("output",empty),origin,max(origin,stop-4096),stop)
        paint_crt_monitor(d,(x+20,y+54,w-40,h-61),history,font=font)
    else:
        scope(d,(x+20,y+61,w-40,48),sig.get("output",empty),board.colors[0])
    layers.end("monitor")
    d=board.drawing(im)
    for p,color,a in connections:
        _plug(d,p,tube,color,amp(a)>.09)
    return im
