"""Route a mono source to one pedal chain at a time on the performance clock."""
from bisect import bisect_right
from dataclasses import dataclass, field
from typing import ClassVar

import numpy as np

from .audio_component import AudioComponent, BlockOptions, DeviceAudio
from .component_model import (
    ComponentDefinition, ComponentPanel, MAX_FRAMES, RATE, audio_in, audio_out, identifier, integer, record, require,
    text, typed_tuple,
)
from .equipment_model import EquipmentDefinition
from .equipment_parameters import MIX_GAIN
from .ranged_values import RangedNumber
from .skin_model import MIXER, resolve_skin


@dataclass(frozen=True)
class SplitterOutput:
    """Named mono output with a linear gain from 0 to 2."""

    id: str
    label: str
    level: RangedNumber = 1

    def __post_init__(self):
        identifier(self.id)
        text(self.label)
        object.__setattr__(self, 'level', MIX_GAIN.from_dsp(self.level))


@dataclass(frozen=True)
class SplitterCue:
    """Select one output at an absolute frame on the 24 kHz score clock."""

    start_frame: int
    output: str

    def __post_init__(self):
        integer(self.start_frame, 0, MAX_FRAMES - 1, 'splitter cue frame')
        identifier(self.output)


@dataclass(frozen=True)
class CombinationSplitterDefinition(EquipmentDefinition):
    """An exclusive switch with calibrated output levels and sample-clock cues.

    Define between two and eight outputs and select a route at frame zero.
    A switch fades the outgoing route before the cue and the new route after
    it. All other routes emit zero. Effect returns can continue to ring
    downstream after the splitter switches.

    >>> from submediant.combination_splitter import (
    ...     CombinationSplitter, CombinationSplitterDefinition, SplitterCue, SplitterOutput,
    ... )
    >>> dry = SplitterOutput("dry", "Dry")
    >>> echo = SplitterOutput("echo", "Echo", 0.5)
    >>> switch = CombinationSplitterDefinition(
    ...     "selector", "Pedal selector", outputs=(dry, echo),
    ...     cues=(SplitterCue(0, "dry"), SplitterCue(6, "echo")), fade_frames=2,
    ... )
    >>> runtime = CombinationSplitter(switch)
    >>> runtime.level_at(5), runtime.level_at(6), runtime.level_at(8)
    (('dry', 0.5), ('echo', 0.0), ('echo', 0.5))
    """

    outputs: tuple[SplitterOutput, ...] = field(kw_only=True)
    cues: tuple[SplitterCue, ...] = field(kw_only=True)
    fade_frames: int = field(default=120, kw_only=True)
    KIND: ClassVar[str] = 'combination-splitter'
    FAMILY_SKIN: ClassVar = MIXER

    def __post_init__(self):
        super().__post_init__()
        typed_tuple(self, 'outputs', SplitterOutput)
        typed_tuple(self, 'cues', SplitterCue)
        identifiers = {output.id for output in self.outputs}
        require(2 <= len(self.outputs) <= 8 and len(identifiers) == len(self.outputs)
                and 'in' not in identifiers, 'Invalid splitter outputs')
        integer(self.fade_frames, 0, RATE // 4, 'splitter fade frames')
        require(1 <= len(self.cues) <= 1024 and self.cues[0].start_frame == 0
                and all(cue.output in identifiers for cue in self.cues),
                'Splitter cues must start at frame zero and select declared outputs')
        for previous, current in zip(self.cues, self.cues[1:]):
            require(current.start_frame - previous.start_frame >= max(1, 2 * self.fade_frames)
                    and current.output != previous.output, 'Invalid adjacent splitter cues')

    @property
    def component(self):
        return self.project_component(ComponentDefinition(
            self.id, self.label, (audio_in(), *(audio_out(output.id) for output in self.outputs)),
            panel=ComponentPanel(self.label, ()),
        ))


def decode_combination_splitter(data):
    record(data, ('id', 'label', 'kind', 'outputs', 'cues'), ('skin', 'modelVersion', 'fadeFrames'))
    require(isinstance(data['outputs'], list) and 2 <= len(data['outputs']) <= 8, 'Invalid splitter outputs')
    require(isinstance(data['cues'], list) and 1 <= len(data['cues']) <= 1024, 'Invalid splitter cues')
    outputs = []
    for output in data['outputs']:
        record(output, ('id', 'label'), ('level',))
        outputs.append(SplitterOutput(output['id'], output['label'], output.get('level', 1)))
    cues = []
    for cue in data['cues']:
        record(cue, ('startFrame', 'output'))
        cues.append(SplitterCue(cue['startFrame'], cue['output']))
    return CombinationSplitterDefinition(
        data['id'], data['label'], data.get('modelVersion', '1'),
        skin=resolve_skin(data['skin']) if 'skin' in data else None,
        outputs=tuple(outputs), cues=tuple(cues), fade_frames=data.get('fadeFrames', 120),
    )


class CombinationSplitter(AudioComponent):
    """Process a mono signal using the authored selection and output gains."""

    def __init__(self, definition: CombinationSplitterDefinition):
        self.definition = definition
        self.starts = tuple(cue.start_frame for cue in definition.cues)
        self.levels = {output.id: output.level.as_dsp_float() for output in definition.outputs}

    def sections(self, start, stop):
        index = bisect_right(self.starts, start) - 1
        for i in range(index, len(self.starts)):
            begin = self.starts[i]
            if begin >= stop:
                break
            end = self.starts[i + 1] if i + 1 < len(self.starts) else None
            yield begin, end, self.definition.cues[i].output

    def gain(self, frames, begin, end, output):
        fade = self.definition.fade_frames
        if not fade:
            return self.levels[output]
        opening = np.minimum(1., (frames - begin) / fade) if begin else 1.
        closing = np.minimum(1., (end - frames) / fade) if end is not None else 1.
        return self.levels[output] * np.minimum(opening, closing)

    def level_at(self, frame):
        """Return the selected output and effective gain at a nonnegative sample frame."""
        require(type(frame) is int and frame >= 0, 'Invalid splitter sample frame')
        begin, end, output = next(self.sections(frame, frame + 1))
        return output, float(self.gain(frame, begin, end, output))

    def process(self, notes, inputs, frames):
        outputs = {name: np.empty(frames) for name in self.levels}
        start = 0
        for block in self.audio_blocks(notes, inputs, frames, BlockOptions()):
            stop = start + len(next(iter(block.outputs.values())))
            for name, values in block.outputs.items():
                outputs[name][start:stop] = values
            start = stop
        return DeviceAudio(outputs, {})

    def process_block(self, notes, inputs, block, state):
        dry = inputs['in'].current()
        outputs = {name: np.zeros(block.frames) for name in self.levels}
        for begin, end, output in self.sections(block.start, block.end):
            start = max(begin, block.start)
            stop = min(end, block.end) if end is not None else block.end
            span = slice(start - block.start, stop - block.start)
            outputs[output][span] = dry[span] * self.gain(np.arange(start, stop), begin, end, output)
        return DeviceAudio(outputs, {})


class CombinationSplitterFactory:
    implementation_id = 'submediant.combination-splitter-v1'

    def create(self, definition: CombinationSplitterDefinition) -> CombinationSplitter:
        return CombinationSplitter(definition)
