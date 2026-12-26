"""Replayable mechanical drives and a stateful, independently muted delay line."""
from dataclasses import asdict, dataclass
import json
from math import floor

import numpy as np

from .component_model import identity, integer, number, require
from .luthier_fault import SmoothSwitch, SwitchConfig


@dataclass(frozen=True)
class Attachment:
    donor: str
    receiver: str
    material: str
    force_n: tuple[float, ...]
    rate_hz: int

    def __post_init__(self):
        require(self.donor != self.receiver and all(isinstance(x, str) and x.strip()
                for x in (self.donor, self.receiver, self.material)), 'Invalid directed attachment')
        integer(self.rate_hz, 1, 768000, 'drive rate')
        require(type(self.force_n) is tuple and len(self.force_n) > 0 and
                all(type(v) in (int, float) and np.isfinite(v) for v in self.force_n),
                'Expected finite force history')

    @property
    def digest(self):
        return identity(self)

    def encode(self):
        return json.dumps(asdict(self), allow_nan=False)

    @classmethod
    def decode(cls, text):
        data = json.loads(text)
        require(type(data) is dict and type(data.get('force_n')) is list, 'Invalid contact record')
        data['force_n'] = tuple(data['force_n'])
        return cls(**data)

    def loads(self):
        force = np.asarray(self.force_n, dtype=float)
        return {self.donor: -force, self.receiver: force}


class DrivenResponse:
    """Crossfade two causal stationary responses to the same prescribed load."""
    def __init__(self, switch: SmoothSwitch):
        self.switch = switch

    def transition(self, drive, before, after, start, span):
        drive, before, after = (np.asarray(x, dtype=float) for x in (drive, before, after))
        require(before.ndim == drive.ndim == 1 and before.shape == after.shape
                and all(x.size and np.isfinite(x).all() for x in (drive, before, after)),
                'Invalid force or response')
        integer(start, 0, len(before)-1, 'transition start')
        integer(span, 1, len(before)-start, 'transition duration')
        weights = self.switch.weights(np.arange(len(before)), start, span)
        a, b = (np.convolve(drive, x)[:len(before)] for x in (before, after))
        return a + weights*(b-a)


class ResonantDelay:
    """One voice. Assignment clears history even for the previous pitch."""
    def __init__(self, capacity, delay, feedback):
        integer(capacity, 2, 1_000_000, 'delay capacity')
        number(feedback, -.999999, .999999, 'feedback')
        self.samples = np.zeros(capacity)
        self.feedback = feedback
        self.assign(delay)

    def assign(self, delay):
        number(delay, 1, len(self.samples), 'delay')
        self.samples.fill(0.)
        self.cursor = 0
        self.delay = self.target = float(delay)
        self.remaining = 0

    def bend(self, target, ticks):
        number(target, 1, len(self.samples), 'target delay')
        integer(ticks, 1, 1_000_000, 'bend length')
        self.target, self.remaining = target, ticks

    def tick(self, drive, *, muted=False):
        number(drive, -1e12, 1e12, 'drive')
        if self.remaining:
            self.delay += (self.target-self.delay)/self.remaining
            self.remaining -= 1
        index = self.cursor-self.delay
        left = floor(index)
        frac = index-left
        n = len(self.samples)
        out = (1-frac)*self.samples[left % n] + frac*self.samples[(left+1) % n]
        self.samples[self.cursor] = drive+self.feedback*out
        self.cursor = (self.cursor+1) % n
        return 0. if muted else out


class DelayFactory:
    def create(self, capacity, delay, feedback):
        return ResonantDelay(capacity, delay, feedback)


class ContactHistoryConfig(SwitchConfig):
    def get_delay_factory_class(self): return DelayFactory
    def get_driven_response_class(self): return DrivenResponse

    def configure(self):
        super().configure()
        self.register(DrivenResponse, self.get_driven_response_class(), singleton=True)
        self.register(DelayFactory, self.get_delay_factory_class(), singleton=True)
