"""Matched device paths and signed contact observations."""
from .playback import PlaybackSessions
from pathlib import Path
import json

from .fidelity import _instrument, _part


def prepared(sessions, source, config_hook):
    path = Path(__file__).parents[1]/'fixtures/acceptance/fidelity'/f'{source}.json'
    case = json.loads(path.read_text())['steps'][0]['with']
    observed = set()
    device, config = _instrument(case['instrument'], case['values'][0], case['retained'],
                                 {}, observed, case['decode'])
    part = _part(device, case['pitch'], case['velocity'], 4800)
    return sessions.plan(config_hook(config), device, part, 4800, observed)
