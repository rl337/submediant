"""Compare key motion and changing contact with independent analytical limits."""
from itertools import product
from math import exp

import numpy as np

from submediant.component_model import RATE, identity, require
from submediant.damper_motion import DamperEnergy, EnergyBalance, KeyMotion, PedalStroke, PedalTravel
from submediant.instrument_candidate import CandidateFactory, InstrumentCandidate
from submediant.performance_model import Note
from submediant.piano_action import PianoPedal
from submediant.piano_equipment import load_piano_profile
from submediant.struck_string_keyboard import validate_keyboard_notes


OBSERVATIONS = {
    'check_substitution': ('hand_cases', 'hand_errors', 'false_accepts', 'speed_error'),
    'move_pedals': ('pedal_cases', 'timing_errors', 'gate_errors', 'coarse_key_pj', 'coarse_board_pj',
                    'coarse_work_pj', 'coarse_misses', 'work_misses', 'key_gain_j', 'board_gain_j',
                    'key_error_j', 'board_error_j', 'work_error_j', 'min_gain', 'treble_work_j',
                    'fine_key_pj', 'fine_board_pj', 'fine_work_pj'),
}


class DamperActions:
    def __init__(self, hand: KeyMotion, travel: PedalTravel, energy: DamperEnergy,
                 candidates: CandidateFactory):
        self.hand, self.travel, self.energy, self.candidates = hand, travel, energy, candidates

    def check_substitution(self, *, transfers: list, gaps: list):
        cases = errors = admitted = 0
        speeds = []
        for pressed, steps, transfer, gap in product((False, True), (8, 9), transfers, gaps):
            high = 74 if steps == 8 else 76
            notes = (Note('lower', 0, 1200, 60, .5, 'key-60'),
                     Note('upper', 0, 1200, high, .5, f'key-{high}'),
                     Note('repeat', 1200+gap, 600, 60, .5, 'key-60'))
            validate_keyboard_notes(notes, 21, 108, 4096)
            result = self.hand.check(release=1200, replacement=transfer, departure=1120,
                                     repeat=1200+gap, separation_mm=steps*23.5, span_mm=190.,
                                     speed_m_s=.4, acceleration_m_s2=10. if pressed else None,
                                     return_mm_s=200., reset_mm=3., bottom_mm=10.,
                                     escape_mm=8., hammer_ratio=5.)
            expected = (1080 if pressed else 600, 1560, steps == 8, transfer <= 1120, gap >= 360)
            errors += (result.bottom, result.reset, result.span_ok,
                       result.continuous, result.repeat) != expected
            speeds.append(abs(result.hammer_m_s-2.))
            admitted += not all(expected[2:])
            cases += 1
        return dict(hand_cases=cases, hand_errors=errors, false_accepts=admitted,
                    speed_error=np.max(speeds))

    def move_pedals(self, *, offsets: list, travel_frames: list, depths: list, soft_returns: list,
                    substeps: int):
        profile = load_piano_profile()
        require(profile.mechanics.undamped_from_pitch == 91, 'Changed C5 undamped boundary')
        candidate = InstrumentCandidate('grand', profile, identity(profile),
                                        self.candidates.runtime_identity(profile), 'C5 action')
        notes = tuple(Note(f'n{i}', 600, end-600, pitch, .5, f'key-{pitch}')
                      for i, (pitch, end) in enumerate(((60, 1200), (61, 1201), (96, 1202))))

        def observe(strokes, moving):
            events = []
            for name, stroke in zip(('una-corda', 'sostenuto', 'sustain'), strokes, strict=True):
                window = self.travel.crossings(stroke) if moving else (stroke.start, stroke.release)
                if window:
                    events.extend((PianoPedal(window[0], name, True), PianoPedal(window[1], name, False)))
            action = self.candidates.create_audio_component(candidate, piano_pedals=tuple(events))
            controls = action._pedal_intervals(2400)
            opened = action._availability(notes, controls, 2400)
            captured = tuple(n.pitch for n in notes[:2] if
                             any(n.start_frame < a <= n.end_frame for a, _ in controls['sostenuto']))
            soft = any(a <= 600 < b for a, b in controls['una-corda'])
            conflict = moving and self.travel.conflict(strokes[0], strokes[1])
            labels = (captured, controls['sustain'], soft, conflict)
            return labels, tuple(tuple(opened[n.pitch]) for n in notes), controls

        coarse, fine, binary, treble = [], [], [], []
        timing = mismatches = 0
        for offset, length, depth, release in product(offsets, travel_frames, depths, soft_returns):
            strokes = (PedalStroke(540+offset, release, 120, 1.),
                       PedalStroke(1140+offset, 1920, 120, 1.),
                       PedalStroke(1440, 1920, length, depth))
            labels, windows = _target(offset, length, depth, release)
            target = _exact(windows)
            old, gates, _ = observe(strokes, False)
            actual, opened, controls = observe(strokes, True)
            # A wrong return may leave the soft-at-strike label and note masks unchanged.
            timing += controls['una-corda'] != [(600+offset, release+60)]
            timing += controls['sostenuto'] != [(1200+offset, 1980)]
            mismatches += sum(x != y for x, y in zip(old, labels, strict=True))
            timing += sum(x != y for x, y in zip(actual, labels, strict=True))
            timing += _masks(opened) != _masks(windows)
            binary.append(_errors(_exact(gates), target))
            # Freeze the native contact windows before changing numerical resolution.
            for count, group in ((1, coarse), (substeps, fine)):
                r = self.energy.advance(opened, 1200, 2400, substeps=count, keys_j=(.001,)*3,
                                        board_j=.0001, transfer_per_s=4., pad_per_s=80., board_per_s=12.)
                group.append(_errors(r, target))
                treble.append(abs(r.pad_work_j[-1]))
        original = np.max(coarse, axis=0)
        refined = np.max(fine, axis=0)
        gains = np.sum(np.subtract(binary, coarse), axis=0)
        return dict(pedal_cases=len(coarse), timing_errors=timing, gate_errors=mismatches,
                    coarse_key_pj=round(float(original[0])*1e12, 2),
                    coarse_board_pj=round(float(original[1])*1e12, 2),
                    coarse_work_pj=round(float(original[2])*1e12, 2),
                    coarse_misses=int(np.count_nonzero(np.max(coarse, axis=1) > 1e-10)),
                    work_misses=int(np.count_nonzero(np.array(coarse)[:, 2] > 1e-10)),
                    key_gain_j=gains[0], board_gain_j=gains[1],
                    key_error_j=refined[0], board_error_j=refined[1], work_error_j=refined[2],
                    fine_key_pj=round(float(refined[0])*1e12, 2),
                    fine_board_pj=round(float(refined[1])*1e12, 2),
                    fine_work_pj=round(float(refined[2])*1e12, 2),
                    min_gain=np.min(original/np.maximum(refined, np.finfo(float).tiny)),
                    treble_work_j=max(treble))


