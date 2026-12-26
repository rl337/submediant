"""Independent bandwidth references at the force, modal and signed-signal planes."""
from hashlib import sha256
import json
from pathlib import Path

import numpy as np
from scipy.signal import freqz, group_delay

from submediant.component_model import RATE, require
from submediant.filter_transfer import FilterTransfer, SpectrumPair
from submediant.mallet_response_graph import RATIOS, ResponseParameters
from submediant.piano_hammer import PianoHammer, forced_mode
from submediant.spectral_distance import SpectralDistance
from submediant.struck_bar_response import StruckBarRenderer, legacy_xylophone_response
from submediant.xylophone_compiler import BEAM_ROOTS
from submediant.xylophone_runtime import shape_weight

from .hammer import HammerSessions


def norm(samples):
    return float(np.linalg.norm(samples))


def signals(seed):
    rng = np.random.Generator(np.random.PCG64(seed))
    x = rng.integers(-16384, 16384, 2048, dtype=np.int32).astype(np.float32) / 32768
    x[1024:] /= 1024
    smear = x.copy()
    smear[:1024] = (x[:1024] + np.r_[np.float32(0), x[:1023]]) / 2
    tail = x.copy()
    tail[1024:] /= 2
    return x, (smear, tail, -x)


def ring(rate, hz, decay):
    n = round(rate*decay)
    age = np.arange(n)/rate
    wave = np.sin(2*np.pi*age*hz)*1000**(-age/decay)
    fade = int(np.ceil(.05*n))
    wave[-fade:] *= np.linspace(1, 0, fade)
    return wave


