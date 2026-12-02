"""Only known data variants, never executable class names, cross the bundle boundary."""
import json
import unittest
from submediant.observation_codec import inputs_dict,inputs_from,bounded_json
from submediant.observation_plan_model import ObservationPlanInputs
from test_observation_planning import CASES
from support.observation_plan_cases import case_input


class ObservationCodecTests(unittest.TestCase):
    def test_closed_roundtrip_and_invalid_documents(self):
        for case in CASES:
            with self.subTest(case=case['id']):
                value=ObservationPlanInputs(*case_input(case));doc=inputs_dict(value)
                self.assertEqual(inputs_from(bounded_json(json.dumps(doc))),value)
        for mutate in (lambda d:d.update(version=2),lambda d:d.update(factory='os.system'),lambda d:d['baseline'][0]['data'].update(kind='python-class')):
            doc=inputs_dict(value);mutate(doc)
            with self.assertRaises(ValueError):inputs_from(doc)
        for text in ('NaN','['*200+'0'+']'*200):
            with self.assertRaises(ValueError):bounded_json(text,max_depth=32)
