import unittest
import numpy as np
from pyiv import get_injector
from submediant.luthier_phrase_combo import PhraseComboConfig,PhraseCombo,PhraseComboOptions

class PhraseComboTests(unittest.TestCase):
    def test_continuous_null_support_and_rest(self):
        t=np.arange(72000)/24000;x=np.zeros(len(t));ref=x.copy();events=[]
        for index,(start,end,hz) in enumerate(((2400,24000,220.),(36000,60000,330.),(65000,66000,440.))):
            phase=2*np.pi*hz*t[start:end];x[start:end]=np.sin(phase)+.1*np.sin(6*phase);ref[start:end]=np.sin(phase)+.4*np.sin(6*phase)
            events.append(dict(index=index,start=start,end=end,pitch_frames=[0,end-start-1],pitch_hz=[hz,hz]))
        base=np.array([x,x*.5,-x,x*.3]);engine=get_injector(PhraseComboConfig()).inject(PhraseCombo)
        neutral,_=engine.render(ref,base,events,0.);np.testing.assert_array_equal(neutral,base)
        y,m=engine.render(ref,base,events);np.testing.assert_array_equal(y,engine.render(ref,base,events)[0])
        self.assertEqual([v['status'] for v in m['notes']],['both','both','bypassed-short'])
        self.assertLess(m['restDeltaBeforeGlobalGain'],1e-12);self.assertEqual(y.shape,base.shape)
        np.testing.assert_allclose(np.sum(y*y),np.sum(base*base),rtol=1e-13);np.testing.assert_allclose(y[1],y[0]*.5,atol=1e-14)
        support=[(v['index'],v['windows'],v.get('modifiedWindows',0)) for v in m['notes']]
        for window in (512,1024,2048):
            class Config(PhraseComboConfig):
                def get_phrase_combo_options(self):return PhraseComboOptions(window_frames=window)
            variant=get_injector(Config()).inject(PhraseCombo)
            for kind in ('static','both'):
                with self.subTest(window=window,kind=kind):
                    v,proof=variant.render(ref,base,events,kind=kind)
                    self.assertLess(proof['neutralMaxError'],1e-12)
                    self.assertLess(proof['restDeltaBeforeGlobalGain'],1e-12)
                    self.assertEqual(support,[(q['index'],q['windows'],q.get('modifiedWindows',0)) for q in proof['notes']])
                    np.testing.assert_array_equal(variant.render(ref,base,events,0.,kind)[0],base)
                    np.testing.assert_allclose(np.sum(v*v),np.sum(base*base),rtol=1e-13)

if __name__=='__main__':unittest.main()
