"""Measure the position heard by the compiled guitar modes and compare course pairs."""
import json
from hashlib import sha256
from dataclasses import replace
from itertools import product
from math import acos, pi, sin
from pathlib import Path

import numpy as np

from submediant.component_model import require
from submediant.guitar_candidate import GuitarPhysicsModel
from submediant.saddle_control import SaddleControl

from .filters import FIXTURE, FiltersActions, checked
from .guitar import GuitarActions

FIXTURES = Path(__file__).resolve().parents[1]/'fixtures'/'filters'
PAIRS = ((45, 2), (53, 1), (53, 3), (56, 2), (56, 4), (60, 3), (60, 5), (66, 4), (66, 6))


def inferred_fraction(model, fret, modes):
    # For a triangular initial displacement, A2/A1 = cos(pi*p)/2.
    shape = []
    stretch = 2**(fret/12) if model.scale else 1.
    for n, mode in enumerate(modes[:2], 1):
        q = model.pickup_fraction*stretch
        width = model.pickup_width*stretch
        pickup = sin(pi*n*q)*np.sinc(n*width/2)
        omega = 2*pi*mode.frequency_hz
        shape.append(mode.velocity_coefficient / ((omega+mode.gamma**2/omega)*pickup))
    return acos(2*shape[1]/shape[0])/pi


def measure_coordinates(raw):
    points = np.loadtxt(raw.splitlines())
    require(points.ndim == 2 and points.shape[1] == 7 and np.isfinite(points).all(), 'Invalid coordinates')
    length_error = tuning_error = 0.
    for course, fret, mm, hz, scale, length, actual in points:
        require(course.is_integer() and 1 <= course <= 6 and fret.is_integer(), 'Invalid course or fret')
        pitch = GuitarPhysicsModel().tuning[int(course)-1]
        tuning_error = max(tuning_error, abs(hz-440*2**((pitch-69)/12)))
        length_error = max(length_error, abs(scale-.650), abs(length-.650/2**(fret/12)),
                           abs(actual-min(mm/1000, length/2)))
    require(tuning_error <= .01 and length_error <= 1e-10, 'Invalid reference geometry')
    return points, length_error, tuning_error


OBSERVATIONS = {
    'saddle_coordinates': ('rows', 'clamps', 'external_m', 'tuning_hz', 'dimensional_m',
                           'normalized_m', 'legacy_miss_m', 'clamp_miss_m'),
}


