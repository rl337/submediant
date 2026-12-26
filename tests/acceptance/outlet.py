"""Check the observable at the bridge, in a modal fit and at a pipe exit.

The archived raw captures stay private. See docs/inspiration/luthier2-reference-controls.md
for host revisions, operating points, rights and the two-process capture protocol.
"""
from collections import deque
from decimal import Decimal, localcontext
from hashlib import sha256
from io import BytesIO
import json
import os
from pathlib import Path

import numpy as np

from submediant.component_model import require
from submediant.luthier_acoustic_models import BowProbe, PipeBoundary, SplitBow
from submediant.reference_outlet import ModalSeparation


OBSERVATIONS = {
    'bridge_wave': ('traces', 'distinct', 'relative_bound'),
    'separate_modes': ('peaks', 'peak_error_hz', 'residue_error'),
    'exit_plane': ('rows', 'distance', 'passive'),
}


def observations():
    raw = (Path(__file__).resolve().parents[1]/'fixtures/outlet/observations.json').read_bytes()
    require(sha256(raw).hexdigest() ==
            '25dfb6d84c63d33441116c25dceeb0f8abcc5fe6ff67ee4fe25e645022094965',
            'Changed external observations')
    return json.loads(raw)


def fingerprint(trace):
    return sha256(''.join(f'{v:.12f}\n' for v in trace).encode()).hexdigest()


def bridge_control(cc):
    # Two independent delay queues, with the previous tick at the bow. The rounded
    # signal must match the external STK digest before it can serve as a control.
    short, long = deque([0.]*12), deque([0.]*84)
    bridge = neck = memory = 0.
    trace = []
    with localcontext() as context:
        # Keep host-specific libm differences out of the control.
        context.prec = 60
        for _ in range(2400):
            memory = .56625*memory + (1-.56625)*(.95*bridge)
            difference = .13-(-neck-memory)
            x = .75 + abs((difference+.001)*(5-cc/32))
            added = difference*min(.98, max(.01, float(Decimal(x)**-4)))
            short.append(added-neck)
            long.append(added-memory)
            bridge, neck = short.popleft(), long.popleft()
            trace.append(bridge)
    return np.asarray(trace)


def verify_pairs(root: Path):
    """Audit a supplied private archive against all public numerical controls."""
    evidence = observations()
    for name, key in (('before', 'baseline_sha256'), ('after', 'paired_sha256')):
        raw = (root/f'{name}.json').read_bytes()
        require(sha256(raw).hexdigest() == evidence[key], 'Invalid archived report')
    captures = {}
    for name, digest in evidence['sources'].items():
        original = (root/'captures/original'/name).read_bytes()
        repeat = (root/'captures/repeat'/name).read_bytes()
        require(original == repeat and sha256(original).hexdigest() == digest,
                'Nonrepeatable or changed capture')
        captures[name] = np.loadtxt(BytesIO(original))
    waves = captures['bridge'].reshape(3, 2400)
    require([fingerprint(row) for row in waves] == evidence['bridge_12dp'], 'Invalid bridge pins')
    require(np.array_equal(captures['doublets'], evidence['doublets']), 'Invalid doublet pins')
    loads = captures['loads']
    z = (loads[:, 0]+1j*loads[:, 1]) * (np.pi*.01**2)/(344*1.2)
    values = (z-1)/(z+1)
    require(np.allclose(np.column_stack((values.real, values.imag)), evidence['reflection'],
                        rtol=0., atol=1e-15), 'Invalid reflection pins')
    errors = [np.linalg.norm(bridge_control(cc)-row)/np.linalg.norm(row)
              for cc, row in zip((32, 64, 96), waves, strict=True)]
    return dict(bridge_control_l2=float(max(errors)), doublets=len(captures['doublets']),
                reflections=len(values))


class OutletActions:
    def __init__(self, bow: SplitBow, modes: ModalSeparation, pipe: PipeBoundary):
        self.bow, self.modes, self.pipe = bow, modes, pipe
        self.root = os.environ.get("SUBMEDIANT_REFERENCE_ROOT")

    def _observations(self):
        if self.root is not None:
            verify_pairs(Path(self.root)/"REF20")
        return observations()

    def bridge_wave(self, *, pressures: list):
        bounds, seen = [], set()
        for cc, pin in zip(pressures, self._observations()['bridge_12dp'], strict=True):
            target = bridge_control(cc)
            require(fingerprint(target) == pin, 'Invalid bridge reference')
            signal = self.bow.render(BowProbe(cc))
            require(signal.shape == target.shape and np.isfinite(signal).all(), 'Invalid bridge wave')
            seen.add(signal.tobytes())
            # Each matching decimal bin is 1e-12 wide. Triangle inequalities give
            # a conservative upper bound on the error against the private trace.
            delta = np.sqrt(target.size)*1e-12
            bounds.append((np.linalg.norm(signal-target)+delta)/(np.linalg.norm(target)-delta))
        return dict(traces=len(bounds), distinct=len(seen), relative_bound=float(np.max(bounds)))

    def separate_modes(self, *, spacings_hz: list):
        grid = np.arange(350., 476.)
        s = 2j*np.pi*grid[:, None]
        damping = np.array([.01, .012])
        actual = []
        for spacing in spacings_hz:
            omega = 2*np.pi*np.array([400, 400+spacing])
            measured = ((s*[2, 1.5]+[400, -200])/(s*s+2*s*omega*damping+omega**2)).sum(axis=1)
            poles = omega*(-damping+1j*np.sqrt(1-damping**2))
            pair = self.modes.fit(grid.copy(), measured, poles)
            require(len(pair) == 2, 'Missing modal peak')
            actual.extend(pair)
        offsets, distances = [], []
        for peak, (hz, real, imag) in zip(actual, self._observations()['doublets'], strict=True):
            offsets.append(abs(peak.frequency_hz-hz))
            distances.append(abs(peak.residue-complex(real, imag)))
        return dict(peaks=len(offsets), peak_error_hz=float(np.max(offsets)),
                    residue_error=float(np.max(distances)))

    def exit_plane(self, *, modes: list, frequencies_hz: list, radius_m: float):
        values = [self.pipe.reflection(mode, hz, radius_m=radius_m)
                  for mode in modes for hz in frequencies_hz]
        errors = [abs(v-complex(*ref)) for v, ref in
                  zip(values, self._observations()['reflection'], strict=True)]
        return dict(rows=len(values), distance=float(np.max(errors)),
                    passive=all(abs(v) <= 1 for v in values))
