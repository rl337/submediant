"""Story matrix and negative acceptance for V2a logical observation planning."""
from dataclasses import replace,FrozenInstanceError
import json
from pathlib import Path
import unittest
from unittest.mock import patch
from pyiv import get_injector
from submediant.observation_plan_model import *
from submediant.observation_planning import *
from support.observation_plan_cases import case_input,descriptors

CASES=json.loads((Path(__file__).parent/'fixtures/observation-plans/production-cases.json').read_text())


class ObservationPlanningTests(unittest.TestCase):
    def services(self,config=ObservationPlanningConfig):
        injector=get_injector(config());return injector.inject(ObservationCompiler),injector.inject(ObservationCapabilityChecker)
    def test_six_preset_mode_and_acquisition_matrix(self):
        self.assertEqual(len({c['preset'] for c in CASES}),6);self.assertEqual(len({c['id'] for c in CASES}),len(CASES))
        compiler,checker=self.services()
        for case in CASES:
            for mode in RenderMode:
                for intent in AcquisitionIntent:
                    with self.subTest(case=case['id'],mode=mode,intent=intent):
                        args=case_input(case)
                        if intent is AcquisitionIntent.SCRATCH_ONLY and mode is RenderMode.RELEASE:
                            with self.assertRaisesRegex(ValueError,'Scratch-only'):compiler.compile(*args,render_mode=mode,acquisition_intent=intent)
                            continue
                        plan=compiler.compile(*args,render_mode=mode,acquisition_intent=intent)
                        self.assertEqual([v.value for v in plan.render_views],case['scratch'] if mode is RenderMode.SCRATCH else [v.value for v in ProductionView])
                        self.assertEqual(len(plan.acquisition_views),8 if intent is AcquisitionIntent.RELEASE_READY else len(case['scratch']))
                        self.assertTrue(plan.costs.complete_bound)
                        self.assertFalse(checker.check(plan,()).described_production_covered)
                        report=checker.check(plan,descriptors(args[1]))
                        self.assertTrue(report.described_obligations_covered)
                        self.assertEqual(report.described_production_covered,intent is AcquisitionIntent.RELEASE_READY)
                        self.assertFalse(report.bytes_verified or report.analysis_executed or report.video_qualified)
                        self.assertTrue(any(c.state is CapabilityState.DERIVABLE for c in report.capabilities))
                        for p in plan.obligations:self.assertIn(case['story'],p.obligation.stories)
                        self.assertEqual(plan,compiler.compile(*args,render_mode=mode,acquisition_intent=intent))
            args=case_input(case)
            a=compiler.compile(*args);b=compiler.compile(*args,render_mode=RenderMode.RELEASE)
            self.assertEqual(a.acquisition_id,b.acquisition_id)
            self.assertEqual(len({s.id for s in a.acquisitions}),len(a.acquisitions))

    def test_optional_reference_and_wet_contribution_are_explicit(self):
        compiler,checker=self.services()
        for case,ref,contribution in ((CASES[0],False,False),(CASES[0],True,False),(CASES[1],False,True)):
            with self.subTest(reference=ref,contribution=contribution):
                args=case_input(case,reference=ref,contribution=contribution);plan=compiler.compile(*args)
                ids={p.obligation.id for p in plan.obligations}
                self.assertEqual('reference-identity' in ids,ref)
                self.assertEqual(any(id.startswith('contribution-') for id in ids),contribution)
                self.assertTrue(checker.check(plan,descriptors(args[1])).described_production_covered)

    def test_invalid_missing_or_meaningless_obligations_fail_before_audio(self):
        compiler,_=self.services();brief,cat,base,views=case_input(CASES[1])
        from submediant.performance_spool import SpoolingExecutor
        from submediant.source_capture import RecordedSignalCapture
        from submediant.mastering import MasteringService
        with patch.object(SpoolingExecutor,'render',side_effect=AssertionError('DSP')),patch.object(RecordedSignalCapture,'render',side_effect=AssertionError('capture')),patch.object(MasteringService,'build',side_effect=AssertionError('master')):
            cases=[('mode omitted',brief,cat,base,tuple(v for v in views if v.view is not ProductionView.ENVIRONMENT),'Missing applicable'),
                   ('empty baseline',brief,cat,(),views,'baseline'),
                   ('fake editorial',brief,cat,base,tuple(replace(v,obligations=(ObservationObligation('fake',base[0].data),)) if v.view is ProductionView.EDITORIAL else v for v in views),'meaningful'),
                   ('wrong participant',replace(brief,participants=(MusicalParticipant('p',('unknown',)),)),cat,base,views,'participant')]
            for name,b,c,baseline,vs,message in cases:
                with self.subTest(case=name),self.assertRaisesRegex(ValueError,message):compiler.compile(b,c,baseline,vs)
            unsupported=replace(base[0],data=replace(base[0].data,schema_version=2))
            with self.assertRaisesRegex(ValueError,'Unsupported'):compiler.compile(brief,cat,(unsupported,*base[1:]),views)

    def test_stale_branch_parent_timeline_or_size_does_not_satisfy_inventory(self):
        compiler,checker=self.services();args=case_input(CASES[1]);plan=compiler.compile(*args);inventory=descriptors(args[1]);e=next(e for e in inventory if isinstance(e.acquisition.data,SampleRequirement))
        for name,bad in (('revision',replace(e,producer=replace(e.producer,stage=replace(e.producer.stage,revision=identity('wrong'))))),
                         ('parents',replace(e,producer=replace(e.producer,parents=()))),
                         ('timeline',replace(e,acquisition=replace(e.acquisition,timeline=replace(e.acquisition.timeline,placement_frame=1)))),
                         ('size',replace(e,encoded_bytes=1)),('records',replace(e,records=1))):
            with self.subTest(case=name):
                altered=tuple(bad if d is e else d for d in inventory)
                report=checker.check(plan,altered);self.assertFalse(report.described_production_covered)
                self.assertTrue(any(c.state is CapabilityState.UNAVAILABLE and c.reason for c in report.capabilities))

    def test_unknown_future_budget_and_current_source_readiness(self):
        compiler,checker=self.services();brief,cat,base,views=case_input(CASES[1])
        old=next(s for s in cat.stages if s.stage.kind is ObservationStageKind.MASTER);future=replace(old.stage,revision=None)
        def remap_data(d):
            if isinstance(d,MetricRequirement):return replace(d,inputs=tuple(remap_data(i) for i in d.inputs))
            return replace(d,subject=replace(d.subject,stage=future)) if d.subject.stage==old.stage else d
        cat=ProducerCatalogue(tuple(replace(s,stage=future,pending=True) if s is old else s for s in cat.stages),tuple(replace(s,stage=future) if s.stage==old.stage else s for s in cat.subjects),tuple(o for o in cat.offers if o.subject.stage!=old.stage))
        views=tuple(replace(v,obligations=tuple(replace(o,data=remap_data(o.data)) for o in v.obligations)) for v in views)
        plan=compiler.compile(brief,cat,base,views)
        self.assertFalse(plan.costs.complete_bound);self.assertEqual(plan.costs.unknown_stage_ids,('master',))
        self.assertTrue(plan.stage_acquisition_planned('source'));self.assertFalse(plan.stage_acquisition_planned('master'))
        report=checker.check(plan,descriptors(cat));self.assertTrue(dict(report.stage_coverage)['source'])
        self.assertFalse(report.described_production_covered);self.assertEqual(report.pending_stage_ids,('master',))

    def test_budget_preflight_and_config_override_change_behavior(self):
        class Tiny(ObservationPlanningConfig):
            def get_options(self):return replace(ObservationPlanningOptions(),max_retained_bytes=1)
        compiler,_=self.services(Tiny)
        with self.assertRaisesRegex(ValueError,'budget exceeded'):compiler.compile(*case_input(CASES[1]))
        class Focus(ObservationPolicy):
            def scratch(self,brief):return (ProductionView.INTERNALS,)
        class Config(ObservationPlanningConfig):
            def get_policy_class(self):return Focus
        compiler,_=self.services(Config)
        plan=compiler.compile(*case_input(CASES[1]),acquisition_intent=AcquisitionIntent.SCRATCH_ONLY)
        self.assertEqual(plan.render_views,(ProductionView.INTERNALS,))
        self.assertEqual(plan.acquisition_views,(ProductionView.INTERNALS,))

    def test_frozen_typed_data_and_stage_dag_validation(self):
        brief,cat,base,views=case_input(CASES[1])
        with self.assertRaises(FrozenInstanceError):brief.physical_environment=False
        with self.assertRaisesRegex(ValueError,'Duplicate'):replace(cat,stages=(*cat.stages,cat.stages[0]))
        cycle=replace(cat.stages[0],parents=(cat.stages[1].stage,))
        with self.assertRaisesRegex(ValueError,'cycle'):replace(cat,stages=(cycle,*cat.stages[1:]))
        with self.assertRaises(ValueError):ObservationWindow(0,10,True,('FC',))
        with self.assertRaises(ValueError):replace(brief,participants=())
        # Objective can be composed outside six preset conveniences.
        experiment=replace(brief,objective=ProductionObjective.ENVIRONMENT,preset=None,
                           participants=tuple(MusicalParticipant('p'+str(i),('i'+str(i),)) for i in range(4)))
        self.assertEqual(len(experiment.participants),4)

    def test_shared_ancestry_is_bounded_and_transitive_lineage_is_checked(self):
        compiler,checker=self.services();brief,cat,base,views=case_input(CASES[3]);stages=list(cat.stages)
        prior=[cat.stages[0].stage]
        for i in range(48):
            stage=StageIdentity('chain-'+str(i),ObservationStageKind.MIX,identity(('chain',i)))
            stages.append(StageSelection(stage,tuple(prior[-2:])))
            prior.append(stage)
        variant=next(s for s in stages if s.stage.id=='capture-b')
        stages[stages.index(variant)]=replace(variant,parents=(prior[-1],))
        expanded=replace(cat,stages=tuple(stages))
        plan=compiler.compile(brief,expanded,base,views)
        old=descriptors(cat);report=checker.check(plan,old)
        # Every downstream commitment changed despite unchanged leaf port names.
        self.assertFalse(report.described_production_covered)
        self.assertTrue(dict(report.stage_coverage)['source'])
        self.assertNotEqual(dict(cat.lineage_ids)['capture-b'],dict(expanded.lineage_ids)['capture-b'])

    def test_scratch_promotion_and_distinct_metrics_sharing_one_acquisition(self):
        compiler,checker=self.services();brief,cat,base,views=case_input(CASES[1])
        scratch=compiler.compile(brief,cat,base,views,acquisition_intent=AcquisitionIntent.SCRATCH_ONLY)
        acquired={a.id for a in scratch.acquisitions}
        inventory=tuple(e for e in descriptors(cat) if e.acquisition.id in acquired)
        release=compiler.compile(brief,cat,base,views,render_mode=RenderMode.RELEASE)
        self.assertTrue(checker.check(scratch,inventory).described_obligations_covered)
        self.assertFalse(checker.check(release,inventory).described_production_covered)
        listening=next(v for v in views if v.view is ProductionView.LISTENING)
        raw=listening.obligations[0].data.inputs[0]
        mid=replace(raw,window=replace(raw.window,start=256,stop=512))
        extra=ObservationObligation('mid-window',MetricRequirement(MetricKind.LEVELS,(mid,),128))
        views=tuple(replace(v,obligations=(*v.obligations,extra)) if v is listening else v for v in views)
        plan=compiler.compile(brief,cat,base,views)
        rows=[p for p in plan.obligations if p.obligation.id in ('output-levels','output-spectrum','mid-window')]
        self.assertEqual(len(rows),3)
        self.assertEqual(len({p.fulfillment.acquisitions for p in rows}),1)
        self.assertEqual(plan.costs.known_analysis_sample_visits,16896)
        self.assertEqual(len({p.obligation.data for p in rows}),3)

    def test_direct_metric_observer_work_and_all_budget_categories(self):
        args=case_input(CASES[1]);brief,cat,base,views=args
        listening=next(v for v in views if v.view is ProductionView.LISTENING)
        data=listening.obligations[0].data
        direct=AcquisitionSpec('direct-levels',data,ObservationTimeline(24000))
        cat=replace(cat,offers=(*cat.offers,direct))
        views=tuple(replace(v,obligations=(v.obligations[0],)) if v is listening else v for v in views)
        compiler,_=self.services();plan=compiler.compile(brief,cat,base,views)
        self.assertEqual(plan.costs.known_analysis_sample_visits,0)
        self.assertGreater(plan.costs.known_acquisition_sample_visits,0)
        for field in ('max_retained_bytes','max_temporary_bytes','max_working_bytes','max_records','max_acquisition_sample_visits','max_offers','max_obligations'):
            with self.subTest(limit=field):
                class Tiny(ObservationPlanningConfig):
                    def get_options(self):return replace(ObservationPlanningOptions(),**{field:1})
                bounded,_=self.services(Tiny)
                with self.assertRaisesRegex(ValueError,'budget|limit'):bounded.compile(brief,cat,base,views)

    def test_inapplicable_is_production_semantics_not_missing_data(self):
        compiler,checker=self.services();brief,cat,base,views=case_input(CASES[1])
        cat=replace(cat,stages=tuple(s for s in cat.stages if s.stage.kind is not ObservationStageKind.MASTER),
                    subjects=tuple(s for s in cat.subjects if s.stage.kind is not ObservationStageKind.MASTER),
                    offers=tuple(a for a in cat.offers if a.subject.stage.kind is not ObservationStageKind.MASTER))
        output=SampleRequirement(replace(next(s for s in cat.subjects if s.stage.kind is ObservationStageKind.MIX),port='out'),ObservationWindow(0,1000,24000,('FC',)))
        # Use a declared stream endpoint, not the routing-snapshot subject.
        output=replace(output,subject=replace(output.subject,port='out'))
        cat=replace(cat,subjects=(*cat.subjects,output.subject),offers=(*cat.offers,AcquisitionSpec('mix-output',output,ObservationTimeline(24000))))
        brief=replace(brief,physical_environment=False,output_stage='mix')
        views=tuple(replace(v,obligations=(ObservationObligation('mix-output-view',output),)) if v.view is ProductionView.LISTENING else v for v in views if v.view not in (ProductionView.MASTERING,ProductionView.ENVIRONMENT))
        plan=compiler.compile(brief,cat,base,views)
        self.assertEqual({v for v,_ in plan.inapplicable},{ProductionView.MASTERING,ProductionView.ENVIRONMENT})
        self.assertFalse(checker.check(plan,()).described_production_covered)
