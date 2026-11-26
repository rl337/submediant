import json
import unittest
import tempfile
from pathlib import Path
from unittest.mock import patch
from dataclasses import replace
import numpy as np
from scipy import linalg, signal
from pyiv import get_injector
from submediant.component_model import identity
from submediant.bowed_contact import ContactState
from submediant.bowed_physics import scratch_model, definition
from submediant.bowed_dsp import BowedInstrumentFactory
from submediant.bowed_performance import BowedNote, BowTechnique, BowedPerformer, BowedInterpretationOptions
from submediant.phrase_directions import PerformanceMode, BeatClock
from submediant.audio_component import BlockOptions
from submediant.luthier_body_response import BodyResponseOptions, ReducedBowedBody
from submediant.luthier_geometry_body import (
    PlateGeometry, ApertureGeometry, CoupledBodyGeometry, GeometryBodyCompiler,
    CompiledGeometryBody, GeometryBodyOptions, GeometryBowedBody, GeometryBodyFactory,
)


class GeometryBodyTests(unittest.TestCase):
    def setUp(self):
        self.compiler = GeometryBodyCompiler()
        self.geometry = CoupledBodyGeometry()
        self.model = replace(ContactState.initial(scratch_model('violin'), False, False).compile(), bite=0)
        self.definition = definition(self.model)

    def test_aperture_analytic_limits_and_scaling(self):
        circle = ApertureGeometry(1, .02, .02, 0)
        self.assertAlmostEqual(circle.conductance(), .02)
        for opening in (circle, ApertureGeometry()):
            with self.subTest(opening=opening):
                self.assertLess(replace(opening, wall_m=.004).conductance(), replace(opening, wall_m=0).conductance())
                smaller = replace(opening, length_m=opening.length_m/2, width_m=opening.width_m/2, wall_m=opening.wall_m/2)
                self.assertAlmostEqual(smaller.conductance(), opening.conductance()/2)
        holes = ApertureGeometry()
        equal = holes.equal_area_circle()
        self.assertAlmostEqual(equal.length_m*equal.width_m, holes.count*holes.length_m*holes.width_m)
        self.assertGreater(holes.conductance(), equal.conductance())

    def test_plate_scaling_and_cavity_rigid_limit(self):
        p = replace(PlateGeometry(), arch_height_m=0)
        m, k = p.modal(.355, .155, 1, 1)
        m2, k2 = replace(p, thickness_m=p.thickness_m*2).modal(.355, .155, 1, 1)
        self.assertAlmostEqual(m2/m, 2); self.assertAlmostEqual(k2/k, 8)
        masses, stiffness, force, volume, evidence = self.geometry.mechanical()
        self.assertTrue(np.all(masses > 0))
        normalized = stiffness/np.sqrt(np.outer(masses, masses))
        self.assertTrue(np.all(linalg.eigvalsh(normalized) > 0))
        self.assertEqual(force[0], 0); self.assertNotEqual(force[1], 0)
        # Immobile plates leave only aperture mass and cavity stiffness.
        stiff = stiffness.copy(); stiff[:3, :3] += np.eye(3)*1e12
        f = np.sqrt(linalg.eigvalsh(stiff/np.sqrt(np.outer(masses, masses)))[0])/(2*np.pi)
        self.assertAlmostEqual(f/evidence['rigidWallAirHz'], 1, places=6)
        deeper = replace(self.geometry, rib_depth_m=.045).mechanical()[-1]
        self.assertAlmostEqual(deeper['rigidWallAirHz']/evidence['rigidWallAirHz'], np.sqrt(evidence['cavityVolumeM3']/deeper['cavityVolumeM3']))

    def test_bridge_rocking_requires_asymmetry_to_radiate_monopole(self):
        f = np.linspace(10, 1000, 800)
        normal, _ = self.compiler.compile(self.geometry)
        for geometry in (replace(self.geometry, post_stiffness_n_m=0), replace(self.geometry, post_width_offset_m=0)):
            compiled, _ = self.compiler.compile(geometry)
            self.assertLess(abs(compiled.transfer(f)).max(), 1e-10)
        self.assertGreater(abs(normal.transfer(f)).max(), .001)
        weak, _ = self.compiler.compile(replace(self.geometry, post_stiffness_n_m=.001))
        self.assertLess(abs(weak.transfer(f)).max(), abs(normal.transfer(f)).max())

    def test_continuous_digital_agreement_decay_and_serialization(self):
        f = np.r_[0., np.geomspace(1, 5000, 600)]
        for air in (False, True):
            g = replace(self.geometry, air_coupled=air)
            c, e = self.compiler.compile(g)
            m, k, b, a, _ = g.mechanical()
            inv = 1/np.sqrt(m); km = k*np.outer(inv, inv)
            values, vectors = linalg.eigh(km)
            damping = vectors @ np.diag(2*g.damping_ratio*np.sqrt(values)) @ vectors.T
            expected = []
            for hz in f:
                s = 2j*24000*np.tan(np.pi*hz/24000)
                expected.append(1.2/(4*np.pi)*s*s*(a*inv) @ linalg.solve(s*s*np.eye(len(m))+s*damping+km, b*inv))
            np.testing.assert_allclose(c.transfer(f), expected, atol=2e-11, rtol=1e-9)
            impulse = np.zeros(96000); impulse[0] = 1
            y = sum(signal.lfilter(row[:3], row[3:], impulse) for row in c.filters)
            self.assertTrue(np.isfinite(y).all()); self.assertLess(abs(y[-240:]).max(), 1e-12)
            # Mechanical damping is positive definite in mass-normalized coordinates.
            self.assertTrue(np.all(linalg.eigvalsh(damping) > 0))
            self.assertEqual(CompiledGeometryBody.parse(json.loads(json.dumps(c.payload()))), c)
            self.assertEqual(CoupledBodyGeometry.parse(json.loads(json.dumps(g.payload()))), g)
            self.assertEqual(c.geometry_id, identity(g))

    def test_native_cache_neutral_and_partition_parity(self):
        from scripts.luthier_geometry_study import config, cached
        compiled, _ = self.compiler.compile(self.geometry)
        opts = GeometryBodyOptions(BodyResponseOptions(), compiled, 12., .5)
        performer = BowedPerformer(BowedInterpretationOptions(performance_mode=PerformanceMode.NON_EXPRESSIVE))
        notes = performer.resolve(self.definition, (BowedNote('n', 0, 12000, 67, .7, 'm', bow=BowTechnique(string='string-2')),), (), BeatClock(120))
        factory = get_injector(config(opts)()).inject(BowedInstrumentFactory)
        instrument = factory.create(self.definition)
        whole = instrument.process(notes, {}, 36000).outputs
        from scripts.urmp_phrase_study import studio_replay
        runtime = config(opts, True)
        class Tiny(runtime):
            def get_block_options(self): return BlockOptions(137)
        authored = (BowedNote('n', 0, 12000, 67, .7, 'm', bow=BowTechnique(string='string-2')),)
        with tempfile.TemporaryDirectory() as folder:
            blocked = studio_replay(self.definition, authored, 36000, Tiny, Path(folder))
        np.testing.assert_array_equal(whole['out'], blocked)
        np.testing.assert_array_equal(whole['bite'], np.zeros(36000))
        neutral = get_injector(config(replace(opts, mix=0))()).inject(BowedInstrumentFactory).create(self.definition).process(notes, {}, 36000).outputs
        drive = neutral['pitched']*self.definition.level.as_dsp_float()
        expected = cached(neutral['out'], drive, opts)
        np.testing.assert_allclose(whole['out'], expected, rtol=0, atol=2e-14)
        x = np.random.default_rng(4).normal(0, .1, 5000)
        old = ReducedBowedBody(self.definition, opts.base).process((), {'in': x}, len(x)).outputs['out']
        actual = GeometryBowedBody(self.definition, replace(opts, mix=0)).process((), {'in': x}, len(x)).outputs['out']
        np.testing.assert_array_equal(old, actual)
        self.assertEqual(GeometryBodyOptions.parse(json.loads(json.dumps(opts.payload()))), opts)
        self.assertNotEqual(GeometryBodyFactory(opts).implementation_id, GeometryBodyFactory(replace(opts, mix=.25)).implementation_id)

    def test_invalid_inputs(self):
        for cls, fields in ((PlateGeometry, {'arch_restraint': float('nan')}), (PlateGeometry, {'thickness_m': 0}),
                            (ApertureGeometry, {'count': True}), (ApertureGeometry, {'width_m': .09}),
                            (CoupledBodyGeometry, {'air_coupled': 1}), (CoupledBodyGeometry, {'damping_ratio': 0})):
            with self.subTest(cls=cls, fields=fields), self.assertRaises(ValueError): cls(**fields)
        bad = self.geometry.payload(); bad['unknown'] = 1
        with self.assertRaises(ValueError): CoupledBodyGeometry.parse(bad)
        with self.assertRaises(ValueError): CompiledGeometryBody(((1., 0., 0., 1., -2., 1.),)*3, 'a'*64)
        with self.assertRaises(ValueError): GeometryBodyOptions(mix=.5)

    def test_every_registered_geometry_has_physical_and_digital_invariants(self):
        from scripts.luthier_geometry_study import grid
        geometries = grid()
        self.assertEqual(len(geometries), 81)
        for g in geometries:
            with self.subTest(geometry=g):
                compiled, evidence = self.compiler.compile(g)
                m, k, b, a, _ = g.mechanical()
                self.assertTrue(np.isfinite(m).all() and np.all(m > 0))
                self.assertGreater(evidence['cavityVolumeM3'], 0)
                self.assertGreater(evidence['apertureConductanceM'], 0)
                self.assertGreater(evidence['mechanicalMinimumEigenvalue'], 0)
                self.assertAlmostEqual(sum(evidence['pressureResidues']), 0, places=12)
                self.assertLess(abs(compiled.transfer([0])[0]), 1e-12)
                self.assertTrue(all(t > 0 for t in evidence['assembledAmplitudeT60']))
                inv = 1/np.sqrt(m); km = k*np.outer(inv, inv)
                values, vectors = linalg.eigh(km)
                damping = vectors @ np.diag(2*g.damping_ratio*np.sqrt(values)) @ vectors.T
                f = np.r_[evidence['assembledHz'], 650., 700., 750.]
                expected = []
                for hz in f:
                    s = 2j*24000*np.tan(np.pi*hz/24000)
                    expected.append(1.2/(4*np.pi)*s*s*(a*inv) @ linalg.solve(s*s*np.eye(len(m))+s*damping+km, b*inv))
                np.testing.assert_allclose(compiled.transfer(f), expected, atol=2e-11, rtol=1e-9)

    def test_json_compile_and_probe_do_not_need_corpus_or_recompile(self):
        from scripts.luthier_geometry_study import compile_description, probe, config
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder); description = root/'description.json'
            description.write_text(json.dumps(self.geometry.payload()))
            compile_description(description, root/'compiled')
            compiled = CompiledGeometryBody.parse(json.loads((root/'compiled/compiled.json').read_text()))
            opts = GeometryBodyOptions(compiled=compiled, mix=.5)
            candidate = root/'candidate.json'
            factory = get_injector(config(opts)()).inject(BowedInstrumentFactory)
            candidate.write_text(json.dumps(dict(format='submediant.experimental-geometry-body', version=1,
                model=self.model.payload(), options=opts.payload(), factoryIdentity=factory.implementation_id)))
            with patch.object(GeometryBodyCompiler, 'compile', side_effect=AssertionError('Runtime must not compile physics')):
                probe(candidate, root/'probe')
            proof = json.loads((root/'probe/proof.json').read_text())
            self.assertTrue(proof['block137Exact']); self.assertFalse(proof['physicalCompilation'])
            with self.assertRaises(ValueError): compile_description(description, root/'compiled')


if __name__ == '__main__': unittest.main()
