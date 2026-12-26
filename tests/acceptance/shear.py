"""Compare distributed traction with a common spring and independently loaded supports."""
import numpy as np

from submediant.component_model import RATE, require
from submediant.luthier_ribbon import FlexibleRibbon
from submediant.ribbon_shear import RibbonShear, RibbonSprings


OBSERVATIONS = {
    "shear_hair": ("load_error_n", "normal_balance_n", "common_frame", "edge_offsets",
                   "force_error_n", "common_error_n", "refinement", "rms_nanonewtons", "ordered"),
}


class ShearActions:
    def __init__(self, ribbon: FlexibleRibbon, shear: RibbonShear):
        self.ribbon, self.shear = ribbon, shear

    def shear_hair(self, *, load_n: float, gradient: float, speed_m_s: float, frames: int, bands: list):
        # Equal gaps and a positive load put both supports in contact. Solve for
        # two deflections and head travel directly, independently of condensation.
        d1, d2, travel = np.linalg.solve([[3750., -750., -1000.], [-750., 5750., -3000.],
                                          [-1000., -3000., 4000.]], [0., 0., load_n])
        expected = np.array([(travel-d1)*1000, (travel-d2)*3000])
        actual = self.ribbon.distribute(load_n, [0., 0.], [1000., 3000.])
        require((expected > 0).all() and actual.shape == (2,) and np.isfinite(actual).all(),
                "Unresolved two-support normal load")
        springs = RibbonSprings(.01, 2000., .0005, .8)
        elastic = 2000*speed_m_s*np.arange(1, frames+1)/RATE
        common = np.minimum(elastic, .8*expected[0])
        start = int(np.flatnonzero(elastic > .8*expected[0])[0])+1
        force_error, common_error = [], []
        balance = [abs(actual.sum()-load_n)]
        rms, offsets, order = [], [], []
        for n in bands:
            position = (2*np.arange(n)+1)/n-1
            speeds = speed_m_s*(1+gradient*position)
            motion = self.shear.travel(springs, actual[0], speeds, frames, RATE)
            require(motion.force_n.shape == motion.extension_m.shape == (frames, n)
                    and motion.normal_n.shape == motion.first_slip.shape == (n,)
                    and np.isfinite(motion.normal_n).all() and np.isfinite(motion.force_n).all()
                    and np.isfinite(motion.extension_m).all()
                    and (motion.first_slip > 0).all() and (motion.first_slip <= frames).all(),
                    "Incomplete ribbon history")
            force = motion.force_n.sum(axis=1)
            balance.append(abs(motion.normal_n.sum()-actual[0]))
            force_error.append(np.max(abs(force-2000/n*motion.extension_m.sum(axis=1))))
            common_error.append(np.max(abs(force-common)))
            rms.append(np.sqrt(np.mean(force**2)))
            left, right = motion.first_slip[[0, -1]]-start
            offsets.extend([left, right])
            order.append(left*gradient > 0 and right*gradient < 0 if gradient
                         else max(abs(left), abs(right)) <= 1)
        return dict(load_error_n=np.max(abs(expected-actual)), normal_balance_n=max(balance),
                    common_frame=start, edge_offsets=",".join(map(str, offsets)),
                    force_error_n=max(force_error), common_error_n=max(common_error),
                    refinement=abs(rms[-1]/rms[-2]-1), ordered=all(order),
                    rms_nanonewtons=",".join(str(round(r*1e9)) for r in rms))
