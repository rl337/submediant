"""Qualify the five concrete gallery source definitions through durable replay."""
import copy,json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
import numpy as np
from pyiv import get_injector
from submediant import EquipmentStudio,EquipmentStudioDefinition,MusicalSong,PerformanceBinding
from submediant.room_capture import RoomScene,RoomCaptureConfig
from submediant.equipment_observations import EquipmentObservationConfig,EquipmentObservationRecorder
from submediant.observation_bundle import ObservationBundleService
from submediant.observation_views import RetainedEquipmentView
from submediant.component_model import SignalRef

ROOT=Path(__file__).resolve().parents[1]/'examples/performance/purpose-gallery'


def profile_fixture(case,device):
    path=ROOT/case;studio=json.loads((path/'studio.json').read_text());song=json.loads((path/'song.json').read_text());binding=json.loads((path/'binding.json').read_text())
    a=next(a for a in binding['assignments'] if a['device']==device);part=copy.deepcopy(next(p for p in song['parts'] if p['id']==a['part']))
    if part.get('notes'):part.pop('strums',None)
    for key in ('notes','events','strums'):
        if key not in part:continue
        event=part[key][0];part[key]=[event]
        if 'frame' in event:event['frame']=0
        else:event.update(startFrame=0,durationFrames=1000)
    song={k:v for k,v in song.items() if k!='phrases'};song.update(durationFrames=2400,parts=[part]);binding['assignments']=[a]
    src=next(d for d in studio['devices'] if d['id']==device)
    solo=json.loads((ROOT/'solo/studio.json').read_text());solo['devices'][0]=src
    mic=solo['devices'][1];mic['id']=device+'-mic';mic['arrivals']=[dict(id='test',source=[device,'out'],distanceM=1,angleDegrees=0)]
    solo['connections']=[dict(source=[mic['id'],'out'],target=['mix','uke'])];solo['emitters'][0]['source']=[device,'out']
    room=json.loads((ROOT/'solo/room.json').read_text());room['sources'][0]['source']=[device,'out'];room['microphones'][0]['id']=mic['id']
    scene=RoomScene.from_dict(room);definition=RoomCaptureConfig().compile(EquipmentStudioDefinition.from_dict(solo),scene)
    return EquipmentStudio(definition).session(MusicalSong.from_dict(song),PerformanceBinding.from_dict(binding)),scene


class PurposeGalleryProfileTests(unittest.TestCase):
    def test_concrete_profiles_have_exact_retained_output_and_zero_dsp_replay(self):
        for case,device in (('solo','uke'),('small','xylo'),('small','kit'),('large','marimba'),('medium','drums')):
            with self.subTest(device=device),tempfile.TemporaryDirectory() as tmp:
                root=Path(tmp);first,scene=profile_fixture(case,device)
                with first.export(root/'direct.wav') as result:
                    expected=result.signals[SignalRef((device,),'out')].read_slice(0,min(4000,result.frames));digest=result.wav_sha256
                    visible={r:result.signals[r].read_slice(0,min(2000,len(result.signals[r]))) for p in first.plan.layout.placements for r in p.element.signal_refs}
                second,scene=profile_fixture(case,device);injector=get_injector(EquipmentObservationConfig());rec=injector.inject(EquipmentObservationRecorder)
                prepared=rec.prepare(second,scene,extra_signals=tuple(visible));rec.record(second,prepared,root/'bundle',root/'recorded.wav')
                from submediant.equipment_dsp import EquipmentFactories
                with patch.object(EquipmentFactories,'factory_for',side_effect=AssertionError('DSP')),injector.inject(ObservationBundleService).open(root/'bundle') as reader:
                    self.assertTrue(reader.observation_data_ready);self.assertEqual(reader.fragments['mix'].audio_hash,digest)
                    view=RetainedEquipmentView.from_reader(reader,rate=24000)
                    np.testing.assert_array_equal(view.signals[SignalRef((device,),'out')][:len(expected)],expected)
                    self.assertGreater(float(np.max(np.abs(expected))),0)
                    for ref,values in visible.items():np.testing.assert_array_equal(view.signals[ref][:len(values)],values)

    def test_gallery_rejects_changed_audio_and_stale_recording_before_relabeling(self):
        import sys
        from types import SimpleNamespace
        from dataclasses import replace
        sys.path.insert(0,str(ROOT.parents[2]/'scripts'))
        import render_purpose_gallery as gallery
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);path=root/'solo';path.mkdir();session,scene=profile_fixture('solo','uke')
            injector=get_injector(gallery.configuration(str(ROOT.parents[2]/'build/recording-tools/ffmpeg'))());rec=injector.inject(EquipmentObservationRecorder)
            prepared=gallery.prepare_recording(rec,session,scene,preset=gallery.ProductionPreset.SOLO)
            rec.record(session,prepared,path/'observations',path/'performance.wav')
            manifest=dict(title='Tiny real recording',authoredInputs={str(p.relative_to(gallery.ROOT)):gallery.file_hash(p) for p in (ROOT/'solo').glob('*.json')})
            gallery.write_json(path/'recording.json',manifest);original_manifest=(path/'recording.json').read_bytes()
            # Same clock/extent, changed samples: fail before native geometry or FFmpeg.
            audio=path/'performance.wav';payload=bytearray(audio.read_bytes());payload[-1]^=1;audio.write_bytes(payload)
            with self.assertRaisesRegex(ValueError,'Selected audio differs'):
                gallery.render(gallery.CASES[0],root,SimpleNamespace(ffmpeg='must-not-run'))
            self.assertEqual((path/'recording.json').read_bytes(),original_manifest)
            # A changed source plan must not silently reuse the old bundle and
            # rewrite recording provenance, even with a previously valid WAV.
            other,scene=profile_fixture('solo','uke');part=other.song.parts[0]
            song=replace(other.song,parts=(replace(part,notes=(replace(part.notes[0],velocity=.1),)),))
            changed=EquipmentStudio(other.plan.effective_studio).session(song,other.binding)
            with patch.object(gallery,'session_for',return_value=(changed,scene)),self.assertRaisesRegex(ValueError,'different observation plan'):
                gallery.record(gallery.CASES[0],root,'must-not-run')
            self.assertEqual((path/'recording.json').read_bytes(),original_manifest)
