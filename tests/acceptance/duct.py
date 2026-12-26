"""Compare spatial fields, pressure thresholds and onset separately."""
from hashlib import sha256
import json
from pathlib import Path

import numpy as np
from scipy.optimize import brentq
from scipy.signal import find_peaks, lfilter

from submediant.component_model import require
from submediant.duct_response import DuctField, Frustum, FilterDelay, MembraneLink, MembraneMotion
from submediant.wind_acoustics import AirProperties, Cylinder


OBSERVATIONS = {
    'sample_duct': ('cases', 'exact', 'coarse', 'final', 'decreasing', 'spacing', 'initial_spacing'),
    'close_apex': ('fundamental', 'upper', 'volume_error'),
    'correct_filter': ('cases', 'fixed', 'adjusted'),
    'measure_chimney': ('length_error', 'mass_error', 'peaks', 'shift'),
    'load_membrane': ('post', 'reaction', 'onset_lag', 'second', 'threshold_error', 'rise',
                      'external_parity', 'below', 'harmonics', 'missing', 'startup'),
}


def controls():
    raw = (Path(__file__).resolve().parents[1]/'fixtures/duct/controls.json').read_bytes()
    require(sha256(raw).hexdigest() ==
            'c27ae1462ed1d4747b8bfb9a0b7e529bb9ea7eddd762bdf3b9f2943db2ae085a',
            'Changed external duct measurements')
    return json.loads(raw)


def roots(evaluate):
    grid = np.arange(1., 4002., 5.)
    values = evaluate(grid).real
    indices = np.flatnonzero(values[1:]*values[:-1] <= 0)[:4]
    require(len(indices) == 4, 'Missing resonances')
    return np.array([brentq(lambda x: evaluate(x).real, grid[i], grid[i+1]) for i in indices])


def error(actual, expected):
    return np.linalg.norm(actual-expected)/np.linalg.norm(expected)


