"""Annotation-edge and spectral-proxy event context for prior frozen performances."""
import argparse,json,zipfile
from pathlib import Path
from hashlib import sha256
from collections import defaultdict
import numpy as np
from pyiv import get_injector
from scripts.reference_band_study import audit as audit_bands
from scripts.urmp_phrase_study import save,digest
from scripts.physical_modeler import snapshot
from submediant.bowed_resonance_diagnostics import ResonanceConfig,ResonanceAnalyzer

def run(bands,texture,bites,out):
    import soundfile as sf
    if out.exists():raise ValueError('Preserve event results')
    audit_bands(bands);out.mkdir(parents=True);base=json.loads((bands/'protocol.json').read_text());tracks=json.loads((texture/'protocol.json').read_text())['tracks'];files=snapshot()
    with zipfile.ZipFile(out/'source.zip','x',zipfile.ZIP_DEFLATED) as z:
        for name,data in files.items():z.writestr(name,data)
    pins={str(bands/'complete.json'):digest(bands/'complete.json'),str(texture/'protocol.json'):digest(texture/'protocol.json')}
    for t in tracks:
        for n in ('reference','original','selected'):
            path=Path(next(p for p in base['inputs'] if p.endswith('/'+t['family']+'/'+n+'.wav')));pins[str(path)]=digest(path)
        path=bites/t['family']/'reference-analysis.json';pins[str(path)]=digest(path)
    save(out/'protocol.json',dict(inputs=pins,source_sha256={n:sha256(d).hexdigest() for n,d in files.items()},source_zip_sha256=digest(out/'source.zip'),
        method='1024-frame complete symmetric-Hann windows,256hop; attack/release-edge margins min100ms,quarter-note-duration; remaining interior. Whole-phrase RMS scalar fixed across events; frame-normalized shape separate.',
        bite='Reference spectral rise_index >=0.5 within interiors versus <0.5; contiguous usable10ms cells only. Circular spectral association, not independent bite/force labels.',
        limits='Three previously examined phrases; short note edges can be unresolved. Last100ms of annotated note is an offset-edge region, not measured free release.'))
    a=get_injector(ResonanceConfig()).inject(ResonanceAnalyzer);all_reports=[]
    for t in tracks:
        fam=t['family'];waves={n:sf.read(next(p for p in pins if p.endswith('/'+fam+'/'+n+'.wav')))[0] for n in ('reference','original','selected')}
        series=json.loads((bites/fam/'reference-analysis.json').read_text())['timeseries'];rows=[]
        for note in t['notes']:
            start=note['start_frame']-t['start_frame'];stop=start+note['duration_frames'];margin=min(2400,note['duration_frames']//4)
            intervals=[(start,start+margin,'attack'),(start+margin,stop-margin,'interior'),(stop-margin,stop,'offset-edge')]
            # Build only contiguous classified cells within this note's interior.
            runs=[]
            for v in series:
                f=v['frame'];rise=v.get('rise_index')
                if not (start+margin<=f and f+240<=stop-margin and v['usable'] and rise is not None):continue
                label='high-proxy' if rise>=.5 else 'low-proxy'
                if runs and runs[-1][1]==f and runs[-1][2]==label:runs[-1]=(runs[-1][0],f+240,label)
                else:runs.append((f,f+240,label))
            intervals.extend(runs)
            for name in ('original','selected'):
                for row in a.events(waves['reference'],waves[name],intervals):rows.append(dict(model=name,note=note['index'],pitch=note['pitch'],**row))
        summaries=[]
        for model in ('original','selected'):
            for label in ('attack','interior','offset-edge','high-proxy','low-proxy'):
                rr=[r for r in rows if r['model']==model and r['label']==label and r.get('shapeErrorPercent') is not None];notes=defaultdict(list)
                for r in rr:notes[r['note']].append(r)
                values=[float(np.mean([r['shapeErrorPercent'] for r in nn])) for nn in notes.values()]
                summaries.append(dict(model=model,label=label,notes=len(notes),windows=sum(r['windows'] for r in rr),uniqueSeconds=sum(r['uniqueSeconds'] for r in rr),
                    noteBalancedMedianShapeErrorPercent=float(np.median(values)) if values else None,
                    fixedGainErrorPercent=100*float(np.sqrt(sum(r['squaredError'] for r in rr)/sum(r['referenceEnergy'] for r in rr))) if rr else None))
        pairs=[]
        for model in ('original','selected'):
            note_groups=defaultdict(lambda:defaultdict(list))
            for r in rows:
                if r['model']==model and r.get('shapeErrorPercent') is not None:note_groups[r['note']][r['label']].append(r['shapeErrorPercent'])
            for left,right in (('attack','interior'),('high-proxy','low-proxy')):
                deltas=[float(np.mean(v[left])-np.mean(v[right])) for v in note_groups.values() if left in v and right in v]
                pairs.append(dict(model=model,left=left,right=right,pairedNotes=len(deltas),medianShapeDifference=float(np.median(deltas)) if deltas else None,leftWorseFraction=float(np.mean(np.array(deltas)>0)) if deltas else None))
        report=dict(family=fam,summary=summaries,withinNoteContrasts=pairs,rows=rows);save(out/(fam+'.json'),report);all_reports.append(dict(family=fam,summary=summaries,withinNoteContrasts=pairs));print(fam,pairs,flush=True)
    save(out/'summary.json',dict(tracks=all_reports))
    for path,h in pins.items():assert digest(Path(path))==h
    save(out/'complete.json',{str(p.relative_to(out)):digest(p) for p in sorted(out.rglob('*')) if p.is_file()})

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('bands','texture','bites','output'):p.add_argument(name,type=Path)
    a=p.parse_args();run(a.bands,a.texture,a.bites,a.output)
