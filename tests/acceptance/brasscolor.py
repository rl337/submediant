"""Independent spectral observation for isolated brass stages."""
from hashlib import sha256
from pathlib import Path

import numpy as np

from submediant.brass_color import BellShelf, BrassCutoff, DiodeLowpass


def probe():
    phase = 2*np.pi*np.arange(2048)/2048
    cycle = (.55*np.sin(19*phase)+.23*np.sin(181*phase)).astype('<f4')
    return np.tile(cycle, 2)


def spectrum(samples):
    y = np.asarray(samples, float)
    if y.shape != (4096,) or not np.isfinite(y).all():
        raise ValueError('Expected two finite periods')
    bins = np.fft.rfft(y[2048:])/2048
    power = abs(bins)**2
    if not power.sum() > 0:
        raise ValueError('Silent spectrum')
    return bins, float(power[np.fft.rfftfreq(2048, 1/48000) > 2000].sum()/power.sum())


def errors(samples, target):
    measured, high = spectrum(samples)
    expected, reference = spectrum(target)
    return float(np.linalg.norm(measured-expected)/np.linalg.norm(expected)), abs(high-reference)


def references():
    path = Path(__file__).parents[1]/'fixtures/brasscolor/outputs.f32'
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != '0d049fed2e41411a72dcedb37036b3b37f1b6e9838d5f6b6766f8113317e3904':
        raise ValueError('Changed brass spectrum reference')
    return np.frombuffer(raw, '<f4').reshape(4, 4096)


OBSERVATIONS = {'predict_cutoff': ('error_hz', 'fixed_hz', 'lag_hz'),
                'move_cutoff': ('relative', 'fixed', 'reset'),
                'brass_color': ('spectral_error', 'fraction_error', 'bypass_error')}


class BrasscolorActions:
    def __init__(self, bell: BellShelf, diode: DiodeLowpass, cutoff: BrassCutoff):
        self.cutoff = cutoff
        self.bell = bell
        self.diode = diode

    def predict_cutoff(self, gesture: str):
        # Independent host block observations. See luthier2-brass-controls.md.
        path = Path(__file__).parents[1]/'fixtures/brasscolor/cutoffs.f32'
        raw = path.read_bytes()
        if sha256(raw).hexdigest() != '75c44422cf2f944057e64e43503a4b8ae00942a42235c0f5e6dfc2aca7ddf37c':
            raise ValueError('Changed cutoff reference')
        row, key, velocity = {'middle': (0, 60, .8), 'soft': (1, 54, .4),
                              'strong': (2, 67, .95)}[gesture]
        reference = np.frombuffer(raw, '<f4').reshape(3, 500)[row]
        candidate = self.cutoff.held(key, velocity, 48000, 24000, 48)
        if candidate.shape != reference.shape or not np.isfinite(candidate).all():
            raise ValueError('Invalid cutoff schedule')
        lag = np.r_[reference[0], reference[:-1]]
        return dict(error_hz=float(np.max(abs(reference-candidate))),
                    fixed_hz=float(np.max(abs(reference-3800.))),
                    lag_hz=float(np.max(abs(reference-lag))))

    def brass_color(self, stage: str):
        x = probe()
        bell, quiet, strong, held = references()
        if stage == 'bell':
            candidate = self.bell.radiate(x, .75)
            target = bell
            control = x
        else:
            drive, target = {'quiet': (.2, quiet), 'strong': (.8, strong), 'held': (.5, held)}[stage]
            candidate = self.diode.filter(x, 48000, 3800, 1.4, drive)
            control = quiet if drive != .2 else x
        err, delta = errors(candidate, target)
        return dict(spectral_error=err, fraction_error=delta,
                    bypass_error=min(errors(x, target)[0], errors(control, target)[0]))

    def move_cutoff(self, *, drive: float):
        # Independent implicit trapezoid solve using the two integrator equations.
        signal = probe()[:192]
        cutoffs = (2400., 8200., 5100., 13000.)
        q = 1.4
        def limit(x):
            if abs(x) > 3.5:
                return np.sign(x)
            return (27*x+x**3)/(27+9*x*x)
        band = low = 0.
        reference = []
        for block, hz in zip(signal.reshape(-1, 48), cutoffs, strict=True):
            g = np.tan(np.pi*hz/48000)
            matrix = np.array([[1+g/q, g], [-g, 1.]])
            for sample in block:
                source = limit(float(sample)*(1+2.8*drive))
                bp, lp = np.linalg.solve(matrix, [band+g*source, low])
                reference.append(.74*lp+.52*bp)
                low, band = 2*lp-low, 1.176*limit(.85*(2*bp-band))
        def run(samples, hz):
            return self.diode.modulated(samples, 48000, hz, 48, q, drive,
                                        low_gain=.74, band_gain=.52)
        def distance(y):
            return np.linalg.norm(y-reference)/np.linalg.norm(reference)
        reset = np.concatenate([run(block, [hz]) for block, hz in
                                zip(signal.reshape(-1, 48), cutoffs, strict=True)])
        return dict(relative=distance(run(signal, cutoffs)),
                    fixed=distance(run(signal, [3800.]*4)), reset=distance(reset))
