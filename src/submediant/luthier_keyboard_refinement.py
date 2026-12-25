"""RE08. Retain the failed midpoint report, refine only the continuous energy step."""
from hashlib import sha256
import json
from pathlib import Path

import numpy as np

from .component_model import RATE, require
from .luthier_keyboard_study import PROTOCOL, gates
from .luthier_keyboard_trial import KeyboardTrial, errors

REFINEMENT = dict(id='RE08-v1', substeps=4, tolerance_j=1e-10, min_reduction=8,
                  hypothesis='Four midpoint substeps per frame meet the original energy limits '
                             'and cut every peak error at least eightfold without retiming.')


class RefinedMotion:
    def energy(self, controls):
        count = REFINEMENT['substeps']
        frames = np.arange(PROTOCOL['release_frame'],PROTOCOL['stop_frame'])
        free = np.array([frames<n.end_frame for n in gates()])
        free[-1] = True
        for start,stop in controls['sustain']:
            free[:,(frames>=start) & (frames<stop)] = True
        for i,note in enumerate(gates()):
            if note.pitch in controls['captured']:
                free[i,frames<1980] = True
        # Collapse four identical midpoint updates analytically within a frame.
        dt = 1/(RATE*count)
        pad = PROTOCOL['pad_loss_per_s']*(~free)
        transfer = PROTOCOL['transfer_per_s']
        rate = pad+transfer
        loss = PROTOCOL['board_loss_per_s']
        key_factor = ((1-rate*dt/2)/(1+rate*dt/2))**count
        board_factor = ((1-loss*dt/2)/(1+loss*dt/2))**count
        initial = PROTOCOL['key_energy_j']
        key = initial*np.cumprod(key_factor,axis=1)
        left = np.column_stack((np.full(len(key),initial),key[:,:-1]))
        work = np.sum((left-key)*pad/rate,axis=1)
        # The triangular key/board update has the same eigenvectors as its ODE.
        deposited = transfer*left*(key_factor-board_factor)/(loss-rate)
        board = PROTOCOL['board_energy_j']*board_factor**len(frames)
        board += np.sum(deposited*board_factor**np.arange(len(frames)-1,-1,-1))
        return dict(keys_j=key[:,-1].tolist(),board_j=float(board),pad_work_j=work.tolist())


class KeyboardRefinement:
    def __init__(self, original: KeyboardTrial, solver: RefinedMotion):
        self.original, self.solver = original, solver

    def compare(self, raw):
        baseline = self.original.measurement.baseline()
        evidence = (json.dumps(baseline,indent=2,allow_nan=False)+'\n').encode()
        prior = self.original.compare(evidence)
        require(json.loads(raw)==prior, 'RE08 baseline mismatch')
        cases = []
        for row in prior['pedals']:
            controls = {k:row['after'][k] for k in ('captured','sustain','soft_at_strike','left_conflict')}
            refined = self.solver.energy(controls)
            after = errors(refined,row['reference'])
            previous = row['absolute_error']
            cases.append(dict(inputs=row['inputs'],controls=controls,after=refined,
                              previous=previous,error=after,delta={k:after[k]-previous[k] for k in after},
                              passed=row['timing_pass'] and max(after.values())<=REFINEMENT['tolerance_j']))
        peaks = []
        for key in ('keys_j','board_j','pad_work_j'):
            a,b = [max(r[stage][key] for r in cases) for stage in ('previous','error')]
            peaks.append(dict(metric=key,before=a,after=b,passed=b*REFINEMENT['min_reduction']<=a))
        passed = prior['verdicts']['MOVE20']=='verified' and all(r['passed'] for r in cases+peaks)
        return dict(protocol=REFINEMENT, implementation=type(self.solver).__qualname__,
                    original_verdicts=prior['verdicts'], baseline_sha256=sha256(raw).hexdigest(),
                    trial_sha256=sha256(Path(__file__).read_bytes()).hexdigest(),
                    cases=cases,peaks=peaks, verdict='verified' if passed else 'refuted')


class KeyboardRefinementConfig:
    def get_keyboard_refined_motion_class(self): return RefinedMotion
    def get_keyboard_refinement_class(self): return KeyboardRefinement

    def configure_keyboard_refinement(self):
        self.register(RefinedMotion,self.get_keyboard_refined_motion_class(),singleton=True)
        self.register(KeyboardRefinement,self.get_keyboard_refinement_class(),singleton=True)
