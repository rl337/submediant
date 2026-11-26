import unittest
from dataclasses import replace
import numpy as np
from scipy import linalg
from submediant.luthier_body_assembly import RadiationSnapshot, RadiationCompiler, combine_radiation
from submediant.luthier_fholes import CutPlateOptions
from submediant.luthier_cut_body import CutBodyOptions
from submediant.luthier_coupling import CouplingOptions, CouplingCompiler


class CouplingTests(unittest.TestCase):
    def setUp(self):
        self.snapshot = RadiationSnapshot(CutPlateOptions(), CutBodyOptions(), .047,
            tuple(map(tuple, np.diag([1e6, 4e6, 9e6]))),
            ((.3, .002, .5), (.1, .004, -.1), (.2, -.001, .2)))
        self.compiler = CouplingCompiler(CouplingOptions())

    def test_default_network_and_coordinate_invariance(self):
        network = self.compiler.network(self.snapshot)
        old = RadiationCompiler().network(self.snapshot)
        for actual, expected in zip((network.mass, network.stiffness, network.force, network.observations), old):
            np.testing.assert_allclose(actual, expected, atol=1e-12, rtol=1e-14)
        hz = np.geomspace(20, 11000, 80)
        original = combine_radiation(self.compiler.compile(network, self.snapshot.options))
        expected = combine_radiation(RadiationCompiler().compile(self.snapshot))
        np.testing.assert_allclose(original.transfer(hz), expected.transfer(hz), atol=1e-11)
        for index in (-1, -2):
            signs = np.ones(len(network.mass)); signs[index] = -1
            flipped = network.coordinates(signs)
            transformed = combine_radiation(self.compiler.compile(flipped, self.snapshot.options))
            np.testing.assert_allclose(original.transfer(hz), transformed.transfer(hz), atol=1e-11)

    def test_passive_reciprocal_variants_and_dense_oracle(self):
        for post, cavity in [('linked','shared'),('grounded','shared'),('released','shared'),('reversed','shared'),('linked','grounded'),('linked','reversed')]:
            with self.subTest(post=post,cavity=cavity):
                compiler = CouplingCompiler(CouplingOptions(post, cavity, 1.))
                n = compiler.network(self.snapshot)
                self.assertGreater(linalg.eigvalsh(n.stiffness)[0], 0)
                np.testing.assert_allclose(n.stiffness, n.stiffness.T)
                alpha,beta = self.snapshot.options.damping()
                self.assertGreater(linalg.eigvalsh(alpha*np.diag(n.mass)+beta*n.stiffness)[0],0)
                hz = np.array([70., 210., 400., 700., 1300.])
                model = combine_radiation(compiler.compile(n, self.snapshot.options))
                expected = []
                for f in hz:
                    s = 48000j*np.tan(np.pi*f/24000)
                    matrix = (1+beta*s)*n.stiffness+(s*s+alpha*s)*np.diag(n.mass)
                    inverse = linalg.inv(matrix)
                    np.testing.assert_allclose(inverse,inverse.T,atol=1e-12)
                    expected.append(1.2/(4*np.pi)*s*s*n.observations.sum(axis=0)@inverse@n.force)
                np.testing.assert_allclose(model.transfer(hz),expected,atol=2e-10,rtol=1e-8)

    def test_two_plate_spring_null_motion(self):
        # Outward-normal coordinates: rigid translation is (1,-1), expansion (1,1).
        post = np.ones(2); spring = 7*np.outer(post,post)
        np.testing.assert_array_equal(spring@np.array([1.,-1.]),[0.,0.])
        self.assertEqual(float(np.ones(2)@spring@np.ones(2)),28.)
        grounded=np.diag(np.diag(spring))
        self.assertGreater(float(np.array([1.,-1.])@grounded@np.array([1.,-1.])),0.)
        with self.assertRaises(ValueError): CouplingOptions(post_factor=-1.)

    def test_port_energy_and_config_inventory(self):
        from pyiv import get_injector
        from scripts.luthier_coupling_study import CouplingConfig, inventory
        options=CouplingOptions('grounded','shared',.25)
        service=get_injector(CouplingConfig(options)).inject(CouplingCompiler)
        self.assertEqual(service.options,options)
        networks,candidates=inventory()
        self.assertEqual((len(networks),len(candidates)),(16,194))
        self.assertEqual(sum(n['diagnostic'] for n in networks),6)
        n=self.compiler.network(self.snapshot)
        q=np.arange(len(n.mass))*.001
        kp=self.snapshot.options.post_stiffness_n_m
        self.assertAlmostEqual(float(q@n.post_spring@q),kp*float(n.post@q)**2)
        grounded=service.network(self.snapshot)
        np.testing.assert_allclose(grounded.post_spring[:-2,:-2],.25*n.post_spring[:-2,:-2])
        np.testing.assert_array_equal(grounded.post_spring[:-2,-2:],0.)


if __name__ == '__main__': unittest.main()
