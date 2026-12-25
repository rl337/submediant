"""STR05. First intersection and energy of a freely ringing bass mode."""
from dataclasses import asdict, dataclass
from hashlib import sha256
from pathlib import Path

from scipy.optimize import brentq

from .component_model import RATE, require
from .luthier_landing_study import LandingMode


MODE = LandingMode(.012, 55., 1.5)
PROTOCOL = dict(
    id='STR05-v1', mode=asdict(MODE), sample_rate=RATE, duration_frames=1920,
    gap_m=.001, retreat_m_s=[0.,.005], release_mm=[.5,.95,1.,1.03,1.12,1.5,2.],
    stiffness_n_m15=1e6, approach_s_m=1.8, subdivisions=[2,4],
    hypothesis='One-sided board contact follows the free crossing within one frame and '
               'reduces final energy above contact. Preserve free state below contact.',
    rule='No tensile force or false contacts. No-hit energy and position errors below '
         '1e-8 of initial energy and amplitude. Positive impulse, reduced energy and '
         'timing gate on each hit. Final energy change on step halving below 1e-5 '
         'of starting energy. Unresolved refinement is inconclusive.')


@dataclass(frozen=True)
class BoardRelease:
    amplitude_m: float
    retreat_m_s: float

    def gap(self, t):
        return PROTOCOL['gap_m'] + self.retreat_m_s*t

    def crossing(self):
        # The earliest positive lobe is largest and the board never approaches.
        # The maximum of displacement minus gap occurs as velocity falls to
        # board speed between the first quarter and half cycle.
        def free(t):
            return MODE.exact(-self.amplitude_m, 0., t)
        peak = brentq(lambda t: free(t)[1]-self.retreat_m_s, .25/MODE.hz, .5/MODE.hz+1e-12)
        if free(peak)[0] <= self.gap(peak):
            return None
        return brentq(lambda t: free(t)[0]-self.gap(t), 0., peak)


class CollisionMeasurement:
    def baseline(self):
        rows = []
        for speed in PROTOCOL['retreat_m_s']:
            for mm in PROTOCOL['release_mm']:
                release = BoardRelease(mm*.001, speed)
                x, v = MODE.exact(-release.amplitude_m, 0., PROTOCOL['duration_frames']/RATE)
                hit = release.crossing()
                if hit is not None:
                    require(abs(MODE.exact(-release.amplitude_m, 0., hit)[0]-release.gap(hit))
                            < 1e-10, 'Inconclusive crossing')
                rows.append(dict(release=asdict(release), free_x_m=x, free_energy_j=MODE.energy(x,v),
                                 initial_j=MODE.energy(release.amplitude_m,0.), crossing_s=hit))
        return dict(protocol=PROTOCOL, cases=rows, reference='STR02 LandingMode.exact, local synthetic data',
                    measurement_sha256=sha256(Path(__file__).read_bytes()).hexdigest())


class CollisionStudyConfig:
    def get_collision_measurement_class(self): return CollisionMeasurement

    def get_collision_solver_class(self):
        from .luthier_collision_trial import BoardContact
        return BoardContact

    def get_collision_trial_class(self):
        from .luthier_collision_trial import CollisionTrial
        return CollisionTrial

    def configure_collision(self):
        from .luthier_collision_trial import BoardContact, CollisionTrial
        self.register(CollisionMeasurement, self.get_collision_measurement_class(), singleton=True)
        self.register(BoardContact, self.get_collision_solver_class(), singleton=True)
        self.register(CollisionTrial, self.get_collision_trial_class(), singleton=True)
