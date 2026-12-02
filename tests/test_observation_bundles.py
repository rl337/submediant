"""Durable stage publication, bounded independent reopening and failure ownership."""
from dataclasses import replace
from pathlib import Path
import json,tempfile,unittest
from unittest.mock import patch
import numpy as np
from submediant.component_model import ComponentDefinition,audio_out
from submediant.observation_snapshots import graph_document,ObservationEquipment
from submediant.observation_bundle import ObservationBundle,ObservationBundleConfig,ObservationBundleService,BorrowedObservationSamples,snapshot_text
from submediant.observation_bundle_model import ObservationProvenance
from submediant.observation_plan_model import *
from submediant.production_audio import file_hash
from submediant.production_storage import package_path
from pyiv import get_injector
from support.observation_plan_cases import case_input
from test_observation_planning import CASES


def body(kind):
    graph=graph_document((ObservationEquipment(ComponentDefinition('fixture','Synthetic IO fixture',(audio_out(),))),))
    return {SnapshotKind.GRAPH:dict(graph=graph),SnapshotKind.PARAMETERS:dict(parameters=[]),SnapshotKind.EVENTS:dict(events=[],rate=24000),
            SnapshotKind.CONTROL_STATE:dict(initial=[],events=[],rate=24000),SnapshotKind.GEOMETRY:dict(scene={}),SnapshotKind.ROUTING:dict(graph=graph),
            SnapshotKind.RECIPE:dict(graph=graph,settings={}),SnapshotKind.EDITORIAL:dict(title='Fixture',credits=[],notes='Synthetic test'),
            SnapshotKind.REFERENCE:dict(reference='fixture'),SnapshotKind.COMPARISON:dict(variants=[]),SnapshotKind.PROVENANCE:dict(source='fixture')}[kind]


def publish_fixture(bundle,inputs,plan,*,fail_stage=None):
    fragments=[]
    for stage in inputs.catalogue.stages:
        wanted=[a for a in plan.acquisitions if a.subject.stage==stage.stage]
        if not wanted:continue
        snapshots=[];signals=[]
        for a in wanted:
            if isinstance(a.data,SnapshotRequirement):snapshots.append((a.id,snapshot_text(a.data.kind,body(a.data.kind))))
            elif isinstance(a.data,SampleRequirement):
                w=a.data.window;values=np.sin(np.arange(w.frames)*.07)[:,None]*np.ones((1,len(w.channels)))
                signals.append((a.id,BorrowedObservationSamples(w,a.timeline,lambda start,stop,v=values,w=w:v[start-w.start:stop-w.start])))
            else:raise AssertionError('Fixture expects raw acquisitions')
        if fail_stage==stage.stage.id:snapshots=[(id,'broken') for id,_ in snapshots]
        fragments.append(bundle.append(stage.stage.id,snapshots=snapshots,signals=signals,execution_id=identity('execution'),audio_hash=identity('audio'),provenance=ObservationProvenance.DECLARED))
    return fragments


