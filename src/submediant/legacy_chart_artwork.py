"""Compose shared widgets into the historical video layout without touching PCM."""
from dataclasses import dataclass


@dataclass(frozen=True)
class ControlBody:
    """Use the native numeric artwork with captions supplied by the host layout."""
    model: object
    presentation: str
    orientation: str = 'horizontal'

    def arrange(self, context, width, height):
        from unchartable import NumericWidget,Group
        from unchartable.scene import Text
        styles=getattr(context.skin,'resolved_styles',None)
        reserve=max(40,styles['typography']['caption']['size']+styles['typography']['body']['size']+14) if styles else 40
        items=NumericWidget(' ',self.model,self.presentation,
            orientation=self.orientation).arrange(context,width,height+reserve)
        # Labels live in the already measured host row. Geometry remains native.
        return (Group(tuple(item for item in items if not isinstance(item,Text))),)


class Drawing:
    """Explicit canvas and shared artwork owner; Pillow still paints scene labels."""
    def __init__(self,image,artwork,theme):
        from PIL import ImageDraw
        self.image,self.artwork,self.theme=image,artwork,theme
        self.draw=ImageDraw.Draw(image)

    def __getattr__(self,name):return getattr(self.draw,name)

    def component(self,box,component,minimum=(1,1),color=None):
        from PIL import Image
        x,y,w,h=box;w,h=max(1,round(w)),max(1,round(h))
        size=(max(w,minimum[0]),max(h,minimum[1]))
        tile=Image.new('RGBA',size)
        self.artwork.paint(tile,self.theme,(0,0,*size),component,color=color)
        if size!=(w,h):tile=tile.resize((w,h),Image.Resampling.LANCZOS)
        self.image.paste(tile,(round(x),round(y)),tile)

    def symbol(self,box,name):
        from unchartable import SkinSymbol
        self.component(box,SkinSymbol('instrument',name))

    def control(self,box,position,presentation='knob'):
        from unchartable import NumericValue
        self.component(box,ControlBody(NumericValue(position,0,1,formatted=''),presentation),(64,64))

    def indicator(self,box,level):
        from unchartable import NumericValue,NumericWidget
        self.component(box,NumericWidget('activity',NumericValue(level,0,1,range_policy='clamp'),
            'indicator',show_text=False))

    def digits(self,box,text,color):
        from unchartable import SevenSegmentDisplay
        # Canonical 12-unit glyphs are rasterised by Unchartable, then fitted.
        display=SevenSegmentDisplay(text,digit_height=12,thickness=1,spacing=1,lit=color,unlit='#432e1c')
        width,_=display.measure(None)
        self.component(box,display,(max(1,__import__('math').ceil(width)),12))


    def plot(self,box,values,color,kind='waveform'):
        from PIL import Image
        x,y,w,h=box;size=(max(10,int(w)),max(10,int(h)))
        tile=Image.new('RGBA',size)
        getattr(self.artwork,kind)(tile,self.theme,(0,0,*size),values,color)
        if size!=(int(w),int(h)):tile=tile.resize((max(1,int(w)),max(1,int(h))),Image.Resampling.LANCZOS)
        self.image.paste(tile,(int(x),int(y)),tile)


def scope(draw,box,samples,color):
    import numpy as np
    if len(samples)>1:
        draw.plot(box,np.clip(np.asarray(samples,dtype=float)/32768,-1,1),color)


def spectrum(draw,box,levels,hold,color):
    from unchartable import NumericValue,NumericWidget
    x,y,w,h=box;cell=w/len(levels)
    for i,(value,peak) in enumerate(zip(levels,hold)):
        draw.component((x+i*cell,y,max(1,cell-2),h),NumericWidget('band',
            NumericValue(float(value),0,1,range_policy='clamp'),'segmented',
            orientation='vertical',segments=7,peak=float(peak),show_text=False,
            thresholds=((0,'low'),(5/7,'high')),segment_gap=1),(2,14),color=color)


def meter(draw,box,value,color):draw.control(box,min(1,max(0,float(value))),'gauge')
