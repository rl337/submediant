"""L2-A01. Stability of capture selection under tightly grouped onsets."""
from dataclasses import replace
from hashlib import sha256
from pathlib import Path

import numpy as np

from .component_model import RATE, identity, require
from .equipment_model import Endpoint
from .luthier_equipment import PerformanceRoom
from .microphone_model import MicrophoneArrival, MicrophoneDefinition
from .performance_model import Note
from .room_acoustics import RoomAcoustics
from .room_capture import (MicrophonePosition, Point3, RoomScene, RoomSurface,
                           ShoeboxRoom, SourcePosition)
from .room_field_dsp import RoomFieldArrivalAudio


PROTOCOL = dict(
    id='L2-A01-v1', rate_hz=RATE, pulse_spacing_ms=[100,280,550,1000], pulses=5,
    offsets_ms=[[0],[0,6,16],[0,12,28]], window_ms=40, speed_m_s=343.,
    hypothesis='Recover simultaneous-onset early capture under rolls up to 28 ms. '
               'Reduce each nonzero relative error by 90% while preserving exact controls.',
    max_ratio=.1, max_relative_error=1e-10, max_delay_error_frames=1e-10,
    preserve_dry=True, preserve_directivity=True, require_distinct_end_treatments=True,
    scope='Synthetic onset metadata and isolated unit impulse at fixed geometry. '
          'No tempo labels, room preference or physical recording claims.')


def fixture():
    endpoint = Endpoint('probe','out')
    source = SourcePosition(endpoint,Point3(2,3,2),Point3(1,0,0),(.2,.5,.8))
    poses = tuple(MicrophonePosition(name,Point3(3,3,2),Point3(sign,0,0))
                  for name,sign in (('front',-1),('rear',1)))
    mics = tuple(MicrophoneDefinition(p.id,p.id,arrivals=(MicrophoneArrival('feed',endpoint,1,0),))
                 for p in poses)
    dry = RoomAcoustics(((.65,.7,.8),)*6,(.1,)*6,0.,(0.,)*3,.1,0.)
    lively = replace(dry,surface_bands=((.18,.14,.1),)*6)
    room = ShoeboxRoom(Point3(8,12,6),(RoomSurface('Boundary',.2),)*6)
    return RoomScene('probe-room',room,(source,),poses,1,'Luthier A01',dry),mics,lively


def capture(selector, spacing, offsets):
    scene,mics,lively = fixture()
    notes = tuple(Note(f'event-{i}-{j}',round((i*spacing+offset)*RATE/1000),120,55,.5,f'string-{j+1}')
                  for i in range(PROTOCOL['pulses']) for j,offset in enumerate(offsets))
    selected = selector.resolve(scene,notes,lively)
    compiled = selector.compiler.compile_microphones(mics,selected)
    frames = round(PROTOCOL['window_ms']*RATE/1000)
    dry = np.zeros(frames)
    dry[0] = 1.
    fields,paths = [],[]
    for mic in compiled:
        arrival = mic.arrivals[0]
        fields.append(RoomFieldArrivalAudio(arrival,mic.pattern).process((),{'in':dry},frames).outputs['out'])
        paths.append(dict(id=mic.id,delays=[p.delay_frames for p in arrival.paths],
                          angles=[p.angle_degrees for p in arrival.paths],
                          direct=list(arrival.field.path_bands[0])))
    data = np.asarray(fields)
    require(data.shape == (2,frames) and np.isfinite(data).all() and np.linalg.norm(data)>0,
            'Invalid early response')
    return data,dict(paths=paths,dry_sha256=sha256(dry.astype('<f8').tobytes()).hexdigest(),
                     early_sha256=sha256(data.astype('<f8').tobytes()).hexdigest(),
                     mid_absorption=selected.acoustics.surface_bands[0][1])


class RoomMeasurement:
    def __init__(self, selector: PerformanceRoom):
        self.selector = selector

    def measure(self, model: PerformanceRoom):
        rows = []
        for spacing in PROTOCOL['pulse_spacing_ms']:
            target,reference = capture(self.selector,spacing,[0])
            for offsets in PROTOCOL['offsets_ms']:
                data,report = capture(model,spacing,offsets)
                error = np.linalg.norm(data-target)/np.linalg.norm(target)
                rows.append(dict(spacing_ms=spacing,offsets_ms=offsets,reference=reference,
                                 relative_error=float(error),**report))
        return dict(protocol=PROTOCOL,cases=rows,implementation=model.implementation_id,
                    inputs=identity(fixture()),compiler=model.compiler.implementation_id,
                    measurement_sha256=sha256(Path(__file__).read_bytes()).hexdigest())

    def baseline(self):
        return self.measure(self.selector)
