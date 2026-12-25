"""XA23. Freeze early jet moments independently of the later onset scans."""
from hashlib import sha256
import json
from math import isfinite, sqrt
from pathlib import Path
from statistics import fmean

from . import luthier_dry_onset_study as xa22
from . import luthier_dry_replication_study as re13
from . import luthier_hiss_study as re09
from . import luthier_lag_curve_study as re07
from . import luthier_lag_study as xa20
from . import luthier_seed_clock_study as re12
from .component_model import require

REFERENCE = '581050816db5bfc39c6fcd79ee06761fc7e1eb2c140dbf2da9b5c43fccc3be69'
PROTOCOL = dict(id='XA23-v1', rate_hz=48000, window_frames=48, cutoff_frames=288,
                edge_mm=6, max_error_m_s=1e-10, min_shuffled_error_m_s=1e-6,
                hypothesis='A fixed early jet prefix reproduces the hiss-on turbulence '
                           'signature and distinguishes a different excitation.',
                rule='Every prefix precedes every bracket. Every matched error within '
                     'limit and every seed rotation above floor. Reduce summed error '
                     'over the seed-blind control at each aim in each grid.')


def error(actual, target):
    return max(abs(a-b) for a,b in zip(actual,target,strict=True))


def references(grid):
    if grid is xa20:
        raw = Path(__file__).with_name('data').joinpath('luthier','xa20-pajupilli.json').read_bytes()
        return xa20.read_pairs(raw,grid.REFERENCE,grid.PROTOCOL['seeds'],grid.PROTOCOL['ramps_ms'])
    return xa22.attacks(grid.PROTOCOL,grid.REFERENCE,grid.CHANNELS)


class TurbulenceMeasurement:
    def baseline(self):
        raw = Path(__file__).with_name('data').joinpath('luthier','xa23-pajupilli.json').read_bytes()
        require(sha256(raw).hexdigest() == REFERENCE, 'XA23 reference mismatch')
        grids = (xa20,re07,re09,xa22,re12,re13)
        controls = [(grid.PROTOCOL['id'],r) for grid in grids for r in references(grid)
                    if r['edge_mm']==PROTOCOL['edge_mm']]
        groups = {}
        width = PROTOCOL['window_frames']
        for (grid,pair), row in zip(controls,json.loads(raw),strict=True):
            aim,seed,ramp,*bins = row
            require((aim,seed,ramp) == (pair['aim_um'],pair['seed'],pair['ramp_ms']),
                    'Unpaired turbulence observation')
            require(len(bins)*width==PROTOCOL['cutoff_frames'] and
                    all(len(b)==4 and all(map(isfinite,b)) and b[1]>=0 and b[3]>=0 for b in bins),
                    'Invalid velocity moments')
            left = {signal:min(p['first']-1 for p in channel)
                    for signal,channel in pair['signals'].items()}
            target = [v for b in bins for v in b[2:]]
            moments = [b[:2] for b in bins]
            groups.setdefault((grid,aim,ramp),[]).append(
                dict(seed=seed,left_frames=left,moments=moments,target_m_s=target))
        conditions = []
        for (grid,aim,ramp), rows in groups.items():
            features = [[v for total,power in r['moments'] for v in (total/width,sqrt(power/width))]
                        for r in rows]
            blind = [fmean(values) for values in zip(*features,strict=True)]
            for row in rows:
                row['before_error_m_s'] = error(blind,row['target_m_s'])
            conditions.append(dict(grid=grid,aim_um=aim,ramp_ms=ramp,blind_m_s=blind,cases=rows))
        return dict(protocol=PROTOCOL,conditions=conditions,reference_sha256=REFERENCE,
                    source='https://github.com/jyrkialakuijala/pajupilli/blob/'
                           '066976b4340ef19eb4c53dccdb098b36f41644bf/src/flute.cc#L726',
                    rights='Apache-2.0, local scalar observations only',
                    onset_sha256={g.PROTOCOL['id']:g.REFERENCE for g in grids},
                    comparator='dry-mean-descriptor-over-seeds-v1',
                    measurement_sha256=sha256(Path(__file__).read_bytes()).hexdigest())


class TurbulenceStudyConfig:
    def get_turbulence_measurement_class(self):
        return TurbulenceMeasurement

    def get_turbulence_meter_class(self):
        from .luthier_turbulence_trial import TurbulenceMeter
        return TurbulenceMeter

    def get_turbulence_trial_class(self):
        from .luthier_turbulence_trial import TurbulenceTrial
        return TurbulenceTrial

    def configure_turbulence(self):
        from .luthier_turbulence_trial import TurbulenceMeter, TurbulenceTrial
        self.register(TurbulenceMeasurement,self.get_turbulence_measurement_class(),singleton=True)
        self.register(TurbulenceMeter,self.get_turbulence_meter_class(),singleton=True)
        self.register(TurbulenceTrial,self.get_turbulence_trial_class(),singleton=True)
