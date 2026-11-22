"""Behavior of the experimental, non-executable physical description boundary."""
import copy
import json
import unittest

from submediant.instrument_description import InstrumentDescription, PhysicalValue


def quantity(value=None, unit='mm'):
    return dict(value=value, unit=unit, provenance='unknown' if value is None else 'inferred',
                source=None if value is None else 'synthetic test geometry', uncertainty=None)


def description():
    return dict(idlVersion='0.1-experimental', instrumentId='xylophone-study',
                family='tuned-bar-percussion', bars=[dict(id='bar-C5', pitch=72,
                    length=quantity(), width=quantity(), thickness=quantity(),
                    density=quantity(unit='kg/m3'), elasticModulus=quantity(unit='GPa'))],
                mallets=['hard', 'soft'], relations=[dict(kind='struck', source='hard', target='bar-C5'),
                                                   dict(kind='struck', source='soft', target='bar-C5')])


class InstrumentDescriptionTests(unittest.TestCase):
    def test_unknowns_survive_canonical_roundtrip(self):
        spec=InstrumentDescription.parse(json.dumps(description()))
        self.assertIsNone(spec.bars[0].length.value)
        self.assertEqual(spec, InstrumentDescription.parse(spec.to_json()))
        self.assertEqual(spec.to_json(), InstrumentDescription.parse(spec.to_json()).to_json())

    def test_unit_equivalence_and_uncertainty_conversion(self):
        a=PhysicalValue.from_dict(dict(quantity(100), uncertainty=[90,110]), 'length')
        b=PhysicalValue.from_dict(dict(quantity(.1,'m'), uncertainty=[.09,.11]), 'length')
        self.assertAlmostEqual(a.si, b.si)
        self.assertEqual(a.si_uncertainty, b.si_uncertainty)

    def test_invalid_descriptions(self):
        cases=[('unit',lambda d:d['bars'][0]['length'].update(unit='inch')),
               ('boolean',lambda d:d['bars'][0]['length'].update(value=True,provenance='inferred',source='test')),
               ('unknown-value',lambda d:d['bars'][0]['length'].update(value=10)),
               ('negative',lambda d:d['bars'][0]['length'].update(value=-1,provenance='measured',source='test')),
               ('source',lambda d:d['bars'][0]['length'].update(value=10,provenance='measured')),
               ('uncertainty',lambda d:d['bars'][0]['length'].update(uncertainty=[1,2])),
               ('unknown-key',lambda d:d['bars'][0].update(python='danger')),
               ('unsupported-supports',lambda d:d['bars'][0].update(supports=[.224,.776])),
               ('relationship',lambda d:d['relations'][0].update(target='missing')),
               ('unsupported-relation',lambda d:d['relations'][0].update(kind='coupled')),
               ('duplicate-bar',lambda d:d['bars'].append(copy.deepcopy(d['bars'][0])))]
        for label,mutate in cases:
            with self.subTest(label=label):
                data=description();mutate(data)
                with self.assertRaises(ValueError): InstrumentDescription.parse(json.dumps(data))
        for payload in ('{"idlVersion":1,"idlVersion":2}', '{"x":NaN}', '[]', '"__import__(os)"'):
            with self.subTest(payload=payload), self.assertRaises(ValueError): InstrumentDescription.parse(payload)

    def test_impossible_supplied_geometry_is_not_an_unknown(self):
        raw=description()
        raw['bars'][0].update(length=quantity(100),width=quantity(200))
        with self.assertRaisesRegex(ValueError,'smaller than bar length'):
            InstrumentDescription.parse(json.dumps(raw))


if __name__=='__main__': unittest.main()
