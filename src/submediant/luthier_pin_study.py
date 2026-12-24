"""L2-B01. Compare sparse bridge cross-port mobility to a frozen dense grid."""
from dataclasses import replace
from hashlib import sha256
from pathlib import Path
import numpy as np

from .luthier_bridge import BridgeAssembler, BridgeString, Soundboard
from .component_model import identity, require


PROTOCOL = dict(
    id='L2-B01-v1', dense=64, sparse=9,
    hypothesis='At nine pins halve both vector transfer error and energy-weighted phase RMS '
               'relative to linear interpolation at every placement, with phase RMS under one degree.',
    placements=[[.07,.36,.91],[.18,.43,.72],[.09,.51,.84]],
    string_hz=[110.,220.,330.], start_hz=60, end_hz=960, step_hz=2,
    peak_floor=1e-5, max_ratio=.5, phase_limit_deg=1.,
    scope='Two simultaneous quadrature forces on different strings, both axes of third receiver. '
          'The 64-pin model is a numerical comparator, not a real instrument.')


def response(system):
    values = []
    for f in range(PROTOCOL['start_hz'],PROTOCOL['end_hz']+1,PROTOCOL['step_hz']):
        y = system.mobility(f)
        values.append(y[4:,0]+1j*y[4:,3])
    return np.asarray(values)


def metrics(reference, observed):
    mask = abs(reference) >= PROTOCOL['peak_floor']*abs(reference).max()
    require(np.any(mask) and np.isfinite(observed).all(), 'Invalid port response')
    phase = np.angle(observed[mask]*reference[mask].conj(),deg=True)
    weights = abs(reference[mask])**2
    return dict(relative_error=float(np.linalg.norm(observed-reference)/np.linalg.norm(reference)),
                phase_rms_deg=float(np.sqrt(np.average(phase**2,weights=weights))),
                retained=int(mask.sum()),total=mask.size,
                maximum_mobility=float(abs(observed).max()))


class PinMeasurement:
    """Score the same off-grid stations under each injected attachment law."""
    def __init__(self, assembler: BridgeAssembler):
        self.assembler = assembler

    def measure(self, candidate: BridgeAssembler):
        board = Soundboard(pins=PROTOCOL['dense'])
        sparse = replace(board,pins=PROTOCOL['sparse'])
        cases = []
        for placement in PROTOCOL['placements']:
            strings = tuple(BridgeString(f,x,angle_rad=.2) for f,x in zip(PROTOCOL['string_hz'],placement))
            dense = self.assembler.assemble(board,strings)
            reduced = candidate.assemble(sparse,strings)
            ref = response(dense)
            trial = response(reduced)
            cases.append(dict(inputs=identity((board,sparse,strings)),positions=placement,
                              reference_sha256=sha256(ref.astype('<c16').tobytes()).hexdigest(),
                              **metrics(ref,trial)))
        return dict(protocol=PROTOCOL, cases=cases, implementation=candidate.implementation_id,
                    measurement_sha256=sha256(Path(__file__).read_bytes()).hexdigest())

    def baseline(self):
        return self.measure(self.assembler)
