"""Native four-string ownership, strum order and bounded deterministic rings."""
from dataclasses import replace
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import numpy as np
from submediant import EquipmentStudio,EquipmentStudioConfig,EquipmentStudioDefinition
from submediant.performance_model import MusicalSong,MusicalPart,Note,PerformanceBinding,PartAssignment,StrummedChord,StringPitch,StrumDirection
from submediant.component_model import InstrumentFamily,SignalRef
from submediant.audio_component import BlockOptions


def fixture():
    studio=EquipmentStudioDefinition.from_dict(dict(format='submediant.equipment-studio',version=1,id='uke-test',
        devices=[dict(id='uke',label='Ukulele',kind='ukulele',level=1,showComponents=False),dict(id='mix',label='Master',kind='mixer',gain=1)],
        connections=[dict(source=['uke','out'],target=['mix','in'],gain=1)],master=['mix','out']))
    notes=(Note('g',0,2400,67,.6,'string-1'),Note('c',0,3600,60,.6,'string-2'),Note('solo',2400,2400,72,.5,'string-1'))
    song=MusicalSong('Ukulele test',6000,(MusicalPart('uke',InstrumentFamily.STRING,notes),),tempo_bpm=120)
    return song,studio,PerformanceBinding((PartAssignment('uke','uke'),))


