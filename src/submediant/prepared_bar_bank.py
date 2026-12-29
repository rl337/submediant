"""Event lifecycle for banks of finite, prepared bar responses."""
from abc import ABC, abstractmethod

from .audio_component import AudioComponent
from .component_model import require


class PreparedBarBank(AudioComponent, ABC):
    instrument_name: str

    def __init__(self, definition, provider):
        self.definition = definition
        self.provider = provider

    def validate_events(self, notes):
        self.provider.plan(self.definition, notes)

    @abstractmethod
    def _ring_frames(self, pitch):
        """Return the complete response length for this instrument setup."""

    @abstractmethod
    def _prepare(self, plan):
        """Materialize this session's kernels from the provider's plan."""

    def block_state(self, notes, frames):
        plan = self.provider.plan(self.definition, notes)
        ordered = tuple(sorted(notes, key=lambda n: (n.start_frame, n.pitch, n.id)))
        require(all(n.start_frame + self._ring_frames(n.pitch) <= frames for n in ordered),
                f'{self.instrument_name} output would truncate a natural ring')
        return dict(notes=ordered, kernels=self._prepare(plan))
