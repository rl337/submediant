"""Freeze v3 operation behavior before moving DSP execution to typed nodes."""
import copy
import unittest
import numpy as np
from submediant.wiggle_vm import render_recipe


def oscillator():
    return dict(id='source',op='sawtooth',params=dict(durationMs=2,amplitudeMilli=1000,
                frequencyMilliHz=6000000,phase=0),inputs={})


class TypedRecipeExecutionTests(unittest.TestCase):
    def test_v3_splitter_and_tune_have_independent_integer_expectations(self):
        cases=[
            ('tune',[oscillator(),dict(id='shift',op='tune',params=dict(durationMs=1,semitones=12),inputs={'in':'source'})],
             'shift',np.tile([-32768,0],12)),
            ('splitter',[oscillator(),dict(id='split',op='split3',params={},inputs={'in':'source'}),
               *[dict(id=f'g{i}',op='gain',params={'gainMilli':1000},inputs={'in':'split'}) for i in range(3)],
               dict(id='sum',op='mix',params={'weights':{'a':1000,'b':1000,'c':1000}},inputs={'a':'g0','b':'g1','c':'g2'})],
             'sum',np.tile([-32768,-32768,0,32767],12)),
        ]
        for name,nodes,output,expected in cases:
            graph=dict(version=1,engine='wiggle-vm-v3',kind='sound',nodes=nodes,output=output)
            with self.subTest(case=name):
                np.testing.assert_array_equal(render_recipe(graph),expected)
                older=copy.deepcopy(graph);older['engine']='wiggle-vm-v2'
                with self.assertRaisesRegex(ValueError,'newer engine'):
                    render_recipe(older)
