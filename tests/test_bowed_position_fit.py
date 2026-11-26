"""Grid profiling invariants and source-only shared fitting contracts."""
import unittest
from dataclasses import replace
from scripts.bowed_position_study import position_grid,select_profile,PositionFitState,STEPS
from scripts.bowed_end_to_end_study import optimize
from submediant.bowed_contact import ContactState
from submediant.bowed_physics import scratch_model

class BowedPositionFitTests(unittest.TestCase):
    def test_default_first_grid_and_strict_ties(self):
        positions=position_grid(.1172)
        self.assertEqual(positions[0],.1172);self.assertEqual(len(positions),10)
        self.assertEqual(len(set(positions)),len(positions));self.assertIn(.04,positions);self.assertIn(.16,positions)
        result=select_profile([dict(position=b,loss=1.) for b in positions])
        self.assertEqual(result['selected_position'],.1172);self.assertEqual(result['near_optimal_count'],10)
        self.assertFalse(result['boundary'])
    def test_lowest_tested_and_grid_ambiguity(self):
        result=select_profile([dict(position=.1,loss=1.),dict(position=.04,loss=.5),dict(position=.055,loss=.51),dict(position=.16,loss=.9)])
        self.assertEqual(result['selected_position'],.04);self.assertTrue(result['boundary'])
        self.assertEqual(result['near_optimal_positions'],[.04,.055])
        self.assertLessEqual(result['profiled_loss'],result['fixed_loss'])
        with self.assertRaises(ValueError):select_profile([dict(position=.1,loss=float('nan'))])
    def test_no_body_or_default_position_fitting_and_budget(self):
        model=ContactState.initial(scratch_model('cello'),False,False).compile();state=PositionFitState.initial(model)
        changed=replace(state,rolloff=1.2,contact_width=.005,damping=.001).compile()
        self.assertEqual(changed.bow_fraction,model.bow_fraction);self.assertEqual(changed.resolved_profile,model.resolved_profile)
        self.assertEqual(changed.body_gain,model.body_gain)
        calls=[];optimize(state,lambda x:x,lambda x:calls.append(x) or 1.,STEPS)
        self.assertEqual(len(calls),25)

    def test_cache_tracks_shared_model_and_training_role(self):
        import numpy as np
        from unittest.mock import patch
        from scripts.bowed_position_study import PositionProfiler
        model=ContactState.initial(scratch_model('violin'),False,False).compile();profiler=PositionProfiler(None,None)
        ref=(dict(key='r',role='train',articulation='arco'),np.ones(24000),dict(sha256='x',f0=440.),np.array([1.]))
        def fake_render(factory,m,row):return np.full(24000,m.bow_fraction+.01*m.rolloff)
        with patch('scripts.bowed_position_study.render',side_effect=fake_render),patch('scripts.bowed_ablation_study.features',side_effect=lambda a,x,f:np.array([np.mean(x)])):
            profiler.training(model,ref);count=profiler.renders
            profiler.training(model,ref);self.assertEqual(profiler.renders,count)
            profiler.training(replace(model,rolloff=1.2),ref);self.assertEqual(profiler.renders,count*2)
            with self.assertRaises(ValueError):profiler.training(model,(dict(ref[0],role='evaluation'),*ref[1:]))

    def test_temporal_selection_does_not_use_late_audio_and_pizz_is_not_profiled(self):
        import numpy as np
        from unittest.mock import patch
        from scripts.bowed_position_study import PositionProfiler
        model=ContactState.initial(scratch_model('violin'),False,False).compile();profiler=PositionProfiler(None,None)
        def fake_render(factory,m,row):return np.r_[np.full(12000,m.bow_fraction),np.full(12000,m.bow_fraction**2)]
        def feature(a,x,f):return np.array([np.mean(x)])
        reports=[]
        with patch('scripts.bowed_position_study.render',side_effect=fake_render),patch('scripts.bowed_position_study.features',side_effect=feature),patch('scripts.bowed_ablation_study.features',side_effect=feature):
            for late in (.0016,.16):
                x=np.r_[np.full(12000,.04),np.full(12000,late)]
                ref=(dict(role='evaluation',articulation='arco'),x,dict(f0=440.),feature(None,x,440.))
                report,_=profiler.evaluation(model,ref);reports.append(report)
            self.assertEqual(reports[0]['early_profile']['selected_position'],reports[1]['early_profile']['selected_position'])
            self.assertNotEqual(reports[0]['full_profile']['selected_position'],reports[1]['full_profile']['selected_position'])
            count=profiler.renders
            report,_=profiler.evaluation(model,(dict(role='evaluation',articulation='pizz'),*ref[1:]))
            self.assertEqual(profiler.renders,count+1);self.assertFalse(report['applicable']);self.assertEqual(report['curve'],[])
            self.assertNotIn('profiled_full',report['metrics'])

    def test_injected_profiler_override(self):
        from pyiv import get_injector
        from scripts.bowed_position_study import PositionStudyConfig,PositionProfiler
        class Sentinel(PositionProfiler):pass
        class Config(PositionStudyConfig):
            def get_position_profiler_class(self):return Sentinel
        self.assertIsInstance(get_injector(Config()).inject(PositionProfiler),Sentinel)
