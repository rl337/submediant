"""Recompute frozen texture score components; no fitting or reselection."""
import argparse,json
from pathlib import Path
from dataclasses import replace
import numpy as np
from pyiv import get_injector
from scripts.luthier_experiments import audit,read,texture_native,TextureExperimentConfig,ResearchResponse,texture
from scripts.urmp_phrase_study import save,digest
from submediant.bowed_texture_fit import TextureObjective,aggregate

def run(parent,out):
    if out.exists():raise ValueError('Preserve earlier audit')
    audit(parent);p=read(parent/'protocol.json');tracks=texture.protocol(Path(p['textureParent']),False)['tracks'];prior=read(parent/'texture/evaluation.json');inj=get_injector(TextureExperimentConfig());objective=inj.inject(TextureObjective)
    out.mkdir(parents=True);results={}
    for track in tracks:
        fam=track['family'];old=next(t for t in prior if t['family']==fam);ctx=texture.context(track,inj);prepared=texture.targets(track,'validation',objective);selected=ResearchResponse(**old['selected']['response']);arms={'neutral':ResearchResponse(),'selected':selected,'constant-proxy':replace(selected,constant_proxy=old['constantProxy']),'mean-cycle':replace(selected,steady=True)};results[fam]={}
        for name,response in arms.items():
            _,wave=texture_native(ctx,response,inj);rows=texture.waveform_scores(wave,prepared,objective);score=aggregate(rows)
            if abs(score['loss']-old['results'][name]['summary']['loss'])>1e-12:raise ValueError('Frozen score replay mismatch')
            strata={}
            for stratum in sorted({v['stratum'] for v in rows}):
                subset=[v for v in rows if v['stratum']==stratum];terms={}
                for term in sorted({k for row in subset for k in row['terms']}):
                    values=[v['terms'][term] for v in subset if term in v['terms']];terms[term]=dict(mean=float(np.mean(values)),eligible=len(values))
                strata[stratum]=dict(n=len(subset),meanTerms=terms)
            results[fam][name]=dict(rows=rows,summary=score,strata=strata)
        print(fam,{arm:{stratum:values['meanTerms'] for stratum,values in item['strata'].items()} for arm,item in results[fam].items()},flush=True)
    local=read(parent/'local/evaluation.json');deficits={}
    for fam,harmonic in (('violin',8),('viola',8),('cello',9)):
        deficits[fam]={}
        for src in ('iowa','tinysol'):
            rr=[r for r in local if r['family']==fam and r['source']==src and r['clean'] and r['arms']['baseline']['referenceHarmonicShares'][harmonic-1]>=.001]
            deficits[fam][src]=dict(harmonic=harmonic,n=len(rr),medianDb={arm:float(np.median([10*np.log10(max(r['arms'][arm]['harmonicShares'][harmonic-1],1e-30)/r['arms'][arm]['referenceHarmonicShares'][harmonic-1]) for r in rr])) for arm in ('baseline','broad','local')})
    save(out/'report.json',dict(texture=results,targetHarmonicDeficits=deficits,inputs={str(parent.resolve()/'complete.json'):digest(parent/'complete.json')},scriptSha256=digest(Path(__file__)),qualification='Post-hoc decomposition and exact replay of frozen validation scores; no selection. Term eligibility and objective weights differ, so raw component magnitudes are not interchangeable.'))
    save(out/'complete.json',{x.name:digest(x) for x in out.iterdir() if x.is_file()});print('Target harmonic deficits',json.dumps(deficits,indent=2))

def main(arguments=None):
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('parent',type=Path);p.add_argument('output',type=Path);a=p.parse_args(arguments);run(a.parent,a.output)
if __name__=='__main__':main()
