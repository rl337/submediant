"""Pitch/string/ff-matched Iowa–TinySOL variability versus frozen model mismatch."""
import argparse,json,zipfile
from pathlib import Path
from hashlib import sha256
from collections import defaultdict
import numpy as np
from pyiv import get_injector
from scripts.urmp_phrase_study import save,digest
from scripts.physical_modeler import snapshot
from submediant.matched_bowed_references import MatchedReferenceConfig,MatchedReferenceAnalyzer
from submediant.bowed_resonance_diagnostics import ResonanceAnalyzer

def run(study,out):
    if out.exists():raise ValueError('Preserve matched-reference study')
    prior=json.loads((study/'samples-complete.json').read_text());assert digest(study/'samples.json')==prior['samples_sha256']
    for name,h in prior['files'].items():assert digest(study/name)==h
    rows=json.loads((study/'samples.json').read_text())['rows'];lookup=defaultdict(lambda:defaultdict(list))
    for row in rows:
        s=row['source']
        if s['dynamic']=='ff':lookup[(s['family'],s['pitch'],s['physical_string'])][s['source']].append(row)
    pairs=[];unmatched=[]
    for key,arms in sorted(lookup.items()):
        eligible=[r for r in arms.get('tinysol',[]) if r['source'].get('source_metadata',{}).get('Needed digital retuning')=='FALSE' and not r['source'].get('resampled')]
        if len(arms.get('iowa',[]))==1 and len(eligible)==1:pairs.append((key,arms['iowa'][0],eligible[0]))
        else:unmatched.append(dict(key=key,iowa=len(arms.get('iowa',[])),unprocessedTinysol=len(eligible),reason='No unique exact unprocessed pair'))
    out.mkdir(parents=True);files=snapshot()
    with zipfile.ZipFile(out/'source.zip','x',zipfile.ZIP_DEFLATED) as z:
        for n,d in files.items():z.writestr(n,d)
    save(out/'protocol.json',dict(parent=str(study.resolve()),samples_complete_sha256=digest(study/'samples-complete.json'),source_sha256={n:sha256(d).hexdigest() for n,d in files.items()},source_zip_sha256=digest(out/'source.zip'),
        pairs=[dict(family=k[0],pitch=k[1],string=k[2],iowa=i['key'],tinysol=t['key']) for k,i,t in pairs],unmatched=unmatched,
        selection='Exact family/nominal pitch/physical string/ff/arco; TinySOL unprocessed only. Unique one-to-one pairs. Corpus-qualified observed F0, no waveform retuning.',
        metric='Symmetric100*Hellinger distance on resolved harmonic shares plus complement over DC–Nyquist. Joint reference-defined relative support applied to both references and both pitch-conditioned model renders.',
        limits=['Matched-reference variability, not universal lower bound or percent physical error.','ff labels are not calibrated bow forces or equivalent performances. Different specimens/players/recording chains remain confounded.',
            'Relative support reduces tuning confounding but different FFT resolution in harmonic units remains. Complement includes unresolved/higher harmonics and nonharmonic energy, not only noise.',
            'Resolve/register strata reported; no claim all vectors have same detail. All recordings previously examined; not fresh validation.']))
    inj=get_injector(MatchedReferenceConfig());a=inj.inject(MatchedReferenceAnalyzer);results=[]
    for key,i,t in pairs:
        paths={n:study/'samples'/f"{r['index']:04d}.npz" for n,r in (('iowa',i),('tinysol',t))};arrays={n:np.load(path) for n,path in paths.items()}
        spectra=dict(iowa=arrays['iowa']['reference'],tinysol=arrays['tinysol']['reference'],modelIowa=arrays['iowa']['model'],modelTinysol=arrays['tinysol']['model'])
        anchors={n:r['preprocessing']['f0'] for n,r in (('iowa',i),('tinysol',t))}
        ranges={n:(min(r['preprocessing']['pitch_windows']+[anchors[n]]),max(r['preprocessing']['pitch_windows']+[anchors[n]])) for n,r in (('iowa',i),('tinysol',t))}
        report=a.compare(spectra,anchors,ranges)
        results.append(dict(family=key[0],pitch=key[1],string=key[2],iowaKey=i['key'],tinysolKey=t['key'],anchors=anchors,ranges=ranges,
            sourcePins={n:digest(path) for n,path in paths.items()},tuningDifferenceCents=float(1200*np.log2(anchors['tinysol']/anchors['iowa'])),**report))
        for array in arrays.values():array.close()
    summaries=[]
    for family in ('violin','viola','cello'):
        for stratum in ('all','4–7','8–15','16'):
            rr=[r for r in results if r['family']==family and (stratum=='all' or (stratum=='16' and len(r['resolvedHarmonics'])==16) or (stratum=='8–15' and 8<=len(r['resolvedHarmonics'])<16) or (stratum=='4–7' and 4<=len(r['resolvedHarmonics'])<8))]
            if not rr:continue
            harmonic={k:float(np.median([r['harmonicShareDistance'][k] for r in rr])) for k in ('referenceReference','modelIowa','modelTinysol','modelModel')}
            absolute={k:float(np.median([r['absoluteShareDistance'][k] for r in rr])) for k in ('referenceReference','modelIowa','modelTinysol','modelModel')}
            summary=dict(family=family,resolvedStratum=stratum,pairs=len(rr),pitches=sorted({r['pitch'] for r in rr}),medianHarmonicDistance=harmonic,medianAbsoluteDistance=absolute,
                modelWorseThanReferencesFraction={name:float(np.mean([r['harmonicShareDistance'][name]>r['harmonicShareDistance']['referenceReference'] for r in rr])) for name in ('modelIowa','modelTinysol')})
            summaries.append(summary)
            if stratum=='all':print(family,summary,flush=True)
    # Report numerical sensitivity using same synthesis family, not real recordings.
    ra=inj.inject(ResonanceAnalyzer);time=np.arange(24000)/24000
    def synthetic(f,vib):
        phase=2*np.pi*np.cumsum(f*(1+.004*np.sin(2*np.pi*5*time)) if vib else np.full(len(time),f))/24000
        return sum(.08/h*np.sin(h*phase) for h in range(1,13))
    x=ra.mean_spectrum(synthetic(220,False));synthetic_results={}
    for vib in (False,True):
        y=ra.mean_spectrum(synthetic(222,vib));z=a.compare(dict(iowa=x,tinysol=y,modelIowa=x,modelTinysol=y),dict(iowa=220.,tinysol=222.),dict(iowa=(220.,220.),tinysol=(221.,223.) if vib else (222.,222.)))
        synthetic_results['tuningPlusVibrato' if vib else 'tuningOnly']=z['harmonicShareDistance']['referenceReference']
    save(out/'report.json',dict(summary=summaries,rows=results,syntheticSensitivity=synthetic_results))
    plot(out,summaries)
    assert digest(study/'samples-complete.json')==json.loads((out/'protocol.json').read_text())['samples_complete_sha256']
    save(out/'complete.json',{str(p.relative_to(out)):digest(p) for p in sorted(out.rglob('*')) if p.is_file()})

def plot(out,summaries):
    from unchartable import Chart, Series
    from submediant.report_charts import save_report
    rows = [r for r in summaries if r['resolvedStratum'] == 'all']
    labels = tuple(f"{r['family']} ({r['pairs']} pairs)" for r in rows)
    names = {'referenceReference': 'Iowa / TinySOL', 'modelIowa': 'Model / Iowa', 'modelTinysol': 'Model / TinySOL'}
    charts = tuple(Chart(labels, tuple(Series(label, tuple(r[metric][key] for r in rows))
                                     for key, label in names.items()),
                         title=title, y_label='Median share distance (0–100)')
                   for metric, title in (('medianHarmonicDistance', 'Pitch-relative harmonic shares'),
                                         ('medianAbsoluteDistance', 'Absolute frequency-band shares')))
    save_report(out/'matched-variability.png', charts, columns=2,
                title='Matched ff / pitch / played string; unprocessed references',
                caption='Descriptive variability, not an irreducible error floor')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('study',type=Path);p.add_argument('output',type=Path);a=p.parse_args();run(a.study,a.output)
