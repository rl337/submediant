"""Dry native voices for isolated one-second reference comparisons at 24 kHz."""

import numpy as np
from scipy.signal import resample_poly

from .bowed_dsp import BowedInstrumentFactory
from .bowed_equipment import CelloDefinition
from .bowed_performance import BowedNote, BowedPerformer, BowTechnique
from .component_model import RATE, integer, number
from .guitar_candidate import GuitarCandidateFactory, GuitarPhysicsModel
from .performance_model import Note
from .phrase_directions import BeatClock
from .piano_equipment import PianoDefinition, PianoFactory


class GrooveProbe:
    """Seeded dust impacts on a compliant stylus. No upstream samples."""
    def render(self, rpm: float, seed: int = 17):
        number(rpm, 25, 90, 'Groove speed in rpm')
        rng = np.random.default_rng(seed)
        rate = RATE*8
        speed = 2*np.pi*.14*rpm/60
        surface = np.zeros(rate)
        for center in rng.integers(rate, size=rng.poisson(40*speed)):
            height = rng.uniform(1,12)*1e-6
            width = max(2, int(height*rate/speed))
            span = np.arange(max(0,center-width), min(rate,center+width+1))
            surface[span] += height*np.maximum(0,1-((span-center)/width)**2)
        mass, stiffness, loss = 1e-6, 4000., .04
        load, contact = .0196, 1e7
        rest = (load/contact)**(2/3)
        x = v = 0.
        velocity = np.empty(rate)
        for i,z in enumerate(surface):
            force = contact*max(rest+z-x,0.)**1.5-load
            v += (force-stiffness*x-loss*v)/(mass*rate)
            x += v/rate
            velocity[i] = v
        return resample_poly(velocity,1,8)


class ReferenceVoices:
    def __init__(self, piano: PianoFactory, guitar: GuitarCandidateFactory, bow: BowedPerformer,
                 cello: BowedInstrumentFactory, groove: GrooveProbe):
        self.piano, self.guitar, self.bow = piano, guitar, bow
        self.cello, self.groove = cello, groove

    def strike(self, pitch: int, velocity: float):
        definition = PianoDefinition('piano', 'Piano')
        action = self.piano.create(definition)
        note = Note('strike', 0, RATE, pitch, velocity, f'key-{pitch}')
        return action.process((note,), {}, RATE + definition.tail_frames).outputs['out'][:RATE]

    def pluck(self, pitch: int, velocity: float, string: int, fraction: float = .2):
        integer(string, 1, 6, 'Guitar course')
        model = GuitarPhysicsModel(pluck_fraction=fraction)
        note = Note('pluck', 0, RATE, pitch, velocity, f'string-{string}')
        frames = RATE + model.release_frames + 127
        return self.guitar.create(model).process((note,), {}, frames).outputs['out'][:RATE]

    def stroke(self, pitch: int, velocity: float, string: int, pressure: float = .48):
        integer(string, 1, 4, 'Cello string')
        definition = CelloDefinition('c', 'Cello')
        stroke = BowedNote('bow', 0, RATE, pitch, velocity, 'part',
                           bow=BowTechnique(string=f'string-{string}', pressure=pressure))
        notes = self.bow.resolve(definition, (stroke,), (), BeatClock(120))
        return self.cello.create(definition).process(
            notes, {}, RATE + definition.tail_frames).outputs['out'][:RATE]

    def surface(self, rpm: float, seed: int = 17):
        return self.groove.render(rpm, seed)
