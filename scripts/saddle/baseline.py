import json
from pathlib import Path
from pyiv import get_injector
from acceptance.config import AcceptanceConfig
from acceptance.saddle import SaddleActions, PAIRS

actions = get_injector(AcceptanceConfig()).inject(SaddleActions)
print(json.dumps(actions.private_scores(Path('build/luthier2'), [.2]*len(PAIRS)), indent=2, allow_nan=False))
