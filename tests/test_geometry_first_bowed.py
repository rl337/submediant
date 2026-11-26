"""Analytic and actual-graph checks for reduced-order geometry-first instruments."""
import json,math,tempfile,unittest
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch
import numpy as np
from pyiv import get_injector
from submediant.geometry_first_bowed import *
from submediant.instrument_description import canonical_json
from submediant.bowed_continuity import ContinuousBowedOptions
from submediant.bowed_physics import definition,scratch_model
from submediant.bowed_performance import BowedNote,BowTechnique,BowStyle,BowedPerformer,BowedInterpretationOptions
from submediant.bowed_amplitude import BowAmplitudeShape
from submediant.phrase_directions import BeatClock
from submediant.performance_model import BendPoint,MusicalSong,MusicalPart,PerformanceBinding
from submediant.component_model import InstrumentFamily
from submediant.audio_component import BlockOptions
from submediant.equipment_model import EquipmentStudioDefinition
from submediant.equipment_studio import EquipmentStudio
from submediant.bowed_dsp import BowedInstrumentFactory
from scripts.bowed_physics_study import StudyConfig
from scripts.bowed_end_to_end_study import ComparisonStudyConfig,optimize,STEPS
from scripts.expanded_bowed_study import render
ROOT=Path(__file__).resolve().parents[1]


def description(family='violin'):
    return GeometryFirstDescription.parse((ROOT/'examples/instruments/geometry-first-bowed'/f'{family}.json').read_text())


