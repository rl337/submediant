"""Score breath timing predictions against independent, pinned flute measurements."""
import csv
from hashlib import sha256
from math import log2
from pathlib import Path
from statistics import median

from submediant.wind_acoustics import JetClock


OBSERVATIONS = {
    "compare_transit": ("held", "observed_leads", "predicted_leads", "fixed_us", "travel_us",
                        "register_misses", "case_errors_us", "calibration_us"),
}


class TransitActions:
    def __init__(self, clock: JetClock):
        self.clock = clock

    def compare_transit(self, *, hiss: int, digest: str):
        path = Path(__file__).resolve().parents[1]/"fixtures/wind/air02-pajupilli.csv"
        raw = path.read_bytes()
        if sha256(raw).hexdigest() != digest:
            raise ValueError("Changed flute timing observations")
        rows = [tuple(map(float, row[1:])) for row in csv.reader(raw.decode("ascii").splitlines())
                if int(row[0]) == hiss]
        (ramp, distance, speed, onset, pitch), *held = rows
        offset = onset-ramp/2
        residual = offset-self.clock.transit.delay_ms(distance, speed)
        fixed, travel, by_ramp = [], [], {}
        misses = 0
        for duration, edge, velocity, target, peak in held:
            predicted = self.clock.onset_ms(duration, residual, edge, velocity)
            fixed.append(abs(duration/2+offset-target))
            travel.append(abs(predicted-target))
            by_ramp.setdefault(duration, {})[edge] = target, predicted
            misses += abs(log2(pitch/peak)) > .5

        def longer_leads(index):
            return sum(pair[max(pair)][index] < pair[min(pair)][index] for pair in by_ramp.values())

        return dict(held=len(held), observed_leads=longer_leads(0), predicted_leads=longer_leads(1),
                    calibration_us=round(1000*residual), fixed_us=round(1000*median(fixed)),
                    travel_us=round(1000*median(travel)), register_misses=misses,
                    case_errors_us=",".join(str(round(1000*x)) for x in travel))
