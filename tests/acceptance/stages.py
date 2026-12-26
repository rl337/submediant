"""Measure nested piano stages without charging contact time to the wires."""
from collections import Counter
from time import perf_counter_ns

from submediant.piano_equipment import PianoAudio

from .fidelity import StudioBench
from .playback import PlaybackSessions


class StageSessions(PlaybackSessions):
    def __init__(self):
        self.elapsed = Counter()

    def plan(self, config, instrument, part, frames, observed):
        elapsed = self.elapsed

        def timed(stage, method):
            def measure(audio, *args, **kwargs):
                start = perf_counter_ns()
                result = method(audio, *args, **kwargs)
                elapsed[stage] += perf_counter_ns() - start
                return result
            return measure

        class Measured(PianoAudio):
            _wire_bridge = timed('wire', PianoAudio._wire_bridge)
            _contact_force = timed('hammer', PianoAudio._contact_force)
            _receiver = timed('sympathy', PianoAudio._receiver)
            _routes = timed('sympathy', PianoAudio._routes)
            _board_kernel = timed('radiation', PianoAudio._board_kernel)
            _radiate = timed('radiation', PianoAudio._radiate)

        class Instrumented(config):
            def get_piano_factory_class(self):
                class Factory(super().get_piano_factory_class()):
                    def create(self, definition):
                        observed.add(definition.profile.partials)
                        return Measured(definition, self.options)
                return Factory

        return super().plan(Instrumented, instrument, part, frames, observed)


class StageBench(StudioBench):
    def __init__(self, sessions: StageSessions):
        super().__init__(sessions)

    def piano(self, pitch):
        self.sessions.elapsed.clear()
        row, timing = self.capture('piano', pitch, .45, .009, 18, False)
        stages = self.sessions.elapsed.copy()
        stages['wire'] -= stages['hammer']
        return row, timing, dict(stages)
