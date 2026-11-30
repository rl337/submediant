"""One fixed-scale split meter, shared by component and mastering painters."""
from dataclasses import dataclass
import math
import numpy as np
from .component_model import require


@dataclass(frozen=True)
class StereoLevelReading:
    rms: tuple[float,float]
    peak: tuple[float,float]
    def __post_init__(self):
        for values in (self.rms,self.peak):
            require(isinstance(values,tuple) and len(values)==2 and all(math.isfinite(v) and v>=0 for v in values),'Invalid stereo level reading')


def stereo_level_reading(left,right):
    """Measure actual matching mono windows; never synthesize a second channel."""
    from .equipment_skins import rms_peak
    require(left.ndim==right.ndim==1 and len(left)==len(right),'Stereo observation windows must align')
    a,b=rms_peak(left),rms_peak(right)
    return StereoLevelReading((a[0],b[0]),(a[1],b[1]))


def paint_stereo_levels(image,box,reading):
    """Two 18-cell strips inside the 48-pixel mono LED footprint, -60..0 dBFS."""
    from PIL import ImageDraw
    from .visual import font
    x,y,w,h=box;require(w>=48 and h>=80,'Stereo level widget needs its measured footprint')
    d=ImageDraw.Draw(image);top=y+24;bottom=y+h-6;gap=5;pad=4;cell_width=(w-2*pad-gap)/2
    for channel,label in enumerate(('L','R')):
        left=x+pad+channel*(cell_width+gap)
        d.text((left+cell_width/2-4,y+3),label,font=font(10,True),fill='#e6eadc')
        d.rounded_rectangle((left-2,top-2,left+cell_width+2,bottom+2),radius=3,fill='#10150f',outline='#766a50')
        db=20*math.log10(max(1e-6,reading.rms[channel]));level=float(np.clip((db+60)/60,0,1))
        cell=(bottom-top-2*17)/18
        for i in range(18):
            color=('#55dc70' if i<12 else '#f5c94b' if i<16 else '#f45d42') if i<round(level*18) else '#263023'
            yy=bottom-(i+1)*cell-i*2;d.rectangle((left,yy,left+cell_width,yy+cell),fill=color)
