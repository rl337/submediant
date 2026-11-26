import unittest
import numpy as np
from pyiv import get_injector
from submediant.luthier_fholes import CutPlateOptions,CutPlateSolver,FHoleShape
from submediant.luthier_fixed_boundary import FixedCutBoundary,FixedBoundaryPlateSolver,FixedBoundaryOptions,FixedBoundaryConfig,FixedBoundaryGeometry,EnrichedBodyCompiler
from submediant.luthier_numerical_refinement import NumericalRefinement
from submediant.luthier_cut_body import CutBodyOptions
from submediant.luthier_oversampled_body import OversampledBodyRenderer


class FixedBoundaryTests(unittest.TestCase):
    def test_exact_nested_boundary_patch_positions_and_load_moments(self):
        plate=CutPlateOptions();shape=FHoleShape(slot_width_m=.008,eye_radius_m=.008)
        boundary=FixedCutBoundary.from_shape(plate,shape,.004,.001)
        service=get_injector(FixedBoundaryConfig()).inject(FixedBoundaryGeometry);areas=[];positions=[]
        for factor in (1,2,3):
            system=FixedBoundaryPlateSolver(plate,boundary,factor,FixedBoundaryOptions()).assemble_fixed(.004,.001)
            np.testing.assert_array_equal(~system.material_mask,np.repeat(np.repeat(boundary.holes,factor,0),factor,1))
            areas.append((~system.material_mask).sum()*system.hx*system.hy)
            matrix,xy=service.patches(system,boundary,factor,4);positions.append(xy)
            coords=system.nodes[system.free//3]
            for load,y in ((system.left,-plate.foot_spacing_m/2),(system.right,plate.foot_spacing_m/2)):
                self.assertAlmostEqual(float(load.sum()),1.,places=12)
                np.testing.assert_allclose(load@coords,[0.,y],atol=1e-14)
            if factor==1:
                old=CutPlateSolver(plate).assemble(shape,'f',.004,.001)
                self.assertEqual((system.stiffness-old.stiffness).nnz,0)
        np.testing.assert_allclose(areas,areas[0],rtol=1e-14)
        for xy in positions:np.testing.assert_allclose(xy,positions[0],atol=1e-14)

    def test_enriched_bank_mechanical_and_multirate_oracles(self):
        injector=get_injector(FixedBoundaryConfig());geometry=injector.inject(FixedBoundaryGeometry)
        reduction=injector.inject(NumericalRefinement);compiler=injector.inject(EnrichedBodyCompiler);renderer=injector.inject(OversampledBodyRenderer)
        plate=CutPlateOptions();boundary=FixedCutBoundary.from_shape(plate,FHoleShape(slot_width_m=.008),.004,.001)
        system=FixedBoundaryPlateSolver(plate,boundary,1,FixedBoundaryOptions()).assemble_fixed(.004,.001)
        reductions,_,_,_=reduction.reductions(system);patches=geometry.patches(system,boundary,1,4)
        hz=np.array([211.,733.,1511.,3333.]);receivers=np.array([[0.,0.,1.],[0.,1.,0.]])
        for damping in (.01,.15):
            options=CutBodyOptions(damping_ratio=damping);bank=compiler.compile(reductions[144],patches,4,options,.0035,.047)
            self.assertGreater(len(bank.filters),50);self.assertFalse(bank.filters.flags.writeable)
            expected=reduction.response(reductions[144],patches,4,options,.0035,.047,hz,receivers)
            np.testing.assert_allclose([bank.transfer(hz,r) for r in receivers],expected,rtol=1e-7,atol=1e-10)
            for r in receivers:
                np.testing.assert_allclose(bank.components(hz,r).sum(axis=0),bank.transfer(hz,r),rtol=1e-9,atol=1e-10)
            drive=np.zeros(2048);drive[512]=1
            a=renderer.render(bank,drive,receivers[0],257,True);b=renderer.render(bank,drive,receivers[0],4096,True)
            np.testing.assert_array_equal(a,b)
            measured=np.exp(-2j*np.pi*hz[:,None]*(np.arange(len(a))-512)/24000)@a
            np.testing.assert_allclose(measured,renderer.transfer(bank,hz,receivers[0]),rtol=1e-6,atol=1e-9)

if __name__=='__main__':unittest.main()
