from submediant.equipment_dsp import GuitarStringFactory
"""Equipment studios perform one score with isolated devices and real observations."""
from equipment_render_support import skin_factory
from dataclasses import replace
from pathlib import Path
import copy
import json
import tempfile
import unittest

import numpy as np

from submediant.performance_model import MusicalSong, PerformanceBinding
from submediant.equipment_model import EquipmentStudioDefinition
from submediant.equipment_studio import EquipmentStudio, EquipmentStudioConfig
from submediant.equipment_dsp import GuitarFactory
from submediant.component_model import SignalRef

ROOT=Path(__file__).resolve().parents[1]
EXAMPLE=ROOT/'examples/performance'
TECHNIQUE_SONG=ROOT/'tests/fixtures/guitar-techniques.song.json'


def fixture(room='cedar'):
    # Full-detail baseline; checked-in demonstration studios explicitly hide detail.
    from submediant.component_model import DescendantVisibility
    from submediant.equipment_model import GuitarDefinition,EquipmentLayoutStyle
    song=MusicalSong.load(TECHNIQUE_SONG)
    studio=EquipmentStudioDefinition.load(ROOT/f'studios/{room}-room.equipment.json')
    studio=replace(studio,devices=tuple(replace(d,string_detail=DescendantVisibility(),show_components=True,string_leds=False) if isinstance(d,GuitarDefinition) else d for d in studio.devices))
    studio=replace(studio,layout_style=EquipmentLayoutStyle.COMPOUND)
    binding=PerformanceBinding.load(EXAMPLE/f'{room}.binding.json')
    return song,studio,binding


