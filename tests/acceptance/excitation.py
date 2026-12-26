"""Compare pressure traces to closed-form spectra, independent draws and filter impulses."""
from dataclasses import asdict
from hashlib import sha256
from itertools import product
import csv
import json
from pathlib import Path
from math import exp, tanh
from random import Random

import numpy as np
from scipy.optimize import brentq

from submediant.component_model import require
from submediant.wind_acoustics import JetAperture, JetClock
from submediant.wind_envelope import WindEnvelope
from submediant.wind_excitation import JetPath, PressureLine, WindMode, WindRegister


OBSERVATIONS = {
    "pressure_routes": ("probes", "bypass_change", "through_change", "radiation", "loading"),
    "ramp_growth": ("errors_us", "baseline_us", "growth_us", "ties", "wrong", "register_misses"),
    "wind_growth": ("labels", "failed", "growing_failures", "growth_error", "crossing_error_pa",
                    "refinement_pa"),
    "register_windows": ("count", "missed_before", "errors", "recoveries_ms"),
    "pipe_modes": ("forced_hz", "passive_hz"),
    "paired_attacks": ("cells", "advance_ms", "changed", "onsets_ms"),
    "signed_deflections": ("cases", "pair_error", "bias_error", "improvement", "separation"),
    "filtered_echo": ("echoes", "echo_error", "improvement"),
}


def digest(samples):
    return sha256(np.asarray(samples, dtype="<f8").tobytes()).digest()


def onset(samples):
    powers = np.mean(np.square(samples).reshape(-1, 48), axis=1)
    windows = np.lib.stride_tricks.sliding_window_view(np.sqrt(powers), 3)
    starts = np.flatnonzero(windows.min(axis=1) >= .15)
    require(len(starts), "No persistent attack")
    return int(starts[0])


def independent(samples, delay, gain, ramp):
    wave = [0.]*len(samples)
    for i, sample in enumerate(samples):
        back = wave[i-2*delay] if i >= 2*delay else 0.
        wave[i] = tanh(min(1., i/ramp)*(sample-gain*back))
    return wave


def target(law, offset, x):
    if law == "cubic":
        return x*(1-offset**2)-offset*x*x-x**3/3
    return 2/(1+exp(-2*(offset+x)))-2/(1+exp(-2*offset))


def paths():
    for law, scale, offset, a in product(("tanh", "cubic"), (.5, 1.), (-.2, 0., .2), (None, .4)):
        yield JetPath(JetAperture(scale, offset, law), a)


