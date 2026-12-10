"""Playback uses a finite realization of the frozen spectral fit."""
from dataclasses import asdict, replace
import unittest

import numpy as np

from submediant.component_model import RATE
from submediant.piano_hammer import PianoHammer
from submediant.piano_panel_radiation import PanelRadiationTransfer, PianoRadiationProfile
from submediant.struck_string_keyboard import PianoAction


class PianoPanelRadiationTests(unittest.TestCase):
    def test_nested_action_profile_roundtrips(self):
        profile=PianoRadiationProfile(.40,.31,.93,1.10,1.64,.158,-.04)
        action=replace(PianoAction(hammer=PianoHammer()),radiation=profile)
        payload = asdict(action)
        del payload['string_scale']
        del payload['hammer']['registers']
        self.assertEqual(PianoAction.parse(payload),action)

    def test_finite_kernel_retains_the_fitted_transfer(self):
        profile=PianoRadiationProfile(.40,.31,.93,1.10,1.64,.158,-.04)
        response=profile.kernel()
        self.assertEqual(len(response),profile.frames)
        self.assertEqual(response[-1],0.)
        nfft=32768
        frequencies=np.fft.rfftfreq(nfft,1/RATE)
        indices=np.searchsorted(frequencies,[220.,450.,800.,1150.,2000.,3850.,5100.])
        exact=PanelRadiationTransfer(frequencies[indices],11000.).power(tuple(asdict(profile).values()))
        realized=abs(np.fft.rfft(response,nfft)[indices])**2
        np.testing.assert_allclose(realized,exact,rtol=.11,atol=1e-8)
