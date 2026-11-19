"""Panel divisions label a real graph without exporting its internal cables."""
import copy
from hashlib import sha256
import unittest

import numpy as np

from submediant import RenderTrace, replay
from submediant.instruments import instrument_groups
from submediant.wiggle_vm import normalize_recipe

from test_audio_trace import wav, wiggle


def fixture():
    graph=dict(version=1,engine='wiggle-vm-v1',kind='sound',output='amp',nodes=[
        dict(id='a',op='square',params=dict(durationMs=2,amplitudeMilli=1000,frequencyMilliHz=1000),inputs={}),
        dict(id='b',op='square',params=dict(durationMs=2,amplitudeMilli=500,frequencyMilliHz=1000),inputs={}),
        dict(id='sum',op='mix',params=dict(weights=dict(in1=500,in2=500)),inputs=dict(in1='a',in2='b')),
        dict(id='amp',op='gain',params=dict(gainMilli=500),inputs={'in':'sum'}),
    ])
    room=normalize_recipe(dict(version=1,engine='wiggle-vm-v1',kind='filter',output='input',nodes=[
        dict(id='input',op='input',params=dict(name='dry',maxDurationMs=10),inputs={}),
    ]))
    expected=np.array([12287]*48,dtype=np.int16)
    seq=dict(format='submediant.wiggle-sequence',version=1,sampleRate=24000,frames=48,outputFrames=48,
             assets={'stand':[wiggle('combo',graph)]},roomRecipe=room,
             events=[dict(bus='music',bundle='stand',rootId='combo',offsetFrames=0,
                          trimStartFrames=0,trimEndFrames=None,gainMode='ratio',gain=1)],
             drumGain=1,masterGain=1,roomWindowFrames=48,roomPrerollFrames=0,
             expectedWavSha256=sha256(wav(expected)).hexdigest())
    part=dict(id='amplified-mixer',label='Amplified Mixer',sections=[
        dict(id='mixer',label='Mixer',nodeIds=['sum']),
        dict(id='amplifier',label='Amplifier',nodeIds=['amp']),
    ],ports=[
        dict(id='a-in',label='A IN',direction='in',section='mixer',node='sum',port='in1'),
        dict(id='b-in',label='B IN',direction='in',section='mixer',node='sum',port='in2'),
        dict(id='main-out',label='MAIN OUT',direction='out',section='amplifier',node='amp'),
    ])
    groups=[dict(id='desk',label='Desk',kind='music',channels=[
        dict(id='combo',label='Combo',sources=[dict(bundle='stand',asset='combo')],component='amplified-mixer')
    ])]
    return seq,dict(version=1,groups=groups,components=[part]),expected


class ComponentFaceTests(unittest.TestCase):
    def setUp(self):
        self.seq,self.rig,self.expected=fixture()
        self.trace=RenderTrace()
        self.wav=replay(self.seq,trace=self.trace)

    def group(self,rig=None):
        return instrument_groups(dict(self.seq,visualRig=self.rig if rig is None else rig),self.trace)[0]

    def test_combo_exposes_only_native_boundary_and_does_not_change_pcm(self):
        g=self.group()
        self.assertEqual(g.component.label,'Amplified Mixer')
        self.assertEqual([s.label for s in g.component.sections],['Mixer','Amplifier'])
        self.assertEqual([s.node_ids for s in g.component.sections],[('sum',),('amp',)])
        self.assertEqual([s.settings[0]['op'] for s in g.component.sections],['mix','gain'])
        self.assertEqual([s.peak(0,48) for s in g.component.sections],[24575,12287])
        self.assertEqual([p['id'] for p in g.component.ports],['a-in','b-in','main-out'])
        self.assertNotIn('sum', [p['node'] for p in g.component.ports if p['direction']=='out'])
        self.assertEqual(replay(dict(self.seq,visualRig=self.rig)),wav(self.expected))

    def test_internal_edges_cannot_be_exposed_as_real_jacks(self):
        for direction,section,node,pin in [('in','amplifier','amp','in'),('out','mixer','sum',None)]:
            rig=copy.deepcopy(self.rig)
            port=dict(id='not-exposed',label='Hidden',direction=direction,section=section,node=node)
            if pin:
                port['port']=pin
            rig['components'][0]['ports'].append(port)
            with self.subTest(direction=direction),self.assertRaisesRegex(ValueError,'not a native component boundary'):
                self.group(rig)

    def test_missing_component_and_duplicate_section_node_are_refused(self):
        bad=copy.deepcopy(self.rig)
        bad['groups'][0]['channels'][0]['component']='missing'
        with self.assertRaisesRegex(ValueError,'Unknown visual component'):
            self.group(bad)
        self.rig['components'][0]['sections'][1]['nodeIds'].append('sum')
        with self.assertRaisesRegex(ValueError,'Duplicate visual section node'):
            self.group()

    def test_undeclared_sequence_uses_generic_faces(self):
        self.assertIsNone(instrument_groups(self.seq,self.trace)[0].component)
