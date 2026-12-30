"""Use the pinned RE21 Python tree and private archive, write metrics only."""
from pathlib import Path
from pyiv import get_injector
from subprocess import check_output
import json
import numpy as np
from submediant.luthier_smooth_transfer_study import TransferConfig, TransferMeasurement, Note, PianoDefinition, RATE, normalized, digest, wav

root=Path('build/luthier2')
folder=root/'RE21/captures'
experiment=get_injector(TransferConfig()).inject(TransferMeasurement)
report,samples,filters=experiment.baseline(root/'Luthier2-private-R01.zip',folder)
for row in report['rows'][:6]:
    print(row['name'],row['dry'],row['old'])
for pitch in [48,72]:
    for velocity in [32,116]:
        args=[folder/'host','piano',str(pitch),str(velocity)]
        raw=check_output(args)
        assert raw==check_output(args)
        target=wav(experiment.meter.audit.preparation.pcm(raw,False))
        definition=PianoDefinition('piano','Piano')
        note=Note('strike',0,RATE,pitch,velocity/127,f'key-{pitch}')
        dry=experiment.meter.instruments.piano.create(definition).process(
            (note,),{},RATE+definition.tail_frames).outputs['out'][:RATE]
        old=experiment.observation.apply(dry,filters['RE21'])
        print(pitch,velocity,digest(raw),experiment.meter.score(target,normalized(dry)),experiment.meter.score(target,normalized(old)))
