"""Render each retained plate once, encode exact holds, verify and publish together."""
from dataclasses import dataclass,asdict
from pathlib import Path
from hashlib import sha256
from time import perf_counter
import json,os,shutil,subprocess,tempfile,wave,threading
from pyiv import Config
from .component_model import require,integer,canonical,identity
from .production_audio import file_hash
from .observation_bundle import copy_verified
from .static_plate_model import StaticPlatePlan,FlatPlateOutput,compile_plate_schedule
from .static_plate_artwork import StaticPlateArtwork,audio_ancestors
from .static_plate_pcm import PlatePcmWave
from .static_plate_tools import SvgPlateRasterizer,PlateVideoEncoder,PlateRasterizerOptions,PlateEncoderOptions
from .equipment_representation import EquipmentViewConfig


@dataclass(frozen=True)
class StaticPlateLimits:
    max_source_bytes: int=512*1024**2
    max_working_bytes: int=256*1024**2
    max_asset_bytes: int=512*1024**2
    max_frame_visits: int=36000
    def __post_init__(self):
        for name in ('max_source_bytes','max_working_bytes','max_asset_bytes'):integer(getattr(self,name),1,4*1024**3,name)
        integer(self.max_frame_visits,1,36000,'encoded frame visits')


def _wave_info(path,*,max_seconds=246):
    with PlatePcmWave(path,max_seconds=max_seconds) as audio:return audio.info


def _soundtrack(source,target,schedule,info):
    zero=b'\x00'*(4096*info['channels']*info['bytesPerSample'])
    with PlatePcmWave(source) as src,wave.open(str(target),'wb') as dst:
        dst.setnchannels(info['channels']);dst.setsampwidth(info['bytesPerSample']);dst.setframerate(info['rate'])
        remaining=schedule.audio_offset_samples
        while remaining:
            n=min(remaining,4096);dst.writeframesraw(zero[:n*info['channels']*info['bytesPerSample']]);remaining-=n
        remaining=info['frames']
        while remaining:
            n=min(remaining,4096);data=src.readframes(n)
            require(len(data)==n*info['channels']*info['bytesPerSample'],'Source WAV is truncated');dst.writeframesraw(data);remaining-=n
        require(src.readframes(1)==b'','Source WAV has unexpected extra PCM')


def _validate_image(path,output):
    from PIL import Image
    with Image.open(path) as image:
        require(image.format=='PNG' and image.size==(output.width,output.height),'Rasterized plate has incompatible dimensions/format')
        require(image.mode in ('RGB','RGBA'),'Rasterized plate must contain RGB pixels')
        if image.mode=='RGBA':
            background=Image.new('RGBA',image.size,'white');background.alpha_composite(image);pixels=background.convert('RGB')
        else:pixels=image.copy()
        pixels.save(path,format='PNG')


def _pcm_digest(path):
    h=sha256()
    with PlatePcmWave(path,max_seconds=600) as src:
        while True:
            data=src.readframes(4096)
            if not data:break
            h.update(data)
    return h.hexdigest()


