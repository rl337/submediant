"""Precision contracts for declared V2a derivations, without running analysis."""
from dataclasses import replace
import unittest
from submediant.component_model import identity
from submediant.observation_plan_model import *
from submediant.observation_planning import ObservationDerivations,DerivationRule


class ObservationDerivationTests(unittest.TestCase):
    def setUp(self):
        self.stage=StageIdentity('mix',ObservationStageKind.MIX,identity('mix'))
        self.subject=ObservationSubject(self.stage,('mix',),'left')
        self.sample=SampleRequirement(self.subject,ObservationWindow(0,1024,24000,('FC',)))
        self.timeline=ObservationTimeline(24000);self.rules=ObservationDerivations()
    def offer(self,data,id='data',timeline=None):return AcquisitionSpec(id,data,timeline or self.timeline)
    def test_raw_metadata_rule_matrix(self):
        stereo=replace(self.sample,window=replace(self.sample.window,channels=('FL','FR')))
        cases=[('levels',MetricRequirement(MetricKind.LEVELS,(self.sample,),100),self.sample,DerivationRule.SAMPLE_LEVELS),
               ('spectrum',MetricRequirement(MetricKind.SPECTRUM,(self.sample,),1024),self.sample,DerivationRule.SAMPLE_SPECTRUM),
               ('correlation',MetricRequirement(MetricKind.CORRELATION,(stereo,),100),stereo,DerivationRule.SAMPLE_CORRELATION),
               ('true peak is not sample peak',MetricRequirement(MetricKind.TRUE_PEAK,(self.sample,),100),self.sample,None),
               ('unsupported method',MetricRequirement(MetricKind.LEVELS,(self.sample,),100,method_version=2),self.sample,None)]
        for name,need,raw,rule in cases:
            with self.subTest(case=name):
                found=self.rules.choose(need,(self.offer(raw),))
                self.assertEqual(found.rule if found else None,rule)
                self.assertEqual(found is not None,rule is not None)
    def test_whole_bins_do_not_invent_partial_samples_or_spectra(self):
        available=MetricRequirement(MetricKind.LEVELS,(self.sample,),128)
        for start,stop,step,expected in ((128,512,256,True),(0,1024,256,True),(1,512,128,False),(0,511,128,False),(0,512,64,False)):
            with self.subTest(window=(start,stop,step)):
                sample=replace(self.sample,window=replace(self.sample.window,start=start,stop=stop))
                found=self.rules.choose(MetricRequirement(MetricKind.LEVELS,(sample,),step),(self.offer(available),))
                self.assertEqual(found is not None,expected)
                if found:self.assertIs(found.rule,DerivationRule.WHOLE_BINS)
        for requirement in (self.sample,MetricRequirement(MetricKind.SPECTRUM,(self.sample,),1024)):
            with self.subTest(requirement=requirement):self.assertIsNone(self.rules.choose(requirement,(self.offer(available),)))
    def test_paired_inputs_require_aligned_actual_descriptions(self):
        right=replace(self.sample,subject=replace(self.subject,port='right'))
        need=MetricRequirement(MetricKind.CORRELATION,(self.sample,right),128)
        offers=(self.offer(self.sample,'left'),self.offer(right,'right'))
        self.assertIsNotNone(self.rules.choose(need,offers))
        shifted=replace(offers[1],timeline=replace(self.timeline,placement_frame=1))
        self.assertIsNone(self.rules.choose(need,(offers[0],shifted)))
        # Physical delay lineage is not a display alignment to remove.
        physical=replace(offers[1],timeline=replace(self.timeline,physical_timing_id=identity('different mic distance')))
        self.assertIsNotNone(self.rules.choose(need,(offers[0],physical)))
        with self.assertRaisesRegex(ValueError,'distinct'):MetricRequirement(MetricKind.CORRELATION,(self.sample,self.sample),128)
        with self.assertRaisesRegex(ValueError,'common'):MetricRequirement(MetricKind.CORRELATION,(self.sample,replace(right,window=replace(right.window,rate=48000))),128)
    def test_fidelity_channels_and_units_are_not_implicit_conversions(self):
        for altered in (replace(self.sample,fidelity=SampleFidelity.PCM16),replace(self.sample,unit=SignalUnit.GAIN),
                        replace(self.sample,window=replace(self.sample.window,rate=48000)),
                        replace(self.sample,window=replace(self.sample.window,channels=('FR',)))):
            with self.subTest(altered=altered):self.assertIsNone(self.rules.choose(self.sample,(self.offer(altered),)))
        with self.assertRaisesRegex(ValueError,'not audio'):MetricRequirement(MetricKind.GAIN_REDUCTION,(self.sample,),100)
        with self.assertRaisesRegex(ValueError,'True-peak'):self.offer(MetricRequirement(MetricKind.TRUE_PEAK,(self.sample,),100))
        self.assertEqual(self.offer(self.sample).payload_bytes,1024*8)
        with self.assertRaisesRegex(ValueError,'computed'):AcquisitionSpec('bad',self.sample,self.timeline,snapshot_bytes=1)

    def test_semantic_channel_and_aggregate_timeline_regressions(self):
        with self.assertRaisesRegex(ValueError,'distinct'):
            MetricRequirement(MetricKind.CORRELATION,(self.sample,replace(self.sample,fidelity=SampleFidelity.PCM16)),128)
        right=replace(self.sample,subject=replace(self.subject,port='right'))
        metric=MetricRequirement(MetricKind.CORRELATION,(self.sample,right),128)
        left_offer=self.offer(self.sample,'left');right_offer=self.offer(right,'right',replace(self.timeline,placement_frame=1))
        aggregate=self.offer(metric,'correlation')
        stage=StageSelection(self.stage)
        for offers in ((left_offer,right_offer,aggregate),(aggregate,right_offer,left_offer)):
            with self.subTest(order=tuple(o.id for o in offers)),self.assertRaisesRegex(ValueError,'alignment'):
                ProducerCatalogue((StageSelection(StageIdentity('source',ObservationStageKind.SOURCE,identity('s'))),stage),
                                  (self.subject,right.subject),offers)
