"""P74a, P75b, P84a. Independent synthetic flow and pressure observations."""
from dataclasses import asdict, dataclass
from hashlib import sha256
from itertools import product
from math import pi, sqrt, tau
from pathlib import Path

import numpy as np
from scipy.integrate import quad
from scipy.optimize import brentq

from .component_model import require
from .luthier_bore_study import Cylinder
from .luthier_holes_study import FingeredBore, digest
from .luthier_holes_trial import HolesSolver


RHO = 1.2
SPEED = 344.
BLADE_HZ = 900.
DAMPING = .12
VOLUME = .4e-6
COMPLIANCE = VOLUME / (RHO * SPEED**2)
FREQUENCIES = np.arange(20.125,1044.,.25)
PROTOCOL = dict(id='reed-geometry-v1', density_kg_m3=RHO, speed_m_s=SPEED,
                reference='Local synthetic SI controls, exp(+i omega t), no external data.',
                resonance_hz=BLADE_HZ, damping_ratio=DAMPING, volume_m3=VOLUME,
                start_hz=20.125, stop_hz=1043.875, step_hz=.25,
                flow_relative=1e-10, admittance_relative=1e-10, impedance_relative=1e-8,
                pressure_pa=1e-9, opening_control_m2=1e-6,
                P74a='Recover signed flow and separate equal static compliances at resonance.',
                P75b='Beat transposition on complex impedance and higher peak spacing.',
                P84a='Distinguish static pressure recovery from passive total pressure loss.')


@dataclass(frozen=True)
class ReedBore:
    bocal_radius_m: float = .007
    boot_radius_m: float = .007
    chimneys_m: tuple = (.015,.015)

    def sections(self):
        return (Cylinder(.25,self.bocal_radius_m), Cylinder(.40,.007), Cylinder(.45,.007),
                Cylinder(.20,self.boot_radius_m), Cylinder(.15,.007), Cylinder(.95,.007))

    def holes(self, opened):
        return {2:(Cylinder(self.chimneys_m[0],.0025),False),
                5:(Cylinder(self.chimneys_m[1],.0025),opened)}


BORES = (ReedBore(), ReedBore(.003), ReedBore(boot_radius_m=.010),
         ReedBore(chimneys_m=(.045,.065)), ReedBore(.003,.010,(.045,.065)))


def nodal(bore, opened):
    """Sum outgoing volume flows at each junction under unit inlet current."""
    k = tau*FREQUENCIES/SPEED
    tubes = bore.sections()
    y = np.zeros((len(k),len(tubes)+1,len(tubes)+1),complex)
    for i,tube in enumerate(tubes):
        phase = k*tube.length_m
        diagonal = -1j/(tube.impedance*np.tan(phase))
        y[:,i,i] += diagonal
        y[:,i+1,i+1] += diagonal
        y[:,i,i+1] = y[:,i+1,i] = 1j/(tube.impedance*np.sin(phase))
    for i,(side,vent) in bore.holes(opened).items():
        tangent = np.tan(k*side.length_m)
        y[:,i,i] += 1j*(-1/tangent if vent else tangent)/side.impedance
    y[:,-1,-1] += 9/tubes[-1].impedance
    flow = np.zeros((len(k),len(tubes)+1,1))
    flow[:,0,0] = 1
    return np.linalg.solve(y,flow)[:,0,0]


def maxima(z):
    a = abs(z)
    peaks = FREQUENCIES[1:-1][(a[1:-1]>a[:-2]) & (a[1:-1]>a[2:])][:5]
    require(len(peaks)==5 and np.isfinite(z).all(),'Unresolved inlet peaks')
    return peaks


def score(z, target):
    measured = maxima(z)
    deviation = measured-maxima(target)
    cents = 1200*np.log2(measured/maxima(target))
    return dict(peaks_hz=measured.tolist(), error_hz=deviation.tolist(),
                held_cents=float(np.mean(abs(cents[1:]))),
                relative_l2=float(np.linalg.norm(z-target)/np.linalg.norm(target)),
                sha256=digest(z))


