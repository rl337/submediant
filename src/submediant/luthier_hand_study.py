"""STR01. Measure signed string displacement through an invertible pickup."""
from hashlib import sha256
from pathlib import Path

import numpy as np
from numpy.polynomial.legendre import leggauss

from .component_model import RATE, require
from .guitar_candidate import GuitarPhysicsCompiler, GuitarPhysicsModel
from .guitar_scale import GuitarScale


PROTOCOL = dict(
    id='STR01-v1', rate_hz=RATE, frets=[0,5,12,24], partials=8, open_fraction=.1,
    quadrature_points=[32,64], max_grid_change=1e-12, minimum_gain=1e-5,
    max_error=1e-8, max_total_ratio=.1,
    hypothesis='Anchoring the hand to the saddle reduces summed absolute fretted '
               'displacement error by at least 90% against a stationary hand. '
               'Every signed error magnitude must be below 1e-8, including harmonic '
               'five at fret 12 against zero. Open displacement and pickup gains '
               'must match exactly. Preserve every frequency and decay rate.',
    scope='Unit-height triangular displacement, zero initial velocity. '
          'Signed coefficients and normalized magnetic velocity before electronics. '
          'Authored G01 scale. No player preference or acoustic fit.')


def triangle(corner, points):
    """Integrate both linear segments against the sine basis on [0,1]."""
    require(0 < corner < 1, 'Triangle corner outside speaking length')
    nodes, weights = leggauss(points)
    t = (nodes+1)/2
    k = np.pi*np.arange(1,PROTOCOL['partials']+1)[:,None]
    # The factor two for a sine series cancels the quadrature half interval.
    left = corner*t*np.sin(k*corner*t)
    right = (1-corner)*(1-t)*np.sin(k*(corner+(1-corner)*t))
    return (left+right)@weights


class HandMeasurement:
    def __init__(self, compiler: GuitarPhysicsCompiler, scale: GuitarScale):
        self.compiler,self.scale = compiler,scale

    def baseline(self):
        return self.measure(GuitarPhysicsModel(scale=self.scale,pluck_fraction=PROTOCOL['open_fraction']))

    def measure(self, model):
        p = PROTOCOL
        rows = []
        for i,(opening,course) in enumerate(zip(model.tuning,model.scale.courses,strict=True)):
            distance = course.length_m*p['open_fraction']
            for fret in p['frets']:
                length = course.length_m*2**(-fret/12)
                coarse,target = [triangle(distance/length,n) for n in p['quadrature_points']]
                uncertainty = float(max(abs(coarse-target)))
                require(uncertainty < p['max_grid_change'],'Inconclusive. Triangle quadrature')
                modes = self.compiler.string_modes(model,opening+fret,f'string-{i+1}')[:p['partials']]
                require([m.harmonic for m in modes] == list(range(1,p['partials']+1)),
                        'Inconclusive. Missing in-band partial')
                hz = np.array([m.frequency_hz for m in modes])
                loss = np.array([m.gamma for m in modes])
                omega = 2*np.pi*hz
                # Undo the existing magnetic velocity observation. A pickup node
                # cannot identify the corresponding string coefficient.
                n = np.arange(1,len(modes)+1)*course.length_m/length
                aperture = np.sin(np.pi*n*model.pickup_fraction)*np.sinc(n*model.pickup_width/2)
                gain = -model.output_scale*aperture*(omega+loss**2/omega)/omega[0]
                require(min(abs(gain)) > p['minimum_gain'],'Inconclusive. Pickup near a node')
                pickup = np.array([m.velocity_coefficient for m in modes])
                actual = pickup/gain
                rows.append(dict(string=i+1,fret=fret,length_m=length,target_distance_m=distance,
                                 grid_change=uncertainty,hz=hz.tolist(),gamma_s=loss.tolist(),
                                 target=target.tolist(),observed=actual.tolist(),
                                 absolute_error=abs(actual-target).tolist(),
                                 target_pickup=(target*gain).tolist(),pickup=pickup.tolist(),
                                 pickup_error=abs(pickup-target*gain).tolist()))
        return dict(protocol=p,cases=rows,model=model.payload(),compiler=self.compiler.implementation_for(model),
                    measurement_sha256=sha256(Path(__file__).read_bytes()).hexdigest())


class HandStudyConfig:
    def get_hand_measurement_class(self): return HandMeasurement

    def get_hand_trial_class(self):
        from .luthier_hand_trial import HandTrial
        return HandTrial

    def configure_hand(self):
        from .luthier_hand_trial import HandTrial
        self.register(HandMeasurement,self.get_hand_measurement_class(),singleton=True)
        self.register(HandTrial,self.get_hand_trial_class(),singleton=True)
