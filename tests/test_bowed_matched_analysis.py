import unittest
import numpy as np
from scripts.bowed_matched_analysis import MatchedProbe,trajectory_target,choose,source
from submediant.bowed_contact import ContactState
from submediant.bowed_physics import scratch_model
from submediant.component_model import identity
class MatchedAnalysisTests(unittest.TestCase):
    def row(self):return dict(key='sample',source=dict(family='violin',source='iowa',string='G',physical_string='string-1',pitch=60,dynamic='ff',articulation='arco'),pitchCorrectionSemitones=.1,preprocessing=dict(f0=261.6))
    def control(self):return dict(observation=dict(notes=[dict(amplitude=dict(points=[dict(at=0,level=.6),dict(at=.5,level=1),dict(at=1,level=.5)]),bends=[dict(offset_frames=0,semitones=.1),dict(offset_frames=12000,semitones=.25),dict(offset_frames=23999,semitones=.1)],evidence=dict(pitch=dict(status='tracked')))]),tracking=dict(track_hz=[260.,262.,264.],times_seconds=[.2,.5,.9]))
    def test_native_flat_parity_and_shared_performance_controls(self):
        r=self.row();base=source.SourceResponseModel.from_contact(ContactState.initial(scratch_model('violin'),False,False).compile(),source.SourceResponse());probe=MatchedProbe({r['key']:self.control()});flat=source.NativeProbe()
        native,_,_=probe.outputs(r,base,False);np.testing.assert_array_equal(native['out'],flat.render(r,base))
        variants=(base,source.SourceResponseModel.from_contact(ContactState.initial(scratch_model('violin'),False,False).compile(),source.SourceResponse(.5,1)))
        sigs=[identity(probe.resolved(r,m)[1]) for m in variants];self.assertEqual(sigs[0],sigs[1]);self.assertFalse(np.array_equal(probe.render(r,base),native['out']))
    def test_sensitivity_masks_partition_entire_domain_and_fallback_unavailable(self):
        r=self.row();p=np.ones(4097);t=(p,p,np.ones((1,4097)),np.array([1.]));c=self.control();v=trajectory_target(t,r,c)
        np.testing.assert_array_equal(v[2].sum(axis=0),np.ones(4097));self.assertAlmostEqual(float(v[3].sum()),1)
        c['observation']['notes'][0]['evidence']['pitch']['status']='fallback';self.assertIsNone(trajectory_target(t,r,c))
    def test_selection_restricted_to_declared_family_and_baseline_tie(self):
        rows=[self.row()];mm={str(i):{'sample':{'loss':v}} for i,v in enumerate((.2,.2,.1))};payloads=[{'id':i} for i in range(3)]
        self.assertEqual(choose(rows,mm,[0,1],payloads)['cell'],0)
        self.assertEqual(choose(rows,mm,[0,1,2],payloads)['cell'],2)
