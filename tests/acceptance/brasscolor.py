"""Independent spectral observation for isolated brass stages."""
from hashlib import sha256
from pathlib import Path

import numpy as np

from submediant.brass_color import BellShelf, DiodeLowpass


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


OBSERVATIONS = {'brass_color': ('spectral_error', 'fraction_error', 'bypass_error')}


class BrasscolorActions:
    def __init__(self, bell: BellShelf, diode: DiodeLowpass):
        self.bell = bell
        self.diode = diode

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
