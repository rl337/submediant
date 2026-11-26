import unittest
from dataclasses import replace
import numpy as np
from scipy import special, sparse
from submediant.luthier_fholes import (
    FHoleShape, ApertureSolveOptions, ApertureSolver, CutPlateOptions,
    CutPlateSolver, element_matrices, analytic_frequencies,
    PlateSystem,
)


class FHoleTests(unittest.TestCase):
    def test_element_rigid_patch_positive_energy_and_no_hourglass(self):
        o = CutPlateOptions(); hx = .012; hy = .009
        k, m = element_matrices(o, hx, hy)
        points = np.array([[0, 0], [hx, 0], [hx, hy], [0, hy]])
        for ax, ay, c in ((0, 0, 1), (1, 0, 0), (0, 1, 0), (2, -3, .2)):
            q = np.column_stack((c+ax*points[:, 0]+ay*points[:, 1], np.full(4, ax), np.full(4, ay))).ravel()
            self.assertLess(np.linalg.norm(k@q)/(np.linalg.norm(k)*np.linalg.norm(q)), 1e-14)
        eigenvalues = np.linalg.eigvalsh(k)
        self.assertGreater(eigenvalues.min(), -eigenvalues[-1]*1e-12)
        self.assertEqual(np.sum(abs(eigenvalues) < eigenvalues[-1]*1e-10), 3)
        self.assertGreater(np.linalg.eigvalsh(m)[0], 0)
        np.testing.assert_allclose(k, k.T, atol=1e-8)

    def test_aperture_analytic_circle_ellipse_and_scaling(self):
        solver = ApertureSolver(ApertureSolveOptions(wall_m=0))
        for a, b in ((.01, .01), (.02, .005)):
            errors = []
            for step in (.001, .0005):
                x = (np.arange(-int(np.ceil(a/step)), int(np.ceil(a/step)))+.5)*step
                y = (np.arange(-int(np.ceil(b/step)), int(np.ceil(b/step)))+.5)*step
                xx, yy = np.meshgrid(x, y, indexing='ij'); mask = (xx/a)**2+(yy/b)**2 <= 1
                points = np.column_stack((xx[mask], yy[mask])); report, _ = solver.solve(points, step)
                exact = np.pi*a/special.ellipk(1-(b/a)**2)
                errors.append(abs(report['thinConductivityM']/exact-1))
                self.assertLess(report['relativeResidual'], 1e-10)
            self.assertLess(errors[-1], .04)
            self.assertLess(errors[-1], errors[0]+.005)
        small, _ = solver.solve(points*.5, step*.5)
        self.assertAlmostEqual(small['thinConductivityM']/report['thinConductivityM'], .5)
        wall, _ = ApertureSolver(ApertureSolveOptions(wall_m=.003)).solve(points, step)
        self.assertLess(wall['finiteWallConductivityM'], report['thinConductivityM'])

    def test_hole_pair_interaction_and_connectivity(self):
        shape = FHoleShape(); solver = ApertureSolver(ApertureSolveOptions())
        area = shape.area_reference()
        one, _, _ = solver.contour(shape, 'f', .001, area, single=True)
        pair, _, _ = solver.contour(shape, 'f', .001, area)
        far, _, _ = solver.contour(replace(shape, separation_m=.08), 'f', .001, area)
        self.assertLess(pair['thinConductivityM'], 2*one['thinConductivityM'])
        self.assertGreater(far['thinConductivityM'], pair['thinConductivityM'])
        self.assertGreater(pair['minimumFlux'], 0)

    def test_plate_analytic_frequency_thin_limit_and_compliance(self):
        shape = FHoleShape()
        for thickness in (.0028, .0005):
            options = replace(CutPlateOptions(), thickness_m=thickness)
            solver = CutPlateSolver(options)
            values = []
            for step in (.005, .0025):
                system = solver.assemble(shape, 'uncut', step, None)
                report, _ = solver.analyze(system, 12)
                values.append(report['staticRockingComplianceM_N'])
                error = abs(np.array(report['modesHz'][:4])/analytic_frequencies(options, 4)-1)
                self.assertLess(error.max(), .05)
                self.assertLess(report['reciprocalRelativeError'], 1e-8)
                self.assertGreaterEqual(report['minimumMobilityReal'], 0)
            self.assertLess(abs(values[-1]/values[0]-1), .1)

    def test_fixed_contact_patches_cut_changes_and_bounds(self):
        shape = FHoleShape(); area = shape.area_reference(); solver = CutPlateSolver(CutPlateOptions())
        values = {}
        for kind in ('uncut', 'f', 'circle'):
            system = solver.assemble(shape, kind, .002, area)
            self.assertAlmostEqual(system.left.sum(), 1)
            self.assertAlmostEqual(system.right.sum(), 1)
            self.assertAlmostEqual(system.force.sum(), 0)
            values[kind] = float(system.force@sparse.linalg.spsolve(system.stiffness, system.force))
        self.assertGreater(values['f'], values['uncut'])
        with self.assertRaises(ValueError): solver.assemble(shape, 'f', .0001, area)
        with self.assertRaises(ValueError): ApertureSolver(ApertureSolveOptions()).solve(np.zeros((5, 2)), .001)

    def test_complete_near_degenerate_mode_cluster(self):
        frequencies = np.arange(1, 43, dtype=float)*100
        frequencies[8:10] = [800.01, 800.02]
        k = sparse.diags((2*np.pi*frequencies)**2).tocsc(); m = sparse.eye(42).tocsc()
        force = np.ones(42); options = CutPlateOptions()
        system = PlateSystem(k, m, force, force, .5*force, np.zeros((14, 2)), np.arange(42), np.ones((1, 1), dtype=bool), .01, .01, options)
        result, _ = CutPlateSolver(options).analyze(system, 8, complete_clusters=True)
        self.assertEqual(result['requestedModes'], 8)
        self.assertEqual(result['retainedModes'], 10)
        self.assertGreater(result['cutoffRelativeGap'], .005)
        self.assertLess(result['massOrthogonalityError'], 1e-10)


if __name__ == '__main__': unittest.main()
