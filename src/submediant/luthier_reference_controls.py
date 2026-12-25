"""Frozen synthetic observation controls and three independent reference hosts."""
from dataclasses import dataclass
from hashlib import sha256
from io import BytesIO
from pathlib import Path

import numpy as np
from pyiv import Config

from .component_model import require

PINS = (
    ('bridge', '873b99eab84fc7700446ed158958d21eb3c492b469cbfcfe14bc4452e71019a9'),
    ('doublets', '5dc6b97b80adb2651ac9697a03e66dd722291b38e43c37a037c27c5dec65e5cd'),
    ('loads', 'bbbcc0e4ffc9f136639de46e852f71ee98491dab8bced5ccf7f1c65f6cb4fdda'),
)
PROTOCOL = dict(id='REF20-IR06-NF56-NF62-v1', step_hz=5, holdout_hz=175,
                rms_db=.25, ratio=.2, constant_db=1e-10, bridge_l2=1e-8,
                peak_hz=1, residue_abs=1e-8, reflection_abs=1e-10,
                hypothesis='Separate stationary response and recover each pinned observable',
                rule='All rows must meet their own limits. No tuning or alignment.')


@dataclass(frozen=True)
class ObservationCase:
    gain: str
    spacing: int

    def spectra(self):
        hz = np.arange(0,12001,5)
        shape = 4*np.cos(2*np.pi*hz/3000)-2*np.sin(2*np.pi*hz/1500)
        target = shape if self.gain == 'smooth' else np.full_like(shape,float(self.gain))
        observed = target.copy()
        if self.spacing:
            harmonic = np.rint(hz/self.spacing)
            lines = (harmonic>0) & (abs(hz-harmonic*self.spacing)<=5)
            observed[lines] += 12*(-1.)**harmonic[lines]
        return target, observed

    def score(self, response):
        target, _ = self.spectra()
        require(response.shape == target.shape and np.isfinite(response).all(),'Invalid envelope')
        error = (response-target)**2
        return dict(gain=self.gain, spacing=self.spacing, rms_db=float(np.sqrt(error.mean())),
                    unseen_db=float(np.sqrt(error[35::35].mean())))


CASES = tuple(ObservationCase(g,h) for g in ('0','6','smooth') for h in (0,120,220,390)
              if h or g!='smooth')


class ReferenceControlMeasurement:
    def capture(self, root, name, expected):
        raw = (root/'original'/name).read_bytes()
        require(raw == (root/'repeat'/name).read_bytes(), 'Nonrepeatable reference')
        require(sha256(raw).hexdigest()==expected, 'Reference digest mismatch')
        return np.loadtxt(BytesIO(raw))

    def baseline(self, root):
        bridge, doublets, loads = (self.capture(root,*pin) for pin in PINS)
        traces = bridge.reshape(3,2400)
        require(len({row.tobytes() for row in traces})==3 and
                all(np.linalg.norm(row)>0 for row in traces), 'Missing pressure response')
        z = (loads[:,0]+1j*loads[:,1]) * (np.pi*.01**2)/(344*1.2)
        reflection = (z-1)/(z+1)
        require(np.all(reflection[:3]==-1) and np.all(abs(reflection)<=1), 'Nonpassive reference')
        require(doublets.shape==(4,3) and np.isfinite(doublets).all(), 'Invalid doublet')
        report = dict(protocol=PROTOCOL, sources=dict(PINS),
                      measurement_sha256=sha256(Path(__file__).read_bytes()).hexdigest(),
                      before=[case.score(case.spectra()[1]) for case in CASES],
                      pressure=[32,64,96], rate_hz=24000, frequency_hz=240,
                      bridge_norm=np.linalg.norm(traces,axis=1).tolist(),
                      doublets=doublets.tolist(), frequencies_hz=[250,1000,2500],
                      modes=['NONE','PIPE','BUFFLE'],
                      reflection=[[v.real,v.imag] for v in reflection])
        return report, traces


class ReferenceControlConfig(Config):
    def get_control_measurement_class(self):
        return ReferenceControlMeasurement

    def configure(self):
        super().configure()
        self.register(ReferenceControlMeasurement,self.get_control_measurement_class(),singleton=True)
