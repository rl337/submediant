"""Source/card/release workflows, filesystem boundaries and the ownership round trip."""
from dataclasses import replace
from pathlib import Path
import json
import tempfile
import unittest
from unittest.mock import patch
import wave
import zlib,struct
from pyiv import get_injector
from submediant.production_project import ProductionProjectService,ProductionProjectConfig,file_hash,read_json
from submediant.production_project_model import ProjectWorkspace,ProjectFile,ProjectCard,CardSection,CardExperiment,CardMedia,ProjectPublication,ProjectRelocation,MANIFEST
from submediant.production_project_cards import ProductionProjectCards
from submediant.production_handoff import Artifact,ArtifactKey,ArtifactClock,CoordinateFrame,Handoff

ROOT=Path(__file__).resolve().parents[1]


def png(path):
    def chunk(name,data):return struct.pack('>I',len(data))+name+data+struct.pack('>I',zlib.crc32(name+data))
    path.write_bytes(b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',1,1,8,2,0,0,0))+chunk(b'IDAT',zlib.compress(b'\x00\x00\x00\x00'))+chunk(b'IEND',b''))


def audio(path):
    with wave.open(str(path),'wb') as f:f.setnchannels(1);f.setsampwidth(2);f.setframerate(8000);f.writeframes(bytes(16000))


class ProductionProjectsTests(unittest.TestCase):
    def setUp(self):
        (ROOT/'build').mkdir(exist_ok=True)
        self.temp=tempfile.TemporaryDirectory(dir=ROOT/'build',prefix='project-tests-')
        self.root=Path(self.temp.name);self.service=ProductionProjectService(ProjectWorkspace(self.root))
        self.service.initialize('study','Study','Original Author','study')
        self.project=self.root/'local-music/productions/study'
    def tearDown(self):self.temp.cleanup()
    def write(self,project,path=None):
        (Path(path or self.project)/MANIFEST).write_text(json.dumps(project.to_dict(),indent=2)+'\n')
    def prepared(self):
        audio(self.project/'assets/preview.wav');png(self.project/'assets/plot.png')
        self.service.track(self.project,'assets/preview.wav','original-recording','MIT');self.service.track(self.project,'assets/plot.png','artwork','MIT')
        p=self.service.load(self.project)[2]
        p=replace(p,licenses=(('software','MIT'),('artwork','MIT')),files=tuple(replace(f,license='MIT') for f in p.files),card=ProjectCard(p.card.permalink,'A deliberately public summary.',(CardSection('notes','Production notes',('Owned work.',)),CardSection('experiments','Experiments',(),kind='experiments')),(CardExperiment('Test','One attempt','One result','Authored test fixture.'),),(CardMedia('preview','audio','assets/preview.wav','One-second preview','No normalization.','notes'),CardMedia('plot','image','assets/plot.png','One-pixel fixture','Test image, not a scientific claim.','notes'))),publication=ProjectPublication(True,'Reviewed selected source, licensing, card text and metadata closure.',tuple(f.path for f in p.files)),relocation=ProjectRelocation(True,'Fixture uses only relative paths.'))
        self.write(p);return p
    def test_init_discovery_and_config_override(self):
        self.assertTrue(self.service.validate(self.project)['valid'])
        self.assertEqual(self.service.discover()[0]['visibility'],'private')
        self.assertFalse((self.root/'.git').exists())
        class Alternate(ProductionProjectService):pass
        outer=self
        class Config(ProductionProjectConfig):
            def get_workspace(self):return ProjectWorkspace(outer.root)
            def get_service_class(self):return Alternate
        injected=get_injector(Config()).inject(ProductionProjectService)
        self.assertIsInstance(injected,Alternate)
        self.assertEqual(injected.discover(),self.service.discover())
    def test_card_and_public_snapshot_use_same_data_and_exclude_private_sources(self):
        project=self.prepared()
        (self.project/'notes/private.txt').write_text('do not disclose')
        self.service.track(self.project,'notes/private.txt','working-notes','private')
        p=self.service.load(self.project)[2];self.write(replace(p,publication=project.publication))
        cards=ProductionProjectCards(self.service.workspace,self.service)
        first=self.root/'build/private-card';result=cards.prepare(self.project,first,strict=True)
        self.assertTrue(result['ready']);self.assertIn('preload="none"',(first/'card.html').read_text())
        plan=self.service.plan_transfer(self.project,'public')
        self.assertTrue(plan['can_transfer'],plan['blockers']);self.assertIn('notes/private.txt',plan['excluded'])
        transfer=self.service.apply_transfer(self.project,'public',plan['digest']);public=Path(transfer['destination'])
        self.assertTrue((self.project/'notes/private.txt').exists());self.assertFalse((public/'notes/private.txt').exists())
        self.assertNotIn('private.txt',(public/MANIFEST).read_text());self.assertTrue(self.service.validate(public,True)['valid'])
        second=self.root/'build/public-card';cards.prepare(public,second,strict=True,public=True)
        self.assertEqual((first/'fragment.html').read_bytes(),(second/'fragment.html').read_bytes())
        self.assertEqual(len(self.service.discover()),2)
    def test_public_to_private_is_a_copy_and_preserves_release(self):
        self.prepared();plan=self.service.plan_transfer(self.project,'public');public=Path(self.service.apply_transfer(self.project,'public',plan['digest'])['destination'])
        self.project.rename(self.project.with_name('working-original'))
        plan=self.service.plan_transfer(public,'private');self.assertTrue(plan['can_transfer'])
        result=self.service.apply_transfer(public,'private',plan['digest'])
        self.assertTrue((public/MANIFEST).exists());self.assertTrue(Path(result['destination']).is_dir())
    def test_review_and_stale_plan_and_collision_fail_closed(self):
        self.assertFalse(self.service.plan_transfer(self.project,'public')['can_transfer'])
        self.prepared();plan=self.service.plan_transfer(self.project,'public')
        (self.project/'assets/preview.wav').write_bytes(b'changed')
        with self.assertRaisesRegex(ValueError,'plan changed'):self.service.apply_transfer(self.project,'public',plan['digest'])
        self.assertFalse((self.root/'examples/productions/study').exists())
    def test_path_link_and_hash_errors(self):
        self.prepared();(self.project/'assets/plot.png').unlink();(self.project/'assets/plot.png').symlink_to(self.project/'README.md')
        self.assertFalse(self.service.validate(self.project)['valid'])
        for path in ['../outside','.git/config','notes/../../outside']:
            with self.subTest(path=path),self.assertRaises(ValueError):self.service.track(self.project,path,'source','MIT')
    def test_interrupted_snapshot_recovery_preserves_source_and_edited_destinations(self):
        self.prepared();plan=self.service.plan_transfer(self.project,'public');destination=self.root/plan['destination']
        from submediant import production_project as module
        real=module.write_new
        def failure(path,value):
            if path.name=='descriptor.json':raise OSError('interrupt before descriptor commit')
            return real(path,value)
        with patch.object(module,'write_new',side_effect=failure),self.assertRaises(OSError):self.service.apply_transfer(self.project,'public',plan['digest'])
        self.assertTrue(self.service.validate(self.project)['valid']);self.assertTrue((destination/'.project-pending.json').exists())
        (destination/'unrelated.txt').write_text('manual work')
        with self.assertRaisesRegex(ValueError,'unrelated'):self.service.recover(destination)
        (destination/'unrelated.txt').unlink()
        self.assertEqual(self.service.recover(destination)['status'],'incomplete_snapshot_discarded')
        self.assertFalse(destination.exists());self.assertTrue(self.project.exists())
    def test_incomplete_card_is_labelled_and_public_preparation_fails(self):
        cards=ProductionProjectCards(self.service.workspace,self.service)
        report=cards.prepare(self.project,self.root/'build/draft')
        self.assertFalse(report['ready']);self.assertIn('Incomplete card preview',(self.root/'build/draft/card.html').read_text())
        with self.assertRaises(ValueError):cards.prepare(self.project,self.root/'build/release',public=True)
    def test_score_to_scene_to_mix_receipts_and_offline_validation(self):
        score_file=self.project/'scores/score.json';score_file.write_text('{"authored": true}')
        clock=ArtifactClock('study',(48000,1),0,48000)
        score=Artifact.from_dict(self.service.record_artifact(self.project,'scores/score.json','score','score-v1','score','test/1',clock=clock))
        source=self.root/'build/score.json';self.service.export_handoff(self.project,source,['score'])
        foreign=self.root/'build/foreign';foreign.mkdir();(foreign/'camera.json').write_text('{"camera": true}')
        camera=Artifact(ArtifactKey('waxworks','visual-study','film-v1','camera',file_hash(foreign/'camera.json')),'camera.json','camera','test/1',(score.key,),ArtifactClock('study',(24,1),1,24),CoordinateFrame('metres','right-handed-z-up',(1,0,0,0,0,1,0,0,0,0,1,0,0,0,0,1)))
        handoff=self.root/'build/scene.json';handoff.write_text(json.dumps(Handoff((camera.key,),(score,camera)).to_dict()))
        verified=self.service.verify_handoff(handoff,foreign)
        receipt=self.service.consume_handoff(self.project,handoff,foreign,verified['sha256'])
        self.assertEqual(receipt['ancestry_only_records'],1)
        output=self.root/'build/mix.wav';audio(output)
        mix=Artifact.from_dict(self.service.record_artifact(self.project,'mix.wav','mix','mix-v1','audio','audio/wav',parents=(score.key,camera.key),clock=ArtifactClock('study',(8000,1),0,8000),storage='build'))
        graph=self.service.graph(self.project,['mix']);self.assertEqual(len(graph.artifacts),3);graph.validate()
        (foreign/'camera.json').unlink()  # Saved receipt remains valid offline.
        self.assertTrue(self.service.validate(self.project)['valid'])
        local=self.project/read_json(self.project/receipt['receipt'])['payloads'][0]['path']
        current=self.service.load(self.project)[2]
        self.write(replace(current,files=tuple(f for f in current.files if f.path!=local.relative_to(self.project).as_posix())))
        self.assertFalse(self.service.validate(self.project)['valid'])
        self.write(current);local.write_bytes(b'corrupt')
        self.assertFalse(self.service.validate(self.project)['valid'])
    def test_source_change_and_destination_race_preserve_manual_work(self):
        self.prepared()
        from submediant import production_project as module
        for race in ('source','destination'):
            with self.subTest(race=race):
                plan=self.service.plan_transfer(self.project,'public')
                destination=self.root/plan['destination'];original=module.shutil.copyfileobj;fired=False
                source=self.project/'assets/preview.wav';original_bytes=source.read_bytes()
                def copy_then_race(a,b,*args):
                    nonlocal fired
                    original(a,b,*args)
                    if not fired:
                        fired=True
                        if race=='source':source.write_bytes(b'changed during staging')
                        else:
                            destination.mkdir(parents=True);(destination/'manual.txt').write_text('preserve')
                with patch.object(module.shutil,'copyfileobj',side_effect=copy_then_race),self.assertRaises((ValueError,FileExistsError)):
                    self.service.apply_transfer(self.project,'public',plan['digest'])
                self.assertFalse((destination/MANIFEST).exists())
                if race=='destination':self.assertEqual((destination/'manual.txt').read_text(),'preserve')
                else:
                    self.assertFalse(destination.exists());source.write_bytes(original_bytes)
    def test_adopt_preserves_source_bytes_and_rejects_duplicate_registration(self):
        folder=self.root/'examples/legacy';folder.mkdir(parents=True);source=folder/'score.json';source.write_text('{"original":true}')
        before=source.read_bytes()
        report=self.service.adopt(folder,'legacy','Legacy','Author','study','source-v1',['score.json'],[('scores','score.json')],'MIT')
        self.assertTrue(report['valid']);self.assertEqual(source.read_bytes(),before)
        self.assertFalse(self.service.plan_transfer(folder,'private')['can_transfer'])
        with self.assertRaises(ValueError):self.service.adopt(folder,'legacy','Legacy','Author','study','source-v1',['score.json'])
    def test_riverbed_real_adapter_and_one_frame_retiming_rejection(self):
        from submediant.production_waxworks_adapter import adapt_waxworks
        service=ProductionProjectService(ProjectWorkspace(ROOT));project=ROOT/'examples/foley/riverbed'
        score=self.root/'build/riverbed-score.json';service.export_handoff(project,score,['score-v4/score'])
        output=self.root/'build/riverbed-adapted.json'
        args=(service,project,'riverbed-resonance','accepted-film-v1','data/camera.json','data/layout.json','data/contacts.json',score,project)
        result=adapt_waxworks(*args,output)
        actual=Handoff.from_dict(read_json(output));expected=Handoff.from_dict(read_json(project/'editions/handoffs/accepted-film-v1/handoff.json'))
        normalized=replace(actual,artifacts=tuple(replace(a,path=a.path.removeprefix('data/')) if a.key.producer=='waxworks' else a for a in actual.artifacts))
        self.assertEqual(normalized,expected);self.assertEqual(result['picture_frames'],216*24)
        # Copy only the native exports, then make a one-frame timing error.
        foreign=self.root/'build/retimed';(foreign/'data').mkdir(parents=True)
        for name in ('camera','layout','contacts'):(foreign/f'data/{name}.json').write_bytes((project/f'data/{name}.json').read_bytes())
        contacts=read_json(foreign/'data/contacts.json');contacts[0]['impactFrame']+=1
        (foreign/'data/contacts.json').write_text(json.dumps(contacts))
        with self.assertRaisesRegex(ValueError,'retime'):
            adapt_waxworks(service,foreign,*args[2:],self.root/'build/retimed-handoff.json')

    def test_completed_descriptor_is_atomic_and_recoverable(self):
        self.prepared();plan=self.service.plan_transfer(self.project,'public');destination=self.root/plan['destination']
        from submediant import production_project as module
        real=module.os.link
        def crash_after_commit(source,target):
            real(source,target);raise OSError('crash after atomic commit')
        with patch.object(module.os,'link',side_effect=crash_after_commit),self.assertRaises(OSError):
            self.service.apply_transfer(self.project,'public',plan['digest'])
        self.assertEqual(read_json(destination/MANIFEST),plan['public_metadata'])
        self.assertEqual(self.service.recover(destination)['status'],'completed_snapshot_preserved')
        self.assertTrue(self.service.validate(destination,True)['valid'])
    def test_foreign_prepared_media_cannot_claim_another_project(self):
        self.prepared();foreign=self.root/'build/foreign-media';foreign.mkdir(parents=True)
        for name in ('preview.wav','plot.png'):(foreign/name).write_bytes((self.project/'assets'/name).read_bytes())
        p=self.service.load(self.project)[2];self.write(replace(p,card=replace(p.card,media=tuple(replace(m,asset=Path(m.asset).name) for m in p.card.media))))
        manifest=dict(productionId='different',edition=p.edition,permalink=p.card.permalink,files={n:dict(sha256=file_hash(foreign/n)) for n in ('preview.wav','plot.png')})
        (foreign/'manifest.json').write_text(json.dumps(manifest))
        with self.assertRaisesRegex(ValueError,'another project'):
            ProductionProjectCards(self.service.workspace,self.service).prepare(self.project,self.root/'build/foreign-card',foreign,public=True)

    def test_cross_filesystem_transfer_is_blocked_before_writing(self):
        self.prepared()
        with patch('submediant.production_project.filesystem_device',side_effect=(1,2)):
            plan=self.service.plan_transfer(self.project,'public')
        self.assertFalse(plan['can_transfer']);self.assertTrue(any('filesystem' in b for b in plan['blockers']))
        self.assertFalse((self.root/'examples/productions/study').exists())
    def test_cli_dispatch_and_invalid_clock_do_not_commit(self):
        from contextlib import redirect_stdout,redirect_stderr
        import io
        from submediant.cli import main
        with redirect_stdout(io.StringIO()),redirect_stderr(io.StringIO()):
            self.assertEqual(main(['projects','--root',str(self.root),'validate',str(self.project)]),0)
            self.assertEqual(main(['projects','--root',str(self.root),'validate','../escape']),2)
        source=self.project/'scores/score.json';source.write_text('{}')
        a=Artifact.from_dict(self.service.record_artifact(self.project,'scores/score.json','score','v1','score','test/1',clock=ArtifactClock('timeline',(1,1),0,1)))
        descriptor=(self.project/MANIFEST).read_bytes()
        with self.assertRaisesRegex(ValueError,'does not cover'):
            self.service.record_artifact(self.project,'scores/score.json','score','v2','score','test/1',parents=(a.key,),clock=ArtifactClock('timeline',(1,1),0,2))
        self.assertEqual((self.project/MANIFEST).read_bytes(),descriptor)
        self.assertFalse((self.project/'editions/v2').exists())
        self.assertFalse((self.root/'.git').exists())

    def test_mutable_input_collections_do_not_change_decoded_project(self):
        project=self.prepared();data=project.to_dict()
        decoded=type(project).from_dict(data)
        data['card']['sections'][0]['text'][0]='mutated';data['publication']['files'].clear()
        self.assertEqual(decoded,project)


if __name__=='__main__':unittest.main()
