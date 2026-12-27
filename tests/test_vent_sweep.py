import unittest

import numpy as np
from pyiv import get_injector

from acceptance.catalog import read_stories
from acceptance.config import AcceptanceConfig, new_runner
from submediant.hole_network import HoleNetworkConfig, VentedBore
from submediant.wind_acoustics import AirProperties, Cylinder, SidePort


class VentedBoreTests(unittest.TestCase):
    def test_open_end_and_invalid_ports(self):
        solver = get_injector(HoleNetworkConfig()).inject(VentedBore)
        tube, air = Cylinder(.4, .01), AirProperties()
        # Half-wave translation repeats the load.
        f = air.speed_m_s/(2*tube.length_m)
        z = solver.impedance(tube, air, [f], ())
        kr = 1j*np.pi*tube.radius_m/tube.length_m
        zc = air.density_kg_m3*air.speed_m_s/(np.pi*tube.radius_m**2)
        np.testing.assert_allclose(z/zc, kr/(1/.6133+kr*.25/.6133**2), atol=1e-12)
        port = SidePort(Cylinder(.005, .003), True)
        for holes in (((0., port),), ((.4, port),), ((.2, port), (.1, port)),
                      ((.1, SidePort(Cylinder(.01, .02), False)),)):
            with self.assertRaises(ValueError):
                solver.impedance(tube, air, [f], holes)

    def test_missing_chimney_radiation(self):
        class Bare(VentedBore):
            def termination(self, radius_m, wavenumber):
                if radius_m < .0075:
                    return np.zeros_like(wavenumber)
                return super().termination(radius_m, wavenumber)

        class Adverse(AcceptanceConfig):
            def get_vented_bore_class(self): return Bare

        story = next(s for s in read_stories() if s.id == 'taloneth_vent_extrema')
        new_runner().run(story)
        with self.assertRaisesRegex(AssertionError, 'expected'):
            new_runner(Adverse).run(story)
