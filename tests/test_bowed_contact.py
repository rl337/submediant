"""Independent contact-position/width laws with matched coefficients."""
import unittest
from dataclasses import replace
from itertools import product
import numpy as np
from pyiv import get_injector
from submediant.bowed_contact import *
from submediant.bowed_ablation import BowedAblationModel,SourceLaw
from submediant.bowed_physics import scratch_model,definition,PhysicsHarmonicSource,TUNINGS
from submediant.geometry_first_bowed import GeometryFirstHarmonicSource
from submediant.bowed_continuity import ContinuousBowedOptions
from submediant.bowed_performance import BowedNote,BowTechnique,Excitation
from submediant.instrument_description import canonical_json
from scripts.bowed_end_to_end_study import optimize
from scripts.bowed_contact_study import STEPS,ContactStudyConfig

class BowedContactTests(unittest.TestCase):
    def test_analytic_mixed_laws_oracles_and_pizzicato(self):
        base=scratch_model('violin');common=None
        for position,width in product((False,True),repeat=2):
            model=ContactState.initial(base,position,width).compile();d=definition(model);string=d.strings[0]
            source=BowedContactSource(d,string,ContinuousBowedOptions())
            for offset in (0,7,12,24):
                note=BowedNote('n',0,1000,55+offset,.6,'m',bow=BowTechnique(string=string.id));h,w=source.weights(note);r=2**(offset/12)
                beta=.08*(r if position else 1);foot=.01*(r if width else 1)
                expected=np.sin(np.pi*h*beta)*np.sinc(h*foot)/h*np.exp(-.0005*h*h);expected/=np.linalg.norm(expected)
                np.testing.assert_array_equal(w,expected)
                if position==width:
                    oracle=GeometryFirstHarmonicSource if position else PhysicsHarmonicSource
                    np.testing.assert_array_equal(w,oracle(d,string,ContinuousBowedOptions()).weights(note)[1])
                pluck=replace(note,bow=replace(note.bow,excitation=Excitation.PIZZICATO));pw=source.weights(pluck)[1]
                if common is None:common=pw
                np.testing.assert_array_equal(pw,common)
    def test_common_bounds_body_immutability_and_all_corners(self):
        base=replace(scratch_model('cello'),body_scale=.86,body_gain=.68)
        bounds=None
        for position,width in product((False,True),repeat=2):
            state=ContactState.initial(base,position,width)
            if bounds is None:bounds=state.bounds
            self.assertEqual(state.bounds,bounds)
            for values in product(*[(lo,hi) for name,lo,hi in bounds]):
                candidate=replace(state,**{name:v for (name,lo,hi),v in zip(bounds,values)});model=candidate.compile()
                self.assertEqual(model.resolved_profile,base.resolved_profile);self.assertEqual(model.body_gain,base.body_gain)
                for offset in range(25):model.contact(offset)
        calls=[]
        _,_,trace=optimize(state,lambda x:x,lambda x:calls.append(x) or 1.,STEPS)
        self.assertEqual(len(calls),49);self.assertEqual(len(trace['trace']),48)
    def test_strict_schema_and_invalid_switches(self):
        model=ContactState.initial(scratch_model('violin'),False,True).compile()
        self.assertEqual(parse_contact_candidate(canonical_json(model.payload())),model)
        for value in (0,1,'true',None):
            with self.assertRaises(ValueError):replace(model,scale_position=value)
        raw=model.payload();raw['unknown']=True
        with self.assertRaises(ValueError):BowedContactModel.parse(canonical_json(raw))
        with self.assertRaises(ValueError):replace(model,bow_fraction=.04,contact_width=.02)
        with self.assertRaises(ValueError):_=model.bounds
    def test_actual_factory_override(self):
        from submediant.bowed_dsp import HarmonicSourceFactory
        class Sentinel(BowedContactFactory):pass
        class Config(ContactStudyConfig):
            def get_contact_factory_class(self):return Sentinel
        self.assertIsInstance(get_injector(Config()).inject(HarmonicSourceFactory),Sentinel)
