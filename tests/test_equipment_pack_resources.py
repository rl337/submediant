"""Installed appearances and the shared renderer boundary, independent of DSP."""
import json
from pathlib import Path
import tempfile
import unittest

try:
    import unchartable
except ModuleNotFoundError as exc:
    if exc.name!='unchartable':raise
    raise unittest.SkipTest('Install the skins extra') from exc

from submediant.skin_packs import equipment_skin_registry,equipment_skin_source,export_equipment_skin_library
from submediant.equipment_pack_artwork import EquipmentPackArtwork
from submediant.skin_model import resolve_skin

IDS=('atomcore','led-city','guitar','amp','mixer','drum-machine','bass','navy','diagnostic')


class EquipmentPackResourcesTests(unittest.TestCase):
    def test_complete_discovery_and_archive_material_roundtrip(self):
        from unchartable import export_skin_pack,load_skin_pack
        registry=equipment_skin_registry()
        self.assertTrue(set(IDS)<=set(s.id for s in registry.discover()))
        self.assertEqual(registry.load('builtin:skittles').manifest.id,'skittles')
        with tempfile.TemporaryDirectory() as tmp:
            for name in IDS:
                with self.subTest(skin=name):
                    pack=registry.load(name)
                    self.assertEqual(pack.manifest.profile,'desktop-instruments-v1')
                    archive=export_skin_pack(pack,Path(tmp)/(name+'.zip'))
                    restored=load_skin_pack(archive)
                    self.assertEqual(restored.manifest.as_dict(),pack.manifest.as_dict())
                    self.assertEqual((restored.root/'panel.png').read_bytes(),(pack.root/'panel.png').read_bytes())

    def test_external_override_and_exported_catalogue(self):
        from unchartable import export_skin_pack,SkinRegistry
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            pack=export_skin_pack(equipment_skin_registry().load('amp'),root/'override'/'amp')
            manifest=pack/'manifest.json';data=json.loads(manifest.read_text());data['tokens']['ink']='#123456'
            manifest.write_text(json.dumps(data))
            registry=equipment_skin_registry(((root/'override').as_uri(),))
            self.assertEqual(registry.load('amp').manifest.tokens['ink'],'#123456')
            from pyiv import get_injector
            from submediant.equipment_skin_config import EquipmentSkinConfig
            from submediant.equipment_skins import AmpSkin
            class ExternalArtwork(EquipmentPackArtwork):
                def create_registry(self):return registry
            class Config(EquipmentSkinConfig):
                def get_equipment_pack_artwork_class(self):return ExternalArtwork
            painter=get_injector(Config()).inject(AmpSkin)
            self.assertIsInstance(painter.artwork,ExternalArtwork)
            self.assertEqual(painter.artwork.session(resolve_skin('amp')).figures.skin_pack.manifest.tokens['ink'],'#123456')
            exported=export_equipment_skin_library(root/'library')
            discovered=SkinRegistry([(exported/'skins').as_uri()])
            self.assertTrue(set(IDS)<=set(x.id for x in discovered.discover()))
            for name in IDS:self.assertEqual(discovered.load(name).manifest.id,name)
            with self.assertRaises(ValueError):export_equipment_skin_library(exported)

    def test_all_appearances_render_real_controls_and_extreme_observations(self):
        from PIL import Image
        from submediant.component_model import NumericDisplay,NumericControlKind
        from submediant.ranged_values import FixedRange
        import numpy as np
        artwork=EquipmentPackArtwork();outputs=[]
        for name in IDS:
            with self.subTest(skin=name):
                skin=resolve_skin(name);image=Image.new('RGB',(640,400))
                artwork.panel(image,skin,(0,0,640,400))
                for index,kind in enumerate(NumericControlKind):
                    numeric=NumericDisplay(FixedRange(-2,2,2,3,'dB').bind(-.01),kind)
                    artwork.numeric(image,skin,(index*200+12,20,180,140),numeric)
                    self.assertEqual(numeric.text,'-.01')
                artwork.indicator(image,skin,(555,220,70,70),-12)
                artwork.meter(image,skin,(12,175,600,12),-3)
                artwork.meter(image,skin,(12,195,600,4),120,segments=0)
                artwork.gauge(image,skin,(12,220,100,100),-6)
                artwork.waveform(image,skin,(130,220,200,60),np.sin(np.arange(200)),skin.excerpt.ink)
                artwork.history(image,skin,(350,220,200,60),(.1,.8,.2),skin.excerpt.ink)
                artwork.digits(image,skin,(130,310,180,25),'1.000e+308',skin.excerpt.ink)
                outputs.append(image.tobytes())
        self.assertEqual(len(set(outputs)),len(IDS))

    def test_numeric_adapter_preserves_display_units_domain_and_exact_text(self):
        from unittest.mock import patch
        from submediant.component_model import NumericDisplay,NumericControlKind
        from submediant.ranged_values import FixedRange
        numeric=NumericDisplay(FixedRange(-2,2,2,3,'kHz',1000).bind(-.01),NumericControlKind.KNOB)
        artwork=EquipmentPackArtwork()
        with patch.object(artwork,'paint') as paint:
            artwork.numeric(None,resolve_skin('guitar'),(0,0,180,120),numeric)
        widget=paint.call_args.args[3]
        self.assertEqual((widget.model.value,widget.model.minimum,widget.model.maximum,widget.model.step),(-.01,-2,2,.01))
        self.assertEqual(widget.model.text,'-.01 kHz')
        self.assertEqual(numeric.value.as_dsp_float(),-10)

    def test_baker_uses_canonical_art_and_produces_valid_packs(self):
        import importlib.util
        import math
        import xml.etree.ElementTree as ET
        script=Path(__file__).resolve().parents[1]/'scripts/bake_equipment_skin_packs.py'
        spec=importlib.util.spec_from_file_location('bake_equipment',script)
        module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)/'packs';module.bake(root)
            for name in IDS:
                self.assertEqual((root/name/'panel.png').read_bytes(),(equipment_skin_source()/name/'panel.png').read_bytes())
                unchartable.load_skin_pack(root/name)
                gauge=next(n for n in ET.parse(root/name/'skin-defs.svg').iter() if n.get('id')=='instrument-gauge')
                ticks=[(float(c.get('cx')),float(c.get('cy'))) for c in gauge if c.tag.endswith('circle')]
                self.assertEqual(len(ticks),11)
                mid=ticks[5]
                self.assertAlmostEqual(mid[0],50,places=2)
                self.assertAlmostEqual(mid[1],10,places=2)
                start,end=ticks[0],ticks[-1]
                self.assertAlmostEqual(start[0],50+40*math.sin(math.radians(-135)),places=2)
                self.assertAlmostEqual(end[0],50+40*math.sin(math.radians(135)),places=2)
                self.assertLess(mid[1],min(start[1],end[1]))