class ObservationBundleTests(unittest.TestCase):
    def make(self,root):
        inputs=ObservationPlanInputs(*case_input(CASES[1]));bundle=ObservationBundle(root/'observations');plan=bundle.create(inputs)
        return bundle,inputs,plan
    def test_roundtrip_closes_original_and_expires_readers(self):
        with tempfile.TemporaryDirectory() as tmp:
            bundle,inputs,plan=self.make(Path(tmp));publish_fixture(bundle,inputs,plan)
            with bundle.open() as reader:
                self.assertTrue(reader.bytes_verified);self.assertFalse(reader.qualified_producers)
                self.assertTrue(reader.logical_report.described_production_covered)
                raw=next(a for a in plan.acquisitions if isinstance(a.data,SampleRequirement))
                values=reader.read(raw.id,0,20);self.assertFalse(values.flags.writeable)
                self.assertIn('graph',reader.snapshot(next(a.id for a in plan.acquisitions if isinstance(a.data,SnapshotRequirement) and a.data.kind is SnapshotKind.GRAPH)))
            with self.assertRaises(ValueError):reader.read(raw.id,0,1)
    def test_corruption_and_shape_rejected_before_use(self):
        for corruption in ('bytes','shape','version','symlink'):
            with self.subTest(corruption=corruption),tempfile.TemporaryDirectory() as tmp:
                root=Path(tmp);bundle,inputs,plan=self.make(root);publish_fixture(bundle,inputs,plan)
                manifest=json.loads((bundle.path/'manifest.json').read_text())
                a=next(a for a in manifest['observations'] if a['encoding']=='float64-npy-v1');path=package_path(bundle.path,a['path'])
                if corruption=='bytes':path.write_bytes(b'corrupt')
                elif corruption=='shape':
                    np.save(path,np.zeros((1000000,2)));a['bytes']=path.stat().st_size
                elif corruption=='version':manifest['version']=9
                else:
                    other=root/'external';path.rename(other);path.symlink_to(other)
                (bundle.path/'manifest.json').write_text(json.dumps(manifest))
                with self.assertRaises((ValueError,OSError)):bundle.open()
    def test_failed_stage_keeps_prior_fragments_and_protected_inputs(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);bundle,inputs,plan=self.make(root)
            with self.assertRaises((ValueError,json.JSONDecodeError)):publish_fixture(bundle,inputs,plan,fail_stage='capture')
            index=json.loads((bundle.path/'manifest.json').read_text());self.assertEqual([f['stage'] for f in index['fragments']],['source'])
            self.assertFalse((bundle.path/'.pending.json').exists());self.assertFalse(list(bundle.path.glob('.stage-*')))
            with bundle.open() as reader:self.assertFalse(reader.logical_report.described_production_covered)
            with self.assertRaisesRegex(ValueError,'overlaps'):ObservationBundle(bundle.path/'nested').create(inputs,protected=(bundle.path,))
    def test_reader_never_calls_legacy_runtime_and_snapshots_are_private(self):
        with tempfile.TemporaryDirectory() as tmp:
            bundle,inputs,plan=self.make(Path(tmp));publish_fixture(bundle,inputs,plan)
            from submediant.equipment_studio import EquipmentStudio
            with patch.object(EquipmentStudio,'session',side_effect=AssertionError('session rebuilt')),patch('submediant.production_audio.runtime_identity',side_effect=AssertionError('legacy runtime gate')):
                with bundle.open() as reader:
                    raw=next(a for a in reader.index.observations if a.encoding=='float64-npy-v1')
                    before=reader.read(raw.acquisition_id,0,20).copy()
                    package_path(bundle.path,raw.path).write_bytes(b'changed after verification')
                    np.testing.assert_array_equal(reader.read(raw.acquisition_id,0,20),before)
    def test_interruption_after_artifact_publication_rolls_back_owned_paths(self):
        from submediant.production_storage import Publication
        with tempfile.TemporaryDirectory() as tmp:
            bundle,inputs,plan=self.make(Path(tmp));original=Publication.publish_file;calls=[]
            def fail(publication,source,path):
                original(publication,source,path);calls.append(path)
                if len(calls)==2:raise RuntimeError('interrupted after publish')
            with patch.object(Publication,'publish_file',fail),self.assertRaisesRegex(RuntimeError,'interrupted'):publish_fixture(bundle,inputs,plan)
            self.assertEqual(json.loads((bundle.path/'manifest.json').read_text())['observations'],[])
            self.assertFalse((bundle.path/'.pending.json').exists())
            self.assertFalse([p for p in (bundle.path/'artifacts').rglob('*') if p.is_file()])

    def test_import_distinct_paths_with_same_basename_preserves_both_payloads(self):
        from submediant.observation_bundle_model import ObservationFragment,ObservationBundleIndex
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);source,inputs,plan=self.make(root);publish_fixture(source,inputs,plan)
            index=ObservationBundleIndex.from_dict(json.loads((source.path/'manifest.json').read_text()))
            ref=index.fragments[0];fragment=ObservationFragment.from_dict(json.loads(package_path(source.path,ref.path).read_text()))
            renamed=[]
            for ordinal,item in enumerate(fragment.artifacts):
                destination=source.path/'artifacts'/('alias'+str(ordinal))/'same.json';destination.parent.mkdir();package_path(source.path,item.path).rename(destination)
                renamed.append(replace(item,path=str(destination.relative_to(source.path))))
            fragment=replace(fragment,artifacts=tuple(renamed));path=package_path(source.path,ref.path);path.write_text(json.dumps(fragment.to_dict()))
            changed=replace(ref,fragment_id=fragment.identity,sha256=file_hash(path))
            # This fixture imports only the source fragment; later fragments depend on
            # its previous identity and intentionally are outside this source index.
            index=replace(index,fragments=(changed,),observations=tuple(renamed));(source.path/'manifest.json').write_text(json.dumps(index.to_dict()))
            target=ObservationBundle(root/'target');target.create(inputs);target.import_stage(source.path,fragment.producer.stage.id)
            with target.open() as reader:self.assertTrue(reader.bytes_verified)
            for item in renamed:self.assertEqual(file_hash(package_path(target.path,item.path)),item.sha256)

    def test_import_requires_exact_stage_coverage_and_preserves_parent(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);source,inputs,plan=self.make(root);publish_fixture(source,inputs,plan)
            stage=next(s.stage for s in inputs.catalogue.stages if s.stage.id=='source')
            subject=ObservationSubject(stage,('probe',),'out')
            data=SampleRequirement(subject,ObservationWindow(0,16,24000,('probe',)))
            extra=AcquisitionSpec('extra-probe',data,ObservationTimeline(24000))
            requirement=ObservationObligation('extra-source',data,('visual_retained_observations',))
            catalogue=replace(inputs.catalogue,subjects=(*inputs.catalogue.subjects,subject),offers=(*inputs.catalogue.offers,extra))
            richer=replace(inputs,baseline=(*inputs.baseline,requirement),catalogue=catalogue)
            target=ObservationBundle(root/'target');target.create(richer)
            before=file_hash(source.path/'manifest.json')
            with self.assertRaisesRegex(ValueError,'coverage'):target.import_stage(source.path,'source')
            self.assertEqual(file_hash(source.path/'manifest.json'),before)
