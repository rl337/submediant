"""Physical units, neutral parity and explicit liquid-model capability checks."""
from dataclasses import asdict, replace
import json
from pathlib import Path
import tempfile
import unittest

import numpy as np
from pyiv import get_injector

from submediant.luthier_vessels import GlassBottle, VesselStudyRenderer, vessel_catalog
from submediant.vessel_liquids import (
    LiquidProperties, LiquidFill, FilledGlassBottle, FilledAirResolver, LiquidMatrixBuilder,
    LiquidMatrixOptions, LiquidMatrixConfig, reference_liquids, viscosity_controls, parse_liquid,
)


class VesselLiquidTests(unittest.TestCase):
    def setUp(self):
        injector=get_injector(LiquidMatrixConfig())
        self.resolver=injector.inject(FilledAirResolver)
        self.renderer=injector.inject(VesselStudyRenderer)
        self.builder=injector.inject(LiquidMatrixBuilder)
        self.bottles=tuple(b for b in vessel_catalog() if isinstance(b,GlassBottle))

    def test_property_units_and_strict_standalone_round_trip(self):
        water=reference_liquids()[0]
        self.assertAlmostEqual(water.dynamic_viscosity_pa_s,.001002)
        self.assertAlmostEqual(water.kinematic_viscosity_m2_s,.001002/998.2)
        self.assertEqual(parse_liquid(asdict(water)),water)
        malformed={**asdict(water),'viscosity_cst':1.}
        with self.assertRaises(ValueError):parse_liquid(malformed)
        for field in ('density_kg_m3','dynamic_viscosity_pa_s','surface_tension_n_m','temperature_c'):
            with self.subTest(field=field),self.assertRaises(ValueError):replace(water,**{field:float('nan')})
        with self.assertRaises(ValueError):replace(water,evidence=())

    def test_zero_fill_is_the_exact_original_air_response(self):
        impulse=np.zeros(24000);impulse[0]=1
        for bottle in self.bottles:
            state=FilledGlassBottle(bottle,LiquidFill(reference_liquids()[0],0))
            self.assertIsNone(state.fill.liquid)
            self.assertIs(self.resolver.resolve(state),bottle.cavity)
            np.testing.assert_array_equal(self.renderer.response((self.resolver.resolve(state).mode(),),impulse),
                                          self.renderer.response((bottle.cavity.mode(),),impulse))

    def test_fill_displaces_actual_volume_and_changes_frequency(self):
        bottle=self.bottles[0];water=reference_liquids()[0]
        state=FilledGlassBottle(bottle,LiquidFill(water,165e-6))
        cavity=self.resolver.resolve(state)
        self.assertAlmostEqual(state.nominal_fill_fraction,.5)
        self.assertAlmostEqual(cavity.air_volume_m3,181e-6)
        self.assertAlmostEqual(state.fill.mass_kg,.164703)
        self.assertAlmostEqual(cavity.frequency_hz/bottle.cavity.frequency_hz,np.sqrt(346/181))
        self.assertEqual(bottle.cavity.air_volume_m3,.000346)

    def test_equal_volume_viscosity_changes_are_currently_acoustically_identical(self):
        bottle=self.bottles[0]
        controls=viscosity_controls((.001,.01,1.,10.))
        states=[self.resolver.resolve(FilledGlassBottle(bottle,LiquidFill(liquid,165e-6))) for liquid in controls]
        self.assertTrue(all(state==states[0] for state in states))
        self.assertEqual(len({liquid.dynamic_viscosity_pa_s for liquid in controls}),4)
        impulse=np.ones(24)/24
        outputs=[self.renderer.response((state.mode(),),impulse) for state in states]
        for output in outputs[1:]:np.testing.assert_array_equal(output,outputs[0])

    def test_default_matrix_and_invalid_fill_states(self):
        rows=self.builder.build(self.bottles,reference_liquids())
        self.assertEqual(len(rows),102)
        self.assertEqual({kind:sum(row.series==kind for row in rows) for kind in
                          ('empty','reference-liquid','viscosity-control')},
                         {'empty':3,'reference-liquid':54,'viscosity-control':45})
        self.assertEqual(len({row.id for row in rows}),102)
        water=reference_liquids()[0];bottle=self.bottles[0]
        for liquid,volume in ((None,.0001),(water,-1),(water,float('inf')),('invalid',0)):
            with self.subTest(volume=volume),self.assertRaises(ValueError):LiquidFill(liquid,volume)
        with self.assertRaises(ValueError):FilledGlassBottle(bottle,LiquidFill(water,.001))
        with self.assertRaises(ValueError):self.resolver.resolve(FilledGlassBottle(bottle,LiquidFill(water,300e-6)))
        with self.assertRaises(ValueError):replace(LiquidMatrixOptions(),fill_fractions=(.5,.5))

    def test_config_controls_grid_and_budget(self):
        class Small(LiquidMatrixConfig):
            def get_matrix_options(self):return LiquidMatrixOptions(fill_fractions=(.5,),control_viscosities_pa_s=(.1,))
        builder=get_injector(Small()).inject(LiquidMatrixBuilder)
        self.assertEqual(len(builder.build(self.bottles,reference_liquids())),24)
        class TooSmall(LiquidMatrixConfig):
            def get_matrix_options(self):return LiquidMatrixOptions(max_conditions=10)
        with self.assertRaises(ValueError):get_injector(TooSmall()).inject(LiquidMatrixBuilder).build(self.bottles,reference_liquids())

    def test_registered_matrix_exports_and_audits_complete_standalone_data(self):
        from scripts import luthier_liquid_matrix as study
        from scripts import luthier_vessel_study as base
        build=base.ROOT/'build';build.mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(prefix='liquid-matrix-tests-',dir=build) as temporary:
            out=Path(temporary)/'matrix'
            study.register(out,seed=42)
            self.assertGreater(study.run(out)['filesVerified'],20)
            matrix=json.loads((out/'matrix.json').read_text())
            report=json.loads((out/'report.json').read_text())
            self.assertEqual((len(matrix['rows']),len(matrix['airGroups'])),(102,12))
            self.assertEqual(report['listeningFiles'],24)
            self.assertIn('liquid-viscous-damping',matrix['capabilities']['pending'])
            definitions=json.loads((out/'definitions.json').read_text())
            restored=[study.restore(raw) for raw in definitions['conditions']]
            self.assertEqual(len(restored),102)
            # One fill group contains several liquid identities but just one
            # acoustic state, explicitly represented by the shared preview.
            group=[row for row in matrix['rows'] if row['previewGroup']=='air-02']
            self.assertEqual(len(group),11)
            self.assertEqual(len({row['airFrequencyHz'] for row in group}),1)
            self.assertEqual(len({row['acousticIdentity'] for row in group}),1)
            self.assertGreater(base.audit(out)['filesVerified'],20)
            with self.assertRaises(ValueError):study.register(out)
            csv=out/'matrix.csv';csv.write_text(csv.read_text()+'changed')
            with self.assertRaises(ValueError):base.audit(out)


if __name__=='__main__':unittest.main()
