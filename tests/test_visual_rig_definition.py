"""The physical overview reads arbitrary definitions rather than album identifiers."""
import copy
from hashlib import sha256
import unittest

from submediant import RenderTrace, replay
from submediant.instruments import instrument_groups
from test_audio_trace import asset, sequence_fixture


class DefinitionDrivenRigTests(unittest.TestCase):
    def setUp(self):
        self.seq,_=sequence_fixture()
        self.trace=RenderTrace(42,105)
        self.wav=replay(self.seq,trace=self.trace)

    def test_generic_rack_points_to_actual_root_not_a_default_instrument(self):
        groups=instrument_groups(self.seq,self.trace)
        self.assertEqual(len(groups),1)
        group=groups[0]
        self.assertEqual((group.label,group.kind,group.group_id,group.defined),('patch','music',None,False))
        self.assertEqual(group.peak(45,55),8192)
        self.assertTrue(group.nodes)

    def test_authored_groups_choose_explicit_native_taps(self):
        self.seq['visualRig']={'version':1,'groups':[
            {'id':'strings-and-cogs','label':'Strings & Cogs','kind':'music','channels':[
                {'id':'clock','label':'Clock Tone','sources':[{'bundle':'rack','asset':'tone-asset','node':'tone'}]},
                {'id':'assembly','label':'Main Assembly','sources':[{'bundle':'rack','asset':'patch'}]},
            ]},
            {'id':'edge-box','label':'Edge Box','kind':'drum','channels':[
                {'id':'slot-a','label':'Edge Thump','sources':[{'bundle':'rack','asset':'tone-asset'}]},
            ]},
        ]}
        output=instrument_groups(self.seq,self.trace)
        self.assertEqual([(g.key,g.label,g.group_label,g.defined) for g in output],[
            ('strings-and-cogs/clock','Clock Tone','Strings & Cogs',True),
            ('strings-and-cogs/assembly','Main Assembly','Strings & Cogs',True),
            ('edge-box/slot-a','Edge Thump','Edge Box',True)])
        self.assertTrue(all(g.peak(45,55)==8192 for g in output))
        self.assertEqual(replay(self.seq),self.wav)
        self.assertEqual(sha256(self.wav).hexdigest(),self.seq['expectedWavSha256'])

    def test_reject_missing_sources_and_duplicate_group_channel_or_source(self):
        base={'version':1,'groups':[
            {'id':'rack-x','label':'Rack X','kind':'drum','channels':[
                {'id':'slot-x','label':'Slot X','sources':[{'bundle':'rack','asset':'tone-asset'}]}
            ]}
        ]}
        cases=[
            (lambda x: x['groups'].append(x['groups'][0]),'Duplicate visual group'),
            (lambda x: x['groups'][0]['channels'].append(x['groups'][0]['channels'][0]),'Duplicate visual channel'),
            (lambda x: x['groups'][0]['channels'][0]['sources'].append({'bundle':'rack','asset':'tone-asset','node':'tone'}),'Duplicate visual source'),
            (lambda x: x['groups'][0]['channels'][0]['sources'][0].update(asset='unknown'),'Unknown visual source asset'),
            (lambda x: x['groups'][0]['channels'][0]['sources'][0].update(node='unknown'),'Unknown visual source node'),
        ]
        for mutate,error in cases:
            rig=copy.deepcopy(base)
            mutate(rig)
            self.seq['visualRig']=rig
            with self.subTest(expected=error),self.assertRaisesRegex(ValueError,error):
                instrument_groups(self.seq,self.trace)
