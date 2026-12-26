"""Run with PYTHONPATH=src:tests and OPENBLAS_NUM_THREADS=1 from the checkout."""
import json
from pyiv import get_injector

from acceptance.config import AcceptanceConfig
from acceptance.joint import JointActions

results = []
for signed in (False, True):
    for aim in (0, 100):
        args = dict(aim_um=aim, signed=signed, fresh='re26' if signed else 're25',
                    training=['xa20', 're07', 're09'] if signed else ['re07', 're09', 'xa22'],
                    pool=['xa22','re12','re13','re14','re15','re19'] if signed else [])
        metrics = get_injector(AcceptanceConfig()).inject(JointActions).baseline(**args)[0]
        results.append(dict(args=args, metrics=metrics))
print(json.dumps(results, indent=2, allow_nan=False))
