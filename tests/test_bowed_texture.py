"""Independent contact mechanisms and exact native/cache/partition contracts."""
from dataclasses import replace
import unittest
import numpy as np
from pyiv import Config, get_injector
from submediant.bowed_texture import *
from submediant.bowed_contact import ContactState
from submediant.bowed_physics import scratch_model, definition
from submediant.bowed_continuity import ContinuousBowedOptions
from submediant.bowed_performance import BowedNote, BowTechnique, BowStyle, BowedPerformer, BowedInterpretationOptions
from submediant.bowed_controls import ContactDriveCurve
from submediant.phrase_directions import BeatClock, PerformanceMode
from submediant.audio_component import BlockOptions

class BowedTextureTests(unittest.TestCase):
    def setUp(self):
        self.seed=ContactState.initial(scratch_model('violin'),False,False).compile()
        self.performer=BowedPerformer(BowedInterpretationOptions(performance_mode=PerformanceMode.NON_EXPRESSIVE))
    def source(self,texture):
        m=TextureBowedModel.from_contact(self.seed,texture);d=definition(m)
        ns=(BowedNote('a',0,1200,67,.7,'m',bow=BowTechnique(string='string-2',stroke='s',style=BowStyle.SLUR,contact_curve=ContactDriveCurve.constant(1.5))),
            BowedNote('b',1200,1600,69,.7,'m',bow=BowTechnique(string='string-2',stroke='s',style=BowStyle.SLUR)))
        return TextureContactSource(d,d.strings[1],TextureCarrier()),self.performer.resolve(d,ns,(),BeatClock(120))
    def test_all_laws_basis_and_partitions(self):
        for law in TextureLaw:
            t=ContactTexture(law=law,band_gains=(.3,1.7,2.1),event_contrast=1)
            source,notes=self.source(t);basis=source.render_basis(notes,6000)
            expected=sum(g*b for g,b in zip(t.band_gains,basis))
            np.testing.assert_array_equal(source.process(notes,{},6000).outputs['out'],expected)
            for size in (17,137,3000):
                actual=np.concatenate([b.outputs['out'] for b in source.audio_blocks(notes,{},6000,BlockOptions(size))])
                np.testing.assert_array_equal(actual,expected)
            self.assertFalse(np.any(expected[2800:]))
    def test_zero_contact_pizzicato_and_independent_state(self):
        source,ns=self.source(ContactTexture(band_gains=(0,0,0)))
        self.assertFalse(np.any(source.process(ns,{},6000).outputs['out']))
        for law in TextureLaw:
            source,ns=self.source(ContactTexture(law=law));a=source.process(ns,{},6000).outputs['out']
            np.testing.assert_array_equal(a,source.process(ns,{},6000).outputs['out'])
            d=source.definition;n=BowedNote('p',0,1200,67,.7,'m',bow=BowTechnique(string='string-2',excitation=Excitation.PIZZICATO))
            ns=self.performer.resolve(d,(n,),(),BeatClock(120));self.assertFalse(np.any(source.process(ns,{},6000).outputs['out']))
    def test_schema_bounds_no_parent_mutation(self):
        m=TextureBowedModel.from_contact(self.seed,ContactTexture(law=TextureLaw.MIXTURE))
        self.assertEqual(TextureBowedModel.parse(canonical_json(m.payload())),m)
        self.assertEqual(m.profile,self.seed.profile);self.assertEqual(m.contact(12),self.seed.contact(12))
        raw=m.payload();raw['texture']['unexpected']=1
        with self.assertRaises(ValueError):TextureBowedModel.parse(canonical_json(raw))
        for change in ({'band_gains':(1,2,float('nan'))},{'event_contrast':2},{'impulse_rate_hz':0},{'law':'gaussian'}):
            with self.assertRaises(ValueError):ContactTexture(**change)
    def test_carrier_distributions_and_seed_partition(self):
        arrays={}
        for law in TextureLaw:
            source,ns=self.source(ContactTexture(law=law));state=source.block_state(ns,24000)
            arrays[law]=source.carrier.block(state,source.definition.model.texture,24000)[2]
            state.close()
        def kurtosis(x):return np.mean(x**4)/np.mean(x*x)**2
        self.assertGreater(kurtosis(arrays[TextureLaw.IMPULSES]),kurtosis(arrays[TextureLaw.GAUSSIAN])*2)
        np.testing.assert_allclose(arrays[TextureLaw.MIXTURE],(arrays[TextureLaw.GAUSSIAN]+arrays[TextureLaw.IMPULSES])/np.sqrt(2),atol=2e-14)
    def test_nonreference_pressure_frozen_handoff_and_linked_attack(self):
        from submediant.bowed_performance import PerformanceContour
        texture=ContactTexture(attack_seconds=.004,decay_seconds=.06,event_contrast=1)
        source,ns=self.source(texture)
        ns=tuple(replace(n,bow=replace(n.bow,pressure=.3),contours=(PerformanceContour('rise',1200,1600,0,.3,0,0,0,0),)) for n in ns)
        state=source.block_state(ns,6000)
        try:
            source.process_block(ns,{},AudioBlock(0,1200,6000),state)
            age=1199/24000
            expected=(-np.expm1(-age/.004))**2*(.25+np.exp(-age/.06))*.7*source.definition.bite.as_dsp_float()*2.25
            self.assertAlmostEqual(state.last.gain,expected,places=14)
            np.testing.assert_array_equal(source.outgoing_envelope(ns[0],np.array([1200,1300])),np.ones(2))
            source.process_block(ns,{},AudioBlock(1200,800,6000),state)
            self.assertTrue(ns[1].linked_from)
            # Linked base has no new attack; inspect frozen pressure-free gain.
            expected=(.25+.3*np.exp(-(799/24000)/.06))*.7*source.definition.bite.as_dsp_float()*2.25
            self.assertAlmostEqual(state.last.gain,expected,places=14)
        finally:source.release_block_state(state)
    def test_zero_random_draw_is_finite(self):
        class Zeros:
            def random(self,shape):return np.zeros(shape)
        for law in TextureLaw:
            source,ns=self.source(ContactTexture(law=law));state=source.block_state(ns,100)
            state.rng=Zeros()
            self.assertTrue(np.isfinite(source.carrier.block(state,source.definition.model.texture,100)).all())
            state.close()
