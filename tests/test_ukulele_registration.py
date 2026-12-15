"""Calibration freezes explicit inputs without depending on a private song."""
from hashlib import sha256
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import wave

from scripts import ukulele_fit_study as study


class UkuleleRegistrationTests(unittest.TestCase):
    def test_recovery_preserves_published_registration_and_blocks_changed_protocol(self):
        for changed in (False,True):
            with self.subTest(changed=changed),tempfile.TemporaryDirectory() as temporary:
                root=Path(temporary);source,baseline=self.inputs(root);output=root/'registered'
                with patch.object(study,'OUTPUT',output),patch.object(study,'verify_source',return_value={'test':'explicit'}):
                    study.register(source,baseline)
                    protocol=output/'protocol.json'
                    pending={'schema':'submediant.ukulele-registration-attempt/1','files':{},
                             'protocolSha256':sha256(protocol.read_bytes()).hexdigest()}
                    marker=output/'.registration-pending.json';marker.write_text(json.dumps(pending))
                    if changed:protocol.write_bytes(protocol.read_bytes()+b'\n')
                    before={p.relative_to(output):p.read_bytes() for p in output.rglob('*') if p.is_file() and p!=marker}
                    if changed:
                        with self.assertRaisesRegex(ValueError,'protocol changed'):study.recover_registration()
                        self.assertTrue(marker.exists())
                    else:
                        study.recover_registration();self.assertFalse(marker.exists())
                    after={p.relative_to(output):p.read_bytes() for p in output.rglob('*') if p.is_file() and p!=marker}
                    self.assertEqual(before,after)

    def test_failed_publication_recovers_owned_files_and_keeps_unrelated_data(self):
        with tempfile.TemporaryDirectory() as temporary:
            root=Path(temporary);source,baseline=self.inputs(root);output=root/'registered'
            with patch.object(study,'OUTPUT',output),patch.object(study,'verify_source',return_value={'test':'explicit'}):
                with patch.object(os,'link',side_effect=OSError('publication failure')),self.assertRaises(OSError):
                    study.register(source,baseline)
                self.assertFalse((output/'protocol.json').exists())
                self.assertTrue((output/'.registration-pending.json').is_file())
                (output/'unrelated').write_text('preserve')
                frozen=output/'baseline/production-source/song.json'
                original=frozen.read_bytes();frozen.write_bytes(original+b'\n')
                with self.assertRaisesRegex(ValueError,'output changed'):
                    study.recover_registration()
                self.assertEqual((output/'unrelated').read_text(),'preserve')
                frozen.write_bytes(original)
                study.recover_registration()
                self.assertEqual([p.name for p in output.iterdir()],['unrelated'])

    def test_partial_performance_inventory_cannot_downgrade_to_legacy(self):
        with tempfile.TemporaryDirectory() as temporary:
            source,_=self.inputs(Path(temporary))
            for inventory in ({},{'song.json':'0'*64},dict.fromkeys(study.PERFORMANCE_FILES,'invalid')):
                with self.subTest(inventory=inventory),self.assertRaisesRegex(ValueError,'frozen performance inventory'):
                    study.performance_source({'performanceSnapshot':inventory},source)

    def inputs(self, root):
        source=root/'source';source.mkdir()
        song=dict(format='submediant.performance',version=1,title='Original calibration fixture',sampleRate=24000,tempoBpm=120,durationFrames=6000,
            parts=[dict(id='uke',family='string',notes=[dict(id='tap',startFrame=0,durationFrames=2400,pitch=67,velocity=.3,voice='string-1')])])
        binding=dict(format='submediant.binding',version=1,assignments=[dict(part='uke',device='uke')])
        studio=dict(format='submediant.equipment-studio',version=1,id='fixture',devices=[dict(id='uke',label='Ukulele',kind='ukulele',level=1,showComponents=False),dict(id='mix',label='Master',kind='mixer',gain=1)],connections=[dict(source=['uke','out'],target=['mix','in'],gain=1)],master=['mix','out'])
        for name,value in [('song.json',song),('binding.json',binding),('warm.equipment.json',studio)]:
            (source/name).write_text(json.dumps(value))
        baseline=root/'baseline.wav'
        with wave.open(str(baseline),'wb') as wav:
            wav.setparams((1,2,24000,0,'NONE','not compressed'));wav.writeframes(b'\0\0'*100)
        return source,baseline

    def test_new_registration_resolves_its_frozen_closure(self):
        with tempfile.TemporaryDirectory() as temporary:
            root=Path(temporary);source,baseline=self.inputs(root);output=root/'registered'
            with patch.object(study,'OUTPUT',output),patch.object(study,'verify_source',return_value={'test':'explicit'}):
                study.register(source,baseline)
                protocol=json.loads((output/'protocol.json').read_text())
                self.assertEqual(study.performance_source(protocol),output/'baseline/production-source')
                self.assertEqual(study.performance_source(protocol,source),source)
                self.assertEqual((output/'baseline/lanterns.wav').read_bytes(),baseline.read_bytes())
                self.assertIn('not independently established',protocol['baselineProvenance'])
                (source/'song.json').write_text((source/'song.json').read_text()+'\n')
                with self.assertRaisesRegex(ValueError,'frozen score closure'):
                    study.performance_source(protocol,source)
                # An intact frozen edition remains available after the working input changes.
                self.assertEqual(study.performance_source(protocol),output/'baseline/production-source')

    def test_missing_inputs_and_existing_outputs_are_preserved(self):
        for case in ('no-score','no-wav','existing','alias'):
            with self.subTest(case=case),tempfile.TemporaryDirectory() as temporary:
                root=Path(temporary);source,baseline=self.inputs(root);output=root/'registered'
                if case=='existing':output.mkdir();(output/'keep').write_text('keep')
                if case=='alias':output=source
                before={p.relative_to(root):p.read_bytes() for p in root.rglob('*') if p.is_file()}
                with patch.object(study,'OUTPUT',output),self.assertRaises(ValueError):
                    study.register(None if case=='no-score' else source,None if case=='no-wav' else baseline)
                after={p.relative_to(root):p.read_bytes() for p in root.rglob('*') if p.is_file()}
                self.assertEqual(before,after)

    def test_legacy_raw_score_pin_requires_explicit_auxiliary_inputs(self):
        with tempfile.TemporaryDirectory() as temporary:
            root=Path(temporary);source,_=self.inputs(root)
            protocol={'snapshot':{'examples/performance/lanterns-ukulele/song.json':sha256((source/'song.json').read_bytes()).hexdigest()}}
            with self.assertRaisesRegex(ValueError,'score-project'):
                study.performance_source(protocol)
            self.assertEqual(study.performance_source(protocol,source),source)
            protocol['snapshot']['examples/performance/lanterns-ukulele/song.json']='0'*64
            with self.assertRaisesRegex(ValueError,'historical raw-file pin'):
                study.performance_source(protocol,source)