class GeometryFirstTests(unittest.TestCase):
    def test_plate_isotropic_oracle_and_scaling(self):
        d=replace(description(),longitudinal_modulus_gpa=10.,transverse_modulus_gpa=5.,poisson_lt=.25)
        # Isotropic E5GPa and G=E/(2*(1+nu)); exact independent closed form.
        d=replace(d,longitudinal_modulus_gpa=5.,shear_modulus_gpa=2.)
        h=d.plate_thickness_mm*.001;rigidity=5e9*h**3/(12*(1-.25**2))
        expected=[math.pi/2*math.sqrt(rigidity/(d.density_kg_m3*h))*((m/(d.body_length_mm*.001))**2+(n/(d.body_width_mm*.001))**2) for m,n in PLATE_MODES]
        np.testing.assert_allclose(plate_frequencies(d),expected,rtol=2e-15)
        np.testing.assert_allclose(plate_frequencies(replace(d,plate_thickness_mm=d.plate_thickness_mm*2)),np.array(expected)*2,rtol=2e-15)
        np.testing.assert_allclose(plate_frequencies(replace(d,body_length_mm=d.body_length_mm*1.1,body_width_mm=d.body_width_mm*1.1)),np.array(expected)/1.1**2,rtol=2e-15)
        np.testing.assert_allclose(plate_frequencies(replace(d,stiffness_correction=2.)),np.array(expected)*math.sqrt(2),rtol=2e-15)

    def test_air_equation_and_independent_parameter_effects(self):
        d=description();v=d.body_length_mm*d.body_width_mm*d.rib_depth_mm*1e-9*d.cavity_shape_factor
        expected=343/(2*math.pi)*math.sqrt(d.opening_area_mm2*1e-6/(v*d.effective_opening_length_mm*.001))
        self.assertEqual(cavity_frequency(d),expected)
        self.assertAlmostEqual(cavity_frequency(replace(d,rib_depth_mm=d.rib_depth_mm*2)),expected/math.sqrt(2))
        self.assertEqual(plate_frequencies(d),plate_frequencies(replace(d,rib_depth_mm=d.rib_depth_mm*2)))
        self.assertEqual(cavity_frequency(d),cavity_frequency(replace(d,stiffness_correction=2.)))
        with self.assertRaises(ValueError):replace(d,longitudinal_modulus_gpa=1.,transverse_modulus_gpa=5.,poisson_lt=.49)

    def test_compilation_independence_serialization_and_source_law(self):
        compiler=GeometryFirstCompiler();d=description()
        with patch('submediant.bowed_physics.scratch_model',side_effect=AssertionError('Borrowed prior')):m=compiler.compile(d)
        self.assertEqual(GeometryFirstBowedModel.parse(canonical_json(m.payload())),m)
        self.assertIsInstance(parse_bowed_candidate(canonical_json(m.payload())),GeometryFirstBowedModel)
        with self.assertRaises(ValueError):BowedPhysicsModel.parse(canonical_json(m.payload()))
        raw=m.payload();raw['unknown']=1
        with self.assertRaises(ValueError):GeometryFirstBowedModel.parse(canonical_json(raw))
        with self.assertRaises(ValueError):replace(m,bow_fraction=.29)
        changed=compiler.compile(replace(d,speaking_length_mm=328.))
        self.assertEqual(m.profile.modes,changed.profile.modes);self.assertNotEqual(m.bow_fraction,changed.bow_fraction)
        ds=definition(m);source=GeometryFirstHarmonicSource(ds,ds.strings[0],ContinuousBowedOptions())
        a=BowedNote('a',0,1000,55,.6,'m',bow=BowTechnique(string='string-1'))
        b=replace(a,pitch=67)
        self.assertFalse(np.array_equal(source.weights(a)[1],source.weights(b)[1]))
        pluck=replace(a,bow=BowTechnique(string='string-1',excitation=Excitation.PIZZICATO))
        other=replace(m,bow_fraction=.1);other_source=GeometryFirstHarmonicSource(definition(other),ds.strings[0],ContinuousBowedOptions())
        np.testing.assert_array_equal(source.weights(pluck)[1],other_source.weights(pluck)[1])

    def test_legacy_dispatch_and_geometry_stage_effects(self):
        old=get_injector(StudyConfig()).inject(BowedInstrumentFactory);new=get_injector(ComparisonStudyConfig()).inject(BowedInstrumentFactory)
        row=dict(source='iowa',family='violin',string='G',pitch=60,dynamic='ff',articulation='arco')
        for family in TUNINGS:
            r=dict(row,family=family,pitch=60 if family!='cello' else 48)
            for model in (scratch_model(family),replace(scratch_model(family),path='extended')):
                np.testing.assert_array_equal(render(old,model,r),render(new,model,r))
        d=description();compiler=GeometryFirstCompiler();a=render(new,compiler.compile(d),row)
        for changed in (replace(d,body_length_mm=360.),replace(d,speaking_length_mm=328.)):
            b=render(new,compiler.compile(changed),row);self.assertGreater(float(np.linalg.norm(a-b)),1e-8)
        np.testing.assert_array_equal(a,render(new,compiler.compile(d),row))

    def test_contact_valid_on_all_strings_and_supported_registers(self):
        for family in TUNINGS:
            d=description(family);m=GeometryFirstCompiler().compile(d);definition_=definition(m)
            for string in definition_.strings:
                source=GeometryFirstHarmonicSource(definition_,string,ContinuousBowedOptions())
                for offset in range(25):
                    note=BowedNote('n',0,1000,string.open_pitch.as_int()+offset,.6,'m',bow=BowTechnique(string=string.id))
                    self.assertTrue(np.isfinite(source.weights(note)[1]).all())
        with self.assertRaises(ValueError):replace(description(),bow_distance_mm=120.)

    def test_full_graph_slurs_bends_crossing_pizzicato_spool_parity(self):
        original=EquipmentStudioDefinition.load(ROOT/'studios/cello-room.equipment.json');binding=PerformanceBinding.load(ROOT/'examples/performance/grain-and-ember.binding.json')
        class Tiny(GeometryFirstBowedConfig):
            def get_block_options(self):return BlockOptions(137)
        for family in TUNINGS:
            m=GeometryFirstCompiler().compile(description(family));d=definition(m,'cello');t=TUNINGS[family]
            notes=(BowedNote('a',0,1200,t[1]+2,.6,'m',bow=BowTechnique(string='string-2',stroke='s',style=BowStyle.SLUR)),
                BowedNote('b',1200,1500,t[1]+5,.6,'m',bends=(BendPoint(0,-.2),BendPoint(1400,0)),bow=BowTechnique(string='string-2',stroke='s',style=BowStyle.SLUR)),
                BowedNote('c',2700,1200,t[2]+1,.6,'m',bow=BowTechnique(string='string-3',stroke='s',style=BowStyle.SLUR)),
                BowedNote('d',4800,1200,t[0]+3,.5,'m',bow=BowTechnique(string='string-1',excitation=Excitation.PIZZICATO)))
            song=MusicalSong('Geometry gesture probe',6000,(MusicalPart('cello',InstrumentFamily.STRING,notes),))
            studio=replace(original,devices=tuple(d if x.id=='cello' else x for x in original.devices))
            expected=EquipmentStudio(studio,GeometryFirstBowedConfig).session(song,binding).render()
            with tempfile.TemporaryDirectory() as tmp:
                with EquipmentStudio(studio,Tiny).session(song,binding).export(Path(tmp)/'p.wav') as result:self.assertEqual(expected.wav,result.wav)

    def test_optimizer_budget_and_nonimproving_baseline(self):
        d=description();calls=[]
        def loss(x):calls.append(x);return 1.
        selected,model,trace=optimize(d,lambda x:x,loss,STEPS)
        self.assertEqual(selected,d);self.assertEqual(len(calls),49);self.assertEqual(len(trace['trace']),48)
        self.assertFalse(any(t['accepted'] for t in trace['trace']))

    def test_training_access_rejects_other_roles_before_reading(self):
        from scripts.bowed_end_to_end_study import train_inventory
        for role,source in [('evaluation','iowa'),('reserved','iowa'),('train','tinysol')]:
            with tempfile.TemporaryDirectory() as tmp:
                with patch('scripts.bowed_end_to_end_study.read',side_effect=AssertionError('Unexpected read')):
                    with self.assertRaises(ValueError):train_inventory(Path(tmp),dict(rows=[dict(optimizer=True,role=role,source=source)]))
                self.assertFalse(list(Path(tmp).iterdir()))
