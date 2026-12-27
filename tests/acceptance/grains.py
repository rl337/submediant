"""Pair contact histories with analytic clocks before comparing the resonator."""
import numpy as np

from submediant.grain_motion import (GrainTravel, ScrapingTool, gap_distance,
                                     gap_statistics, tail_mode_hz)
from submediant.palm_motion import GestureResponse


OBSERVATIONS = {
    'compare_packets': ('time_error_s', 'distance', 'burst_ratio', 'count_error'),
    'separate_contacts': ('time_error_s', 'off_grid', 'rate_error_hz', 'tail_error_hz'),
}


def error(events, target):
    if len(events) != len(target):
        return 1.
    return max(abs(np.asarray(events)-target))


class GrainsActions:
    def __init__(self, grains: GrainTravel, tool: ScrapingTool, response: GestureResponse):
        self.grains, self.tool, self.response = grains, tool, response

    def compare_packets(self):
        timing, distances, ratios, counts = [], [], [], []
        frozen = ((88, 129), (89, 126), (87, 138), (90, 129),
                  (93, 130), (86, 135), (87, 138), (93, 140))
        for seed, (bursts, gap_count) in enumerate(frozen, 410):
            rng = np.random.default_rng(seed)
            x, v = rng.uniform(.001, .003, 24), rng.uniform(.99, 1.01, 24)
            n = np.arange(12)[:, None]
            exact = (.05-x+.05*(.95**(-n)-1)/.05)/v
            expected = np.sort(exact[exact <= .51])
            random = self.grains.random_impacts(len(expected), .51, rng)
            measured = self.grains.impacts(.05, x, v, .95, .51)
            timing.append(error(measured, expected))
            gaps, length = gap_statistics(measured, .002)
            control, baseline = gap_statistics(random, .002)
            distances.append(gap_distance(gaps, control))
            ratios.append(length/baseline)
            counts.extend((abs(192/baseline-bursts), abs(192/length-8),
                           abs(191*distances[-1]-gap_count)))
        return dict(time_error_s=max(timing), distance=min(distances),
                    burst_ratio=min(ratios), count_error=max(counts))

    def separate_contacts(self):
        timing, off_grid, rates, tails = [], [], [], []
        for speed, rate, count in ((.2, 100, 12), (.4, 200, 25)):
            exact = np.arange(1, rate//5+1)/rate
            offsets = exact[:, None]+[.0024, .0036, .0042]
            teeth = self.tool.crossings(speed, .002, .201)
            slips = self.tool.slips(speed, 100., .31, .201)
            pins = self.tool.rebounds(teeth, .012, 10., .5, .002, .201)
            timing.extend((error(teeth, exact), error(slips, .0031*np.arange(1, count+1)/speed),
                           error(pins, offsets[offsets <= .201])))
            rates.append(abs(1/np.mean(np.diff(teeth))-rate))
            for events in (slips, pins):
                distance = np.min(abs(exact[:, None]-events), axis=0)
                off_grid.append(np.mean(distance > .0001))
            for train in (teeth, np.r_[teeth, slips, pins]):
                drive = np.zeros(12000)
                np.add.at(drive, np.rint(train*48000).astype(int), 1.)
                dry, _ = self.response.render((713.,), 8., 48000, drive, (1.,))
                tails.append(abs(tail_mode_hz(dry[-2000:], 48000)-713))
        return dict(time_error_s=max(timing), off_grid=min(off_grid),
                    rate_error_hz=max(rates), tail_error_hz=max(tails))
