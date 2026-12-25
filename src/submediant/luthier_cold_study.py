"""CORE04. Keep L2-S01 intact and recover contact time between sample endpoints."""
from hashlib import sha256
import json
import math
from pathlib import Path

from .component_model import RATE, require
from .luthier_equipment import BowSurface, RosinContact
from . import luthier_rosin_study
from .luthier_rosin_study import PROTOCOL as S01, crossing

ORIGINAL = '3d3161ca50534abf29a9d68db05873d01b193c1bbe34f4d82bc05c8ad694403b'
PROTOCOL = dict(
    id='CORE04-v2', original_s01=ORIGINAL, reference_tolerance_s=1e-12,
    hypothesis='Halve summed torsional onset error independently with heat enabled and disabled '
               'while preserving no-torsion timing on prescribed L2-S01 reversals.',
    reference='Continuous force-cap intersection at frozen S01 recovered heat. '
              'Interpolate uncapped force minus cooling cap between frame endpoints.',
    max_error_frames=.01, max_zero_admittance_change_frames=1e-8,
    max_work_change_fraction=.02, max_cooling_error=1e-10,
    minimum_heated_rest_shift_frames=1., unheated_rest_shift_tolerance_frames=1e-8,
    control='Recompute the continuous crossing at matched recovered heat for both admittances. '
            'Require a positive delay with torsion in every pair. Require positive baseline '
            'error above 1e-6 frame per heating group. Small denominators are inconclusive.')


def observe(model: RosinContact, heat, speed):
    """Use the existing uncapped sticking update, changing only the observation."""
    surface = model.surface
    def cap(i):
        return S01['normal_n']*(.25+.45/(1+heat*math.exp(-i/(RATE*surface.cooling_s))))
    previous = -cap(0)
    displacement = 0.
    for i in range(1,round(S01['reverse_s']*RATE)+1):
        force, _ = model._response(displacement,speed,math.inf)
        residual = abs(force)-cap(i)
        if residual >= 0:
            return i-1-previous/(residual-previous)
        previous = residual
        displacement = force/surface.stiffness_n_m
    raise ValueError('Inconclusive. Missing force crossing')


class ColdMeasurement:
    def reference_bytes(self):
        return Path(__file__).with_name('data').joinpath('luthier', 's01-before.json').read_bytes()

    def baseline(self):
        # Keep the historical heat, work and trace digests independent of host libm.
        encoded = self.reference_bytes()
        require(sha256(encoded).hexdigest()==ORIGINAL, 'Inconclusive. S01 reference drift')
        original = json.loads(encoded)
        source = Path(luthier_rosin_study.__file__).read_bytes()
        require(original['measurement_sha256']==sha256(source).hexdigest() and
                original['protocol']==S01 and original['implementation']==RosinContact.implementation_id,
                'Inconclusive. S01 source or protocol drift')
        rows = []
        for row in original['cases']:
            surface = BowSurface(**row['surface'])
            speed = row['speed_m_s']
            # Use the zero-admittance S01 run for the common thermal condition.
            counterpart = next(c for c in original['cases'] if c['speed_m_s']==speed and
                               c['rest_s']==row['rest_s'] and c['surface']['heat_gain']==surface.heat_gain
                               and c['surface']['torsional_admittance']==0)
            heat = counterpart['recovered']
            target = RATE*crossing(surface,heat,speed,S01['normal_n'])
            observed = observe(RosinContact(surface),heat,speed)
            rows.append(dict(original=row, heat=heat, target_frame=target, observed_frame=observed,
                             error_frames=abs(observed-target),
                             matched_no_torsion_frame=RATE*counterpart['reference_s']))
        return dict(protocol=PROTOCOL, cases=rows,
                    measurement_sha256=sha256(Path(__file__).read_bytes()).hexdigest())


class ColdStudyConfig:
    def get_cold_measurement_class(self): return ColdMeasurement

    def get_cold_trial_class(self):
        from .luthier_cold_trial import ColdTrial
        return ColdTrial

    def configure_cold(self):
        from .luthier_cold_trial import ColdTrial
        self.register(ColdMeasurement, self.get_cold_measurement_class(), singleton=True)
        self.register(ColdTrial, self.get_cold_trial_class(), singleton=True)
