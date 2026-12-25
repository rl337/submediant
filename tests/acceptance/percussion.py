"""Compare authored performances using named outputs of the calibrated rock kit."""
from dataclasses import replace

import numpy as np

from submediant.component_model import InstrumentFamily, require
from submediant.percussion_events import decode_event
from submediant.percussion_factory import PercussionKitFactory
from submediant.percussion_models import RockDrumKitDefinition
from submediant.performance_model import MusicalPart


OBSERVATIONS = {
    'compare_kit': ('first_peak', 'second_peak', 'difference', 'prefix_difference',
                    'other_difference', 'other_peak', 'start_difference', 'release_error',
                    'release_peak'),
}


class PercussionActions:
    def __init__(self, kits: PercussionKitFactory):
        self.kits = kits

    def compare_kit(self, *, first: list[dict], second: list[dict], piece: str, other: str,
                    start: int, stop: int, unchanged_until: int, second_wire_gain: float = 1,
                    released: str = ''):
        """Measure windowed peak differences and verify isolation on a second channel."""
        require(0 <= unchanged_until <= start < stop, 'Invalid observation interval')
        require(piece != other, 'Expected two distinct kit pieces')
        base = RockDrumKitDefinition('rock', 'Rock')
        hat = next(p for p in base.pieces if p.id == 'hi-hat')
        pieces = (*base.pieces, replace(hat, id='spare', label='Spare hat'))

        def render(rows, gain):
            configured = tuple(
                replace(p, controls=replace(p.controls, wire_gain=gain)) if p.id == 'snare' else p
                for p in pieces)
            kit = replace(base, piece_definitions=configured)
            part = MusicalPart('kit', InstrumentFamily.PERCUSSION, (),
                               events=tuple(map(decode_event, rows)))
            kit.validate_events(part.events)
            require(all(e.frame < stop for e in part.events), 'Event outside capture')
            outputs = self.kits.create(kit).process(part.events, {}, stop).outputs
            for name in (piece, other):
                signal = outputs[name]
                require(signal.shape == (stop,) and np.isfinite(signal).all(),
                        f'Invalid kit capture for {name}')
            return outputs

        a, b = render(first, 1), render(second, second_wire_gain)
        delta = a[piece] - b[piece]

        def peak(values):
            return float(np.max(np.abs(values), initial=0))

        result = dict(first_peak=peak(a[piece][start:]), second_peak=peak(b[piece][start:]),
                      difference=peak(delta[start:]), prefix_difference=peak(delta[:unchanged_until]),
                      start_difference=abs(float(delta[start])),
                      other_difference=peak(a[other] - b[other]), other_peak=peak(a[other]))
        if released:
            require(released in ('first', 'second') and start - unchanged_until >= 3,
                    'Expected a released take and a complete fade interval')
            damped, open_take = (a, b) if released == 'first' else (b, a)
            window = slice(unchanged_until, start)
            actual = damped[piece][window]
            # Descending half of an independent, symmetric Hann window.
            envelope = np.hanning(2 * len(actual) - 1)[len(actual) - 1:]
            result.update(release_error=peak(actual - open_take[piece][window] * envelope),
                          release_peak=peak(actual[1:-1]))
        return result
