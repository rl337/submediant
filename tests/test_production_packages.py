"""PRD acceptance: retained captures, immutable revisions and recoverable outputs."""
from dataclasses import replace
import json
from pathlib import Path
import tempfile
import shutil
import unittest
from unittest.mock import patch
import wave
import numpy as np
from submediant.production import ProductionPackage,ProductionConfig
from submediant.production_model import MixRevision,BusLayout,Artifact
from submediant.production_storage import read_package,package_path,write_json,Publication
from submediant.production_audio import ProductionCapture,open_audio,file_hash
from submediant.master_meter import MeterOptions
from submediant.component_model import RATE,SignalRef
from submediant import EquipmentStudio,EquipmentStudioDefinition,MusicalSong,PerformanceBinding

ROOT=Path(__file__).resolve().parents[1]
FFMPEG=shutil.which('ffmpeg') or (str(ROOT/'build/recording-tools/ffmpeg') if (ROOT/'build/recording-tools/ffmpeg').is_file() else None)


class Config(ProductionConfig):
    def get_meter_options(self):return MeterOptions(str(FFMPEG))


def inputs(directory):
    # A short, explicit two-microphone recording: self-contained JSON inputs.
    song=dict(format='submediant.performance',version=1,title='Package fixture',sampleRate=RATE,durationFrames=RATE,
        parts=[dict(id='a',family='string',notes=[dict(id='note',startFrame=0,durationFrames=1000,pitch=64,velocity=.4,voice='string-1')])])
    studio=dict(format='submediant.equipment-studio',version=2,id='package-test',layoutStyle='tabletop',layoutWidth=3300,devices=[
        dict(id='a',label='Guitar',kind='simple-electric-guitar',showComponents=False),
        *[dict(id=id,label=id,kind='microphone',room='room',pattern='omni',lowCutHz=0,highCutHz=0,
            arrivals=[dict(id='a',source=['a','out'],distanceM=distance,angleDegrees=0)]) for id,distance in (('mic-a',1),('mic-b',2))],
        dict(id='mix',label='Console',kind='stereo-mixer',gain=.5,channels=[
            dict(id='a',label='A',gain=.4,left=1,right=.2,low=1.5,high=-.7,inputDb=2.1,trim=.9),dict(id='b',label='B',gain=.3,left=.2,right=1)])],
        connections=[dict(source=[m,'out'],target=['mix',c]) for m,c in (('mic-a','a'),('mic-b','b'))],
        emitters=[dict(source=['a','out'],room='room')],master=['mix','left'],masterRight=['mix','right'])
    binding=dict(format='submediant.binding',version=1,assignments=[dict(part='a',device='a')])
    result={}
    for role,data in (('song',song),('studio',studio),('binding',binding)):
        path=directory/(role+'.json');write_json(path,data);result[role]=path
    return result


