"""Album data uses one reusable studio, preflighting every performance first."""
from hashlib import sha256
import json
from pathlib import Path
import tempfile
import unittest

from submediant.album import perform_album
from submediant.studio import Studio, StudioConfig, StudioDefinition, IncompatibleSongError
from submediant.sequence_execution import SequenceRenderer
from submediant.sequence import canonical_hash
from test_audio_trace import sequence_fixture, asset


class StudioAlbumTests(unittest.TestCase):
    def test_all_track_studios_are_checked_before_any_audio_execution(self):
        calls=[]
        class RecordingRenderer(SequenceRenderer):
            def render(self,*args,**kwargs):
                calls.append(True)
                return super().render(*args,**kwargs)
        class AlbumStudio(StudioConfig):
            def get_sequence_renderer_class(self): return RecordingRenderer
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);tracks=[]
            for i in range(2):
                song,_=sequence_fixture()
                if i:
                    tone=song['assets']['rack'][0]
                    tone['rendererVersion']=tone['recipe']['engine']='wiggle-vm-v2'
                    tone['recipeHash']=canonical_hash(tone['recipe'])
                    tone=asset({k:v for k,v in tone.items() if k!='manifestHash'})
                    song['assets']['rack'][0]=tone
                    composite=song['assets']['rack'][1]
                    composite['tracks'][0]['sourceManifestHash']=tone['manifestHash']
                    song['assets']['rack'][1]=asset({k:v for k,v in composite.items() if k!='manifestHash'})
                data=json.dumps(song).encode();(root/f'{i}.json').write_bytes(data)
                tracks.append(dict(id=str(i),slot=f'{i}',sequence=f'{i}.json',sequenceSha256=sha256(data).hexdigest(),
                                   wavSha256=song['expectedWavSha256'],frameCount=140,sideStartFrame=0))
            index=root/'album.json'
            index.write_text(json.dumps(dict(format='submediant.wiggle-album',version=1,sampleRate=24000,
                interTrackGapFrames=0,tracks=tracks,sides={'A':{'trackIds':['0'],'frames':140},'B':{'trackIds':['1'],'frames':140}})))
            from dataclasses import replace
            narrow=replace(StudioDefinition.wiggle(),engines=frozenset({'wiggle-vm-v1'}))
            with self.assertRaisesRegex(IncompatibleSongError,'wiggle-vm-v2'):
                perform_album(index,studio=Studio(narrow,AlbumStudio))
            self.assertEqual(calls,[])
            perform_album(index,studio=Studio(config_type=AlbumStudio))
            self.assertEqual(len(calls),2)

    def test_later_invalid_sound_role_prevents_all_album_execution(self):
        calls=[]
        class RecordingRenderer(SequenceRenderer):
            def render(self,*args,**kwargs):
                calls.append(True)
                return super().render(*args,**kwargs)
        class AlbumStudio(StudioConfig):
            def get_sequence_renderer_class(self): return RecordingRenderer
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);tracks=[]
            for i in range(2):
                song,_=sequence_fixture()
                if i:
                    recipe=song['roomRecipe']
                    patch=asset(dict(id='not-an-instrument',kind='Filter',schemaVersion=2,
                        rendererVersion=recipe['engine'],recipe=recipe,recipeHash=canonical_hash(recipe)))
                    song['assets']['rack'].append(patch);song['events'][0]['rootId']=patch['id']
                data=json.dumps(song).encode();(root/f'{i}.json').write_bytes(data)
                tracks.append(dict(id=str(i),slot=str(i),sequence=f'{i}.json',sequenceSha256=sha256(data).hexdigest(),
                    wavSha256=song['expectedWavSha256'],frameCount=140,sideStartFrame=0))
            index=root/'album.json';index.write_text(json.dumps(dict(format='submediant.wiggle-album',version=1,
                sampleRate=24000,interTrackGapFrames=0,tracks=tracks,
                sides={'A':{'trackIds':['0'],'frames':140},'B':{'trackIds':['1'],'frames':140}})))
            with self.assertRaisesRegex(ValueError,'sound source'):
                perform_album(index,studio=Studio(config_type=AlbumStudio))
            self.assertEqual(calls,[])

    def test_programmatic_album_sides_detach_mutable_input(self):
        from submediant.album_model import AlbumSide
        ids=['track'];side=AlbumSide('A',ids,140)
        ids.append('different-track')
        self.assertEqual(side.track_ids,('track',))