class ExcitationActions:
    def __init__(self, line: PressureLine, register: WindRegister, mode: WindMode,
                 clock: JetClock, envelope: WindEnvelope):
        self.clock, self.envelope = clock, envelope
        self.register, self.mode = register, mode
        self.line = line

    def pipe_modes(self, *, delay: int, driver_hz: float):
        frames = 19200
        tone = np.sin(2*np.pi*driver_hz*np.arange(2*frames)/48000)
        impulse = np.zeros(frames)
        impulse[0] = 1.

        def peaks(drive, reflection):
            wave = list(self.line.response([drive], 2*delay, reflection))
            require(len(wave) == len(drive), "Truncated response")
            mag = abs(np.fft.rfft(wave[-frames:]))
            local = (mag[1:-1] > mag[:-2]) & (mag[1:-1] > mag[2:])
            return (1+np.flatnonzero(local & (mag[1:-1] > .5*max(mag))))*2.5

        return dict(forced_hz=peaks(tone, -.97)[0],
                    passive_hz=",".join(str(float(f)) for f in peaks(impulse, -1.)[:3]))

    def paired_attacks(self, *, seeds: list, delays: list, ramps_ms: list):
        rows = []
        path = JetPath(JetAperture(1.))
        for seed, ms, delay in product(seeds, ramps_ms, delays):
            rng = Random(seed)
            original, other = [[(2*rng.random()-1)*.003 for _ in range(12000)] for _ in range(2)]
            require(digest(original) != digest(other), "Missing independent draw")
            times = []
            for gain in (1.1, 1.22):
                control = independent(original, delay, gain, ms*48)
                for width in (12000, 127):
                    blocks = list(self.line.noise(seed, .003, 12000, width))
                    require([len(b) for b in blocks] == [min(width, 12000-i)
                            for i in range(0, 12000, width)], "Wrong noise partition")
                    require(digest([v for b in blocks for v in b]) == digest(original), "Changed noise")
                    wave = list(self.line.response(blocks, 2*delay, -gain, path=path, ramp_frames=ms*48))
                    require(digest(wave) == digest(control), "Changed pressure")
                times.append(onset(wave))
            rows.append((*times, onset(independent(other, delay, 1.22, ms*48))))
        return dict(cells=len(rows), advance_ms=min(a-b for a, b, _ in rows),
                    changed=sum(b != c for _, b, c in rows),
                    onsets_ms=" ".join(f"{a}/{b}/{c}" for a,b,c in rows))

    def signed_deflections(self):
        errors, previous, bias, even, center = [], [], [], {}, {}
        for path in paths():
            jet = path.aperture
            scale, b, law = jet.scale, jet.offset, jet.law
            plus, minus = list(self.line.response([[.5, -.5]], 2, 0., path=path))
            for sign, value in ((1, plus), (-1, minus)):
                ref = target(law, b, sign*.5*scale)
                errors.append(abs(value-ref))
                previous.append(abs(tanh(.5*sign)-ref))
            estimate = JetAperture(scale, law=law).offset_from_pair(.5, plus, minus)
            bias.append(abs(estimate-b))
            term = (plus+minus)/2
            require(abs(term) <= 1e-10 if not b else term*b < 0, "Wrong even response")
            if b > 0:
                require(abs(term+even[law, scale, path.allpass]) <= 1e-10, "Broken reversal")
            if b < 0:
                even[law, scale, path.allpass] = term
            if not b and scale == 1:
                center[law] = plus
            if path == JetPath(JetAperture(1.)):
                require((plus, minus) == (tanh(.5), -tanh(.5)), "Changed centered launch")
        return dict(cases=len(bias), pair_error=np.max(errors), bias_error=np.max(bias),
                    improvement=max(previous)-np.max(errors), separation=abs(center["tanh"]-center["cubic"]))

    def filtered_echo(self, *, delays: list, return_frames: int):
        errors, previous = [], []
        baseline = [tanh(.45*tanh(.5))]+[0.]*5
        for path in paths():
            restored = self.line.restore(**json.loads(json.dumps(asdict(path))))
            require(restored == path, "Lost jet settings")
            jet, a = path.aperture, path.allpass
            taps = [1.]+[0.]*5 if a is None else [a]+[(1-a*a)*(-a)**i for i in range(5)]
            launch = target(jet.law, jet.offset, .5*jet.scale)
            expected = [target(jet.law, jet.offset, jet.scale*.45*launch*h) for h in taps]
            for delay in delays:
                start = 2*delay+return_frames
                pulse = [0.]*(start+6)
                pulse[delay] = .5
                wave = list(self.line.response([pulse], delay+return_frames, .45, path=restored))
                require(len(wave) == len(pulse), "Incomplete echo")
                if path == JetPath(JetAperture(1.)):
                    require(wave[start:] == baseline, "Changed centered echo")
                errors.append(np.max(abs(np.subtract(wave[start:], expected))))
                previous.append(np.max(abs(np.subtract(baseline, expected))))
        return dict(echoes=len(errors), echo_error=np.max(errors), improvement=max(previous)-np.max(errors))

    def register_windows(self, *, rate: int):
        t = np.arange(rate//25)/rate
        phase = 2*np.pi*200*t
        base = np.sin(phase)
        waves = dict(intended=base, quiet=np.zeros_like(t), unstable=np.sin(phase*(1+12*t)),
                     rich=base+3*np.sin(2*phase), octave=np.sin(2*phase), twelfth=np.sin(3*phase))
        groups = [[name]*3 for name in waves] + [[n, "intended", "intended"] for n in ("octave", "twelfth")]
        period = rate//200
        missed = errors = 0
        recoveries = []
        for names in groups:
            labels = []
            for name in names:
                x = waves[name]
                labels.append(self.register.classify(x, period, .001, .96))
                if name in ("octave", "twelfth"):
                    a, b = x[period:], x[:-period]
                    missed += int(a @ b >= .96*np.linalg.norm(a)*np.linalg.norm(b))
                errors += labels[-1] != ("intended" if name == "rich" else name)
            if names[0] != names[-1]:
                recoveries.append(next((40*i for i in range(3) if set(labels[i:]) == {"intended"}), -1))
        return dict(count=sum(map(len, groups)), missed_before=missed, errors=errors,
                    recoveries_ms=",".join(map(str, recoveries)))

    def wind_growth(self, *, lip: bool, seed_pa: float):
        def analytic(b):
            if not lip:
                return 30*(3*b-1)/b**.5-20
            omega = 320*np.pi
            poly = np.polymul([1, 40, (400*np.pi)**2], [1, .24*omega, omega**2])
            poly[-2] += 100*b*omega**2
            return np.max(np.roots(poly).real)

        fractions = np.arange(2, 19)/20
        root = 3000*brentq(analytic, .1, .9)
        crossings, errors, labels, failed, growing = [], [], [], [], []
        for rate in (24000, 48000):
            traces = self.mode.traces(fractions, seed_pa, rate, rate*4//25, 200., 40.,
                                      100. if lip else 120., lip_hz=160. if lip else 0., damping=.12)
            rates = []
            for trace, fraction in zip(traces.T, fractions, strict=True):
                tail = trace[rate//10:]
                i = np.flatnonzero((tail[1:-1] >= tail[:-2]) & (tail[1:-1] > tail[2:]))+1
                require(len(i) >= 6, "Unresolved pressure peaks")
                a, b, c = tail[i-1], tail[i], tail[i+1]
                shift = .5*(a-c)/(a-2*b+c)
                peaks = b+.25*(c-a)*shift
                require(np.all(peaks > 0), "Invalid peak")
                growth = np.polyfit((i+shift)/rate, np.log(peaks), 1)[0]
                rates.append(growth)
                expected = analytic(fraction)
                require(expected*growth > 0, "Incorrect stability")
                errors.append(abs(expected-growth))
                windows = [self.register.classify(w, rate//200, .001, .96) for w in np.split(trace, 4)]
                labels.append("".join({"quiet":"q", "intended":"i"}[name] for name in windows))
                failed.append("intended" not in windows)
                growing.append(failed[-1] and growth > 0)
            require(np.all(np.diff(rates) > 0) and rates[0] < 0 < rates[-1], "Unresolved crossing")
            crossings.append(np.interp(0., rates, 3000*fractions))
        return dict(labels=" ".join(labels), failed=sum(failed), growing_failures=sum(growing),
                    growth_error=np.max(errors), crossing_error_pa=np.max(abs(np.array(crossings)-root)),
                    refinement_pa=abs(crossings[1]-crossings[0]))

    def pressure_routes(self, *, jet: int, bore: int):
        bypass, through, radiated, loaded = [], [], [], []
        for level in (.2, .8):
            drive = np.zeros(4*(jet+bore))
            drive[0] = level
            path = JetPath(JetAperture(1.))
            nonlinear, base = (np.array(list(self.line.jet_response(
                drive.copy(), jet, bore, .45, path, through=through_jet))) for through_jet in (True, False))
            drive[0] = 0.
            drive[jet] = tanh(level)
            post, output = np.array(list(self.line.membrane(drive, bore, .45, .04, .12, .1, 0.))).T
            coupled, _ = np.array(list(self.line.membrane(drive, bore, .45, .04, .12, .1, .1))).T
            dry, silent = np.array(list(self.line.membrane(drive, bore, .45, .04, .12, 0., 0.))).T
            require(np.array_equal(dry, base) and np.array_equal(silent, base), "Invalid dry path")
            # The impulse of the uncoupled mode follows its two-state transition matrix.
            state = np.ones(2)
            kernel = []
            for _ in base:
                kernel.append(state[1])
                state = np.array([[.96, .88], [-.04, .88]]) @ state
            expected = base+.1*np.convolve(base, kernel)[:len(base)]
            require(np.allclose(output, expected, rtol=0., atol=1e-12)
                    and np.flatnonzero(output)[0] == jet, "Invalid radiation")
            require(np.array_equal(base, post) and np.flatnonzero(coupled)[0] == jet,
                    "Membrane changed the launch or the uncoupled pressure")
            for wave, echo, scores in ((base, jet+bore, bypass), (nonlinear, 2*jet+bore, through)):
                require(list(np.flatnonzero(wave)[:2]) == [jet, echo], "Wrong return time")
                scores.append(wave[echo]/wave[jet])
            radiated.append(np.max(abs(output-base)))
            loaded.append(np.max(abs(coupled-base)))
        return dict(probes=len(bypass), bypass_change=abs(bypass[0]-bypass[1]),
                    through_change=abs(through[0]-through[1]),
                    radiation=np.min(radiated), loading=np.min(loaded))

    def ramp_growth(self, *, hiss: int, development: bool):
        path = Path(__file__).resolve().parents[1]/"fixtures/wind/re01-pajupilli.csv"
        raw = path.read_bytes()
        require(sha256(raw).hexdigest() == "1a1bfa137799be1998b2c938823860c6324bf4a614e13f01471cf30a66e2343a",
                "Changed pressure reference")
        calibration, *rows = [list(map(float, r[1:])) for r in csv.reader(raw.decode().splitlines())
                              if int(r[0]) == hiss]
        ramp, distance, speed, onset_ms, pitch = calibration
        growth = onset_ms-self.clock.transit.delay_ms(distance, speed)
        values = []
        for duration, edge, velocity, target_ms, peak in (rows[:6] if development else rows[6:]):
            baseline = self.clock.onset_ms(duration, growth-ramp/2, edge, velocity)
            prediction = self.clock.transit.delay_ms(edge, velocity) + self.envelope.integrated(
                duration, edge, ramp, distance, growth)
            values.append((baseline-target_ms, prediction-target_ms, target_ms, prediction, peak))
        old, new, target_ms, predicted, peaks = np.array(values).T
        actual = target_ms[::2]-target_ms[1::2]
        return dict(errors_us=" ".join(str(round(1000*x)) for x in np.r_[old, new]),
                    baseline_us=round(1000*np.median(abs(old))), growth_us=round(1000*np.median(abs(new))),
                    ties=np.count_nonzero(actual == 0),
                    wrong=np.count_nonzero((actual > 0) & (predicted[::2] <= predicted[1::2])),
                    register_misses=np.count_nonzero(abs(np.log2(peaks/pitch)) > .5))
