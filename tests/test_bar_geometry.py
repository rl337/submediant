"""Analytic beam checks, inverse observables and explicit scale ambiguity."""
from dataclasses import replace
import unittest
import numpy as np
from pyiv import get_injector
from submediant.bar_geometry import (UndercutShape,FreeBarSolver,GeometryFitter,GeometryFitOptions,
                                     BarGeometryConfig,illustrative_dimensions)
from submediant.xylophone_compiler import BEAM_ROOTS


class BarGeometryTests(unittest.TestCase):
    def test_uniform_free_beam_matches_analytic_roots_and_rigid_subspace(self):
        solver=FreeBarSolver();result=solver.solve(UndercutShape(0,.5),64)
        expected=np.array(BEAM_ROOTS)**2/np.sqrt(12)
        np.testing.assert_allclose(result.angular_frequencies,expected,rtol=2e-5,atol=0)
        self.assertLess(result.rigid_residual,1e-12)
        self.assertLess(result.mass_orthogonality_error,1e-8)
        np.testing.assert_allclose(result.angular_frequencies,solver.solve(UndercutShape(0,.9),64).angular_frequencies,rtol=0,atol=0)

    def test_geometry_bounds_and_symmetric_positive_profile(self):
        shape=UndercutShape(.7,.6);x=np.linspace(0,1,101)
        np.testing.assert_allclose(shape.thickness(x),shape.thickness(1-x),atol=1e-15)
        self.assertAlmostEqual(float(shape.thickness(.5)),.3)
        self.assertEqual(float(shape.thickness(0)),1)
        for d,s in ((.9,.5),(.2,0),(float('nan'),.5)):
            with self.assertRaises(ValueError):UndercutShape(d,s)
        with self.assertRaises(ValueError):FreeBarSolver().solve(shape,1024)

    def test_inverse_recovers_finer_mesh_observables_with_multiple_starts(self):
        solver=FreeBarSolver();shape=UndercutShape(.6,.55)
        target=np.array(solver.solve(shape,128,3).angular_frequencies)
        result=GeometryFitter(solver,GeometryFitOptions()).fit([target])
        self.assertEqual(len(result['starts']),9)
        self.assertTrue(result['mesh_qualified'])
        self.assertLess(max(abs(v) for v in result['verified_residual_cents']),1)
        self.assertAlmostEqual(result['best']['shape']['depth_fraction'],shape.depth_fraction,delta=.005)
        self.assertAlmostEqual(result['best']['shape']['span_fraction'],shape.span_fraction,delta=.005)

    def test_dimensional_scaling_is_not_unique_and_injection_is_real(self):
        calls=[]
        class Recording(FreeBarSolver):
            def solve(self,*args,**kwargs):calls.append(1);return super().solve(*args,**kwargs)
        class Custom(BarGeometryConfig):
            def get_bar_solver_class(self):return Recording
        fitter=get_injector(Custom()).inject(GeometryFitter)
        shape=UndercutShape(.6,.55);coefficient=fitter.solver.solve(shape).angular_frequencies[0]/(2*np.pi)
        self.assertEqual(len(calls),1)
        a=illustrative_dimensions(shape,float(coefficient),220)
        b=illustrative_dimensions(shape,float(coefficient),220,thickness_m=.04)
        self.assertAlmostEqual(b['length_m']/a['length_m'],np.sqrt(2))
        for item in (a,b):
            predicted=item['outer_thickness_m']*np.sqrt(item['modulus_pa']/item['density_kg_m3'])*coefficient/item['length_m']**2
            self.assertAlmostEqual(predicted,220,places=10)

    def test_flat_shoulders_are_smooth_positive_symmetric_and_mesh_convergent(self):
        solver=FreeBarSolver()
        for q in (.25,.5,.7):
            shape=UndercutShape(.6,.6,q);x=np.linspace(0,1,301)
            np.testing.assert_allclose(shape.thickness(x),shape.thickness(1-x),atol=1e-15)
            self.assertGreaterEqual(shape.thickness(x).min(),.4)
            for join in (.5+.3*q,.8):
                epsilon=1e-7
                self.assertLess(abs(float(shape.thickness(join+epsilon)-shape.thickness(join-epsilon)))/(2*epsilon),1e-4)
            fine=solver.solve(shape,128).ratios;coarse=solver.solve(shape,64).ratios
            self.assertLess(max(abs(1200*np.log2(fine/coarse))),3)
        with self.assertRaises(ValueError):UndercutShape(.6,.6,.8)

    def test_flat_family_inverse_recovers_finer_mesh_observables(self):
        solver=FreeBarSolver();shape=UndercutShape(.58,.64,.25)
        target=solver.solve(shape,128,3).angular_frequencies
        result=GeometryFitter(solver,GeometryFitOptions(flat_fraction=.25)).fit([target])
        self.assertTrue(result['mesh_qualified'])
        self.assertLess(max(abs(v) for v in result['verified_residual_cents']),1)
        self.assertEqual(result['best']['shape']['flat_fraction'],.25)

    def test_conditional_peak_assignment_rejects_missing_ambiguous_and_unresolved(self):
        from scripts.marimba_geometry_study import assign,peaks
        def peak(frequency,level):return dict(hz=frequency,later_hz=frequency,ratio=frequency/130,relative_db=level)
        stable=[peak(130,0),peak(520,-20),peak(1300,-30)]
        row=dict(pitch=48,stable=stable,early=stable)
        self.assertEqual(assign(row)['status'],'qualified-conditional-triplet')
        self.assertEqual(assign(dict(row,stable=stable[:2]))['status'],'insufficient-or-ambiguous')
        self.assertIn('ambiguous',str(assign(dict(row,stable=stable+[peak(540,-22)]))['reasons']))
        self.assertIn('unresolved',str(assign(dict(row,early=stable+[peak(525,-40)]))['reasons']))
        t=np.arange(24000)/24000
        samples=sum(a*np.sin(2*np.pi*f*t)*np.exp(-t/.4) for a,f in ((1,130),(.1,520),(.04,1300)))
        found=peaks(samples,240,3600)
        for frequency in (130,520,1300):self.assertLess(min(abs(p['hz']-frequency) for p in found),1)


if __name__=='__main__':unittest.main()
