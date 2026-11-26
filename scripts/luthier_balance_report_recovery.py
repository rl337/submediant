"""Verify saved waves and finish reporting after the v1 report-name collision."""
import argparse
from pathlib import Path
import numpy as np
from pyiv import get_injector
from scripts import luthier_spectral_balance_study as study
from scripts import luthier_source_inference_study as archive
from scripts.urmp_phrase_study import save,digest
from submediant.luthier_spectral_balance import SpectralBalanceConfig
from submediant.luthier_violin_candidate import ViolinFitAnalyzer


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('output',type=Path);a=parser.parse_args(argv);out=a.output
    if (out/'complete.json').exists():raise ValueError('Already sealed; do not overwrite')
    p=study.protocol(out,False);archive.verify(out,'freeze-complete.json');parent=Path(p['parent']);archive.verify(parent)
    rows=study.read(out/'diagnostics.json');records=study.read(parent/'prepared/records.json')['records'];analyzer=get_injector(SpectralBalanceConfig()).inject(ViolinFitAnalyzer)
    expected={(r['index'],s) for r in records for s in study.SOURCES}
    if {(r['pair'],r['source']) for r in rows}!=expected or len(rows)!=len(expected):raise ValueError('Incomplete evaluation')
    maximum=0.;count=0
    for row in rows:
        index=row['pair'];source=row['source']
        with np.load(parent/f'prepared/pair-{index:03d}.npz') as data,np.load(out/f'waves/{index:03d}-{source}.npz') as waves:
            mask=data['mask_'+source];reference=data['power_'+source];v,_=analyzer.vector(reference,mask)
            for arm,saved in row['arms'].items():
                powers=np.array([analyzer.power(y) for y in waves[arm]])
                loss=float(np.mean([analyzer.loss(v,analyzer.vector(q,mask)[0]) for q in powers]));maximum=max(maximum,abs(loss-saved['harmonicLoss']))
                if abs(loss-saved['harmonicLoss'])>1e-12:raise ValueError('Saved objective mismatch')
                report=analyzer.report(reference,powers.mean(axis=0)*saved['recordingGain']**2,arm)
                for name in ('fineShapePercent','magnitudePercent','missingPercent','excessPercent'):
                    if abs(report[name]-saved['calibrated'][name])>1e-9:raise ValueError('Saved spectral report mismatch')
                count+=1
    current=Path(study.__file__)
    save(out/'report-recovery.json',dict(reason='Local report dictionary shadowed report() after all numerical outputs were saved; renamed dictionary only.',
        archivedScriptSha256=p['code']['scripts/luthier_spectral_balance_study.py'],fixedScriptSha256=digest(current),recoveryScriptSha256=digest(Path(__file__)),
        checkedArms=count,maximumObjectiveDifference=maximum,selectionUnchanged=True,freezeManifestSha256=digest(out/'freeze-complete.json')))
    study.report(out);archive.finish(out);archive.verify(out);print('Verified and sealed',count,'saved arms; maximum objective difference',maximum)

if __name__=='__main__':main()
