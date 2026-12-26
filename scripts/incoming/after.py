import json
from pyiv import get_injector
from acceptance.config import AcceptanceConfig
from acceptance.joint import JointActions
rows=json.load(open('scripts/incoming/baseline.json'))
for row in rows:
 m=get_injector(AcceptanceConfig()).inject(JointActions).forecast_feedback(**row['args'])
 assert all(m[k]==v for k,v in row['metrics'].items())
 row['after']=m
 print(m['fresh_primary'],m['fresh_failures'],m.get('pool_primary'),m.get('pool_failures'),flush=True)
json.dump(rows,open('build/luthier2/incoming17/after.json','w'),allow_nan=False)
