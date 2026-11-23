"""One supported marimba profile for JSON, Python, and native pinned playback."""
from pathlib import Path
from hashlib import sha256
import tempfile
import json
import unittest
from submediant import EquipmentStudioDefinition
from submediant.marimba_equipment import MarimbaDefinition
from submediant.marimba_profile import load_marimba_profile
from submediant.marimba_dsp import MarimbaKernelProvider,MarimbaResponseRenderer,MarimbaPreparationOptions


class MarimbaProfileTests(unittest.TestCase):
    def test_only_current_profile_is_packaged(self):
        directory=Path(__file__).resolve().parents[1]/'src/submediant/data/marimba'
        self.assertEqual(sorted(p.name for p in directory.glob('*.json')),['register-v2.json'])
        self.assertEqual(load_marimba_profile().model.identity,'ac5e29c941759dc78aaae9b199321c468770e0a444aba75004b37e2a7a676f4c')

    def test_json_python_and_disk_reload_use_same_profile(self):
        raw=dict(format='submediant.equipment-studio',version=1,id='current-test',devices=[dict(id='marimba',label='M',kind='marimba')],connections=[],master=['marimba','out'])
        expected=MarimbaDefinition('marimba','M')
        self.assertEqual(EquipmentStudioDefinition.from_dict(raw).devices[0],expected)
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/'studio.json';path.write_text(json.dumps(raw))
            self.assertEqual(EquipmentStudioDefinition.load(path).devices[0],expected)
        for version in ('1','2',True):
            raw['devices'][0]['profileVersion']=version
            with self.assertRaises(ValueError):EquipmentStudioDefinition.from_dict(raw)

    def test_every_current_runtime_pin(self):
        definition=MarimbaDefinition('new','New');provider=MarimbaKernelProvider(MarimbaResponseRenderer(),MarimbaPreparationOptions())
        for pin in definition.profile.pins:
            values=provider.prepare(definition,(pin,))[pin.pitch]
            self.assertEqual(len(values),pin.frames)
            self.assertEqual(sha256(values.astype('<f8').tobytes()).hexdigest(),pin.float64le_sha256)


if __name__=='__main__':unittest.main()
