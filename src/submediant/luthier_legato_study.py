"""MOVE16 and XS05. Matched Cedar endpoints and independent G01 energy references."""
from dataclasses import asdict, dataclass
from hashlib import sha256
from math import log2, pi, sqrt
from pathlib import Path

import numpy as np
from scipy.integrate import quad
from scipy.linalg import expm

from .component_model import RATE, require
from .guitar_candidate import TUNING
from .guitar_scale import GuitarScale
from .luthier_hand_study import triangle
from .luthier_slide_study import SlideMeasurement, TARGETS
from .luthier_slide_trial import SlideLoss


PROTOCOL = dict(
    id='MOVE16-XS05-v1', rate_hz=RATE, frames=480, modes=4, initial_j=.0001,
    impact_ns=.00006, release_m=.00015, position=.4, drag_ns_m=.08,
    mute_fractions=[None,.125,.25], amplitudes_m=[.0001,.0002], frets=[5,10],
    hypothesis='At matched endpoints, hand actions distinguish longitudinal travel, '
               'fret changes, new finger attacks and residual energy. Geometric stretching '
               'predicts fourfold initial pitch excursion on doubled displacement.',
    rule='MOVE16. Exact crossing frames and actions, travel within 1e-10 m, initial and '
         'remaining energies within 1e-9 J. Reduce summed energy and event errors. '
         'Each mute reduces energy and its position changes energy by over 1e-7 J. '
         'XS05. Both frets resolve positive excursion within 1e-5 cent, reduce summed '
         'error against fixed tension and give a cents ratio within .01 of four.',
    scope='Local synthetic post-transition G01 snapshot. No pickup, body or handling.')


@dataclass(frozen=True)
class Gesture:
    start: int
    end: int
    kind: str
    mute_fraction: float | None


def length(course, pitch):
    return course.length_m*2**((TUNING[0]-pitch)/12)


def modes(course, pitch):
    l = length(course,pitch)
    mass = course.linear_density_kg_m*l/2
    hz = 440*2**((TUNING[0]-69)/12)
    omega = np.array([2*pi*course.partial(hz,pitch-TUNING[0],n)[0]
                      for n in range(1,PROTOCOL['modes']+1)])
    return mass, omega


def reference(course, g):
    """Independent quadrature of release shape and exact linear propagation."""
    p = PROTOCOL
    mass, omega = modes(course,g.end)
    n = p['modes']
    state = np.zeros(2*n)
    state[n] = sqrt(2*p['initial_j']/mass)
    k = np.arange(1,n+1)*pi
    if g.kind=='hammer':
        state[n:] += np.sin(k*p['position'])*p['impact_ns']/mass
    if g.kind=='pull':
        state[:n] = p['release_m']*triangle(p['position'],64)[:n]
    drag = np.zeros((n,n))
    if g.mute_fraction is not None:
        shape = np.sin(k*g.mute_fraction)
        drag = p['drag_ns_m']*np.outer(shape,shape)
    operator = np.block([[np.zeros((n,n)),np.eye(n)],[-np.diag(omega**2),-drag/mass]])

    def energy(x):
        return float(mass/2*(sum(x[n:]**2)+sum((x[:n]*omega)**2)))

    final = expm(operator*p['frames']/RATE)@state
    return dict(launch_j=energy(state), remaining_j=energy(final),
                travel_m=abs(length(course,g.start)-length(course,g.end)) if g.kind=='slide' else 0.,
                crossings=TARGETS if g.kind=='slide' else [],
                landed=int(g.kind=='hammer'), lifted=int(g.kind=='pull'),
                finger_attacks=int(g.kind in ('hammer','pull')), new_picks=0)


def stretch_reference(course, fret, amplitude):
    hz = 440*2**((TUNING[0]-69)/12)
    static = course.partial(hz,fret,1)[0]
    l = length(course,TUNING[0]+fret)
    slope = pi*amplitude/l
    # Mean elongation of a sinusoid over the speaking segment.
    strain, error = quad(lambda t: sqrt(1+(slope*np.cos(pi*t))**2)-1,0.,1.,epsabs=1e-14)
    require(error < 1e-12, 'Inconclusive. Unresolved extension')
    extra = course.young_pa*pi*(course.core_diameter_m/2)**2*strain
    shifted = sqrt(static**2+extra/(4*l*l*course.linear_density_kg_m))
    return dict(fret=fret, amplitude_m=amplitude, static_hz=static,
                target_cents=1200*log2(shifted/static), fixed_cents=0.)


class LegatoMeasurement:
    def __init__(self, scale: GuitarScale, slide: SlideMeasurement, loss: SlideLoss):
        self.course, self.slide, self.loss = scale.courses[0], slide, loss

    def baseline(self):
        p = PROTOCOL
        gestures = []
        for start, end, finger in ((45,50,'hammer'),(50,45,'pull')):
            for kind in ('slide','bend',finger):
                # No dedicated finger action in the P30 controls. Use the linked slide proxy.
                native = 'bend' if kind=='bend' else 'slide'
                pose, _ = self.slide.capture(start,1 if end>start else -1,native)
                frames = self.loss.trace(pose['segments'],127)[0]
                travel = abs(length(self.course,end)-length(self.course,start)) if frames else 0.
                for mute in p['mute_fractions']:
                    g = Gesture(start,end,kind,mute)
                    before = dict(launch_j=p['initial_j'], remaining_j=p['initial_j'],
                                  travel_m=travel, crossings=frames, landed=0, lifted=0,
                                  finger_attacks=0, new_picks=0)
                    gestures.append(dict(gesture=asdict(g), native=native, segments=pose['segments'],
                                         before=before, target=reference(self.course,g)))
        stretch = [stretch_reference(self.course,f,a) for f in p['frets'] for a in p['amplitudes_m']]
        return dict(protocol=p, gestures=gestures, stretch=stretch, course=asdict(self.course),
                    native=self.slide.bank.implementation_id, comparator=type(self.loss).__qualname__,
                    measurement_sha256=sha256(Path(__file__).read_bytes()).hexdigest())


class LegatoStudyConfig:
    def get_legato_measurement_class(self): return LegatoMeasurement
    def get_legato_solver_class(self):
        from .luthier_legato_trial import LegatoSolver
        return LegatoSolver

    def get_legato_trial_class(self):
        from .luthier_legato_trial import LegatoTrial
        return LegatoTrial

    def configure_legato(self):
        from .luthier_legato_trial import LegatoSolver, LegatoTrial
        self.register(LegatoMeasurement,self.get_legato_measurement_class(),singleton=True)
        self.register(LegatoSolver,self.get_legato_solver_class(),singleton=True)
        self.register(LegatoTrial,self.get_legato_trial_class(),singleton=True)