def reference(parameters, pitch, factor):
    # Synthesize continuous modal motion first. Project a one-second record,
    # including the pre-response of the ideal zero-phase lowpass.
    rate = factor*RATE
    motion = np.zeros(rate)
    fundamental = 440*2**((pitch-69)/12)
    for root, ratio, gain, decay in zip(BEAM_ROOTS, RATIOS, parameters.gains, parameters.t60_seconds):
        hz = fundamental*ratio
        require(hz < rate/2, 'Reference mode above bandwidth')
        wave = ring(rate, hz, decay)
        motion[:len(wave)] += parameters.level*gain*shape_weight(root, .37)*wave
    spectrum = np.fft.rfft(motion)
    spectrum[RATE//2:] = 0
    projected = np.fft.irfft(spectrum)
    return projected[::factor], (norm(motion-projected)/norm(motion))**2


def render(renderer, response):
    _, modes = renderer.kernels(response)
    wave = np.zeros(RATE)
    for mode in modes:
        wave[:len(mode)] += mode
    return wave


def hammer_measure(sessions, factor, alternate):
    hammer = PianoHammer(felt_stiffness=1e8, felt_exponent=2.8)

    def force(provider):
        return provider.force(hammer, 55., .2, impedance=.5)

    raw = force(sessions.resolve(factor, False, False))
    solver = sessions.resolve(factor, True, alternate)
    output = force(solver)
    taps = np.asarray(solver.coefficients())
    rate = factor*RATE
    budget = (rate//70 + factor-1)//factor
    require(len(raw) == budget, 'Short contact')
    # Causal bin averaging followed by sampling each bin at its last frame.
    combined = np.convolve(taps, np.ones(factor)/factor)
    delay = group_delay((combined, [1.]), w=np.arange(0, 8001, 10), fs=rate)[1]
    delay_error = max(abs((delay-(factor-1)/2)/factor-8))
    stop = freqz(combined, worN=np.arange(14000, rate//2+1, 10), fs=rate)[1]
    band = freqz(taps, worN=np.arange(0, 8001, 10), fs=rate)[1]
    motion = forced_mode(output, 440., 36., np.arange(2400)/RATE)
    return motion, dict(budget=budget, extra_bins=len(output)-budget, delay_error=delay_error,
                        impulse_error=abs(output.sum()/raw.sum()-1),
                        cut_loss=1-output[:budget].sum()/raw.sum(),
                        stop_db=20*np.log10(max(abs(stop))),
                        ripple_db=max(abs(20*np.log10(abs(band)))))


class BandwidthActions:
    def __init__(self, sessions: HammerSessions, renderer: StruckBarRenderer,
                 transfer: FilterTransfer, distance: SpectralDistance):
        self.distance = distance
        self.sessions, self.renderer, self.transfer = sessions, renderer, transfer

    def baseline_bar(self, pitch):
        params = ResponseParameters('level-only')
        target, lost = reference(params, pitch, 4)
        finer, _ = reference(params, pitch, 8)
        existing = legacy_xylophone_response(params, pitch, 'hardrubber')
        wave = render(self.renderer, existing)
        metrics = dict(removed_share=lost, omit_error=norm(wave-target)/norm(target),
                       convergence=norm(finer-target)/norm(target), retained=len(existing.modes))
        return metrics, wave, existing, target

    def baseline_spectra(self, seed):
        x, variants = signals(seed)
        raw = (Path(__file__).resolve().parents[1]/'fixtures/bandwidth/ddsp.json').read_bytes()
        require(sha256(raw).hexdigest() == '5996cf5f492fa70b81786f42feb7b48d5ba6c19da7071f7d5553e94080cc38c1',
                'Drifted external spectral scores')
        row, = [r for r in json.loads(raw) if r['seed'] == seed]
        require(sha256(np.stack([x, *variants]).astype('<f4').tobytes()).hexdigest() == row['inputs'],
                'Changed synthetic probes')

        def power(t):
            return abs(np.fft.rfft(t.astype(float)))**2

        errors = [self.transfer.errors(SpectrumPair.measure(power(x), power(y))) for y in variants]
        return x, variants, row, errors

    def compare_budget(self, *, factor: int):
        base, before = hammer_measure(self.sessions, factor, False)
        trial, after = hammer_measure(self.sessions, factor, True)
        require(len(trial) == len(base) and before['extra_bins'] == after['extra_bins'],
                'Mismatched support')
        return dict(budget=before['budget'], extra_bins=after['extra_bins'],
                    delay_error=max(before['delay_error'], after['delay_error']),
                    impulse_error=max(before['impulse_error'], after['impulse_error']),
                    cut_loss=min(before['cut_loss'], after['cut_loss']),
                    rejection_gain_db=before['stop_db']-after['stop_db'],
                    ripple_db=after['ripple_db'],
                    motion_db=20*np.log10(max(1e-15, norm(base-trial)/norm(base))),
                    base_stop_millidb=round(1000*before['stop_db']),
                    base_cut_ppm=round(1e6*before['cut_loss']))

    def compare_octaves(self, *, pitch: int):
        metrics, wave, existing, target = self.baseline_bar(pitch)
        params = ResponseParameters('level-only')
        # Keep folded additions analytical. One lands inside the renderer's
        # guard band where EffectiveMode correctly prohibits playback.
        trial = wave.copy()
        for i in range(len(existing.modes), len(BEAM_ROOTS)):
            frequency = 440*2**((pitch-69)/12)*RATIOS[i]
            require(frequency >= RATE/2, 'Cannot fold a mode in the transition band')
            while frequency >= RATE/2:
                frequency *= .5
            gain = params.level*params.gains[i]*shape_weight(BEAM_ROOTS[i], .37)
            addition = ring(RATE, frequency, params.t60_seconds[i])
            trial[:len(addition)] += gain*addition
        return dict(retained=metrics['retained'], convergence=metrics['convergence'],
                    removed_ppm=round(metrics['removed_share']*1e6),
                    omit_ppm=round(metrics['omit_error']*1e6), parity=np.array_equal(wave, trial),
                    fold_ppm=round(norm(trial-target)/norm(target)*1e6),
                    advantage=(norm(trial-target)-norm(wave-target))/norm(target))

    def localize_loss(self, *, seed: int):
        x, variants, row, before = self.baseline_spectra(seed)
        observed = []
        for y in variants:
            for start in (0, 1024):
                stop = start+1024
                scores = []
                for n in row['sizes']:
                    result = self.distance.compare(x[start:stop], y[start:stop], n)
                    require(result.frames == 4096//n, 'Changed analysis support')
                    scores.extend([result.linear, result.logarithmic])
                observed.append(scores)
        scores = np.array(observed)
        return dict(reference_error=np.max(abs(scores-np.array(row['scores']))),
                    observations=scores.size, smear_linear=min(scores[0, ::2]),
                    tail_log=min(scores[3, 1::2]), unchanged=max(abs(scores[[1, 2, 4, 5]]).ravel()),
                    sign_difference=norm(x-variants[2])/norm(x),
                    smear_shape_ppm=round(before[0][0]*10000),
                    tail_shape_ppm=round(before[1][0]*10000), tail_shape_percent=before[1][0])


OBSERVATIONS = {
    'compare_budget': ('budget', 'extra_bins', 'delay_error', 'impulse_error', 'cut_loss',
                       'rejection_gain_db', 'ripple_db', 'motion_db', 'base_stop_millidb', 'base_cut_ppm'),
    'compare_octaves': ('retained', 'convergence', 'removed_ppm', 'omit_ppm', 'parity',
                        'fold_ppm', 'advantage'),
    'localize_loss': ('reference_error', 'observations', 'smear_linear', 'tail_log', 'unchanged',
                      'sign_difference', 'smear_shape_ppm', 'tail_shape_ppm', 'tail_shape_percent'),
}
