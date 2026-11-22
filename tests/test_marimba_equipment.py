"""Native marimba observations, xylophone-style panels and deterministic playback."""
from dataclasses import replace
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import numpy as np
from submediant import EquipmentStudio,EquipmentStudioConfig,EquipmentStudioDefinition
from submediant.performance_model import MusicalSong,MusicalPart,Note,PerformanceBinding,PartAssignment
from submediant.component_model import InstrumentFamily,SignalRef,DisplayKind,DisplayOrientation
from submediant.skin_model import NAVY,GUITAR
from submediant.audio_component import BlockOptions


def fixture():
    studio=EquipmentStudioDefinition.from_dict(dict(format='submediant.equipment-studio',version=1,id='marimba-test',
        devices=[dict(id='marimba',label='Marimba',kind='marimba',level=1,showComponents=False),dict(id='mix',label='Master',kind='mixer',gain=1)],
        connections=[dict(source=['marimba','out'],target=['mix','in'],gain=1)],master=['mix','out']))
    notes=(Note('first',0,240,48,.6,'bar-48'),Note('repeat',600,240,48,.4,'bar-48'),Note('upper',600,240,60,.7,'bar-60'))
    song=MusicalSong('Native marimba',2400,(MusicalPart('mallets',InstrumentFamily.PERCUSSION,notes),))
    return song,studio,PerformanceBinding((PartAssignment('mallets','marimba'),))


