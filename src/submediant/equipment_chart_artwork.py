"""Unchartable vector output for native retained-equipment footprints.

Submediant owns observations and geometry; this boundary only serializes shared
scene primitives. It never acquires samples or changes a measurement scale.
"""
import xml.etree.ElementTree as ET
from unchartable.scene import Scene, Path, Rectangle, Polyline
from unchartable.renderers.base import Renderer
from unchartable import SchematicSymbols as SharedGlyphs
from .schematic_symbols import SchematicSymbols
from .component_model import identity


class EquipmentChartArtwork:
    def __init__(self, renderer: Renderer):
        self.renderer = renderer

    def fragment(self, items, width, height):
        result = self.renderer.render(Scene(width, height, tuple(items)))
        if result.media_type != 'image/svg+xml':
            raise ValueError('Equipment artwork requires an SVG renderer')
        root = ET.fromstring(result.data)
        return ''.join(ET.tostring(child, encoding='unicode') for child in root)

    def signal(self, box, segments):
        x, y, width, height = box
        border = Path((('M',x,y),('L',x+width,y),('L',x+width,y+height),
                       ('L',x,y+height),('Z',)), stroke='#000000')
        items = (border, *(Polyline(tuple(points), '#000000', 1) for points in segments))
        return self.fragment(items, int(x+width+1), int(y+height+1))

    def meter(self, box, fraction):
        x, y, width, height = box
        border = Path((('M',x,y),('L',x+width,y),('L',x+width,y+height),
                       ('L',x,y+height),('Z',)), stroke='#000000')
        return self.fragment((border,Rectangle(x,y,width*fraction,height,'#000000')),
                             int(x+width+1),int(y+height+1))


class SharedSchematicSymbols(SchematicSymbols):
    """Keep domain metadata and aliases; draw glyphs from the shared catalogue."""
    implementation_id = 'submediant.unchartable-symbols-v1'

    def __init__(self, artwork: EquipmentChartArtwork, glyphs: SharedGlyphs):
        super().__init__()
        definitions = ET.Element('defs')
        # Routing owns its arrow semantics; glyph geometry comes from Unchartable.
        legacy = ET.fromstring(self._definitions)
        for element in legacy:
            if element.tag.rsplit('}',1)[-1] == 'marker':
                definitions.append(element)
        for symbol in self.symbols:
            node = ET.SubElement(definitions,'symbol',id=symbol.id,viewBox='0 0 64 64')
            fragment = artwork.fragment(glyphs.geometry(symbol.id),64,64)
            node.extend(ET.fromstring('<g>'+fragment+'</g>'))
        self._definitions = ET.tostring(definitions,encoding='unicode')
        self.identity = identity((self.identity,self.implementation_id,self._definitions))
