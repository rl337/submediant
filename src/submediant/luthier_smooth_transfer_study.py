"""RE21 and RE22. Rebuild R01 dry and frozen-filter scores before smoothing."""
from io import BytesIO
import json
from pathlib import Path
from zipfile import ZipFile

import numpy as np

from .component_model import RATE, require
from .guitar_candidate import GuitarPhysicsModel
from .luthier_holdout_config import HoldoutConfig
from .luthier_holdout_study import HoldoutMeasurement, HoldoutSample, normalized, wav
from .luthier_holdout_trial import FrozenObservation
from .luthier_reference_archive import ARCHIVE, digest
from .luthier_reference_voices import ReferenceEvent
from .performance_model import Note
from .piano_equipment import PianoDefinition

PIANO = tuple(ReferenceEvent(f'piano-{k}-{v}.f32',k,v/127)
              for k,v in ((48,76),(57,76),(63,76),(72,76),(60,32),(60,116)))
GUITAR = tuple(ReferenceEvent(f'pluck-{s}-{f}.f32',(40,45,50)[s-1]+f,.6,s)
               for s,f in ((1,12),(2,7),(3,2),(2,2),(2,4),(2,9)))
PROTOCOL = dict(id='RE21-22-v1', rate=RATE, frames=RATE, reduction=.15,
                hypothesis='The stationary observation transfers to fresh controls',
                rule='Each shape error <=85% of dry and no higher than unchanged R01')


class TransferMeasurement:
    def __init__(self, meter: HoldoutMeasurement, observation: FrozenObservation):
        self.meter, self.observation = meter, observation

    def render(self,event):
        voices = self.meter.instruments
        if event in PIANO:
            definition = PianoDefinition('piano','Piano')
            note = Note('strike',0,RATE,event.pitch,event.velocity,f'key-{event.pitch}')
            return voices.piano.create(definition).process(
                (note,),{},RATE+definition.tail_frames).outputs['out'][:RATE]
        require(event in GUITAR,'Unsupported course')
        model = GuitarPhysicsModel(pluck_fraction=.2)
        note = Note('pluck',0,RATE,event.pitch,event.velocity,f'string-{event.string}')
        return voices.guitar.create(model).process(
            (note,),{},RATE+model.release_frames+127).outputs['out'][:RATE]

    def baseline(self, archive, captures):
        self.meter.audit.inspect(archive)
        raw = archive.read_bytes()
        require(digest(raw)==ARCHIVE,'Archive changed')
        pins = Path(__file__).with_name('data')/'luthier'/'re21-sources.json'
        manifest = json.loads(pins.read_bytes())
        rows, samples, filters = [], [], {}
        with ZipFile(BytesIO(raw)) as z:
            for key, family, events in [('RE21','piano',PIANO),('RE22','pluck',GUITAR)]:
                taps = np.asarray(json.loads(z.read(f'profiles/{family}.json'))['taps'])
                filters[key] = taps
                for event in events:
                    name = event.filename
                    source = (captures/'original'/name).read_bytes()
                    require(source==(captures/'repeat'/name).read_bytes() and
                            digest(source)==manifest[name],'Changed transfer reference')
                    target = wav(self.meter.audit.preparation.pcm(source,False))
                    signal = self.render(event)
                    dry = normalized(signal)
                    old = normalized(self.observation.apply(signal,taps))
                    rows.append(dict(key=key,name=name,pitch=event.pitch,string=event.string,
                                     velocity=event.velocity,source=digest(source),target=digest(target),
                                     dry_hash=digest(dry),old_hash=digest(old),
                                     dry=self.meter.score(target,dry),old=self.meter.score(target,old)))
                    samples.append(HoldoutSample(target,signal))
        return dict(protocol=PROTOCOL,archive=ARCHIVE,rows=rows,
                    measurement=digest(Path(__file__).read_bytes())), samples, filters


class TransferConfig(HoldoutConfig):
    def get_transfer_measurement_class(self): return TransferMeasurement

    def configure(self):
        super().configure()
        self.register(TransferMeasurement,self.get_transfer_measurement_class(),singleton=True)
