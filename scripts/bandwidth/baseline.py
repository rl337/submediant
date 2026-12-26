import json
from pyiv import get_injector
from acceptance.config import AcceptanceConfig
from acceptance.bandwidth import BandwidthActions, hammer_measure

tools = get_injector(AcceptanceConfig()).inject(BandwidthActions)
print(json.dumps(dict(hammer={r: hammer_measure(tools.sessions, r, False)[1] for r in (2, 4, 8, 16)},
                      bars={p: tools.baseline_bar(p)[0] for p in (78, 91, 100, 104)},
                      spectra={s: tools.baseline_spectra(s)[-1] for s in (17, 91)}),
                 indent=2, allow_nan=False))
