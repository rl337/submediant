"""Nested shared laws, bounded interpolation and exclusion of prediction features."""
import json
import unittest
import numpy as np
from pyiv import get_injector
from submediant.register_bar_model import RegisterBarLaw,RegisterBarConfig,RegisterBarFitter,RegisterFitOptions
from submediant.bar_auto_modeler import ModelRequest
from submediant.marimba_transfer import MarimbaFeatures
from test_bar_auto_modeler import request_data


class RegisterBarTests(unittest.TestCase):
    def test_constant_embedding_is_exact_and_interpolated_decays_stay_bounded(self):
        constant=RegisterBarLaw((1,.1,.03),(1.5,.6,.3),(1.5,.6,.3),.0001,.15)
        embedded=RegisterBarLaw.unpack(constant.vector('register'),'register')
        direct=RegisterBarLaw.unpack(constant.vector('constant'),'constant')
        for pitch in range(48,72):
            self.assertEqual(embedded.profile(pitch),direct.profile(pitch))
        changing=RegisterBarLaw((1,.1,.03),(.06,3.,.2),(3.,.06,2.),.0001,.15)
        for pitch in range(48,72):
            self.assertTrue(all(.06<=t<=3 for t in changing.profile(pitch).t60_seconds))
        with self.assertRaises(ValueError):changing.profile(72)

    def test_prediction_pitch_features_are_not_used_in_training(self):
        calls=[]
        class Recording(MarimbaFeatures):
            def measure(self,samples,f0):calls.append(f0);return super().measure(samples,f0)
        class Small(RegisterBarConfig):
            def get_marimba_features_class(self):return Recording
            def get_register_fit_options(self):return RegisterFitOptions(max_nfev=1,max_render_calls=100)
        data=request_data();data['notes']=[dict(pitch=p,fundamentalHz=f,frequencyEvidence='Synthetic',reference=None) for p,f in ((48,130.),(49,138.),(50,146.))]
        request=ModelRequest(json.dumps(data));engine=get_injector(Small()).inject(RegisterBarFitter)
        prior,_=engine.modeler.compile(request);references={}
        for n in prior.notes:
            wave=engine.modeler.renderer.render(n.response).samples
            values=np.zeros(48000);values[:min(len(wave),48000)]=wave[:48000];references[n.pitch]=values
        result=engine.fit(request,references,(48,50))
        self.assertNotIn(138.,calls)
        self.assertLessEqual(result['actual_training_render_calls'],100)
        self.assertLessEqual(result['candidates']['register']['training_loss'],result['candidates']['constant']['training_loss']+1e-12)
        with self.assertRaises(InterruptedError):engine.fit(request,references,(48,50),cancel=lambda:True)


if __name__=='__main__':unittest.main()