class UkuleleEquipmentTests(unittest.TestCase):
    def test_mixed_marimba_and_ukulele_preserve_independent_outputs(self):
        from submediant.marimba_equipment import MarimbaDefinition
        from submediant.equipment_model import Connection,Endpoint
        song,studio,binding=fixture();baseline=EquipmentStudio(studio).session(song,binding).render()
        bar=MarimbaDefinition('bar','Marimba',level=.2,show_components=False)
        mixed=replace(studio,devices=(studio.devices[0],bar,studio.devices[1]),
            connections=(*studio.connections,Connection(Endpoint('bar','out'),Endpoint('mix','in'),1)))
        part=MusicalPart('bar',InstrumentFamily.PERCUSSION,(Note('bar',0,240,60,.5,'bar-60'),))
        result=EquipmentStudio(mixed).session(replace(song,parts=(*song.parts,part)),
            PerformanceBinding((*binding.assignments,PartAssignment('bar','bar')))).render()
        for ref in baseline.signals:
            if ref.path[0]=='uke':np.testing.assert_array_equal(result.signals[ref],baseline.signals[ref])
        self.assertGreater(np.max(abs(result.signals[SignalRef(('bar',),'out')])),0)

    def test_complete_body_tail_and_retrigger_on_block_boundary(self):
        from submediant.ukulele_dsp import UkuleleBodyFactory
        song,studio,binding=fixture();d=studio.devices[0]
        notes=(Note('first',0,257,67,.5,'string-1'),Note('next',257,257,72,.5,'string-1'))
        song=replace(song,duration_frames=514,parts=(replace(song.parts[0],notes=notes),))
        result=EquipmentStudio(studio).session(song,binding).render()
        self.assertEqual(result.frames,514+d.profile.release_frames+d.profile.body_frames-1)
        drive=result.signals[SignalRef(('uke','strings'),'out')]
        expected=np.convolve(drive[:514+d.profile.release_frames],UkuleleBodyFactory().kernel(d.body_profile))
        np.testing.assert_allclose(result.signals[SignalRef(('uke',),'out')],expected,atol=2e-12,rtol=0)
        self.assertGreater(np.max(abs(expected[514+d.profile.release_frames:])),0)
        class Custom(EquipmentStudioConfig):
            def get_block_options(self):return BlockOptions(257)
        with tempfile.TemporaryDirectory() as directory:
            with EquipmentStudio(studio,Custom).session(song,binding).export(Path(directory)/'boundary.wav') as actual:
                self.assertEqual(actual.wav,result.wav)
                np.testing.assert_array_equal(actual.signals[SignalRef(('uke','strings'),'out')][:],drive)

    def test_all_frets_and_extreme_supported_damping(self):
        from submediant.ukulele_dsp import UkuleleStringCompiler,UkuleleOptions,UkuleleStringBank
        _,studio,_=fixture();d=studio.devices[0];compiler=UkuleleStringCompiler(UkuleleOptions())
        for i,opening in enumerate(d.profile.tuning,1):
            for fret in range(13):
                note=Note('n',0,240,opening+fret,.2,f'string-{i}')
                with self.subTest(string=i,fret=fret):
                    result=UkuleleStringBank(d,compiler).process((note,),{},600).outputs['out']
                    self.assertTrue(np.isfinite(result).all());self.assertGreater(np.max(abs(result)),0)
        extreme=replace(d,profile=replace(d.profile,modes=31,fundamental_t60_seconds=.2,damping_slope=.2))
        modes=compiler.modes(extreme.profile,67)
        self.assertTrue(all(m.frames>=2 for m in modes))
        self.assertTrue(np.isfinite(UkuleleStringBank(extreme,compiler).process((Note('n',0,240,67,.2,'string-1'),),{},600).outputs['out']).all())

    def test_endpoint_coefficients_fretting_and_body_bound(self):
        import math
        from submediant.ukulele_dsp import UkuleleStringCompiler,UkuleleOptions,UkuleleBodyFactory
        _,studio,_=fixture();d=studio.devices[0];p=d.profile;compiler=UkuleleStringCompiler(UkuleleOptions())
        modes=compiler.modes(p,67);octave=compiler.modes(p,79)
        self.assertAlmostEqual(octave[0].frequency/modes[0].frequency,2)
        for mode in modes:
            n=mode.harmonic
            triangle=2*math.sin(n*math.pi*p.pluck_fraction)/(math.pi**2*n*n*p.pluck_fraction*(1-p.pluck_fraction))
            expected=n*math.pi*triangle*math.exp(-.5*(n*math.pi*p.contact_width)**2)*p.force_scale
            self.assertAlmostEqual(mode.amplitude,expected,places=15)
            self.assertLess(mode.frequency,11760)
        self.assertTrue(any(m.amplitude<0 for m in modes))
        body=UkuleleBodyFactory().kernel(p)
        self.assertLessEqual(sum(abs(body)),1+1e-12);self.assertFalse(body.flags.writeable)
        self.assertNotEqual(body.tobytes(),UkuleleBodyFactory().kernel(replace(d,body='bright').body_profile).tobytes())

    def test_release_density_and_work_fail_before_audio(self):
        from submediant.ukulele_dsp import UkuleleStringCompiler,UkuleleOptions,UkuleleBodyFactory,UkuleleStringBank
        _,studio,_=fixture();d=studio.devices[0];compiler=UkuleleStringCompiler(UkuleleOptions())
        dense=tuple(Note(f'n{i}',i,1,67,.01,'string-1') for i in range(9))
        with self.assertRaisesRegex(ValueError,'density'):compiler.plan(d,dense)
        bank=UkuleleStringBank(d,compiler)
        valid=dense[:8];frames=valid[-1].end_frame+d.profile.release_frames
        result=bank.process(valid,{},frames)
        self.assertTrue(np.any(result.outputs['out'][8:frames-1]))
        state=bank.block_state(valid,frames);bank.release_block_state(state);self.assertEqual(state,{})
        stream=bank.audio_blocks(valid,{},frames,BlockOptions(17));next(stream);stream.close()
        np.testing.assert_array_equal(result.outputs['out'],bank.process(valid,{},frames).outputs['out'])
        with self.assertRaisesRegex(ValueError,'truncate'):bank.block_state(valid,frames-1)
        song,studio,binding=fixture()
        class Tiny(EquipmentStudioConfig):
            def get_ukulele_options(self):return UkuleleOptions(max_work=1)
        with patch.object(UkuleleBodyFactory,'kernel',side_effect=AssertionError('Body DSP ran')):
            with self.assertRaisesRegex(ValueError,'budget'):EquipmentStudio(studio,Tiny).session(song,binding).render()
        loud=replace(d,profile=replace(d.profile,force_scale=.02,contact_width=.01,pluck_fraction=.08))
        notes=tuple(Note(f'n{i}',i//4,1,(67,60,64,69)[i%4],1,f'string-{i%4+1}') for i in range(32))
        with self.assertRaisesRegex(ValueError,'headroom'):compiler.plan(loud,notes)

    def test_actual_body_override_identity_and_expression_once(self):
        from submediant.ukulele_dsp import UkuleleBodyFactory
        from submediant.phrase_directions import PerformanceMode
        song,studio,binding=fixture();baseline=EquipmentStudio(studio).session(song,binding).render()
        class Quiet(UkuleleBodyFactory):
            implementation_id='test.quiet-uke-body'
            def kernel(self,profile):return super().kernel(profile)*.5
        class Custom(EquipmentStudioConfig):
            def get_ukulele_body_factory_class(self):return Quiet
        changed=EquipmentStudio(studio,Custom).session(song,binding).render()
        self.assertNotEqual(changed.render_id,baseline.render_id);self.assertNotEqual(changed.wav,baseline.wav)
        np.testing.assert_array_equal(changed.signals[SignalRef(('uke',),'out')],baseline.signals[SignalRef(('uke',),'out')]*.5)
        hashes=set()
        for mode in PerformanceMode:
            session=EquipmentStudio(studio).session(song,binding,performance_mode=mode)
            resolved=session.plan.devices[0].notes
            for a,b in zip(resolved,song.parts[0].notes):
                self.assertEqual((a.start_frame,a.pitch,a.duration_frames,a.voice),(b.start_frame,b.pitch,b.duration_frames,b.voice))
            result=session.render();hashes.add(result.wav_sha256)
            # First string has one attack in this interval; expression is only
            # the resolved velocity, never an extra gain in the string renderer.
            ratio=resolved[0].velocity/song.parts[0].notes[0].velocity
            np.testing.assert_allclose(result.signals[SignalRef(('uke','strings'),'string-1')][:2400],
                baseline.signals[SignalRef(('uke','strings'),'string-1')][:2400]*ratio,atol=2e-16,rtol=1e-14)
        self.assertEqual(len(hashes),3)

    def test_two_instances_keep_their_own_levels_and_body_state(self):
        song,studio,binding=fixture()
        from submediant.performance_model import PartAssignment
        d=studio.devices[0]
        other=replace(d,id='second',level=.5,body='bright')
        from submediant.equipment_model import Connection,Endpoint
        both=replace(studio,devices=(d,other,studio.devices[1]),connections=(*studio.connections,Connection(Endpoint('second','out'),Endpoint('mix','in'),1)))
        parts=(song.parts[0],replace(song.parts[0],id='second'))
        b=PerformanceBinding((binding.assignments[0],PartAssignment('second','second')))
        session=EquipmentStudio(both).session(replace(song,parts=parts),b)
        first=session.render();second=session.render();self.assertEqual(first.wav,second.wav)
        for i in range(1,5):np.testing.assert_array_equal(first.signals[SignalRef(('second','strings'),f'string-{i}')],
            first.signals[SignalRef(('uke','strings'),f'string-{i}')]*.5)

    def test_reentrant_strum_order_and_frets(self):
        song,studio,binding=fixture()
        for direction,expected in ((StrumDirection.DOWN,[67,60,64,69]),(StrumDirection.UP,[69,64,60,67])):
            chord=StrummedChord('strum',0,2400,.6,direction,300,tuple(StringPitch(f'string-{i+1}',p) for i,p in enumerate((67,60,64,69))))
            notes=chord.expand();self.assertEqual([n.pitch for n in notes],expected)
            self.assertEqual([n.start_frame for n in notes],[0,100,200,300])
            EquipmentStudio(studio).session(replace(song,parts=(replace(song.parts[0],notes=notes),)),binding).render()
        with self.assertRaises(ValueError):
            EquipmentStudio(studio).session(replace(song,parts=(replace(song.parts[0],notes=(replace(song.parts[0].notes[0],pitch=66),)),)),binding)

    def test_actual_string_and_body_signals_with_spool_parity(self):
        song,studio,binding=fixture();baseline=EquipmentStudio(studio).session(song,binding).render()
        strings=[baseline.signals[SignalRef(('uke','strings'),f'string-{i}')] for i in range(1,5)]
        np.testing.assert_array_equal(sum(strings),baseline.signals[SignalRef(('uke','strings'),'out')])
        self.assertFalse(np.any(strings[2]));self.assertFalse(np.any(strings[3]))
        self.assertTrue(np.any(baseline.signals[SignalRef(('uke','body'),'out')][5160:6000]))
        for size in (17,257):
            class Custom(EquipmentStudioConfig):
                def get_block_options(self):return BlockOptions(size)
            with tempfile.TemporaryDirectory() as directory:
                with EquipmentStudio(studio,Custom).session(song,binding).export(Path(directory)/'test.wav') as result:
                    self.assertEqual(result.wav,baseline.wav)
                    for ref in baseline.signals:np.testing.assert_allclose(result.signals[ref][:],baseline.signals[ref],atol=2e-12,rtol=0)

    def test_new_note_cannot_change_prefix_and_skin_cannot_change_audio(self):
        from submediant.skin_model import NAVY
        song,studio,binding=fixture();original=replace(song,parts=(replace(song.parts[0],notes=song.parts[0].notes[:2]),))
        a=EquipmentStudio(studio).session(original,binding).render();b=EquipmentStudio(studio).session(song,binding).render()
        np.testing.assert_allclose(a.signals[SignalRef(('uke',),'out')][:2400],b.signals[SignalRef(('uke',),'out')][:2400],atol=2e-12,rtol=0)
        changed=replace(studio,devices=(replace(studio.devices[0],skin=NAVY,show_components=True),studio.devices[1]))
        self.assertEqual(b.wav,EquipmentStudio(changed).session(song,binding).render().wav)


if __name__=='__main__':unittest.main()
