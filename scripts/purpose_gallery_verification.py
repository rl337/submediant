"""Bounded decoded-media checks shared by the gallery's flat presentations."""
from pathlib import Path
from hashlib import sha256
import subprocess
import numpy as np
from submediant.component_model import require
from submediant.static_plate_pcm import PlatePcmWave
from submediant.static_plate_export import _pcm_digest


def invoke(ffmpeg,args):
    subprocess.run([ffmpeg,'-nostdin','-v','error',*map(str,args)],check=True,timeout=600)


def verify_movie(ffmpeg,movie,audio,frames,path,cuts=()):
    from PIL import Image,ImageStat,ImageChops
    with PlatePcmWave(audio) as source:depth=source.info['bytesPerSample']*8
    decoded=path/'decoded.wav'
    invoke(ffmpeg,['-y','-i',movie,'-map','0:a:0','-c:a',f'pcm_s{depth}le',decoded])
    with PlatePcmWave(audio) as a,PlatePcmWave(decoded) as b:require(a.info==b.info,'Decoded audio extent or clock changed')
    require(_pcm_digest(audio)==_pcm_digest(decoded),'Lossless movie changed selected PCM');decoded.unlink()
    md5=path/'video-frames.md5';invoke(ffmpeg,['-y','-i',movie,'-map','0:v:0','-f','framemd5',md5])
    require(sum(bool(l and not l.startswith('#')) for l in md5.read_text().splitlines())==frames,'Movie frame count differs')
    errors=[]
    if cuts:
        folder=path/'decoded-cuts';folder.mkdir(exist_ok=True)
        expression="select='"+'+'.join(f'eq(n,{n})' for n,image in cuts)+"'"
        invoke(ffmpeg,['-y','-i',movie,'-vf',expression,'-fps_mode','passthrough',folder/'%02d.png'])
        for i,(frame,reference) in enumerate(cuts,1):
            with Image.open(folder/f'{i:02d}.png') as actual,Image.open(reference) as expected:
                require(actual.size==expected.size,'Decoded context size changed')
                rms=ImageStat.Stat(ImageChops.difference(actual.convert('RGB'),expected.convert('RGB'))).rms
                error=(sum(v*v for v in rms)/3)**.5;require(error<8,'Decoded context differs from authored image');errors.append(error)
    return dict(exactPcm=True,frames=frames,contextCutRmsErrors=errors)


def pcm_values(block,width):
    require(width in (2,3),'Gallery verification supports PCM16 or PCM24')
    if width==2:return np.frombuffer(block,dtype='<i2').astype(float)/32768
    data=np.frombuffer(block,dtype=np.uint8).reshape(-1,3).astype(np.int32)
    return ((data[:,0]|(data[:,1]<<8)|(data[:,2]<<16))<<8>>8).astype(float)/8388608


def video_stream_hash(ffmpeg,path):
    digest=sha256()
    process=subprocess.Popen([ffmpeg,'-nostdin','-v','error','-i',str(path),'-map','0:v:0','-c:v','copy','-f','h264','pipe:1'],stdout=subprocess.PIPE,stderr=subprocess.DEVNULL)
    try:
        while True:
            block=process.stdout.read(65536)
            if not block:break
            digest.update(block)
        require(process.wait(timeout=60)==0,'Could not verify playback video stream')
    finally:
        process.stdout.close()
        if process.poll() is None:process.kill();process.wait()
    return digest.hexdigest()


def verify_playback(ffmpeg,movie,source_audio,path,video_source=None):
    decoded=path/'decoded-playback.wav';invoke(ffmpeg,['-y','-i',movie,'-map','0:a:0','-c:a','pcm_s24le',decoded])
    with PlatePcmWave(source_audio) as source,PlatePcmWave(decoded) as output:
        require(output.info['rate']==source.info['rate'] and output.info['channels']==source.info['channels'] and abs(output.info['frames']-source.info['frames'])<=1024,'Playback derivative clock or extent differs')
        peak=0.;squares=0.;count=0;reference_energy=0.;decoded_energy=0.;cross=0.;error_energy=0.
        while True:
            block=output.readframes(4096)
            if not block:break
            values=pcm_values(block,3);peak=max(peak,float(np.max(np.abs(values))));squares+=float(np.sum(values*values));count+=len(values)
            original=pcm_values(source.readframes(len(values)//output.info['channels']),source.info['bytesPerSample']);heard=values[:len(original)]
            reference_energy+=float(np.sum(original*original));decoded_energy+=float(np.sum(heard*heard));cross+=float(np.sum(original*heard));error_energy+=float(np.sum((original-heard)**2))
    decoded.unlink();require(1e-6<peak<.9999,'Playback derivative is silent or clipped')
    similarity=cross/max(1e-30,(reference_energy*decoded_energy)**.5);relative_error=(error_energy/max(1e-30,reference_energy))**.5
    require(similarity>.95 and relative_error<.35,'Playback derivative does not match the selected soundtrack')
    if video_source is not None:require(video_stream_hash(ffmpeg,movie)==video_stream_hash(ffmpeg,video_source),'Playback derivative changed the encoded video stream')
    return dict(codec='AAC-LC',decoded=True,peak=peak,rms=(squares/count)**.5,sourceSimilarity=similarity,relativeRmsError=relative_error,videoStreamCopied=video_source is not None)


def verify_concatenated_pcm(combined,parts):
    expected=sha256();actual=sha256();frames=0
    for path in parts:
        with PlatePcmWave(path) as stream:
            frames+=stream.info['frames']
            while True:
                block=stream.readframes(4096)
                if not block:break
                expected.update(block)
    with PlatePcmWave(combined) as stream:
        require(stream.info['frames']==frames,'Comparison PCM extent changed')
        while True:
            block=stream.readframes(4096)
            if not block:break
            actual.update(block)
    require(actual.digest()==expected.digest(),'Comparison audition changed a master PCM stream')
