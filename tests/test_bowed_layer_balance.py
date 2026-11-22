"""Coherent energy bookkeeping and feed-forward gain counterfactuals."""
import importlib.util
from pathlib import Path
import unittest
import numpy as np
from submediant.spectral_energy import BandAnalysisOptions
spec=importlib.util.spec_from_file_location('bowed_layer_check',Path(__file__).resolve().parents[1]/'scripts/check_bowed_layer_balance.py')
probe=importlib.util.module_from_spec(spec);spec.loader.exec_module(probe)


class BowedLayerBalanceTests(unittest.TestCase):
    def setUp(self):self.options=BandAnalysisOptions()
    def test_coherent_cancellation_and_gain_predictions_match_samples(self):
        t=np.arange(2048)/24000;rng=np.random.default_rng(1)
        a=np.sin(2*np.pi*180*t);noise=rng.normal(size=len(t))*.03
        for label,x,gains in (
            ('cancellation',np.column_stack((a,-a,np.zeros_like(a),np.zeros_like(a))),[1,1,1,1]),
            ('reinforcement',np.column_stack((a,a,noise,.1*a)),[1,1,1,1]),
            ('gain sweep',np.column_stack((a,.3*a,noise,.1*a)),[.2,1.7,0,0])):
            with self.subTest(label=label):
                m=probe.spectral_matrix(x,self.options)
                actual=probe.spectral_matrix((x@np.array(gains))[:,None],self.options)[:,0,0]
                np.testing.assert_allclose(probe.gained_power(m,gains),actual,atol=2e-15,rtol=1e-12)
                np.testing.assert_allclose(m,m.swapaxes(-2,-1),atol=1e-15)
        m=probe.spectral_matrix(np.column_stack((a,-a,np.zeros_like(a),np.zeros_like(a))),self.options)
        summary=probe.metrics(m)
        self.assertIsNone(summary['dryBandShares'])
        self.assertAlmostEqual(summary['dryStemPowerShares']['pitched'],.5)
        self.assertAlmostEqual(summary['dryStemPowerShares']['body'],.5)
        self.assertLess(summary['crossPower']['pitched:body'],0)
    def test_silent_and_body_only_tail_ratios_are_undefined(self):
        t=np.arange(2048)/24000;z=np.zeros_like(t);body=.02*np.sin(2*np.pi*147*t)
        for label,x in (('silent',np.column_stack((z,z,z,z))),('body tail',np.column_stack((z,body,z,z))),('below gate',np.column_stack((body,body,z,z))*1e-5)):
            with self.subTest(label=label):
                summary=probe.metrics(probe.spectral_matrix(x,self.options))
                self.assertIsNone(summary['bodyToPitchedDb']);self.assertIsNone(summary['biteToPitchedDb'])
                if label=='body tail':self.assertGreater(summary['stemPower']['body'],0)
                else:
                    self.assertIsNone(summary['stemPowerShares']);self.assertIsNone(summary['dryBandShares'])
    def test_shared_output_gain_changes_power_not_ratios(self):
        rng=np.random.default_rng(3);x=rng.normal(size=(2048,4))*.1
        before=probe.metrics(probe.spectral_matrix(x,self.options));after=probe.metrics(probe.spectral_matrix(x*.8,self.options))
        np.testing.assert_allclose(list(before['stemPowerShares'].values()),list(after['stemPowerShares'].values()))
        self.assertAlmostEqual(after['masterPower']/before['masterPower'],.8**2)
    def test_probe_data_loads_and_validates_shared_stroke(self):
        from submediant.performance_model import MusicalSong
        from submediant.equipment_studio import EquipmentStudio
        from submediant.equipment_model import EquipmentStudioDefinition
        from submediant.performance_model import PerformanceBinding
        for context in (None,'detached','slur'):
            with self.subTest(context=context):
                data,start=probe.probe_score(54,'flat',context);song=MusicalSong.from_dict(data)
                session=EquipmentStudio(EquipmentStudioDefinition.load(Path(__file__).resolve().parents[1]/'studios/cello-room.equipment.json')).session(song,PerformanceBinding.load(Path(__file__).resolve().parents[1]/'examples/performance/grain-and-ember.binding.json'))
                self.assertIsNotNone(session.plan);self.assertEqual(song.parts[0].notes[-1].start_frame,round(start*24000))
