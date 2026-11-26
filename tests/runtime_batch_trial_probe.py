"""Fresh-process corpus-free replay probe for exported isolated trial models."""
import json,sys
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'src'),str(ROOT)]
from pyiv import get_injector
from submediant.batch_trial_models import BatchTrialModel,BatchTrialRenderer
from submediant.instrument_description import canonical_json
from scripts.physics_batch_study import BatchConfig
from submediant.physical_modeler import CorpusReader

batch=Path(sys.argv[1]);protocol=json.loads((batch/'protocol.json').read_text());models=[]
for target in protocol['targets']:
    frozen=json.loads((batch/target['id']/'frozen.json').read_text())
    for key,payload in frozen['models'].items():
        models.append((target['id'],key,BatchTrialModel.parse(canonical_json(payload))))
renderer=get_injector(BatchConfig()).inject(BatchTrialRenderer);count=0
with patch.object(CorpusReader,'read',side_effect=AssertionError('Corpus reader invoked')),patch.object(Path,'read_text',side_effect=AssertionError('External text read')),patch.object(Path,'read_bytes',side_effect=AssertionError('External bytes read')):
    for target,key,model in models:
        pitch=40 if target.endswith('bass') else 55 if target=='cello' else None
        audio=renderer.render(model,pitch,6000)
        assert len(audio)==6000
        count+=1
print(json.dumps(dict(models_replayed=count,corpus_reader_forbidden=True,path_reads_forbidden=True)))
