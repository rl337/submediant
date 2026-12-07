"""Complete external pack capability and semantic-value qualification."""
import tempfile
from pathlib import Path
import unittest

# Only the absent optional package is skippable. An installed old/broken API
# must fail collection, otherwise CI can pass without testing pack adoption.
try:
    import unchartable
except ModuleNotFoundError as exc:
    if exc.name != 'unchartable':
        raise
    raise unittest.SkipTest('Install the charts/skins extra') from exc

from unchartable import Figure, NumericValue, NumericWidget, PillowChartConfig, render, export_skin_pack, load_skin_pack
from unchartable.skin_pack import load_packaged_skin_pack

class CompletePackContractTests(unittest.TestCase):
    def test_external_archive_preserves_model_and_changes_artwork(self):
        model=NumericValue(-3.25,-60,0,.25,'dB','-3.250')
        outputs=[]
        with tempfile.TemporaryDirectory() as tmp:
            for name in ('studio-digital','studio-analogue'):
                archive=export_skin_pack(load_packaged_skin_pack(name),Path(tmp)/(name+'.zip'))
                pack=load_skin_pack(archive)
                self.assertEqual(pack.manifest.profile,'desktop-instruments-v1')
                class Config(PillowChartConfig):
                    def get_skin_pack(self):return pack
                outputs.append(render(Figure(NumericWidget('gain',model,'knob','Gain'),240,220),config=Config).data)
        self.assertNotEqual(*outputs)
        self.assertEqual(model.value,-3.25)
        self.assertEqual(model.text,'-3.250 dB')


class SkinDiscoveryTests(unittest.TestCase):
    def test_project_owned_source_and_bundled_selection(self):
        import json
        from unchartable import SkinRegistry
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            exported = export_skin_pack(load_skin_pack('skittles'), directory / 'custom')
            manifest = exported / 'manifest.json'
            data = json.loads(manifest.read_text())
            data['id'] = 'project-owned'
            manifest.write_text(json.dumps(data))
            registry = SkinRegistry([directory.as_uri()])
            self.assertEqual(registry.load('project-owned').manifest.id, 'project-owned')
            self.assertEqual(registry.load('builtin:skittles').manifest.id, 'skittles')
