"""Offline reference decoding: SoundFile/libsndfile and explicit SciPy resampling.

No external executable is required. The optional decoder is imported only when
research audio is opened; procedural instrument playback does not depend on it.
"""
from hashlib import sha256
from math import gcd
import numpy as np
import scipy
from scipy.signal import resample_poly
from .component_model import RATE,integer,require


def read_reference_audio(path,*,max_seconds=120):
    """Return finite mono float64 samples at 24 kHz and conversion provenance.

    Stereo uses an arithmetic channel mean. No normalization or clipping is
    applied. This bounded whole-file reader belongs only to offline fitting.
    """
    integer(max_seconds,1,120,'reference duration limit')
    try: import soundfile as sf
    except ImportError as exc:
        raise RuntimeError('AIFF reference analysis requires pip install ".[research]"') from exc
    with sf.SoundFile(path) as source:
        integer(source.samplerate,8000,192000,'reference sample rate')
        require(source.channels in (1,2),'Reference must have one or two channels')
        require(0<source.frames<=source.samplerate*max_seconds,'Reference is empty or exceeds duration limit')
        rate=source.samplerate;channels=source.channels;subtype=source.subtype;format_name=source.format
        audio=source.read(frames=source.frames,dtype='float64',always_2d=True)
    require(np.isfinite(audio).all(),'Reference contains nonfinite samples')
    mono=audio.mean(axis=1)
    divisor=gcd(rate,RATE);up=RATE//divisor;down=rate//divisor
    converted=resample_poly(mono,up,down,window=('kaiser',5.0),padtype='constant') if up!=down else mono
    require(np.isfinite(converted).all(),'Nonfinite resampled reference')
    return converted,dict(source_rate=rate,source_channels=channels,source_subtype=subtype,source_format=format_name,
        target_rate=RATE,downmix='arithmetic channel mean; mono unchanged',normalization='none',
        decoder='soundfile/libsndfile',soundfile_version=sf.__version__,libsndfile_version=sf.__libsndfile_version__,
        resampler='scipy.signal.resample_poly',scipy_version=scipy.__version__,resample_up=up,resample_down=down,
        window=['kaiser',5.0],padding='constant zero',frames=len(converted),
        converted_f64le_sha256=sha256(converted.astype('<f8').tobytes()).hexdigest())
