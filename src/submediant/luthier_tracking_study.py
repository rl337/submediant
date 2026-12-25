"""BODY01. Independent symmetry sectors for a longitudinally uniform rib."""
from hashlib import sha256
from pathlib import Path
import numpy as np
from scipy.linalg import eigh

from .component_model import require
from .luthier_bridge import BridgeString, Soundboard
from .luthier_panel_trial import FiniteWidthBridge


def panel(assembler, station, width):
    board = Soundboard(rib_width_m=float(width), rib_station=station,
                       rib_height_m=.022, bridge_kg=0.)
    system = assembler.assemble(board, (BridgeString(110., .5, spring_n_m=0.),))
    return system.mass[:7,:7], system.stiffness[:7,:7]


def reference(m, k):
    # Longitudinal reflection separates the even harmonics from odd ones and air.
    blocks = ([0,2,3,5,6], [1,4])
    require(np.max(abs(k[np.ix_(*blocks)])) < 1e-10, 'Broken reflection symmetry')
    spectra = [eigh(k[np.ix_(b,b)], m[np.ix_(b,b)], eigvals_only=True) for b in blocks]
    return np.sqrt(np.concatenate(spectra))/(2*np.pi)


class TrackingMeasurement:
    def __init__(self, assembler: FiniteWidthBridge):
        self.assembler = assembler

    def baseline(self):
        rows = []
        for station in (.25,.36):
            fine = np.array([reference(*panel(self.assembler, station, w))
                             for w in np.linspace(.001,.06,237)])
            labels = np.argsort(fine[0])
            target = fine[::4,labels]
            require(np.min(np.diff(np.sort(fine),axis=1)) > 1e-6, 'Unresolved tie')
            sorted_hz = np.sort(target)
            swaps = int(np.sum(abs(sorted_hz-target) > 1e-6))
            require(swaps > 0, 'No resolved crossing')
            rows.append(dict(station=station, target_hz=target.tolist(),
                             baseline_hz=sorted_hz.tolist(), wrong_labels=swaps))
        return dict(study='BODY01-v1', cases=rows, width_m=[.001,.06,60],
                    measurement_sha256=sha256(Path(__file__).read_bytes()).hexdigest(),
                    hypothesis='Reduce wrong labels in each scan, no new misses, no sign flips, '
                    'relative mobility change <1e-10 and rotated doublet angle <1e-7 rad.',
                    reference='P01 symmetric panel. Ordered sector eigenvalues, fourfold width resolution.')
