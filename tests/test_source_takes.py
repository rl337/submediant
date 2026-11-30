"""Persistent emitted signals and full-fidelity observation reuse, without synthesis."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import numpy as np
from submediant.component_model import SignalRef
from submediant.equipment_model import Endpoint
from submediant.source_takes import SourceTakePackage
from submediant.production_storage import package_path
from submediant.production_audio import file_hash
from test_production_packages import inputs


class SourceTakeTests(unittest.TestCase):
    def test_take_retains_emitters_di_and_full_visible_observations_after_close(self):
        from submediant import EquipmentStudio,EquipmentStudioDefinition,MusicalSong,PerformanceBinding
        with tempfile.TemporaryDirectory() as temporary:
            root=Path(temporary);paths=inputs(root)
            package=SourceTakePackage(root/'take')
            recipe=package.initialize('take',**paths,direct_inputs=(Endpoint('a','out'),))
            manifest=package.build();self.assertTrue(package.verify()['complete'])
            expected=EquipmentStudio(EquipmentStudioDefinition.load(paths['studio'])).session(MusicalSong.load(paths['song']),PerformanceBinding.load(paths['binding'])).export(root/'oracle.wav')
            self.addCleanup(expected.close)
            self.assertEqual({s.role.value for s in recipe.stems},{'emitter','di'})
            for stem in recipe.stems:
                artifact=next(a for a in manifest.artifacts if a.id==stem.id)
                np.testing.assert_array_equal(np.load(package_path(package.path,artifact.path)),expected.signals[stem.signal][:])
            from submediant.performance_execution import PerformanceRenderer
            with patch.object(PerformanceRenderer,'render',side_effect=AssertionError('synthesis executed')):
                with package.open_view() as retained:
                    self.assertEqual(retained.render_id,expected.render_id)
                    for ref in retained.signals:np.testing.assert_array_equal(retained.signals[ref][:],expected.signals[ref][:])
                    saved=retained.signals[SignalRef(('a',),'out')]
                with self.assertRaises(ValueError):saved[:]
            hashes={a.id:a.sha256 for a in manifest.artifacts}
            package.clean();self.assertFalse(package.verify()['complete'])
            self.assertEqual(hashes,{a.id:a.sha256 for a in package.build().artifacts})

    def test_corrupt_artifact_fails_and_preserves_sources(self):
        with tempfile.TemporaryDirectory() as temporary:
            root=Path(temporary);paths=inputs(root);package=SourceTakePackage(root/'take')
            package.initialize('take',**paths);manifest=package.build()
            stem=next(a for a in manifest.artifacts if a.role=='stem');path=package_path(package.path,stem.path)
            path.write_bytes(b'broken')
            self.assertFalse(package.verify()['complete'])
            with self.assertRaisesRegex(ValueError,'[Cc]orrupt'):package.build()
            with self.assertRaises(ValueError):package.open_view()
            self.assertEqual(path.read_bytes(),b'broken')
    def test_partial_view_copy_failure_expires_readers_and_preserves_take(self):
        from submediant.source_takes import SourceTakeConfig
        from submediant.signal_spool import SpoolOptions,SignalStoreBuilder
        with tempfile.TemporaryDirectory() as temporary:
            root=Path(temporary);paths=inputs(root);spools=root/'spools';spools.mkdir()
            class Config(SourceTakeConfig):
                def get_spool_options(self):return SpoolOptions(directory=spools)
            package=SourceTakePackage(root/'take',Config);package.initialize('take',**paths);manifest=package.build()
            original=SignalStoreBuilder.add_windows;calls=[]
            def fail_after_first(writer,*args,**kwargs):
                calls.append(1)
                if len(calls)==2:raise RuntimeError('partial copy failure')
                return original(writer,*args,**kwargs)
            with patch.object(SignalStoreBuilder,'add_windows',fail_after_first),self.assertRaisesRegex(RuntimeError,'partial copy'):
                package.open_view()
            self.assertEqual(list(spools.iterdir()),[]);self.assertTrue(package.verify()['complete'])
            view=package.open_view();reader=next(iter(view.signals.values()));reader[:17]
            view.close();view.close()
            with self.assertRaises(ValueError):reader[10:20]
            self.assertEqual(list(spools.iterdir()),[])
            self.assertEqual({a.path:a.sha256 for a in manifest.artifacts},{a.path:file_hash(package_path(package.path,a.path)) for a in manifest.artifacts})

    def test_retention_budget_fails_before_audio_and_layout_override_reuses_samples(self):
        from submediant.source_takes import SourceTakeConfig,TakeRetentionOptions
        from submediant.performance_execution import PerformanceRenderer
        from submediant.layout_tension import LayoutTension
        with tempfile.TemporaryDirectory() as temporary:
            root=Path(temporary);paths=inputs(root)
            class Tiny(SourceTakeConfig):
                def get_retention_options(self):return TakeRetentionOptions(max_retained_bytes=1)
            with patch.object(PerformanceRenderer,'render',side_effect=AssertionError('audio ran')),self.assertRaisesRegex(ValueError,'retained byte budget'):
                SourceTakePackage(root/'too-small',Tiny).initialize('small',**paths)
            self.assertFalse((root/'too-small').exists())
            package=SourceTakePackage(root/'take');package.initialize('take',**paths);package.build()
            with package.open_view() as a:
                data={ref:a.signals[ref][:] for ref in a.signals};old_diagram=a.layout.diagram_identity;render_id=a.render_id
            with patch.object(PerformanceRenderer,'render',side_effect=AssertionError('audio ran')):
                with package.open_view(layout_tensions=(LayoutTension('a','mic-a'),)) as b:
                    self.assertEqual(b.render_id,render_id);self.assertNotEqual(b.layout.diagram_identity,old_diagram)
                    for ref in b.signals:np.testing.assert_array_equal(b.signals[ref][:],data[ref])

    def test_observation_bank_inventory_rejects_overlap_and_incompatible_clock(self):
        from dataclasses import replace
        from submediant.source_take_model import SourceTakeRecipe
        with tempfile.TemporaryDirectory() as temporary:
            root=Path(temporary);paths=inputs(root);package=SourceTakePackage(root/'take');recipe=package.initialize('take',**paths)
            for observations in ((replace(recipe.observations[0],offset=1),*recipe.observations[1:]),
                (replace(recipe.observations[0],rate=48000),*recipe.observations[1:]),
                (recipe.observations[0],recipe.observations[0])):
                with self.subTest(observations=observations),self.assertRaises(ValueError):replace(recipe,observations=observations)

    def test_busy_view_preserves_active_publication_and_checks_spool_volumes(self):
        from types import SimpleNamespace
        from submediant.source_takes import SourceTakeConfig
        from submediant.signal_spool import SpoolOptions
        from submediant.production_storage import Publication,package_lock
        from submediant.source_take_model import SourceTakeManifest
        from submediant.studio_video import VideoOptions
        with tempfile.TemporaryDirectory() as temporary:
            root=Path(temporary);paths=inputs(root);spools=root/'spools';spools.mkdir()
            class Config(SourceTakeConfig):
                def get_spool_options(self):return SpoolOptions(directory=spools)
            for failing in (spools,Path(tempfile.gettempdir())):
                with self.subTest(volume=failing):
                    def disk_usage(path):return SimpleNamespace(free=0 if Path(path)==failing else 2**50)
                    with patch('submediant.source_takes.shutil.disk_usage',side_effect=disk_usage),self.assertRaisesRegex(ValueError,'Insufficient temporary disk space'):
                        SourceTakePackage(root/'insufficient',Config).initialize('budget',**paths)
                    self.assertFalse((root/'insufficient').exists())
            package=SourceTakePackage(root/'take',Config);recipe=package.initialize('take',**paths)
            with package_lock(package.path):
                publication=Publication(package.path,SourceTakeManifest.from_dict)
                marker=publication.stage/'active';marker.write_text('owned work')
                try:
                    with self.assertRaisesRegex(ValueError,'busy'):
                        package.render_view(root/'view.wav',root/'view.mp4',options=VideoOptions())
                    self.assertEqual(marker.read_text(),'owned work')
                    self.assertTrue((package.path/'.pending.json').exists())
                finally:publication.finish(SourceTakeManifest(recipe.identity))
