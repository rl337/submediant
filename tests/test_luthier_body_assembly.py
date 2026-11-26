import unittest
import json
from dataclasses import replace
import numpy as np
from scipy import signal,linalg
from submediant.luthier_fholes import CutPlateOptions,CutPlateSolver,FHoleShape
from submediant.luthier_cut_body import CutBodyOptions,CutBodyCompiler
from submediant.luthier_geometry_body import CompiledGeometryBody
from submediant.luthier_body_assembly import RadiationSnapshot,RadiationCompiler,combine_radiation,BodyAssembler,AssemblyOptions


class BodyAssemblyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        compiler=CutBodyCompiler(CutBodyOptions(),CutPlateSolver(CutPlateOptions()));shape=FHoleShape()
        reduced=compiler.reduce(compiler.plate_solver.assemble(shape,'f',.002,shape.area_reference()))
        cls.archived,cls.evidence=compiler.compile(reduced,.047)
        cls.snapshot=RadiationSnapshot.from_evidence(cls.evidence);cls.compiler=RadiationCompiler();cls.parts=cls.compiler.compile(cls.snapshot)

    def test_default_coherent_sum_and_weighted_dense_network(self):
        hz=np.r_[0.,np.geomspace(10,10000,300)]
        np.testing.assert_allclose(combine_radiation(self.parts).transfer(hz),self.archived.transfer(hz),atol=1e-10,rtol=1e-8)
        mass,k,b,obs=self.compiler.network(self.snapshot);alpha,beta=self.snapshot.options.damping()
        for back,air in ((0,0),(.5,2),(2,.5),(1,1)):
            c=combine_radiation(self.parts,back,air);expected=[];a=np.array([1.,back,air])@obs
            for f in hz:
                s=48000j*np.tan(np.pi*f/24000)
                expected.append(1.2/(4*np.pi)*s*s*a@linalg.solve((1+beta*s)*k+(s*s+alpha*s)*np.diag(mass),b))
            np.testing.assert_allclose(c.transfer(hz),expected,atol=2e-10,rtol=1e-8)
            self.assertEqual(CompiledGeometryBody.parse(json.loads(json.dumps(c.payload()))),c)
            np.testing.assert_array_equal(np.array(c.filters)[:,3:],np.array(self.archived.filters)[:,3:])

    def test_phase_aligned_causal_delay_and_exact_neutral(self):
        a=BodyAssembler(AssemblyOptions());x=np.random.default_rng(3).normal(0,.1,16000)
        d=a.diagnostics();self.assertLess(d['iirAtCutoffReal'],0);self.assertGreater(d['oldPathMagnitudeAtHalfMix'],1.3)
        self.assertLess(d['maximumLowMagnitudeDifference'],.025)
        y=a.low(x,'aligned-fir')
        causal=signal.lfilter(a.fir,[1.],np.pad(x,(0,a.delay)))
        np.testing.assert_array_equal(y,causal[a.delay:])
        np.testing.assert_allclose(a.fir,a.fir[::-1],atol=1e-16)
        parts=dict(top=x*.2,back=x*.1,aperture=-x*.1)
        for method in ('iir','aligned-fir'):
            features=a.features(x,x*.1,parts,method,0.)
            np.testing.assert_array_equal(sum(features.values()),x+x*.1)
            features=a.features(x,x*.1,parts,method,.5)
            np.testing.assert_allclose(sum(features.values()),x*1.1+.5*a.low(sum(parts.values())-x*1.1,method),atol=1e-14)

    def test_invalid_bounds_and_snapshots(self):
        with self.assertRaises(ValueError):AssemblyOptions(fir_taps=512)
        with self.assertRaises(ValueError):combine_radiation(self.parts,-1,1)
        with self.assertRaises(ValueError):replace(self.snapshot,stiffness=((1.,2.),(2.,1.)))
        with self.assertRaises(ValueError):BodyAssembler(AssemblyOptions()).low(np.array([np.nan]),'iir')


if __name__=='__main__':unittest.main()
