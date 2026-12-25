"""Observe key gates, pedal timing, decay and construction edits through playback."""
from dataclasses import replace

import numpy as np

from submediant.bowed_equipment import CelloDefinition
from submediant.bowed_performance import BowedNote, BowTechnique
from submediant.component_model import RATE, InstrumentFamily, identity, require
from submediant.equipment_model import SixStringCedarElectricDefinition
from submediant.instrument_candidate import CandidateFactory, InstrumentCandidate
from submediant.luthier_bridge import BridgeSolver, MechanicalSystem, Soundboard
from submediant.luthier_equipment import FamilyEquipmentConfig
from submediant.luthier_strings import GuitarAssembly
from submediant.performance_model import MusicalPart, Note
from submediant.piano_action import PianoPedal
from submediant.piano_equipment import load_piano_profile
from submediant.struck_string_keyboard import validate_keyboard_notes

from .playback import PlaybackSessions


OBSERVATIONS = {
    'repeat_key': ('admitted',),
    'damper_windows': ('intervals', 'undamped_from'),
    'soft_shift': ('difference', 'peak', 'frames'),
    'loss_resolution': ('fine_error_j', 'base_error_j', 'final_uj', 'initial_error_j', 'fine_steps', 'open'),
    'preview_edit': ('full_count', 'preview_count', 'full_change', 'preview_change',
                     'signal_error', 'edit_error', 'frames'),
}


