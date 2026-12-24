"""L2-RB01. Quasistatic normal loads under a locally flexible ribbon."""
from hashlib import sha256
from itertools import product
from pathlib import Path

import numpy as np

from .component_model import require
from .luthier_equipment import RibbonLoad


PROTOCOL = dict(
    id='L2-RB01-v1', local_n_m=2000., neighbor_n_m=750.,
    hypothesis='Reduce summed maximum force error by 90%, match lift masks and conserve load.',
    reduction=.9, max_error_n=1e-9, balance_n=1e-11, lift_threshold_n=1e-9,
    loads_n=[0.,.15,.45,1.,2.],
    layouts=[
        dict(gaps_mm=[0.,0.], stiffness_n_m=[1000.,3000.]),
        dict(gaps_mm=[0.,.25], stiffness_n_m=[2000.,2000.]),
        dict(gaps_mm=[.35,0.,.15], stiffness_n_m=[1200.,2400.,3000.]),
        dict(gaps_mm=[0.,.2,.6,.05], stiffness_n_m=[3000.,1600.,2000.,1100.])],
    reference='Enumerate contact sets, solve local deflection equilibrium and check nonpenetration.',
    scope='Synthetic ordered supports. Linear springs in N/m. No string motion or acoustic inference.')


def reference(load, gaps, k):
    """Solve directly for ribbon deflections and head travel for every contact set."""
    if not load:
        return np.zeros_like(gaps)
    n = len(k)
    for mask in product((False,True),repeat=n):
        if not any(mask):
            continue
        active = k*np.array(mask)
        matrix = np.diag(np.r_[active+PROTOCOL['local_n_m'],active.sum()])
        matrix[-1,:n] = matrix[:n,-1] = -active
        for i in range(n-1):
            matrix[i:i+2,i:i+2] += PROTOCOL['neighbor_n_m']*np.array([[1,-1],[-1,1]])
        solution = np.linalg.solve(matrix,np.r_[-active*gaps,load+active@gaps])
        compression = solution[-1]-solution[:-1]-gaps
        if np.all(np.where(mask,compression,-compression) >= -1e-14):
            return k*np.maximum(compression,0.)
    raise ValueError('No feasible contact set')


def measure(model, layout, load):
    gaps = np.array(layout['gaps_mm'])*.001
    k = np.array(layout['stiffness_n_m'])
    target = reference(load,gaps,k)
    require(abs(target.sum()-load) < PROTOCOL['balance_n'], 'Reference force imbalance')
    actual = np.asarray(model.distribute(load,gaps,k))
    require(actual.shape == target.shape and np.isfinite(actual).all(), 'Invalid force vector')
    lift = PROTOCOL['lift_threshold_n']
    return dict(layout=layout,load_n=load,reference_n=target.tolist(),forces_n=actual.tolist(),
                error_n=float(max(abs(actual-target))),min_n=float(min(actual)),
                balance_n=float(abs(actual.sum()-load)),
                wrong_contacts=int(np.count_nonzero((actual>lift)!=(target>lift))))


class RibbonMeasurement:
    def baseline(self):
        native = RibbonLoad()
        return dict(protocol=PROTOCOL,implementation=native.implementation_id,
                    measurement_sha256=sha256(Path(__file__).read_bytes()).hexdigest(),
                    cases=[measure(native,layout,load) for layout in PROTOCOL['layouts']
                           for load in PROTOCOL['loads_n']])
