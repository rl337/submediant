"""Selected-mix imports stay independent of upstream audio and source runtimes."""
from dataclasses import replace
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch
from submediant.production_storage import package_path,write_json,read_json
from submediant.source_takes import SourceTakePackage
from submediant.source_capture import RetainedCapturePackage,RecordedSignalCapture
from submediant.master_mix_source import MasterMixReader
from submediant.mastering import MasteringPackage,MasteringConfig
from submediant.mastering_model import MasteringSettings,LinkedCompressor,PeakLimiter
from submediant.master_meter import MeterOptions
from test_production_packages import inputs,FFMPEG


class MasterMixSourceTests(unittest.TestCase):
    def test_retained_mix_import_after_upstream_removal_and_source_free_master_rebuild(self):
        if not FFMPEG:self.skipTest('FFmpeg unavailable')
        class Config(MasteringConfig):
            def get_meter_options(self):return MeterOptions(str(FFMPEG))
        with tempfile.TemporaryDirectory() as temporary:
            root=Path(temporary);paths=inputs(root)
            take=SourceTakePackage(root/'take');take.initialize('take',**paths);take.build()
            capture=RetainedCapturePackage(root/'capture');recipe=capture.initialize('capture',source_take=take.path,studio=paths['studio']);first=capture.build(source_take=take.path)
            capture.add_mix(replace(recipe.mixes[0],id='unrelated',levels=(.1,.2)));manifest=capture.build()
            for a in manifest.artifacts:
                if a.role=='capture' or a.subject=='unrelated':package_path(capture.path,a.path).unlink()
            shutil.rmtree(take.path)
            before=(capture.path/'manifest.json').read_bytes()
            from submediant.performance_execution import PerformanceRenderer
            master=MasteringPackage(root/'master',Config)
            settings=MasteringSettings(compressor=LinkedCompressor(enabled=False),limiter=PeakLimiter(enabled=False),target_lufs=None,output_rate=24000,tail_seconds=0)
            with patch.object(RecordedSignalCapture,'render',side_effect=AssertionError('recapture ran')),patch.object(PerformanceRenderer,'render',side_effect=AssertionError('synthesis ran')):
                with MasterMixReader().open(capture.path,'console-original') as selected:
                    self.assertTrue((capture.path/'.production.lock').exists());self.assertEqual(selected.rate,24000)
                master.initialize('master',source_package=capture.path,settings=settings)
                self.assertEqual(before,(capture.path/'manifest.json').read_bytes())
                shutil.rmtree(capture.path)
                built=master.build();master.clean();rebuilt=master.build()
            self.assertEqual({a.role:a.sha256 for a in built.artifacts},{a.role:a.sha256 for a in rebuilt.artifacts})
            self.assertTrue(master.verify()['complete'])

    def test_ambiguous_entry_corrupt_selected_and_inconsistent_parents_rejected(self):
        with tempfile.TemporaryDirectory() as temporary:
            root=Path(temporary);paths=inputs(root)
            take=SourceTakePackage(root/'take');take.initialize('take',**paths);take.build()
            capture=RetainedCapturePackage(root/'capture');capture.initialize('capture',source_take=take.path,studio=paths['studio']);manifest=capture.build(source_take=take.path)
            entry=capture.path/'production.json';entry.write_text('{}')
            with self.assertRaisesRegex(ValueError,'exactly one'):
                with MasterMixReader().open(capture.path,'console-original'):pass
            entry.unlink()
            for mode in ('parents','corrupt'):
                with self.subTest(mode=mode):
                    metadata=read_json(capture.path/'manifest.json')
                    if mode=='parents':
                        changed=replace(manifest,artifacts=tuple(replace(a,parents=('0'*64,)) if a.role=='mix' else a for a in manifest.artifacts))
                        write_json(capture.path/'manifest.json',changed.to_dict())
                    else:
                        a=next(a for a in manifest.artifacts if a.role=='mix');package_path(capture.path,a.path).write_bytes(b'bad')
                    with self.assertRaises(ValueError):
                        with MasterMixReader().open(capture.path,'console-original'):pass
                    self.assertFalse((capture.path/'.production.lock').exists())
                    write_json(capture.path/'manifest.json',metadata)

    def test_legacy_settings_parent_is_reported_recorded_only_and_extent_checked(self):
        from submediant.production import ProductionPackage
        from test_production_packages import Config
        from submediant.production_storage import read_package
        if not FFMPEG:self.skipTest('FFmpeg unavailable')
        with tempfile.TemporaryDirectory() as temporary:
            root=Path(temporary);package=ProductionPackage(root/'production',Config)
            package.initialize('legacy',**inputs(root));package.build();recipe,manifest=read_package(package.path)
            for mode in ('opaque-parent','wrong-extent'):
                with self.subTest(mode=mode):
                    artifacts=tuple(replace(a,parents=(*a.parents[:-1],'0'*64)) if mode=='opaque-parent' and a.role=='mix' else replace(a,frames=a.frames+1) if mode=='wrong-extent' and a.role=='mix' else a for a in manifest.artifacts)
                    # Drop derivatives for the extent probe: selected-mix validation,
                    # not an incidental derivative shape check, must reject it.
                    if mode=='wrong-extent':artifacts=tuple(a for a in artifacts if a.role not in ('measurement','listening'))
                    write_json(package.path/'manifest.json',replace(manifest,artifacts=artifacts).to_dict())
                    if mode=='opaque-parent':
                        with MasterMixReader().open(package.path,'console-original') as selected:
                            self.assertEqual(selected.settings_parent_verification,'recorded_only')
                            self.assertEqual(selected.settings_parent_digest,'0'*64)
                    else:
                        with self.assertRaisesRegex(ValueError,'extent'):
                            with MasterMixReader().open(package.path,'console-original'):pass
