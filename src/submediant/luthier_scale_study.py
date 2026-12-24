"""L2-G01. Frozen finite-difference string and aperture reference, SI units."""
from hashlib import sha256
from pathlib import Path

import numpy as np
from numpy.polynomial.legendre import leggauss

from .component_model import RATE, require
from .guitar_candidate import (GuitarPhysicsModel, GuitarPhysicsCompiler, GuitarPhysicsBank,
                               GuitarCandidateOptions)
from .performance_model import Note


PROTOCOL = dict(
    id='L2-G01-v1', rate_hz=RATE, frets=[0,5,12,24], partials=6,
    length_m=.648, young_pa=200.e9, loss_tangent=.002,
    core_diameters_mm=[.48,.44,.40,.406,.33,.254],
    mass_g_m=[6.8,4.35,2.75,1.04,.69,.41],
    grid_cells=[65536,131072], aperture_points=32,
    hypothesis='Cut RMS partial pitch error by 95% on every string and fret while matching '
               'bending loss and fixed saddle pickup gain.',
    max_ratio=.05, max_cents=.0001, max_gamma_s=.00001, max_gain=1e-8,
    max_reference_change_cents=.0001, open_anchor_cents=1e-8,
    scope='Authored pinned stiff strings. Tension set once at open pitch. '
          'Discrete curvature stencil and spatial quadrature. No specimen or audio fit.')


def reference(model, index, fret, cells):
    """Use the discrete Laplacian eigenvalues for tension and its square for bending."""
    p = PROTOCOL
    harmonics = np.arange(1,p['partials']+1)
    length = p['length_m']
    ratio = 2**(fret/12)
    mass = p['mass_g_m'][index]/1000
    radius = p['core_diameters_mm'][index]/2000
    rigidity = p['young_pa']*np.pi*radius**4/4
    eigen = (2*cells/length*np.sin(harmonics*np.pi/(2*cells)))**2
    open_hz = 440*2**((model.tuning[index]-69)/12)
    tension = (mass*(2*np.pi*open_hz)**2-rigidity*eigen[0]**2)/eigen[0]
    eigen *= ratio**2
    bending = rigidity*eigen**2
    total = bending+tension*eigen
    omega = np.sqrt(total/mass)
    gamma = np.log(1000)*(1+model.damping_slope*(harmonics**2-1))/model.fundamental_t60_seconds
    gamma += .5*omega*p['loss_tangent']*bending/total
    nodes,weights = leggauss(p['aperture_points'])
    x = ratio*(model.pickup_fraction+nodes*model.pickup_width/2)
    pickup = np.sin(np.pi*np.outer(harmonics,x))@(weights/2)
    pluck = model.pluck_fraction
    triangle = 2*np.sin(harmonics*np.pi*pluck)/((np.pi*harmonics)**2*pluck*(1-pluck))
    gain = -model.output_scale*triangle*pickup*(omega+gamma**2/omega)/omega[0]
    return omega/(2*np.pi),gamma,gain


class ScaleMeasurement:
    def __init__(self, compiler: GuitarPhysicsCompiler, options: GuitarCandidateOptions):
        self.compiler,self.options = compiler,options

    def measure(self, model):
        rows = []
        bank = GuitarPhysicsBank(model,self.compiler,self.options)
        for index,opening in enumerate(model.tuning):
            for fret in PROTOCOL['frets']:
                note = Note('probe',0,480,opening+fret,.4,f'string-{index+1}')
                state = bank.block_state((note,),4096)
                try:
                    modes = state['entries'][0][1][:PROTOCOL['partials']]
                finally:
                    bank.release_block_state(state)
                require(len(modes)==PROTOCOL['partials'],'Missing in-band mode')
                coarse,fine = [reference(model,index,fret,n) for n in PROTOCOL['grid_cells']]
                target,loss,gain = fine
                uncertainty = float(max(abs(1200*np.log2(coarse[0]/target))))
                require(uncertainty < PROTOCOL['max_reference_change_cents'],'Unresolved reference')
                actual = np.array([m.frequency_hz for m in modes])
                cents = 1200*np.log2(actual/target)
                rows.append(dict(string=index+1,fret=fret,reference_hz=target.tolist(),
                                 observed_hz=actual.tolist(),grid_change_cents=uncertainty,
                                 fundamental_cents=float(cents[0]),rms_cents=float(np.sqrt(np.mean(cents**2))),
                                 max_cents=float(max(abs(cents))),
                                 max_gamma_s=float(max(abs(loss-[m.gamma for m in modes]))),
                                 max_gain=float(max(abs(gain-[m.velocity_coefficient for m in modes])))))
        return dict(protocol=PROTOCOL,cases=rows,model=model.payload(),compiler=self.compiler.implementation_id,
                    measurement_sha256=sha256(Path(__file__).read_bytes()).hexdigest())

    def baseline(self):
        return self.measure(GuitarPhysicsModel())
