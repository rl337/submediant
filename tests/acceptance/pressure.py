"""Independent analytical controls for complex spectra and reduced lip motion."""
from math import cos, pi, sin, sqrt

import numpy as np
from scipy.optimize import brentq
from scipy.integrate import solve_ivp
from scipy.signal import find_peaks

from submediant.pressure_analysis import BoreIdentifier, PressureProbe, LipSystem, LipStability
from submediant.wind_excitation import WindMode

from submediant.component_model import require

from .outlet import observations


W, L = 400*pi, 320*pi


def doublet(spacing):
    frequencies = np.arange(350., 476.)
    hold = (frequencies >= 400+spacing/3) & (frequencies <= 400+2*spacing/3)
    s = 2j*pi*frequencies
    response = np.zeros_like(s)
    poles, residues = [], []
    for frequency, damping, gain, offset in [(400, .01, 2., 400), (400+spacing, .012, 1.5, -200)]:
        omega = 2*pi*frequency
        pole = omega*(-damping+1j*sqrt(1-damping**2))
        poles.append(pole)
        residues.append((pole*gain+offset)/(2*(pole+damping*omega)))
        response += (s*gain+offset)/(s*s+2*s*omega*damping+omega**2)
    return frequencies, response, hold, np.array(poles), np.array(residues)


def tube(extension):
    hz = np.arange(110, 711, 30)
    angle = 2*pi*hz*(.43+extension)/344
    pressure = np.cos(angle)
    flow = 1j*np.sin(angle)
    return np.column_stack((pressure, flow))


def hopf(cup, theta):
    # Eliminate b using the imaginary part, then solve the real polynomial in omega².
    c = 1+cup/50

    def drive(r):
        return -(.24*L*(W**2-c*r)+40*(L**2-r))/(100*L**2*cos(theta))

    def real(r):
        return (W**2-c*r)*(L**2-r)-40*.24*L*r-100*drive(r)*r*L**2*sin(theta)/W

    r = brentq(real, (.24*L*W**2+40*L**2)/(.24*L*c+40), 2*W**2)
    return 3000*drive(r), sqrt(r)/(2*pi)


def growth(pressure):
    roots = np.roots(np.polyadd(np.polymul([1, 40, W**2], [1, .24*L, L**2]),
                                [100*pressure/3000*L**2, 0]))
    return max(roots.real)


def wave_inputs(width, a, b):
    def truth(t, x):
        return np.array([a*np.exp(-.5*((t-x-70)/width)**2),
                         b*np.exp(-.5*((t+x-110)/width)**2)])

    known = truth(np.arange(288), 0.)
    pressure = np.column_stack([truth(np.arange(289)-.5, x).sum(axis=0)
                                for x in (-.5/.975, .5/.975)])
    z = 1.18*349.5/(np.pi*.0095**2)
    return known, pressure, (known[0]-known[1])/z, z


def score_pulse(provider, width, a, b):
    truth, pressure, flow, z = wave_inputs(width, a, b)
    def estimate(q):
        r = provider.separate(pressure.copy(), q.copy(), z)
        return np.stack((r.outgoing_pa, r.incoming_pa))
    measured = estimate(flow)
    return [float(np.max(abs(measured-truth))),
            int(max(abs(np.argmax(abs(x))-np.argmax(abs(y))) for x, y in zip(truth, measured) if x.any())),
            float(np.max(abs(estimate(-flow)-truth)))]


OBSERVATIONS = {
    'predict_notch': ('pairs', 'pole', 'residue', 'error', 'minimum', 'single'),
    'recover_plane': ('bins', 'error', 'fraction', 'shift', 'rejections'),
    'rotate_aperture': ('gain', 'phase', 'pressure', 'frequency', 'change'),
    'continue_onset': ('growth', 'sign', 'closure', 'frequency', 'delay', 'earlier', 'missed'),
}


