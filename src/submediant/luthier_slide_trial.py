"""P30. Separate authored finger motion from tension and integrate transient loss."""
from hashlib import sha256
import json
import math
from pathlib import Path

from .component_model import RATE, require
from .luthier_slide_study import PROTOCOL, SlideMeasurement, energy


class SlideLoss:
    """GuitarPhys-inspired two-axis loss. Filter memory belongs to one traversal."""
    def travelling(self, segment):
        return segment['slide_from'] is not None

    def trace(self, segments, block):
        p = PROTOCOL
        alpha = math.exp(-1/(RATE*p['smoothing_s']))
        crossings, response, dose = [], [], []
        smoothed = integral = 0.
        index = remaining = 0
        previous = segments[0]['left']
        for first in range(0, p['travel_frames'], block):
            for t in range(first, min(first+block, p['travel_frames'])):
                if t > segments[index]['last']:
                    index += 1
                s = segments[index]
                fraction = (t-s['first'])/(s['last']-s['first'])
                pitch = s['left'] + fraction*(s['right']-s['left'])
                if self.travelling(s) and abs(pitch-previous) >= .5:
                    previous += math.copysign(1., pitch-previous)
                    crossings.append(t)
                    remaining = p['pulse_frames']
                smoothed = alpha*smoothed + (1-alpha)*(remaining>0)
                remaining = max(0, remaining-1)
                integral += smoothed/RATE
                response.append(smoothed)
                dose.append(integral)
        return crossings, response, dose


def changes(probes, modes, dose, rate):
    """Cancel existing decay by comparing the same two native envelope samples."""
    windows = []
    for left, right in zip(probes[::2], probes[1::2], strict=True):
        start = energy(modes, left['frame'], dose[left['frame']]*rate)
        end = energy(modes, right['frame'], dose[right['frame']]*rate)
        windows.append({k: 10*math.log10((right[k]/left[k])/(end[k]/start[k]))
                        for k in ('upper','fundamental')})
    return windows


class SlideTrial:
    def __init__(self, measurement: SlideMeasurement, solver: SlideLoss):
        self.measurement, self.solver = measurement, solver

    def compare(self, evidence):
        base = self.measurement.baseline()
        require(json.loads(evidence)==base, 'Slide baseline mismatch')
        p = PROTOCOL
        cases = []
        whole = {}
        for row in base['cases']:
            _, modes = self.measurement.capture(row['start'], row['direction'], row['kind'])
            traces = [self.solver.trace(row['segments'], block) for block in p['partitions']]
            frames, response, dose = traces[0]
            axes = [changes(row['probes'], modes, dose, rate) for rate in p['damping_at_12_per_s']]
            invariant = all(trace==traces[0] for trace in traces)
            if row['kind']=='slide':
                whole[row['direction']] = traces[0]
            if row['kind']=='linked':
                invariant &= traces[0]==whole[row['direction']]
            p30b = invariant and frames==row['expected_frames']
            tails = []
            if row['kind']=='bend':
                p30b &= all(value==0 for axis in axes for w in axis for value in w.values())
                p30a = None
            else:
                tails = [[response[t+p['pulse_frames']-1], response[t+60]]
                         for t in row['expected_frames']]
                p30a = (frames==row['expected_frames'] and all(peak>tail>0 for peak,tail in tails)
                        and all(x['upper']-y['upper']>=p['min_difference_db']
                                and y['upper']>=p['min_upper_db']
                                and max(abs(x['fundamental']),abs(y['fundamental']))<p['max_fundamental_db']
                                for x,y in zip(*axes, strict=True)))
            cases.append(dict(before=row, crossing_frames=frames, command_peak_tail=tails,
                              extra_attenuation_db=axes, invariant=invariant, P30a=p30a, P30b=p30b))
        verdicts = {key:'verified' if all(row[key] for row in cases if row[key] is not None)
                    else 'refuted' for key in ('P30a','P30b')}
        return dict(study=p['id'], cases=cases, baseline_sha256=sha256(evidence).hexdigest(),
                    trial_sha256=sha256(Path(__file__).read_bytes()).hexdigest(),
                    solver=type(self.solver).__qualname__, verdicts=verdicts,
                    verdict='verified' if all(v=='verified' for v in verdicts.values()) else 'refuted')
