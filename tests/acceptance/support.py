"""Independent observations for piano stop and support studies."""
from hashlib import sha256
from itertools import product
import json
from pathlib import Path

import numpy as np

from submediant.component_model import require


def reference_board():
    raw = (Path(__file__).resolve().parents[1]/'fixtures/support/mobility.json').read_bytes()
    require(sha256(raw).hexdigest() ==
            'bf70606c55b61c0ee7b8c458fbbf7dfb02049ba26862f302884fdcd53f69f7e0',
            'Changed panel reference')
    data = json.loads(raw)
    ar, ai, br, bi = np.array(data['fields'])
    return np.array(data['correct']), np.array(data['rejected']), np.stack([ar+1j*ai, br+1j*bi])


def expected_stops(travel, mass, press, release):
    bottom = travel/press
    lift = bottom+.04
    times = np.array([bottom, lift+travel/release])
    switches = np.array([.65*bottom, lift+.65*travel/release])
    return times, switches, np.array([press, -release])*mass


def expected_pressure(t, stops, impulses):
    # Differentiate the exact underdamped impulse displacement twice.
    omega = 2*np.pi*220
    wd = np.sqrt(omega**2-20**2)
    delay = t[:, None]-stops
    acceleration = np.exp(-20*delay)*(-40*np.cos(wd*delay)+(800-omega**2)/wd*np.sin(wd*delay))
    return 1.2*.01/(2*np.pi*.6)*(acceleration @ impulses)
