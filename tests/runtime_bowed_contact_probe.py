"""Standalone and expressive block-parity replay of every contact-study snapshot."""
import sys,json
from pathlib import Path
from unittest.mock import patch
import numpy as np
from pyiv import get_injector
from submediant.bowed_contact import ContactState,BowedContactConfig,parse_contact_candidate
from submediant.instrument_description import canonical_json
from submediant.bowed_dsp import BowedInstrumentFactory
from scripts.bowed_contact_study import ContactStudyConfig
from scripts.bowed_physics_study import probe
raw=json.loads(Path(sys.argv[1]).read_text());models=[parse_contact_candidate(canonical_json(p)) for paths in raw['models'].values() for p in paths.values()]
factory=get_injector(ContactStudyConfig()).inject(BowedInstrumentFactory)
def forbidden(*a,**kw):raise AssertionError('Runtime attempted filesystem access or offline compilation')
with patch.object(Path,'read_text',forbidden),patch.object(Path,'read_bytes',forbidden),patch.object(ContactState,'compile',forbidden):
    for m in models:
        a=probe(factory,m,67,frames=6000);b=probe(factory,m,67,frames=6000)
        assert np.isfinite(a).all();np.testing.assert_array_equal(a,b)
print('Independent deterministic replay, no filesystem/offline compile:',len(models),flush=True)
sys.path.insert(0,str(Path(__file__).resolve().parent))
import test_geometry_first_bowed as checks
for m in models:
    with patch.object(checks,'TUNINGS',{m.family:checks.TUNINGS[m.family]}),patch.object(checks.GeometryFirstCompiler,'compile',return_value=m),patch.object(checks,'GeometryFirstBowedConfig',BowedContactConfig):
        checks.GeometryFirstTests('test_full_graph_slurs_bends_crossing_pizzicato_spool_parity').test_full_graph_slurs_bends_crossing_pizzicato_spool_parity()
print('Exact full-graph/137-frame spooling with expressive gestures:',len(models),flush=True)
