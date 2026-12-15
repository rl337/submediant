"""Authored ukulele motion: discrete phase, causal source and released pitch."""
from dataclasses import replace
from pathlib import Path
import hashlib,tempfile,unittest
from unittest.mock import patch
import numpy as np
from submediant.performance_model import Note,BendPoint
from submediant.ukulele_equipment import UkuleleDefinition
from submediant.ukulele_dsp import UkuleleStringBank,UkuleleStringCompiler,UkuleleOptions,bent_fundamental_phase
from submediant.audio_component import BlockOptions
from submediant import EquipmentStudio,EquipmentStudioConfig
from test_ukulele_equipment import fixture


def oracle_phase(note,count):
    # Independent sample-by-sample frequency integration, including final hold.
    xp=[p.offset_frames for p in note.bends];yp=[p.semitones for p in note.bends]
    if xp[0]!=0:xp.insert(0,0);yp.insert(0,0.)
    hz=440*2**((note.pitch+np.interp(np.arange(count),xp,yp)-69)/12)
    return 2*np.pi/24000*np.concatenate(([0.],np.cumsum(hz[:-1])))


class UkuleleBendTests(unittest.TestCase):
    def test_unbent_source_keeps_frozen_pre_extension_samples(self):
        song,studio,_=fixture();d=studio.devices[0]
        x=UkuleleStringBank(d,UkuleleStringCompiler(UkuleleOptions())).process(song.parts[0].notes,{},6000+d.tail_frames).outputs['out']
        self.assertEqual(hashlib.sha256(x.astype('<f8').tobytes()).hexdigest(),
                         '5c0bb5861a547e9770a3a711d9ee63fa8c707318e67f7ef627a5985082819b17')

    def test_discrete_phase_and_full_release_match_independent_oracle(self):
        d=UkuleleDefinition('uke','Uke',level=.6);compiler=UkuleleStringCompiler(UkuleleOptions())
        for curve in (((0,0),(127,.2),(256,-.1)),((0,.1),(127,.1),(256,.1)),
                      ((31,0),(127,1e-9),(256,0)),((0,0),(127,-.2),(256,.1)),
                      ((0,.1),),((127,.1),),((0,0),),((0,0),(1,.1),(2,-.1),(256,0))):
            n=Note('n',0,257,69,.4,'string-1',bends=tuple(BendPoint(*p) for p in curve))
            count=n.duration_frames+d.profile.release_frames;ages=np.arange(count,dtype=float)
            phase=oracle_phase(n,count)
            np.testing.assert_allclose(bent_fundamental_phase(n,ages),phase,rtol=0,atol=2e-12)
            expected=np.zeros(count)
            for m in compiler.modes(d.profile,n.pitch):
                omega=2*np.pi*m.frequency;t=ages/24000
                fade=max(2,int(np.ceil(m.frames*.05)))
                expected+=m.amplitude*np.exp(-m.gamma*t)*(np.cos(phase*m.harmonic)+m.gamma/omega*np.sin(phase*m.harmonic))*np.clip((m.frames-1-ages)/(fade-1),0,1)
            expected*=.5*(1+np.cos(np.pi*np.clip((ages-n.duration_frames)/d.profile.release_frames,0,1)))*n.velocity*d.level.as_dsp_float()
            actual=UkuleleStringBank(d,compiler).process((n,),{},count).outputs['out']
            np.testing.assert_allclose(actual,expected,rtol=0,atol=2e-13)
            self.assertGreater(np.max(abs(actual[n.duration_frames:])),0)

    def test_late_motion_does_not_change_prefix_or_other_strings(self):
        d=UkuleleDefinition('uke','Uke');c=UkuleleStringCompiler(UkuleleOptions());bank=UkuleleStringBank(d,c)
        n=Note('n',0,1000,69,.4,'string-1',bends=(BendPoint(0,0),BendPoint(500,0),BendPoint(999,.1)))
        b=replace(n,bends=(BendPoint(0,0),BendPoint(500,0),BendPoint(999,-.1)))
        a=bank.process((n,),{},1500).outputs;z=bank.process((b,),{},1500).outputs
        np.testing.assert_array_equal(a['out'][:501],z['out'][:501])
        self.assertGreater(np.max(abs(a['out'][501:]-z['out'][501:])),1e-5)
        self.assertFalse(np.any(a['string-2']))

    def test_range_support_and_curve_work_fail_before_dsp(self):
        d=UkuleleDefinition('uke','Uke');c=UkuleleStringCompiler(UkuleleOptions())
        for n in (Note('low',0,100,67,.2,'string-1',bends=(BendPoint(99,-.01),)),
                  Note('high',0,100,79,.2,'string-1',bends=(BendPoint(99,.01),))):
            with self.assertRaisesRegex(ValueError,'frets'):c.plan(d,(n,))
        unsafe=Note('unsafe',0,1000,74,.2,'string-4',bends=(BendPoint(999,.1),))
        with self.assertRaisesRegex(ValueError,'safe frequency'):c.plan(d,(unsafe,))
        n=Note('n',0,1000,69,.2,'string-1',bends=(BendPoint(999,.1),))
        ordinary=sum(size*len(modes) for _,modes,size in c.plan(d,(replace(n,bends=()),)))
        with self.assertRaisesRegex(ValueError,'budget'):UkuleleStringCompiler(UkuleleOptions(max_work=ordinary)).plan(d,(n,))

    def test_ordinary_studio_rejects_unsafe_bends_and_work_before_source_dsp(self):
        from submediant.ukulele_dsp import UkuleleBodyFactory
        song,studio,binding=fixture()
        n=Note('unsafe',0,1000,74,.2,'string-4',bends=(BendPoint(999,.1),))
        score=replace(song,parts=(replace(song.parts[0],notes=(n,)),))
        with patch.object(UkuleleBodyFactory,'kernel',side_effect=AssertionError('Body DSP ran')):
            with self.assertRaisesRegex(ValueError,'safe frequency'):
                EquipmentStudio(studio).session(score,binding).render()
        class Tiny(EquipmentStudioConfig):
            def get_ukulele_options(self):return UkuleleOptions(max_work=1)
        valid=replace(n,pitch=69,voice='string-1',bends=(BendPoint(999,-.1),))
        score=replace(song,parts=(replace(song.parts[0],notes=(valid,)),))
        with patch.object(UkuleleBodyFactory,'kernel',side_effect=AssertionError('Body DSP ran')):
            with self.assertRaisesRegex(ValueError,'budget'):
                EquipmentStudio(studio,Tiny).session(score,binding).render()

    def test_studio_bends_retriggers_and_tiny_block_pcm_parity(self):
        song,studio,binding=fixture()
        ns=(Note('a',0,257,69,.4,'string-1',bends=(BendPoint(0,.01),BendPoint(128,0),BendPoint(256,-.04))),
            Note('b',257,511,71,.3,'string-1',bends=(BendPoint(0,0),BendPoint(257,.06),BendPoint(510,-.04))),
            Note('c',257,511,62,.3,'string-2',bends=(BendPoint(0,.01),BendPoint(510,-.04))))
        song=replace(song,duration_frames=768,parts=(replace(song.parts[0],notes=ns),))
        expected=EquipmentStudio(studio).session(song,binding).render()
        for size in (17,257,1024):
            class Custom(EquipmentStudioConfig):
                def get_block_options(self):return BlockOptions(size)
            with tempfile.TemporaryDirectory() as directory:
                with EquipmentStudio(studio,Custom).session(song,binding).export(Path(directory)/'bend.wav') as actual:
                    self.assertEqual(actual.wav,expected.wav)
        self.assertNotEqual(expected.wav,EquipmentStudio(studio).session(replace(song,parts=(replace(song.parts[0],notes=tuple(replace(n,bends=()) for n in ns)),)),binding).render().wav)

if __name__=='__main__':unittest.main()
