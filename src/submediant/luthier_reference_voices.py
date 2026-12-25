"""Native R01 development voices with independent controls for REF14."""
from dataclasses import dataclass

import numpy as np
from scipy.signal import resample_poly

from .bowed_dsp import BowedInstrumentFactory
from .bowed_equipment import CelloDefinition
from .bowed_performance import BowedNote, BowedPerformer, BowTechnique
from .component_model import RATE, require
from .guitar_candidate import GuitarCandidateFactory, GuitarPhysicsModel
from .performance_model import Note
from .phrase_directions import BeatClock
from .piano_equipment import PianoDefinition, PianoFactory


@dataclass(frozen=True)
class ReferenceEvent:
    filename: str
    pitch: int | None = None
    velocity: float | None = None
    string: int | None = None
    rpm: float | None = None


# Development anchor first. All other events are scored, including failures.
EVENTS = {
    'piano': tuple(ReferenceEvent(f'piano-{pitch}-{strength}.f32', pitch, strength/127)
                   for pitch, strength in ((60,76),(55,76),(67,76),(60,48),(60,104))),
    'pluck': tuple(ReferenceEvent(f'pluck-{string}.f32', pitch, .6, string)
                   for string, pitch in ((2,45),(1,40),(3,50),(4,55),(5,59),(6,64))),
    'bow': tuple(ReferenceEvent(f'bow-{pitch}.wav', pitch, .82, 3) for pitch in range(50,55)),
    'surface': (ReferenceEvent('surface-0.f32',rpm=100/3), ReferenceEvent('surface-1.f32',rpm=45.)),
}


class GrooveProbe:
    """The local R01 dust and compliant stylus model. No upstream samples."""
    def render(self, rpm):
        require(25 <= rpm <= 90, 'Invalid speed')
        rng = np.random.default_rng(17)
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

    def dry(self, instrument: str, event: ReferenceEvent):
        require(event in EVENTS[instrument], 'Invalid reference event')
        if instrument == 'surface':
            return self.groove.render(event.rpm)
        if instrument == 'piano':
            definition = PianoDefinition('piano','Piano')
            action = self.piano.create(definition)
            note = Note('strike',0,RATE,event.pitch,event.velocity,f'key-{event.pitch}')
            return action.process((note,),{},RATE+definition.tail_frames).outputs['out'][:RATE]
        string = f'string-{event.string}'
        if instrument == 'pluck':
            model = GuitarPhysicsModel(pluck_fraction=.2)
            note = Note('pluck',0,RATE,event.pitch,event.velocity,string)
            frames = RATE+model.release_frames+127
            return self.guitar.create(model).process((note,),{},frames).outputs['out'][:RATE]
        definition = CelloDefinition('c','Cello')
        stroke = BowedNote('bow',0,RATE,event.pitch,event.velocity,'part',
                           bow=BowTechnique(string=string,pressure=.48))
        notes = self.bow.resolve(definition,(stroke,),(),BeatClock(120))
        return self.cello.create(definition).process(notes,{},RATE+definition.tail_frames).outputs['out'][:RATE]
