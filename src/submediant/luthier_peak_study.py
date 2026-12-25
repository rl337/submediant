"""RE03. AIR04-v2 tests the peak estimator without changing the valve solver."""
from hashlib import sha256
from pathlib import Path
import numpy as np

from .component_model import require
from .luthier_valve_study import BORE, HZ, peak_bins, reference, incident, residuals
from .luthier_valve_trial import ValveSolver


def target(route):
    length = BORE.endpoint(route).length_m
    return 344*np.array([1,3,5])/(4*length)


class PeakMeasurement:
    def __init__(self, solver: ValveSolver):
        self.solver = solver

    def responses(self):
        for percent in range(101):
            v = percent/100
            solution = self.solver.solve(BORE,v)
            nodal = reference(BORE,v)
            waves = incident(v)
            power = residuals(waves, waves @ self.solver.junction(v)[:,1:].T)
            yield percent, solution, nodal, max(power)

    def baseline(self):
        rows = []
        for percent,z,nodal,power in self.responses():
            exact = None
            if percent in (0,100):
                exact = target(BORE.bypass_m if percent==0 else BORE.slide_m).tolist()
            rows.append(dict(percent=percent, analytic_hz=exact, bins_hz=peak_bins(z).tolist(),
                             nodal_hz=peak_bins(nodal).tolist(), power=power,
                             l2=float(np.linalg.norm(z-nodal)/np.linalg.norm(nodal)),
                             trace=sha256(z.astype('<c16').tobytes()).hexdigest()))
        require(HZ[1]-HZ[0]==.5, 'Grid changed')
        return dict(study='AIR04-v2', cases=rows, solver=self.solver.implementation_id,
                    measurement_sha256=sha256(Path(__file__).read_bytes()).hexdigest(),
                    rule='Keep physics fixed. Reduce worst endpoint error against analytic quarter waves '
                    'to <0.005 Hz, require all paired peak differences <0.001 Hz. Preserve response '
                    'hashes, relative complex L2 <=1e-8 and junction power residual <=1e-9. '
                    'Reject a 0.02 Hz systematic offset. No claims of improved valve physics.')