class PressureActions:
    def __init__(self, identifier: BoreIdentifier, probe: PressureProbe,
                 stability: LipStability, control: WindMode):
        self.identifier, self.probe = identifier, probe
        self.stability, self.control = stability, control

    def predict_notch(self, *, spacings_hz: list):
        errors, single, shifts, poles, residues = [], [], [], [], []
        reference = iter(observations()['doublets'])
        for spacing in spacings_hz:
            f, y, h, p, r = doublet(spacing)
            for count in [1, 2]:
                modes = self.identifier.fit(f[~h], y[~h], count)
                prediction = sum(m.response(f[h]) for m in modes)
                delta = (prediction-y[h])/max(abs(y[~h]))
                if count == 1:
                    single.append(max(abs(delta)))
                    continue
                errors.extend([max(abs(delta.real)), max(abs(delta.imag))])
                shifts.append(abs(np.argmin(abs(prediction))-np.argmin(abs(y[h]))))
                for mode, root, residue in zip(modes, p, r, strict=True):
                    poles.append(abs(mode.pole-root))
                    residues.extend([abs(mode.residue-residue),
                                     abs(mode.residue-complex(*next(reference)[1:]))])
        return dict(pairs=len(poles), pole=float(max(poles)), residue=float(max(residues)),
                    error=float(max(errors)), minimum=int(max(shifts)), single=float(min(single)))

    def recover_plane(self, *, extension_mm: int, noise_pa: float):
        z = 344*1.2/(pi*.007**2)
        mixer = np.array([[1, .4j], [.7j, 1], [.5-.1j, .6+.2j]])
        states = np.array([[1, 0], [0, 1], [1, 1], [1, -1j]])
        calibration = self.probe.calibrate(states, states @ mixer.T, z)
        rejected = 0
        for x, m in [(np.tile(states[0], (4, 1)), mixer), (states, np.tile(mixer[0], (3, 1)))]:
            try:
                self.probe.calibrate(x, x @ m.T, z)
            except ValueError:
                rejected += 1
        exact, errors, fractions = [], [], []
        for length in (0, extension_mm/1000):
            x = tube(length)
            truth = z*x[:, 0]/x[:, 1]
            channels = x @ mixer.T
            estimate, _ = calibration.estimate(channels, 0.)
            scale = np.where(abs(x[:, 0]) < 1e-14, z, abs(truth))
            errors.extend(abs(estimate-truth)/scale)
            noisy = channels + noise_pa*np.exp(1j*np.arange(channels.size).reshape(channels.shape))
            value, bound = calibration.estimate(noisy, noise_pa)
            fractions.extend(abs(value-truth)/bound)
            exact.append(estimate/z)
        return dict(bins=len(errors), error=float(max(errors)), fraction=float(max(fractions)),
                    shift=float(max(abs(exact[1]-exact[0]))), rejections=rejected)

    def rotate_aperture(self, *, cups_ml: list, degrees: int):
        gains, phases, pressures, frequencies, changes = [], [], [], [], []
        for cup in cups_ml:
            thresholds = []
            for theta in (0, degrees*pi/180):
                system = LipSystem(200, 160, cup, theta)
                signal = self.stability.forced(system, 48000, 9600)
                observed = 2*np.mean(signal[-2400:]*np.exp(-1j*W*np.arange(7200, 9600)/48000))
                target = -L**2/(L**2-W**2+1j*.24*L*W)*np.exp(1j*theta)
                gains.append(abs(observed/target-1))
                phases.append(abs(np.angle(observed/target)))
                pressure, hz = self.stability.threshold(system, 3000)
                expected, frequency = hopf(cup, theta)
                pressures.append(abs(pressure-expected))
                frequencies.append(abs(hz-frequency))
                thresholds.append(pressure)
            changes.append(abs(thresholds[0]-thresholds[1]))
        return dict(gain=float(max(gains)), phase=float(max(phases)), pressure=max(pressures),
                    frequency=float(max(frequencies)), change=min(changes))

    def continue_onset(self, *, ramps_ms: list, seeds_pa: list):
        system = LipSystem(200, 160, 0, 0)
        threshold, _ = self.stability.threshold(system, 3000)
        errors, signs, closures, frequencies = [], [], [], []
        for offset in [-100, 100, 200]:
            pressure = threshold+offset
            values = self.control.traces([pressure/3000], 1e-5, 24000, 3840, 200, 40, 100,
                                         lip_hz=160, damping=.12)[:, 0]
            peaks = find_peaks(values)[0][8:]
            slope = np.polyfit(peaks/24000, np.log(values[peaks]), 1)[0]
            errors.append(abs(slope-growth(pressure)))
            signs.append(slope*offset > 0)
            if offset > 0:
                period, point = self.stability.cycle(system, pressure, .1)
                matrix = system.matrix(pressure)
                result = solve_ivp(lambda t, x: matrix @ x-.1*(x @ x)*x, (0, period), point,
                                   method='DOP853', rtol=1e-11, atol=1e-13)
                require(result.success, 'Cycle integration failed')
                closures.append(np.linalg.norm(result.y[:, -1]-point)/np.linalg.norm(point))
                frequencies.append(1/period)
        delays, earlier, missed = [], [], 0
        for ramp in ramps_ms:
            times = [self.stability.attack(system, threshold-100, threshold+500, ramp/1000,
                                           1., seed, .01, .1) for seed in seeds_pa]
            missed += times.count(None)
            delays.extend(t-ramp/6000 for t in times if t is not None)
            earlier.append(None not in times and times[0] > times[1])
        return dict(growth=float(max(errors)), sign=all(signs), closure=float(max(closures)),
                    frequency=float(min(frequencies)), delay=min(delays, default=0.),
                    earlier=all(earlier), missed=missed)
