"""STR07. Measure pair interference and retained state under a harp pedal."""
from dataclasses import asdict, dataclass
from hashlib import sha256
from pathlib import Path

import numpy as np
from scipy.integrate import solve_ivp

from .component_model import RATE, require
from .luthier_bridge import BridgeSolver, MechanicalSystem


PROTOCOL = dict(
    id='STR07-v1', rate_hz=RATE, pair_hz=220., detunings_hz=[0., 2.], pair_seconds=2,
    displacement_m=.0001, modal_mass_kg=.003, pedal_letter=0, change_cents=100,
    lead_frames=913, travel_frames=240, settled_frames=2400,
    max_spacing_error_s=.005, max_null_fraction=1e-7, unison_tolerance=1e-9,
    max_cents=1., max_state_error=2e-5, max_work_residual=1e-9,
    hypothesis='Independent tuning produces four half-second spaced minima at 2 Hz '
               'and none at unison. Changing stiffness on eligible ringing strings '
               'alone reaches target without restarting motion. Require every gate.',
    scope='Lossless independent coordinates. Unit gain, no board, grazing or new attacks.')


@dataclass(frozen=True)
class HarpString:
    index: int
    hz: float
    discs: bool


# Ground truth lists physical targets explicitly, independently of the selector.
STRINGS = (HarpString(0, 55., False), HarpString(1, 61.74, True),
           HarpString(7, 110., True), HarpString(8, 123.48, True),
           HarpString(14, 220., True), HarpString(21, 440., False))
ELIGIBLE = (7, 14)


def static_trace(solver, hz, frames, initial):
    mass = PROTOCOL['modal_mass_kg']
    system = MechanicalSystem([[mass]], [[mass*(2*np.pi*hz)**2]], [[0.]], [[1.]])
    step = solver.compile(system)
    trace = np.empty((frames+1, 2))
    trace[0] = initial
    for i in range(frames):
        trace[i+1] = step.transition @ trace[i]
    return trace


def measure_pair(envelope):
    p = PROTOCOL
    require(envelope.shape == (p['pair_seconds']*RATE+1,) and np.isfinite(envelope).all(),
            'Inconclusive. Invalid pair trace')
    minima = np.flatnonzero((envelope[1:-1] < envelope[:-2]) &
                            (envelope[1:-1] <= envelope[2:]) &
                            (envelope[1:-1] < .5)) + 1
    return dict(minima_s=(minima/RATE).tolist(), spacing_s=(np.diff(minima)/RATE).tolist(),
                min_gain=float(envelope.min()), max_gain=float(envelope.max()),
                max_unison_error=float(np.max(abs(envelope-1))))


def reference(string, target):
    """Integrate the continuous linear stiffness ramp from a free oscillator."""
    p = PROTOCOL
    w = 2*np.pi*string.hz
    phase = w*p['lead_frames']/RATE
    initial = p['displacement_m']*np.array([np.cos(phase), -w*np.sin(phase)])
    times = np.arange(p['travel_frames']+1)/RATE

    def rhs(t, state):
        w2 = w*w + ((2*np.pi*target)**2-w*w)*t/times[-1]
        return state[1], -w2*state[0]

    result = solve_ivp(rhs, (0., times[-1]), initial, method='DOP853', t_eval=times,
                       rtol=1e-12, atol=1e-16)
    require(result.success, 'Inconclusive. Harp reference failed')
    return result.y.T


def score(string, target, expected, trace, work):
    p = PROTOCOL
    n = p['travel_frames']
    require(trace.shape == (n+p['settled_frames']+1, 2) and np.isfinite(trace).all()
            and np.isfinite(work), 'Inconclusive. Harp state missing')
    w = 2*np.pi*string.hz
    deviation = (trace[:n+1]-expected)/[p['displacement_m'], w*p['displacement_m']]
    # Successive positive crossings avoid using the requested tuning in the estimator.
    x = trace[n:, 0]
    crossings = np.flatnonzero((x[:-1] <= 0) & (x[1:] > 0))
    require(len(crossings) >= 2, 'Inconclusive. No settled frequency')
    times = crossings-x[crossings]/(x[crossings+1]-x[crossings])
    hz = RATE/np.mean(np.diff(times))
    return dict(settled_hz=float(hz), error_cents=float(1200*np.log2(hz/target)),
                state_error=float(np.max(np.linalg.norm(deviation, axis=1))), work_j=float(work))


class HarpMeasurement:
    def __init__(self, solver: BridgeSolver):
        self.solver = solver

    def unchanged(self, hz, frames):
        p = PROTOCOL
        return static_trace(self.solver, hz, frames, [p['displacement_m'], 0.])

    def baseline(self):
        p = PROTOCOL
        # Frozen single-frequency control, equivalent to two coincident equal gains.
        w = 2*np.pi*p['pair_hz']
        x, v = self.unchanged(p['pair_hz'], RATE*p['pair_seconds']).T
        pair = measure_pair(np.hypot(x, v/w)/p['displacement_m'])
        rows = []
        for s in STRINGS:
            eligible = s.index in ELIGIBLE
            target = s.hz * (2**(p['change_cents']/1200) if eligible else 1.)
            expected = reference(s, target)
            trace = self.unchanged(s.hz, p['lead_frames']+p['travel_frames']+p['settled_frames'])
            free = score(s, target, expected, trace[p['lead_frames']:], 0.)
            if not eligible:
                require(free['state_error'] < 1e-9, 'Inconclusive. Reference free decay')
            rows.append(dict(string=asdict(s), eligible=eligible, target_hz=target, free=free,
                             reference_sha256=sha256(expected.astype('<f8').tobytes()).hexdigest()))
        return dict(protocol=p, solver=self.solver.implementation_id,
                    measurement_sha256=sha256(Path(__file__).read_bytes()).hexdigest(),
                    pairs=[dict(detuning_hz=d, control=pair) for d in p['detunings_hz']],
                    pedal=rows)


class HarpStudyConfig:
    def get_harp_measurement_class(self): return HarpMeasurement

    def get_harp_action_class(self):
        from .luthier_harp_trial import HarpAction
        return HarpAction

    def get_harp_trial_class(self):
        from .luthier_harp_trial import HarpTrial
        return HarpTrial

    def configure_harp(self):
        from .luthier_harp_trial import HarpAction, HarpTrial
        self.register(HarpMeasurement, self.get_harp_measurement_class(), singleton=True)
        self.register(HarpAction, self.get_harp_action_class(), singleton=True)
        self.register(HarpTrial, self.get_harp_trial_class(), singleton=True)
