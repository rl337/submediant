"""Bounded execution options shared by portable and native instrument playback."""
from dataclasses import dataclass

from .component_model import integer


@dataclass(frozen=True)
class CandidatePlaybackOptions:
    """Bounded candidate playback preparation and strike work.

    These immutable limits belong to candidate playback, independently of fitting.
    Frames use the 24 kHz production clock; event, kernel and strike-work limits
    are validated before preparation. Native piano execution may inject its own
    explicitly qualified options without raising the generic defaults.
    """
    max_kernel_frames: int=2400000
    max_events: int=1024
    max_frames: int=24000*94
    max_strike_work: int=64000000
    def __post_init__(self):
        for name,hi in (('max_kernel_frames',2400000),('max_events',4096),('max_frames',24000*244),('max_strike_work',384000000)):
            integer(getattr(self,name),1,hi,name)