@unittest.skipUnless(FFMPEG,'FFmpeg ebur128 is optional and unavailable')
class ProductionPackageTests(unittest.TestCase):
    def make(self,directory):
        source=inputs(directory);package=ProductionPackage(directory/'package',Config)
        recipe=package.initialize('test-production',**source)
        return package,recipe,source

    def test_closed_captures_console_parity_remix_and_rebuild(self):
        with tempfile.TemporaryDirectory() as tmp:
            package,recipe,source=self.make(Path(tmp));first=package.build()
            self.assertTrue(package.verify()['complete'])
            expected=EquipmentStudio(EquipmentStudioDefinition.load(source['studio'])).session(
                MusicalSong.load(source['song']),PerformanceBinding.load(source['binding'])).render()
            mixed=next(a for a in first.artifacts if a.role=='mix')
            actual=open_audio(package_path(package.path,mixed.path),mixed.frames,2)
            for i,side in enumerate(('left','right')):
                np.testing.assert_allclose(actual[:,i],expected.signals[SignalRef(('mix',),side)],atol=2e-12,rtol=0)
            listening=next(a for a in first.artifacts if a.role=='listening')
            with wave.open(str(package_path(package.path,listening.path)),'rb') as stream:
                self.assertEqual(stream.readframes(stream.getnframes()),expected.pcm.tobytes())
            new=replace(recipe.mixes[0],id='second-mix',strips=tuple(replace(s,sends=s.sends[::-1]) for s in recipe.mixes[0].strips))
            package.add_mix(new)
            with patch.object(ProductionCapture,'render',side_effect=AssertionError('capture ran')):
                second=package.build()
            self.assertEqual([a.sha256 for a in first.artifacts if a.role=='capture'],[a.sha256 for a in second.artifacts if a.role=='capture'])
            self.assertNotEqual(mixed.sha256,next(a.sha256 for a in second.artifacts if a.role=='mix' and a.subject==new.id))
            with self.assertRaisesRegex(ValueError,'immutable'):package.add_mix(replace(new,gain=.1))
            hashes={a.id:a.sha256 for a in second.artifacts}
            package.clean('mixes');self.assertFalse(package.verify()['complete'])
            with patch.object(ProductionCapture,'render',side_effect=AssertionError('capture ran')):rebuilt=package.build()
            self.assertEqual(hashes,{a.id:a.sha256 for a in rebuilt.artifacts})
            package.clean();rebuilt=package.build()
            self.assertEqual(hashes,{a.id:a.sha256 for a in rebuilt.artifacts})
            self.assertTrue(package.verify()['complete'])

    def test_overlapping_capture_and_mix_ids_cannot_modify_published_capture(self):
        with tempfile.TemporaryDirectory() as tmp:
            package,recipe,_=self.make(Path(tmp))
            package.add_mix(replace(recipe.mixes[0],id=recipe.tracks[0].id))
            first=package.build()
            self.assertTrue(package.verify()['complete'])
            expected={a.id:a.sha256 for a in first.artifacts}
            package.clean();second=package.build()
            self.assertEqual(expected,{a.id:a.sha256 for a in second.artifacts})
            self.assertTrue(package.verify()['complete'])

    def test_corruption_changed_inputs_lock_and_path_escape(self):
        with tempfile.TemporaryDirectory() as tmp:
            package,_,_=self.make(Path(tmp));manifest=package.build()
            a=manifest.artifacts[0];path=package_path(package.path,a.path);path.write_bytes(b'corrupt')
            self.assertEqual(package.verify()['artifacts'][0]['status'],'corrupt')
            with self.assertRaisesRegex(ValueError,'Corrupt'):package.build()
            package.clean();package.build()
            lock=package.path/'.production.lock';lock.write_text('busy')
            for operation in (package.build,package.verify,package.clean):
                with self.assertRaisesRegex(ValueError,'busy'):operation()
            lock.unlink()
            for bad in ('../outside','artifacts/../inputs/song.json','/absolute','artifacts//x'):
                with self.subTest(path=bad),self.assertRaises(ValueError):replace(a,path=bad)
            outside=Path(tmp)/'outside';outside.mkdir();link=package.path/'artifacts/escape';link.symlink_to(outside,target_is_directory=True)
            with self.assertRaisesRegex(ValueError,'symlink'):package_path(package.path,'artifacts/escape/file.npy')
            link.unlink()
            (package.path/'inputs/song.json').write_text('{}')
            with self.assertRaisesRegex(ValueError,'snapshot'):package.build()

    def test_failed_publication_preserves_previous_manifest_and_recovers(self):
        for boundary in ('file','commit','after-commit'):
            with self.subTest(boundary=boundary),tempfile.TemporaryDirectory() as tmp:
                package,recipe,_=self.make(Path(tmp));original=package.build()
                new=replace(recipe.mixes[0],id='new-mix',gain=.2);package.add_mix(new)
                manifest_bytes=(package.path/'manifest.json').read_bytes()
                original_commit=Publication.commit
                def after(self,manifest):original_commit(self,manifest);raise RuntimeError('after commit')
                target='publish_file' if boundary=='file' else 'commit'
                with patch.object(Publication,target,after if boundary=='after-commit' else unittest.mock.Mock(side_effect=RuntimeError('failure'))):
                    with self.assertRaises(RuntimeError):package.build()
                for a in original.artifacts:self.assertEqual(file_hash(package_path(package.path,a.path)),a.sha256)
                if boundary!='after-commit':self.assertEqual((package.path/'manifest.json').read_bytes(),manifest_bytes)
                self.assertFalse((package.path/'.pending.json').exists())
                self.assertTrue(package.build().artifacts)
                self.assertTrue(package.verify()['complete'])

    def test_orphan_recovery_removes_only_owned_uncommitted_outputs(self):
        with tempfile.TemporaryDirectory() as tmp:
            package,_,_=self.make(Path(tmp));package.build()
            unknown=package.path/'artifacts/user-file';unknown.write_text('retain')
            publication=Publication(package.path);source=publication.stage/'output.json';source.write_text('{}')
            publication.publish_file(source,'artifacts/measurement/orphan.json')
            self.assertTrue(package.verify()['complete'])
            self.assertFalse((package.path/'artifacts/measurement/orphan.json').exists())
            self.assertEqual(unknown.read_text(),'retain')
            package.clean();self.assertEqual(unknown.read_text(),'retain')

    def test_named_surround_routes_every_channel_explicitly(self):
        from submediant.production_audio import ProductionMixer,ProductionStripFactory
        from submediant.audio_component import BlockOptions
        from submediant.production_model import MixStrip
        from submediant.session_equipment import MixerChannel
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);source=root/'source.npy';np.save(source,np.array([1.,0.,0.]))
            artifact=Artifact('capture','track','capture','artifacts/a.npy',file_hash(source),('0'*64,),3,('mono',))
            sends=(.1,.2,.3,.4,.5,.6)
            mix=MixRevision('surround',BusLayout.SURROUND,(MixStrip('track',MixerChannel('strip','Strip'),sends),),1,(1,)*6)
            target=root/'mix.npy';frames=ProductionMixer(ProductionStripFactory(),BlockOptions(2)).render(mix,{'track':(artifact,source)},target)
            np.testing.assert_array_equal(open_audio(target,frames,6)[0],sends)
            from submediant.production import _listening
            preview=root/'preview.wav';_listening(preview,target,frames,BusLayout.SURROUND)
            with wave.open(str(preview)) as stream:self.assertEqual(stream.getnchannels(),6)
            raw=mix.to_dict();raw['strips'][0]['sends'][3]['channel']='FL'
            with self.assertRaises(ValueError):MixRevision.from_dict(raw)


if __name__=='__main__':unittest.main()
