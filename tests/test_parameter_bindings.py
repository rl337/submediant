"""Ownership changes retain one actual ranged value through published aliases."""
import unittest
from submediant.parameter_bindings import *
from submediant.equipment_parameters import GAIN
from submediant.component_model import NumericControlKind

class ParameterBindingTests(unittest.TestCase):
    def leaf(self,id='child'):
        return ParameterNode(id,(ParameterSlot('gain','Gain',GAIN.from_dsp(1)),))
    def test_unbound_hidden_and_exposed(self):
        for exposure in (None,ParameterExposure('volume','Volume')):
            tree=ParameterNode('parent',children=(self.leaf(),),bindings=(ParameterBinding(ParameterTarget('child','gain'),GAIN.from_dsp(.5),exposure),))
            result=ParameterResolver().resolve(tree)
            self.assertEqual(next(iter(result.values.values())).as_dsp_float(),.5)
            self.assertEqual(len(result.controls),int(exposure is not None))
            if exposure: self.assertEqual(result.controls[0].address,ParameterAddress(('parent',),'volume'))
        self.assertEqual(len(ParameterResolver().resolve(self.leaf()).controls),1)
    def test_two_layer_override_and_hidden_alias_cannot_be_bypassed(self):
        middle=ParameterNode('middle',children=(self.leaf(),),bindings=(ParameterBinding(ParameterTarget('child','gain'),GAIN.from_dsp(.5),ParameterExposure('volume','Volume')),))
        top=ParameterNode('top',children=(middle,),bindings=(ParameterBinding(ParameterTarget('middle','volume'),GAIN.from_dsp(.25),ParameterExposure('master','Master')),))
        result=ParameterResolver().resolve(top)
        self.assertEqual(len(result.controls),1);self.assertEqual(result.controls[0].value.as_dsp_float(),.25)
        self.assertEqual(result.manifest[-1].previous_owners,(('top','middle'),))
        with self.assertRaisesRegex(ValueError,'direct child'):
            ParameterResolver().resolve(ParameterNode('top',children=(middle,),bindings=(ParameterBinding(ParameterTarget('middle','gain'),GAIN.from_dsp(.2)),)))
    def test_fanout_equal_spec_and_conflicting_ownership(self):
        group=ParameterNode('group',children=(self.leaf('a'),self.leaf('b')),published=(ForwardedParameter('both',(ParameterTarget('a','gain'),ParameterTarget('b','gain'))),))
        root=ParameterNode('root',children=(group,),bindings=(ParameterBinding(ParameterTarget('group','both'),GAIN.from_dsp(.2),ParameterExposure('gain','Gain')),))
        result=ParameterResolver().resolve(root)
        self.assertEqual(len(result.controls),1);self.assertEqual(len(result.controls[0].origins),2)
        self.assertTrue(all(v.as_dsp_float()==.2 for v in result.values.values()))
        duplicate=ParameterNode('root',children=(self.leaf(),),bindings=(ParameterBinding(ParameterTarget('child','gain'),GAIN.from_dsp(.2)),ParameterBinding(ParameterTarget('child','gain'),GAIN.from_dsp(.3))))
        with self.assertRaises(ValueError): ParameterResolver().resolve(duplicate)
    def test_published_fanout_cannot_be_partially_assigned(self):
        group=ParameterNode('group',children=(self.leaf('a'),self.leaf('b')),published=(
            ForwardedParameter('both',(ParameterTarget('a','gain'),ParameterTarget('b','gain'))),
            ForwardedParameter('one',(ParameterTarget('a','gain'),))))
        root=ParameterNode('root',children=(group,),bindings=(ParameterBinding(ParameterTarget('group','one'),GAIN.from_dsp(.5)),))
        with self.assertRaisesRegex(ValueError,'fan-out'): ParameterResolver().resolve(root)