class EquipmentPerformanceTests(unittest.TestCase):
    def test_same_score_two_studios_and_repeated_sessions(self):
        song,definition,binding=fixture();other_song,other,other_binding=fixture('neon')
        before=(TECHNIQUE_SONG).read_bytes()
        studio=EquipmentStudio(definition);session=studio.session(song,binding)
        first=session.render();again=session.render();fresh=studio.session(song,binding).render()
        self.assertEqual(first.wav,again.wav);self.assertEqual(first.wav,fresh.wav)
        second=EquipmentStudio(other).session(other_song,other_binding).render()
        self.assertNotEqual(first.wav,second.wav);self.assertNotEqual(first.render_id,second.render_id)
        self.assertEqual(before,(TECHNIQUE_SONG).read_bytes())
        self.assertGreater(first.frames,song.duration_frames)
        self.assertEqual(set(first.layout.element_ids),set(first.plan.display_ids))
        self.assertEqual(first.frames,first.plan.output_frames)

    def test_invalid_note_and_slide_boundaries(self):
        raw=json.loads((TECHNIQUE_SONG).read_text())
        changes=(('startFrame',True),('durationFrames',0),('pitch',128),('velocity',float('nan')),
                 ('voice',''),('slideFrom','absent'))
        for field,value in changes:
            data=copy.deepcopy(raw);data['parts'][0]['notes'][0][field]=value
            with self.subTest(field=field),self.assertRaises(ValueError): MusicalSong.from_dict(data)
        data=copy.deepcopy(raw);data['parts'][0]['notes'][1]['id']=data['parts'][0]['notes'][0]['id']
        with self.assertRaisesRegex(ValueError,'Duplicate'): MusicalSong.from_dict(data)
        data=copy.deepcopy(raw);data['parts'][0]['notes'][1]['startFrame']=1
        with self.assertRaisesRegex(ValueError,'overlap|slide'): MusicalSong.from_dict(data)

    def test_routing_and_bindings_fail_before_factories_execute(self):
        song,definition,binding=fixture()
        for change in (replace(binding,assignments=()),
                       replace(binding,assignments=(replace(binding.assignments[0],device='missing'),*binding.assignments[1:]))):
            with self.subTest(change=change),self.assertRaises(ValueError):
                EquipmentStudio(definition).session(song,change)
        raw=json.loads((ROOT/'studios/cedar-room.equipment.json').read_text())
        for edge in (dict(source=['amp','out'],target=['guitar','notes'],gain=1),raw['connections'][0]):
            data=copy.deepcopy(raw);data['connections'].append(edge)
            with self.subTest(edge=edge),self.assertRaises(ValueError): EquipmentStudioDefinition.from_dict(data)
        data=copy.deepcopy(raw);data['connections'].append(dict(source=['mix','out'],target=['amp','in'],gain=1))
        with self.assertRaisesRegex(ValueError,'cycle'): EquipmentStudioDefinition.from_dict(data)

    def test_injected_factory_executes_and_effective_identity_changes(self):
        class QuieterGuitarFactory(GuitarFactory):
            implementation_id='test.quieter-guitar-v1'
            calls=0
            def create(self,definition):
                self.calls+=1
                return super().create(replace(definition,level=definition.level.as_dsp_float()/2))
        class QuietStudio(EquipmentStudioConfig):
            def get_guitar_factory_class(self): return QuieterGuitarFactory
        song,definition,binding=fixture()
        normal=EquipmentStudio(definition).session(song,binding).render()
        session=EquipmentStudio(definition,QuietStudio).session(song,binding)
        quiet=session.render()
        self.assertEqual(session.renderer.factories.guitar.calls,1)
        self.assertNotEqual(normal.wav,quiet.wav);self.assertNotEqual(normal.render_id,quiet.render_id)
        self.assertEqual(quiet.wav,session.render().wav)

    def test_internal_slide_and_master_signals_are_real_and_read_only(self):
        song,definition,binding=fixture();result=EquipmentStudio(definition).session(song,binding).render()
        generator=sum(result.signals[SignalRef(('guitar','strings',f'string-{i}','generator'),'out')] for i in range(1,7))
        slide=sum(result.signals[SignalRef(('guitar','strings',f'string-{i}','slide'),'squeak')] for i in range(1,7))
        combined=result.signals[SignalRef(('guitar',),'out')]
        self.assertTrue(np.any(slide));self.assertFalse(np.any(slide[:12000]))
        residual=sum(result.signals[SignalRef(('guitar','strings',f'string-{i}','lift'),'residual')] for i in range(1,7))
        self.assertTrue(np.allclose(combined,generator+slide+residual))
        self.assertTrue(np.any(residual))
        with self.assertRaises(ValueError): combined[0]=1
        master=result.signals[SignalRef(('mix',),'out')]
        self.assertEqual(result.pcm.tobytes(),np.rint(master*32767).astype('<i2').tobytes())
        for placement in result.layout.placements:
            element=placement.element
            if element.signal is not None: self.assertIn(element.signal,result.signals)
        self.assertNotEqual(generator.tobytes(),master[:len(generator)].tobytes())

    def test_cli_outputs_protect_all_documents(self):
        from submediant.cli import main
        with tempfile.TemporaryDirectory() as directory:
            dest=Path(directory)/'song.wav'
            args=['audio',str(TECHNIQUE_SONG),str(dest),'--studio',str(ROOT/'studios/cedar-room.equipment.json'),
                  '--binding',str(EXAMPLE/'cedar.binding.json')]
            self.assertEqual(main(args),0);self.assertTrue(dest.read_bytes().startswith(b'RIFF'))
            args[2]=str(EXAMPLE/'cedar.binding.json');before=(EXAMPLE/'cedar.binding.json').read_bytes()
            self.assertEqual(main(args),2);self.assertEqual((EXAMPLE/'cedar.binding.json').read_bytes(),before)

    def test_bends_harmonics_and_warm_amp_frequency_response(self):
        from submediant.performance_model import Note,BendPoint
        from submediant.equipment_model import GuitarDefinition,AmplifierDefinition
        from submediant.equipment_dsp import StringGenerators,Amplifier
        note=Note('tone',0,24000,69,1,'string-5')
        bare=GuitarDefinition('g','Guitar',brightness=0,octave_up_level=0,sub_octave_level=0,
                             fourth_harmonic_level=0,quarter_frequency_level=0)
        def spectrum(definition): return abs(np.fft.rfft(StringGenerators(definition).render((note,),24000)))
        baseline=spectrum(bare)
        for field,frequency in (('octave_up_level',880),('sub_octave_level',220),
                                ('fourth_harmonic_level',1760),('quarter_frequency_level',110)):
            with self.subTest(partial=field):
                layered=spectrum(replace(bare,**{field:.1}))
                self.assertGreater(layered[frequency],baseline[frequency]*10)
        bent=replace(note,bends=(BendPoint(0,0),BendPoint(18000,12)))
        audio=StringGenerators(bare).render((bent,),24000)
        early=np.argmax(abs(np.fft.rfft(audio[1000:3000])))
        late=np.argmax(abs(np.fft.rfft(audio[21000:23000])))
        self.assertGreater(late,early*1.6)
        amp=Amplifier(AmplifierDefinition('a','Warm amp',gain=1,drive=0))
        gains=[]
        for hz in (25,440,10000):
            signal=np.sin(2*np.pi*hz*np.arange(24000)/24000)*.1
            out=amp.process((),{'in':signal},24000).outputs['out']
            gains.append(float(np.sqrt(np.mean(out[2000:]**2))))
        self.assertGreater(gains[1],gains[0]*1.5);self.assertGreater(gains[1],gains[2]*1.5)

    def test_slide_does_not_follow_another_string_and_lift_is_quiet(self):
        from submediant.performance_model import Note,MusicalPart
        from submediant.component_model import InstrumentFamily
        from submediant.equipment_model import GuitarDefinition
        from submediant.equipment_dsp import GuitarFactory
        notes=(Note('a',0,1000,64,.8,'string-4'),Note('b',1000,1000,67,.8,'string-4',slide_from='a'))
        other=Note('other',300,900,80,.9,'string-2')
        definition=GuitarDefinition('g','Guitar')
        def render(values):
            part=MusicalPart('lead',InstrumentFamily.STRING,values)
            return GuitarFactory(GuitarStringFactory()).create(definition).process(part.notes,{},12000)
        a,b=render(notes),render((*notes,other))
        ref=SignalRef(('g','strings','string-4','slide'),'squeak')
        self.assertTrue(np.array_equal(a.internal[ref],b.internal[ref]))
        residual=a.internal[SignalRef(('g','strings','string-4','lift'),'residual')]
        self.assertFalse(np.any(residual[:2000]));self.assertTrue(np.any(residual[2000:]))
        self.assertLess(np.max(abs(residual)),np.max(abs(a.outputs['out']))*.03)
        no_lift=render(tuple(replace(n,finger_lift=False) for n in notes))
        self.assertFalse(np.any(no_lift.internal[SignalRef(('g','strings','string-4','lift'),'residual')]))

    def test_dry_and_room_paths_align_and_retain_the_declared_tail(self):
        song,definition,binding=fixture();r=EquipmentStudio(definition).session(song,binding).render()
        signals=r.signals
        cabinet=signals[SignalRef(('cabinet',),'out')];room=signals[SignalRef(('room',),'out')]
        master=signals[SignalRef(('mix',),'out')]
        expected=np.zeros(len(master));expected[:len(cabinet)]+=cabinet;expected[:len(room)]+=room
        self.assertTrue(np.array_equal(master,expected*next(d.gain.as_dsp_float() for d in definition.devices if d.id=='mix')))
        reflections=next(d for d in definition.devices if d.id=='room').reflections
        room_expected=np.zeros(len(room))
        for reflection in reflections:
            room_expected[reflection.delay_frames:reflection.delay_frames+len(cabinet)]+=cabinet*.25*reflection.gain.as_dsp_float()
        self.assertTrue(np.allclose(room,room_expected))
        self.assertEqual(len(room),len(cabinet)+max(r.delay_frames for r in reflections))

    def test_incomplete_layout_and_wrong_display_sources_are_rejected(self):
        from submediant.performance_layout import PerformanceLayout
        class MissingDisplay(PerformanceLayout):
            def build(self,studio):
                layout=super().build(studio)
                return replace(layout,placements=layout.placements[:-1])
        class ChangedDisplay(PerformanceLayout):
            def build(self,studio):
                layout=super().build(studio);placements=list(layout.placements)
                i=next(i for i,p in enumerate(placements) if p.element.signal is not None)
                placements[i]=replace(placements[i],element=replace(placements[i].element,signal=SignalRef(('mix',),'out')))
                return replace(layout,placements=tuple(placements))
        song,definition,binding=fixture()
        for layout in (MissingDisplay,ChangedDisplay):
            class InvalidConfig(EquipmentStudioConfig):
                def get_layout_class(self): return layout
            with self.subTest(layout=layout),self.assertRaisesRegex(ValueError,'display'):
                EquipmentStudio(definition,InvalidConfig).session(song,binding)

    def test_composed_drum_kit_and_unmapped_notes(self):
        from submediant.equipment_model import DrumKitDefinition,MixerDefinition,Endpoint,Connection
        from submediant.performance_model import MusicalPart,Note,PartAssignment
        from submediant.component_model import InstrumentFamily
        song=MusicalSong('Kit study',2400,(MusicalPart('drums',InstrumentFamily.PERCUSSION,
            tuple(Note(f'n{i}',i*600,300,pitch,.7,'kit') for i,pitch in enumerate((36,38,42)))),))
        studio=EquipmentStudioDefinition('kit-room',(DrumKitDefinition('kit','Kit'),MixerDefinition('mix','Mixer')),
            (Connection(Endpoint('kit','out'),Endpoint('mix','in')),),Endpoint('mix','out'))
        binding=PerformanceBinding((PartAssignment('drums','kit'),))
        r=EquipmentStudio(studio).session(song,binding).render()
        for voice in ('kick','snare','hat'):
            self.assertTrue(np.any(r.signals[SignalRef(('kit',voice),'out')]))
        self.assertEqual(r.wav,EquipmentStudio(studio).session(song,binding).render().wav)
        bad=replace(song,parts=(replace(song.parts[0],notes=(replace(song.parts[0].notes[0],pitch=35),)),))
        with self.assertRaisesRegex(ValueError,'Unsupported drum-kit'):
            EquipmentStudio(studio).session(bad,binding)

    def test_version_clock_and_same_frame_order_boundaries(self):
        from submediant.performance_model import Note,MusicalPart
        from submediant.component_model import InstrumentFamily
        a=Note('a',0,100,64,.5,'string-4');b=Note('b',0,100,69,.5,'string-3')
        x=MusicalPart('part',InstrumentFamily.STRING,(a,b));y=MusicalPart('part',InstrumentFamily.STRING,(b,a))
        self.assertEqual(x,y)
        raw=json.loads((TECHNIQUE_SONG).read_text())
        for field,value in (('version',True),('durationFrames',float('inf')),('sampleRate',48000)):
            with self.subTest(field=field),self.assertRaises(ValueError): MusicalSong.from_dict(dict(raw,**{field:value}))

    def test_nested_composites_keep_distinct_generator_paths_and_panels(self):
        from types import SimpleNamespace
        from submediant.component_model import ComponentDefinition,ComponentPanel,DisplayElement,DisplayKind,audio_in,audio_out
        from submediant.equipment_model import wire
        from submediant.equipment_dsp import CompositeAudioComponent,DeviceAudio,SumAudio
        from submediant.performance_layout import PerformanceLayout
        class Constant:
            def __init__(self,value): self.value=value
            def process(self,notes,inputs,frames): return DeviceAudio({'out':np.full(frames,self.value)},{})
        children=[];runtime={}
        for id_,value in (('left',.1),('right',.2)):
            generator=ComponentDefinition('generator','Generator',(audio_out(),),generator=True,
                panel=ComponentPanel('Generator',(DisplayElement('wave','Wave',DisplayKind.WAVEFORM,
                    SignalRef(('root',id_,'generator'),'out')),)))
            child=ComponentDefinition(id_,id_,(audio_out(),),(generator,),(wire('generator','out',None,'out'),))
            children.append(child);runtime[id_]=CompositeAudioComponent(child,{'generator':Constant(value)})
        summer=ComponentDefinition('sum','Sum',(audio_in(),audio_out()))
        root=ComponentDefinition('root','Root',(audio_out(),),(*children,summer),
            (wire('left','out','sum','in'),wire('right','out','sum','in'),wire('sum','out',None,'out')))
        runtime['sum']=SumAudio();result=CompositeAudioComponent(root,runtime).process((),{},20)
        for id_,value in (('left',.1),('right',.2)):
            self.assertTrue(np.all(result.internal[SignalRef(('root',id_,'generator'),'out')]==value))
        layout=PerformanceLayout(skin_factory()).build(SimpleNamespace(devices=[SimpleNamespace(component=root)]))
        self.assertEqual(len(layout.placements),2)
        self.assertTrue(all(p.element.signal in result.internal for p in layout.placements))

    def test_unwired_required_components_fail_validation(self):
        from submediant.component_model import ComponentDefinition,audio_in,audio_out
        from submediant.equipment_model import wire
        child=ComponentDefinition('slide','Slide',(audio_in(),audio_out()))
        with self.assertRaisesRegex(ValueError,'required internal input'):
            ComponentDefinition('g','Guitar',(audio_out(),),(child,),(wire('slide','out',None,'out'),))
        with self.assertRaisesRegex(ValueError,'required composite output'):
            ComponentDefinition('g','Guitar',(audio_in(),audio_out()),(child,),(wire(None,'in','slide','in'),))

    def test_programmatic_export_protects_loaded_document_aliases(self):
        from submediant.equipment_studio import EquipmentStudio
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            source=root/'score.json';source.write_bytes((TECHNIQUE_SONG).read_bytes())
            binding=root/'binding.json';binding.write_bytes((EXAMPLE/'cedar.binding.json').read_bytes())
            studio=root/'studio.json';studio.write_bytes((ROOT/'studios/cedar-room.equipment.json').read_bytes())
            session=EquipmentStudio(EquipmentStudioDefinition.load(studio)).session(MusicalSong.load(source),PerformanceBinding.load(binding))
            for protected in (source,binding,studio):
                for kind in ('direct','symlink','hardlink'):
                    dest=protected if kind=='direct' else root/f'{protected.stem}-{kind}'
                    if kind=='symlink': dest.symlink_to(protected)
                    if kind=='hardlink': dest.hardlink_to(protected)
                    before=protected.read_bytes()
                    with self.subTest(path=protected,kind=kind),self.assertRaisesRegex(ValueError,'different files'):
                        session.export(dest)
                    self.assertEqual(protected.read_bytes(),before)

    def test_high_partials_and_bends_are_nyquist_safe(self):
        from submediant.performance_model import Note,BendPoint
        from submediant.equipment_model import GuitarDefinition
        from submediant.equipment_dsp import StringGenerators
        bare=GuitarDefinition('g','Guitar',brightness=0,octave_up_level=0,sub_octave_level=0,fourth_harmonic_level=0)
        note=Note('high',0,24000,105,.8,'string-1')
        a=StringGenerators(bare).render((note,),24000)
        b=StringGenerators(replace(bare,fourth_harmonic_level=.2)).render((note,),24000)
        self.assertTrue(np.array_equal(a,b))
        bent=replace(note,pitch=100,bends=(BendPoint(0,0),BendPoint(12000,2)))
        a=StringGenerators(bare).render((bent,),24000)
        b=StringGenerators(replace(bare,fourth_harmonic_level=.2)).render((bent,),24000)
        self.assertTrue(np.array_equal(a[13000:],b[13000:]));self.assertFalse(np.array_equal(a[:3000],b[:3000]))
        song,definition,binding=fixture()
        bad=replace(song,parts=(replace(song.parts[0],notes=(replace(note,pitch=127),)),))
        with self.assertRaisesRegex(ValueError,'Nyquist'): EquipmentStudio(definition).session(bad,binding)

    def test_oversized_panel_and_missing_instrument_generator_fail_early(self):
        from submediant.component_model import ComponentDefinition,ComponentPanel,DisplayElement,DisplayKind,musical_in,audio_out
        from submediant.equipment_model import GuitarDefinition
        with self.assertRaisesRegex(ValueError,'waveform generator'):
            ComponentDefinition('g','Guitar',(musical_in(),audio_out())).validate_instrument()
        class OversizedGuitar(GuitarDefinition):
            @property
            def component(self):
                return replace(super().component,panel=ComponentPanel('Large panel',tuple(
                    DisplayElement(f'e{i}',f'Setting {i}',DisplayKind.SETTING,value='1') for i in range(257))))
        song,definition,binding=fixture()
        definition=replace(definition,devices=(OversizedGuitar('guitar','Guitar'),*definition.devices[1:]))
        with self.assertRaisesRegex(ValueError,'Panel display limit'):
            EquipmentStudio(definition).session(song,binding)

    def test_expected_output_pin_is_bound_to_the_complete_render_configuration(self):
        song,definition,binding=fixture();session=EquipmentStudio(definition).session(song,binding)
        first=session.render()
        self.assertEqual(first.wav,session.render(expected=(first.render_id,first.wav_sha256)).wav)
        for pin in (('other',first.wav_sha256),(first.render_id,'0'*64)):
            with self.subTest(pin=pin),self.assertRaisesRegex(ValueError,'identity|SHA-256'):
                session.render(expected=pin)
        with self.assertRaises(ValueError): first.pcm.setflags(write=True)
        with self.assertRaises(ValueError): next(iter(first.signals.values())).setflags(write=True)

    def test_serial_and_parallel_tail_limits_reject_instead_of_truncating(self):
        from submediant.equipment_model import GuitarDefinition,RoomDefinition,Reflection,MixerDefinition,Endpoint,Connection
        from submediant.performance_model import MusicalPart,Note,PartAssignment
        from submediant.component_model import InstrumentFamily
        song=MusicalSong('Tail boundary',100,(MusicalPart('lead',InstrumentFamily.STRING,(Note('n',0,10,64,.5,'string-4'),)),))
        devices=(GuitarDefinition('g','Guitar',release_frames=1,lift_frames=1),
            *(RoomDefinition(f'r{i}',f'Room {i}',reflections=(Reflection(delay,.1),)) for i,delay in enumerate((23999,24000,24000,24000))),
            RoomDefinition('parallel','Parallel room',reflections=(Reflection(1000,.1),)),MixerDefinition('m','Master'))
        def route(a,b): return Connection(Endpoint(a,'out'),Endpoint(b,'in'))
        routes=(route('g','r0'),route('r0','r1'),route('r1','r2'),route('r2','r3'),route('r3','m'),route('g','parallel'),route('parallel','m'))
        studio=EquipmentStudioDefinition('tail-room',devices,routes,Endpoint('m','out'))
        binding=PerformanceBinding((PartAssignment('lead','g'),))
        self.assertEqual(EquipmentStudio(studio).session(song,binding).plan.output_frames,96100)
        bad=replace(studio,devices=tuple(replace(d,reflections=(Reflection(24000,.1),)) if d.id=='r0' else d for d in devices))
        with self.assertRaisesRegex(ValueError,'tail/allocation'): EquipmentStudio(bad).session(song,binding)

    def test_bent_slide_continues_effective_pitch_phase_and_envelope(self):
        from submediant.equipment_dsp import StringGenerators,frequency
        from submediant.equipment_model import GuitarDefinition
        from submediant.performance_model import Note,BendPoint,MusicalPart
        from submediant.component_model import InstrumentFamily
        d=GuitarDefinition('g','Guitar',brightness=0,octave_up_level=0,sub_octave_level=0,fourth_harmonic_level=0)
        first=Note('a',0,1200,60,.8,'string-4',bends=(BendPoint(0,2),))
        second=Note('b',1200,1200,64,.8,'string-4',slide_from='a',bends=(BendPoint(0,-1),))
        part=MusicalPart('lead',InstrumentFamily.STRING,(first,second))
        audio=StringGenerators(d).render(part.notes,2400)
        pitches=np.concatenate((np.linspace(62,63,960),np.full(240,63)))
        hz=frequency(pitches);phase_start=2*np.pi*frequency(62)*1200/24000
        phases=phase_start+2*np.pi*np.concatenate(([0],np.cumsum(hz[:-1])))/24000
        from submediant.equipment_dsp import GuitarDSPParameters
        d=GuitarDSPParameters.from_definition(d)
        terminal_level=d.level*.8*np.exp(-1199/(24000*d.decay_seconds))
        expected=np.sin(phases)*terminal_level*np.exp(-np.arange(1200)/(24000*d.decay_seconds))
        self.assertTrue(np.allclose(audio[1200:],expected,rtol=1e-12,atol=1e-12))
        with self.assertRaisesRegex(ValueError,'slide'):
            replace(part,notes=(first,replace(second,duration_frames=1,bends=())))

    def test_invalid_dsp_and_overflow_preserve_existing_destinations(self):
        from submediant.equipment_model import Connection
        class InvalidGuitarFactory(GuitarFactory):
            implementation_id='test.invalid-waveform-v1'
            value=float('nan')
            def create(self,definition):
                device=super().create(definition)
                generator=device.children['strings'].children['string-1'].children['generator']
                process=generator.process_block;value=self.value
                def invalid(*args):
                    result=process(*args)
                    return replace(result,outputs={'out':np.full(len(result.outputs['out']),value)})
                generator.process_block=invalid
                return device
        class InvalidConfig(EquipmentStudioConfig):
            def get_guitar_factory_class(self): return InvalidGuitarFactory
        song,studio,binding=fixture()
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);audio=root/'master.wav';audio.write_bytes(b'old master')
            for value in (float('nan'),float('inf'),2.0,1e308):
                InvalidGuitarFactory.value=value
                # Route the malformed signal directly to master; a 4x cable
                # additionally proves finite inputs can overflow during summing.
                routes=tuple(replace(c,gain=4) if c.source.device=='guitar' else c for c in studio.connections)
                altered=replace(studio,connections=routes)
                with self.subTest(value=value),self.assertRaisesRegex(ValueError,'waveform|range'):
                    EquipmentStudio(altered,InvalidConfig).session(song,binding).export(audio)
                self.assertEqual(audio.read_bytes(),b'old master')
                self.assertFalse(list(root.glob('.submediant-*')))