def _target(offset, length, depth, release):
    capture = 1200+offset
    held = tuple(k for k, end in ((60, 1200), (61, 1201)) if capture <= end)
    sustain = [] if depth < .5 else [(1440+length//2, 1920+round((depth-.5)*length))]
    windows = [[(600, 1980 if k in held else end), *sustain]
               for k, end in ((60, 1200), (61, 1201))]
    windows.append([(0, 2400)])
    return (held, sustain, offset <= 0, release+120 > capture-60), windows


def _masks(windows):
    mask = np.zeros((len(windows), 2400), dtype=bool)
    for row, spans in zip(mask, windows, strict=True):
        for a, b in spans:
            row[a:b] = True
    return mask.tobytes()


def _exact(windows):
    """Exponential loss and analytical convolution into the board at the final time."""
    keys, work = [], []
    board = .0001*exp(-12*1200/RATE)
    for opened in windows:
        key, lost = .001, 0.
        cuts = sorted({1200, 2400} | {t for pair in opened for t in pair if 1200 < t < 2400})
        for start, stop in zip(cuts, cuts[1:]):
            pad = 0 if any(a <= start < b for a, b in opened) else 80
            rate = 4+pad
            t = (stop-start)/RATE
            decay = exp(-rate*t)
            transfer = 4*key*(decay-exp(-12*t))/(12-rate)
            board += transfer*exp(-12*(2400-stop)/RATE)
            lost += key*(1-decay)*pad/rate
            key *= decay
        keys.append(key)
        work.append(lost)
    return EnergyBalance(tuple(keys), board, tuple(work))


def _errors(row, target):
    result = (sum(abs(x-y) for x, y in zip(row.keys_j, target.keys_j, strict=True)),
              abs(row.board_j-target.board_j),
              sum(abs(x-y) for x, y in zip(row.pad_work_j, target.pad_work_j, strict=True)))
    require(np.isfinite(result).all(), 'Missing damper measurement')
    return result
