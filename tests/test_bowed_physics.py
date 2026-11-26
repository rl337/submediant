import unittest
from dataclasses import replace
import numpy as np
from pyiv import get_injector
from submediant.bowed_physics import *
from submediant.bowed_dsp import BowedInstrumentFactory,PassiveBowedBody
from submediant.bowed_performance import BowedNote,BowTechnique,BowStyle,BowedPerformer,BowedInterpretationOptions
from submediant.bowed_amplitude import BowAmplitudeShape
from submediant.phrase_directions import BeatClock
from submediant.audio_component import BlockOptions
from scripts.bowed_physics_study import StudyConfig,probe

class BowedPhysicsTests(unittest.TestCase):
    def test_roundtrip_and_independent_family_body(self):
        models=[scratch_model(f) for f in TUNINGS]
        self.assertEqual(len({m.profile.modes for m in models}),3)
        for m in models:self.assertEqual(m,BowedPhysicsModel.parse(canonical_json(m.payload())))
        with self.assertRaises(ValueError):replace(models[0],rolloff=9)
        with self.assertRaises(ValueError):replace(definition(models[0]),strings=definition(models[1]).strings)

    def test_actual_injected_graph_partitions_and_body_tail(self):
        factory=get_injector(StudyConfig()).inject(BowedInstrumentFactory)
        for family in TUNINGS:
            m=scratch_model(family);d=definition(m);pitch=TUNINGS[family][1]+3
            notes=(BowedNote('a',0,1200,pitch,.6,'m',bow=BowTechnique(string='string-2',stroke='s',style=BowStyle.SLUR)),BowedNote('b',1200,1600,pitch+4,.6,'m',bow=BowTechnique(string='string-2',stroke='s',style=BowStyle.SLUR)))
            resolved=BowedPerformer(BowedInterpretationOptions()).resolve(d,notes,(),BeatClock(120))
            def run(size):
                c=factory.create(d)
                pitched=sum(np.concatenate([v.outputs['out'] for v in c.children['strings'].children[string.id].children['harmonic'].audio_blocks(resolved,{},18000,BlockOptions(size))]) for string in d.strings)
                body=c.children['body'].process((),{'in':pitched},18000).outputs['out']
                full=c.process(resolved,{},18000).outputs
                np.testing.assert_allclose(full['pitched'],pitched,rtol=0,atol=2e-14)
                return dict(out=full['out'],pitched=pitched,body=body)
            a=run(2048);b=run(137)
            for p in a:
                np.testing.assert_allclose(a[p],b[p],rtol=0,atol=2e-14)
                np.testing.assert_array_equal(np.rint(a[p]*32767),np.rint(b[p]*32767))
            self.assertTrue(np.any(a['body'][2800:4000]));self.assertLess(float(max(abs(a['out'][-240:]))),1e-6)
            self.assertIn('prescribed-modal-bow',factory.implementation_id if 'prescribed-modal-bow' in factory.implementation_id else factory.harmonics.implementation_id)
            np.testing.assert_array_equal(a['out'],run(2048)['out'])

    def test_body_silence_and_gain_linearity(self):
        m=scratch_model('violin');d=definition(m);x=np.zeros(16000);x[0]=1
        a=PassiveBowedBody(d).process((),{'in':x},len(x)).outputs['out']
        b=PassiveBowedBody(replace(d,body_gain=.2)).process((),{'in':x},len(x)).outputs['out']
        np.testing.assert_array_equal(a*.5,b)
        self.assertFalse(np.any(PassiveBowedBody(d).process((),{'in':x*0},len(x)).outputs['out']))
        self.assertLess(float(max(abs(a[-240:]))),1e-8)

    def test_extended_snapshot_exact_native_audio(self):
        from scripts.check_string_trio import build_session
        from submediant.bowed_continuity import ContinuousHarmonicSourceFactory
        from submediant.bowed_dsp import ContactNoiseFactory,BowedBodyFactory
        base,_=build_session();new=get_injector(StudyConfig()).inject(BowedInstrumentFactory)
        native=BowedInstrumentFactory(ContinuousHarmonicSourceFactory(ContinuousBowedOptions(portamento_frames=288)),ContactNoiseFactory(),BowedBodyFactory())
        for family in TUNINGS:
            d=next(d for d in base.studio.devices if d.id==family)
            m=BowedPhysicsModel(family,'extended',d.profile,body_gain=d.body_gain.as_dsp_float(),color=d.color.as_dsp_float(),bite=d.bite.as_dsp_float())
            target=definition(m,d.id,d.level.as_dsp_float())
            n=BowedNote('a',0,3000,TUNINGS[family][2]+3,.6,'m',bow=BowTechnique(string='string-3'))
            ns=BowedPerformer(BowedInterpretationOptions()).resolve(d,(n,),(),BeatClock(120))
            a=native.create(d).process(ns,{},18000).outputs;b=new.create(target).process(ns,{},18000).outputs
            for key in a:np.testing.assert_array_equal(a[key],b[key])

    def test_spooled_graph_matches_whole_graph(self):
        import tempfile
        from pathlib import Path
        from submediant.equipment_model import EquipmentStudioDefinition
        from submediant.equipment_studio import EquipmentStudio
        from submediant.performance_model import MusicalSong,MusicalPart,PerformanceBinding
        from submediant.component_model import InstrumentFamily
        from submediant.performance_model import BendPoint
        root=Path(__file__).resolve().parents[1]
        original=EquipmentStudioDefinition.load(root/'studios/cello-room.equipment.json')
        binding=PerformanceBinding.load(root/'examples/performance/grain-and-ember.binding.json')
        class Tiny(PhysicsBowedConfig):
            def get_block_options(self):return BlockOptions(137)
        for family in TUNINGS:
            d=definition(scratch_model(family),'cello');studio=replace(original,devices=tuple(d if x.id=='cello' else x for x in original.devices))
            pitch=TUNINGS[family][2]+2
            notes=(BowedNote('a',0,1600,pitch,.6,'m',bow=BowTechnique(string='string-3',stroke='s',style=BowStyle.SLUR)),BowedNote('b',1600,1800,pitch+3,.6,'m',bends=(BendPoint(0,-.2),BendPoint(1600,0)),bow=BowTechnique(string='string-3',stroke='s',style=BowStyle.SLUR)))
            song=MusicalSong('Physics probe',3400,(MusicalPart('cello',InstrumentFamily.STRING,notes),))
            expected=EquipmentStudio(studio,PhysicsBowedConfig).session(song,binding).render()
            with tempfile.TemporaryDirectory() as tmp:
                with EquipmentStudio(studio,Tiny).session(song,binding).export(Path(tmp)/'probe.wav') as result:
                    self.assertEqual(expected.wav,result.wav)

    def test_fitted_parameters_reach_actual_graph(self):
        factory=get_injector(StudyConfig()).inject(BowedInstrumentFactory)
        for family in TUNINGS:
            m=scratch_model(family);baseline=probe(factory,m,67,frames=6000)
            for name,lo,hi in m.bounds:
                changed=replace(m,**{name:min(hi,getattr(m,name)+(hi-lo)*.1)})
                self.assertNotEqual(m.identity,changed.identity)
                self.assertGreater(float(max(abs(probe(factory,changed,67,frames=6000)-baseline))),1e-10,(family,name))

    def test_held_color_curve_and_slur_are_partition_invariant(self):
        from submediant.bowed_controls import SpectralColorCurve,ColorPoint
        d=definition(scratch_model('violin'));curve=SpectralColorCurve((ColorPoint(0,-8),ColorPoint(.4,8),ColorPoint(1,-4)))
        bow=BowTechnique(string='string-2',stroke='shared',style=BowStyle.SLUR,color_curve=curve)
        notes=(BowedNote('a',0,3000,64,.6,'m',bow=bow),BowedNote('b',3000,3000,67,.6,'m',bow=bow))
        resolved=BowedPerformer(BowedInterpretationOptions()).resolve(d,notes,(),BeatClock(120))
        def render(size):
            c=PhysicsHarmonicSource(d,d.strings[1],ContinuousBowedOptions(portamento_frames=288))
            return np.concatenate([v.outputs['out'] for v in c.audio_blocks(resolved,{},6600,BlockOptions(size))])
        a=render(6600);np.testing.assert_array_equal(a,render(127));self.assertTrue(np.isfinite(a).all())
        self.assertLess(abs(a[3000]-a[2999]),.15)
