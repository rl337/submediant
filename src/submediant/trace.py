"""Read-only, bounded observations on the audio renderer's sample clock."""
from dataclasses import dataclass, field
import numpy as np

@dataclass(frozen=True)
class NodeTrace:
    occurrence: int
    bundle: str
    asset: str
    node: dict
    start_frame: int
    samples: np.ndarray
    origin_frame: int
    scope: tuple
    bus: str

    @property
    def source_offset_frames(self):
        return self.start_frame - self.origin_frame

@dataclass
class RenderTrace:
    """Capture a frame interval, optionally focused on one (bundle, asset_id).

    Args:
        start_frame: Inclusive sample offset on the 24 kHz output clock.
        stop_frame: Exclusive sample offset, or None for the full output end.
        focus: Optional ``(bundle, asset_id)`` limiting node observations.
        sample_budget: Maximum total copied samples across nodes and buses.

    Node samples are before outer trim/gain (but captured only when routed
    into that occurrence). The populated ``signals`` dictionary contains
    read-only int32 music, drums, room, and output bus slices. ``nodes`` and
    ``events`` describe observed placements. This captures observations only;
    replay still renders and verifies the complete performance. Reusing a
    trace clears its prior observations. Invalid bounds or an exceeded budget
    raise ValueError.
    """
    start_frame: int = 0
    stop_frame: int | None = None
    focus: tuple[str, str] | None = None
    sample_budget: int = 20_000_000
    signals: dict = field(default_factory=dict, init=False)
    nodes: list = field(default_factory=list, init=False)
    events: list = field(default_factory=list, init=False)
    _sample_count: int = field(default=0, init=False)

    def begin(self, frames):
        stop = frames if self.stop_frame is None else self.stop_frame
        if type(self.start_frame) is not int or type(stop) is not int or not 0 <= self.start_frame < stop <= frames:
            raise ValueError("Trace interval outside sequence")
        if type(self.sample_budget) is not int or self.sample_budget < 1:
            raise ValueError("Expected positive trace sample budget")
        if self.focus is not None and (not isinstance(self.focus, tuple) or len(self.focus)!=2
                                      or any(not isinstance(key,str) or not key for key in self.focus)):
            raise ValueError("Expected trace focus as (bundle, asset_id)")
        self.stop_frame = stop
        self.signals.clear()
        self.nodes.clear()
        self.events.clear()
        self._sample_count = 0

    def overlaps(self, left, right):
        return max(left,self.start_frame) < min(right,self.stop_frame)

    def takes(self, bundle, asset):
        return self.focus is None or self.focus == (bundle, asset)

    def _copy(self, samples):
        self._sample_count += len(samples)
        if self._sample_count > self.sample_budget:
            raise ValueError("Trace budget exceeded; use a shorter interval or focus on one asset")
        result = np.array(samples, dtype=np.int32, copy=True)
        result.setflags(write=False)
        return result

    def capture(self, occurrence, bundle, asset, node, samples, origin, left, right, scope, bus):
        lo = max(self.start_frame,left,origin)
        hi = min(self.stop_frame,right,origin+len(samples))
        if lo < hi:
            self.nodes.append(NodeTrace(occurrence,bundle,asset,node,lo,
                                        self._copy(samples[lo-origin:hi-origin]),origin,scope,bus))

    def final_busses(self, **values):
        self.signals.update({name:self._copy(pcm[self.start_frame:self.stop_frame])
                             for name,pcm in values.items()})
