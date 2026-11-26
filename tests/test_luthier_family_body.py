import unittest
import tempfile
from unittest.mock import patch
from pathlib import Path
from dataclasses import replace
import numpy as np
from pyiv import get_injector
from scripts.luthier_family_body import geometry,FamilyConfig,ROOT,read,fit_task,score
from submediant.luthier_violin_candidate import ViolinFitAnalyzer
from submediant.luthier_fholes import FHoleShape,CutPlateOptions
from submediant.luthier_numerical_refinement import NumericalRefinementOptions
from submediant.luthier_fixed_boundary import FixedCutBoundary,FixedBoundaryPlateSolver,FixedBoundaryGeometry,EnrichedBodyCompiler
from submediant.luthier_cut_body import CutBodyOptions
from submediant.luthier_numerical_refinement import NumericalRefinement
from submediant.luthier_wideband import WidebandMechanics
from submediant.luthier_discretization import DiscretizationAnalyzer
from submediant.luthier_fixed_boundary import EnrichedModalBank
from submediant.luthier_spatial_body import SpatialOptions
from submediant.luthier_oversampled_body import OversampledBodyRenderer
from scripts.luthier_fixed_boundary_study import save_bank,load_bank

class FamilyBodyTests(unittest.TestCase):
    def test_nonzero_score_does_not_overweight_repeated_pitch(self):
        analyzer=get_injector(FamilyConfig()).inject(ViolinFitAnalyzer)
        records=[dict(index=i,source=dict(source='iowa',dynamic='ff',family='viola',string='C',pitch=pitch)) for i,pitch in enumerate((48,48,60))]
        kernel=np.zeros((1,2048));kernel[0,1024]=1
        low=np.fft.rfftfreq(8192,1/24000)<400;mask=np.vstack((low,~low));reference=np.zeros(4097);reference[20]=1
        losses=[]
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);(root/'prepared').mkdir()
            for r,hz in zip(records,(200,600,600)):
                x=.1*np.sin(2*np.pi*hz*np.arange(24000)/24000)
                q=analyzer.power(x);shares=np.array([q[low].sum(),q[~low].sum()])/q.sum()
                losses.append(.5*((1-np.sqrt(shares[0]))**2+shares[1]))
                np.savez(root/f"prepared/{r['index']:04d}.npz",matched=x,power=reference,mask=mask)
            result=score(root,'viola',kernel,records)
        # Equal pitch weight; repeated C3 divides its half between two recordings.
        expected=.25*losses[0]+.25*losses[1]+.5*losses[2]
        self.assertAlmostEqual(result['loss'],expected,places=10)
        self.assertAlmostEqual(result['loss'],.75,delta=.001)
        self.assertGreater(abs(result['loss']-sum(losses)/3),.08)

    def test_identity_kernel_score_uses_hierarchical_weights(self):
        analyzer=get_injector(FamilyConfig()).inject(ViolinFitAnalyzer)
        records=[dict(index=i,source=dict(source='iowa',dynamic='ff',family='viola',string='C',pitch=pitch)) for i,pitch in enumerate((48,60))]
        kernel=np.zeros((1,2048));kernel[0,1024]=1
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);(root/'prepared').mkdir()
            for r in records:
                x=.1*np.sin(2*np.pi*(200+100*r['index'])*np.arange(24000)/24000)
                np.savez(root/f"prepared/{r['index']:04d}.npz",matched=x,power=analyzer.power(x),mask=np.ones((1,4097)))
            result=score(root,'viola',kernel,records)
        self.assertAlmostEqual(result['loss'],0,places=14)
        self.assertAlmostEqual(result['power']/result['referencePower'],1,places=12)

    def test_unqualified_candidate_never_opens_acoustic_objective(self):
        with tempfile.TemporaryDirectory() as folder:
            with patch('scripts.luthier_family_body.gate_case',return_value=dict(passed=False,worst=.06)),patch('scripts.luthier_family_body.compile_bank',side_effect=AssertionError('No body rendering permitted')),patch('scripts.luthier_family_body.score',side_effect=AssertionError('No acoustic scoring permitted')):
                result=fit_task((folder,'viola',0,[0,.01],4))
            self.assertFalse(result['qualified']);self.assertIsNone(result['loss'])
            self.assertTrue((Path(folder)/'training/viola-000-4/complete.json').is_file())

    def test_family_dimensions_and_hole_area_are_not_clipped(self):
        for family in ('viola','cello'):
            with self.subTest(family=family):
                p,h,_=geometry(read(ROOT/f'examples/instruments/geometry-first-bowed/{family}.json'))
                self.assertGreater(p.length_m,.4)
                scale=p.length_m/.358
                self.assertAlmostEqual(h.area_reference()/(FHoleShape().area_reference()*scale**2),1,delta=.02)
                self.assertLess(h.separation_m,p.width_m)
        h=FHoleShape();s=.0002;x=np.arange(-.055+s/2,.055,s);y=np.arange(-.06+s/2,.06,s)
        self.assertEqual(h.area_reference(),float(h.contains(x[:,None],y[None,:]).sum()*s*s))

    def test_inventory_and_patch_bounds(self):
        NumericalRefinementOptions((144,256,384),416)
        NumericalRefinementOptions((256,384,512),560)
        NumericalRefinementOptions((256,384,512),640)
        with self.assertRaises(ValueError):NumericalRefinementOptions((144,256,384),160)
        with self.assertRaises(ValueError):CutPlateOptions(width_m=.08,foot_spacing_m=.09)

    def test_expanded_bank_roundtrip_and_native_render(self):
        n=642;w=(2*np.pi*np.linspace(200,9000,n))**2;c=np.full(n,100.);force=np.zeros(n);force[0]=1
        obs=np.zeros((1,n));obs[0,0]=.01
        bank=EnrichedModalBank(DiscretizationAnalyzer.coefficients(w,c,force,24000),obs,np.array([[0.,0.,0.]]),obs.sum(axis=0),w,c,force,SpatialOptions(),'a'*64)
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'bank';save_bank(path,bank);restored=load_bank(path)
        np.testing.assert_array_equal(restored.filters,bank.filters)
        renderer=get_injector(FamilyConfig()).inject(OversampledBodyRenderer);drive=np.r_[1.,np.zeros(511)]
        a=renderer.render(bank,drive,[0.,0.,1.],257);b=renderer.render(restored,drive,[0.,0.,1.],4096)
        np.testing.assert_array_equal(a,b);self.assertGreater(float(np.max(abs(a))),0)

    def test_aperture_positions_change_radiation_not_mechanics(self):
        inj=get_injector(FamilyConfig());g=inj.inject(FixedBoundaryGeometry);c=inj.inject(EnrichedBodyCompiler)
        plate=CutPlateOptions();shape=FHoleShape(slot_width_m=.008);boundary=FixedCutBoundary.from_shape(plate,shape,.004,.001)
        system=FixedBoundaryPlateSolver(plate,boundary,1,g.options).assemble_fixed(.004,.001)
        # Existing small inventory keeps this physical invariant test inexpensive.
        r=NumericalRefinement(NumericalRefinementOptions(),inj.inject(WidebandMechanics)).reductions(system)[0][144]
        patches=g.patches(system,boundary,1,4);args=(r,patches,4,CutBodyOptions(),.0035,.047)
        default=c.compile(*args);explicit=c.compile(*args,aperture_separation=.064);wide=c.compile(*args,aperture_separation=.08)
        self.assertEqual(default.case_identity,explicit.case_identity)
        np.testing.assert_array_equal(default.filters,wide.filters)
        np.testing.assert_array_equal(default.observations,wide.observations)
        self.assertNotEqual(default.case_identity,wide.case_identity)
        np.testing.assert_allclose(wide.positions[-2:,1],[-.04,.04])

if __name__=='__main__':unittest.main()