class KeyboardActions:
    def __init__(self, sessions: PlaybackSessions, candidates: CandidateFactory, solver: BridgeSolver):
        self.sessions, self.candidates, self.solver = sessions, candidates, solver

    def _piano(self, pedals):
        profile = load_piano_profile()
        profile = replace(profile, action=replace(profile.action, sympathy=0.))
        candidate = InstrumentCandidate('grand', profile, identity(profile),
                                        self.candidates.runtime_identity(profile), 'Isolated action')
        return self.candidates.create_audio_component(candidate, piano_pedals=pedals)

    def repeat_key(self, *, first: int, upper: int, release: int, repeat: int):
        notes = (Note('lower', 600, release-600, first, .3, f'key-{first}'),
                 Note('upper', 600, 1200, upper, .3, f'key-{upper}'),
                 Note('repeat', repeat, 240, first, .3, f'key-{first}'))
        try:
            validate_keyboard_notes(notes, 21, 108, 4096)
        except ValueError as exc:
            if str(exc) != 'Overlapping gates on one key':
                raise
            return dict(admitted=False)
        return dict(admitted=True)

    def damper_windows(self, *, pitches: list, releases: list, start: int, frames: int,
                       pedals: list, inspect: list):
        notes = tuple(Note(f'n{i}', start, end-start, pitch, .3, f'key-{pitch}')
                      for i, (pitch, end) in enumerate(zip(pitches, releases, strict=True)))
        keyboard = self._piano(tuple(PianoPedal(*row) for row in pedals))
        windows = keyboard._availability(notes, keyboard._pedal_intervals(frames), frames)
        return dict(intervals=' '.join(f'{pitch}=' + ','.join(f'{a}-{b}' for a, b in windows[pitch])
                                       for pitch in inspect),
                    undamped_from=keyboard.profile.mechanics.undamped_from_pitch)

    def soft_shift(self, *, pitch: int, start: int, duration: int, down: int, up: int):
        note = Note('attack', start, duration, pitch, .3, f'key-{pitch}')

        def render(pedals):
            piano = self._piano(pedals)
            frames = note.end_frame+piano.tail_frames(pitch)
            audio = piano.process((note,), {}, frames).outputs['out']
            require(audio.shape == (frames,) and np.isfinite(audio).all(), 'Incomplete piano output')
            return audio

        control = render(())
        edited = render((PianoPedal(down, 'una-corda', True), PianoPedal(up, 'una-corda', False)))
        return dict(difference=max(abs(control-edited)), peak=min(max(abs(edited)), max(abs(control))),
                    frames=len(edited))

    def loss_resolution(self, *, pitch: int, capture: int, release: int, open_rate: float, pad_rate: float,
                        duration_frames: int, factor: int, initial_mj: float):
        frames = release+duration_frames
        keyboard = self._piano((PianoPedal(capture, 'sostenuto', True),))
        notes = (Note('key', 600, release-600, pitch, .3, f'key-{pitch}'),)
        gates = keyboard._availability(notes, keyboard._pedal_intervals(frames), frames)[pitch]
        opened = any(a <= release and b == frames for a, b in gates)
        require(opened or all(b <= release for a, b in gates), 'Expected constant contact after release')
        rate_per_s = open_rate if opened else open_rate+pad_rate
        # A critically damped coordinate launched on its pure exponential solution.
        # Stretch time by f using f² M, f C and v/f, preserving energy at matched times.
        r = rate_per_s/2
        target = initial_mj/1000 * np.exp(-rate_per_s*np.arange(duration_frames+1)/RATE)

        def decay(f):
            system = MechanicalSystem([[f*f]], [[r*r]], [[2*r*f]], [[1.]])
            step = self.solver.compile(system)
            x = np.sqrt(target[0])/r
            state = np.array([x, -r*x/f])
            result = [system.energy(state)]
            zero = np.zeros(1)
            for i in range(f*duration_frames):
                state = step.advance(state, zero)
                result.append(system.energy(state))
            return np.array(result)

        base, fine = decay(1), decay(factor)
        return dict(open=opened, fine_error_j=max(abs(fine[::factor]-target)), base_error_j=max(abs(base-target)),
                    final_uj=round(fine[-1]*1e6, 2), initial_error_j=abs(fine[0]-target[0]), fine_steps=len(fine)-1)

    def preview_edit(self, *, instrument: str, first: float, second: float, retained: int,
                     duration: int, velocity: float, pitch: int, course: int):
        def render(value, count):
            observed = set()

            class Studio(FamilyEquipmentConfig):
                def get_guitar_assembly(self):
                    if instrument != "cedar":
                        return super().get_guitar_assembly()
                    return GuitarAssembly(board=Soundboard(rib_height_m=value), preview_modes=count)

                def get_bridge_solver_class(self):
                    class Monitor(super().get_bridge_solver_class()):
                        def compile(self, system):
                            observed.add(len(system.mass))
                            return super().compile(system)

                    return Monitor

                def get_bowed_body_factory_class(self):
                    class Monitor(super().get_bowed_body_factory_class()):
                        def create(self, definition):
                            body = super().create(definition)
                            observed.add(len(body.filters))
                            return body

                    return Monitor

            voice = f'string-{course}'
            if instrument == 'cedar':
                device = SixStringCedarElectricDefinition('source', 'Cedar')
                note = Note('pulse', 0, duration, pitch, velocity, voice)
            elif instrument == 'cello':
                device = CelloDefinition('source', 'Cello')
                modes = list(device.profile.modes[:count])
                modes[2] = replace(modes[2], frequency=value)
                device = replace(device, profile=replace(device.profile, modes=tuple(modes)))
                note = BowedNote('pulse', 0, duration, pitch, velocity, 'voice',
                                 bow=BowTechnique(string=voice, pressure=.6))
            else:
                raise ValueError('Unknown construction edit')
            part = MusicalPart('part', InstrumentFamily.STRING, (note,))
            audio = self.sessions.render(Studio, device, part, duration).pcm.astype(float)
            require(len(observed) == 1 and audio.any(), 'Missing or inconsistent preparation')
            return audio, observed.pop()

        def pair(count):
            a, na = render(first, count)
            b, nb = render(second, count)
            require(a.shape == b.shape and na == nb, 'Edit changed support or mode budget')
            return a, b, na

        a, b, n = pair(None)
        c, d, m = pair(retained)
        require(a.shape == c.shape and np.any(a != b), 'Unmatched support or missing full edit')
        norm = np.linalg.norm
        return dict(full_count=n, preview_count=m, full_change=np.count_nonzero(a-b),
                    preview_change=np.count_nonzero(c-d), frames=len(a),
                    signal_error=max(norm(a-c)/norm(a), norm(b-d)/norm(b)),
                    edit_error=norm((b-a)-(d-c))/norm(b-a))
