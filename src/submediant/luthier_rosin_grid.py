"""L2-S02. Resolve onset across a wider range of speeds after S01 hit a floor."""
from hashlib import sha256
from pathlib import Path
from .luthier_rosin_study import PROTOCOL, RosinMeasurement, RosinContact, BowSurface, measure

GRID = dict(PROTOCOL, id='L2-S02-v1', reverse_m_s=[-.061,-.067,-.073,-.081,-.097,-.123],
            metric='Sum absolute frame errors over torsion cases. Require positive baseline error.',
            reference_precision_s=1e-12)


class RosinGrid(RosinMeasurement):
    def baseline(self):
        cases = [measure(RosinContact(BowSurface(heat_gain=gain,torsional_admittance=a)),rest,v)
                 for gain in GRID['heat_gain'] for a in GRID['torsional_admittance']
                 for v in GRID['reverse_m_s'] for rest in GRID['rest_s']]
        base = Path(__file__).with_name('luthier_rosin_study.py')
        return dict(protocol=GRID,implementation=RosinContact.implementation_id,cases=cases,
                    measurement_sha256=sha256(base.read_bytes()+Path(__file__).read_bytes()).hexdigest())
