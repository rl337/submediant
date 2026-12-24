"""L2-G02. Average damper power at the bridge for unit-amplitude string modes."""
from hashlib import sha256
from pathlib import Path

import numpy as np

from .component_model import require
from .guitar_candidate import GuitarPhysicsCompiler, GuitarPhysicsModel
from .luthier_scale_trial import study_scale


PROTOCOL = dict(
    id='L2-G02-v1', frets=[0,5,12], partials=8, phase_samples=128,
    modes=[dict(hz=110.,mass_kg=.16,q=8.,shape=[.62,.8,.7,.5,.3,.1]),
           dict(hz=330.,mass_kg=.09,q=14.,shape=[-.2,-.4,-.58,-.42,.1,.7]),
           dict(hz=720.,mass_kg=.06,q=11.,shape=[.45,.1,-.3,-.5,-.2,.4])],
    hypothesis='Reduce RMS decay-rate error by 95% in each case. No partial may gain energy '
               'or move in frequency. Zero port participation must preserve exact modes.',
    max_ratio=.05,max_error_per_s=1e-8, max_power_change=1e-10,
    scope='Weak load, prescribed mode shape. Independent steady-state damper work per cycle. '
          'No reactive detuning, sympathetic transfer or direct body radiation.')


def dissipation(course, opening, fret, mode, index, samples):
    """Real quadrature coordinates of the driven body. Compare dissipated work to string energy."""
    length = course.length_m*2**(-fret/12)
    wave = np.pi*mode.harmonic/length
    omega = 2*np.pi*mode.frequency_hz
    shear = wave*(course.tension_n(opening)+course.rigidity_nm2*wave**2)
    phase = 2*np.pi*np.arange(samples)/samples
    power = 0.
    for row in PROTOCOL['modes']:
        mass = row['mass_kg']
        pole = 2*np.pi*row['hz']
        drag = mass*pole/row['q']
        elastic = mass*(pole**2-omega**2)
        a,b = np.linalg.solve([[elastic,drag*omega],[-drag*omega,elastic]],
                              [shear*row['shape'][index],0.])
        velocity = omega*(-a*np.sin(phase)+b*np.cos(phase))
        power += drag*np.mean(velocity**2)
    stored = .25*course.linear_density_kg_m*length*omega**2
    return float(power/(2*stored))


class LoadingMeasurement:
    def __init__(self, compiler: GuitarPhysicsCompiler):
        self.compiler = compiler

    def measure(self, model):
        base = GuitarPhysicsModel(scale=study_scale())
        rows = []
        for index,pitch in enumerate(base.tuning):
            voice = f'string-{index+1}'
            for fret in PROTOCOL['frets']:
                original = self.compiler.string_modes(base,pitch+fret,voice)[:PROTOCOL['partials']]
                actual = self.compiler.string_modes(model,pitch+fret,voice)[:PROTOCOL['partials']]
                require(len(original)==len(actual)==PROTOCOL['partials'],'Missing in-band partial')
                def work(samples):
                    return np.array([dissipation(base.scale.courses[index],440*2**((pitch-69)/12),
                                                 fret,m,index,samples) for m in original])
                target = work(PROTOCOL['phase_samples'])
                uncertainty = float(max(abs(target-work(2*PROTOCOL['phase_samples']))))
                require(uncertainty < PROTOCOL['max_power_change'],'Unresolved work integral')
                extra = np.array([a.gamma-b.gamma for a,b in zip(actual,original)])
                rows.append(dict(string=index+1,fret=fret,target_per_s=target.tolist(),
                    added_per_s=extra.tolist(),min_added=float(min(extra)),grid_change=uncertainty,
                    rms_error=float(np.sqrt(np.mean((target-extra)**2))),max_error=float(max(abs(target-extra))),
                    unchanged_pitch=all(a.frequency_hz==b.frequency_hz for a,b in zip(actual,original))))
        return dict(protocol=PROTOCOL,model=model.payload(),compiler=self.compiler.implementation_for(model),
                    measurement_sha256=sha256(Path(__file__).read_bytes()).hexdigest(),cases=rows)

    def baseline(self):
        return self.measure(GuitarPhysicsModel(scale=study_scale()))
