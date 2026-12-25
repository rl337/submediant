"""HIT09. Frozen scalar observations from a fixed-mode NESS benchmark."""
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path

import numpy as np

from .component_model import require


PROTOCOL = dict(id='HIT09-v1', source='Edinburgh-Acoustics-and-Audio-Group/ness@14c7b47e4cb32eda09bc75ad938cff90d5ff245b',
                reference_sha256='14f458d61be1abb4cc967ebcc7dc2ce5eb5747b69c09550c70d87dc46d253e8a',
                rights='MIT simulator, local numerical measurements', duration_ms=150, bin_ms=5,
                reference_hz=[96000,192000,384000], candidate_hz=96000, max_reference_change=.01,
                max_error_ratio=.75, max_peak_bins=1, max_relative_step_gain=1e-10,
                hypothesis='Cubic transfer improves upper-mode energy without post-release growth.')

# Frequencies and damping, force probes and mean normalized energies. See luthier2-crash.md.
DATA = """\
837.349282261 10
1404.48551029 10.29510597
2349.712557 10.6751513154
354110481671 0 -1.27234774208e+12
1.32005495897e+13 0 2.30930995042e+13
6.37233345774e+13 0 8.71462644062e+13
1.58446537262e+14 0 2.24050792802e+14
96000 0.2 0.001116334165 0.005001101913 0.01109872866 0.01612248073 0.01888702663 0.02020512104 0.01747191493 0.01197075405 0.007642911837 0.003991069659 0.002092209285 0.002271245366 0.003885207091 0.006363292551 0.007907286764 0.008052925602 0.006899599718 0.005326435 0.003558600041 0.002210925468 0.00190564689 0.002373081332 0.003327819786 0.003948261242 0.004019122651 0.003590031381 0.002879485733 0.002137780081 0.001605656483 0.001530405984 0
192000 0.2 0.00111661532 0.005005762617 0.01109925464 0.01611797063 0.01888248631 0.02019051594 0.01745154881 0.01194951277 0.007624293432 0.003978684524 0.002087613466 0.002274480154 0.003891904908 0.006370094204 0.007908867297 0.008047448741 0.006889557944 0.005313438998 0.003547554848 0.002204984726 0.001905334491 0.002376541881 0.003332087034 0.003950205838 0.004016895739 0.003584298018 0.002872125312 0.002131701825 0.001602742989 0.001530613882 0
384000 0.2 0.001116761496 0.005008216667 0.01109992797 0.01611672262 0.01888244329 0.02018667418 0.01744573264 0.01194343434 0.007619189607 0.003975358979 0.002086171124 0.00227542501 0.003893811033 0.006372272477 0.007909338411 0.008045743668 0.006887068688 0.005309973526 0.003544606181 0.002203305872 0.001905278467 0.002377571072 0.003333274585 0.003950729191 0.004016202389 0.003582869733 0.002870193081 0.002130103964 0.001601945213 0.001530678653 0
96000 0.7 0.01116156626 0.01459324047 0.008536701492 0.0146703548 0.008364235527 0.01091808084 0.01158828789 0.007275993271 0.01341109961 0.008614347091 0.01008293267 0.01126386942 0.008098837154 0.01325775593 0.01087165427 0.01134348528 0.01496916014 0.01157947526 0.01497634866 0.01627165383 0.01612029749 0.02264371784 0.02375314579 0.02799305122 0.03785606269 0.04349388347 0.05492450252 0.06941733408 0.080740731 0.08554688261 0
192000 0.7 0.01117889247 0.01457920922 0.008538775926 0.01468045369 0.008357072698 0.01093368948 0.01157732164 0.00728127134 0.01341798441 0.008609635169 0.01009923965 0.01125967558 0.008103179517 0.01326909465 0.0108676611 0.01135910788 0.01497575834 0.0115931344 0.01500174328 0.01628244123 0.01613987289 0.02267377682 0.02377630536 0.02803861558 0.03790826807 0.04356644088 0.05502595914 0.06952375304 0.08083623133 0.0855807365 0
384000 0.7 0.01118741244 0.01457155657 0.008539744366 0.01468474545 0.008353082018 0.01094145378 0.01157073131 0.007283185198 0.01342111166 0.008606647555 0.01010625864 0.01125571552 0.008104466758 0.01327432024 0.01086445263 0.01136528195 0.01497550213 0.01159638016 0.01501049658 0.01628328404 0.01614531992 0.02268348206 0.02378072669 0.02805274361 0.03792138328 0.04358481059 0.05505486044 0.06955125898 0.08086025916 0.08559049682 0
"""


@dataclass(frozen=True)
class PlateReduction:
    omega: tuple[float, float]
    damping: tuple[float, float]
    potential: tuple[float, ...]


def reduction():
    """Recover quartic potential from static cubic forces, independently of the test trajectories."""
    rows = DATA.splitlines()
    modes = np.loadtxt(rows[:3])[[0,2]]
    force = np.loadtxt(rows[3:7])
    require(np.all(force[:,1] == 0), 'Missing symmetry')
    # At x=1, y=0..3 fit dV/dx and dV/dy in increasing powers of y.
    x, y = np.linalg.solve(np.vander(np.arange(4.), increasing=True), force[:,[0,2]]).T
    require(np.allclose(x[1:]*[1,2,3], y[:-1]*[3,2,1], rtol=1e-7), 'Nonconservative fit')
    return PlateReduction(tuple(modes[:,0]), tuple(modes[:,1]),
                          tuple(float(z) for z in (x[0]/4, y[0], y[1]/2, x[3], y[3]/4)))


class CrashMeasurement:
    def baseline(self):
        require(sha256(DATA.encode()).hexdigest() == PROTOCOL['reference_sha256'], 'NESS fixture mismatch')
        reduction()
        cases = []
        for group in np.split(np.loadtxt(DATA.splitlines()[7:]), 2):
            curves = group[:,2:-1]
            require(group[:,0].tolist() == PROTOCOL['reference_hz'] and np.all(group[:,-1] == 0)
                    and np.all(group[:,1] == group[0,1]) and np.linalg.norm(curves[2]) > 0,
                    'Missing NESS observation')
            changes = np.linalg.norm(np.diff(curves,axis=0),axis=1)/np.linalg.norm(curves[2])
            require(changes[1] < min(changes[0], PROTOCOL['max_reference_change']) and
                    curves[2].argmax() > 0, 'Inconclusive NESS transfer')
            cases.append(dict(speed=float(group[0,1]), target=curves[2].tolist(),
                              refinement=changes.tolist(), linear=np.zeros(30).tolist(),
                              rms_error=float(np.sqrt(np.mean(curves[2]**2)))))
        return dict(protocol=PROTOCOL, cases=cases, measurement_sha256=sha256(Path(__file__).read_bytes()).hexdigest())


class CrashStudyConfig:
    def get_crash_measurement_class(self): return CrashMeasurement

    def get_crash_solver_class(self):
        from .luthier_crash_trial import CrashSolver
        return CrashSolver

    def get_crash_trial_class(self):
        from .luthier_crash_trial import CrashTrial
        return CrashTrial

    def configure_crash(self):
        from .luthier_crash_trial import CrashTrial, CrashSolver
        self.register(CrashMeasurement, self.get_crash_measurement_class(), singleton=True)
        self.register(CrashSolver, self.get_crash_solver_class(), singleton=True)
        self.register(CrashTrial, self.get_crash_trial_class(), singleton=True)
