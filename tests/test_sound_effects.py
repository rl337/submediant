"""Portable event-source contracts; no production catalogs or media required."""
from dataclasses import FrozenInstanceError
import unittest
import numpy as np
from pyiv import get_injector
from submediant.sound_effects import (Envelope,ToneLayer,NoiseLayer,PeriodicBedLayer,
    SoundEffectDefinition,SoundEffectTrigger,SoundEffectRenderer,SoundEffectConfig,RATE)

class SoundEffectTests(unittest.TestCase):

    def test_definitions_validate_and_freeze_inputs(self):
            layers = [ToneLayer(0, 240, .2, 440, 440, Envelope(12, 120))]
            sound = SoundEffectDefinition('tap', 240, layers)
            layers.clear()
            self.assertEqual(len(sound.layers), 1)
            with self.assertRaises(FrozenInstanceError):
                sound.frames = 480
            cases = (
                lambda: Envelope(True, 12),
                lambda: ToneLayer(0, 10, .2, 440, 440, Envelope(6, 6)),
                lambda: NoiseLayer(0, 240, .2, float('nan'), Envelope(12, 120)),
                lambda: SoundEffectDefinition('bad', 100, sound.layers),
                lambda: SoundEffectTrigger(sound, -1, 1),
                lambda: SoundEffectTrigger(sound, 0, True),
            )
            for construct in cases:
                with self.subTest(construct=construct), self.assertRaises(ValueError):
                    construct()

    def test_fresh_seeded_occurrences_and_overlapping_mix(self):
            sound = SoundEffectDefinition('noise', 480, (
                NoiseLayer(0, 480, .2, 2500, Envelope(12, 240)),))
            renderer = SoundEffectRenderer()
            first = SoundEffectTrigger(sound, 0, 17)
            later = SoundEffectTrigger(sound, 240, 18, .5)
            expected = renderer.render(sound, 17)
            self.assertFalse(np.array_equal(expected, renderer.render(sound, 18)))
            renderer.render(sound, 99)
            np.testing.assert_array_equal(expected, renderer.render(sound, 17))
            mixed = renderer.mix((first, later), 720)
            oracle = np.pad(expected, (0, 240))
            oracle[240:] += renderer.render(sound, 18) * .5
            np.testing.assert_array_equal(mixed, oracle)
            np.testing.assert_array_equal(mixed, renderer.mix((first, later), 720))
            with self.assertRaises(ValueError):
                renderer.mix((first, later), 719)

    def test_config_substitution_is_actually_used(self):
            class QuietRenderer(SoundEffectRenderer):
                implementation_id = 'test.quiet-effects'
                def render(self, definition, seed):
                    return super().render(definition, seed) * .25
            class QuietConfig(SoundEffectConfig):
                def get_renderer_class(self): return QuietRenderer
            renderer = get_injector(QuietConfig()).inject(SoundEffectRenderer)
            sound = SoundEffectDefinition('fixture',480,(ToneLayer(0,480,.2,440,440,Envelope(12,120)),))
            np.testing.assert_array_equal(renderer.render(sound, 1),
                                          SoundEffectRenderer().render(sound, 1) * .25)

    def test_tone_glide_integrates_frequency_and_decay(self):
            # Analytic phase oracle at two interior times catches sin(f(t)*t).
            sound = SoundEffectDefinition('glide', 2400, (
                ToneLayer(0, 2400, .2, 200, 800, Envelope(12, 120, 600)),))
            values = SoundEffectRenderer().render(sound, 9)
            for n in (317, 1327):
                t = n / RATE
                phase = 2*np.pi*(200*t + .5*600*t*t/(2399/RATE))
                self.assertAlmostEqual(values[n], .2*np.exp(-n/600)*np.sin(phase), places=13)

    def test_periodic_stereo_bed_is_seeded_bounded_and_mixes_on_its_clock(self):
        renderer=SoundEffectRenderer()
        for channels,pan in ((1,0),(2,-.4),(2,.6)):
            with self.subTest(channels=channels,pan=pan):
                layer=PeriodicBedLayer(RATE,.03,1200,hum_hz=120,hum_gain=.01,pan=pan)
                sound=SoundEffectDefinition('bed',RATE,(layer,),channels=channels,loop=True)
                values=renderer.render(sound,17)
                self.assertEqual(values.shape,(RATE,) if channels==1 else (RATE,2))
                self.assertTrue(np.isfinite(values).all())
                np.testing.assert_array_equal(values,renderer.render(sound,17))
                self.assertFalse(np.array_equal(values,renderer.render(sound,18)))
                mixed=renderer.mix((SoundEffectTrigger(sound,0,17),),RATE)
                np.testing.assert_array_equal(values,mixed)
        silent=SoundEffectDefinition('silence',RATE,(),loop=True)
        np.testing.assert_array_equal(renderer.render(silent,0),np.zeros(RATE))
