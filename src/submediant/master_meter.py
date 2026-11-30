"""Injected, observational master-input meters; no gain changes or mastering DSP."""
from dataclasses import dataclass
from pathlib import Path
import math
import re
import shutil
import subprocess
import tempfile
import numpy as np
from .component_model import require, identity, RATE
from .production_audio import open_audio, file_hash
from .production_model import BusLayout


@dataclass(frozen=True)
class MeterOptions:
    executable: str='ffmpeg'
    def __post_init__(self):require(isinstance(self.executable,str) and self.executable,'Expected meter executable')


class MasterInputMeter:
    """FFmpeg ebur128 plus native per-channel RMS/peak and uncentered correlation.

    Short-term means maximum eligible three-second window sampled every 100 ms.
    Tool summary precision is 0.1 LU/dB. Undefined/gated values are JSON null.
    """
    implementation_id='submediant.ffmpeg-ebur128-master-input-v1'
    def __init__(self,options: MeterOptions):self.options=options;self._tool=None
    def preflight(self):
        if self._tool is not None:return self._tool
        executable=shutil.which(self.options.executable)
        require(executable is not None,'FFmpeg meter unavailable; provide --ffmpeg or add it to PATH')
        version=subprocess.run([executable,'-version'],capture_output=True,text=True,check=True,timeout=15).stdout
        probe=subprocess.run([executable,'-hide_banner','-h','filter=ebur128'],capture_output=True,text=True,check=True,timeout=15)
        require('true' in probe.stdout and 'peak' in probe.stdout,'FFmpeg needs ebur128 true-peak support')
        self._tool=dict(executableSha256=file_hash(executable),version=version.strip(),
            filter='ebur128=peak=true:framelog=info',summaryPrecision=0.1,
            implementation=self.implementation_id)
        self.executable=executable
        return self._tool
    def measure(self,path,frames,layout: BusLayout,rate=RATE):
        require(isinstance(layout,BusLayout) and type(rate) is int and rate in (RATE,48000),'Unsupported measurement profile')
        tool=self.preflight();samples=open_audio(path,frames,len(layout.channels))
        squares=np.zeros(len(layout.channels));peaks=np.zeros(len(layout.channels));products=np.zeros((len(layout.channels),)*2)
        with tempfile.TemporaryDirectory(prefix='submediant-meter-') as directory:
            raw=Path(directory)/'input.f64'
            with raw.open('wb') as stream:
                for start in range(0,frames,4096):
                    block=samples[start:start+4096]
                    require(np.isfinite(block).all(),'Nonfinite meter input')
                    peaks=np.maximum(peaks,np.max(np.abs(block),axis=0));squares+=np.sum(block*block,axis=0);products+=block.T@block
                    stream.write(block.astype('<f8').tobytes())
            args=['-hide_banner','-nostats','-f','f64le','-ar',str(rate),'-ac',str(len(layout.channels)),
                '-channel_layout',layout.ffmpeg,'-i',str(raw),'-af',tool['filter'],'-f','null','-']
            completed=subprocess.run([self.executable,*args],capture_output=True,text=True,check=True,timeout=120)
        require(len(completed.stderr)<=2_000_000,'Meter report exceeded bounded log budget')
        summary=completed.stderr.rsplit('Summary:',1)[-1]
        def scalar(pattern):
            match=re.search(pattern,summary)
            require(match is not None,'Unrecognized FFmpeg meter summary')
            value=float(match[1]);return value if math.isfinite(value) else None
        integrated=scalar(r'\bI:\s*([-+\w.]+) LUFS')
        lra=scalar(r'\bLRA:\s*([-+\w.]+) LU')
        true_peak=scalar(r'Peak:\s*([-+\w.]+) dBFS')
        shorts=[float(v) for v in re.findall(r'\bS:\s*(-?[\d.]+)',completed.stderr)]
        short=max(shorts,default=-120)
        correlations=[dict(channels=[layout.channels[i],layout.channels[j]],value=float(products[i,j]/math.sqrt(squares[i]*squares[j]))
            if squares[i]>0 and squares[j]>0 else None) for i in range(len(layout.channels)) for j in range(i+1,len(layout.channels))]
        return dict(format='submediant.master-input-measurement',version=1,layout=layout.value,channels=list(layout.channels),
            sampleRate=rate,frames=frames,originFrame=0,backend=tool,backendId=identity(tool),
            samplePeak=peaks.tolist(),rms=np.sqrt(squares/frames).tolist(),correlation=correlations,
            integratedLufs=integrated if frames>=.4*rate and integrated is not None and integrated>-70 else None,
            maximumShortTermLufs=short if frames>=3*rate and short>-120 else None,
            loudnessRangeLu=lra if frames>=3*rate and integrated is not None and integrated>-70 else None,
            truePeakDbtp=true_peak,undefinedPolicy='null for zero-energy correlations, gated integrated loudness and insufficient loudness windows',
            scope='Unprocessed floating-point master input; no gain change or distribution target; initial analytic-fixture qualification')
