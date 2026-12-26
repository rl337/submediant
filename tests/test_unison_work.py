"""Check isolated state and negative controls through the configured piano providers."""
from dataclasses import replace
import unittest

import numpy as np
from pyiv import get_injector

from acceptance.catalog import read_stories
from acceptance.config import AcceptanceConfig, new_runner
from submediant.piano_hammer import PianoHammer
from submediant.unison_work import HammerFace, UnisonContact, UnisonMount, WireBank
from submediant.winding_scale import BrokenScale, WireJacket, WindingSolver


class UnisonTests(unittest.TestCase):
    def test_domains(self):
        for invalid in (lambda: HammerFace((None,), 1.),
                        lambda: WireBank((0.,), .002, 3., 120.),
                        lambda: WireJacket(1., .6, .6, .4, .8),
                        lambda: BrokenScale(41, ((22, 2.), (22, 1.)), .05, 1.9)):
            with self.assertRaises(ValueError):
                invalid()

    def test_fresh_state_and_symmetric_loading(self):
        inj = get_injector(AcceptanceConfig())
        mount = inj.inject(UnisonMount)
        contact = inj.inject(UnisonContact)
        pair = WireBank((220., 220.), .003, 3., 900.)
        body = mount.assemble(pair, (.3, .3), WireBank((210.,), .02, 25., 0.))
        state = np.zeros(6)
        args = (body, state, PianoHammer(), 220., HammerFace((.001, .001), 2.), 192)
        hit = contact.strike(*args)
        self.assertAlmostEqual(*hit.impulse_ns, places=12)
        np.testing.assert_array_equal(state, np.zeros(6))
        np.testing.assert_array_equal(contact.strike(*args).state, hit.state)
        with self.assertRaises(ValueError):
            contact.strike(*args[:-1], 1)
        with self.assertRaises(ValueError):
            hit.state[0] = 1.

    def test_uniform_jacket(self):
        solver = get_injector(AcceptanceConfig()).inject(WindingSolver)
        modes = solver.ratios(WireJacket(1.8, .03, .02, 1., 1.), .0001, 20, 32, 16)
        n = np.arange(1, 21)
        np.testing.assert_allclose(modes, n*np.sqrt((1+.0001*n*n)/1.0001), rtol=1e-10)

    def test_stories_reject_bypasses(self):
        class Reset(UnisonContact):
            def release(self, body, state, frames):
                return np.zeros_like(state)

            def strike(self, body, state, hammer, hz, face, frames, **kwargs):
                restored = tuple(gap if gap is not None else .001 for gap in face.gaps_m)
                return super().strike(body, state, hammer, hz,
                                      replace(face, gaps_m=restored), frames, **kwargs)

        class ExactOnly(UnisonMount):
            def assemble(self, *args, **kwargs):
                kwargs['intervals'] = 0
                return super().assemble(*args, **kwargs)

        class Plain(WindingSolver):
            def ratios(self, wire, stiffness, count, terms, anchor):
                n = np.arange(1, count+1)
                return n*np.sqrt((1+n*n*stiffness)/(1+stiffness))

            def uniform(self, length_m, tension_n, flexible_hz, stiffness, count):
                return super().uniform(1., tension_n, flexible_hz, stiffness, count)

        class Broken(AcceptanceConfig):
            def get_unison_contact_class(self): return Reset
            def get_unison_mount_class(self): return ExactOnly
            def get_winding_solver_class(self): return Plain

        stories = {s.id: s for s in read_stories()}
        for key in ('shifted_hammer', 'ringing_restrike', 'support_motion',
                    'winding_transition', 'winding_setback'):
            with self.subTest(key=key):
                story = stories['taloneth_'+key]
                new_runner().run(story)
                with self.assertRaisesRegex(AssertionError, 'expected'):
                    new_runner(Broken).run(story)
