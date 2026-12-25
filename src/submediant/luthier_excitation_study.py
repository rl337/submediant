"""P68. Isolate the pipe from the whistle and the breath noise from loop gain."""
from dataclasses import asdict, dataclass
from hashlib import sha256
from math import tanh
from pathlib import Path
from random import Random

import numpy as np

from .component_model import require

RATE = 48000
PROTOCOL = dict(
    id='P68-v1', rate_hz=RATE, speed_m_s=344., lengths_frames=[40, 48],
    driver_ratio=1.05, forced_return=.97, duration_frames=19200,
    passive_rule='With the driver removed, recover f=c/(4L) and ratios 1,3,5 within '
                 '1 percent. Forced peak must track detuned driver within one 2.5 Hz bin.',
    gains=[1.10, 1.22], seeds=[11, 23, 47], ramp_ms=[10, 30], noise_amplitude=.003,
    attack_frames=12000, rms_threshold=.15, consecutive_ms=3,
    hypothesis='Matching excitation by seed preserves the low gain control exactly, '
               'eliminates input mismatch and yields earlier attacks at higher gain.',
    attack_rule='Each noise digest matches across gains, each trace survives 127-frame '
                'partitioning, low gain identical, high gain at least 1 ms earlier. '
                'Require independent draws to change at least one high gain onset.',
    reference='Own ideal stopped-line and reduced saturating feedback fixtures.')


def digest(samples):
    return sha256(np.asarray(samples, dtype='<f8').tobytes()).hexdigest()


def spectrum(delay, forced):
    """Normalized pressure at the rigid end. One pressure inversion per return."""
    n = PROTOCOL['duration_frames']
    if forced:
        tone = PROTOCOL['driver_ratio']*RATE/(4*delay)
        drive = np.sin(2*np.pi*tone*np.arange(2*n)/RATE)
        gain = PROTOCOL['forced_return']
    else:
        drive = np.zeros(n)
        drive[0] = 1.
        gain = 1.
    pressure = drive.copy()
    for i in range(2*delay, len(pressure)):
        pressure[i] -= gain*pressure[i-2*delay]
    window = pressure[-n:]
    level = abs(np.fft.rfft(window))
    bins = np.flatnonzero((level[1:-1] > level[:-2]) & (level[1:-1] > level[2:]) &
                          (level[1:-1] > level.max()*.5))+1
    require(len(bins)>0, 'Inconclusive. Missing line response')
    return dict(peaks_hz=(bins[:3]*RATE/n).tolist(), trace_sha256=digest(window))


@dataclass(frozen=True)
class Attack:
    seed: int
    ramp_ms: int
    delay: int


def measure(attack: Attack, gain, excitation):
    """One pressure inversion per round trip. No auxiliary sinusoid."""
    n = PROTOCOL['attack_frames']
    require(len(excitation)==n, 'Invalid excitation length')
    pressure = [0.]*n
    latency = 2*attack.delay
    for i, sample in enumerate(excitation):
        returning = pressure[i-latency] if i >= latency else 0.
        ramp = min(1., i/(attack.ramp_ms*RATE/1000))
        pressure[i] = tanh(ramp*(sample-gain*returning))
    rms = np.sqrt(np.mean(np.square(pressure).reshape(-1, RATE//1000), axis=1))
    run = PROTOCOL['consecutive_ms']
    onset = next((i for i in range(len(rms)-run+1)
                  if min(rms[i:i+run]) >= PROTOCOL['rms_threshold']), None)
    return dict(gain=gain, onset_ms=onset, input_sha256=digest(excitation),
                pressure_sha256=digest(pressure))


class ExcitationMeasurement:
    def baseline(self):
        pipes = []
        for delay in PROTOCOL['lengths_frames']:
            f = RATE/(4*delay)
            pipes.append(dict(delay=delay, length_m=delay*PROTOCOL['speed_m_s']/RATE,
                              expected_hz=[f, 3*f, 5*f], driver_hz=PROTOCOL['driver_ratio']*f,
                              forced=spectrum(delay, True)))
        rows = []
        for seed in PROTOCOL['seeds']:
            for ramp in PROTOCOL['ramp_ms']:
                for delay in PROTOCOL['lengths_frames']:
                    attack = Attack(seed, ramp, delay)
                    rng = Random(seed)
                    independent = []
                    for gain in PROTOCOL['gains']:
                        noise = [(2*rng.random()-1)*PROTOCOL['noise_amplitude']
                                 for _ in range(PROTOCOL['attack_frames'])]
                        independent.append(measure(attack, gain, noise))
                    rows.append(dict(attack=asdict(attack), independent=independent))
        return dict(protocol=PROTOCOL, pipes=pipes, cases=rows, implementation='sequential-draw-v1',
                    measurement_sha256=sha256(Path(__file__).read_bytes()).hexdigest())


class ExcitationStudyConfig:
    def get_excitation_measurement_class(self): return ExcitationMeasurement

    def get_excitation_design_class(self):
        from .luthier_excitation_trial import ExcitationDesign
        return ExcitationDesign

    def get_excitation_trial_class(self):
        from .luthier_excitation_trial import ExcitationTrial
        return ExcitationTrial

    def configure_excitation(self):
        from .luthier_excitation_trial import ExcitationDesign, ExcitationTrial
        self.register(ExcitationMeasurement, self.get_excitation_measurement_class(), singleton=True)
        self.register(ExcitationDesign, self.get_excitation_design_class(), singleton=True)
        self.register(ExcitationTrial, self.get_excitation_trial_class(), singleton=True)
