"""AIR02. Calibrate a prescribed attack clock against independent flute attacks."""
from dataclasses import asdict, dataclass
from hashlib import sha256
from math import log2
from pathlib import Path
from statistics import median

from .component_model import require


@dataclass(frozen=True)
class JetAttack:
    ramp_ms: int
    distance_mm: int
    speed_m_s: float
    onset_ms: int
    peak_hz: int


# scripts/luthier2_jet_reference.cc, scalar measurements only. Both hiss
# settings quantized identically. Reconstruct and check the full CSV below.
ATTACKS = (
    JetAttack(20, 8, 16.72064526, 24, 1310),
    JetAttack(5, 6, 9.60802037, 11, 1810),
    JetAttack(5, 10, 9.60802037, 10, 1260),
    JetAttack(25, 6, 17.30723991, 22, 1810),
    JetAttack(25, 10, 17.30723991, 19, 1260),
    JetAttack(50, 6, 18.36613750, 35, 1820),
    JetAttack(50, 10, 18.36613750, 25, 1260),
)
REFERENCE = '3113ca6aaabd3d681f105f67c34a30b13a6fd78f06b406d1f2a61c8356e538cc'


class JetMeasurement:
    def score(self, attack: JetAttack, onset_ms: float, peak_hz: int):
        return dict(prediction_ms=onset_ms, error_ms=abs(onset_ms - attack.onset_ms),
                    predicted_peak_hz=peak_hz,
                    register_miss=abs(log2(peak_hz / attack.peak_hz)) > .5)

    def baseline(self):
        calibration, *held = ATTACKS
        delay = calibration.onset_ms - calibration.ramp_ms / 2
        groups = []
        csv = ''
        for edge in (4, 0):
            for a in ATTACKS:
                csv += (f'{edge},{a.ramp_ms},{a.distance_mm},{a.speed_m_s:.8f},'
                        f'{a.onset_ms},{a.peak_hz}\n')
            rows = [dict(target=asdict(a), **self.score(a, a.ramp_ms / 2 + delay,
                                                        calibration.peak_hz)) for a in held]
            groups.append(dict(edge=edge, calibration=asdict(calibration), delay_ms=delay,
                               cases=rows, median_error_ms=median(r['error_ms'] for r in rows),
                               misses=sum(r['register_miss'] for r in rows)))
        require(sha256(csv.encode()).hexdigest() == REFERENCE, 'AIR02 fixture mismatch')
        return dict(study='AIR02-prescribed-v1', groups=groups, target_sha256=REFERENCE,
                    source='jyrkialakuijala/pajupilli@066976b4340ef19eb4c53dccdb098b36f41644bf',
                    rights='Apache-2.0 simulator, local numerical observations',
                    measurement_sha256=sha256(Path(__file__).read_bytes()).hexdigest(),
                    lung_pa=500, convection_fraction=.175, onset_bin_ms=1, peak_bin_hz=10,
                    rule='Median error reduction > 1 ms and no extra register misses per group')
