"""One-execution stereo performance/mastering export with a bottom-row view."""
from pathlib import Path
import json
import shutil
import subprocess
import tempfile
import numpy as np
from .component_model import RATE,SignalRef,require
from .mastering_model import MasteringSettings
from .mastering_dsp import MasteringEngine
from .mastering_view import MasteringObservations,MasteringProjection,MasteringBoard
from .production_model import BusLayout
from .production_audio import file_hash
from .output_paths import check_output_paths
from .studio_video import VideoOptions


class MasteringPerformanceExporter:
    """A live performance export; reopening historical masters is a separate API.

    Inject through MasteringConfig to select the mastering engine/meter. The
    supplied equipment session owns synthesis, skins and the video encoder.
    Temporary signals remain alive until all preview/movie frames are painted.
    """
    def __init__(self,engine: MasteringEngine):self.engine=engine

    def export(self,session,audio,*,settings=MasteringSettings(),video=None,preview=None,metadata=None,options=None,preview_seconds=8.):
        """Synthesize once, master once, then publish PCM24 and optional visuals.

        The view uses the live console's exact floating L/R outputs, not an
        existing production remix. Live envelope resolution is 10 ms; whole-track
        statistics are fixed labels. Video audio is lossless ALAC from the actual
        delivered PCM24 WAV, including its declared mastering tail.
        """
        from .performance_execution import compile_performance
        require(isinstance(settings,MasteringSettings),'Expected mastering settings')
        options=options or VideoOptions();require(isinstance(options,VideoOptions),'Expected video options')
        require(options.config_path is None,'Equipment view comes from its component model')
        require(type(preview_seconds) in (int,float) and np.isfinite(preview_seconds) and preview_seconds>=0,'Invalid preview time')
        audio=Path(audio);outputs=[Path(p) for p in (audio,video,preview,metadata) if p is not None]
        require(preview is None or Path(preview).suffix.lower()=='.png','Preview must be PNG')
        check_output_paths((session.song.source_path,session.studio.source_path,session.binding.source_path,options.cover,options.sequence_path),outputs)
        self.engine.preflight(BusLayout.STEREO)
        if video is not None:session.video.encoder.preflight()
        plan=compile_performance(session.song,session.studio,session.binding,session.layout,default_skin=options.skin or session.studio.skin,video=True,parameters=session.renderer.parameters,interpreter=session.interpreter)
        require(tuple(plan.master_ports)==('left','right'),'Combined mastering view requires a stereo console')
        audio.parent.mkdir(parents=True,exist_ok=True)
        with tempfile.TemporaryDirectory(prefix='.mastered-performance-',dir=audio.parent) as temporary:
            root=Path(temporary)
            with session.renderer.render(session.song,session.studio,session.binding,plan,spool=True) as result:
                studio=plan.effective_studio;mixer=studio.master.device
                source=root/'console.npy';mixed=np.lib.format.open_memmap(source,mode='w+',dtype='<f8',shape=(result.frames,2))
                refs=tuple(SignalRef((mixer,),p) for p in plan.master_ports)
                for start in range(0,result.frames,4096):
                    stop=min(result.frames,start+4096)
                    for ch,ref in enumerate(refs):mixed[start:stop,ch]=result.signals[ref][start:stop]
                mixed.flush();del mixed
                source_hash=file_hash(source);observations=MasteringObservations()
                report=self.engine.render(source,result.frames,RATE,BusLayout.STEREO,settings,root,observations=observations)
                require(file_hash(source)==source_hash,'Displayed console input changed while mastering')
                report['visualization']=dict(format='submediant.mastering-view',version=1,performanceRenderId=result.render_id,
                    diagramIdentity=result.layout.diagram_identity,layoutTensions=[t.to_dict() for t in studio.layout_tensions],
                    source='Exact live floating console outputs',sourceSha256=source_hash,mixer=mixer,ports=list(plan.master_ports),
                    observationResolutionSeconds=.01,stageRates={k:v.rate for k,v in observations.stages.items()},
                    compensatedSchedulingLatencyFrames=0,sourceTiming=('Acoustic propagation and microphone algorithmic latency preserved in live signals'
                                  if hasattr(studio,'emitters') else 'Direct electrical routing at the performance clock'),
                    settings=settings.to_dict())
                staged={audio:root/'master-24bit.wav'}
                if preview is not None or video is not None:
                    from .visual import load_cover
                    board=session.video.boards.create(result,options.title or session.song.title,studio,load_cover(options.cover) if options.cover else None,options.skin or studio.skin)
                    projection=MasteringProjection.build(mixer,plan.master_ports,settings)
                    require(not {s.component.id for s in projection.stages}&{d.id for d in studio.devices},'Mastering component IDs collide with equipment')
                    board=MasteringBoard(board,projection,observations,report)
                    if preview is not None:
                        require(preview_seconds<report['outputFrames']/settings.output_rate,'Preview time exceeds master')
                        picture=root/'preview.png';board.frame(int(preview_seconds*options.fps),options.fps).save(picture);staged[Path(preview)]=picture
                    if video is not None:
                        movie=root/'mastering.mp4';self._movie(session.video.encoder,board,root/'master-24bit.wav',movie,root,options,report)
                        staged[Path(video)]=movie
                if metadata is not None:
                    document=root/'report.json';document.write_text(json.dumps(report,indent=2,allow_nan=False)+'\n');staged[Path(metadata)]=document
                # Each destination is replaced atomically only after all processing.
                # This is not a multi-file transaction, matching equipment export.
                for destination,source_path in staged.items():
                    destination.parent.mkdir(parents=True,exist_ok=True)
                    with tempfile.TemporaryDirectory(prefix='.mastered-publish-',dir=destination.parent) as publication:
                        candidate=Path(publication)/'output';shutil.copyfile(source_path,candidate);candidate.replace(destination)
                return report

    def _movie(self,encoder,board,audio,movie,root,options,report):
        errors=root/'ffmpeg.log';count=(report['outputFrames']*options.fps+report['outputRate']-1)//report['outputRate']
        command=['ffmpeg','-nostdin','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{board.width}x{board.height}',
            '-r',str(options.fps),'-i','pipe:0','-i',str(audio),'-map','0:v:0','-map','1:a:0','-c:v','libx264','-threads','4',
            '-preset','veryfast','-crf','19','-pix_fmt','yuv420p','-c:a','alac','-metadata',
            'comment=submediant.mastering-view-v1:'+report['visualization']['diagramIdentity'],'-movflags','+faststart',str(movie)]
        with errors.open('wb') as log:
            process=encoder.start(command,stdin=subprocess.PIPE,stderr=log)
            try:
                for i in range(count):process.stdin.write(board.frame(i,options.fps).tobytes())
                process.stdin.close();status=process.wait()
            except BrokenPipeError:
                process.wait();raise RuntimeError('FFmpeg failed: '+errors.read_text(errors='replace')) from None
            finally:
                if process.poll() is None:process.kill();process.wait()
                if not process.stdin.closed:process.stdin.close()
            require(status==0,'FFmpeg failed: '+errors.read_text(errors='replace'))
        # Decode both containers to the same signed PCM24 and compare streaming
        # hashes, proving muxing did not change the delivered master samples.
        def decoded_hash(path):
            target=root/('decoded-'+path.suffix[1:]+'.pcm')
            subprocess.run(['ffmpeg','-v','error','-y','-nostdin','-i',str(path),'-map','0:a:0','-c:a','pcm_s24le','-f','s24le',str(target)],capture_output=True,check=True,timeout=180)
            require(target.stat().st_size==report['outputFrames']*6,'Movie audio extent differs from master')
            return file_hash(target)
        require(decoded_hash(audio)==decoded_hash(movie),'Movie audio differs from delivered PCM24 master')
