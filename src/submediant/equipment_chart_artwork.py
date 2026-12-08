"""Unchartable vector output for native retained-equipment footprints.

Submediant owns observations and outer layout; native compact components and
scene primitives own drawing. No samples are acquired or renormalized here.
"""
import xml.etree.ElementTree as ET
from types import MappingProxyType
from unchartable import Scene, Group, CompactWaveform, CompactSpectrum, FigureService
from unchartable.scene import Path, Rectangle
from unchartable.components import LayoutContext
from unchartable.renderers.base import Renderer
from unchartable import SchematicSymbols as SharedGlyphs
from .schematic_symbols import SchematicSymbols, SchematicSymbol
from .component_model import identity


class EquipmentChartArtwork:
    def __init__(self, renderer: Renderer, figures: FigureService):
        self.renderer = renderer
        self.figures = figures

    def observation(self, box, component):
        """Arrange a native compact component in the existing retained viewport."""
        x, y, width, height = box
        # Chrome (Window/Button) comes from SVG Skin Pack v1 via figures.skin_pack;
        # compact observation components still use widget-skin tokens for ink/paint.
        context = LayoutContext(
            self.renderer,
            self.figures.chart_layout,
            self.figures.skin,
            self.figures.graphs,
            self.figures.composer,
            skin_pack=self.figures.skin_pack,
        )
        items = component.arrange(context, width, height)
        border = Path((('M',0,0),('L',width,0),('L',width,height),
                       ('L',0,height),('Z',)), stroke='#000000')
        # Native compact geometry is bounded. Avoid per-fragment clip IDs, which
        # would collide when several independently encoded fragments are joined.
        return self.fragment((Group((border, *items), x, y),),
                             int(x+width+1), int(y+height+1))

    def waveform(self, box, edges, extrema, domain):
        return self.observation(box, CompactWaveform(tuple(edges),
            tuple(pair[0] for pair in extrema), tuple(pair[1] for pair in extrema), domain))

    def spectrum(self, box, positions, values, x_domain, domain):
        return self.observation(box, CompactSpectrum(tuple(positions), tuple(values), x_domain, domain))

    def fragment(self, items, width, height):
        result = self.renderer.render(Scene(width, height, tuple(items)))
        if result.media_type != 'image/svg+xml':
            raise ValueError('Equipment artwork requires an SVG renderer')
        root = ET.fromstring(result.data)
        return ''.join(ET.tostring(child, encoding='unicode') for child in root)

    def polar(self,box,samples):
        from unchartable.signed_polar import SignedPolar
        return self.observation(box,SignedPolar(tuple(samples)))

    def control(self,box,numeric):
        from .legacy_chart_artwork import ControlBody
        from unchartable import NumericValue
        x,y,width,height=box;value=numeric.value;spec=value.spec
        model=NumericValue(float(value.display_value),float(spec.minimum),float(spec.maximum),
            step=10**-getattr(spec,'decimal_places',0),formatted='')
        context=LayoutContext(self.renderer,self.figures.chart_layout,self.figures.skin,
            self.figures.graphs,self.figures.composer,self.figures.skin_pack)
        component=ControlBody(model,numeric.control.value,'vertical')
        fragment=self.fragment(component.arrange(context,64,64),64,64)
        return f'<g transform="translate({x} {y}) scale({width/64} {height/64})">{fragment}</g>'

    def digits(self,x,y,text):
        """Retain the measured digit row while delegating segment geometry."""
        import math
        from unchartable import SevenSegmentDisplay
        context=LayoutContext(self.renderer,self.figures.chart_layout,
            self.figures.skin,self.figures.graphs,self.figures.composer,self.figures.skin_pack)
        display=SevenSegmentDisplay(text,digit_height=36,thickness=3,spacing=8,
            lit='#000000',hide_inactive=True)
        width,height=display.measure(context)
        return self.fragment((Group(display.arrange(context,width,height),x,y),),
            math.ceil(x+width+1),math.ceil(y+height+1))

    def meter(self, box, fraction):
        x, y, width, height = box
        border = Path((('M',x,y),('L',x+width,y),('L',x+width,y+height),
                       ('L',x,y+height),('Z',)), stroke='#000000')
        return self.fragment((border,Rectangle(x,y,width*fraction,height,'#000000')),
                             int(x+width+1),int(y+height+1))


class SharedSchematicSymbols(SchematicSymbols):
    """Adapt native catalogue records to the existing local view contract."""
    implementation_id = 'submediant.unchartable-symbols-v2-native-metadata'

    def __init__(self, artwork: EquipmentChartArtwork, glyphs: SharedGlyphs):
        records = tuple(glyphs.metadata(key) for key in glyphs.ids)
        self.symbols = tuple(SchematicSymbol(r.canonical_id, r.label, r.family, r.parent,
            tuple((int(x*64),int(y*64)) for _,x,y in r.anchors)) for r in records)
        self._by_id = MappingProxyType({s.id:s for s in self.symbols})
        self._aliases = MappingProxyType({alias:r.canonical_id for r in records for alias in r.aliases})
        definitions = ET.Element('defs')
        # Routing owns its arrow semantics; glyph geometry comes from Unchartable.
        marker = ET.SubElement(definitions, 'marker', id='arrow', viewBox='0 0 10 10',
            refX='9', refY='5', markerWidth='6', markerHeight='6', orient='auto-start-reverse')
        ET.SubElement(marker, 'path', d='M1 1 L9 5 L1 9 Z', fill='black', stroke='none')
        for symbol in self.symbols:
            node = ET.SubElement(definitions,'symbol',id=symbol.id,viewBox='0 0 64 64')
            fragment = artwork.fragment(glyphs.geometry(symbol.id),64,64)
            node.extend(ET.fromstring('<g>'+fragment+'</g>'))
        self._definitions = ET.tostring(definitions,encoding='unicode')
        self.identity = identity((glyphs.content_identity,self.implementation_id,self._definitions))