def valve_rows():
    rows = []
    for area,psi,drop in product((1e-6,.55e-6,1.6e-6),(0.,4e11),(-1200,-300,300,1200)):
        bare = np.sign(drop)*area*sqrt(2*abs(drop)/RHO)
        def residual(q):
            return .5*RHO*(q*abs(q)/area**2+psi*q*abs(q))-drop
        target = brentq(residual,-2*abs(bare),2*abs(bare),xtol=1e-22)
        rows.append(dict(area_m2=area,psi_m4_inverse=psi,drop_pa=drop,
                         held=area!=PROTOCOL['opening_control_m2'],
                         baseline_m3_s=float(bare),target_m3_s=target))
    return rows


def storage_rows():
    rows = []
    for air,blade,hz in product((0,1),(0,1),(150,650,900,1250)):
        omega = tau*hz
        natural = tau*BLADE_HZ
        # Unit harmonic pressure. Blade state is displaced volume and its rate.
        a = np.array([[1j*omega,-1],[natural**2,1j*omega+2*DAMPING*natural]])
        _, rate = np.linalg.solve(a,[0,blade*COMPLIANCE*natural**2])
        volume = quad(lambda x: 3*air*VOLUME*x*x,0.,1.)[0]
        target = 1j*omega*volume/(RHO*SPEED**2)+rate
        rows.append(dict(tip_m3=air*VOLUME,blade_m3_pa=blade*COMPLIANCE,hz=hz,
                         baseline=[0.,omega*(air+blade)*COMPLIANCE],
                         target=[float(target.real),float(target.imag)]))
    return rows


def tap_rows():
    rows = []
    for flow,eta,x in product((20e-6,40e-6),(0.,.6),(0.,.25,.5,.75,1.)):
        inlet = .5*RHO*(flow/(pi*.001**2))**2
        static = quad(lambda t: inlet*(4/(1+t)**5-eta/(1+t)**4),0.,x)[0]
        loss = quad(lambda t: eta*inlet/(1+t)**4,0.,x)[0]
        rows.append(dict(flow_m3_s=flow,eta=eta,tap=x,static_pa=static,loss_pa=loss,
                         baseline_loss_pa=-static))
    return rows


class ReedGeometryMeasurement:
    def __init__(self, uniform: HolesSolver):
        self.uniform = uniform

    def baseline(self):
        responses = []
        for opened,bore in product((False,True),BORES):
            target = nodal(bore,opened)
            plain = FingeredBore(Cylinder(2.4,.007),(.65,1.45),(False,opened),.0025,.015)
            def transpose(scale):
                p,u = self.uniform.inlet(plain,FREQUENCIES*scale,plain.tube.impedance/9)
                return p/u
            neutral = transpose(1.)
            if bore==BORES[0]:
                require(score(neutral,target)['relative_l2']<=PROTOCOL['impedance_relative'],
                        'AIR01 neutral control failed')
            scale = float(maxima(neutral)[0]/maxima(target)[0])
            responses.append(dict(inputs=asdict(bore),opened=opened,frequency_scale=scale,
                                  target_peaks_hz=maxima(target).tolist(),target_sha256=digest(target),
                                  baseline=score(transpose(scale),target)))
        return dict(protocol=PROTOCOL,valves=valve_rows(),storage=storage_rows(),
                    bores=responses,taps=tap_rows(),comparator=type(self.uniform).__qualname__,
                    measurement_sha256=sha256(Path(__file__).read_bytes()).hexdigest(),
                    uniform_sha256=sha256(Path(__file__).with_name('luthier_holes_trial.py').read_bytes()).hexdigest())


class ReedGeometryStudyConfig:
    def get_reed_geometry_measurement_class(self):
        return ReedGeometryMeasurement

    def get_reed_geometry_solver_class(self):
        from .luthier_reed_geometry_trial import ReedGeometrySolver
        return ReedGeometrySolver

    def get_reed_geometry_trial_class(self):
        from .luthier_reed_geometry_trial import ReedGeometryTrial
        return ReedGeometryTrial

    def configure_reed_geometry(self):
        from .luthier_reed_geometry_trial import ReedGeometrySolver, ReedGeometryTrial
        self.register(ReedGeometryMeasurement,self.get_reed_geometry_measurement_class(),singleton=True)
        self.register(ReedGeometrySolver,self.get_reed_geometry_solver_class(),singleton=True)
        self.register(ReedGeometryTrial,self.get_reed_geometry_trial_class(),singleton=True)
