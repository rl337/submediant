"""Lazy Unchartable drawing boundary for existing Pillow equipment canvases.

Submediant passes measured values and allocated rectangles; this adapter owns no
DSP, layout policy or skin-specific geometry. Imports remain audio-only safe.
"""
from collections import OrderedDict


class EquipmentPackArtwork:
    def __init__(self):
        self._sessions = OrderedDict()

    def create_registry(self):
        """Override in the Config-selected artwork class for external sources."""
        from .skin_packs import equipment_skin_registry
        return equipment_skin_registry()

    def session(self, theme):
        if theme in self._sessions:
            self._sessions.move_to_end(theme)
            return self._sessions[theme]
        from dataclasses import replace
        from unchartable import PillowChartConfig, create_render_session, skin_pack_palette
        # Custom typed palettes retain their selected geometry family. Arbitrary
        # external IDs use their own pack without a renderer-name dispatch.
        registry = self.create_registry()
        ids = {entry.id for entry in registry.discover()}
        from .skin_model import SkinStyle, resolve_skin
        try: original=resolve_skin(theme.id)
        except ValueError: original=None
        selected=theme.id if theme.id in ids and (original is None or original.style is theme.style) else theme.style.value
        if selected not in ids and theme.style is SkinStyle.CHROME_PEDAL:
            # Chrome cases and controls are native. Signal widgets use the shared digital pack.
            selected = SkinStyle.LED_CITY.value
        pack = registry.load(selected)
        p=theme.excerpt
        if pack.manifest.id != theme.id:
            # Host source palettes are nonempty; the pack contract requires six.
            colors=(*theme.full_song.source_colors,theme.full_song.output)
            tokens=dict(pack.manifest.tokens, surface=p.panel, ink=p.ink,
                        accent=p.source_colors[0], edge_idle=p.edge, edge_live=p.source_colors[0])
            pack=replace(pack,manifest=replace(pack.manifest,tokens=tokens,
                palette=dict(canvas=p.background,text=p.ink,grid=p.edge,
                             series=[colors[i%len(colors)] for i in range(6)])))
        class Config(PillowChartConfig):
            def get_skin_pack(self):return pack
            def get_widget_skin(self):return skin_pack_palette(pack)
        session=create_render_session(Config)
        self._sessions[theme]=session
        if len(self._sessions)>16:self._sessions.popitem(last=False)
        return session

    def paint(self, image, theme, box, component, *, color=None):
        from unchartable import Scene
        from unchartable.components import LayoutContext
        x,y,w,h=box
        w,h=int(w),int(h)
        if w<1 or h<1:raise ValueError('Equipment artwork requires positive bounds')
        session=self.session(theme);f=session.figures
        context=LayoutContext(f.renderer,f.chart_layout,f.skin,f.graphs,f.composer,f.skin_pack)
        if color is not None:
            from dataclasses import replace
            pack=context.skin_pack
            states={group:dict(values) for group,values in pack.manifest.states.items()}
            for group in states:
                for state in ('active','low'):
                    if state in states[group]:states[group][state]=dict(states[group][state],fill=color)
            pack=replace(pack,manifest=replace(pack.manifest,states=states))
            context=replace(context,skin=replace(context.skin,accent=color),skin_pack=pack)
        # Scene supports compact rectangles below Figure's minimum canvas size.
        scene=Scene(w,h,component.arrange(context,w,h))
        tile=session.render_rgba(scene)
        image.paste(tile,(int(x),int(y)),tile)

    def panel(self,image,theme,box):
        from unchartable.skin_pack.materials import PackImage
        self.paint(image,theme,box,PackImage('panel','stretch'))

    def symbol(self,image,theme,box,name,state='normal'):
        from unchartable import SkinSymbol
        self.paint(image,theme,box,SkinSymbol('instrument',name,state))

    def meter(self,image,theme,box,db,*,vertical=False,segments=18,peak=None):
        from unchartable import NumericWidget,NumericValue
        model=NumericValue(db,-60,0,range_policy='clamp')
        widget=NumericWidget('measurement',model,'segmented' if segments else 'meter',
            orientation='vertical' if vertical else 'horizontal',segments=segments or 18,
            thresholds=((-60,'low'),(-20,'mid'),(-20/3,'high')),peak=peak,
            show_text=False,segment_gap=1)
        self.paint(image,theme,box,widget)

    def indicator(self,image,theme,box,db):
        from unchartable import NumericWidget,NumericValue
        self.paint(image,theme,box,NumericWidget('activity',
            NumericValue(db,-60,0,range_policy='clamp'),'indicator',show_text=False))

    def numeric(self,image,theme,box,numeric,*,vertical=False):
        from unchartable import NumericValue,NumericWidget
        # Pass display units and the declared domain, not DSP-scaled values.
        # Exact ticks/text remain authoritative in Submediant's ranged value.
        value=numeric.value;spec=value.spec
        model=NumericValue(float(value.display_value),float(spec.minimum),float(spec.maximum),
            step=10**-getattr(spec,'decimal_places',0),formatted=numeric.text,units=numeric.unit)
        presentation=numeric.control.value
        if presentation=='readout':presentation='field'
        self.paint(image,theme,box,NumericWidget('setting',model,presentation,orientation='vertical' if vertical else 'horizontal'))

    def waveform(self,image,theme,box,values,color):
        from unchartable import CompactWaveform
        import numpy as np
        # Host-owned min/max aggregation preserves peaks; shared code paints.
        count=min(max(1,int(box[2])),len(values))
        if not count:return
        chunks=np.array_split(values,count)
        extrema=tuple((float(np.min(v)),float(np.max(v))) for v in chunks)
        self.paint(image,theme,box,CompactWaveform(tuple(range(count+1)),tuple(v[0] for v in extrema),tuple(v[1] for v in extrema),domain=(-1,1)),color=color)

    def history(self,image,theme,box,values,color):
        from unchartable import CompactSpectrum
        self.paint(image,theme,box,CompactSpectrum(tuple(range(len(values))),tuple(values),(0,len(values)-1)),color=color)

    def gauge(self,image,theme,box,db):
        from unchartable import NumericWidget,NumericValue
        self.paint(image,theme,box,NumericWidget('level',NumericValue(db,-60,0,formatted='',range_policy='clamp'),'gauge'))

    def digits(self,image,theme,box,text,color):
        from unchartable import SevenSegmentDisplay
        from unchartable.scene import Text
        width,height=box[2:]
        if 'e' in text.lower():
            # Upstream segment alphabet has no E. Keep the exact scientific
            # observation visible using the shared text shaper, never truncate.
            class Scientific:
                def arrange(self,context,w,h):
                    size=min(10,h-2)
                    if context.renderer.measure_text(text,size)>w or size<8:
                        raise ValueError('Numeric display needs more layout space')
                    return (Text(0,1,text,color,size),)
            self.paint(image,theme,box,Scientific())
            return
        scale=sum(.16 if c in '.:' else .55 for c in text)+.08*max(0,len(text)-1)
        height=min(height-4,(width-4)/max(scale,1))
        if height<12:raise ValueError('Numeric display needs more layout space')
        self.paint(image,theme,box,SevenSegmentDisplay(text,digit_height=height,
            thickness=height*.08,spacing=height*.08,lit=color,unlit='#263126'))
