"""Bounded PCM16/24 RIFF reader, including PCM extensible on Python 3.10+."""
from pathlib import Path
import struct
from .component_model import require,integer


class PlatePcmWave:
    """Read only packed integer mono/stereo PCM; never decode executable formats."""
    def __init__(self,path,*,max_seconds=246):
        self.path=Path(path);self.stream=self.path.open('rb')
        try:
            stream=self.stream;size=self.path.stat().st_size
            header=stream.read(12);require(len(header)==12 and header[:4]==b'RIFF' and header[8:]==b'WAVE','Expected little-endian RIFF/WAVE')
            require(struct.unpack('<I',header[4:8])[0]+8==size,'WAV container size differs from verified file')
            fmt=None;payload=None;position=12;chunks=0
            while position<size:
                chunks+=1;require(chunks<=64 and position+8<=size,'WAV chunk inventory exceeds bound')
                stream.seek(position);chunk=stream.read(8);kind,length=chunk[:4],struct.unpack('<I',chunk[4:])[0]
                start=position+8;end=start+length;require(end<=size,'Truncated WAV chunk')
                if kind==b'fmt ':
                    require(fmt is None and 16<=length<=64,'Invalid/duplicate PCM format chunk');fmt=stream.read(length)
                elif kind==b'data':require(payload is None,'Duplicate PCM data chunk');payload=(start,length)
                # Python 3.10/3.11 wave writers omit a final odd data pad.
                # Accept only that terminal data case, never an unpadded interior chunk.
                position=end if kind==b'data' and end==size else end+(length%2)
                require(position<=size,'Missing WAV chunk padding')
            require(fmt is not None and payload is not None,'WAV format or PCM data missing')
            kind,channels,rate,byte_rate,align,bits=struct.unpack('<HHIIHH',fmt[:16])
            require(channels in (1,2) and rate in (24000,48000) and bits in (16,24),'Unsupported WAV PCM clock/channels/precision')
            if kind==0xfffe:
                require(len(fmt)>=40 and struct.unpack('<H',fmt[16:18])[0]>=22,'Invalid extensible PCM format')
                valid,mask=struct.unpack('<HI',fmt[18:24])
                require(valid==bits and fmt[24:40]==bytes.fromhex('0100000000001000800000aa00389b71'),'Extensible WAV is not packed integer PCM')
                require(mask in ((0,1,4) if channels==1 else (0,3)),'Unsupported WAV channel order')
            else:require(kind==1,'WAV encoding is not integer PCM')
            width=bits//8;require(align==channels*width and byte_rate==rate*align and payload[1]%align==0,'PCM block alignment mismatch')
            frames=payload[1]//align;require(0<frames<=rate*max_seconds,'Unsupported PCM extent')
            self.info=dict(rate=rate,frames=frames,channels=channels,bytesPerSample=width)
            self.offset,self.length=payload;self.position=0;stream.seek(self.offset)
        except BaseException:self.stream.close();raise
    def readframes(self,count):
        integer(count,0,2**31-1,'PCM read frames');size=min(count*self.info['channels']*self.info['bytesPerSample'],self.length-self.position)
        data=self.stream.read(size);require(len(data)==size,'WAV PCM payload truncated');self.position+=len(data);return data
    def close(self):self.stream.close()
    def __enter__(self):return self
    def __exit__(self,*args):self.close()
