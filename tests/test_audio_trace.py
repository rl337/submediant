"""Deterministic synthetic graph, pins, timeline placement and trace tests."""
import copy
from hashlib import sha256
import struct
import unittest

import numpy as np

from submediant import RenderTrace, render_asset, render_recipe, replay
from submediant.sequence import canonical_hash, js_round
from submediant.wiggle_vm import normalize_recipe


def asset(manifest):
    return dict(manifest, manifestHash=canonical_hash(manifest))


def wiggle(id_, recipe):
    recipe = normalize_recipe(recipe)
    return asset(dict(id=id_, kind="Wiggle", schemaVersion=2, rendererVersion=recipe["engine"],
                      recipe=recipe, recipeHash=canonical_hash(recipe)))


def wav(samples):
    data = np.asarray(samples,dtype="<i2").tobytes()
    return struct.pack("<4sI4s4sIHHIIHH4sI", b"RIFF",36+len(data),b"WAVE",b"fmt ",16,
                       1,1,24000,48000,2,16,b"data",len(data))+data


def sequence_fixture():
    recipe = dict(version=1, engine="wiggle-vm-v1", kind="sound", output="tone", nodes=[
        dict(id="tone",op="square",params=dict(durationMs=2,amplitudeMilli=1000,frequencyMilliHz=1000),inputs={})])
    tone = wiggle("tone-asset",recipe)
    link = dict(sourceId=tone["id"],sourceManifestHash=tone["manifestHash"],
                offsetMs=1,trimStartMs=1,trimEndMs=None,gainMilli=1000,weightBps=10000)
    patch = asset(dict(id="patch",kind="Soundscape",schemaVersion=1,rendererVersion="wiggle-pcm-v1",tracks=[link]))
    room = normalize_recipe(dict(version=1,engine="wiggle-vm-v1",kind="filter",output="input",nodes=[
        dict(id="input",op="input",params=dict(name="dry",maxDurationMs=10),inputs={})]))
    events = [
        dict(bus="music",bundle="rack",rootId="patch",offsetFrames=at,
             trimStartFrames=0,trimEndFrames=None,gainMode="ratio",gain=0.25)
        for at in (24,48)
    ]
    expected = np.zeros(140, dtype=np.int16)
    expected[48:96] = 8192
    return dict(format="submediant.wiggle-sequence",version=1,sampleRate=24000,frames=140,outputFrames=140,
                assets={"rack":[tone,patch]},roomRecipe=room,events=events,
                drumGain=1,masterGain=1,roomWindowFrames=60,roomPrerollFrames=20,
                expectedWavSha256=sha256(wav(expected)).hexdigest()), expected


class AudioTraceTests(unittest.TestCase):
    def setUp(self):
        self.sequence, self.expected = sequence_fixture()

    def test_nested_event_placement_and_signal_trace(self):
        trace = RenderTrace(56,80,("rack","tone-asset"))
        untraced = replay(self.sequence)
        self.assertEqual(untraced, wav(self.expected))
        self.assertEqual(replay(self.sequence,trace=trace),untraced)
        np.testing.assert_array_equal(trace.signals["output"], self.expected[56:80])
        self.assertEqual([x["occurrence"] for x in trace.events],[0,1])
        self.assertEqual([(n.occurrence,n.start_frame,n.origin_frame,n.scope,len(n.samples))
                          for n in trace.nodes],[(0,56,24,(0,),16),(1,72,48,(0,),8)])
        self.assertEqual([n.source_offset_frames for n in trace.nodes],[32,24])
        self.assertTrue(all(not n.samples.flags.writeable for n in trace.nodes))
        self.assertTrue(all(int(n.samples[0])==32767 for n in trace.nodes))

    def test_room_clock_crosses_window_at_correct_sample(self):
        trace = RenderTrace(56,80,("room","room"))
        replay(self.sequence,trace=trace)
        self.assertEqual([(n.start_frame,n.origin_frame,len(n.samples)) for n in trace.nodes],
                         [(56,0,4),(60,40,20)])
        np.testing.assert_array_equal(trace.signals["room"], np.zeros(24))

    def test_tampered_recipe_and_rehashed_broken_pin(self):
        bundle=copy.deepcopy(self.sequence["assets"]["rack"])
        bundle[0]["recipe"]["nodes"][0]["params"]["durationMs"]=3
        with self.assertRaisesRegex(ValueError,"manifest hash mismatch"):
            render_asset("patch",bundle)
        bundle=copy.deepcopy(self.sequence["assets"]["rack"])
        patch=bundle[1]
        patch["tracks"][0]["sourceManifestHash"]="0"*64
        bundle[1]=asset({k:v for k,v in patch.items() if k!="manifestHash"})
        with self.assertRaisesRegex(ValueError,"Pinned audio source mismatch"):
            render_asset("patch",bundle)

    def test_rounding_and_duplicate_graph_ids(self):
        self.assertEqual(js_round(np.array([-2.5,-1.5,-0.5,0.5,1.5])).tolist(),[-2,-1,0,1,2])
        bad=copy.deepcopy(self.sequence["assets"]["rack"][0]["recipe"])
        bad["nodes"].append(bad["nodes"][0])
        with self.assertRaises(ValueError):
            render_recipe(bad)

    def test_trace_budget_and_bounds(self):
        cases=[(RenderTrace(56,141),"outside sequence"),(RenderTrace(56,80,sample_budget=1),"budget exceeded")]
        for trace, message in cases:
            with self.subTest(message=message):
                with self.assertRaisesRegex(ValueError,message):
                    replay(self.sequence,trace=trace)
