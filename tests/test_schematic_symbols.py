"""The functional vocabulary is shared by schematics and equipment faces."""
import unittest
import xml.etree.ElementTree as ET
from submediant.schematic_symbols import SchematicSymbols,ConnectionStyle


class SchematicSymbolTests(unittest.TestCase):
    def test_complete_vector_catalogue_and_family_aliases(self):
        symbols=SchematicSymbols()
        self.assertEqual(len(symbols.symbols),53)
        self.assertEqual(len({s.id for s in symbols.symbols}),53)
        for alias,parent in (('violin','instrument-bowed-strings'),('cello','instrument-bowed-strings'),('electric-guitar','instrument-plucked-strings')):
            with self.subTest(alias=alias):self.assertEqual(symbols.resolve(alias).id,parent)
        definitions=ET.fromstring(symbols.definitions())
        ids={n.attrib['id'] for n in definitions.iter() if 'id' in n.attrib}
        for symbol in symbols.symbols:
            with self.subTest(symbol=symbol.id):
                self.assertIn(symbol.id,ids)
                self.assertEqual(symbol.anchors,((0,32),(64,32),(32,0),(32,64)))
        required={
            'instrument':('bowed-strings','plucked-strings','keyboard','drum','cymbal','mallet','wind','voice','synth'),
            'generator':('sine','square','saw','triangle','noise','impulse'),
            'internal':('envelope','resonator','delay','filter','gain','multiply','sum','split'),
            'recording':('mic','preamp','di','recorder','room'),
            'pattern':('omni','cardioid','figure-eight'),
            'processor':('mixer','amp','panner','eq','compressor','limiter','gate','saturator','reverb','crossover'),
            'measurement':('scope','level','stereo','spectrum','loudness','phase'),
            'output':('speaker','headphones','master')}
        for prefix,names in required.items():
            for name in names:
                with self.subTest(required=prefix+'-'+name):self.assertEqual(symbols.resolve(prefix+'-'+name).id,prefix+'-'+name)
        self.assertEqual(len({style.value for style in ConnectionStyle}),6)
        with self.assertRaisesRegex(ValueError,'Unknown schematic symbol'):symbols.resolve('made-up')
        with self.assertRaises((AttributeError,TypeError)):symbols.symbols[0].id='changed'
        for node in definitions.iter():
            self.assertNotIn(node.tag.rsplit('}',1)[-1],('image','script','foreignObject'))
            href=node.attrib.get('href')
            if href:self.assertIn(href[1:],ids)
