from percussion_render_support import kit_factory
"""Clean percussion articulation, causal choking, tuning and Pocket parity."""
from dataclasses import replace
import unittest
import numpy as np
from submediant.component_model import RATE,SignalRef,InstrumentFamily
from submediant.percussion_legacy import *
from submediant.percussion_dsp import CymbalAudio,MembraneAudio,WireAudio
from submediant.percussion_factory import PercussionKitFactory
from submediant.equipment_model import DrumKitDefinition,EquipmentStudioDefinition,MixerDefinition,Endpoint,Connection
from submediant.equipment_studio import EquipmentStudio
from submediant.performance_model import MusicalPart,MusicalSong,Note,PerformanceBinding,PartAssignment
from submediant.parameter_bindings import ParameterResolver
from submediant.equipment_binding_resolution import resolve_equipment

class CleanPercussionTests(unittest.TestCase):
    def test_families_are_abstract_and_drums_are_tuned(self):
        for cls in (DrumDefinition,SnareDefinition,CymbalDefinition,HiHatDefinition):
            with self.subTest(cls=cls.__name__),self.assertRaises(TypeError): cls('x','X')
        for cls,hz in ((KickDefinition,55),(HighTomDefinition,147),(LowTomDefinition,110),(FloorTomDefinition,73),(RockSnareDefinition,196)):
            p=cls('drum','Drum');p=replace(p,body=replace(p.body,pitch_drop=0,attack=0))
            waveform=MembraneAudio(p,338).process((DrumStrike('a',0,'drum',.8),),{},RATE).outputs['out']
            spectrum=abs(np.fft.rfft(waveform[1200:8400]*np.hanning(7200)));frequency=np.argmax(spectrum)*RATE/7200
            self.assertLess(abs(frequency-hz),4)
    def test_cymbal_zones_and_overlapping_strikes(self):
        p=CrashDefinition('crash','Crash');audio=CymbalAudio(p,338)
        waveforms=[audio.process((CymbalStrike('hit',0,p.id,.7,z),),{},RATE*3).outputs['out'] for z in StrikeZone]
        self.assertEqual(len({w.tobytes() for w in waveforms}),3)
        a=CymbalStrike('a',0,p.id,.5);b=CymbalStrike('b',1000,p.id,.4)
        one=audio.process((a,),{},RATE*3).outputs['out'];two=audio.process((b,),{},RATE*3).outputs['out']
        np.testing.assert_array_equal(audio.process((a,b),{},RATE*3).outputs['out'],one+two)
        self.assertTrue(np.any(one[1000:2000]))
    def test_hat_close_is_causal_and_local_and_same_frame_precedes_strike(self):
        p=RockHiHatDefinition('hat','Hat');audio=CymbalAudio(p,338)
        opened=(HatPosition('open',0,'hat',HatState.OPEN),CymbalStrike('a',0,'hat',.7))
        full=audio.process(opened,{},RATE).outputs['out']
        events=(*opened,HatPosition('close',4000,'hat',HatState.CLOSED))
        closed=audio.process(events,{},RATE).outputs['out']
        np.testing.assert_array_equal(full[:4000],closed[:4000]);self.assertFalse(np.any(closed[4120:]))
        self.assertTrue(np.any(full[5000:6000]))
        with_hit=(*events,CymbalStrike('b',4000,'hat',.7))
        part=MusicalPart('drums',InstrumentFamily.PERCUSSION,(),tuple(reversed(with_hit)))
        self.assertIsInstance(part.events[0],HatPosition)
        struck=audio.process(part.events,{},RATE).outputs['out'];self.assertTrue(np.any(struck[4200:4500]))
        ride=CymbalAudio(RideDefinition('ride','Ride'),338)
        original=ride.process((CymbalStrike('r',0,'ride',.5),),{},RATE).outputs['out']
        np.testing.assert_array_equal(original,ride.process((CymbalStrike('r',0,'ride',.5),*events),{},RATE).outputs['out'])
    def test_snare_wires_follow_actual_head_and_are_observed(self):
        definition=resolve_equipment(RockDrumKitDefinition('kit','Kit'),ParameterResolver())
        events=(DrumStrike('s',0,'snare',.7),)
        result=kit_factory().create(definition).process(events,{},RATE*3)
        head=result.internal[SignalRef(('kit','snare','head'),'out')]
        noise=result.internal[SignalRef(('kit','snare','wires'),'noise')]
        combined=result.internal[SignalRef(('kit','snare','wires'),'out')]
        self.assertTrue(np.any(head));self.assertTrue(np.any(noise));np.testing.assert_array_equal(head+noise,combined)
        p=next(p for p in definition.pieces if isinstance(p,SnareDefinition))
        self.assertFalse(np.any(WireAudio(p,338).process(events,{'in':np.zeros(RATE)},RATE).outputs['noise']))
        self.assertIn(SignalRef(('kit','hi-hat','top'),'out'),result.internal)
        self.assertIn(SignalRef(('kit','hi-hat','bottom'),'out'),result.internal)
    def test_pocket_retains_legacy_tuning_audio_and_bow_mapping(self):
        legacy=DrumKitDefinition('kit','Kit');pocket=PocketDrumKitDefinition('kit','Kit')
        self.assertEqual(legacy.voices,pocket.voices)
        notes=tuple(Note(f'n{i}',i*1200,120,v.note.as_int(),.6,v.id) for i,v in enumerate(legacy.voices))
        def render(d):
            song=MusicalSong('Pocket',4800,(MusicalPart('drums',InstrumentFamily.PERCUSSION,notes),))
            studio=EquipmentStudioDefinition('room',(d,MixerDefinition('mix','Master')),(Connection(Endpoint('kit','out'),Endpoint('mix','in')),),Endpoint('mix','out'))
            return EquipmentStudio(studio).session(song,PerformanceBinding((PartAssignment('drums','kit'),))).render()
        a,b=render(legacy),render(pocket);self.assertEqual(a.wav,b.wav)
        self.assertEqual(pocket.bow_events(notes)[-1].zone,StrikeZone.BOW)
    def test_invalid_events_and_polyphony_fail_preflight(self):
        definition=RockDrumKitDefinition('kit','Kit')
        for event in (HatPosition('a',0,'snare',HatState.OPEN),CymbalStrike('a',0,'kick',.5),DrumStrike('a',0,'ride',.5),Choke('a',0,'kick')):
            with self.subTest(event=event),self.assertRaises(ValueError): definition.validate_events((event,))
        limited=replace(definition,piece_definitions=(replace(CrashDefinition('crash','Crash'),polyphony=1),))
        with self.assertRaisesRegex(ValueError,'polyphony'): limited.validate_events((CymbalStrike('a',0,'crash',.5),CymbalStrike('b',1,'crash',.5)))
        hat=replace(RockHiHatDefinition('hat','Hat'),polyphony=1)
        closed=replace(definition,piece_definitions=(hat,))
        closed.validate_events((CymbalStrike('a',0,'hat',.5),CymbalStrike('b',3000,'hat',.5)))
        limited.validate_events((CymbalStrike('a',0,'crash',.5),Choke('stop',100,'crash'),CymbalStrike('b',500,'crash',.5)))
    def test_named_outputs_use_one_kit_level_and_preserve_aggregate_order(self):
        d=resolve_equipment(RockDrumKitDefinition('kit','Kit'),ParameterResolver())
        events=(DrumStrike('k',0,'kick',.7),DrumStrike('s',1000,'snare',.6),CymbalStrike('h',500,'hi-hat',.5))
        audio=kit_factory().create(d).process(events,{},RATE*3)
        expected=np.zeros(RATE*3)
        for p in d.pieces:
            raw=audio.internal[SignalRef(('kit',p.id),'out')]
            expected+=raw
            np.testing.assert_array_equal(audio.outputs[p.id],raw*d.level.as_dsp_float())
        np.testing.assert_array_equal(audio.outputs['out'],expected*d.level.as_dsp_float())
        control=next(c for c in d.parameter_projection.resolved.controls if c.address.id=='level')
        self.assertEqual(len(control.origins),len(d.pieces)+1)
    def test_zero_excitation_decay_is_rejected_at_construction(self):
        for e in EXCITATIONS:
            with self.subTest(zone=e.zone),self.assertRaises(ValueError): replace(e,decay_ratio=0)
