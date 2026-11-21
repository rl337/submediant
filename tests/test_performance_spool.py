"""Exact batch/spool parity, injected DSP and export failure ownership."""
from dataclasses import replace
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import numpy as np
from test_equipment_performance import fixture
from submediant.equipment_studio import EquipmentStudio,EquipmentStudioConfig
from submediant.equipment_dsp import GuitarFactory,GuitarInstrument
from submediant.signal_spool import SpoolOptions
from submediant.performance_spool import SpooledPerformanceResult


class SmallSpoolConfig(EquipmentStudioConfig):
    def get_spool_options(self): return SpoolOptions(cache_samples=8191,chunk_samples=4093,read_samples=2047)


class PerformanceSpoolTests(unittest.TestCase):
    def compare(self,session):
        batch=session.render()
        with tempfile.TemporaryDirectory() as directory:
            with session.export(Path(directory)/'master.wav') as result:
                self.assertIsInstance(result,SpooledPerformanceResult)
                self.assertEqual(batch.render_id,result.render_id)
                self.assertEqual(batch.wav,result.wav)
                self.assertEqual(batch.pcm.tobytes(),result.pcm.tobytes())
                self.assertEqual(set(batch.signals),set(result.signals))
                for ref,expected in batch.signals.items():
                    actual=result.signals[ref]
                    self.assertEqual(len(expected),len(actual))
                    for start in range(0,len(expected),16384):
                        # Measured block/FFT rounding is <9e-14 on the frozen fixtures.
                        np.testing.assert_allclose(expected[start:start+16384],actual[start:start+16384],atol=2e-12,rtol=0,err_msg=str(ref))
                self.assertLessEqual(result.signals.resident_samples,8191)
                self.assertTrue(list(result.signals.directory.glob('*.f64')))
                location=result.signals.directory
            self.assertFalse(location.exists())

    def test_exact_captures_in_both_studios_with_eviction(self):
        for room in ('cedar','neon'):
            with self.subTest(room=room):
                song,studio,binding=fixture(room)
                self.compare(EquipmentStudio(studio,SmallSpoolConfig).session(song,binding))

    def test_actual_injected_factory_and_active_pickup_filters(self):
        class QuietFactory(GuitarFactory):
            implementation_id='test.spool-quiet-v1'
            def create(self,definition):
                return super().create(replace(definition,level=definition.level.as_dsp_float()/2))
        class QuietConfig(SmallSpoolConfig):
            def get_guitar_factory_class(self): return QuietFactory
        song,studio,binding=fixture()
        studio=replace(studio,devices=tuple(replace(d,neck_tone=4,bridge_tone=6) if d.id=='guitar' else d for d in studio.devices))
        self.compare(EquipmentStudio(studio,QuietConfig).session(song,binding))

    def test_custom_composite_processing_requires_explicit_plan(self):
        class CustomGuitar(GuitarInstrument):
            def process(self,notes,inputs,frames): return super().process(notes,inputs,frames)
        class CustomFactory(GuitarFactory):
            implementation_id='test.custom-composite-v1'
            def create(self,definition): return CustomGuitar(definition,self.strings)
        class CustomConfig(SmallSpoolConfig):
            def get_guitar_factory_class(self): return CustomFactory
        song,studio,binding=fixture()
        session=EquipmentStudio(studio,CustomConfig).session(song,binding)
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaisesRegex(ValueError,'explicit spool_plan'):
                session.export(Path(directory)/'out.wav')
            self.assertEqual(list(Path(directory).iterdir()),[])

    def test_instance_processing_override_is_not_silently_bypassed(self):
        class WrappedFactory(GuitarFactory):
            implementation_id='test.instance-wrapped-v1'
            def create(self,definition):
                device=super().create(definition)
                original=device.process
                device.process=lambda *args: original(*args)
                return device
        class WrappedConfig(SmallSpoolConfig):
            def get_guitar_factory_class(self): return WrappedFactory
        song,studio,binding=fixture()
        session=EquipmentStudio(studio,WrappedConfig).session(song,binding)
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaisesRegex(ValueError,'explicit spool_plan'):
                session.export(Path(directory)/'out.wav')

    def test_nested_runtime_routing_changes_are_rejected(self):
        class ReroutingFactory(GuitarFactory):
            implementation_id='test.changed-nested-routing-v1'
            def create(self,definition):
                device=super().create(definition);strings=device.children['strings']
                strings.component=replace(strings.component,connections=tuple(reversed(strings.component.connections)))
                device.component=replace(device.component,children=tuple(strings.component if c.id=='strings' else c for c in device.component.children))
                return device
        class ReroutingConfig(SmallSpoolConfig):
            def get_guitar_factory_class(self): return ReroutingFactory
        song,studio,binding=fixture()
        session=EquipmentStudio(studio,ReroutingConfig).session(song,binding)
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaisesRegex(ValueError,'changed declared routing'):
                session.export(Path(directory)/'out.wav')

    def test_video_failure_and_cancellation_close_capture_store(self):
        from submediant.performance_video import PerformanceVideo
        song,studio,binding=fixture();session=EquipmentStudio(studio,SmallSpoolConfig).session(song,binding)
        original=session.renderer.render
        with tempfile.TemporaryDirectory() as directory:
            audio,video=Path(directory)/'out.wav',Path(directory)/'out.mp4'
            audio.write_bytes(b'old wav');video.write_bytes(b'old movie')
            for error in (RuntimeError('encoder failed'),KeyboardInterrupt()):
                results=[]
                def render(*args,**kwargs):
                    result=original(*args,**kwargs);results.append(result);return result
                with patch.object(session.video.encoder,'preflight'),patch.object(session.renderer,'render',side_effect=render),patch.object(PerformanceVideo,'render',side_effect=error):
                    with self.assertRaises(type(error)): session.export(audio,video)
                self.assertFalse(results[0].signals.directory.exists())
                self.assertEqual(audio.read_bytes(),b'old wav');self.assertEqual(video.read_bytes(),b'old movie')

    def test_failed_export_closes_store_and_preserves_destination(self):
        song,studio,binding=fixture();session=EquipmentStudio(studio,SmallSpoolConfig).session(song,binding)
        original=session.renderer.render;results=[]
        def render(*args,**kwargs):
            result=original(*args,**kwargs);results.append(result);return result
        with tempfile.TemporaryDirectory() as directory:
            target=Path(directory)/'existing.wav';target.write_bytes(b'original')
            with patch.object(session.renderer,'render',side_effect=render),patch.object(SpooledPerformanceResult,'copy_wav',side_effect=OSError('copy failed')):
                with self.assertRaises(OSError): session.export(target)
            self.assertEqual(target.read_bytes(),b'original')
            self.assertFalse(results[0].signals.directory.exists())
            with session.export(target) as result: self.assertEqual(target.read_bytes(),result.wav)
