"""BODY02. Independent roots of a plate and sealed air compliance with a neck."""
from hashlib import sha256
from pathlib import Path
import numpy as np
from scipy.optimize import brentq

from .luthier_bridge import Soundboard
from .component_model import require


def roots(board, step):
    # Force determinant in physical displacement coordinates, undamped.
    bulk = 1.2*343**2 / board.cavity_m3
    area = board.opening_m2
    def determinant(f):
        w2 = (2*np.pi*f)**2
        plate = .05*((2*np.pi*260)**2-w2)+bulk*.015**2
        air = bulk*area**2-w2*1.2*area*board.neck_m
        return plate*air-(bulk*.015*area)**2
    grid = np.arange(0,601,step)
    y = determinant(grid)
    return [brentq(determinant, grid[i], grid[i+1]) for i in np.flatnonzero(y[1:]*y[:-1]<0)]


class ApertureMeasurement:
    def baseline(self):
        rows = []
        for area in (.003,.005):
            for neck in (.05,.1):
                board = Soundboard(opening_m2=area, neck_m=neck)
                low, high = roots(board,1.), roots(board,.125)
                require(len(high)==2 and len(low)==2 and max(abs(np.subtract(low,high)))<1e-8,
                        'Unresolved split')
                rows.append(dict(area_m2=area, neck_m=neck, target_hz=high,
                                 fixed_neck_hz=roots(Soundboard(opening_m2=area,neck_m=.05),.125)))
        return dict(study='BODY02-v1', cases=rows, measurement_sha256=sha256(Path(__file__).read_bytes()).hexdigest(),
                    hypothesis='Doubling effective length gives rigid ratio within 1% of 1/sqrt(2). '
                    'Restore plate motion and match both split modes within 0.01 Hz. '
                    'Equal fixed loss, unchanged solid control and lower doubled-length error.',
                    reference='Local undamped pressure determinant, fixed volume 0.013 m3, plate 50 g, 260 Hz.')
