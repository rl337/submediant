"""STR03. Signed transfer between two physical guitar partials, SI units."""
from dataclasses import dataclass, replace
from hashlib import sha256
from pathlib import Path

import numpy as np

from .component_model import RATE, require
from .guitar_candidate import GuitarPhysicsCompiler, GuitarPhysicsModel
from .guitar_scale import GuitarScale, BridgeLoad
from .luthier_strings import GuitarBridge
from .performance_model import Note


PROTOCOL = dict(
    id='STR03-v1', rate_hz=RATE, ports=[[2,3],[6,1]], body_mode=1,
    hz=[320+i*.25 for i in range(81)], mute_gamma_s=75., weak_scale=.01,
    conditions=['normal','reversed','muted','weak-isolated'], decay_frames=1200,
    hypothesis='A reciprocal signed bridge reduces peak-normalized complex error '
               'below 1% at every port pair, beats G02 in each connected case, '
               'reverses cross transfer without changing local responses, and '
               'returns receiver damping to the driving point.',
    max_error=.01, symmetry_relative=1e-6, min_mute_change=1e-4,
    max_energy_rise_relative=1e-12, max_weak_rate_relative=.01,
    scope='Open G01 courses. One polarization, one G02 mode. Unit modal force '
          'to modal velocity (m/s/N). Normalize each path by its reference peak '
          'over frequency, using global peak for zero paths. Overlay is a '
          'separate native impulse diagnostic. No radiation or recording.')


@dataclass(frozen=True)
class Partial:
    hz: float
    mass: float
    gamma: float
    shear: float


def reference(parts, body, hz):
    """Independent elimination. Free oscillator receptances close through one body."""
    w = 2*np.pi*hz
    free = np.array([1/(p.mass*((2*np.pi*p.hz)**2-w*w+2j*w*p.gamma)) for p in parts])
    coupling = np.array([p.shear for p in parts])
    pole = 2*np.pi*body.hz
    inverse = body.mass_kg*(pole**2-w*w+1j*w*pole/body.q)
    driven = free*coupling
    return 1j*w*(np.diag(free)+np.outer(driven,driven)/(inverse-coupling@driven))


def trace(values):
    return dict(real=values.real.tolist(),imag=values.imag.tolist())


def errors(values, target):
    peak = np.max(abs(target),axis=0)
    return np.max(abs(values-target),axis=0)/np.where(peak>0,peak,peak.max())


class TransferMeasurement:
    def __init__(self, compiler: GuitarPhysicsCompiler, scale: GuitarScale,
                 load: BridgeLoad, overlay: GuitarBridge):
        self.compiler,self.scale,self.overlay = compiler,scale,overlay
        self.body = load.modes[PROTOCOL['body_mode']]

    def fixture(self, condition):
        p = PROTOCOL
        shape = list(self.body.shape)
        if condition=='reversed':
            shape[5] *= -1
        if condition=='weak-isolated':
            shape[1] *= p['weak_scale']
            shape[5] = 0.
        body = replace(self.body,shape=tuple(shape))
        base = GuitarPhysicsModel(scale=self.scale)
        loaded = replace(base,bridge_load=BridgeLoad((body,)))
        parts, rates = [],[]
        for index,n in p['ports']:
            course = self.scale.courses[index-1]
            pitch = base.tuning[index-1]
            voice = f'string-{index}'
            mode,loss = [self.compiler.string_modes(m,pitch,voice)[n-1] for m in (base,loaded)]
            mute = p['mute_gamma_s'] if condition=='muted' and index==6 else 0.
            mass = course.linear_density_kg_m*course.length_m/2
            k = np.pi*n/course.length_m
            shear = (course.tension_n(440*2**((pitch-69)/12))+course.rigidity_nm2*k*k)*k
            parts.append(Partial(mode.frequency_hz,mass,mode.gamma+mute,shear*shape[index-1]))
            rates.append(loss.gamma+mute)
        return loaded,parts,rates

    def overlay_probe(self, model):
        # GuitarBridge takes an authored pluck, never a generalized modal force.
        entries = []
        for index,_ in PROTOCOL['ports']:
            pitch = model.tuning[index-1]
            note = Note(f'n{index}',0,512,pitch,.4 if index==2 else 0.,f'string-{index}')
            entries.append((note,self.compiler.string_modes(model,pitch,note.voice),1024))
        values = self.overlay.response(model,entries,1024)
        return dict(driver=2,receiver=6,frames=1024,velocity=.4,
                    peak_by_string=np.max(abs(values),axis=1).tolist())

    def baseline(self):
        rows = []
        for condition in PROTOCOL['conditions']:
            model,parts,rates = self.fixture(condition)
            body = model.bridge_load.modes[0]
            grid = PROTOCOL['hz']
            target = np.array([reference(parts,body,h) for h in grid])
            dry = []
            for h in grid:
                s = 2j*np.pi*h
                dry.append(np.diag([s/(p.mass*(s*s+2*g*s+(2*np.pi*p.hz)**2))
                                    for p,g in zip(parts,rates,strict=True)]))
            dry = np.array(dry)
            rows.append(dict(condition=condition,model=model.payload(),parts=[vars(p) for p in parts],
                             gamma_loaded=rates,reference=trace(target),g02=trace(dry),
                             g02_error=errors(dry,target).tolist(),
                             overlay=self.overlay_probe(model) if condition in ('normal','reversed') else None))
        return dict(protocol=PROTOCOL,cases=rows,compiler=self.compiler.implementation_for(model),
                    overlay=self.overlay.implementation_id,measurement_sha256=sha256(Path(__file__).read_bytes()).hexdigest())


class TransferStudyConfig:
    def get_transfer_measurement_class(self): return TransferMeasurement

    def get_transfer_trial_class(self):
        from .luthier_transfer_trial import TransferTrial
        return TransferTrial

    def configure_transfer(self):
        from .luthier_transfer_trial import TransferTrial
        self.register(TransferMeasurement,self.get_transfer_measurement_class(),singleton=True)
        self.register(TransferTrial,self.get_transfer_trial_class(),singleton=True)
