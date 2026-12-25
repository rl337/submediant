"""P69. Freeze the RE01 centered jet and independent signed-deflection controls."""
from hashlib import sha256
from itertools import product
from math import exp
from pathlib import Path

from .luthier_jet_growth_study import JetProbe
from .luthier_jet_growth_trial import JetGrowthDesign


PROTOCOL = dict(
    id='P69-v1', units='Normalized displacement and pressure, delay in 48 kHz frames',
    hypothesis='Signed deflections identify a static jet offset for either matched-slope '
               'law. Independent parameter snapshots preserve filtered feedback.',
    reference='Local analytical open-loop values and direct first-order allpass convolution.',
    deflection=.5, reflection=.45, echo_samples=6, delays=[13, 21], tolerance=1e-10,
    rule='P69a. Match signed outputs, recover offset, and reduce worst pair error. '
         'Require zero even term at center, opposite sign to offset away from center, '
         'reversal symmetry and >0.001 peak law difference at unit scale and zero offset. '
         'P69b. Preserve all four fields and first six feedback samples for each delay. '
         'Improve worst feedback error and preserve the original centered bypass.')


def target(law, offset, x):
    if law == 'cubic':
        return x*(1-offset**2)-offset*x*x-x**3/3
    # Difference of two logistic values, independently of the tanh implementation.
    return 2/(1+exp(-2*(offset+x)))-2/(1+exp(-2*offset))


def expected_echo(settings, launch):
    coefficient = settings['allpass']
    response = [1.] if coefficient is None else [coefficient]
    for i in range(PROTOCOL['echo_samples']-1):
        response.append(0. if coefficient is None else
                        (1-coefficient**2)*(-coefficient)**i)
    return [target(settings['law'], settings['offset'],
                   settings['scale']*PROTOCOL['reflection']*launch*h) for h in response]


class OffsetMeasurement:
    def __init__(self, original: JetGrowthDesign):
        self.original = original

    def baseline(self):
        drive = PROTOCOL['deflection']
        native = []
        for delay in PROTOCOL['delays']:
            probes = [JetProbe(delay, 37, sign*drive) for sign in (1, -1)]
            plus, minus = [self.original.through_drive(p) for p in probes]
            start = 2*delay+37
            native.append(dict(delay=delay, pair=[plus[delay], minus[delay]],
                               echo=plus[start:start+PROTOCOL['echo_samples']]))
        cases = []
        for law, scale, offset, a in product(('tanh', 'cubic'), (.5, 1.), (-.2, 0., .2), (None, .4)):
            settings = dict(law=law, scale=scale, offset=offset, allpass=a)
            pair = [target(law, offset, sign*scale*drive) for sign in (1, -1)]
            cases.append(dict(settings=settings, pair=pair, echo=expected_echo(settings, pair[0])))
        return dict(protocol=PROTOCOL, native=native, cases=cases,
                    implementation=type(self.original).__qualname__,
                    measurement_sha256=sha256(Path(__file__).read_bytes()).hexdigest())


class OffsetStudyConfig:
    def get_offset_measurement_class(self): return OffsetMeasurement

    def get_offset_solver_class(self):
        from .luthier_offset_trial import OffsetSolver
        return OffsetSolver

    def get_offset_trial_class(self):
        from .luthier_offset_trial import OffsetTrial
        return OffsetTrial

    def configure_offset(self):
        from .luthier_offset_trial import OffsetSolver, OffsetTrial
        self.register(OffsetMeasurement, self.get_offset_measurement_class(), singleton=True)
        self.register(OffsetSolver, self.get_offset_solver_class(), singleton=True)
        self.register(OffsetTrial, self.get_offset_trial_class(), singleton=True)
