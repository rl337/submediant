"""Render every declared equipment panel from the same performance's signals."""
from pathlib import Path
import subprocess
import tempfile
import textwrap

import numpy as np

from .signal_spool import validate_signal
from .component_model import RATE,DisplayKind,Presentation,require,StereoLevelDisplay
from .performance_execution import PerformanceResult
from .studio_video import VideoEncoder
from .equipment_skins import EquipmentSkinFactory
from .tabletop_board import TabletopBoardFactory


class PerformanceBoard:
    def __init__(self,result,title,studio,cover,skin,skins):
        from types import MappingProxyType
        from .performance_layout import group_title_lines,port_point
        from .panel_visibility import VisibilityPlan
        require(result.layout.visibility==VisibilityPlan.derive(tuple(d.component for d in studio.devices)),'Board visibility differs from declared policy')
        result.layout.validate_coverage(result.plan.display_ids)
        self.result,self.skin=result,skin;self.levels={};self.studio_skin=skins.bind(skin)
        self.notes={d.definition.id:d.notes for d in result.plan.devices}
        self.device_skins=MappingProxyType({d.id:skins.bind(d.resolved_skin(skin)) for d in studio.devices})
        for placement in result.layout.placements:
            bound=self.skin_for(placement.id.path)
            width,height=(0,0) if placement.text_flow else bound.renderer.measure(placement.element,placement.presentation)
            require(placement.box.width>=width and placement.box.height>=height,'Selected skin cannot fit the compiled panel layout')
            if placement.element.signal is not None:
                for ref in placement.element.signal_refs:
                    require(ref in result.signals,'Missing actual skin signal')
                    validate_signal(result.signals[ref])
                require(len({len(result.signals[ref]) for ref in placement.element.signal_refs})==1,'Stereo observations have different extents')
                if placement.presentation is not Presentation.STANDARD or placement.element.kind in (DisplayKind.LED_STRIP,DisplayKind.STEREO_LEVEL): continue
                regions=bound.renderer.signal_regions(placement)
                regions.validate(placement.box);bound.renderer.validate_reading(regions.reading)
        for flow in result.layout.text_flows:
            self.skin_for(flow.path).renderer.validate_flow(flow)
        from PIL import Image
        self.base=Image.new('RGB',(result.layout.width,result.layout.height))
        renderer,theme=self.studio_skin.renderer,self.studio_skin.definition
        renderer.background(self.base,theme)
        renderer.text(self.base,theme,(20,14),title,18,True)
        renderer.text(self.base,theme,(20,42),f'{studio.id} / {theme.name} default / audio: solid / musical: dashed / history: -60..0 dBFS / text: audio ->, notes ~>',11)
        renderer.cover(self.base,theme,cover,title)
        for group in result.layout.groups:
            bound=self.skin_for(group.path);r,t=bound.renderer,bound.definition
            if len(group.path)==1: r.paint_group(self.base,t,group)
            if group.text_flow:
                if group.path==group.text_flow:
                    for port in group.ports: r.port(self.base,t,port_point(group,port.id),port.kind)
                continue
            r.compartment(self.base,t,group)
            if group.summary:r.paint_flow(self.base,t,group.summary.flow,{})
            for i,line in enumerate(group_title_lines(group.title,group.box.width)):
                r.text(self.base,t,(group.box.x+16,group.box.y+9+i*14),line,12,True)
            for port in group.ports: r.port(self.base,t,port_point(group,port.id),port.kind)
        # Chrome/part declarations use the studio renderer; device content always
        # passes through the renderer bound to its exposed root component.
        for part in result.layout.parts: renderer.part(self.base,theme,part)
        for i,c in enumerate(result.layout.connections):
            if c.text_flow: continue
            bound=self.connection_skin(c);bound.renderer.connection(self.base,bound.definition,c,i)
            for point,direction in result.layout.divider_crossings(c):
                bound.renderer.flow_marker(self.base,bound.definition,point,direction,bound.renderer.connection_color(bound.definition,c,i))
        legend_x=result.layout.width-390;legend_y=680
        renderer.text(self.base,theme,(legend_x,legend_y),'EXPOSED ROUTING',12,True)
        for i,c in enumerate(c for c in result.layout.connections if not c.scope):
            bound=self.connection_skin(c);color=bound.renderer.connection_color(bound.definition,c,result.layout.connections.index(c))
            y=legend_y+26+i*52
            label='.'.join((*c.source.path,c.source.port))+' -> '+'.'.join((*c.target.path,c.target.port))+f' x{c.gain.text}'
            from .recording_model import acoustic_label
            caption=acoustic_label(studio,c)
            if caption:label+=' / '+caption
            renderer.legend(self.base,theme,(legend_x,y),label,color)
        for p in result.layout.placements:
            bound=self.skin_for(p.id.path)
            if p.text_flow: pass
            elif p.presentation is not Presentation.STANDARD:
                if p.element.signal is None: bound.renderer.compact(self.base,bound.definition,p)
            else: bound.renderer.element(self.base,bound.definition,p)
            if p.element.signal is not None and p.element.signal not in self.levels:
                values=result.signals[p.element.signal];count=(len(values)+239)//240
                history=np.empty(count)
                # Keep only a small window, preserving the exact old per-bin RMS.
                for first in range(0,count,256):
                    last=min(count,first+256)
                    window=values[first*240:min(len(values),last*240)]
                    padded=np.pad(window,(0,(last-first)*240-len(window))).reshape(last-first,240)
                    peak=np.max(np.abs(padded),axis=1)
                    normalized=np.divide(padded,peak[:,None],out=np.zeros_like(padded),where=peak[:,None]!=0)
                    history[first:last]=peak*np.minimum(1,np.sqrt(np.mean(normalized*normalized,axis=1)))
                self.levels[p.element.signal]=history

    def skin_for(self,path): return self.device_skins[path[0]]

    def connection_skin(self,c):
        if c.scope: return self.skin_for(c.scope)
        return self.skin_for(c.target.path if c.source.is_part else c.source.path)

    def frame(self,index,fps):
        image=self.base.copy();left=index*RATE//fps;right=min(self.result.frames,(index+1)*RATE//fps)
        for i,p in enumerate(self.result.layout.placements):
            if p.element.kind is DisplayKind.PIANO_KEYS:
                bound=self.skin_for(p.id.path)
                bound.renderer.piano_keys(image,bound.definition,p,self.notes[p.id.path[0]],left,right)
                continue
            if p.element.signal is None or p.text_flow: continue
            values=self.result.signals[p.element.signal][left:right]
            end=min(len(self.levels[p.element.signal]),right//240)
            history=self.levels[p.element.signal][max(0,end-200):end]
            bound=self.skin_for(p.id.path)
            if isinstance(p.element,StereoLevelDisplay):
                bound.renderer.stereo_levels(image,bound.definition,p,*(self.result.signals[ref][left:right] for ref in p.element.signal_refs))
            elif p.presentation is not Presentation.STANDARD: bound.renderer.compact(image,bound.definition,p,values)
            else: bound.renderer.signal(image,bound.definition,p,values,history,i)
        from .equipment_skins import compact_rms_text,rms_peak
        for flow in self.result.layout.text_flows:
            refs={w.token.observation_ref for w in flow.words if w.token.observation_ref is not None}
            readings={ref:compact_rms_text(rms_peak(self.result.signals[ref][left:right])[0]) for ref in refs}
            bound=self.skin_for(flow.path);bound.renderer.paint_flow(image,bound.definition,flow,readings)
        self.studio_skin.renderer.text(image,self.studio_skin.definition,(self.result.layout.width-380,600),
            f'{left/RATE:06.2f} / {self.result.frames/RATE:.2f} s',13)
        return image


class PerformanceBoardFactory:
    def __init__(self,skins: EquipmentSkinFactory,tabletop: TabletopBoardFactory): self.skins,self.tabletop=skins,tabletop
    def create(self,result,title,studio,cover,skin):
        if result.layout.hardware: return self.tabletop.create(result,title,studio,cover,skin)
        return PerformanceBoard(result,title,studio,cover,skin,self.skins)


class PerformanceVideo:
    def __init__(self,boards: PerformanceBoardFactory,encoder: VideoEncoder): self.boards,self.encoder=boards,encoder

    def render(self,result: PerformanceResult,audio,video,*,title,studio,options):
        from .visual import load_cover
        audio,video=Path(audio),Path(video)
        self.encoder.preflight()
        cover=load_cover(options.cover) if options.cover else None
        board=self.boards.create(result,title,studio,cover,options.skin or studio.skin)
        for p in (audio,video): p.parent.mkdir(parents=True,exist_ok=True)
        with tempfile.TemporaryDirectory(prefix='.submediant-',dir=audio.parent) as adir, \
             tempfile.TemporaryDirectory(prefix='.submediant-',dir=video.parent) as vdir:
            wav=Path(adir)/'master.wav';movie=Path(vdir)/'result.mp4';errors=Path(vdir)/'ffmpeg.log'
            result.copy_wav(wav)
            count=(result.frames*options.fps+RATE-1)//RATE
            command=['ffmpeg','-nostdin','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{board.base.width}x{board.base.height}',
                '-r',str(options.fps),'-i','pipe:0','-i',str(wav),'-map','0:v:0','-map','1:a:0','-c:v','libx264','-threads','4',
                '-preset','veryfast','-crf','19','-pix_fmt','yuv420p','-c:a','alac','-metadata',f'title={title}','-metadata','comment=submediant.diagram-v3:'+result.layout.diagram_identity,'-movflags','+faststart',str(movie)]
            with errors.open('wb') as log:
                proc=self.encoder.start(command,stdin=subprocess.PIPE,stderr=log)
                try:
                    for i in range(count): proc.stdin.write(board.frame(i,options.fps).tobytes())
                    proc.stdin.close();status=proc.wait()
                except BrokenPipeError:
                    proc.wait()
                    raise RuntimeError('FFmpeg failed: '+errors.read_text(errors='replace')) from None
                finally:
                    if proc.poll() is None: proc.kill();proc.wait()
                    if not proc.stdin.closed:
                        try: proc.stdin.close()
                        except OSError: pass
                require(status==0,'FFmpeg failed: '+errors.read_text(errors='replace'))
            wav.replace(audio);movie.replace(video)
        return audio,video
