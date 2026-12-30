"""Measure the ten frozen piano events with the dec7828 studio."""
from pathlib import Path
from subprocess import check_output
from zipfile import ZipFile
import sys,json
import numpy as np
from pyiv import get_injector
from submediant.luthier_smooth_transfer_study import (
    TransferConfig,TransferMeasurement,Note,PianoDefinition,RATE,normalized,digest,wav)
from submediant.piano_equipment import PianoAudio,PianoFactory

class Tap(PianoAudio):
    def _strike_bridge(self,*args):
        signal=super()._strike_bridge(*args)
        self.force=signal[:RATE].copy()
        return signal

class Factory(PianoFactory):
    def create(self,definition):
        return Tap(definition,self.options)

class Capture(TransferConfig):
    def get_piano_factory_class(self):return Factory

root=Path('build/luthier2')
folder=root/'RE21/captures'
out=Path(sys.argv[1])
meter=get_injector(Capture()).inject(TransferMeasurement)
archive=root/'Luthier2-private-R01.zip'
assert digest(archive.read_bytes())=='232ae98c533e2b2855163d7e6c7b97d50555a36ce744d6142278ff9b4ae567b7'
with ZipFile(archive) as z:
    taps=np.array(json.loads(z.read('profiles/piano.json'))['taps'])
for pitch,velocity in [(48,76),(57,76),(63,76),(72,76),(60,32),(60,116),(48,32),(48,116),(72,32),(72,116)]:
    args=[folder/'host','piano',str(pitch),str(velocity)]
    raw=check_output(args)
    assert raw==check_output(args)
    target=wav(meter.meter.audit.preparation.pcm(raw,False))
    definition=PianoDefinition('piano','Piano')
    note=Note('strike',0,RATE,pitch,velocity/127,f'key-{pitch}')
    audio=meter.meter.instruments.piano.create(definition)
    state=audio.block_state((note,),RATE+definition.tail_frames)
    try:
        dry=audio.level*(state.direct[:RATE]+state.sympathetic[:RATE])
        old=meter.observation.apply(dry,taps)
        scores=[meter.meter.score(target,normalized(x)) for x in (dry,old)]
        print(pitch,velocity,digest(raw),scores,flush=True)
        np.savez(out/f'{pitch}-{velocity}.npz',force=audio.force,sym=state.sympathetic[:RATE],
                 level=audio.level,target=np.frombuffer(target,np.uint8),dry=dry)
    finally:state.close()
