"""XS06, XS07 and XS10. Freeze analytical string and observation targets."""
from dataclasses import asdict
from hashlib import sha256
from math import pi, sqrt
from pathlib import Path

import numpy as np
from scipy.integrate import quad
from scipy.linalg import expm

from .component_model import RATE, require
from .guitar_scale import GuitarScale


PROTOCOL = dict(
    id='XS06-XS07-XS10-v1', rate_hz=RATE, launch_j=1e-4, frequencies_hz=[110,112],
    sample_frames=[0,37,333,3000,6000,9001,12000], angles_deg=[0,45,90], decay_s=[0,1],
    apertures=[[.125,.0625],[.375,.125]], distances_m=[1,2], speed_m_s=343,
    translation_m_s=.01, translation_hz=17, tolerance=1e-9,
    mode=4, pitches=[69,28], phases_rad=[0,pi/4,pi/2],
    probes=[[.25,.0625],[.375,.0625],[.375,.5]],
    hypothesis='Relative velocity rejects common translation. Equal work can produce a '
               'pickup beat null without dissipation. Different observables have distinct nulls.',
    rule='All normalized errors <=1e-9. Exact dry replay. Both axes exceed half launch '
         'speed at 45 degree lossless cancellation. Recover launch at 500 ms. '
         'No damped energy increases beyond tolerance. Require every probe.',
    scope='Synthetic independent agreement only. No inferred physical pickup or body gains.')


def aperture(mode, center, width):
    integral, uncertainty = quad(lambda x: np.sin(mode*pi*x),center-width/2,center+width/2)
    require(uncertainty/width < 1e-11, 'Unresolved aperture reference')
    return integral/width


def reference(angle, decay, mass):
    p = PROTOCOL
    omega = 2*pi*np.array(p['frequencies_hz'])
    # State coordinates q*omega and v share units. Avoid ill-conditioned position scaling.
    velocity = np.array([np.cos(np.deg2rad(angle)), np.sin(np.deg2rad(angle))])
    speed = sqrt(2*p['launch_j']/mass)
    targets = []
    for w,v in zip(omega,velocity,strict=True):
        generator = np.array([[0,w],[-w-decay**2/w,-2*decay]])
        targets.append([expm(generator*(f/RATE)) @ [0,v*speed] for f in p['sample_frames']])
    q, v = np.array(targets).transpose(2,0,1)
    q = q/omega[:,None]
    energy = mass/2*np.sum(v**2+(omega[:,None]**2+decay**2)*q**2,axis=0)
    require(abs(energy[0]/p['launch_j']-1)<1e-12,'Launch energy mismatch')
    gains = np.array([aperture(1,*a) for a in p['apertures']])
    pickups = gains[:,None]*(v[0]+v[1])/sqrt(2)
    return dict(angle_deg=angle, decay_s=decay, displacement_m=q.tolist(), velocity_m_s=v.tolist(),
                energy_j=energy.tolist(), pickups_m_s=pickups.tolist())


def fourth_mode(pitch, center, width):
    p = PROTOCOL
    k = pi*p['mode']
    hz = 440*2**((pitch-69)/12)*p['mode']
    # Unit displacement amplitude. Force in units of tension times amplitude / length.
    slope = np.sin(k*1e-6)/1e-6
    require(abs(slope/k-1)<1e-10, 'Unresolved endpoint slope')
    phase = np.array(p['phases_rad'])
    return dict(pitch=pitch, hz=hz, center=center, width=width,
                displacement=(np.sin(k*center)*np.cos(phase)).tolist(),
                force=(slope*np.cos(phase)).tolist(),
                velocity_s=(-2*pi*hz*aperture(p['mode'],center,width)*np.sin(phase)).tolist())


class PolarizationMeasurement:
    def __init__(self, scale: GuitarScale):
        self.course = scale.courses[1]

    def baseline(self):
        p = PROTOCOL
        mass = self.course.length_m*self.course.linear_density_kg_m/2
        return dict(protocol=p, course=asdict(self.course), modal_mass_kg=mass,
                    targets=[reference(a,d,mass) for d in p['decay_s'] for a in p['angles_deg']],
                    modes=[fourth_mode(n,*probe) for n in p['pitches'] for probe in p['probes']],
                    measurement_sha256=sha256(Path(__file__).read_bytes()).hexdigest())


class PolarizationStudyConfig:
    def get_polarization_measurement_class(self): return PolarizationMeasurement

    def get_polarization_solver_class(self):
        from .luthier_polarization_trial import PolarizationSolver
        return PolarizationSolver

    def get_polarization_trial_class(self):
        from .luthier_polarization_trial import PolarizationTrial
        return PolarizationTrial

    def configure_polarization(self):
        from .luthier_polarization_trial import PolarizationSolver, PolarizationTrial
        self.register(PolarizationMeasurement,self.get_polarization_measurement_class(),singleton=True)
        self.register(PolarizationSolver,self.get_polarization_solver_class(),singleton=True)
        self.register(PolarizationTrial,self.get_polarization_trial_class(),singleton=True)
