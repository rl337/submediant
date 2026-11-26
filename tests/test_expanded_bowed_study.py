"""Broad-register qualification and corpus access invariants."""
import io
import json
from pathlib import Path
import tarfile
import tempfile
import unittest
from unittest.mock import patch
import numpy as np
from scripts.expanded_bowed_study import (RATE,physical_string,probe_note,qualify,features,weights,
    relative_partition,choose_training,extract,validate_member,acquire_rows)
from scripts.bowed_physics_study import StudyConfig
from pyiv import get_injector
from submediant.spectral_energy import BandEnergyAnalyzer


def row(**changes):
    return dict(dict(source='iowa',family='violin',string='G',pitch=60,dynamic='ff',articulation='arco',role='train',key='test'),**changes)


class ExpandedBowedTests(unittest.TestCase):
    def test_actual_string_and_velocity(self):
        for family,letters in [('violin','GDAE'),('viola','CGDA'),('cello','CGDA')]:
            from submediant.bowed_physics import TUNINGS
            for i,letter in enumerate(letters):
                r=row(family=family,string=letter,pitch=TUNINGS[family][i]+3)
                self.assertEqual(physical_string(r),'string-'+str(i+1))
                self.assertEqual(physical_string(dict(r,source='tinysol',string=str(4-i)+'.0')),'string-'+str(i+1))
                self.assertEqual(probe_note(dict(r,dynamic='pp')).velocity,.35)
        with self.assertRaises(ValueError):physical_string(row(pitch=54))
        with self.assertRaises(ValueError):physical_string(row(pitch=80))

    def test_pitch_extremes_dominant_second_missing_fundamental(self):
        t=np.arange(RATE)/RATE
        for midi in (36,48,55,69,84,96,100):
            f=440*2**((midi-69)/12)
            for coefficients in ((1.,.2,.1),(.15,1.,.3),(0.,1.,.7)):
                with self.subTest(midi=midi,coefficients=coefficients):
                    x=sum(a*np.sin(2*np.pi*f*h*t) for h,a in enumerate(coefficients,1))*.2
                    estimated,_=qualify(x,midi)
                    self.assertLess(abs(1200*np.log2(estimated/f)),50)
        for x,midi in [(np.zeros(RATE),60),(np.random.default_rng(1).normal(size=RATE),60),(.2*np.sin(2*np.pi*880*t),69)]:
            with self.assertRaises(ValueError):qualify(x,midi)
        # Modest vibrato is allowed; an octave is never repaired to fit the label.
        phase=2*np.pi*np.cumsum(440*2**((10*np.sin(2*np.pi*5*t))/1200))/RATE
        self.assertLess(abs(1200*np.log2(qualify(.2*np.sin(phase),69)[0]/440)),20)

    def test_probe_repeats_and_uses_actual_string_and_dynamic(self):
        from scripts.expanded_bowed_study import render
        from submediant.bowed_physics import scratch_model
        from submediant.bowed_dsp import BowedInstrumentFactory
        factory=get_injector(StudyConfig()).inject(BowedInstrumentFactory)
        model=scratch_model('violin');r=row(pitch=69,string='D')
        x=render(factory,model,r)
        np.testing.assert_array_equal(x,render(factory,model,r))
        self.assertGreater(float(np.linalg.norm(x-render(factory,model,dict(r,string='A')))),0)
        self.assertGreater(float(np.linalg.norm(x)),float(np.linalg.norm(render(factory,model,dict(r,dynamic='pp')))))
        t=np.arange(RATE)/RATE
        even=.00001*np.sin(2*np.pi*440*t)+.2*np.sin(2*np.pi*880*t)+.1*np.sin(2*np.pi*1760*t)
        with self.assertRaises(ValueError):qualify(even,69)

    def test_relative_partition_is_finite_and_matches_shared_in_band(self):
        from dataclasses import replace
        from submediant.spectral_energy import partition
        analyzer=get_injector(StudyConfig()).inject(BandEnergyAnalyzer)
        hz=np.fft.rfftfreq(analyzer.options.window_frames,1/RATE)
        centers=np.array((.5,.75,1,1.5,2,3,4,6,8,10,12))*440
        np.testing.assert_allclose(relative_partition(hz,centers),partition(replace(analyzer.options,centers_hz=tuple(float(c) for c in centers))),atol=2e-15)
        high=relative_partition(hz,centers*6)
        np.testing.assert_allclose(high.sum(axis=0),1,atol=2e-15)
        self.assertFalse(np.any(high[-1]))
        x=.2*np.sin(2*np.pi*2637*np.arange(RATE)/RATE)
        self.assertTrue(np.isfinite(features(analyzer,x,2637)).all())

    def test_hierarchical_weights_do_not_overweight_tinysol(self):
        rows=[row()]+[row(source='tinysol',string='4.0',dynamic=d) for d in ('pp','mf','ff')]
        np.testing.assert_allclose(weights(rows),[.5,1/6,1/6,1/6])
        rows.append(dict(rows[-1]));w=weights(rows)
        self.assertAlmostEqual(sum(w),1);self.assertAlmostEqual(w[-1]+w[-2],1/6)

    def test_metadata_selection_never_uses_evaluation_or_development(self):
        rows=[row(pitch=p,key=str(p)) for p in (57,60,63,66,72,75)]
        rows+=[row(pitch=69,key='exposed',role='development'),row(key='evaluation',role='evaluation')]
        self.assertEqual(choose_training(rows),{'57','66','75'})

    def test_archive_rejects_unsafe_and_extracts_only_requested(self):
        for name,kind in [('../escape',tarfile.REGTYPE),('/escape',tarfile.REGTYPE),('link',tarfile.SYMTYPE),('hard',tarfile.LNKTYPE)]:
            m=tarfile.TarInfo(name);m.type=kind
            with self.assertRaises(ValueError):validate_member(m)
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);archive=root/'a.tar.gz'
            with tarfile.open(archive,'w:gz') as stream:
                for name in ('train.wav','reserved.wav'):
                    m=tarfile.TarInfo(name);m.size=4;stream.addfile(m,io.BytesIO(b'test'))
            inventory=extract(archive,[dict(id='train.wav',key='training')],root/'cache')
            self.assertEqual(set(inventory),{'training'})
            self.assertFalse((root/'cache/tinysol/reserved.wav').exists())
            with tarfile.open(archive,'w:gz') as stream:
                for _ in range(2):
                    m=tarfile.TarInfo('repeat');m.size=1;stream.addfile(m,io.BytesIO(b'x'))
            with self.assertRaises(ValueError):extract(archive,[],root/'cache')

    def test_evaluation_guard_precedes_any_io(self):
        with tempfile.TemporaryDirectory() as tmp:
            with patch('scripts.expanded_bowed_study.read',side_effect=AssertionError('Unexpected read')):
                with self.assertRaises(ValueError):acquire_rows(Path(tmp),{},[row(role='evaluation')],'training')
            with self.assertRaises(FileNotFoundError):acquire_rows(Path(tmp),{},[row(role='evaluation')],'evaluation')
            self.assertFalse(list(Path(tmp).iterdir()))
