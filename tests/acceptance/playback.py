"""Compare studio output and the preparation settings exercised during rendering."""
from dataclasses import dataclass

import numpy as np

from submediant.equipment_model import Connection, Endpoint, EquipmentStudioDefinition, MixerDefinition
from submediant.equipment_studio import EquipmentStudio, EquipmentStudioConfig
from submediant.luthier_compact_playback import CompactBarsConfig, ShortPlateConfig
from submediant.percussion_events import CymbalStrike, DrumStrike
from submediant.percussion_models import AcousticControls, KickDefinition, RideDefinition, RockDrumKitDefinition
from submediant.performance_model import MusicalPart, MusicalSong, Note, PartAssignment, PerformanceBinding
from submediant.xylophone_equipment import XylophoneDefinition


OBSERVATIONS = {
    "compare_plate": ("baseline_block_frames", "candidate_block_frames", "ride_contributes",
                      "distinct_renders", "nonzero", "same_pcm"),
    "compare_bars": ("baseline_kernel_bits", "candidate_kernel_bits",
                     "distinct_renders", "nonzero", "same_pcm"),
}


@dataclass(frozen=True)
class Playback:
    budget: int | None
    render_id: str
    pcm: np.ndarray


class PlaybackSessions:
    """Open fresh studio sessions with passive observers on the selected providers."""

    def render(self, config: type[EquipmentStudioConfig], instrument, part: MusicalPart,
               frames: int) -> Playback:
        observed = set()

        session = self.plan(config, instrument, part, frames, observed)
        with session.render() as result:
            if len(observed) > 1:
                raise AssertionError(f"Expected one effective preparation setting, saw {observed}")
            return Playback(next(iter(observed), None), result.render_id, result.pcm.copy())

    def plan(self, config, instrument, part, frames, observed):
        class ObservedStudio(config):
            def get_acoustic_preparation_class(self):
                class Preparation(super().get_acoustic_preparation_class()):
                    def render_dense_plate(self, profile, seed, velocity, brightness, chunk):
                        observed.add(chunk)
                        return super().render_dense_plate(profile, seed, velocity, brightness, chunk)

                return Preparation

            def get_xylophone_kernel_provider_class(self):
                class Provider(super().get_xylophone_kernel_provider_class()):
                    def prepare(self, hits):
                        kernels = super().prepare(hits)
                        observed.update(kernel.itemsize * 8 for kernel in kernels.values())
                        return kernels

                return Provider

        cable = Connection(Endpoint(instrument.id, "out"), Endpoint("mix", "in"))
        devices = (instrument, MixerDefinition("mix", "Master"))
        studio = EquipmentStudioDefinition("preview", devices, (cable,), Endpoint("mix", "out"))
        binding = PerformanceBinding((PartAssignment(part.id, instrument.id),))
        song = MusicalSong("Preparation comparison", frames, (part,))
        return EquipmentStudio(studio, ObservedStudio).session(song, binding)


class PlaybackActions:
    def __init__(self, sessions: PlaybackSessions):
        self.sessions = sessions

    def _compare(self, config, instrument, part, frames, unit, control=None):
        baseline = self.sessions.render(EquipmentStudioConfig, instrument, part, frames)
        candidate = self.sessions.render(config, instrument, part, frames)
        if baseline.budget is None or candidate.budget is None:
            raise AssertionError("Missing preparation observation")
        observations = {
            f"baseline_{unit}": baseline.budget,
            f"candidate_{unit}": candidate.budget,
            "distinct_renders": baseline.render_id != candidate.render_id,
            "nonzero": bool(baseline.pcm.any() and candidate.pcm.any()),
            "same_pcm": np.array_equal(baseline.pcm, candidate.pcm),
        }

        if control is not None:
            reference = self.sessions.render(EquipmentStudioConfig, instrument, control, frames)
            # Tail lengths can differ. Require changed samples in the shared span.
            def changed(pcm):
                n = min(len(pcm), len(reference.pcm))
                return not np.array_equal(pcm[:n], reference.pcm[:n])
            observations["ride_contributes"] = changed(baseline.pcm) and changed(candidate.pcm)
        return observations

    def compare_plate(self, velocity: float, damping: float, short_blocks: bool,
                      ride_frame: int, frames: int):
        pieces = (KickDefinition("kick", "Kick"),
                  RideDefinition("ride", "Ride", controls=AcousticControls(damping=damping)))
        kit = RockDrumKitDefinition("kit", "Kit", piece_definitions=pieces)
        events = (DrumStrike("first", 0, "kick", velocity),
                  CymbalStrike("second", ride_frame, "ride", velocity))
        part = MusicalPart("drums", kit.family, (), events)
        config = ShortPlateConfig if short_blocks else EquipmentStudioConfig
        kick_only = MusicalPart("drums", kit.family, (), events[:1])
        return self._compare(config, kit, part, frames, "block_frames", kick_only)

    def compare_bars(self, pitch: int, velocity: float, mallet: str, frames: int):
        bars = XylophoneDefinition("bars", "Xylophone", mallet=mallet)
        note = Note("pulse", 0, frames, pitch, velocity, f"bar-{pitch}")
        part = MusicalPart("melody", bars.family, (note,))
        return self._compare(CompactBarsConfig, bars, part, frames, "kernel_bits")
