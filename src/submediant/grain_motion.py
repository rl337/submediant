"""Offline timing of individual particle and tool contacts."""
from math import acos, hypot, tau

import numpy as np
from pyiv import Config

from .component_model import require


def gap_statistics(events_s, split_s: float):
    """Return sorted intervals and mean number of impacts per burst."""
    times = np.asarray(events_s, dtype=float)
    require(times.ndim == 1 and len(times) >= 2 and np.isfinite(times).all()
            and times[0] >= 0 and 0 < split_s < np.inf, 'Invalid contact train')
    gaps = np.diff(times)
    require(np.all(gaps >= 0), 'Unordered contacts')
    return np.sort(gaps), len(times)/(1 + np.count_nonzero(gaps > split_s))


def gap_distance(first_s, second_s):
    """Supremum of the empirical gap CDF difference, including ties."""
    first_s, second_s = (np.asarray(x, float) for x in (first_s, second_s))
    require(all(x.ndim == 1 and x.size and np.isfinite(x).all() and np.all(x >= 0)
                for x in (first_s, second_s)), 'Invalid gaps')
    points = np.union1d(first_s, second_s)

    def cdf(values):
        return np.searchsorted(np.sort(values), points, side='right') / len(values)

    return np.max(abs(cdf(first_s) - cdf(second_s)))


def tail_mode_hz(tail, rate: int):
    """Infer the natural frequency of a single freely ringing oscillator."""
    y = np.asarray(tail, dtype=float)
    require(y.ndim == 1 and len(y) >= 4 and np.isfinite(y).all() and rate > 0,
            'Invalid free tail')
    (a, b), _, rank, _ = np.linalg.lstsq(np.column_stack((y[1:-1], y[:-2])), y[2:], rcond=None)
    require(rank == 2 and a*a < -4*b, 'No ringing pair')
    radius = np.sqrt(-b)
    return rate*hypot(acos(a/(2*radius)), np.log(radius))/tau


class GrainTravel:
    """Ballistic travel in one dimension between fixed parallel walls."""

    def random_impacts(self, count: int, duration_s: float, rng: np.random.Generator):
        """Condition a homogeneous Poisson process on its impact count."""
        require(isinstance(count, int) and 0 <= count <= 1_000_000
                and 0 < duration_s < np.inf, 'Invalid collision window')
        return np.sort(rng.uniform(0., duration_s, count))

    def impacts(self, width_m: float, positions_m, velocities_m_s,
                restitution: float, duration_s: float):
        x, v = np.asarray(positions_m, float), np.asarray(velocities_m_s, float)
        require(x.shape == v.shape and x.ndim == 1 and 0 < width_m < np.inf
                and np.all((0 < x) & (x < width_m)) and np.isfinite(v).all()
                and 0 <= restitution <= 1 and 0 < duration_s < np.inf,
                'Invalid grain motion')
        events = []
        for position, speed in zip(x, v):
            time = 0.
            while speed:
                wall = width_m if speed > 0 else 0.
                time += (wall-position)/speed
                if time > duration_s:
                    break
                require(len(events) < 1_000_000, 'Too many impacts')
                events.append(time)
                speed *= -restitution
                position = wall
        return np.sort(events)


class ScrapingTool:
    """Monotone draw with a periodic surface and an independent spring tip."""

    def crossings(self, speed_m_s: float, spacing_m: float, duration_s: float):
        require(all(0 < n < np.inf for n in (speed_m_s, spacing_m, duration_s))
                and duration_s*speed_m_s/spacing_m < 1_000_000, 'Invalid ridge travel')
        return np.arange(1, 1+int(duration_s*speed_m_s/spacing_m))*spacing_m/speed_m_s

    def slips(self, speed_m_s: float, stiffness_n_m: float, threshold_n: float,
              duration_s: float):
        """The tip sticks until breakaway, then relaxes completely."""
        require(0 < stiffness_n_m < np.inf, 'Invalid spring')
        return self.crossings(speed_m_s, threshold_n/stiffness_n_m, duration_s)

    def rebounds(self, launches_s, speed_m_s: float, gravity_m_s2: float,
                 restitution: float, cutoff_m_s: float, duration_s: float):
        """A fresh tooth resets flight. Retain impacts at the end of the window."""
        launches = tuple(launches_s)
        require(0 <= restitution < 1 and 0 < cutoff_m_s <= speed_m_s < np.inf
                and 0 < gravity_m_s2 < np.inf and 0 < duration_s < np.inf
                and all(0 <= t <= duration_s for t in launches)
                and all(a < b for a, b in zip(launches, launches[1:])), 'Invalid pin flight')
        contacts = []
        for launch, next_tooth in zip(launches, launches[1:]+(np.inf,)):
            time, speed = launch, speed_m_s
            while speed >= cutoff_m_s:
                time += 2*speed/gravity_m_s2
                if time >= next_tooth or time > duration_s:
                    break
                require(len(contacts) < 1_000_000, 'Too many pin contacts')
                contacts.append(time)
                speed *= restitution
        return tuple(contacts)


class GrainMotionConfig(Config):
    def get_grain_travel_class(self): return GrainTravel
    def get_scraping_tool_class(self): return ScrapingTool

    def configure(self):
        super().configure()
        self.register(GrainTravel, self.get_grain_travel_class(), singleton=True)
        self.register(ScrapingTool, self.get_scraping_tool_class(), singleton=True)
