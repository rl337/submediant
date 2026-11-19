"""A physical cutaway of the sources feeding the song mixer."""
from __future__ import annotations

import numpy as np

DRUMS = ("KICK", "SNARE", "HIGH TOM", "LOW TOM", "CLOSED HAT", "OPEN HAT", "CRASH")
DRUM_KEYS = {
    "deep-hull-kick": 0, "parade-snare": 1, "kit-high-tom": 2,
    "kit-low-tom": 3, "kit-hat-closed": 4, "kit-hat-open": 5, "kit-crash": 6,
}


def _active_nodes(group, start, stop, sample_slice):
    if group is None:
        return []
    result = []
    for item in group.nodes:
        a = sample_slice(item.samples, item.start_frame, start, stop)
        if len(a):
            # Pick real strong representative settings, not an average preset.
            peak = int(np.max(np.abs(a)))
            result.append((peak, item.node))
    return [n for _, n in sorted(result, key=lambda t:t[0], reverse=True)]


def _find(nodes, ops):
    return next((n for n in nodes if n["op"] in ops), None)


def draw_instrument_rig(board, start, stop, helpers):
    from PIL import ImageDraw

    from .materials import floor, paint_shadow, paint_chassis
    from .physical import _unit, _plug, _cable, cable_path
    from .rig_controls import paint_controls

    font, scope, meter, spectrum, glow, amp, cut, timecode, _ = helpers
    tube = board.tube
    if not hasattr(board, "_floor"):
        board._floor = floor((1280, 720), tube)
    im = board._floor.copy()
    empty = np.empty(0, dtype=np.int32)
    sig = {k: cut(v,board.trace.start_frame,start,stop) for k,v in board.trace.signals.items()}
    if not hasattr(board,"_instrument_rows"):
        all_groups = list(board.instruments)
        # Fixed for the clip: hardware never jumps positions between frames.
        voice_groups = [g for g in all_groups if g.kind in ("music","voice")]
        voice_groups.sort(key=lambda g: -int(np.max(np.abs(g.samples),initial=0)))
        drum_groups = [g for g in all_groups if g.kind in ("drum","kit","percussion")]
        drums = [None]*7
        extras = []
        for g in drum_groups:
            key = str(g.key).rsplit("/",1)[-1].rsplit(":",1)[-1]
            label = g.label.upper().replace("-", " ")
            index=DRUM_KEYS.get(key)
            if index is None:
                index=next((i for i,n in enumerate(DRUMS) if label==n),None)
            if index is None:
                extras.append(g)
            elif drums[index] is None:
                drums[index]=g
        for i in range(7):
            if drums[i] is None and extras:
                drums[i]=extras.pop(0)
        board._instrument_rows=(voice_groups,drums)
    voices, drums = board._instrument_rows

    # Leave patch corridors around opaque cases. Different y positions retain
    # the hand-placed look, while bounded positions keep ports attached.
    vboxes = [(44,75,235,140),(322,54,237,140),(605,85,235,140),(887,67,234,140)]
    shown = [(f"voice-{i}", box) for i,box in enumerate(vboxes) if i<len(voices)]
    kitbox=(67,278,1111,193)
    mixbox=(132,518,244,134)
    monitor=(452,550,699,134)
    voice_out=(79,221,136,52)
    chassis=shown+([("voice-out",voice_out)] if shown else [])+[("kit",kitbox),("mix",mixbox),("monitor",monitor)]
    for _,box in chassis:paint_shadow(im,box,tube)
    d=ImageDraw.Draw(im)
    connectors=[]
    def cable(box_a,side_a,box_b,side_b,bus,color,via=(),coil=False,a_index=0,a_count=1,b_index=0,b_count=1):
        a=_unit(box_a,side_a,a_index,a_count)
        b=_unit(box_b,side_b,b_index,b_count)
        _cable(d,cable_path(a,b,via,coil),tube,color,amp(bus),start)
        connectors.extend(((a,color,bus),(b,color,bus)))

    # Device signals are a display approximation of DSP partitions before peak
    # clipping, but the bus taps and final waveform are exact render buffers.
    # One physical bus cable represents the grouped source row, not a claim
    # that an individual DSP leaf is the whole audio mix.
    if shown:
        cable(voice_out,"left",mixbox,"left",sig.get("music",empty),board.colors[0],
              ((37,288),(39,485),(74,530)),False,b_index=0,b_count=3)
    cable(kitbox,"left",mixbox,"left",sig.get("drums",empty),board.colors[1],
          ((42,390),(52,580),(85,589)),False,b_index=1,b_count=3)
    cable(mixbox,"right",monitor,"left",sig.get("output",empty),board.colors[0],
          ((423,532),(407,590)),True)
    for name,box in chassis:
        x,y,w,h=box
        if name=="kit":
            display=(x+18,y+31,w-36,h-48)
        else:
            display=(x+13,y+29,w-26,h-41)
        kind="bank" if name=="kit" else ("monitor" if name=="monitor" else "pedal")
        paint_chassis(im,box,tube,kind,name,display)
    d=ImageDraw.Draw(im)

    floor_text="#26231f" if tube else "#25252c"
    d.text((44,31),"VOICES  /  SYNTH ENGINES",font=font(14,True),fill=floor_text)
    d.text((1238,28),timecode(start)+"  /  24 kHz",anchor="ra",font=font(12,True),fill=floor_text)
    for i,(_,box) in enumerate(shown):
        x,y,w,h=box
        group=voices[i]
        combined=voices[i:] if i==3 and len(voices)>4 else [group]
        label=(f"OTHER VOICES x{len(combined)}" if len(combined)>1 else group.label).upper()
        a=np.zeros(stop-start,dtype=np.int32)
        for lane in combined:
            c=cut(lane.samples,lane.start_frame,start,stop)
            a[:len(c)]+=c
        color=board.colors[i%len(board.colors)]
        settings=_active_nodes(group,start,stop,cut)
        # Release tails may have no oscillator spans left in this frame.
        # Keep the latest actual controls visible until another note changes them.
        if not hasattr(board,"_settings"):board._settings={}
        prior=board._settings.get(group.key)
        if prior is None:
            prior=list(getattr(group,"settings",())) or [q.node for q in group.nodes]
        ops=[_find(settings,z) or _find(prior,z) for z in [
            ("sine","square","triangle","sawtooth","noise"),
            ("envelope",),("lowpass","gain","multiply","mix")]]
        board._settings[group.key]=[n for n in ops if n is not None]
        d.text((x+12,y+9),label[:27],font=font(12,True),fill=board.ink)
        if tube: glow(d,x+w-29,y+7,board._level(("voice",i),a))
        stages=[("OSC",None),("ENV",None),("OUT",None)]
        gen=ops[0]
        if gen:
            stages[0]=(gen["op"].upper(),gen)
        if ops[1]:
            stages[1]=("SHAPE",ops[1])
        if ops[2]:
            stages[2]=("TONE" if ops[2]["op"]=="lowpass" else "MIX",ops[2])
        for j,(name,node) in enumerate(stages[:2]):
            cx=x+14+j*104
            d.text((cx,y+34),name[:8],font=font(9,True),fill=board.faint)
            if j==0:
                d.line((cx+75,y+38,cx+92,y+38),fill=color,width=1)
                d.line((cx+89,y+35,cx+92,y+38,cx+89,y+41),fill=color,width=1)
            if node:
                paint_controls(d,(cx,y+46,101,32),node,tube,font)
        if ops[2]:
            filter_setting=ops[2]["params"].get("alphaMilli")
            if filter_setting is not None:
                d.text((x+w-12,y+119),f"LP α {filter_setting/1000:.2f}",
                       anchor="ra",font=font(9),fill=board.faint)
        scope(d,(x+15,y+88,w-30,35),a,color)
    if shown:
        x,y,w,h=voice_out
        d.text((x+10,y+8),"VOICE BUS OUT",font=font(11,True),fill=board.ink)
        scope(d,(x+14,y+29,w-28,15),sig.get("music",empty),board.colors[0])
    x,y,w,h=kitbox
    d.text((x+14,y+9),"DRUM KIT  /  SEVEN SYNTH CHANNELS",font=font(13,True),fill=board.ink)
    d.text((x+w-20,y+11),"DRY FEED  >  ROOM + MASTER",anchor="ra",font=font(10,True),fill=board.faint)
    for i,group in enumerate(drums):
        col=(w-40)//7
        cx=x+20+i*col
        a=cut(group.samples,group.start_frame,start,stop) if group else empty
        color=board.colors[i%len(board.colors)]
        if i:
            d.line((cx-4,y+39,cx-4,y+h-14),fill=board.edge,width=1)
        d.text((cx+7,y+38),DRUMS[i],font=font(11,True),fill=board.ink)
        nodes=_active_nodes(group,start,stop,cut)
        if not nodes and group is not None:nodes=list(getattr(group,"settings",())) or [q.node for q in group.nodes[:48]]
        wave=_find(nodes,("noise","sine","triangle","square","sawtooth"))
        env=_find(nodes,("envelope","lowpass","transport"))
        if wave:paint_controls(d,(cx+6,y+57,col-15,27),wave,tube,font)
        if env:paint_controls(d,(cx+6,y+86,col-15,26),env,tube,font)
        if tube:
            meter(d,(cx+12,y+121,col-45,43),board._level(("drum",i),a),color)
            glow(d,cx+col-32,y+129,board._level(("filament",i),a))
        else:
            spectrum(d,(cx+8,y+122,col-24,37),a,color,("drum",i))
    x,y,w,h=mixbox
    d.text((x+11,y+10),"MASTER MIXER",font=font(13,True),fill=board.ink)
    for i,ch in enumerate(("music","drums","room","output")):
        yy=y+37+i*19
        color=board.colors[i]
        d.text((x+17,yy),ch.upper(),font=font(10,True),fill=color)
        level=board._level(("bus",ch),sig.get(ch,empty))
        d.rectangle((x+83,yy+2,x+83+(w-112)*level,yy+7),fill=color)
    x,y,w,h=monitor
    d.text((x+12,y+9),"OUTPUT MONITOR",font=font(12,True),fill=board.ink)
    d.text((x+18,y+35),board.title[:55],font=font(12,True),fill=board.faint)
    scope(d,(x+21,y+61,w-45,48),sig.get("output",empty),board.colors[0])
    for p,color,a in connectors:
        _plug(d,p,tube,color,amp(a)>.09)
    return im
