"""Exact, bounded component values with explicit decimal capacity and units."""
import unittest
from submediant.ranged_values import RangedInteger,RangedFixedFloat,IntegerRange,FixedRange


class RangedValueTests(unittest.TestCase):
    def test_integer_bounds_capacity_and_no_implicit_numeric_coercion(self):
        value=RangedInteger(64,0,127,3)
        self.assertEqual(value.text,'64');self.assertEqual(value.as_int(),64)
        for raw in (True,1.2,128,-1):
            with self.subTest(raw=raw),self.assertRaises(ValueError): RangedInteger(raw,0,127,3)
        with self.assertRaises(ValueError): IntegerRange(0,1000,3)
        with self.assertRaises(TypeError): value+1

    def test_exact_fixed_precision_and_digit_rule(self):
        self.assertEqual(RangedFixedFloat('.035',0,.3,3,3).text,'.035')
        self.assertEqual(RangedFixedFloat(10,0,10,1,3).text,'10.0')
        for raw in (.0351,True,float('nan'),.301):
            with self.subTest(raw=raw),self.assertRaises(ValueError): RangedFixedFloat(raw,0,.3,3,3)
        with self.assertRaises(ValueError): FixedRange(0,99,2,3)
        self.assertEqual(RangedFixedFloat(-.05,-1,1,2,3).text,'-.05')

    def test_exact_display_units_and_explicit_view_quantization(self):
        spec=FixedRange(1,11,1,3,'kHz',1000)
        value=spec.from_dsp(4800)
        self.assertEqual(value.text,'4.8');self.assertEqual(value.as_dsp_float(),4800)
        with self.assertRaises(ValueError): spec.from_dsp(4801)
        spec=FixedRange(0,1,2,3)
        with self.assertRaises(ValueError): spec.bind('.123')
        self.assertEqual(spec.quantized('.125').text,'.12')
        self.assertEqual(spec.quantized('.135').text,'.14')

    def test_integer_ingress_cannot_round_a_long_decimal(self):
        with self.assertRaises(ValueError): IntegerRange(0,100).from_dsp('1.0000000000000000000000000000000000001')

    def test_nested_equipment_values_are_strictly_ranged(self):
        from submediant.equipment_model import Connection,Endpoint,CabinetDefinition,DrumVoice,Reflection
        for constructor in (lambda:Connection(Endpoint('a','out'),Endpoint('b','in'),True),
            lambda:CabinetDefinition('c','Cabinet',taps=(.123,)),
            lambda:Reflection(1,.123),lambda:DrumVoice('d',True,60,100,.5)):
            with self.subTest(constructor=constructor),self.assertRaises(ValueError): constructor()

    def test_json_loader_preserves_authored_decimal_precision_before_validation(self):
        import json,tempfile
        from pathlib import Path
        from submediant.equipment_model import EquipmentStudioDefinition
        from test_equipment_performance import ROOT
        data=json.loads((ROOT/'studios/cedar-room.equipment.json').read_text())
        data['devices'][0]['level']='EXACT_LITERAL'
        source=json.dumps(data).replace('"EXACT_LITERAL"','0.100000000000000000000000000001')
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/'studio.json';path.write_text(source)
            with self.assertRaisesRegex(ValueError,'precision'): EquipmentStudioDefinition.load(path)
            path.write_text(source.replace('0.100000000000000000000000000001','0.100'))
            loaded=EquipmentStudioDefinition.load(path)
            self.assertEqual(loaded.devices[0].level.text,'.100')