class StaticPlateExporter:
    implementation_id='submediant.static-presentation-export-v1'
    def __init__(self,artwork: StaticPlateArtwork,rasterizer: SvgPlateRasterizer,encoder: PlateVideoEncoder,limits: StaticPlateLimits):
        self.artwork,self.rasterizer,self.encoder,self.limits=artwork,rasterizer,encoder,limits
    def export(self,reader,plan,output,audio,destination,*,protected=()):
        require(isinstance(plan,StaticPlatePlan) and isinstance(output,FlatPlateOutput),'Expected typed static presentation values')
        reader.check();require(reader.bytes_verified and reader.qualified_producers,'Static production export requires verified qualified retained producers')
        lineage=audio_ancestors(reader,plan.audio_stage)
        from .observation_plan_model import ObservationStageKind
        require(reader.fragments[plan.audio_stage].producer.stage.kind in (ObservationStageKind.MIX,ObservationStageKind.MASTER),'Select an actual completed mix or master audio output')
        expected=reader.fragments[plan.audio_stage].audio_hash
        audio,destination=Path(audio),Path(destination)
        require(not destination.exists() and not destination.is_symlink(),'Presentation output already exists')
        for source in (reader.path,audio,*map(Path,protected)):
            a,b=destination.resolve(),source.resolve()
            require(not a.is_relative_to(b) and not b.is_relative_to(a),'Presentation destination overlaps protected data')
        size=audio.stat().st_size;require(1<=size<=self.limits.max_source_bytes,'Source audio exceeds byte bound')
        pixel_bytes=output.width*output.height*3
        working_bytes=output.width*output.height*24+16*1024**2
        require(working_bytes<=self.limits.max_working_bytes,'Plate decode/encoding working budget exceeded')
        require(len(plan.plates)*pixel_bytes<=self.limits.max_asset_bytes,'Plate asset budget exceeded')
        raster_backend=self.rasterizer.preflight();encoder_backend=self.encoder.preflight()
        destination.parent.mkdir(parents=True,exist_ok=True)
        require(shutil.disk_usage(destination.parent).free>=size*3+self.limits.max_asset_bytes,'Insufficient disk for staged plate export')
        start=perf_counter()
        with tempfile.TemporaryDirectory(prefix='.static-plates-',dir=destination.parent) as temporary:
            stage=Path(temporary);private=stage/'source-private.wav';copy_verified(audio,private,size,expected);info=_wave_info(private)
            schedule=compile_plate_schedule(plan,output,audio_rate=info['rate'],audio_frames=info['frames'])
            require(schedule.video_frames<=self.limits.max_frame_visits,'Encoding frame visits exceed budget')
            boundary_count=len({f for hold in schedule.intervals for f in (hold.start_frame,hold.stop_frame-1)})
            require((len(plan.plates)+boundary_count)*(pixel_bytes+65536)<=self.limits.max_asset_bytes,'Plate and decoded-boundary asset budget exceeded')
            soundtrack_bytes=schedule.soundtrack_frames*info['channels']*info['bytesPerSample']+4096
            required_disk=size+soundtrack_bytes*4+self.limits.max_asset_bytes
            require(shutil.disk_usage(stage).free>=required_disk,'Insufficient disk for scheduled audio and verification staging')
            # The selected audio hash alone is insufficient: reject mismatched
            # retained clock/extent where output port samples were retained.
            from .observation_plan_model import SampleRequirement
            samples=[a.data.window for a in reader.plan.acquisitions if isinstance(a.data,SampleRequirement) and a.subject.stage.id==plan.audio_stage and a.data.window.rate==info['rate']]
            require(samples and any(w.frames==info['frames'] for w in samples),'Source WAV extent/clock disagrees with retained output stage')
            assets=stage/'plates';assets.mkdir();records={}
            for plate in plan.plates:
                rendered=self.artwork.render(reader,plate,output,audio_stage=plan.audio_stage)
                svg,png=assets/(plate.id+'.svg'),assets/(plate.id+'.png');svg.write_text(rendered.svg)
                require(svg.stat().st_size<=self.limits.max_asset_bytes,'Plate SVG exceeds asset budget')
                self.rasterizer.render(svg,png)
                require(png.stat().st_size<=self.limits.max_asset_bytes,'Rasterized PNG exceeds asset budget')
                _validate_image(png,output)
                require(sum(p.stat().st_size for p in assets.iterdir())<=self.limits.max_asset_bytes,'Actual plate assets exceed aggregate byte budget')
                records[plate.id]=dict(svg='plates/'+svg.name,png='plates/'+png.name,svgSha256=file_hash(svg),pngSha256=file_hash(png),provenance=rendered.metadata)
            artwork_seconds=perf_counter()-start
            soundtrack=stage/'soundtrack.wav';_soundtrack(private,soundtrack,schedule,info)
            chapters=stage/'chapters.ffmetadata';self._chapters(chapters,plan,schedule)
            movie=stage/'presentation.mp4';self._encode(stage,movie,soundtrack,chapters,plan,schedule,records)
            verification=self._verify(stage,movie,soundtrack,schedule,info,records)
            private.unlink()
            manifest=dict(format='submediant.static-presentation',version=1,renderer=self.implementation_id,title=plan.title,
                          plan=canonical(plan),planId=plan.identity,output=asdict(output),schedule=asdict(schedule),
                          selectedAudio=dict(stage=plan.audio_stage,fragment=reader.fragments[plan.audio_stage].identity,sourceSha256=expected,**info),
                          timeline=dict(policy=plan.audio_mode.value,audioOffsetSamples=schedule.audio_offset_samples,soundtrackFrames=schedule.soundtrack_frames,
                                        performanceVideoFrames=schedule.performance_video_frames,outroVideoFrames=schedule.outro_video_frames,
                                        finalVideoFrameExtraSampleNumerator=schedule.final_frame_extra_samples,denominator=output.fps),
                          ancestors={id:reader.fragments[id].identity for id in sorted(lineage)},plates=records,video='presentation.mp4',videoSha256=file_hash(movie),
                          soundtrack='soundtrack.wav',soundtrackSha256=file_hash(soundtrack),verification=verification,
                          backends=dict(rasterizer=raster_backend,encoder=encoder_backend),
                          costs=dict(uniquePlateRenders=len(records),encodedFrames=schedule.video_frames,residentRgbFrames=1,workingBytesBound=working_bytes,workingScope='Python image buffers; rasterizer process governed by configured backend',frameBytes=pixel_bytes,artworkSeconds=artwork_seconds,totalSeconds=perf_counter()-start),
                          qualification=dict(scope='static flat plates only',releaseVideoQualified=False))
            (stage/'presentation.json').write_text(json.dumps(manifest,indent=2,allow_nan=False))
            # Reserve exclusively, then replace only our own empty directory. An
            # existing destination, including a concurrently published one, survives.
            destination.mkdir()
            try:os.replace(stage,destination)
            except BaseException:destination.rmdir();raise
        return manifest
    def _chapters(self,path,plan,schedule):
        titles={p.id:p.title for p in plan.plates}
        def escape(value):return value.replace('\\','\\\\').replace('=','\\=').replace(';','\\;').replace('#','\\#').replace('\n','\\\n')
        rows=[';FFMETADATA1','title='+escape(plan.title)]
        for hold in schedule.intervals:rows.extend(('[CHAPTER]',f'TIMEBASE=1/{schedule.output.fps}',f'START={hold.start_frame}',f'END={hold.stop_frame}','title='+escape(titles[hold.plate])))
        path.write_text('\n'.join(rows)+'\n')
    def _encode(self,stage,movie,soundtrack,chapters,plan,schedule,records):
        output=schedule.output;options=self.encoder.options;log=stage/'encode.log'
        command=[options.executable,'-nostdin','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{output.width}x{output.height}',
                 '-r',str(output.fps),'-i','pipe:0','-i',str(soundtrack),'-f','ffmetadata','-i',str(chapters),'-map','0:v:0','-map','1:a:0','-map_metadata','2','-map_chapters','2',
                 '-frames:v',str(schedule.video_frames),'-c:v','libx264','-threads',str(options.threads),'-preset','veryfast','-crf',str(options.crf),'-pix_fmt','yuv420p','-c:a','alac','-movflags','+faststart',str(movie)]
        from PIL import Image
        with log.open('wb') as errors:
            proc=self.encoder.start(command,stdin=subprocess.PIPE,stderr=errors)
            errors_seen=[];cancel=threading.Event()
            def feed():
                try:
                    for interval in schedule.intervals:
                        with Image.open(stage/records[interval.plate]['png']) as image:pixels=image.convert('RGB').tobytes()
                        for i in range(interval.start_frame,interval.stop_frame):
                            if cancel.is_set():return
                            proc.stdin.write(pixels)
                    proc.stdin.close()
                except BaseException as error:errors_seen.append(error)
            writer=threading.Thread(target=feed,name='static-plate-frames',daemon=True)
            try:
                writer.start();writer.join(timeout=options.timeout_seconds)
                require(not writer.is_alive(),'Static plate encoder timed out while consuming frames')
                if errors_seen:raise RuntimeError('Static plate frame delivery failed') from errors_seen[0]
                require(proc.wait(timeout=options.timeout_seconds)==0,'Static plate encoder failed; see owned encode log')
            finally:
                cancel.set()
                if proc.poll() is None:proc.kill();proc.wait()
                writer.join(timeout=5)
                if not writer.is_alive() and proc.stdin is not None and not proc.stdin.closed:
                    try:proc.stdin.close()
                    except OSError:pass
    def _verify(self,stage,movie,soundtrack,schedule,info,records):
        # Decode to bounded files; verify every delivered audio sample and frame.
        codec='pcm_s16le' if info['bytesPerSample']==2 else 'pcm_s24le'
        decoded=stage/'decoded-audio.wav'
        self.encoder.run(['-y','-i',movie,'-map','0:a:0','-c:a',codec,decoded],log=stage/'verify-audio.log')
        delivered=_wave_info(decoded,max_seconds=600)
        require(delivered=={**info,'frames':schedule.soundtrack_frames},'Delivered audio clock/channel/extent differs from selected soundtrack')
        digest=_pcm_digest(decoded)
        require(digest==_pcm_digest(soundtrack),'Delivered ALAC does not preserve complete selected PCM/timeline')
        decoded.unlink()
        frames=stage/'frames.framemd5';self.encoder.run(['-y','-i',movie,'-map','0:v:0','-f','framemd5',frames],log=stage/'verify-video.log')
        count=0
        with frames.open() as stream:
            for row in stream:
                if row.strip() and not row.startswith('#'):count+=1
        require(count==schedule.video_frames,'Decoded presentation frame count differs from schedule')
        frames.unlink()
        # Check the first/last frame of each hold against its expected raster.
        # This is bounded prototype image qualification, not a general release gate.
        checks=stage/'checks';checks.mkdir();points=sorted({frame for h in schedule.intervals for frame in (h.start_frame,h.stop_frame-1)})
        selection='+'.join('eq(n,'+str(frame)+')' for frame in points)
        self.encoder.run(['-y','-i',movie,'-map','0:v:0','-vf',"select='"+selection+"'",'-fps_mode','passthrough','-frames:v',len(points),checks/'cut-%03d.png'],log=stage/'verify-cuts.log')
        from PIL import Image,ImageChops,ImageStat
        boundary=[]
        for number,frame in enumerate(points,1):
            id=next(h.plate for h in schedule.intervals if h.start_frame<=frame<h.stop_frame);path=checks/f'cut-{number:03d}.png'
            with Image.open(path) as decoded:
                require(decoded.size==(schedule.output.width,schedule.output.height),'Decoded frame size differs')
                require(decoded.mode=='RGB','Decoded boundary must contain RGB pixels');decoded.load();actual=decoded;scores={}
                for key,record in records.items():
                    with Image.open(stage/record['png']) as expected:
                        require(expected.mode=='RGB','Prepared boundary reference must be RGB');expected.load()
                        stats=ImageStat.Stat(ImageChops.difference(actual,expected))
                        scores[key]=(sum(v*v for v in stats.rms)/3)**.5
                require(scores[id]<=8 and scores[id]<=min(scores.values())+.5,'Decoded cut frame does not match its scheduled plate')
            boundary.append(dict(frame=frame,plate=id,png=str(path.relative_to(stage)),sha256=file_hash(path),rgbRmsError=scores[id]))
        require(sum(p.stat().st_size for directory in (stage/'plates',checks) for p in directory.iterdir())<=self.limits.max_asset_bytes,'Verified image assets exceed aggregate budget')
        return dict(decodedPcmSha256=digest,allPcmSamplesMatched=True,decodedVideoFrames=count,audioRate=info['rate'],channels=info['channels'],bits=info['bytesPerSample']*8,boundaries=boundary)



class StaticPlateConfig(EquipmentViewConfig):
    def get_plate_limits(self):return StaticPlateLimits()
    def get_plate_rasterizer_options(self):return PlateRasterizerOptions()
    def get_plate_encoder_options(self):return PlateEncoderOptions()
    def get_plate_artwork_class(self):return StaticPlateArtwork
    def get_plate_rasterizer_class(self):return SvgPlateRasterizer
    def get_plate_encoder_class(self):return PlateVideoEncoder
    def get_plate_exporter_class(self):return StaticPlateExporter
    def configure(self):
        super().configure()
        for kind,options in ((StaticPlateLimits,self.get_plate_limits()),(PlateRasterizerOptions,self.get_plate_rasterizer_options()),(PlateEncoderOptions,self.get_plate_encoder_options())):self.register_instance(kind,options)
        for contract,implementation in ((StaticPlateArtwork,self.get_plate_artwork_class()),(SvgPlateRasterizer,self.get_plate_rasterizer_class()),(PlateVideoEncoder,self.get_plate_encoder_class()),(StaticPlateExporter,self.get_plate_exporter_class())):self.register(contract,implementation,singleton=True)
