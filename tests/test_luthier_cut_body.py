import json
import unittest
import tempfile
from pathlib import Path
from unittest.mock import patch
from dataclasses import replace
import numpy as np
from scipy import linalg, signal
from pyiv import get_injector
from submediant.luthier_cut_body import CutBodyOptions, CutBodyCompiler, response_error, volume_load
from submediant.luthier_fholes import CutPlateOptions, CutPlateSolver, FHoleShape
from submediant.luthier_geometry_body import CompiledGeometryBody, GeometryBodyOptions, GeometryBowedBody
from submediant.bowed_contact import ContactState
from submediant.bowed_physics import scratch_model, definition
from submediant.audio_component import BlockOptions


class CutBodyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.compiler = CutBodyCompiler(CutBodyOptions(), CutPlateSolver(CutPlateOptions()))
        shape = FHoleShape()
        cls.system = cls.compiler.plate_solver.assemble(shape,'f',.002,shape.area_reference())
        cls.reduced = cls.compiler.reduce(cls.system)
        cls.compiled, cls.evidence = cls.compiler.compile(cls.reduced,.047)

    def test_exact_static_ports_and_positive_network(self):
        r = self.reduced
        self.assertLess(r.static_error.max(),1e-7)
        self.assertLess(np.max(abs(r.basis.T@(r.system.mass@r.basis)-np.eye(r.basis.shape[1]))),1e-8)
        m,k,b,a = self.compiler.network(r,.047)
        self.assertTrue(np.all(m>0)); self.assertGreater(linalg.eigvalsh(k)[0],0)
        alpha,beta = self.compiler.options.damping()
        self.assertGreater(alpha,0);self.assertGreater(beta,0)
        for f in (200,900): self.assertAlmostEqual((alpha+beta*(2*np.pi*f)**2)/(4*np.pi*f),.04)
        # The volume port includes only surviving material and free transverse DOFs.
        load = volume_load(self.system)
        self.assertTrue(np.all(load>=0));self.assertGreater(load.sum(),.02)

    def test_full_network_dynamic_agreement_and_krylov_enrichment(self):
        hz = np.geomspace(35,900,17)
        direct, ports = self.compiler.direct(self.system,hz,.047)
        self.assertLess(response_error(self.compiled.transfer(hz),direct)['aggregate'],.01)
        projected=self.compiler.reduced_ports(self.reduced,hz)
        scale=np.sqrt(np.outer(np.diag(self.reduced.static_ports),np.diag(self.reduced.static_ports)))
        self.assertLess(response_error(projected/scale,ports/scale)['aggregate'],.01)
        extra,_=self.compiler.compile(self.compiler.reduce(self.system,8),.047)
        self.assertLess(response_error(self.compiled.transfer(hz),extra.transfer(hz))['aggregate'],.005)

    def test_bilinear_dense_network_and_serialization(self):
        m,k,b,a=self.compiler.network(self.reduced,.047)
        alpha,beta=self.compiler.options.damping();hz=np.r_[0.,np.geomspace(1,11000,200)]
        expected=[]
        for f in hz:
            s=48000j*np.tan(np.pi*f/24000)
            expected.append(1.2/(4*np.pi)*s*s*a@linalg.solve((1+beta*s)*k+(s*s+alpha*s)*np.diag(m),b))
        np.testing.assert_allclose(self.compiled.transfer(hz),expected,atol=1e-10,rtol=1e-8)
        restored=CompiledGeometryBody.parse(json.loads(json.dumps(self.compiled.payload())))
        self.assertEqual(restored,self.compiled)
        self.assertGreater(len(restored.filters),4)
        with self.assertRaises(ValueError): CompiledGeometryBody(restored.filters*20,restored.geometry_id)

    def test_native_streamed_response_and_neutral_parity(self):
        from scripts.luthier_geometry_study import config
        from submediant.bowed_dsp import BowedBodyFactory
        seed=replace(ContactState.initial(scratch_model('violin'),False,False).compile(),bite=0)
        d=definition(seed);opts=GeometryBodyOptions(compiled=self.compiled,pressure_scale=10.,mix=.5)
        body=get_injector(config(opts)()).inject(BowedBodyFactory).create(d)
        x=np.zeros(96000);x[0]=.1
        whole=body.process((),{'in':x},len(x)).outputs['out']
        blocks=np.concatenate([b.outputs['out'] for b in body.audio_blocks((),{'in':x},len(x),BlockOptions(137))])
        np.testing.assert_array_equal(whole,blocks)
        self.assertTrue(np.isfinite(whole).all());self.assertLess(abs(whole[-240:]).max(),1e-8)
        neutral=GeometryBowedBody(d,replace(opts,mix=0)).process((),{'in':x},len(x)).outputs['out']
        old=GeometryBowedBody(d,GeometryBodyOptions()).process((),{'in':x},len(x)).outputs['out']
        np.testing.assert_array_equal(neutral,old)

    def test_no_post_symmetry_and_airflow_changes(self):
        no_post=CutBodyCompiler(replace(self.compiler.options,post_stiffness_n_m=0),self.compiler.plate_solver)
        silent,_=no_post.compile(self.reduced,.047)
        f=np.geomspace(30,900,100)
        self.assertLess(abs(silent.transfer(f)).max(),1e-7)
        other,_=self.compiler.compile(self.reduced,.033)
        self.assertGreater(np.linalg.norm(other.transfer(f)-self.compiled.transfer(f)),.001)
        for kwargs in ({'levels':9},{'damping_ratio':0},{'rib_depth_m':float('nan')}):
            with self.assertRaises(ValueError):CutBodyOptions(**kwargs)

    def test_total_render_budget_includes_preparation_before_corpus_access(self):
        from scripts import luthier_cut_body_study as study
        protocol=dict(mixtures=[.25,.5,1.],variants={'f':None,'circle':None,'stiff-control':None,'air-control':None},budget={'nativeRenders':18})
        with tempfile.TemporaryDirectory() as folder:
            out=Path(folder);(out/'compiled-complete.json').write_text('{}')
            with patch.object(study.prior,'protocol',return_value=protocol), patch.object(study.geo,'context',side_effect=AssertionError('Must not decode corpus')):
                with self.assertRaisesRegex(ValueError,'budget insufficient'):study.render(out)
            self.assertFalse((out/'render-started.json').exists())


if __name__=='__main__':unittest.main()
