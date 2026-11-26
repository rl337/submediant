import unittest
from dataclasses import replace
from unittest.mock import patch
import numpy as np
from scipy import signal
from pyiv import get_injector
from submediant.bowed_physics import scratch_model,definition
from submediant.bowed_contact import ContactState
from submediant.bowed_dsp import PassiveBowedBody,BowedInstrumentFactory
from submediant.luthier_body_response import ResponseMode,BodyResponseOptions,ReducedBowedBody,BodyResponseFactory
from submediant.audio_component import BlockOptions
from submediant.bowed_performance import BowedNote,BowTechnique,BowedPerformer,BowedInterpretationOptions
from submediant.phrase_directions import PerformanceMode,BeatClock
from scripts import luthier_body_response_study as study


class BodyResponseTests(unittest.TestCase):
    def setUp(self):
        self.model=ContactState.initial(scratch_model('violin'),False,False).compile()
        self.d=definition(self.model)
        self.x=np.random.default_rng(337).normal(0,.1,24000)

    def test_neutral_chunking_impulse_and_identity(self):
        old=PassiveBowedBody(self.d).process((),{'in':self.x},len(self.x)).outputs['out']
        for opts in (BodyResponseOptions(),BodyResponseOptions(2,(ResponseMode(700,.04,-.25),ResponseMode(1700,.12,.5)))):
            body=ReducedBowedBody(self.d,opts)
            whole=body.process((),{'in':self.x},len(self.x)).outputs['out']
            blocks=np.concatenate([b.outputs['out'] for b in body.audio_blocks((),{'in':self.x},len(self.x),BlockOptions(137))])
            np.testing.assert_array_equal(whole,blocks)
            np.testing.assert_array_equal(whole,body.process((),{'in':self.x},len(self.x)).outputs['out'])
            if not opts.modes:np.testing.assert_array_equal(whole,old)
            impulse=np.zeros(48000);impulse[0]=1
            result=body.process((),{'in':impulse},len(impulse)).outputs['out']
            self.assertTrue(np.isfinite(result).all());self.assertLess(abs(result[-240:]).max(),1e-12)
            self.assertEqual(BodyResponseOptions.parse(opts.payload()),opts)
        self.assertNotEqual(BodyResponseFactory(BodyResponseOptions()).implementation_id,BodyResponseFactory(BodyResponseOptions(2)).implementation_id)

    def test_native_and_complex_cache(self):
        notes=BowedPerformer(BowedInterpretationOptions(performance_mode=PerformanceMode.NON_EXPRESSIVE)).resolve(self.d,(BowedNote('n',0,6000,67,.7,'m',bow=BowTechnique(string='string-2')),),(),BeatClock(120))
        def render(opts):return get_injector(study.config(opts)()).inject(BowedInstrumentFactory).create(self.d).process(notes,{},12000).outputs
        outputs=render(BodyResponseOptions());y,b,direct=study.stems(outputs,self.d)
        mode=ResponseMode(800,.12,.5);basis=signal.lfilter(*mode.coefficients(),outputs['pitched']*self.d.level.as_dsp_float())
        native=render(BodyResponseOptions(2,(replace(mode,gain=-.25),)))['out']
        cache=y+b-.5*basis
        np.testing.assert_allclose(native,cache,rtol=0,atol=2e-14)
        np.testing.assert_allclose(study.transform(native),study.transform(y)+study.transform(b)-.5*study.transform(basis),rtol=0,atol=1e-12)

    def test_synthetic_recovery_and_null(self):
        # Synthetic, continuous broadband drive identifies an in-dictionary response.
        mode=ResponseMode(800,.12,.5)
        t=np.arange(24000)/24000
        drive=.1*(np.sin(2*np.pi*800*t)+np.sin(2*np.pi*1200*t))
        body=PassiveBowedBody(self.d).process((),{'in':drive},len(drive)).outputs['out']
        base=drive+body;basis=signal.lfilter(*mode.coefficients(),drive)[None,:]
        row=dict(base=study.transform(base),body=study.transform(body),basis=np.array([study.transform(basis[0])]))
        with patch.object(study,'DICTIONARY',(mode,)),patch.object(study,'MULTIPLIERS',(1.,)),patch.object(study,'GAINS',(-.5,.5)):
            for expected in (0,.5):
                target=base+(expected/.5)*basis[0]
                row['target']=study.power(study.transform(target))
                selected,_=study.search([row],self.d,cap=30)
                rich=selected['rich']
                self.assertEqual(len(rich['terms']),int(expected!=0))
                recovered=study.combined(base,body,basis,rich['multiplier'],rich['terms'])
                np.testing.assert_allclose(recovered,target,rtol=0,atol=1e-14)
            # Training gain correction is not automatically true on another response.
            heldout=study.power(study.transform(base))
            self.assertGreater(study.loss(heldout,study.power(study.transform(recovered))),study.loss(heldout,study.power(study.transform(base))))

    def test_motion_gain_invariance_and_strict_options(self):
        t=np.arange(24000)/24000;f=400+5*np.sin(2*np.pi*5*t);phase=2*np.pi*np.cumsum(f)/24000
        y=np.sin(phase)+.3*np.sin(2*phase)
        f0=np.column_stack((np.arange(24000),f));note=dict(start_frame=0,duration_frames=24000)
        result=study.harmonic_motion(y,3*y,note,f0)
        self.assertTrue(result['available']);self.assertLess(result['rmse'],1e-14)
        silent=study.harmonic_motion(y,np.zeros_like(y),note,f0)
        self.assertEqual(silent['validFrames'],result['validFrames'])
        self.assertEqual(silent['silentPredictedFrames'],silent['validFrames'])
        for bad in (np.zeros(4),np.array([1.,-1.,1.,1.]),np.array([1.,np.nan,1.,1.])):
            with self.assertRaises(ValueError):study.loss(np.ones(4),bad)
        with self.assertRaises(ValueError):BodyResponseOptions(9)
        with self.assertRaises(ValueError):BodyResponseOptions(1,(ResponseMode(700,.12,.5),)*2)
        with self.assertRaises(ValueError):ResponseMode(700,.12,float('nan'))
        with self.assertRaises(ValueError):BodyResponseOptions.parse({'body_multiplier':1,'modes':[],'extra':1})

    def test_standalone_candidate_probe(self):
        import tempfile,json
        from pathlib import Path
        opts=BodyResponseOptions(2,(ResponseMode(800,.12,-.25),))
        factory=get_injector(study.config(opts)()).inject(BowedInstrumentFactory)
        with tempfile.TemporaryDirectory() as tmp:
            folder=Path(tmp);candidate=folder/'candidate.json'
            candidate.write_text(json.dumps(dict(format='submediant.experimental-body-response',version=1,parent=None,model=self.model.payload(),response=opts.payload(),factoryIdentity=factory.implementation_id,qualification='test')))
            study.mechanism(candidate,folder/'probe')
            result=json.loads((folder/'probe/report.json').read_text())
            self.assertTrue(result['measurements']['vibrato']['available'])
            self.assertGreater(result['measurements']['vibrato']['modelMotion'],result['measurements']['stationary']['modelMotion'])


if __name__=='__main__':unittest.main()
