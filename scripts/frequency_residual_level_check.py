"""Single-gain sensitivity supplement; preserve fixed-gain residual evidence."""
import argparse
from pathlib import Path
import json
from hashlib import sha256
import zipfile
import numpy as np
from pyiv import get_injector
from scripts.frequency_residual_study import audit,FrequencyResidualConfig,CUTOFFS,BANDS
from scripts.bowed_pulse_grid import verify as verify_grid,native
from scripts.bowed_texture_study import context
from scripts.urmp_phrase_study import save,digest
from scripts.physical_modeler import snapshot
from submediant.frequency_residual import FrequencyResidualAnalyzer
from submediant.bowed_pulse import PulseBowedModel
from submediant.instrument_description import canonical_json

def run(parent,out):
    import soundfile as sf
    if out.exists():raise ValueError('Use new supplement directory')
    audit(parent);source_protocol=json.loads((parent/'protocol.json').read_text());grid=Path(source_protocol['parent']);_,corpus=verify_grid(grid,False)
    frozen=json.loads((grid/'frozen.json').read_text());original=json.loads((parent/'report.json').read_text());out.mkdir(parents=True)
    files=snapshot()
    with zipfile.ZipFile(out/'source.zip','x',zipfile.ZIP_DEFLATED) as z:
        for n,d in files.items():z.writestr(n,d)
    save(out/'protocol.json',dict(parent=str(parent),parent_complete_sha256=digest(parent/'complete.json'),source_sha256={n:sha256(d).hexdigest() for n,d in files.items()},source_zip_sha256=digest(out/'source.zip'),
        method='One full-excerpt waveform RMS gain per model; fixed across all masks and residuals. Same reference and fixed scoring weights as primary run.',
        scope='Diagnostic sensitivity only, not model refitting or a replacement of primary fixed-gain evidence.'))
    inj=get_injector(FrequencyResidualConfig());analyzer=inj.inject(FrequencyResidualAnalyzer);summaries=[]
    masks={'unfiltered':np.ones(len(analyzer.freq))}
    for c in CUTOFFS:
        lo,hi=analyzer.cutoff(c);masks[f'lowpass-{c}']=lo;masks[f'highpass-{c}']=hi
    for lo,hi in BANDS:
        band,remove=analyzer.bandpass(lo,hi);masks[f'band-{lo}-{hi}']=band;masks[f'remove-{lo}-{hi}']=remove
    for t in corpus['tracks']:
        family=t['family'];folder=out/family;folder.mkdir();ctx=context(t,inj);start,stop=t['start_frame'],t['stop_frame']
        ref,rate=sf.read(t['reference']);assert rate==24000;r=analyzer.transform(ref)
        selected=PulseBowedModel.parse(canonical_json(frozen[family]['model']));_,wave=native(ctx,selected.pulse,inj)
        waves={'original':ctx['tagged'][start:stop],'selected':wave[start:stop]};ref_rms=float(np.sqrt(np.mean(ref*ref)))
        notes=[dict(n,start_frame=n['start_frame']-start) for n in t['notes']];nw,support=analyzer.weights(r,notes,len(ref));weights={'whole_phrase':analyzer.whole_weights(r),'note_contained':nw}
        results={};audios={}
        prior=next(x for x in original['tracks'] if x['family']==family)
        for name,x in waves.items():
            z=analyzer.transform(x);before=analyzer.score(r,z,masks['unfiltered'],weights['whole_phrase'])
            assert abs(before['normalized_error_percent']-prior['results'][name]['whole_phrase']['unfiltered']['normalized_error_percent'])<1e-9
            gain=ref_rms/float(np.sqrt(np.mean(x*x)));scaled=z*gain
            values={scope:{key:analyzer.score(r,scaled,mask,w) for key,mask in masks.items()} for scope,w in weights.items()}
            results[name]=dict(gain=gain,gain_db=float(20*np.log10(gain)),fixed_gain_baseline=before,scores=values)
            missing,excess=analyzer.residuals(r,scaled)
            audios[name+'-missing']=analyzer.restore(missing,len(ref));audios[name+'-excess']=analyzer.restore(excess,len(ref))
        peak=max(float(np.max(abs(x))) for x in audios.values());common=min(1.,.9/max(peak,1e-15))
        for name,x in audios.items():sf.write(folder/(name+'.wav'),x*common,24000,subtype='PCM_24')
        boost=min(4.,.9/max(float(np.max(abs(audios['selected-'+k]))) for k in ('missing','excess')))
        boosted=np.concatenate([part for k in ('missing','excess') for part in (audios['selected-'+k]*boost,np.zeros(12000))])
        assert np.isfinite(boosted).all() and np.max(abs(boosted))<=.90000000001
        sf.write(folder/'selected-residual-boosted.wav',boosted,24000,subtype='PCM_24')
        prior_boost,rate=sf.read(parent/family/'residual-boosted-comparison.wav');assert np.max(abs(prior_boost))<=.900001
        report=dict(family=family,results=results,common_headroom=common,residual_boost=boost,note_support=support)
        save(folder/'report.json',report);summaries.append(report)
        print(family,{name:dict(gain=round(v['gain'],5),before=round(v['fixed_gain_baseline']['normalized_error_percent'],3),after=round(v['scores']['whole_phrase']['unfiltered']['normalized_error_percent'],3)) for name,v in results.items()},flush=True)
    save(out/'report.json',dict(tracks=summaries))
    audit(parent);save(out/'complete.json',{str(x.relative_to(out)):digest(x) for x in sorted(out.rglob('*')) if x.is_file()})
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);s=p.add_subparsers(dest='action',required=True);a=s.add_parser('run');a.add_argument('parent',type=Path);a.add_argument('output',type=Path);args=p.parse_args();run(args.parent,args.output)