class DuctActions:
    def __init__(self, field: DuctField, delay: FilterDelay, motion: MembraneMotion):
        self.field, self.delay, self.motion = field, delay, motion
        self.air = AirProperties(1.2, 343.)

    def sample_duct(self, *, counts: list):
        exact, coarse, final, decreasing, spacings = [], [], [], [], []
        cases = controls()['fields']
        for length in (2.5, 1.75):
            path = Frustum(length, .002, .020)
            x = np.linspace(0, length, 17)
            hz = np.arange(100, 6001)/10
            ka = 2*np.pi*hz*.020/343
            load = 1.2*343/(np.pi*.020**2)*(.25*ka**2+.6j*ka)

            def spacing(p, q):
                peaks = find_peaks(abs(p/q))[0][:5]
                require(len(peaks) == 5, 'Unresolved first five modes')
                return np.diff(hz[peaks])

            target = spacing(*self.field.field(path, self.air, hz, length, load))
            data = []
            for size, kind, f, real, imag, qr, qi in cases:
                if size != length:
                    continue
                shape = path if kind == 'cone' else Frustum(size, .008, .008)
                pressure = np.array(real)+1j*np.array(imag)
                p, q = self.field.field(shape, self.air, f, x, pressure[0])
                exact.append(max(error(p, pressure), error(q, np.array(qr)+1j*np.array(qi))))
                if kind == 'cone':
                    data.append((f, pressure))
            limits, steps = [], []
            for n in counts:
                parts = tuple(Cylinder(length/n, .002+.018*(i+.5)/n) for i in range(n))
                limits.append(max(error(self.field.stepped(parts, self.air, f, ref[0], record=True)
                                        [0][::n//16], ref) for f, ref in data))
                steps.append(max(abs(spacing(*self.field.stepped(parts, self.air, hz, load))-target)))
            spacings.append(steps)
            coarse.append(limits[0])
            final.append(limits[-1])
            decreasing.append(np.all(np.diff(limits) < 0))
        return dict(cases=len(exact), exact=float(max(exact)), coarse=float(max(coarse)),
                    final=float(max(final)), decreasing=all(decreasing),
                    spacing=float(np.max(np.array(spacings)[:, -1])),
                    initial_spacing=float(np.max(np.array(spacings)[:, 0])))

    def close_apex(self, *, length_m: float):
        shape = Frustum(length_m, .004, .016)
        volume = shape.missing_volume()
        reference = np.pi*.004**2*(length_m/3)/3
        flow = self.field.inlet_flow
        compliant = roots(lambda f: flow(shape, self.air, f, volume_m3=volume))
        extension = brentq(lambda d: flow(shape, self.air, compliant[0], extra_m=d).real, 0., .2)
        extended = roots(lambda f: flow(shape, self.air, f, extra_m=extension))
        return dict(fundamental=float(abs(compliant[0]-extended[0])),
                    upper=float(max(abs(extended[1:]/compliant[1:]-1))),
                    volume_error=abs(volume/reference-1))

    def correct_filter(self, *, corners_hz: list, tones_hz: list):
        prior, current = [], []
        for corner in corners_hz:
            a = np.exp(-2*np.pi*corner/48000)
            response = lfilter([1-a], [1, -a], np.eye(1, 512)[0])
            for hz in tones_hz:
                phase = np.angle(response @ np.exp(-2j*np.pi*hz*np.arange(len(response))/48000))
                prior.append(abs(phase+2*np.pi*hz*35e-6))
                current.append(abs(phase+2*np.pi*hz*self.delay.seconds(hz, corner, 48000)))
        return dict(cases=len(current), fixed=float(min(prior)), adjusted=float(max(current)))

    def measure_chimney(self, *, scale: float):
        data = controls()
        parts = tuple(Cylinder(l*scale, r*scale) for l, r in data['sections'])
        mass = self.field.chimney_mass(parts[-1], self.air)
        peaks = [roots(lambda f: self.field.stepped(path, self.air, f, 0.)[1])
                 for path in (parts, parts[:-1])]
        return dict(length_error=abs(sum(p.length_m for p in parts[:-1])*1000-200.7),
                    mass_error=abs(mass*np.pi*.0037**2/(1.2*.0019)-1),
                    peaks=float(np.max(abs(np.array(peaks)/data['peaks']-1))),
                    shift=float(min(abs(peaks[0][2:]-peaks[1][2:]))))

    def load_membrane(self, *, drives: list):
        raw = controls()['membrane']
        def power(row):
            return np.sum(np.square(row[1:]))/row[0]**2

        require(min(raw[-1][6][0], raw[-1][7][0]) > 1e-6, 'No sustained external tone')
        bypass, post, loaded = MembraneLink(0., False), MembraneLink(.4, False), MembraneLink(.4, True)
        t = np.arange(200*32)*2*np.pi/32
        parity, reaction, later, ratios = [], [], [], []
        for drive in drives:
            dry, wet, coupled = [self.motion.displacement(link, drive, 1e-4, t)
                                 for link in (bypass, post, loaded)]
            parity.append(np.max(abs(wet[0]-dry[0])))
            reaction.append(error(coupled[0, -2048:], dry[0, -2048:]))
            times = []
            for pair in (wet, coupled):
                times.append(t[np.flatnonzero(abs(pair[0]) >= .01)[0]])
                window = np.hanning(2048)
                peak = np.argmax(abs(np.fft.rfft(pair[0, -2048:]*window))[1:])+1
                spectrum = abs(np.fft.rfft(pair[:, -2048:].sum(axis=0)*window))
                ratios.append(np.linalg.norm(spectrum[2*peak-2:2*peak+3])/spectrum[peak])
            later.append(times[1]-times[0])
        threshold = self.motion.threshold(loaded)
        return dict(post=float(max(parity)), reaction=float(min(reaction)), onset_lag=float(min(later)),
                    second=float(min(ratios)), threshold_error=abs(threshold-.4050876841752369),
                    rise=threshold-self.motion.threshold(post), external_parity=max(r[0] for r in raw),
                    below=raw[0][1], harmonics=float(abs(power(raw[-1][6])-power(raw[-1][7]))),
                    missing=sum(r[3] is None for r in raw), startup=raw[-1][3]-raw[-1][2])
