"""L2-P01. Bridge driving-point mobility under finite-width rib reinforcement."""
from dataclasses import asdict, replace
from hashlib import sha256
from pathlib import Path

import numpy as np
from numpy.polynomial.legendre import leggauss

from .component_model import require
from .luthier_bridge import BridgeAssembler, BridgeString, MechanicalSystem, Soundboard


PROTOCOL = dict(
    id='L2-P01-v1',
    hypothesis='Integrating rib width halves complex mobility error for each reinforced panel. '
               'Rib bending shifts the strongest peak at least 1 Hz in at least two cases at fixed mass.',
    max_error_ratio=.5, max_peak_error_hz=.25, min_shift_hz=1., min_shift_cases=2,
    max_unreinforced_error=1e-12, quadrature_orders=[12,24], max_reference_change=1e-10,
    grid_hz=[60.,900.,.25], bridge_xy=[.61,.375],
    layouts=[dict(rib_station=.36,rib_width_m=.009,rib_height_m=0.),
             dict(rib_station=.36,rib_width_m=.009,rib_height_m=.007),
             dict(rib_station=.25,rib_width_m=.03,rib_height_m=.014),
             dict(rib_station=.50,rib_width_m=.05,rib_height_m=.018)],
    strings=[dict(hz=110.,position=.25),dict(hz=220.,position=.75)],
    reference='Gauss-Legendre average of line-rib matrices across the full width before solving.',
    scope='Six plate modes, cavity and two attached strings. Numerical plate study, no acoustic data.')


def mobility(system):
    """Direct normal unit force and collocated normal velocity at the third of nine pins."""
    x,y = PROTOCOL['bridge_xy']
    port = np.zeros(len(system.mass))
    for i,(m,n) in enumerate(((1,1),(2,1),(1,2),(3,1),(2,2),(1,3))):
        port[i] = np.sin(m*np.pi*x)*np.sin(n*np.pi*y)
    lo,hi,step = PROTOCOL['grid_hz']
    hz = np.arange(lo,hi+step,step)
    s = 2j*np.pi*hz[:,None,None]
    dynamic = system.stiffness+s*system.damping+s*s*system.mass
    response = s[:,0,0]*(np.linalg.solve(dynamic,port)@port)
    require(np.isfinite(response).all(), 'Invalid bridge mobility')
    return response,float(hz[abs(response).argmax()])


def integrated(assembler, board, strings, order):
    nodes,weights = leggauss(order)
    radius = board.rib_width_m/(2*board.width_m)
    systems = [assembler.assemble(replace(board,rib_station=float(board.rib_station+t*radius)),strings)
               for t in nodes]
    def mean(field):
        matrix = sum(w*getattr(system,field) for w,system in zip(weights/2,systems))
        require(np.linalg.norm(matrix-matrix.T) < 1e-13*np.linalg.norm(matrix), 'Asymmetric quadrature')
        return (matrix+matrix.T)/2
    return MechanicalSystem(mean('mass'),mean('stiffness'),systems[0].damping,systems[0].ports)


def error(actual,target):
    return float(np.linalg.norm(actual-target)/np.linalg.norm(target))


class PanelMeasurement:
    def __init__(self, assembler: BridgeAssembler):
        self.assembler = assembler

    def measure(self, model: BridgeAssembler):
        strings = tuple(BridgeString(**spec) for spec in PROTOCOL['strings'])
        rows = []
        for layout in PROTOCOL['layouts']:
            board = Soundboard(**layout)
            coarse,fine = [integrated(self.assembler,board,strings,n) for n in PROTOCOL['quadrature_orders']]
            target,peak = mobility(fine)
            check,check_peak = mobility(coarse)
            uncertainty = error(check,target)
            require(uncertainty <= PROTOCOL['max_reference_change'] and check_peak == peak,
                    'Inconclusive. Unresolved panel quadrature')
            panel = model.assemble(board,strings)
            observed,observed_peak = mobility(panel)
            bare = self.assembler.assemble(replace(board,rib_height_m=0.),strings)
            _,mass_only_peak = mobility(replace(panel,stiffness=bare.stiffness))
            rows.append(dict(board=asdict(board),reference_peak_hz=peak,peak_hz=observed_peak,
                             mass_only_peak_hz=mass_only_peak,shift_hz=observed_peak-mass_only_peak,
                             relative_error=error(observed,target),reference_change=uncertainty,
                             reference_sha256=sha256(target.astype('<c16').tobytes()).hexdigest(),
                             mobility_sha256=sha256(observed.astype('<c16').tobytes()).hexdigest()))
        return dict(protocol=PROTOCOL,implementation=model.implementation_id,cases=rows,
                    measurement_sha256=sha256(Path(__file__).read_bytes()).hexdigest())

    def baseline(self):
        return self.measure(self.assembler)
