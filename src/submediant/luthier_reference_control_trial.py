"""Local observation, bow and frequency-domain diagnostics for pinned references."""
from dataclasses import dataclass
from hashlib import sha256
import json
from pathlib import Path

import numpy as np
from scipy.ndimage import gaussian_filter1d, median_filter
from scipy.special import j1, struve

from .component_model import require
from .luthier_reference_controls import (CASES, PROTOCOL, ReferenceControlConfig,
                                         ReferenceControlMeasurement)


class StationaryEnvelope:
    def estimate(self, ratio_db):
        return gaussian_filter1d(median_filter(ratio_db,size=41,mode='reflect'),8,mode='reflect')


@dataclass(frozen=True)
class BowProbe:
    pressure_cc: int
    frequency_hz: int = 240
    position: float = .125
    speed: float = .13


class SplitBow:
    """STK-inspired integer-delay reference voice. Output is the bridge incident wave."""
    def render(self, event: BowProbe):
        delay = 24000/event.frequency_hz-4
        short = delay*event.position
        require(0<event.pressure_cc<=128 and 0<short<delay and short.is_integer()
                and delay.is_integer(), 'Unsupported split delay or pressure')
        neck, bridge = np.zeros(2400), np.zeros(2400)
        pole = .75-.2*22050/24000
        memory = 0.
        slope = 5-event.pressure_cc/32
        # Both reflections read the previous tick. Store future arrivals directly.
        for i in range(len(bridge)):
            memory = pole*memory+(1-pole)*(.95*bridge[i-1] if i else 0.)
            nut = -neck[i-1] if i else 0.
            slip = event.speed-(nut-memory)
            friction = (.75+abs(slope*(slip+.001)))**-4
            increment = slip*min(.98,max(.01,friction))
            a, b = i+int(short), i+int(delay-short)
            if a<len(bridge):
                bridge[a] = nut+increment
            if b<len(neck):
                neck[b] = increment-memory
        return bridge


class MobilityDoublet:
    def recover(self, upper):
        omega = 2*np.pi*np.array([400,upper])
        damping = np.array([.01,.012])
        s = 2j*np.pi*np.arange(350,476)[:,None]
        response = ((s*[2,1.5]+[400,-200])/(s*s+2*s*omega*damping+omega**2)).sum(axis=1)
        poles = omega*(-damping+1j*np.sqrt(1-damping**2))
        # Solve for both members of each conjugate pair, without constraining residues.
        basis = 1/(s-np.r_[poles,poles.conj()])
        weights = np.linalg.lstsq(basis,response,rcond=None)[0]
        terms = basis*weights
        peaks = 350+np.argmax(abs(terms[:,:2]+terms[:,2:]),axis=0)
        return list(zip(peaks,weights[:2],strict=True))


class PipeBoundary:
    def reflection(self, mode, hz):
        require(mode in ('NONE','PIPE','BUFFLE'), 'Unknown boundary')
        x = 2*np.pi*hz*.01/344
        r, m = 1-j1(2*x)/x, struve(1,2*x)/x
        z = 0 if mode=='NONE' else (.5*r+.7j*m if mode=='PIPE' else r+1j*m)
        return (z-1)/(z+1)


class ReferenceControlTrial:
    def __init__(self, measurement: ReferenceControlMeasurement, envelope: StationaryEnvelope,
                 bow: SplitBow, mobility: MobilityDoublet, boundary: PipeBoundary):
        self.measurement, self.envelope = measurement, envelope
        self.bow, self.mobility, self.boundary = bow, mobility, boundary

    def compare(self, root, raw):
        prior, traces = self.measurement.baseline(root)
        require(prior==json.loads(raw), 'Reference baseline mismatch')
        groups = {}
        rows = []
        for case, before in zip(CASES,prior['before'],strict=True):
            row = case.score(self.envelope.estimate(case.spectra()[1]))
            worst = max(row['rms_db'],row['unseen_db'])
            ok = (worst<=PROTOCOL['rms_db'] and row['rms_db']<=before['rms_db']*PROTOCOL['ratio']
                  if case.spacing else worst<=PROTOCOL['constant_db'])
            rows.append(dict(row,delta_db=row['rms_db']-before['rms_db'],passed=ok))
        groups['REF20'] = rows
        rows, seen = [], set()
        for pressure, target in zip(prior['pressure'],traces,strict=True):
            signal = self.bow.render(BowProbe(pressure))
            require(signal.shape==target.shape and np.isfinite(signal).all(),'Invalid bridge trace')
            error = float(np.linalg.norm(signal-target)/np.linalg.norm(target))
            seen.add(signal.tobytes())
            rows.append(dict(pressure=pressure,relative_l2=error,passed=error<=PROTOCOL['bridge_l2']))
        require(len(seen)==3,'No pressure contrast')
        groups['IR06'] = rows
        rows = []
        recovered = self.mobility.recover(410)+self.mobility.recover(424)
        for (peak,residue),(hz,re,im) in zip(recovered,prior['doublets'],strict=True):
            delta, distance = float(peak-hz), float(abs(residue-complex(re,im)))
            rows.append(dict(peak_delta_hz=delta,residue_distance=distance,
                             passed=abs(delta)<=PROTOCOL['peak_hz'] and distance<=PROTOCOL['residue_abs']))
        groups['NF56'] = rows
        rows = []
        pairs = [(mode,hz) for mode in prior['modes'] for hz in prior['frequencies_hz']]
        for (mode,hz),ref in zip(pairs,prior['reflection'],strict=True):
            error = float(abs(self.boundary.reflection(mode,hz)-complex(*ref)))
            rows.append(dict(mode=mode,hz=hz,distance=error,passed=error<=PROTOCOL['reflection_abs']))
        groups['NF62'] = rows
        verdicts = {k:'verified' if all(r['passed'] for r in v) else 'refuted' for k,v in groups.items()}
        return dict(prior,paired=groups,verdicts=verdicts,baseline_sha256=sha256(raw).hexdigest(),
                    implementations=[type(x).__qualname__ for x in
                                     (self.envelope,self.bow,self.mobility,self.boundary)],
                    trial_sha256=sha256(Path(__file__).read_bytes()).hexdigest())


class ControlTrialConfig(ReferenceControlConfig):
    def get_envelope_class(self): return StationaryEnvelope
    def get_split_bow_class(self): return SplitBow
    def get_mobility_class(self): return MobilityDoublet
    def get_boundary_class(self): return PipeBoundary
    def get_control_trial_class(self): return ReferenceControlTrial

    def configure(self):
        super().configure()
        self.register(StationaryEnvelope,self.get_envelope_class(),singleton=True)
        self.register(SplitBow,self.get_split_bow_class(),singleton=True)
        self.register(MobilityDoublet,self.get_mobility_class(),singleton=True)
        self.register(PipeBoundary,self.get_boundary_class(),singleton=True)
        self.register(ReferenceControlTrial,self.get_control_trial_class(),singleton=True)
