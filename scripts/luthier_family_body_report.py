"""Seal report-only attack, decay and energy diagnostics for a family-body run."""
import argparse
from pathlib import Path
import numpy as np
from pyiv import get_injector
from scripts import luthier_family_body as study
from scripts import luthier_source_inference_study as archive
from scripts.urmp_phrase_study import save,digest
from submediant.instrument_timbre import TimbreAnalysisConfig,InstrumentTimbreAnalyzer
from submediant.luthier_violin_candidate import ViolinKernelRenderer
from submediant.performance_energy import EnergySpan

def run(parent,out):
    study.audit(parent);archive.verify(parent)
    if out.exists():raise ValueError('Preserve prior reports')
    p=study.read(parent/'protocol.json');rows={r['index']:r for r in p['rows']};records=study.read(parent/'prepared/records.json')
    out.mkdir(parents=True);save(out/'protocol.json',dict(parent=str(parent),parentHash=digest(parent/'complete.json'),code=archive.archive(out),archiveHash=digest(out/'source.zip'),purpose='Report-only fullband attack/decay/spot-versus-moving-average energy; matched andflat, perreferencechannel; nofit orselection. Sameonset/sustain support.'))
    analyzer=get_injector(TimbreAnalysisConfig()).inject(InstrumentTimbreAnalyzer);renderer=get_injector(study.FamilyConfig()).inject(ViolinKernelRenderer)
    kernels={f:np.load(parent/f'candidates/{f}/kernel.npy') for f in study.FAMILIES}
    candidates={f:study.read(parent/f'candidates/{f}/candidate.json') for f in study.FAMILIES}
    index=[]
    for record in records:
        i=record['index'];family=record['source']['family'];r=rows[i]
        with np.load(parent/f'prepared/{i:04d}.npz') as data:
            waves={condition:renderer.render(data[condition],kernels[family])[0]*candidates[family]['recordingGain'] for condition in ('matched','flat')}
            waves['old-matched']=data['old-matched'];reference=data['reference']
            gain=min(1.,.95/max(float(abs(reference).max()),*[float(abs(x).max()) for x in waves.values()],1e-30))
            reports={condition:[analyzer.compare(reference[:,channel]*gain,x*gain,sample_rate=24000,fundamental_hz=r['preprocessing']['f0'],partial_ratios=tuple(range(1,9)),anchor_source='Frozen reference F0; separate original channels; matched controls inherited',energy_spans=(EnergySpan('note',0,24000),)) for channel in range(reference.shape[1])] for condition,x in waves.items()}
        file=out/f'{i:04d}.json';save(file,dict(record=record,diagnosticCommonGain=gain,reports=reports));index.append(dict(path=file.name,sha256=digest(file)))
        if len(index)%50==0:print('Diagnostics',len(index),'/',len(records),flush=True)
    save(out/'index.json',index)
    (out/'report.html').write_text('<!doctype html><meta charset="utf-8"><title>Detailed physical string trio</title><style>body{font:18px system-ui;max-width:900px;margin:40px auto;padding:20px}audio{width:100%}</style><h1>Thread of Dusk — detailed family bodies</h1><audio controls src="../'+parent.name+'/trio/thread-of-dusk.wav"></audio><p>Saved violin unchanged; independently fitted detailed viola and cello bodies. Same expressive score and mixer. Iowa training only; TinySOL is a transfer diagnostic. Geometry remains hypothetical; missing hollow/bite texture is unresolved.</p><p><a href="../'+parent.name+'/summary.json">Per-family and dataset evaluation</a> · <a href="index.json">Attack, decay and energy diagnostics</a> · <a href="../'+parent.name+'/trio/checks.json">Trio verification</a></p>')
    archive.finish(out);print(out/'report.html')

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('parent',type=Path);p.add_argument('output',type=Path);a=p.parse_args(argv);run(a.parent.resolve(),a.output.resolve())
if __name__=='__main__':main()
