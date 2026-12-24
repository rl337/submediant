"""L2-S01. First sliding frame on a prescribed reverse stroke after lift."""
from dataclasses import asdict
from hashlib import sha256
import math
from pathlib import Path

import numpy as np
from scipy.optimize import brentq

from .component_model import RATE, require
from .luthier_equipment import BowSurface, RosinContact, SurfaceState


PROTOCOL = dict(
    id='L2-S01-v1', rate_hz=RATE, normal_n=1., warmup_s=.4, warmup_m_s=.6,
    rest_s=[.01,.48], reverse_m_s=[-.09,-.14], reverse_s=.02,
    heat_gain=[0.,6.], torsional_admittance=[0.,.08],
    hypothesis='Halve summed absolute onset frame error with torsion, preserve zero-torsion onset',
    reference='Continuous sticking force crosses cooling cap. First frame end at or after crossing.',
    max_error_frames=1, max_work_change_fraction=.02, max_cooling_error=1e-10,
    minimum_heated_shift_frames=1, unheated_shift_frames=0,
    scope='Prescribed drive and normalized heat. No string feedback or acoustic claim.')


def crossing(surface, heat, speed, load):
    """While sticking, dF/dt = k(v-aF). No sliding heat until the crossing."""
    def residual(t):
        a = surface.torsional_admittance
        x = surface.stiffness_n_m*t
        force = abs(speed)*(-math.expm1(-a*x)/a if a else x)
        return force-load*(.25+.45/(1+heat*math.exp(-t/surface.cooling_s)))

    return brentq(residual,0.,PROTOCOL['reverse_s'],xtol=1e-14)


def measure(model, rest, speed):
    p, surface = PROTOCOL, model.surface
    state = SurfaceState((),None,np.empty((0,2)))
    load = p['normal_n']
    for _ in range(round(RATE*p['warmup_s'])):
        model.advance(state,load,p['warmup_m_s'])
    hot = state.temperature
    for _ in range(round(RATE*rest)):
        require(model.advance(state,0.,0.) == 0., 'Force during lift')
    heat = state.temperature
    require(state.displacement == 0., 'Residual bristle deflection')
    target = crossing(surface,heat,speed,load)
    frame = math.ceil(target*RATE)
    onset, work = None, 0.
    trace = []
    for i in range(1,round(RATE*p['reverse_s'])+1):
        cap = load*(.25+.45/(1+state.temperature*model.cooling))
        force = model.advance(state,load,speed)
        require(0 <= -force <= cap and math.isfinite(state.temperature), 'Invalid reverse force')
        if onset is None and abs(force) == cap:
            onset = i
        work += force*speed/RATE
        trace.append(force)
    require(onset is not None and work > 0, 'Missing slip or work')
    return dict(rest_s=rest, speed_m_s=speed, surface=asdict(surface),
                hot=hot, recovered=heat, cooling_error=abs(heat-hot*math.exp(-rest/surface.cooling_s)),
                reference_s=target, reference_frame=frame, onset_frame=onset,
                error_frames=abs(onset-frame), drive_work_j=work,
                force_sha256=sha256(np.asarray(trace,dtype='<f8').tobytes()).hexdigest())


class RosinMeasurement:
    def baseline(self):
        cases = [measure(RosinContact(BowSurface(heat_gain=gain,torsional_admittance=a)),rest,v)
                 for gain in PROTOCOL['heat_gain'] for a in PROTOCOL['torsional_admittance']
                 for v in PROTOCOL['reverse_m_s'] for rest in PROTOCOL['rest_s']]
        return dict(protocol=PROTOCOL,implementation=RosinContact.implementation_id,cases=cases,
                    measurement_sha256=sha256(Path(__file__).read_bytes()).hexdigest())
