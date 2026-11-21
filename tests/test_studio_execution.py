"""A reusable studio performs compatible typed song data in isolated sessions."""
from dataclasses import FrozenInstanceError, replace
import copy
import unittest

from submediant.song_model import SongData, GraphAsset, CompositeAsset
from submediant.studio import Studio, StudioConfig, StudioDefinition, IncompatibleSongError
from submediant.studio_instruments import GraphInstrument, RecipeRenderer
from test_audio_trace import asset, sequence_fixture, wav
from submediant.sequence import canonical_hash


class RecordingGraphInstrument(GraphInstrument):
    def __init__(self, recipes: RecipeRenderer):
        super().__init__(recipes)
        self.calls = 0

    def render(self, patch, library=()):
        self.calls += 1
        return super().render(patch, library)


class RecordingStudioConfig(StudioConfig):
    def get_graph_instrument_class(self):
        return RecordingGraphInstrument


class StudioExecutionTests(unittest.TestCase):
    def test_typed_data_is_immutable_and_detached_from_wire(self):
        raw, expected = sequence_fixture()
        song = SongData.from_dict(raw)
        self.assertIsInstance(song.bundles['rack'].assets['tone-asset'], GraphAsset)
        self.assertIsInstance(song.bundles['rack'].assets['patch'], CompositeAsset)
        raw['events'][0]['gain'] = 0
        with self.assertRaises((FrozenInstanceError, AttributeError)):
            song.events[0].gain.value = 0
        with self.assertRaises(TypeError):
            song.bundles['rack'] = None
        self.assertEqual(Studio().session(song).render_audio(), wav(expected))

    def test_same_studio_two_songs_uses_injected_instruments_and_fresh_state(self):
        raw, expected = sequence_fixture()
        studio = Studio(config_type=RecordingStudioConfig)
        a = studio.session(SongData.from_dict(raw))
        second = copy.deepcopy(raw); second['title'] = 'Another performance'
        b = studio.session(SongData.from_dict(second))
        self.assertIsNot(a.renderer.instruments.graph, b.renderer.instruments.graph)
        for session in (a, b):
            self.assertEqual(session.render_audio(), wav(expected))
            self.assertEqual(session.render_audio(), wav(expected))
            self.assertGreater(session.renderer.instruments.graph.calls, 0)

    def test_incompatibility_is_derived_from_song_and_rejected_before_execution(self):
        raw, _ = sequence_fixture()
        definition = replace(StudioDefinition.wiggle(), operations=frozenset({'sine','input'}))
        with self.assertRaisesRegex(IncompatibleSongError, 'square'):
            Studio(definition=definition).session(SongData.from_dict(raw))
        definition = replace(StudioDefinition.wiggle(), semantic_profile='unknown')
        with self.assertRaisesRegex(IncompatibleSongError, 'semantic'):
            Studio(definition=definition).session(SongData.from_dict(raw))

    def test_invalid_legacy_versions_are_rejected_at_the_document_boundary(self):
        for version in (True, False, 0, 3):
            raw, _ = sequence_fixture()
            record = raw['assets']['rack'][1]
            record['schemaVersion'] = version
            raw['assets']['rack'][1] = asset({k:v for k,v in record.items() if k!='manifestHash'})
            with self.subTest(version=version), self.assertRaises(ValueError):
                SongData.from_dict(raw)

    def test_cli_uses_selected_studio_and_preserves_source_paths(self):
        from pathlib import Path
        import tempfile,json
        from submediant.cli import main
        raw, expected=sequence_fixture()
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);source=root/'sequence.json';source.write_text(json.dumps(raw))
            before=source.read_bytes()
            self.assertEqual(main(['audio',str(source),str(source)]),2)
            self.assertEqual(source.read_bytes(),before)
            restricted=Studio(replace(StudioDefinition.wiggle(),operations=frozenset({'input'})))
            self.assertEqual(main(['audio',str(source),str(root/'out.wav')],studio=restricted),2)
            self.assertFalse((root/'out.wav').exists())
            self.assertEqual(main(['audio',str(source),str(root/'out.wav')],studio=Studio()),0)
            self.assertEqual((root/'out.wav').read_bytes(),wav(expected))

    def test_injected_instrument_cannot_bypass_approved_audio_verification(self):
        class SilentInstrument(GraphInstrument):
            def render(self,patch,library=()):
                return super().render(patch,library)*0
        class SilentStudio(StudioConfig):
            def get_graph_instrument_class(self): return SilentInstrument
        raw,_=sequence_fixture()
        with self.assertRaisesRegex(ValueError,'WAV SHA-256 mismatch'):
            Studio(config_type=SilentStudio).session(SongData.from_dict(raw)).render_audio()

    def test_imported_models_cannot_disagree_with_pins_or_presentation_data(self):
        from submediant.song_model import AssetBundle
        raw,_=sequence_fixture();song=SongData.from_dict(raw)
        pcm_record=asset(dict(id='pcm',kind='Wiggle',schemaVersion=1,rendererVersion='wiggle-pcm-v1',
                              audio=dict(sampleRate=24000,samples=[1,2,3])))
        pcm=AssetBundle.from_list([pcm_record]).assets['pcm']
        for change in (
            lambda: replace(pcm,samples=[1,2,9]),
            lambda: replace(song,master_gain=.5),
            lambda: replace(song.events[0],gain=type(song.events[0].gain)(.5)),
        ):
            with self.subTest(change=change),self.assertRaises(ValueError): change()

    def test_filter_patches_cannot_be_placed_as_sound_sources(self):
        raw,_=sequence_fixture()
        recipe=raw['roomRecipe']
        filter_patch=asset(dict(id='effect-only',kind='Filter',schemaVersion=2,rendererVersion=recipe['engine'],
                                recipe=recipe,recipeHash=canonical_hash(recipe)))
        raw['assets']['rack'].append(filter_patch)
        raw['events'][0]['rootId']='effect-only'
        with self.assertRaisesRegex(ValueError,'sound source'):
            Studio().session(SongData.from_dict(raw))

    def test_cli_protects_studio_descriptor_and_discovered_cover_aliases(self):
        from pathlib import Path
        import tempfile,json
        from submediant.cli import main
        raw,_=sequence_fixture()
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);source=root/'sequence.json';source.write_text(json.dumps(raw))
            descriptor=root/'studio.json'
            descriptor.write_text(json.dumps(dict(format='submediant.studio',version=1,id='test')))
            original=descriptor.read_bytes()
            for alias_kind in ('same','symlink','hardlink'):
                destination=descriptor if alias_kind=='same' else root/alias_kind
                if alias_kind=='symlink': destination.symlink_to(descriptor)
                if alias_kind=='hardlink': destination.hardlink_to(descriptor)
                with self.subTest(alias=alias_kind):
                    self.assertEqual(main(['audio',str(source),str(root/'out.wav'),
                        '--studio',str(descriptor),'--video',str(destination)]),2)
                    self.assertEqual(descriptor.read_bytes(),original)
                    self.assertFalse((root/'out.wav').exists())
            cover=root/'cover.png';cover.write_bytes(b'cover must survive')
            self.assertEqual(main(['video',str(source),str(cover)]),2)
            self.assertEqual(cover.read_bytes(),b'cover must survive')

    def test_output_aliases_resolve_missing_children_and_normalized_paths(self):
        from pathlib import Path
        import tempfile
        from submediant.output_paths import check_output_paths
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);real=root/'real';real.mkdir()
            link=root/'link';link.symlink_to(real,target_is_directory=True)
            for destination in (link/'new.wav',real/'..'/'real'/'new.wav'):
                with self.subTest(destination=destination),self.assertRaisesRegex(ValueError,'different files'):
                    check_output_paths([], [real/'new.wav',destination])
            self.assertFalse((real/'new.wav').exists())

    def test_programmatic_video_preserves_loaded_studio_descriptor(self):
        from pathlib import Path
        import tempfile,json
        from submediant.studio_video import VideoOptions
        raw,_=sequence_fixture()
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);descriptor=root/'studio.json'
            descriptor.write_text(json.dumps(dict(format='submediant.studio',version=1,id='test')))
            before=descriptor.read_bytes()
            session=Studio(StudioDefinition.load(descriptor)).session(SongData.from_dict(raw))
            with self.assertRaisesRegex(ValueError,'different files'):
                session.render_video(root/'out.wav',descriptor,VideoOptions())
            self.assertEqual(descriptor.read_bytes(),before)

    def test_audio_execution_needs_neither_pillow_nor_ffmpeg(self):
        import json,os,subprocess,sys,tempfile
        raw,expected=sequence_fixture()
        code='''
import json,sys
class NoVideoImports:
    def find_spec(self,fullname,path=None,target=None):
        if fullname=='PIL' or fullname.startswith('PIL.'):
            raise ImportError('Video dependency imported during audio-only execution')
sys.meta_path.insert(0,NoVideoImports())
from submediant import SongData,Studio
from hashlib import sha256
song=SongData.from_dict(json.loads(sys.argv[1]))
print(sha256(Studio().session(song).render_audio()).hexdigest())
assert 'PIL' not in sys.modules
'''
        with tempfile.TemporaryDirectory() as directory:
            result=subprocess.run([sys.executable,'-c',code,json.dumps(raw)],
                env=dict(os.environ,PATH=directory),capture_output=True,text=True,check=True)
        self.assertEqual(result.stdout.strip(),raw['expectedWavSha256'])

    def test_injected_encoder_failure_preserves_both_destinations(self):
        from pathlib import Path
        import tempfile
        from submediant.studio_video import VideoEncoder,VideoOptions
        class RejectingEncoder(VideoEncoder):
            def preflight(self): pass
            def start(self,command,*,stdin,stderr):
                raise RuntimeError('injected encoder rejected performance')
        class TestStudio(StudioConfig):
            def get_video_encoder_class(self): return RejectingEncoder
        raw,_=sequence_fixture()
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);audio=root/'song.wav';video=root/'song.mp4'
            audio.write_bytes(b'approved master');video.write_bytes(b'approved video')
            session=Studio(config_type=TestStudio).session(SongData.from_dict(raw))
            with self.assertRaisesRegex(RuntimeError,'injected encoder rejected'):
                session.render_video(audio,video,VideoOptions())
            self.assertEqual(audio.read_bytes(),b'approved master')
            self.assertEqual(video.read_bytes(),b'approved video')
            self.assertEqual(list(root.glob('.submediant-*')),[])
            self.assertEqual(session.render_audio(),Studio().session(SongData.from_dict(raw)).render_audio())

    def test_import_boundary_preserves_canonical_surrogate_asset_identifiers(self):
        from submediant.sequence import render_asset
        record=asset(dict(id='legacy-\ud800',kind='Wiggle',schemaVersion=1,rendererVersion='wiggle-pcm-v1',
                          audio=dict(sampleRate=24000,samples=[1,-1])))
        self.assertEqual(render_asset(record['id'],[record]).tolist(),[1,-1])

    def test_direct_asset_subtype_must_match_verified_wire_discriminator(self):
        from submediant.song_model import PcmAsset, snapshot
        raw,_=sequence_fixture();record=raw['assets']['rack'][0]
        record=dict(record,audio=dict(sampleRate=24000,samples=[1,-1]))
        record=asset({k:v for k,v in record.items() if k!='manifestHash'})
        with self.assertRaises(ValueError):
            PcmAsset(record['id'],record['manifestHash'],snapshot(record),[1,-1])

    def test_direct_typed_recipe_still_enforces_older_engine_contract(self):
        from submediant.song_model import Recipe
        record=dict(version=1,engine='wiggle-vm-v2',kind='sound',output='shift',nodes=[
            dict(id='source',op='sawtooth',params=dict(durationMs=2,amplitudeMilli=1000,
                frequencyMilliHz=6000000,phase=0),inputs={}),
            dict(id='shift',op='tune',params=dict(durationMs=1,semitones=12),inputs={'in':'source'})])
        with self.assertRaisesRegex(ValueError,'newer engine'):
            Recipe.from_normalized(record)

    def test_direct_models_reject_boolean_values_hidden_in_provenance(self):
        from submediant.song_model import GraphAsset,PcmAsset,RatioGain,snapshot
        raw,_=sequence_fixture();song=SongData.from_dict(raw)
        graph=song.bundles['rack'].assets['tone-asset']
        bool_recipe=graph.to_wire();bool_recipe['recipe']['version']=True
        bool_recipe['recipeHash']=canonical_hash(bool_recipe['recipe'])
        bool_recipe=asset({k:v for k,v in bool_recipe.items() if k!='manifestHash'})
        bool_pcm=asset(dict(id='pcm',kind='Wiggle',schemaVersion=1,rendererVersion='wiggle-pcm-v1',
            audio=dict(sampleRate=24000,samples=[True,-1])))
        event=song.events[0];bool_event=event.to_wire();bool_event['gain']=True
        for name,construct in (
            ('song-version',lambda:replace(song,provenance=snapshot(dict(raw,version=True)))),
            ('recipe-version',lambda:GraphAsset(graph.id,bool_recipe['manifestHash'],snapshot(bool_recipe),graph.recipe)),
            ('pcm-sample',lambda:PcmAsset('pcm',bool_pcm['manifestHash'],snapshot(bool_pcm),[1,-1])),
            ('event-gain',lambda:replace(event,gain=RatioGain(1),provenance=snapshot(bool_event))),
        ):
            with self.subTest(case=name),self.assertRaises(ValueError): construct()
