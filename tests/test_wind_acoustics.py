"""Analytic invariants of the wind components."""
from math import cos, sin, sqrt, tan, tau
import unittest

from pyiv import get_injector

from submediant.wind_acoustics import (
    AirProperties, BoreSection, BoreSolver, Cylinder, JetAperture, JetQuadrature,
    ReedLoading, ReedSolver, SidePort, WindAcousticsConfig,
)


class WindAcousticsTests(unittest.TestCase):
    def setUp(self):
        self.services = get_injector(WindAcousticsConfig())

    def test_closed_and_open_side_ports(self):
        bore = self.services.inject(BoreSolver)
        tube = Cylinder(.31, .007)
        side = Cylinder(.012, .0025)
        load = bore.characteristic(tube)
        k = tau*720/bore.air.speed_m_s
        for opened in (True, False):
            port = SidePort(side, opened)
            z = bore.impedance([BoreSection(tube,port)],720,load)
            expected = 1j*tan(k*side.length_m)
            if opened:
                expected = 1/expected
            self.assertAlmostEqual((1/z-1/load)*bore.characteristic(side),expected)

    def test_section_steps_and_config_isolation(self):
        class DenseAir(WindAcousticsConfig):
            def get_air_properties(self):
                return AirProperties(2.4,344.)

        tube = Cylinder(.1,.009)
        neck = Cylinder(.1,.004)
        a = self.services.inject(BoreSolver)
        b = get_injector(DenseAir()).inject(BoreSolver)
        sections = [BoreSection(tube),BoreSection(neck)]
        for solver in (a,b):
            load = solver.characteristic(neck)
            expected = solver.characteristic(tube)**2/load
            self.assertAlmostEqual(solver.impedance(sections,860,load)/expected,1)
        self.assertEqual(b.characteristic(tube),2*a.characteristic(tube))
        self.assertEqual(get_injector(WindAcousticsConfig()).inject(BoreSolver).air,a.air)

    def test_reed_flow_and_storage(self):
        reed = self.services.inject(ReedSolver)
        area = 1.4e-6
        flow = reed.flow(area,300.)
        self.assertEqual(reed.flow(area,-300.),-flow)
        self.assertEqual(reed.flow(0.,300.),0.)
        self.assertAlmostEqual(reed.flow(area,300.,1/area**2)/flow,1/sqrt(2))
        load = ReedLoading(2e-6,4e-12,800.,.2)
        y = reed.admittance(load,800.)
        self.assertAlmostEqual(y.real/(tau*800*load.blade_m3_pa),2.5)
        self.assertAlmostEqual(y.imag*reed.air.density_kg_m3*reed.air.speed_m_s**2/
                               (tau*800*load.tip_volume_m3),1)

    def test_offset_breaks_jet_symmetry_without_idle_flow(self):
        centered = JetAperture(1.5)
        biased = JetAperture(1.5,.2)
        self.assertEqual(biased.transfer(0.),0.)
        self.assertEqual(centered.transfer(.4),-centered.transfer(-.4))
        self.assertLess(biased.transfer(.4)+biased.transfer(-.4),0.)
        self.assertAlmostEqual(biased.offset_from_pair(.4,biased.transfer(.4),biased.transfer(-.4)),.2)

    def test_phase_across_uneven_blocks(self):
        meter = self.services.inject(JetQuadrature)
        x = [1.5*cos(tau*i*731/44100)-.4*sin(tau*i*731/44100) for i in range(197)]
        for blocks in ([x],[x[:33],x[33:91],x[91:]]):
            moment = meter.measure(blocks,44100,731)
            self.assertAlmostEqual(moment.cosine_m_s,1.5)
            self.assertAlmostEqual(moment.sine_m_s,-.4)
            self.assertAlmostEqual(moment.rms_m_s,sqrt(sum(v*v for v in x)/len(x)))
        for blocks in ([],[[1]],[[1,float('nan')]]):
            with self.assertRaises(ValueError):
                meter.measure(blocks,44100,731)

    def test_invalid_geometry_and_frequency(self):
        with self.assertRaises(ValueError):
            Cylinder(.1,0.)
        with self.assertRaises(ValueError):
            ReedLoading(0.,1e-12,200.,-.3)
        with self.assertRaises(ValueError):
            self.services.inject(ReedSolver).flow(1e-6,40.,-1.)
        with self.assertRaises(ValueError):
            self.services.inject(JetQuadrature).measure([[0.,1.]],48000,24000)
