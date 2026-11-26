"""Spectral texture, confounds, support and injected ownership contracts."""
import json
import unittest
import numpy as np
from pyiv import get_injector
from submediant.bow_bite import BiteNote, BiteOptions, BowBiteAnalyzer, BowBiteConfig


class BowBiteTests(unittest.TestCase):
    def setUp(self):
        self.a = get_injector(BowBiteConfig()).inject(BowBiteAnalyzer)
        self.t = np.arange(48000) / 24000
        self.note = BiteNote('n', 0, 48000, 220.)
        self.tone = sum(.15 / h**1.7 * np.sin(2*np.pi*220*h*self.t) for h in range(1, 25))

    def analyze(self, x, notes=None, **kwargs):
        return self.a.analyze(x, (self.note,) if notes is None else notes, include_series=True, **kwargs)

    def interior(self, result, key, start=.3, stop=1.7):
        return np.array([r[key] for r in result['timeseries'] if start <= r['seconds'] < stop and r[key] is not None])

    def test_gain_and_smooth_am_are_not_texture_events(self):
        a = self.analyze(self.tone)
        b = self.analyze(self.tone * 3)
        c = self.analyze(self.tone * (.5 + .2*np.sin(2*np.pi*self.t)))
        for key in ('high_share', 'off_harmonic_share'):
            np.testing.assert_allclose(self.interior(a,key), self.interior(b,key), atol=1e-12)
            np.testing.assert_allclose(self.interior(a,key), self.interior(c,key), atol=.001)
        self.assertFalse(a['events']); self.assertFalse(c['events'])

    def test_bright_harmonics_and_noise_are_independent_continuous_axes(self):
        burst = np.exp(-((self.t-1)/.07)**4)
        bright = self.analyze(self.tone + .1*burst*np.sin(2*np.pi*4400*self.t))
        noisy = self.analyze(self.tone + .09*burst*np.random.default_rng(3).normal(size=len(self.t)))
        self.assertGreater(self.interior(bright,'high_share',.96,1.04).mean(), .1)
        self.assertLess(self.interior(bright,'off_harmonic_share',.96,1.04).mean(), .01)
        self.assertGreater(self.interior(noisy,'off_harmonic_share',.96,1.04).mean(), .05)
        self.assertTrue(any('brightness-rise' in e['tags'] for e in bright['events']))
        self.assertTrue(any('irregularity-rise' in e['tags'] for e in noisy['events']))

    def test_sustained_texture_retained_without_positive_residual(self):
        x = self.tone + .05*np.random.default_rng(3).normal(size=len(self.t))
        r = self.analyze(x)
        self.assertGreater(r['notes'][0]['off_harmonic_share_median'], .02)
        self.assertLess(abs(np.median(self.interior(r,'irregularity_rise'))), .01)
        json.dumps(r, allow_nan=False)

    def test_vibrato_mask_tracks_range_and_note_transition_resets_flux(self):
        f = 220*2**(25*np.sin(2*np.pi*5*self.t)/1200)
        phase = 2*np.pi*np.cumsum(f)/24000
        x = sum(.15/h**1.7*np.sin(h*phase) for h in range(1,25))
        track = np.column_stack([np.arange(0,len(x),240),f[::240]])
        r = self.analyze(x,pitch_track=track)
        self.assertLess(self.interior(r,'off_harmonic_share').max(), .005)
        self.assertFalse(any('irregularity-rise' in e['tags'] for e in r['events']))
        x[24000:] = .15*np.sin(2*np.pi*330*self.t[24000:])
        r = self.analyze(x,(BiteNote('a',0,24000,220),BiteNote('b',24000,48000,330)))
        row = next(r for r in r['timeseries'] if r['frame']==24000)
        self.assertIsNone(row['flux']); self.assertIn('note-edge-window',row['flags'])
        self.assertIsNone(row['off_harmonic_share'])

    def test_missing_pitch_low_register_gaps_overlap_and_short_support(self):
        r = self.analyze(self.tone,(BiteNote('n',0,48000),))
        self.assertTrue(all(x['off_harmonic_share'] is None for x in r['timeseries']))
        r = self.analyze(self.tone,(BiteNote('n',0,48000,30),))
        self.assertTrue(any('insufficient-pitch-cycles' in x['flags'] for x in r['timeseries']))
        track = np.column_stack([np.arange(0,48000,240),np.full(200,220.)]);track[80:120,1]=440
        r = self.analyze(self.tone,pitch_track=track)
        self.assertTrue(any('unresolved-pitch-support' in x['flags'] for x in r['timeseries']))
        r = self.analyze(self.tone,(self.note,BiteNote('other',12000,36000,330)))
        rows = [x for x in r['timeseries'] if 12000<=x['frame']<36000]
        self.assertTrue(all(x['off_harmonic_share'] is None and 'overlapping-notes' in x['flags'] for x in rows))
        r = self.analyze(self.tone[:2000],(BiteNote('short',0,2000,220),))
        self.assertEqual(r['notes'][0]['baseline_status'],'insufficient-interior')
        self.assertFalse(r['events'])

    def test_silence_clipping_bounds_and_determinism(self):
        r = self.analyze(np.zeros(48000)); self.assertFalse(r['events'])
        self.assertEqual(r['status'],'insufficient-signal-or-activity');json.dumps(r,allow_nan=False)
        r = self.analyze(np.clip(self.tone*20,-1,1))
        self.assertTrue(any('possible-clipping' in x['flags'] for x in r['timeseries']))
        self.assertEqual(self.analyze(self.tone),self.analyze(self.tone))
        with self.assertRaises(ValueError): self.analyze(np.array([np.nan]))
        with self.assertRaises(ValueError): BiteOptions(tag_rise=0)

    def test_real_config_override(self):
        class Marker(BowBiteAnalyzer): pass
        class Custom(BowBiteConfig):
            def get_bite_analyzer_class(self): return Marker
        self.assertIsInstance(get_injector(Custom()).inject(BowBiteAnalyzer), Marker)

    def test_full_window_overlap_and_relative_bandwidth_are_explicit(self):
        r = self.analyze(self.tone,(self.note,BiteNote('other',24240,36000,330)))
        row = next(r for r in r['timeseries'] if r['frame']==24000)
        self.assertEqual(row['note_ids'],['n']); self.assertIn('overlapping-notes',row['flags'])
        self.assertIsNone(row['off_harmonic_share'])
        for frequency in (1330.,1400.):
            r = self.analyze(self.tone,(BiteNote('n',0,48000,frequency),))
            self.assertTrue(all(x['above_harmonic_share'] is None for x in r['timeseries']))
            self.assertTrue(any('insufficient-relative-bandwidth' in x['flags'] for x in r['timeseries']))
        r = self.analyze(self.tone,(BiteNote('n',0,48000,1300),))
        self.assertGreater(r['timeseries'][50]['relative_band_bins'],3)

    def test_relative_brightness_detects_low_register_texture(self):
        burst=np.exp(-((self.t-1)/.07)**4)
        r=self.analyze(self.tone+.1*burst*np.sin(2*np.pi*1760*self.t))
        self.assertTrue(any('relative-brightness-rise' in e['tags'] for e in r['events']))
        for event in r['events']:
            self.assertIn('relative_brightness',event['evidence']['rise_components'])
            self.assertGreaterEqual(event['spectral_support_seconds'],.08)

    def test_event_groups_do_not_cross_note_boundaries(self):
        burst=np.exp(-((self.t-1)/.15)**4)
        r=self.analyze(self.tone+.1*burst*np.sin(2*np.pi*4400*self.t),
                       (BiteNote('a',0,24000,220),BiteNote('b',24000,48000,220)))
        self.assertTrue(r['events'])
        for event in r['events']:
            if event['note_id']=='a': self.assertLessEqual(event['stop_seconds'],1.)
            else: self.assertGreaterEqual(event['start_seconds'],1.)
