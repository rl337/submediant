"""Bounded execution options shared by portable and native instrument playback."""
from dataclasses import dataclass

from .component_model import integer


@dataclass(frozen=True)
class CandidatePlaybackOptions:
    max_kernel_frames: int=2400000
    max_events: int=1024
    max_frames: int=24000*94
    max_strike_work: int=64000000
    def __post_init__(self):
        for name,hi in (('max_kernel_frames',2400000),('max_events',4096),('max_frames',24000*244),('max_strike_work',384000000)):
            integer(getattr(self,name),1,hi,name)
