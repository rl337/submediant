import json
from pyiv import get_injector
from acceptance.config import AcceptanceConfig
from acceptance.joint import JointActions
from pathlib import Path
from acceptance.captures import DIGESTS
DIGESTS.setdefault("re29-re30","7a001f756681e6301dfddd0ac904248df80bbf9ee4ee9636839e76572098da4f")
rows=[]
for phase, fresh in [(False,'re29'),(True,'re30')]:
    training = ['xa20','re07','re09'] if phase else ['re07','re09','xa22']
    pool = ['xa22','re12','re13','re14','re15','re19'] if phase else []
    for aim in (0,100):
        args=dict(aim_um=aim,signed=phase,fresh=fresh,training=training,pool=pool)
        report=get_injector(AcceptanceConfig()).inject(JointActions).baseline(**args)[0]
        print(aim,fresh,report,flush=True)
        rows.append(dict(args=args, metrics=report))
Path('scripts/incoming/baseline.json').write_text(json.dumps(rows, allow_nan=False, indent=2)+'\n')
