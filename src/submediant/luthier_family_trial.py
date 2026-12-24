"""L2-F01 verdicts from injected native components and saved measurements."""
from dataclasses import replace
from hashlib import sha256
import json
import numpy as np

from .component_model import RATE, require
from .luthier_bridge import BridgeSolver, BridgeString, MechanicalSystem, Soundboard
from .luthier_design import FamilyDesigner
from .luthier_geometry_body import CoupledBodyGeometry
from .piano_equipment import load_piano_profile
from .luthier_family_measurement import FamilyMeasurement, FamilyProtocol, fixture, generator, pole_error
from .luthier_strings import SaddlePickup, InstrumentCondition


class FamilyTrial:
    def __init__(self, measurement: FamilyMeasurement, pickup: SaddlePickup, solver: BridgeSolver,
                 designer: FamilyDesigner):
        self.designer = designer
        self.measurement, self.pickup, self.solver = measurement, pickup, solver

    def diagnostics(self):
        """Exploratory transfer errors at native ports. No fit or promotion."""
        scale = load_piano_profile().action.string_scale
        body = CoupledBodyGeometry()
        strings = (BridgeString(196.,.2), BridgeString(294.,.8))
        piano = self.designer.piano(scale,(40,60,90),Soundboard())
        reduced = self.designer.piano(scale,(40,60,90),Soundboard(),preview_modes=8)
        bowed = self.designer.bowed(body,strings)
        sealed = self.designer.bowed(replace(body,air_coupled=False),strings)
        frequencies = [82.,196.,262.,294.,800.,1480.]
        def errors(full, changed):
            rows = []
            for f in frequencies:
                target = full.system.mobility(f)
                delta = changed.system.mobility(f)-target
                rows.append(dict(hz=f, reference_norm=float(np.linalg.norm(target)),
                                 relative_error=float(np.linalg.norm(delta)/np.linalg.norm(target))))
            return dict(parent=full.inputs_sha256, changed=changed.inputs_sha256,
                        implementations=full.implementations, modes_hz=full.mode_hz,
                        changed_modes_hz=changed.mode_hz, transfer=rows)
        return dict(piano_preview=errors(piano,reduced),omitted_axial=piano.omitted_axial,
                    bowed_cavity=errors(bowed,sealed))

    def compare(self, evidence: bytes):
        old = json.loads(evidence)
        require(old == self.measurement.baseline(), 'Inconclusive. Incompatible baseline')
        mint = InstrumentCondition(seed=FamilyProtocol.seed)
        worn = replace(mint, loss=.5)
        current = self.measurement.pickup(lambda model,note: self.pickup.modes(model,note,mint))
        changed = self.measurement.pickup(lambda model,note: self.pickup.modes(model,note,worn))
        rows = []
        for before, after, aged in zip(old['pickup'],current,changed,strict=True):
            passed = (after['nominal_parity'] if after['fret'] == 0 else
                      after['rms'] < min(1e-10,before['rms']))
            rows.append(dict(before=before, after=after, loss_t60=aged['t60'],
                             rms_delta=after['rms']-before['rms'], pickup_pass=passed,
                             loss_pass=aged['t60'] < after['t60'] == before['t60']))
        system = MechanicalSystem(*fixture(),np.eye(5)[:,:2])
        step = self.solver.compile(system)
        error = pole_error(generator(*fixture()),step.transition)
        def transfer(hz):
            z = np.exp(2j*np.pi*hz/RATE)
            state = np.linalg.solve(z*np.eye(len(step.transition))-step.transition,step.drive)
            return system.ports.T@state[len(system.mass):]
        responses = [transfer(hz) for hz in (220.,360.,800.)]
        reciprocity = max(float(abs(y[0,1]-y[1,0])) for y in responses)
        coupled = any(abs(y[0,1]) > 0 for y in responses)

        def verdict(ok):
            return 'verified' if ok else 'refuted'
        return dict(protocol=old['protocol'], baseline_sha256=sha256(evidence).hexdigest(),
                    exploratory=self.diagnostics(),
                    cases=rows, pole_before_hz=old['pole_error_hz'], pole_after_hz=error,
                    pole_delta_hz=error-old['pole_error_hz'], reciprocity_error=reciprocity,
                    pickup=verdict(all(r['pickup_pass'] for r in rows)),
                    loss=verdict(all(r['loss_pass'] for r in rows)),
                    bridge=verdict(error < min(1e-7,old['pole_error_hz']) and coupled and reciprocity < 1e-10))
