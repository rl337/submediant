"""Ribbon contact equilibrium, reversed geometry and double-stop playback."""
import unittest

import numpy as np

from submediant.bowed_dsp import ContactNoiseFactory, editorial_controls
from submediant.bowed_equipment import CelloDefinition
from submediant.bowed_performance import BowedNote, BowTechnique
from submediant.luthier_equipment import FamilyEquipmentConfig, RibbonCompliance, RibbonLoad, RosinContact
from submediant.luthier_ribbon import FlexibleRibbon
from test_bowed_dsp import performed, blocks
from test_luthier_families import equipment


class RibbonTests(unittest.TestCase):
    def test_equilibrium(self):
        ribbon = FlexibleRibbon(RibbonCompliance())
        # Two identical supports in series with independent local springs.
        uncoupled = FlexibleRibbon(RibbonCompliance(neighbor_n_m=0.))
        np.testing.assert_allclose(uncoupled.distribute(1.,[0.,.0002],[2000.,2000.]),[.6,.4])
        rng = np.random.default_rng(4242)
        for count in range(1,7):
            for _ in range(10):
                gaps = rng.uniform(-.001,.001,count)
                k = rng.uniform(500.,4000.,count)
                load = rng.uniform(.01,3.)
                expected = ribbon.distribute(load,gaps,k)
                self.assertTrue((expected>=0.).all())
                self.assertAlmostEqual(sum(expected),load,places=12)
                # Reconstruct support travel. Only contacting strings reach the ribbon.
                local = ribbon.compliance.local_n_m
                neighbor = ribbon.compliance.neighbor_n_m
                adjacent = np.diff(np.eye(count),axis=0)
                stiffness = local*np.eye(count)+neighbor*(adjacent.T@adjacent)
                travel = gaps+expected/k+np.linalg.solve(stiffness,expected)
                np.testing.assert_allclose(travel[expected>0],travel.min(),atol=1e-12,rtol=0.)
                np.testing.assert_allclose(ribbon.distribute(load,gaps[::-1],k[::-1]),
                                           expected[::-1],atol=1e-12)
        with self.assertRaises(ValueError):
            ribbon.distribute(1.,[0.],[-1.])

    def test_double_stop(self):
        loads = []

        class Probe(RosinContact):
            def advance(self,state,normal_n,speed_m_s):
                loads.append(normal_n)
                return super().advance(state,normal_n,speed_m_s)

        class Workshop(FamilyEquipmentConfig):
            def get_ribbon_load_class(self): return FlexibleRibbon
            def get_rosin_contact_class(self): return Probe

        self.assertIs(type(equipment()[0].inject(RibbonLoad)),RibbonLoad)
        factory = equipment(Workshop)[0].inject(ContactNoiseFactory)
        d = CelloDefinition('c','Cello')
        notes = performed((
            BowedNote('a',0,2100,50,.5,'m',bow=BowTechnique(string='string-2',stroke='s',pressure=.3)),
            BowedNote('b',337,1200,57,.5,'n',bow=BowTechnique(string='string-3',stroke='s',pressure=.9))))
        traces = []
        for string in d.strings[1:3]:
            source = factory.create(d,string)
            loads.clear()
            whole = blocks(source,notes,2400,2400)['out']
            traces.append(np.array(loads))
            np.testing.assert_array_equal(whole,blocks(source,notes,2400,127)['out'])
        frames = np.arange(337,1537)
        expected = np.mean([np.clip(editorial_controls(n,frames,d)[0],.05,1.) for n in notes],axis=0)
        np.testing.assert_allclose(sum(traces)[frames],expected,atol=1e-12)
        self.assertTrue(np.all(traces[1][:337]==0.))
