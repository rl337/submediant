"""Independent adaptive references for struck bars and ringing harp courses."""
from math import tau

import numpy as np
from scipy.integrate import solve_ivp

from submediant.component_model import RATE, require
from submediant.harp_motion import HarpCourse, HarpMotion
from submediant.mallet_contact import MalletContact
from submediant.struck_bar_response import contact_pulse
from submediant.xylophone_compiler import BEAM_ROOTS
from submediant.xylophone_runtime import shape_weight


OBSERVATIONS = {
    "pedal_motion": ("unchanged", "cents_error", "free_error", "state_error", "work_residual"),
    "strike_bar": ("fit_us", "support_frames", "pulse_error_mdb", "relative_error", "duration_error"),
}


def _ratio(energies):
    require(np.isfinite(energies).all() and min(energies) >= 0 and energies[0] > 0
            and sum(energies[1:]) > 0, "No measurable bar response")
    return 10*np.log10(sum(energies[1:])/energies[0])


def _shapes(position):
    weights = np.array([shape_weight(root, position) for root in BEAM_ROOTS])
    require(weights[0] >= .01, "Strike near fundamental node")
    return weights


def _target(weights, omega, stiffness, speed):
    # The reference uses absolute modal coordinates, unlike the unit-motion solver.
    shape = np.sqrt(weights)

    def separation(_, y):
        return y[0]-shape @ y[1:5]

    separation.terminal = True
    separation.direction = -1

    def rates(t, y):
        force = stiffness*max(separation(t, y), 0.)**1.5
        return np.r_[y[5:], -force/.024, shape*force/.05 - omega**2*y[1:5]]

    def integrate(step):
        initial = np.zeros(10)
        initial[5] = speed
        result = solve_ivp(rates, (0., .01), initial, method="DOP853", max_step=step,
                           rtol=1e-10, atol=1e-13, events=separation)
        require(result.status == 1 and result.t[-1] > 0., "Unresolved separation")
        y = result.y[:, -1]
        energy = .025*(y[6:]**2+(omega*y[1:5])**2)
        require(abs((sum(energy)+.012*y[5]**2)/(.012*speed**2)-1) <= 1e-6, "Reference energy drift")
        return _ratio(energy), result.t[-1]

    coarse, fine = integrate(20e-6), integrate(10e-6)
    require(abs(coarse[0]-fine[0]) <= 1e-5 and abs(coarse[1]/fine[1]-1) <= 1e-6,
            "Bar reference did not converge")
    return fine


def _pulse(weights, omega, time_s):
    pulse = contact_pulse(float(time_s))
    spectrum = np.exp(-1j*np.outer(omega, np.arange(len(pulse))/RATE)) @ pulse
    return _ratio(weights*abs(spectrum)**2), len(pulse)


def _frequency(trace):
    x = trace[:, 0]
    crossings = np.flatnonzero((x[:-1] <= 0) & (x[1:] > 0))
    require(len(crossings) >= 2, "No settled frequency")
    times = crossings-x[crossings]/(x[crossings+1]-x[crossings])
    return RATE/np.mean(np.diff(times))


class ImpactActions:
    def __init__(self, harp: HarpMotion, mallet: MalletContact):
        self.harp, self.mallet = harp, mallet
        self.fits = {}

    def strike_bar(self, *, position: float, stiffness: float, speed: float):
        hz = 440*(np.array(BEAM_ROOTS)/BEAM_ROOTS[0])**2
        omega = tau*hz
        if stiffness not in self.fits:
            calibration = _shapes(.37)
            level, _ = _target(calibration, omega, stiffness, 1.4)
            self.fits[stiffness] = min(np.geomspace(1e-5, 1e-3, 201),
                                       key=lambda t: abs(_pulse(calibration, omega, t)[0]-level))
        fit = self.fits[stiffness]
        weights = _shapes(position)
        target, duration = _target(weights, omega, stiffness, speed)
        pulse, support = _pulse(weights, omega, fit)
        result = self.mallet.strike(hz, weights, .05, .024, stiffness, speed, 1536000, 15360)
        require(len(result.energies_j) == len(weights), "Wrong number of modal energies")
        baseline = abs(pulse-target)
        return dict(fit_us=round(fit*1e6), support_frames=support, pulse_error_mdb=round(1000*baseline),
                    relative_error=abs(_ratio(result.energies_j)-target)/baseline,
                    duration_error=abs(result.duration_s/duration-1))

    def pedal_motion(self, *, index: int, hz: float, discs: bool, target_hz: float):
        start, n = 913, 240
        w, target = tau*hz, tau*target_hz
        course = HarpCourse(index, hz, .003, discs)
        initial = (.0001, 0.)
        free, trial = [self.harp.trajectory(course, initial, start+n+2400, letter=0,
                                           cents=cents, start=start, travel=n) for cents in (0, 100)]
        trace, work = trial
        require(trace.shape == (start+n+2401, 2) and np.isfinite(trace).all(), "Missing trajectory")
        times = np.arange(n+1)/RATE
        phase = start*w/RATE

        def rates(t, y):
            return y[1], -(w*w+(target*target-w*w)*t/times[-1])*y[0]

        ref = solve_ivp(rates, (0., times[-1]), .0001*np.array([np.cos(phase), -w*np.sin(phase)]),
                        method="DOP853", t_eval=times, rtol=1e-12, atol=1e-16)
        require(ref.success, "Harp reference failed")
        error = (trace[start:start+n+1]-ref.y.T)/[.0001, .0001*w]
        x, v = trace[-1]
        launch = .0015*(.0001*w)**2
        return dict(unchanged=trace.tobytes()==free[0].tobytes() and work == 0.,
                    cents_error=abs(1200*np.log2(_frequency(trace[start+n:])/target_hz)),
                    free_error=abs(1200*np.log2(_frequency(free[0][start+n:])/hz)),
                    state_error=np.max(np.linalg.norm(error, axis=1)),
                    work_residual=abs((.0015*(v*v+(target*x)**2)-work)/launch-1))
