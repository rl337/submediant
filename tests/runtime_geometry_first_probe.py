import sys,json,math
from pathlib import Path
from dataclasses import replace
from unittest.mock import patch
import numpy as np
from pyiv import get_injector
from submediant.geometry_first_bowed import GeometryFirstDescription,plate_inventory,plate_frequencies,PLATE_MODES,parse_bowed_candidate
from submediant.instrument_description import canonical_json
from submediant.bowed_dsp import BowedInstrumentFactory
from scripts.bowed_end_to_end_study import ComparisonStudyConfig
from scripts.bowed_physics_study import probe
root=Path.cwd()
for family in ('violin','viola','cello'):
 d=GeometryFirstDescription.parse((root/'examples/instruments/geometry-first-bowed'/f'{family}.json').read_text())
 selected,omitted=plate_inventory(d)
 eligible=sorted((f,m) for f,m in zip(plate_frequencies(replace(d,stiffness_correction=1)),PLATE_MODES) if f*math.sqrt(.5)>=30 and f*math.sqrt(2)<=4000)
 assert selected==tuple(m for f,m in eligible[:4])
 for factor in (.5,.75,1.,1.5,2.): assert plate_inventory(replace(d,stiffness_correction=factor))== (selected,omitted)
 for row in omitted:
  eligible_mode=any(m==row['indices'] for f,m in eligible)
  assert row['reason']==('beyond four-mode budget' if eligible_mode else 'outside runtime band over stiffness range')
 with patch('submediant.geometry_first_bowed.plate_frequencies',return_value=(1.,)*16):
  try:plate_inventory(d)
  except ValueError:pass
  else:raise AssertionError('Missing insufficient-mode rejection')
 print(family,'mode inventory verified',selected)
if len(sys.argv)>1:
 raw=json.loads(Path(sys.argv[1]).read_text())['models']
 models=[parse_bowed_candidate(canonical_json(p)) for paths in raw.values() for p in paths.values()]
 factory=get_injector(ComparisonStudyConfig()).inject(BowedInstrumentFactory)
 def forbidden(*a,**kw):raise AssertionError('Runtime filesystem access')
 with patch.object(Path,'read_text',forbidden),patch.object(Path,'read_bytes',forbidden):
  for m in models:
   a=probe(factory,m,67,frames=6000);b=probe(factory,m,67,frames=6000)
   assert len(a)==6000 and np.isfinite(a).all()
   np.testing.assert_array_equal(a,b)
 print('Standalone deterministic runtime replay without filesystem reads:',len(models))
 sys.path.insert(0,str(root/'tests'))
 import test_geometry_first_bowed as checks
 for m in models:
  with patch.object(checks,'TUNINGS',{m.family:checks.TUNINGS[m.family]}),patch.object(checks.GeometryFirstCompiler,'compile',return_value=m):
   checks.GeometryFirstTests('test_full_graph_slurs_bends_crossing_pizzicato_spool_parity').test_full_graph_slurs_bends_crossing_pizzicato_spool_parity()
 print('Full graph versus137-frame spooling with slurs/bends/crossings/pizzicato:',len(models))