class MarimbaEquipmentTests(unittest.TestCase):
    def test_runtime_contact_matches_study_and_partial_preparation_recovers(self):
        from submediant.struck_bar_response import contact_pulse
        from submediant.mallet_response_graph import contact_pulse as study_contact
        from submediant.marimba_dsp import MarimbaResponseRenderer,MarimbaKernelProvider,MarimbaPreparationOptions,MarimbaBarBank
        for tau in (1e-5,1e-3,10/288000,np.nextafter(10/288000,0),np.nextafter(10/288000,1)):
            np.testing.assert_array_equal(contact_pulse(float(tau)),study_contact(float(tau)))
        class Interrupted(MarimbaResponseRenderer):
            def __init__(self):super().__init__();self.calls=0
            def render(self,response):
                self.calls+=1
                if self.calls==2:raise RuntimeError('cancel preparation')
                return super().render(response)
        song,studio,_=fixture();definition=studio.devices[0]
        bank=MarimbaBarBank(definition,MarimbaKernelProvider(Interrupted(),MarimbaPreparationOptions()))
        frames=song.duration_frames+definition.tail_frames
        with self.assertRaisesRegex(RuntimeError,'cancel preparation'):bank.block_state(song.parts[0].notes,frames)
        state=bank.block_state(song.parts[0].notes,frames)
        self.assertEqual(set(state['kernels']),{48,60});bank.release_block_state(state)

    def test_all_float_pins_lifetime_cleanup_and_corruption(self):
        from hashlib import sha256
        from submediant.marimba_dsp import MarimbaBarBank,MarimbaKernelProvider,MarimbaResponseRenderer,MarimbaPreparationOptions
        definition=fixture()[1].devices[0]
        provider=MarimbaKernelProvider(MarimbaResponseRenderer(),MarimbaPreparationOptions())
        bank=MarimbaBarBank(definition,provider)
        for pin in definition.profile.pins:
            note=Note('hit',0,1,pin.pitch,1,f'bar-{pin.pitch}')
            values=bank.process((note,),{},pin.frames).outputs['out']
            self.assertEqual(sha256(values.astype('<f8').tobytes()).hexdigest(),pin.float64le_sha256)
        note=Note('hit',0,1,48,1,'bar-48');frames=definition.profile.hit(48).frames
        with self.assertRaisesRegex(ValueError,'truncate'):bank.block_state((note,),frames-1)
        state=bank.block_state((note,),frames)
        self.assertFalse(state['kernels'][48].flags.writeable)
        bank.release_block_state(state);self.assertEqual(state,{})
        stream=bank.audio_blocks((note,),{},frames,BlockOptions(17));next(stream);stream.close()
        np.testing.assert_array_equal(bank.process((note,),{},frames).outputs['out'],
            bank.process((replace(note,duration_frames=1000),),{},frames).outputs['out'])
        class Corrupt(MarimbaResponseRenderer):
            def render(self,response):
                result=super().render(response);result[1]+=.001;return result
        with self.assertRaisesRegex(ValueError,'pin mismatch'):
            MarimbaBarBank(definition,MarimbaKernelProvider(Corrupt(),MarimbaPreparationOptions())).block_state((note,),frames)

    def test_invalid_gestures_and_density_fail_before_preparation(self):
        from submediant.marimba_dsp import MarimbaResponseRenderer
        song,studio,binding=fixture();note=song.parts[0].notes[0]
        cases=[(replace(note,pitch=72,voice='bar-72'),),(replace(note,voice='left'),),
            tuple(Note(f'n{p}',0,1,p,.1,f'bar-{p}') for p in (48,49,50)),
            tuple(Note(f'n{i}',i,1,48,.1,'bar-48') for i in range(33))]
        with patch.object(MarimbaResponseRenderer,'render',side_effect=AssertionError('DSP ran')):
            for notes in cases:
                with self.subTest(notes=len(notes)),self.assertRaises(ValueError):
                    EquipmentStudio(studio).session(replace(song,parts=(replace(song.parts[0],notes=notes),)),binding).render()

    def test_expression_is_applied_once_by_native_performer(self):
        from submediant.phrase_directions import PerformanceMode
        from submediant.marimba_dsp import MarimbaResponseRenderer
        song,studio,binding=fixture();song=replace(song,tempo_bpm=120)
        kernel=MarimbaResponseRenderer().render(studio.devices[0].profile.response(48))
        hashes=set()
        for mode in PerformanceMode:
            session=EquipmentStudio(studio).session(song,binding,performance_mode=mode)
            notes=session.plan.devices[0].notes;result=session.render();hashes.add(result.wav_sha256)
            for a,b in zip(notes,song.parts[0].notes):
                self.assertEqual((a.pitch,a.start_frame,a.duration_frames,a.voice),(b.pitch,b.start_frame,b.duration_frames,b.voice))
            np.testing.assert_array_equal(result.signals[SignalRef(('marimba','bars'),'bar-48')][:600],kernel[:600]*notes[0].velocity)
        self.assertEqual(len(hashes),3)

    def test_same_skin_and_ordered_vertical_readouts_as_xylophone(self):
        from submediant.xylophone_equipment import XylophoneDefinition,MalletInstrumentDefinition
        from submediant.equipment_model import EquipmentLayoutStyle
        song,studio,binding=fixture();definition=studio.devices[0]
        self.assertIsInstance(definition,MalletInstrumentDefinition)
        self.assertEqual(definition.resolved_skin(GUITAR),XylophoneDefinition('x','X').resolved_skin(GUITAR))
        self.assertEqual(definition.resolved_skin(GUITAR),NAVY)
        for style in EquipmentLayoutStyle:
            session=EquipmentStudio(replace(studio,layout_style=style)).session(song,binding)
            root=[p for p in session.plan.layout.placements if p.id.path==('marimba',)]
            bars=[p for p in root if p.element.kind is DisplayKind.LED_STRIP]
            self.assertEqual([p.element.signal.port for p in bars],[f'bar-{p}' for p in range(48,72)])
            self.assertTrue(all(p.element.orientation is DisplayOrientation.VERTICAL for p in bars))
            self.assertEqual(len({p.box.y for p in bars}),1)
            self.assertEqual(len({p.box.x for p in bars}),24)
            self.assertLess(max(p.box.bottom for p in root if p.element.kind is not DisplayKind.LED_STRIP),bars[0].box.y)
            session.plan.layout.validate_coverage(session.plan.display_ids)

    def test_bar_outputs_skin_visibility_and_spooling_preserve_audio(self):
        from submediant.signal_spool import SpoolOptions
        song,studio,binding=fixture();baseline=EquipmentStudio(studio).session(song,binding).render()
        bars=[baseline.signals[SignalRef(('marimba','bars'),f'bar-{p}')] for p in range(48,72)]
        np.testing.assert_allclose(sum(bars),baseline.signals[SignalRef(('marimba',),'out')],atol=1e-16,rtol=1e-14)
        self.assertGreater(max(abs(bars[0][840:5000])),0)
        changed=replace(studio,devices=(replace(studio.devices[0],skin=GUITAR,show_components=True),studio.devices[1]))
        other=EquipmentStudio(changed).session(song,binding).render()
        self.assertEqual(baseline.wav,other.wav)
        for ref in baseline.signals:np.testing.assert_array_equal(baseline.signals[ref],other.signals[ref])
        class SmallBlocks(EquipmentStudioConfig):
            def get_block_options(self):return BlockOptions(257)
            def get_spool_options(self):return SpoolOptions(cache_samples=4096,chunk_samples=1024,read_samples=257)
        with tempfile.TemporaryDirectory() as directory:
            with EquipmentStudio(studio,SmallBlocks).session(song,binding).export(Path(directory)/'out.wav') as result:
                self.assertEqual(result.wav,baseline.wav)
                for ref in baseline.signals:np.testing.assert_array_equal(baseline.signals[ref],result.signals[ref][:])

    def test_preflight_and_actual_injected_renderer_identity(self):
        from submediant.marimba_dsp import MarimbaResponseRenderer,MarimbaPreparationOptions
        song,studio,binding=fixture()
        class Tiny(EquipmentStudioConfig):
            def get_marimba_preparation_options(self):return MarimbaPreparationOptions(max_samples=1)
        with patch.object(MarimbaResponseRenderer,'render',side_effect=AssertionError('DSP ran')):
            with self.assertRaisesRegex(ValueError,'budget'):EquipmentStudio(studio,Tiny).session(song,binding).render()
        calls=[]
        class Recording(MarimbaResponseRenderer):
            implementation_id='test.recorded-marimba-renderer'
            def render(self,response):calls.append(1);return super().render(response)
        class Custom(EquipmentStudioConfig):
            def get_marimba_response_renderer_class(self):return Recording
        baseline=EquipmentStudio(studio).session(song,binding).render()
        actual=EquipmentStudio(studio,Custom).session(song,binding).render()
        self.assertEqual(len(calls),2);self.assertEqual(actual.wav,baseline.wav);self.assertNotEqual(actual.render_id,baseline.render_id)


if __name__=='__main__':unittest.main()
