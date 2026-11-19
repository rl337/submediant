"""Check grouped source telemetry against the pinned Black Canal graph fixture."""
import gzip
import hashlib
import json
from pathlib import Path
import unittest

import numpy as np

from submediant import RenderTrace, replay
from submediant.instruments import harbor_visual_rig, instrument_groups


class InstrumentsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        path=Path(__file__).parent/'fixtures'/'black-canal.sequence.json.gz'
        cls.seq=json.loads(gzip.decompress(path.read_bytes()))
        cls.seq['visualRig']=harbor_visual_rig(cls.seq)
        cls.trace=RenderTrace(int(34.4*24000),int(40.5*24000))
        cls.wav=replay(cls.seq,trace=cls.trace)
        cls.groups={g.key:g for g in instrument_groups(cls.seq,cls.trace)}

    def test_named_kit_cards_are_active_in_original_fill(self):
        expected={'drum/'+key for key in ('kick','snare','high-tom','low-tom','closed-hat','open-hat','crash')}
        self.assertEqual({k for k,g in self.groups.items() if g.kind=='drum'},expected)
        for k in expected:
            g=self.groups[k]
            with self.subTest(k=k):
                self.assertGreater(g.peak(self.trace.start_frame,self.trace.stop_frame),0)
                self.assertTrue(g.node_labels)
                self.assertTrue(g.settings)
                self.assertTrue(all({'id','op','params','inputs'}==set(node) for node in g.settings))

                nodes=g.active_nodes(self.trace.start_frame,self.trace.stop_frame)
                self.assertTrue(nodes)
                self.assertTrue(all(n.bus=='drums' and n.bundle=='kit' for n in nodes))

    def test_quiet_rack_keeps_native_static_settings(self):
        muted=RenderTrace(self.trace.start_frame,self.trace.stop_frame,('room','room'))
        muted.begin(self.trace.stop_frame)
        muted.final_busses(output=np.zeros(self.trace.stop_frame))
        groups=instrument_groups(self.seq,muted)
        for g in (g for g in groups if g.kind=='drum'):
            self.assertTrue(g.settings)
            self.assertFalse(g.nodes)
            self.assertEqual(g.peak(self.trace.start_frame,self.trace.stop_frame),0)

    def test_music_taps_have_actual_bowed_graph_and_separate_kit(self):
        lead=self.groups['music/lead']
        self.assertGreater(lead.peak(self.trace.start_frame,self.trace.stop_frame),0)
        self.assertIn('Sawtooth oscillator',lead.node_labels)
        self.assertIn('Envelope',lead.node_labels)
        self.assertTrue(all(n.asset.startswith('harmony-phrase-') and n.bus=='music' for n in lead.nodes))
        self.assertTrue(any(n.node['op']=='sawtooth' and n.node['params']['frequencyMilliHz']>0 for n in lead.nodes))
        self.assertTrue(all(len(g.samples)==self.trace.stop_frame-self.trace.start_frame for g in self.groups.values()))
        self.assertFalse(lead.samples.flags.writeable)
        self.assertFalse(np.shares_memory(lead.samples,self.trace.signals['output']))
        self.assertEqual(hashlib.sha256(self.wav).hexdigest(),self.seq['expectedWavSha256'])
