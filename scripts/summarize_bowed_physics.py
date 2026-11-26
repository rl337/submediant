"""Summarize frozen bowed comparisons without rerendering or selecting models."""
import argparse,json
from pathlib import Path
from hashlib import sha256
p=argparse.ArgumentParser(description=__doc__);p.add_argument('study',type=Path);p.add_argument('output',type=Path);a=p.parse_args()
report=json.loads((a.study/'analysis.json').read_text());frozen=json.loads((a.study/'frozen.json').read_text());rows=[]
for family in ('violin','viola','cello'):
    selected=[r for r in report['rows'] if r['source']['family']==family and r['source']['Articulation']=='arco' and r['source']['role']=='evaluation' and r.get('status','qualified')=='qualified']
    means={k:sum(r['comparisons'][k]['loss'] for r in selected)/len(selected) for k in frozen['models'][family]}
    rows.append(dict(family=family,evaluation_pitch='A4',loss=means,scratch_fit_vs_extended_fit_percent=100*(means['scratch-fit']/means['extended-fit']-1)))
out=dict(analysis_sha256=sha256((a.study/'analysis.json').read_bytes()).hexdigest(),families=rows,unqualified=[dict(source=r['source'],reason=r['reason']) for r in report['rows'] if r.get('status')=='unqualified'],exposure=report['exposure'])
with a.output.open('x') as f:json.dump(out,f,indent=2);f.write('\n')
print(json.dumps(out,indent=2))
