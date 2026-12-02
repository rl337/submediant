"""Owning, injectable rasterizer/encoder boundaries for static presentation exports."""
from dataclasses import dataclass
from pathlib import Path
import json,shutil,subprocess
from .component_model import require,integer,identity
from .studio_video import VideoEncoder


@dataclass(frozen=True)
class PlateRasterizerOptions:
    # Trusted application configuration, never loaded from observation documents.
    command: tuple[str,...]=('resvg',)
    implementation: str='resvg-executable-unqualified'
    timeout_seconds: int=120
    def __post_init__(self):
        require(isinstance(self.command,tuple) and self.command and all(isinstance(a,str) and a for a in self.command),'Invalid SVG rasterizer command')
        require(isinstance(self.implementation,str) and self.implementation,'Rasterizer needs an implementation/version identity')
        integer(self.timeout_seconds,1,600,'rasterizer timeout')


class SvgPlateRasterizer:
    """Small replaceable interface; the default executable follows resvg in/out args."""
    def __init__(self,options: PlateRasterizerOptions):self.options=options
    def preflight(self):
        require(shutil.which(self.options.command[0]) is not None,'Configured SVG rasterizer is unavailable')
        return dict(implementation=self.options.implementation,configuration=identity(self.options))
    def render(self,svg,png):
        subprocess.run([*self.options.command,str(svg),str(png)],check=True,stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE,timeout=self.options.timeout_seconds)


@dataclass(frozen=True)
class PlateEncoderOptions:
    executable: str='ffmpeg'
    threads: int=2
    crf: int=19
    timeout_seconds: int=600
    def __post_init__(self):
        require(isinstance(self.executable,str) and self.executable,'Expected FFmpeg executable')
        integer(self.threads,1,16,'encoder threads');integer(self.crf,0,30,'encoder CRF');integer(self.timeout_seconds,1,3600,'encoder timeout')


class PlateVideoEncoder(VideoEncoder):
    def __init__(self,options: PlateEncoderOptions):self.options=options
    def preflight(self):
        require(shutil.which(self.options.executable) is not None,'Configured plate FFmpeg executable is unavailable')
        completed=subprocess.run([self.options.executable,'-nostdin','-hide_banner','-encoders'],capture_output=True,check=True,timeout=20)
        encoders=completed.stdout.decode(errors='replace');require('libx264 ' in encoders and ' alac ' in encoders,'Plate export requires libx264 and ALAC')
        version=subprocess.run([self.options.executable,'-version'],capture_output=True,check=True,timeout=20).stdout.decode(errors='replace').splitlines()[0]
        return dict(implementation='submediant.static-plate-ffmpeg-v1',version=version,configuration=identity(self.options))
    def run(self,args,*,log):
        try:
            with Path(log).open('wb') as errors:
                subprocess.run([self.options.executable,'-nostdin','-v','error',*map(str,args)],stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=errors,check=True,timeout=self.options.timeout_seconds)
        except (subprocess.CalledProcessError,subprocess.TimeoutExpired) as error:
            with Path(log).open('rb') as stream:
                stream.seek(max(0,Path(log).stat().st_size-4096));detail=stream.read(4096).decode(errors='replace')
            raise RuntimeError('Plate FFmpeg operation failed: '+detail) from error