class SaddleActions:
    def __init__(self, control: SaddleControl, guitar: GuitarActions, filters: FiltersActions):
        self.control, self.guitar, self.filters = control, guitar, filters

    def _position(self, model, course, fret, length):
        modes = self.guitar.compiler.string_modes(model, model.tuning[course-1]+fret, f'string-{course}')
        return length*inferred_fraction(model, fret, modes)

    def saddle_coordinates(self):
        raw = self.filters.ledger.read(FIXTURES/'saddle.txt',
                                       'e3f53952df0e4d8ebc32279fec4817327e01a3839f92d54dda1bd044c47412dd')
        rows, error, tuning = measure_coordinates(raw.decode())
        keys = set(product(range(1, 7), (0, 6, 12), (130, 91))) | set(product(range(1, 7), (18,), (130,)))
        require(len(rows) == len(keys) and set(map(tuple, rows[:, :3])) == keys, 'Missing course controls')
        physical, normalized, legacy, clamped = [], [], [], []
        for string, stop, mm, _, scale, length, actual in rows:
            course, fret = int(string), int(stop)
            if fret == 18:
                clamped.append(abs(actual-mm/1000))
                try:
                    self.control.fraction(scale, fret, mm/1000)
                except ValueError:
                    continue
                raise ValueError('Accepted unreachable hand position')
            if fret == 12 and mm == 130:
                legacy.append(abs(self._position(GuitarPhysicsModel(), course, fret, length)-actual))
            fraction = self.control.fraction(scale, fret, mm/1000)
            model = GuitarPhysicsModel(pluck_fraction=fraction)
            normalized.append(abs(self._position(model, course, fret, length)-actual))
            open_m = self.guitar.model.scale.courses[course-1].length_m
            require(open_m == .648, 'Changed dimensional scale')
            anchored = replace(self.guitar.model, bridge_load=None, pluck_anchor='saddle',
                               pluck_fraction=self.control.fraction(open_m, 0, mm/1000))
            physical.append(abs(self._position(anchored, course, fret, open_m/2**(fret/12))-actual))
        return dict(rows=len(rows), clamps=len(clamped), external_m=error, tuning_hz=tuning,
                    dimensional_m=max(physical), normalized_m=max(normalized),
                    legacy_miss_m=min(legacy), clamp_miss_m=min(clamped))

    def private_scores(self, root, fractions):
        """Compare against repeated original captures without storing the recordings."""
        tools = self.filters
        ledger = tools.ledger
        data = json.loads(ledger.read(FIXTURE, '3e070e01352eb0ca60ddf2996e2dd04a0d2319b28d6d3f1ae2d359ecebea57e4'))
        group = data['families']['pluck']
        anchor = group['held'][0]
        payloads = ledger.payloads(root/'Luthier2-private-R01.zip', data['archive'])
        profile = json.loads(checked(payloads['profiles/pluck.json'], group['profile']))
        require(profile['instrument'] == 'pluck' and profile['target_sha256'] == anchor['target'],
                'Invalid R01 profile')
        taps = np.asarray(profile['taps'])
        require(taps.shape == (2049,), 'Invalid R01 filter')
        smooth = tools.transfer.smooth(taps.copy(), 4800)
        folder = root/'saddle'/'transfer'

        def paired(name):
            first = (folder/'original'/name).read_bytes()
            require(first == (folder/'repeat'/name).read_bytes(), 'Unmatched external repeat')
            return first

        coordinates = checked(paired('coordinates.txt'),
                              '6968647e3dd5e5690cbfbdfb8b9a3c5897c03ba82fad6411e78071f8d66754e5')
        points = measure_coordinates(coordinates.decode())[0]
        session = tools.sessions.open()
        results = []
        for (pitch, course), fraction, point in zip(PAIRS, fractions, points, strict=True):
            fret = pitch-GuitarPhysicsModel().tuning[course-1]
            require(list(point[:3]) == [course, fret, 130] and point[-1] == .13, 'Moved target')
            original = paired(f'{course}-{fret}-130.f32')
            target = tools._normalized(np.frombuffer(original, dtype='<f4'), 48000)
            power = tools._power(target)
            reference = np.sqrt(power)
            row = dict(pitch=pitch, course=course, fret=fret, fraction=fraction,
                       source=sha256(original).hexdigest(), target=sha256(target).hexdigest(),
                       power=float(power.sum()))
            dry = session.pluck(pitch, .6, course, fraction)
            for name, audio in [('dry', dry), ('fixed', tools.transfer.apply(dry, taps)),
                                ('smooth', tools.transfer.apply(dry, smooth))]:
                wav = tools._normalized(audio)
                measured = tools._power(wav)
                # Direct vector distances provide a separate oracle for the moment scorer.
                observed = np.sqrt(measured)
                norm = np.linalg.norm
                shape = norm(reference/norm(reference)-observed/norm(observed))/np.sqrt(2)
                magnitude = norm(reference-observed)/norm(reference)
                row[name] = dict(audio=sha256(wav).hexdigest(), power=float(measured.sum()),
                                 overlap=float(reference@observed), shape=float(100*shape),
                                 magnitude=float(100*magnitude))
            results.append(row)
        for k in ('source', 'target'):
            require(results[0][k] == anchor[k] and len({r[k] for r in results}) == len(PAIRS),
                    'Changed calibration or duplicate capture')
        for k in ('dry', 'fixed'):
            require(results[0][k]['audio'] == anchor[k]['audio'], 'Changed native anchor')
        return results
