"""Replay all frozen ablation models/priors independently and with tiny blocks."""
import sys,json
from pathlib import Path
from unittest.mock import patch
import numpy as np
from pyiv import get_injector
from submediant.bowed_ablation import parse_ablation_candidate,BowedAblationConfig,BowedAblationCompiler
from submediant.geometry_first_bowed import GeometryFirstCompiler
from submediant.instrument_description import canonical_json
from submediant.bowed_dsp import BowedInstrumentFactory
from scripts.bowed_ablation_study import AblationStudyConfig
from scripts.bowed_physics_study import probe
raw=json.loads(Path(sys.argv[1]).read_text())
models=[parse_ablation_candidate(canonical_json(p)) for category in ('models','priors') for paths in raw[category].values() for p in paths.values()]
factory=get_injector(AblationStudyConfig()).inject(BowedInstrumentFactory)
def forbidden(*a,**kw):raise AssertionError('Runtime requested filesystem or physical compiler')
with patch.object(Path,'read_text',forbidden),patch.object(Path,'read_bytes',forbidden),patch.object(BowedAblationCompiler,'compile',forbidden),patch.object(GeometryFirstCompiler,'compile',forbidden):
    for m in models:
        a=probe(factory,m,67,frames=6000);b=probe(factory,m,67,frames=6000)
        assert len(a)==6000 and np.isfinite(a).all();np.testing.assert_array_equal(a,b)
print('Independent deterministic replay with filesystem/compilers forbidden:',len(models),flush=True)
sys.path.insert(0,str(Path(__file__).resolve().parent))
import test_geometry_first_bowed as checks
for m in models:
    with patch.object(checks,'TUNINGS',{m.family:checks.TUNINGS[m.family]}),patch.object(checks.GeometryFirstCompiler,'compile',return_value=m),patch.object(checks,'GeometryFirstBowedConfig',BowedAblationConfig):
        checks.GeometryFirstTests('test_full_graph_slurs_bends_crossing_pizzicato_spool_parity').test_full_graph_slurs_bends_crossing_pizzicato_spool_parity()
print('Exact full-graph/137-frame spooling with slurs/bends/crossings/pizzicato:',len(models),flush=True)
