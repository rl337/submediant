"""Summarize frozen batch evidence and build training-gain-matched listening strips."""
from pathlib import Path
import argparse,json
from hashlib import sha256
import numpy as np
from pyiv import get_injector
from scripts.physics_batch_study import BatchConfig,read,pin,audit_target,predicted,load_slot
from scripts.auto_modeler import write_new,wav_file
from scripts.physical_modeler import snapshot
from submediant.batch_trial_models import BatchTrialModel,BatchTrialRenderer
from submediant.instrument_description import canonical_json
from submediant.component_model import require


def report(batch,out):
    require(not out.exists(),'Preserve existing report')
    completed=read(batch/'complete.json');require(pin(batch/'batch-report.json')==completed['report_sha256'],'Batch summary changed')
    protocol=read(batch/'protocol.json');require(pin(batch/'protocol.json')==read(batch/'registered.json')['protocol_sha256'],'Protocol changed')
    current=snapshot()
    for name,digest in protocol['code_sha256'].items():
        if name.startswith('src/submediant/'):require(sha256(current[name]).hexdigest()==digest,'Renderer/analysis source changed')
    require(all(pin(Path(n))==digest for n,digest in protocol['input_pins'].items()),'Batch source metadata changed')
    out.mkdir(parents=True);summaries=[]
    try:
        renderer=get_injector(BatchConfig()).inject(BatchTrialRenderer)
        for target in protocol['targets']:
            name=target['id'];folder=batch/name;audit_target(folder)
            require(pin(folder/'complete.json')==completed['targets'][name],'Target completion changed')
            analysis=read(folder/'report.json');frozen=read(folder/'frozen.json')
            slot=next(s for s in target['slots'] if s['role']=='evaluation');reference,metadata=load_slot(slot,protocol)
            clips=[('reference',reference,1.)];gains={}
            for key,payload in frozen['models'].items():
                groups={}
                for row in analysis['rows']:
                    s=row['slot']
                    if s['role']!='train':continue
                    group=s['pitch'] if s['pitch'] is not None else s['layer']
                    groups.setdefault(group,[]).append(row['comparisons'][key]['rms_error_db'])
                gain=10**(-float(np.mean([np.mean(v) for v in groups.values()]))/20);gains[key]=gain
                model=BatchTrialModel.parse(canonical_json(payload));audio=predicted(renderer,model,slot)
                clips.append((key,audio*gain,gain))
            common=min(1,.85/max(float(max(abs(x))) for key,x,gain in clips));offset=0;cues=[];pieces=[]
            for key,x,gain in clips:
                cues.append(dict(label=key,start_frame=offset,frames=len(x),training_gain=gain));pieces.extend((x*common,np.zeros(6000)));offset+=len(x)+6000
            wav_file(out/(name+'.wav'),np.concatenate(pieces),4)
            write_new(out/(name+'-cues.json'),dict(source_slot=slot,source_processing=metadata,order=cues,common_attenuation=common,
                qualification='Observation excerpts, not complete musical performances. Model gains derive only from registered training groups; common final attenuation prevents clipping. No per-evaluation-model level fit.'))
            e=analysis['summary']['evaluation'];ratio=e['scratch-fit']/e['extended-fit']
            summaries.append(dict(target=name,scratch=e['scratch-fit'],extended=e['extended-fit'],scratch_relative_to_extended_percent=100*(ratio-1),
                scratch_vs_prior_percent=100*(e['scratch-fit']/e['scratch-prior']-1),extended_vs_prior_percent=100*(e['extended-fit']/e['extended-prior']-1),
                evidence=target['exposure'],fit_cost={k:v['render_calls'] for k,v in frozen['fits'].items()}))
        write_new(out/'summary.json',dict(batch_completion_sha256=pin(batch/'complete.json'),targets=summaries,solid=protocol['prior_solid_study'],
            caveat='No ranking across different family objectives; no automatic selection or promotion. Both fit-vs-prior and path-vs-path matter.'))
        write_new(out/'complete.json',dict(status='complete',files={p.name:pin(p) for p in out.iterdir()}))
        for row in summaries:print(row['target'],round(row['scratch_relative_to_extended_percent'],1),'% scratch vs extended',flush=True)
    except BaseException as error:
        write_new(out/'failed.json',dict(error=str(error)));raise

def main(argv):
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('batch',type=Path);p.add_argument('output',type=Path);a=p.parse_args(argv);report(a.batch,a.output)
if __name__=='__main__':
    import sys
    main(sys.argv[1:])
