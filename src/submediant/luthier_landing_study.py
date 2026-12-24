"""STR02. Measure selective damping of one old guitar partial and separate pick work."""
from dataclasses import asdict, dataclass
from hashlib import sha256
import math
from pathlib import Path

from .component_model import RATE, require
from .guitar_candidate import GuitarPhysicsCompiler, GuitarPhysicsModel
from .guitar_scale import GuitarScale


PROTOCOL = dict(
    id='STR02-v1', string=1, fret=0, harmonic=2, rate_hz=RATE,
    ages_frames=[0, 18, 36, 54], initial_modal_m=.0001, contact_frames=72,
    positions=[.25, .5], damper_ns_m=.8, substeps=4,
    max_relative_energy_error=.01, node_tolerance=1e-8, step_gain_tolerance=1e-12,
    pick_speeds_m_s=[.35, .65], pick_stiffness_n_m=300., release_extension_m=.00025,
    reference_substeps=[8, 16], reference_tolerance=1e-7, max_pick_error=.01,
    hypothesis='A passive point damper improves on free decay at every antinode '
               'landing. Match final energy within 1%, preserve node energy relative '
               'to free decay within 1e-8 of incoming energy, forbid gains above '
               'roundoff at every substep. Separately predict pick separation time '
               'and work within 1% of refined simulations for prescribed force '
               'and deflection-triggered release at each speed.',
    scope='One G01 partial, synthetic mechanical controls. No pickup, body, noise or audio.')


@dataclass(frozen=True)
class LandingMode:
    """Unit peak sine shape. The native compiler reports damped frequency."""
    mass_kg: float
    hz: float
    gamma_s: float

    @property
    def stiffness(self):
        return self.mass_kg*((2*math.pi*self.hz)**2+self.gamma_s**2)

    def energy(self, x, v):
        return .5*(self.stiffness*x*x+self.mass_kg*v*v)

    def exact(self, x, v, seconds, resistance=0.):
        """Analytic free tail, with optional added modal viscous resistance."""
        g = self.gamma_s+resistance/(2*self.mass_kg)
        w = math.sqrt(self.stiffness/self.mass_kg-g*g)
        decay = math.exp(-g*seconds)
        c, s = math.cos(w*seconds), math.sin(w*seconds)/w
        return (decay*(x*c+(v+g*x)*s),
                decay*(v*c-(g*v+self.stiffness/self.mass_kg*x)*s))


def reference_pick(mode, speed, feedback, refinement):
    """Independent adaptive integration to first separation, including string work."""
    from scipy.integrate import solve_ivp

    p = PROTOCOL
    def extension(t, state):
        return speed*t-(state[0] if feedback else 0.)

    def equations(t, state):
        x, v, _ = state
        force = p['pick_stiffness_n_m']*extension(t, state)
        return v, (force-mode.stiffness*x)/mode.mass_kg-2*mode.gamma_s*v, force*v

    def separation(t, state):
        return extension(t, state)-p['release_extension_m']

    separation.terminal = True
    result = solve_ivp(equations, (0., .005), (0., 0., 0.), method='DOP853',
                       max_step=1/(RATE*refinement), rtol=1e-11, atol=1e-16,
                       events=separation)
    require(result.status == 1, 'Inconclusive. Missing pick separation')
    return dict(time_s=float(result.t[-1]), work_j=float(result.y[2, -1]))


class LandingMeasurement:
    def __init__(self, compiler: GuitarPhysicsCompiler, scale: GuitarScale):
        self.compiler, self.scale = compiler, scale

    def baseline(self):
        p = PROTOCOL
        model = GuitarPhysicsModel(scale=self.scale)
        partial = self.compiler.string_modes(model, model.tuning[0], 'string-1')[1]
        require(partial.harmonic == 2, 'Inconclusive. Missing second mode')
        course = self.scale.courses[0]
        mode = LandingMode(course.length_m*course.linear_density_kg_m/2,
                           partial.frequency_hz, partial.gamma)
        duration = p['contact_frames']/RATE
        rows = []
        for age in p['ages_frames']:
            x, v = mode.exact(p['initial_modal_m'], 0., age/RATE)
            free = mode.energy(*mode.exact(x, v, duration))
            for position in p['positions']:
                shape = math.sin(2*math.pi*position)
                resistance = p['damper_ns_m']*shape**2
                target = mode.energy(*mode.exact(x, v, duration, resistance))
                rows.append(dict(age_frames=age, position=position, x_m=x, v_m_s=v,
                                 incoming_j=mode.energy(x, v), free_j=free,
                                 target_j=target, free_error=abs(free/target-1)))
        picks = []
        for feedback in (False, True):
            for speed in p['pick_speeds_m_s']:
                base, refined = [reference_pick(mode, speed, feedback, n)
                                 for n in p['reference_substeps']]
                change = max(abs(base[k]/refined[k]-1) for k in base)
                require(change <= p['reference_tolerance'], 'Inconclusive. Pick refinement')
                picks.append(dict(speed_m_s=speed, feedback=feedback,
                                  target=refined, relative_change=change))
        return dict(protocol=p, compiler=self.compiler.implementation_for(model),
                    mode=asdict(mode), cases=rows, picks=picks,
                    measurement_sha256=sha256(Path(__file__).read_bytes()).hexdigest())


class LandingStudyConfig:
    def get_landing_measurement_class(self): return LandingMeasurement

    def get_landing_contact_class(self):
        from .luthier_landing_trial import LandingContact
        return LandingContact

    def get_landing_trial_class(self):
        from .luthier_landing_trial import LandingTrial
        return LandingTrial

    def configure_landing(self):
        from .luthier_landing_trial import LandingContact, LandingTrial
        self.register(LandingMeasurement, self.get_landing_measurement_class(), singleton=True)
        self.register(LandingContact, self.get_landing_contact_class(), singleton=True)
        self.register(LandingTrial, self.get_landing_trial_class(), singleton=True)
