"""Paired PMS control qualification at fixed output gain."""
from hashlib import sha256
import json
from pathlib import Path

from submediant.bow_return import BowIsolation


OBSERVATIONS = {'bow_load': ('speed_error', 'ratio_error', 'pressure_leak', 'least_rise')}


class BowspeedActions:
    def __init__(self, meter: BowIsolation):
        self.meter = meter

    def bow_load(self, *, seed: int):
        raw = (Path(__file__).parents[1]/'fixtures/bowspeed/means.jsonl').read_bytes()
        if sha256(raw).hexdigest() != '06928c3151e6a2c780679e32551153a4bc58debaf5563faf99b9221d2f61bc91':
            raise ValueError('Changed bow measurements')
        pairs = {(pressure, speed): (v, f) for key, pressure, speed, v, f in
                 map(json.loads, raw.splitlines()) if key == seed}
        speeds = (.04, .08)
        velocity, load = ([[pairs[p, s][i] for s in speeds] for p in (.35, .65)] for i in (0, 1))
        result = self.meter.measure(speeds, velocity, load)
        return dict(speed_error=result.command_error, ratio_error=result.ratio_error,
                    pressure_leak=result.pressure_leak, least_rise=min(result.load_change))
